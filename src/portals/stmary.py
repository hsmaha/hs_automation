"""St Mary's University e:Vision (SITS) portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")

# Destination to open once logged in — a SITS "start_url" deep link supplied
# for this integration.
POST_LOGIN_URL = (
    "https://evision.stmarys.ac.uk/urd/sits.urd/run/SIW_POD.start_url?"
    "FE599DD781A5498ClZj6D5xR7TBEH16oMINFukEShDIHNhzaK71uQ6CML7e5r0cJpx9qmwdtPr2yCYCr8QajtggSPCDhLHvxim19Yi1GnCihLNqJc1sqerzuo32IkWH0dfi3mThU-umnFrGVpLk-mFUqNFvnMedXWxjNdo5nIGFyy07TXy48_PY1NopK38DC21dg5OkkZ6OGBImd30znriak8l7uQrRpw04TmNKu__-FB4_zlWANXh7U7q0JXhUmv3nsvkfTcWVINR9gG9-liMmUe4kGR19bqastdsM1JyE1C3DpNaLykfYZNgen7U-fnDYpYJAGRPeYxnoF"
)


class StMaryLocators:
    """Stable locators for St Mary's University e:Vision (SITS) login flow."""

    # Landing page — must be clicked before the credentials form appears
    LOGIN_OPTION_BUTTON = 'input[value="Students, Applicants and Agent Login"]'

    # Login form fields
    USERNAME_INPUT = 'input[name="MUA_CODE.DUMMY.MENSYS.1"]'
    PASSWORD_INPUT = 'input[name="PASSWORD.DUMMY.MENSYS.1"]'
    LOGIN_BUTTON = '#siwLgnLogIn, input[name="BP101.DUMMY_B.MENSYS"]'
    ERROR_MESSAGE = '.sv-alert, [class*="error" i]'

    LOGIN_URL_PATTERN = re.compile(r"evision\.stmarys\.ac\.uk/urd/sits\.urd/run/siw_lgn", re.I)
    AUTHENTICATED_URL = re.compile(
        r"evision\.stmarys\.ac\.uk/urd/sits\.urd/run/(?!siw_lgn)",
        re.I,
    )


class StMaryPortal(BasePortal):
    """Login handler for the St Mary's University e:Vision (SITS) portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if StMaryLocators.LOGIN_URL_PATTERN.search(page.url):
            return False
        if page.locator(StMaryLocators.USERNAME_INPUT).first.is_visible():
            return False
        return bool(StMaryLocators.AUTHENTICATED_URL.search(page.url))

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if not self.is_logged_in(page):
                self._open_login_form(page)
                self._submit_credentials(page, creds.email, creds.password)
                self._submit_login(page)
                self._wait_for_login_completion(page)

            self._open_start_url(page)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to St Mary's University e:Vision portal.",
                final_url=page.url,
                opened_urls=[page.url],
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

    def _open_login_form(self, page: Page) -> None:
        loc = StMaryLocators

        option_button = page.locator(loc.LOGIN_OPTION_BUTTON).first
        option_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        option_button.click()

        page.locator(loc.USERNAME_INPUT).first.wait_for(
            state="visible", timeout=self.TIMEOUT_MS
        )

    def _submit_credentials(self, page: Page, username: str, password: str) -> None:
        loc = StMaryLocators

        username_input = page.locator(loc.USERNAME_INPUT).first
        username_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        username_input.fill(username)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

    def _submit_login(self, page: Page) -> None:
        loc = StMaryLocators
        login_button = page.locator(loc.LOGIN_BUTTON).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = StMaryLocators

        page.wait_for_url(
            lambda url: not loc.LOGIN_URL_PATTERN.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        if page.locator(loc.USERNAME_INPUT).first.is_visible():
            error_text = self._read_login_error(page)
            if error_text:
                raise PlaywrightTimeoutError(f"Login rejected: {error_text}")
            raise PlaywrightTimeoutError("Login form still visible after submit.")

    def _read_login_error(self, page: Page) -> str | None:
        loc = StMaryLocators
        error_block = page.locator(loc.ERROR_MESSAGE)
        if error_block.count() == 0 or not error_block.first.is_visible():
            return None

        text = error_block.first.inner_text(timeout=2_000).strip()
        return text or None

    def _open_start_url(self, page: Page) -> None:
        page.goto(POST_LOGIN_URL, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"stmary_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_stmary_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="St Mary's",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["evision.stmarys.ac.uk/urd/sits.urd/run/"],
    )
