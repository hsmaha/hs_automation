"""Newcastle University (UoN) Okta portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class NewcastleLocators:
    """Stable locators for Newcastle University Okta login form."""

    # Step 1 — UniID / identifier
    IDENTIFIER_INPUT = 'input[name="identifier"]'

    # Step 2 — password
    PASSWORD_INPUT = 'input[name="credentials.passcode"]'

    # Submit buttons
    NEXT_BUTTON = (
        'input[type="submit"], button[type="submit"], '
        'button:has-text("Next"), button:has-text("Continue")'
    )
    VERIFY_BUTTON = (
        'input[type="submit"][value="Verify"], '
        'input.button-primary[data-type="save"], '
        'input[type="submit"], button[type="submit"]'
    )

    # URL patterns — after successful login Okta redirects to /enduser/ or /app/UserHome
    OKTA_AUTH_PAGES = re.compile(
        r"uon\.okta\.com/(signin|login|oauth2/v1/authorize|sso/saml)", re.I
    )
    AUTHENTICATED_URL = re.compile(
        r"uon\.okta\.com/(enduser|app/UserHome|app/[^/]+/[^/]+/sso)",
        re.I,
    )


class NewcastlePortal(BasePortal):
    """Login handler for Newcastle University (UoN) Okta portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if page.locator(NewcastleLocators.IDENTIFIER_INPUT).first.is_visible():
            return False
        if page.locator(NewcastleLocators.PASSWORD_INPUT).first.is_visible():
            return False
        return bool(NewcastleLocators.AUTHENTICATED_URL.search(page.url))

    def _current_url_debug(self, page: Page) -> str:
        try:
            return page.url
        except Exception:
            return "<unknown>"

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            self._submit_identifier(page, creds.email)
            self._submit_password(page, creds.password)
            self._wait_for_login_completion(page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Newcastle University (UoN) Okta portal.",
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

    def _submit_identifier(self, page: Page, email: str) -> None:
        loc = NewcastleLocators
        identifier = page.locator(loc.IDENTIFIER_INPUT).first
        identifier.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        identifier.fill(email)

        submit = page.locator(loc.NEXT_BUTTON).first
        submit.click()

        # Wait for password step to appear
        page.locator(loc.PASSWORD_INPUT).first.wait_for(
            state="visible", timeout=self.TIMEOUT_MS
        )

    def _submit_password(self, page: Page, password: str) -> None:
        loc = NewcastleLocators
        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

        verify = page.locator(loc.VERIFY_BUTTON).first
        verify.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = NewcastleLocators

        # Wait until we leave the Okta authorize/signin pages
        page.wait_for_url(
            lambda url: not loc.OKTA_AUTH_PAGES.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        current_url = self._current_url_debug(page)
        print(f"  [Newcastle] Post-login URL: {current_url}")

        # If still on identifier/password form, credentials were rejected
        if page.locator(loc.IDENTIFIER_INPUT).first.is_visible():
            raise PlaywrightTimeoutError(
                f"Identifier form still visible after submit. URL: {current_url}"
            )
        if page.locator(loc.PASSWORD_INPUT).first.is_visible():
            raise PlaywrightTimeoutError(
                f"Password form still visible after Verify. URL: {current_url}"
            )

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"newcastle_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_newcastle_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Newcastle",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns or ["uon.okta.com/app"],
    )
