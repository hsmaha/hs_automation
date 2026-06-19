"""Adventus admin portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class AdventusLocators:
    """Stable locators for Adventus admin login form."""

    EMAIL_INPUT = 'input[name="email"].adv-inputv2-input, input[name="email"][type="email"]'
    PASSWORD_INPUT = 'input[name="password"].adv-inputv2-input, input[name="password"][type="password"]'
    LOGIN_BUTTON = 'button[type="submit"].btn-success, button[type="submit"]:has-text("Log in")'

    LOGIN_URL_PATTERN = re.compile(r"app\.adventus\.io/admin/login", re.I)
    # Post-login redirect can land on root or any page outside /admin/login
    AUTHENTICATED_URL = re.compile(r"app\.adventus\.io", re.I)


class AdventusPortal(BasePortal):
    """Login handler for Adventus admin portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if AdventusLocators.LOGIN_URL_PATTERN.search(page.url):
            return False
        if page.locator(AdventusLocators.EMAIL_INPUT).first.is_visible():
            return False
        return bool(AdventusLocators.AUTHENTICATED_URL.search(page.url))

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
                    message="Already logged in to Adventus admin portal.",
                    final_url=page.url,
                )

            self._submit_credentials(page, creds.email, creds.password)
            self._wait_for_login_completion(page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Adventus admin portal.",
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

    def _is_authenticated(self, page: Page) -> bool:
        loc = AdventusLocators
        if loc.LOGIN_URL_PATTERN.search(page.url):
            return False
        return bool(loc.AUTHENTICATED_URL.search(page.url))

    def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        loc = AdventusLocators

        email_input = page.locator(loc.EMAIL_INPUT).first
        email_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        email_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

        login_button = page.locator(loc.LOGIN_BUTTON).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = AdventusLocators

        # Wait until the browser leaves the login page (form POST redirects)
        page.wait_for_url(
            lambda url: not loc.LOGIN_URL_PATTERN.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"adventus_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_adventus_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Adventus",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["app.adventus.io/admin/dashboard", "app.adventus.io/admin"],
    )
