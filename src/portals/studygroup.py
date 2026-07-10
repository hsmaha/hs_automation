"""Study Group agent portal (ADFS SSO) login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class StudyGroupLocators:
    """Stable locators for the Study Group agent portal (ADFS-hosted login form)."""

    LANDING_LOGIN_LINK = 'a:has-text("Login")'
    LOGOUT_LINK = 'a:has-text("Logout")'

    # ADFS login form
    USERNAME_INPUT = "#userNameInput"
    PASSWORD_INPUT = "#passwordInput"
    SUBMIT_BUTTON = "#submitButton"

    AUTHENTICATED_URL = re.compile(r"agent\.studygroup\.com/s/", re.I)

    MANAGE_APPLICATIONS_URL = "https://agent.studygroup.com/s/applications?tab=tracker"
    APPLICATIONS_URL_PATTERN = re.compile(r"agent\.studygroup\.com/s/applications", re.I)
    SEARCH_INPUT = 'input[placeholder="Search by student name or ID"]'
    VIEW_APPLICATION_TEXT = "View application"
    APPLICATION_DETAILS_URL_PATTERN = re.compile(
        r"agent\.studygroup\.com/s/application-details", re.I
    )


class StudyGroupPortal(BasePortal):
    """Login handler for the Study Group agent portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if not StudyGroupLocators.AUTHENTICATED_URL.search(page.url):
            return False
        return page.locator(StudyGroupLocators.LOGOUT_LINK).first.is_visible()

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if not self.is_logged_in(page):
                self._click_login_link(page)
                self._submit_credentials(page, creds.email, creds.password)
                self._wait_for_login_completion(page)

            if app_id:
                student_details = self._open_application(page, app_id)
                return LoginResult(
                    portal=portal_name,
                    success=True,
                    message=f"Logged in and opened application for student {app_id}.",
                    final_url=page.url,
                    opened_urls=[page.url],
                    app_id=app_id,
                    student_details=student_details,
                )

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Study Group agent portal.",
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

    def _click_login_link(self, page: Page) -> None:
        loc = StudyGroupLocators
        login_link = page.locator(loc.LANDING_LOGIN_LINK).first
        login_link.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_link.click()
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.locator(loc.USERNAME_INPUT).wait_for(state="visible", timeout=self.TIMEOUT_MS)

    def _submit_credentials(self, page: Page, username: str, password: str) -> None:
        loc = StudyGroupLocators

        username_input = page.locator(loc.USERNAME_INPUT).first
        username_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        username_input.fill(username)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

        submit_button = page.locator(loc.SUBMIT_BUTTON).first
        submit_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        submit_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = StudyGroupLocators

        page.wait_for_url(loc.AUTHENTICATED_URL, timeout=self.TIMEOUT_MS)
        page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        if not self.is_logged_in(page):
            raise PlaywrightTimeoutError(
                f"Still not authenticated after submit — check credentials. URL: {page.url}"
            )

    def _open_application(self, page: Page, app_id: str) -> dict[str, str | None]:
        self._go_to_manage_applications(page)
        self._search_application(page, app_id)
        self._click_view_application(page, app_id)
        return self._extract_application_details(page)

    def _go_to_manage_applications(self, page: Page) -> None:
        loc = StudyGroupLocators

        page.goto(loc.MANAGE_APPLICATIONS_URL, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)
        page.locator(loc.SEARCH_INPUT).first.wait_for(state="visible", timeout=self.TIMEOUT_MS)

    def _search_application(self, page: Page, app_id: str) -> None:
        loc = StudyGroupLocators

        search_input = page.locator(loc.SEARCH_INPUT).first
        search_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        search_input.click()
        search_input.fill(app_id)
        page.keyboard.press("Enter")
        page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(2_000)

        page.get_by_text(f"Student ID: {app_id}").first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )

    def _click_view_application(self, page: Page, app_id: str) -> None:
        loc = StudyGroupLocators

        view_buttons = page.get_by_text(loc.VIEW_APPLICATION_TEXT, exact=False)
        view_buttons.first.wait_for(state="visible", timeout=self.TIMEOUT_MS)

        button = next(
            (
                view_buttons.nth(index)
                for index in range(view_buttons.count())
                if view_buttons.nth(index).is_visible()
            ),
            view_buttons.first,
        )
        button.click()

        page.wait_for_url(loc.APPLICATION_DETAILS_URL_PATTERN, timeout=self.TIMEOUT_MS)
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(1_500)

    def _extract_application_details(self, page: Page) -> dict[str, str | None]:
        return page.evaluate(
            """() => {
                const normalize = (value) => {
                    const text = (value ?? '').trim();
                    return text || null;
                };

                const lines = document.body.innerText
                    .split('\\n')
                    .map((line) => line.trim())
                    .filter(Boolean);

                const fields = {};
                for (const line of lines) {
                    const tabIdx = line.indexOf('\\t');
                    if (tabIdx <= 0) continue;
                    const key = line.slice(0, tabIdx).replace(/:$/, '').trim();
                    const value = line.slice(tabIdx + 1).trim();
                    if (key) fields[key] = value;
                }

                return {
                    full_name: normalize(lines[0]),
                    student_id: normalize((lines.find((l) => l.startsWith('ID:')) || '')
                        .replace('ID:', '')),
                    nationality: normalize(fields['Nationality']),
                    email: normalize(fields['Email']),
                    phone_number: normalize(fields['Phone number']),
                    application_id: normalize(fields['Application ID']),
                    application_status: normalize(fields['Application status']),
                    page_url: window.location.href,
                    page_text: document.body.innerText.trim(),
                };
            }"""
        )

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"studygroup_{label}.png"
        try:
            page.screenshot(path=str(path), full_page=True)
        except Exception:
            pass


def load_studygroup_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Study Group",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns or ["agent.studygroup.com/s/"],
    )
