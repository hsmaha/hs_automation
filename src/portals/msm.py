"""MSM Unify (Angular Material) portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class MSMLocators:
    """Stable locators for MSM Unify sign-in form."""

    EMAIL_INPUT = 'input[name="UserName"]'
    PASSWORD_INPUT = 'input[name="Password"]'
    LOGIN_BUTTON = 'button.login-button[type="submit"], button:has-text("Login to MSM Unify")'

    # Google reCAPTCHA v2 — token textarea lives in the main page, outside the iframe
    RECAPTCHA_RESPONSE = "#g-recaptcha-response"

    LOGIN_URL_PATTERN = re.compile(r"app\.msmunify\.com/signin", re.I)
    AUTHENTICATED_URL = re.compile(r"app\.msmunify\.com/(?!signin)", re.I)


class MSMPortal(BasePortal):
    """Login handler for MSM Unify agent portal.

    MSM Unify gates sign-in behind a real Google reCAPTCHA v2 checkbox, which
    cannot be solved programmatically. Like Crizac's trusted-device flow, this
    portal uses a persistent browser profile: `bootstrap_session` opens a
    visible browser once so a human can solve the captcha and submit (with
    "Remember me" checked), then `login` reuses that saved session headlessly.
    """

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if MSMLocators.LOGIN_URL_PATTERN.search(page.url):
            return False
        if page.locator(MSMLocators.EMAIL_INPUT).first.is_visible():
            return False
        return bool(MSMLocators.AUTHENTICATED_URL.search(page.url))

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if self.is_logged_in(page):
                return LoginResult(
                    portal=portal_name,
                    success=True,
                    message="Already logged in (session restored from saved profile).",
                    final_url=page.url,
                )

            self._submit_credentials(page, creds.email, creds.password)

            if not self._is_recaptcha_solved(page):
                self._save_debug_screenshot(page, "recaptcha_required")
                return LoginResult(
                    portal=portal_name,
                    success=False,
                    message=(
                        "reCAPTCHA verification required and cannot be solved "
                        "automatically. Run a one-time bootstrap with a visible "
                        "browser (run_msm(bootstrap=True)) to solve it manually and "
                        "save a persistent session; headless logins will then reuse "
                        "that saved session."
                    ),
                    final_url=page.url,
                )

            self._submit_login(page)
            self._wait_for_login_completion(page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to MSM Unify.",
                final_url=page.url,
            )

        except PlaywrightTimeoutError as exc:
            self._save_debug_screenshot(page, "timeout")
            return LoginResult(
                portal=portal_name,
                success=False,
                message=f"Login timed out: {exc}",
                final_url=page.url,
            )
        except Exception as exc:
            self._save_debug_screenshot(page, "error")
            return LoginResult(
                portal=portal_name,
                success=False,
                message=f"Login failed: {exc}",
                final_url=page.url,
            )

    def bootstrap_session(self, page: Page) -> LoginResult:
        """Open a visible browser so you can solve the captcha once and save the session."""
        creds = self.credentials
        portal_name = creds.name
        bootstrap_timeout_ms = 5 * 60_000

        page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)

        if self.is_logged_in(page):
            return LoginResult(
                portal=portal_name,
                success=True,
                message="Session already active — saved profile is still valid.",
                final_url=page.url,
            )

        try:
            self._submit_credentials(page, creds.email, creds.password)
        except PlaywrightTimeoutError:
            pass

        print(
            "\nBootstrap MSM Unify session:\n"
            "  1. Confirm the email and password fields\n"
            "  2. Solve the reCAPTCHA challenge manually\n"
            "  3. Click 'Login to MSM Unify' ('Remember me' is checked by default)\n"
            "  Waiting up to 5 minutes...\n"
        )

        try:
            page.wait_for_url(
                lambda url: not MSMLocators.LOGIN_URL_PATTERN.search(url),
                timeout=bootstrap_timeout_ms,
            )
            page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
            return LoginResult(
                portal=portal_name,
                success=True,
                message="Session saved — future headless logins will reuse it.",
                final_url=page.url,
            )
        except PlaywrightTimeoutError:
            self._save_debug_screenshot(page, "bootstrap_timeout")
            return LoginResult(
                portal=portal_name,
                success=False,
                message="Bootstrap timed out — complete login manually within 5 minutes.",
                final_url=page.url,
            )

    def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        loc = MSMLocators

        email_input = page.locator(loc.EMAIL_INPUT).first
        email_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        email_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

    def _is_recaptcha_solved(self, page: Page) -> bool:
        try:
            token = page.evaluate(
                "() => document.getElementById('g-recaptcha-response')?.value || ''"
            )
            return bool(token)
        except Exception:
            return False

    def _submit_login(self, page: Page) -> None:
        loc = MSMLocators
        login_button = page.locator(loc.LOGIN_BUTTON).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = MSMLocators

        page.wait_for_url(
            lambda url: not loc.LOGIN_URL_PATTERN.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"msm_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_msm_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="MSM Unify",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns or ["app.msmunify.com"],
    )
