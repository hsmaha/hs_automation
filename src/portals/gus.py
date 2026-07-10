"""GUS (iapro) agent portal login automation.

The portal is built on Salesforce Experience Cloud (LWC synthetic shadow DOM).
A reCAPTCHA v3 iframe runs automatically on page load and enables the Sign In
button once a score is obtained — no user interaction is needed for the captcha
itself. We use a persistent Chrome profile so the reCAPTCHA score stays healthy
across repeated runs.
"""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

from .base import BasePortal, LoginResult, PortalCredentials
from .stealth import apply_stealth

SCREENSHOT_DIR = Path("screenshots")


class GUSLocators:
    USERNAME_INPUT = 'input.input[type="text"][placeholder="Username"]'
    PASSWORD_INPUT = 'input.input[type="password"][placeholder="Password"]'
    TC_CHECKBOX = 'c-gus_input-type-checkbox input[type="checkbox"]'
    SIGN_IN_BUTTON = "button.signin"
    LOGIN_URL_PATTERN = re.compile(r"/agentportals/s/login", re.I)
    AUTHENTICATED_URL = re.compile(r"/agentportals/s/(?!login)", re.I)


class GUSPortal(BasePortal):
    """Login handler for the GUS iapro agent portal."""

    TIMEOUT_MS = 90_000
    CAPTCHA_WAIT_MS = 15_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if GUSLocators.LOGIN_URL_PATTERN.search(page.url):
            return False
        return bool(GUSLocators.AUTHENTICATED_URL.search(page.url))

    def login(self, page: Page) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            apply_stealth(page)
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if self.is_logged_in(page):
                return LoginResult(
                    portal=portal_name,
                    success=True,
                    message="Already logged in to GUS agent portal.",
                    final_url=page.url,
                )

            self._fill_form(page, creds.email, creds.password)
            self._wait_for_button_and_submit(page)
            self._wait_for_redirect(page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to GUS agent portal.",
                final_url=page.url,
            )

        except PlaywrightTimeoutError as exc:
            self._save_screenshot(page, "timeout")
            return LoginResult(
                portal=portal_name,
                success=False,
                message=f"Login timed out: {exc}",
                final_url=page.url,
            )
        except Exception as exc:
            self._save_screenshot(page, "error")
            return LoginResult(
                portal=portal_name,
                success=False,
                message=f"Login failed: {exc}",
                final_url=page.url,
            )

    def _fill_form(self, page: Page, username: str, password: str) -> None:
        loc = GUSLocators

        username_input = page.locator(loc.USERNAME_INPUT).first
        username_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        username_input.click()
        # press_sequentially mimics real keystroke timing, improving reCAPTCHA score
        username_input.press_sequentially(username, delay=60)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.click()
        password_input.press_sequentially(password, delay=60)

        # Accept Terms & Conditions — required for the Sign In button to activate
        checkbox = page.locator(loc.TC_CHECKBOX).first
        checkbox.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        if not checkbox.is_checked():
            checkbox.click()

    def _wait_for_button_and_submit(self, page: Page) -> None:
        loc = GUSLocators

        sign_in = page.locator(loc.SIGN_IN_BUTTON).first
        sign_in.wait_for(state="visible", timeout=self.TIMEOUT_MS)

        print("  [GUS] Waiting for Sign In button to become enabled…")
        expect(sign_in).to_be_enabled(timeout=self.CAPTCHA_WAIT_MS)

        self._save_screenshot(page, "pre_submit")
        sign_in.click()

    def _wait_for_redirect(self, page: Page) -> None:
        loc = GUSLocators

        page.wait_for_url(
            lambda url: not loc.LOGIN_URL_PATTERN.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        self._save_screenshot(page, "post_login")

        if loc.LOGIN_URL_PATTERN.search(page.url):
            raise RuntimeError(
                f"Still on login page after submit — check credentials. URL: {page.url}"
            )

    def _save_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"gus_{label}.png"
        try:
            page.screenshot(path=str(path), full_page=True)
        except Exception:
            pass


def load_gus_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="GUS",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["iapro.my.site.com/agentportals/s/my-applications"],
    )
