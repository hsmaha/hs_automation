"""Murdoch University agent admission portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class MurdochLocators:
    """Stable locators for Murdoch University agent admission portal."""

    # Login form fields
    USERID_INPUT = 'input#text-userid, input[name="USERID"]'
    PASSWORD_INPUT = 'input#text-password, input[name="PASSWORD"]'

    # Submit button
    LOGIN_BUTTON = 'button#btn-login'

    # Login page URL fragment — used to detect we're still on the login page
    LOGIN_URL_PATTERN = re.compile(r"/connect/webconnect", re.I)

    # Authenticated — any page on the domain that is NOT the login page
    AUTHENTICATED_URL = re.compile(
        r"myagentadmission\.murdoch\.edu\.au(?!/connect/webconnect)",
        re.I,
    )


class MurdochPortal(BasePortal):
    """Login handler for Murdoch University agent admission portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if page.locator(MurdochLocators.USERID_INPUT).first.is_visible():
            return False
        return "myagentadmission.murdoch.edu.au" in page.url

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            self._submit_credentials(page, creds.email, creds.password)
            self._wait_for_login_completion(page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Murdoch University agent admission portal.",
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

    def _submit_credentials(self, page: Page, userid: str, password: str) -> None:
        loc = MurdochLocators

        userid_input = page.locator(loc.USERID_INPUT).first
        userid_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        userid_input.fill(userid)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

        login_button = page.locator(loc.LOGIN_BUTTON).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = MurdochLocators

        # This portal uses AJAX — the URL may stay the same after login.
        # Wait for all network activity to settle, then check the DOM.
        page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        current_url = page.url
        print(f"  [Murdoch] Post-login URL: {current_url}")

        # Save a screenshot so we can see exactly what loaded
        self._save_debug_screenshot(page, "post_login")

        # If the login form is still visible, credentials were rejected
        if page.locator(loc.USERID_INPUT).first.is_visible():
            raise PlaywrightTimeoutError(
                f"Login form still visible after submit. URL: {current_url}"
            )

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"murdoch_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_murdoch_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Murdoch",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["myagentadmission.murdoch.edu.au"],
    )
