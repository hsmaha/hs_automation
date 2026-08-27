"""Global Academia agency portal login automation.

The portal is a Salesforce Experience Cloud site built on a Flow-screen login
form (LWC) at /agency/s/. After authenticating, "My Applications"
(/agency/s/my-applications) renders a DataTables grid inside a native shadow
DOM component — Playwright locators pierce shadow roots automatically, but
plain `document.querySelector` in `page.evaluate` does not, so row lookups
must go through `page.locator(...)` rather than JS DOM queries.
"""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class GlobalAcademiaLocators:
    USERNAME_INPUT = 'input[placeholder="username@email.com"]'
    PASSWORD_INPUT = 'input[name="Password"][type="password"]'
    LOGIN_BUTTON_TEXT = "Login"
    LOGOUT_LINK_TEXT = "Logout"

    MY_APPLICATIONS_URL = "https://globalacademia.my.site.com/agency/s/my-applications"
    APPLICATIONS_URL_PATTERN = re.compile(r"/agency/s/my-applications", re.I)

    SEARCH_INPUT = 'input[type="search"]'
    TABLE_HEADERS = "table thead th"
    TABLE_ROWS = "table tbody tr"


class GlobalAcademiaPortal(BasePortal):
    """Login handler for the Global Academia agency portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if page.locator(GlobalAcademiaLocators.USERNAME_INPUT).first.is_visible():
            return False
        return page.get_by_text(
            GlobalAcademiaLocators.LOGOUT_LINK_TEXT, exact=True
        ).first.is_visible()

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if not self.is_logged_in(page):
                self._fill_form(page, creds.email, creds.password)
                self._submit_login(page)
                self._wait_for_login_completion(page)

            if app_id:
                application = self._fetch_application(page, app_id)
                return LoginResult(
                    portal=portal_name,
                    success=True,
                    message=f"Logged in and fetched stage data for application {app_id}.",
                    final_url=page.url,
                    app_id=app_id,
                    student_details=application,
                )

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Global Academia agency portal.",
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

    def _fill_form(self, page: Page, email: str, password: str) -> None:
        loc = GlobalAcademiaLocators

        username_input = page.locator(loc.USERNAME_INPUT).first
        username_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        username_input.click()
        username_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.click()
        password_input.fill(password)

    def _submit_login(self, page: Page) -> None:
        loc = GlobalAcademiaLocators
        login_button = page.get_by_role("button", name=loc.LOGIN_BUTTON_TEXT, exact=True).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = GlobalAcademiaLocators

        page.get_by_text(loc.LOGOUT_LINK_TEXT, exact=True).first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        if page.locator(loc.USERNAME_INPUT).first.is_visible():
            raise PlaywrightTimeoutError(
                f"Still on login form after submit — check credentials. URL: {page.url}"
            )

    def _fetch_application(self, page: Page, app_id: str) -> dict[str, str | None]:
        loc = GlobalAcademiaLocators

        if not loc.APPLICATIONS_URL_PATTERN.search(page.url):
            page.goto(loc.MY_APPLICATIONS_URL, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

        search_input = page.locator(loc.SEARCH_INPUT).first
        search_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        search_input.click()
        search_input.fill(app_id)
        page.wait_for_timeout(1_500)

        row = page.locator(loc.TABLE_ROWS).filter(has_text=app_id).first
        try:
            row.wait_for(state="visible", timeout=10_000)
        except PlaywrightTimeoutError:
            self._save_debug_screenshot(page, "not_found")
            raise PlaywrightTimeoutError(
                f"No application found matching '{app_id}' in My Applications."
            ) from None

        headers = [h.strip() for h in page.locator(loc.TABLE_HEADERS).all_inner_texts()]
        cells = row.locator("td").all_inner_texts()
        fields = dict(zip(headers, [c.strip() for c in cells]))

        return {
            "app_id": fields.get("Name") or app_id,
            "applicant_name": fields.get("Applicant Name") or None,
            "university_name": fields.get("University Name") or None,
            "applied_programs": fields.get("Applied Programs") or None,
            "stage": fields.get("Stage") or None,
            "status": fields.get("Status") or None,
            "status_reason": fields.get("Status Reason") or None,
            "agency_name": fields.get("eduhub__Agency_Name_Formula__c") or None,
            "page_url": page.url,
        }

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"globalacademia_{label}.png"
        try:
            page.screenshot(path=str(path), full_page=True)
        except Exception:
            pass


def load_globalacademia_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Global Academia",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns or ["globalacademia.my.site.com/agency/s/"],
    )
