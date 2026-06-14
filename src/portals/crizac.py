"""Crizac agent portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class CrizacLocators:
    """Stable locators for Crizac agent login form."""

    EMAIL_INPUT = '#exampleInputEmail1, input[formcontrolname="email"]'
    PASSWORD_INPUT = '#exampleInputPassword, input[formcontrolname="password"]'
    LOGIN_BUTTON = 'button.btn-login, button[type="submit"]:has-text("Agent Login")'

    CAPTCHA_SECTION = "custom-math-captcha"
    CAPTCHA_CHARS = "custom-math-captcha .captcha-container span"
    CAPTCHA_INPUT = 'custom-math-captcha input[matinput], custom-math-captcha input'
    CAPTCHA_CHECK_BUTTON = (
        'custom-math-captcha button:has-text("CHECK"), '
        'custom-math-captcha button:has-text("Check")'
    )
    TRUSTED_DEVICE_CHECKBOX = (
        'input[formcontrolname="isTrustedDevice"], '
        'input[formcontrolname="trustedDevice"]'
    )

    LOGIN_URL_PATTERN = re.compile(r"crizac\.com/authentication/login", re.I)
    AUTHENTICATED_URL = re.compile(
        r"https://(www\.)?crizac\.com/(?!authentication/login)",
        re.I,
    )


class CrizacPortal(BasePortal):
    """Login handler for Crizac agent portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if CrizacLocators.LOGIN_URL_PATTERN.search(page.url):
            return False
        if page.locator(CrizacLocators.EMAIL_INPUT).first.is_visible():
            return False
        return bool(CrizacLocators.AUTHENTICATED_URL.search(page.url))

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if self._is_authenticated(page):
                return LoginResult(
                    portal=portal_name,
                    success=True,
                    message="Already logged in (trusted device session restored).",
                    final_url=page.url,
                )

            self._submit_credentials(page, creds.email, creds.password)
            self._submit_login(page)

            if self._complete_captcha_if_visible(page):
                self._submit_login(page)

            self._wait_for_login_completion(page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Crizac agent portal.",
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
        """Open a visible browser so you can log in once and mark the device as trusted."""
        creds = self.credentials
        portal_name = creds.name
        bootstrap_timeout_ms = 5 * 60_000

        page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)

        if self._is_authenticated(page):
            return LoginResult(
                portal=portal_name,
                success=True,
                message="Session already active — trusted device is saved.",
                final_url=page.url,
            )

        print(
            "\nBootstrap Crizac session:\n"
            "  1. Log in manually in the browser window\n"
            "  2. Check 'Trusted device (Don't show me Captcha again)'\n"
            "  3. Complete captcha if prompted\n"
            "  Waiting up to 5 minutes...\n"
        )

        try:
            page.wait_for_url(
                lambda url: not CrizacLocators.LOGIN_URL_PATTERN.search(url),
                timeout=bootstrap_timeout_ms,
            )
            page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
            return LoginResult(
                portal=portal_name,
                success=True,
                message="Session saved — future logins will skip captcha.",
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

    def _is_authenticated(self, page: Page) -> bool:
        loc = CrizacLocators
        if loc.LOGIN_URL_PATTERN.search(page.url):
            return False
        return bool(loc.AUTHENTICATED_URL.search(page.url))

    def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        loc = CrizacLocators

        email_input = page.locator(loc.EMAIL_INPUT).first
        email_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        email_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

    def _complete_captcha_if_visible(self, page: Page) -> bool:
        """Complete captcha verification when logging in from an untrusted device."""
        loc = CrizacLocators

        captcha_section = page.locator(loc.CAPTCHA_SECTION)
        try:
            captcha_section.wait_for(state="visible", timeout=10_000)
        except PlaywrightTimeoutError:
            return False

        captcha_text = self._read_captcha_text(page)
        captcha_input = page.locator(loc.CAPTCHA_INPUT).first
        captcha_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        captcha_input.fill(captcha_text)

        trusted_device = page.locator(loc.TRUSTED_DEVICE_CHECKBOX)
        if trusted_device.count() > 0 and not trusted_device.first.is_checked():
            trusted_device.first.check()

        check_button = page.locator(loc.CAPTCHA_CHECK_BUTTON).first
        check_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        check_button.click()
        page.wait_for_timeout(1_500)
        return True

    def _read_captcha_text(self, page: Page) -> str:
        loc = CrizacLocators
        chars = page.locator(loc.CAPTCHA_CHARS)
        chars.first.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        return "".join(chars.all_inner_texts()).strip()

    def _submit_login(self, page: Page) -> None:
        loc = CrizacLocators
        login_button = page.locator(loc.LOGIN_BUTTON).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = CrizacLocators

        page.wait_for_url(
            lambda url: not loc.LOGIN_URL_PATTERN.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_url(loc.AUTHENTICATED_URL, timeout=self.TIMEOUT_MS)
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"crizac_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_crizac_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Crizac",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["crizac.com/dashboard", "crizac.com/agent"],
    )
