"""INTO Global agent portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class IntoLocators:
    """Stable locators for INTO Global agent portal."""

    # INTO Partner Portal homepage — "Applications" nav link opens partners portal in new tab
    HOMEPAGE_URL = "https://partnerportal2.intoglobal.com/en"
    APPLICATIONS_LINK = 'a[href="https://partners.intoglobal.com/dashboard"]'

    # Auth0 Lock inputs — id="1-email" starts with a digit so #1-email is invalid CSS;
    # use the attribute-selector form [id="1-email"] instead
    EMAIL_INPUT = 'input[id="1-email"], input.auth0-lock-input[type="email"]'
    PASSWORD_INPUT = 'input[id="1-password"], input.auth0-lock-input[type="password"]'

    # Auth0 Lock submit button
    SUBMIT_BUTTON = (
        'button.auth0-lock-submit, '
        'button[type="submit"], '
        'button[name="submit"]'
    )

    # Auth0 error message
    ERROR_MESSAGE = '.auth0-global-message-error, [class*="auth0-lock-error"]'

    # Auth0 login page pattern (any Auth0 domain used by INTO)
    LOGIN_URL_PATTERN = re.compile(r"auth0\.com/", re.I)

    # Authenticated — INTO partners dashboard
    AUTHENTICATED_URL = re.compile(r"partners\.intoglobal\.com", re.I)


class IntoPortal(BasePortal):
    """Login handler for INTO Global agent portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if IntoLocators.LOGIN_URL_PATTERN.search(page.url):
            return False
        return bool(IntoLocators.AUTHENTICATED_URL.search(page.url))

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            # Step 1: Go to INTO homepage and click "Applications" to get a fresh Auth0 session
            auth_page = self._open_partners_portal(page)

            # Step 2: Fill Auth0 login form on whichever page/tab ended up with the form
            self._submit_credentials(auth_page, creds.email, creds.password)
            self._wait_for_login_completion(auth_page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to INTO Global agent portal.",
                final_url=auth_page.url,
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

    def _open_partners_portal(self, page: Page) -> Page:
        """Navigate to the INTO homepage and click Applications — returns the page with the login form."""
        loc = IntoLocators

        page.goto(loc.HOMEPAGE_URL, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)

        applications_link = page.locator(loc.APPLICATIONS_LINK).first
        applications_link.wait_for(state="visible", timeout=self.TIMEOUT_MS)

        # The Applications link opens in a new tab (target="_blank")
        with page.context.expect_page(timeout=self.TIMEOUT_MS) as new_page_info:
            applications_link.click()

        new_page = new_page_info.value
        new_page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)

        # Wait for the Auth0 login form to appear (redirect chain may take a moment)
        new_page.locator(loc.EMAIL_INPUT).first.wait_for(
            state="visible", timeout=self.TIMEOUT_MS
        )
        return new_page

    def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        loc = IntoLocators

        email_input = page.locator(loc.EMAIL_INPUT).first
        email_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        email_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

        submit_button = page.locator(loc.SUBMIT_BUTTON).first
        submit_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        submit_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = IntoLocators

        # Check for Auth0 error quickly before waiting for navigation
        page.wait_for_timeout(2_000)
        error = page.locator(loc.ERROR_MESSAGE)
        if error.count() > 0 and error.first.is_visible():
            error_text = error.first.inner_text(timeout=2_000).strip()
            if error_text:
                self._save_debug_screenshot(page, "login_error")
                raise PlaywrightTimeoutError(f"Login rejected: {error_text}")

        # Wait to leave the Auth0 login page
        page.wait_for_url(
            lambda url: not loc.LOGIN_URL_PATTERN.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"into_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_into_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="INTO",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["partners.intoglobal.com"],
    )
