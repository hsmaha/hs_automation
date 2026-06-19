"""Arden University e:Vision (SITS) portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class ArdenLocators:
    """Stable locators for Arden University e:Vision (SITS) login form."""

    USERNAME_INPUT = 'input[name="MUA_CODE.DUMMY.MENSYS.1"]'
    PASSWORD_INPUT = 'input[name="PASSWORD.DUMMY.MENSYS.1"]'
    LOGIN_BUTTON = '#siwLgnLogIn, input[name="BP101.DUMMY_B.MENSYS"]'
    ERROR_MESSAGE = '.sv-alert, [class*="error" i]'

    LOGIN_URL_PATTERN = re.compile(r"evision\.arden\.ac\.uk/urd/sits\.urd/run/siw_lgn", re.I)
    AUTHENTICATED_URL = re.compile(
        r"evision\.arden\.ac\.uk/urd/sits\.urd/run/(?!siw_lgn)",
        re.I,
    )

    # "View My Applicants" tile on the portal landing page
    APPLICANTS_TILE = 'a:has(div.sv-tiled-link-text:text-is("View My Applicants"))'
    STUDENT_ID_LABEL = "Student ID"
    RUN_NOW_BUTTON = 'button[data-sv-action="RUN_NOW"]'

    RESULTS_URL_PATTERN = re.compile(r"SIW_YGSL\.portal_nav", re.I)
    RESULTS_TABLE = "#arden_table"
    RESULTS_TABLE_ROWS = "#arden_table tbody tr"
    SELECT_LINK = 'a:has-text("Select")'


class ArdenPortal(BasePortal):
    """Login handler for the Arden University e:Vision (SITS) student/staff portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if ArdenLocators.LOGIN_URL_PATTERN.search(page.url):
            return False
        if page.locator(ArdenLocators.USERNAME_INPUT).first.is_visible():
            return False
        return bool(ArdenLocators.AUTHENTICATED_URL.search(page.url))

    def login(
        self,
        page: Page,
        *,
        app_id: str | None = None,
        student_id: str | None = None,
    ) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name
        action = f"opening applicant {student_id}" if student_id else "login"

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if not self.is_logged_in(page):
                self._submit_credentials(page, creds.email, creds.password)
                self._submit_login(page)
                self._wait_for_login_completion(page)

            if student_id:
                return self._open_applicant(page, student_id)

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Arden University e:Vision portal.",
                final_url=page.url,
            )

        except PlaywrightTimeoutError as exc:
            self._save_debug_screenshot(page, "timeout")
            return LoginResult(
                portal=portal_name,
                success=False,
                message=f"{action.capitalize()} timed out: {exc}",
                final_url=page.url,
            )
        except Exception as exc:
            self._save_debug_screenshot(page, "error")
            return LoginResult(
                portal=portal_name,
                success=False,
                message=f"{action.capitalize()} failed: {exc}",
                final_url=page.url,
            )

    def _open_applicant(self, page: Page, student_id: str) -> LoginResult:
        portal_name = self.credentials.name

        self._open_my_applicants(page)
        self._search_student_id(page, student_id)
        application_folder = self._read_application_folder(page, student_id)
        applicant_page = self._select_applicant(page, student_id)
        page_text = self._extract_page_text(applicant_page)

        return LoginResult(
            portal=portal_name,
            success=True,
            message=f"Opened applicant record for student {student_id}.",
            final_url=page.url,
            opened_urls=[applicant_page.url],
            student_details={
                "student_id": student_id,
                "application_folder": application_folder,
                "page_url": applicant_page.url,
                "page_text": page_text,
            },
        )

    def _open_my_applicants(self, page: Page) -> None:
        loc = ArdenLocators
        tile = page.locator(loc.APPLICANTS_TILE).first
        tile.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        tile.click()
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)

    def _search_student_id(self, page: Page, student_id: str) -> None:
        loc = ArdenLocators

        student_id_input = page.get_by_label(loc.STUDENT_ID_LABEL, exact=True).first
        student_id_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        student_id_input.fill(student_id)

        view_button = page.locator(loc.RUN_NOW_BUTTON).first
        view_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        view_button.click()

        page.wait_for_url(loc.RESULTS_URL_PATTERN, timeout=self.TIMEOUT_MS)
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.locator(loc.RESULTS_TABLE).first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )

    def _matching_row(self, page: Page, student_id: str):
        loc = ArdenLocators
        rows = page.locator(loc.RESULTS_TABLE_ROWS).filter(has_text=student_id)
        row = rows.first
        row.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        return row

    def _read_application_folder(self, page: Page, student_id: str) -> str | None:
        loc = ArdenLocators
        return page.evaluate(
            """([tableSelector, studentId]) => {
                const table = document.querySelector(tableSelector);
                if (!table) return null;

                const headers = Array.from(table.querySelectorAll('thead th'))
                    .map((th) => th.textContent.trim().toLowerCase());
                const folderIdx = headers.findIndex(
                    (header) => header.includes('application folder')
                );
                if (folderIdx === -1) return null;

                const row = Array.from(table.querySelectorAll('tbody tr')).find(
                    (tr) => tr.textContent.includes(studentId)
                );
                if (!row) return null;

                const cells = row.querySelectorAll('td');
                return cells[folderIdx]?.textContent.trim() ?? null;
            }""",
            [loc.RESULTS_TABLE, student_id],
        )

    def _select_applicant(self, page: Page, student_id: str) -> Page:
        """Navigate the Select link's href directly.

        The results table uses the responsive "tablesaw" widget, which collapses
        the Select column into an off-screen swipe panel — Playwright sees the
        link as hidden even though it's attached, so we resolve its href instead
        of clicking it.
        """
        loc = ArdenLocators
        row = self._matching_row(page, student_id)

        select_link = row.locator(loc.SELECT_LINK).first
        select_link.wait_for(state="attached", timeout=self.TIMEOUT_MS)

        href = select_link.get_attribute("href")
        if not href:
            raise PlaywrightTimeoutError("Select link has no href.")

        absolute_url = page.evaluate(
            "(href) => new URL(href, window.location.href).href",
            href,
        )

        applicant_page = page.context.new_page()
        applicant_page.goto(
            absolute_url,
            wait_until="domcontentloaded",
            timeout=self.TIMEOUT_MS,
        )
        return applicant_page

    def _extract_page_text(self, page: Page) -> str:
        return page.evaluate("() => document.body.innerText").strip()

    def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        loc = ArdenLocators

        username_input = page.locator(loc.USERNAME_INPUT).first
        username_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        username_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

    def _submit_login(self, page: Page) -> None:
        loc = ArdenLocators
        login_button = page.locator(loc.LOGIN_BUTTON).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = ArdenLocators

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
        loc = ArdenLocators
        error_block = page.locator(loc.ERROR_MESSAGE)
        if error_block.count() == 0 or not error_block.first.is_visible():
            return None

        text = error_block.first.inner_text(timeout=2_000).strip()
        return text or None

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"arden_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_arden_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Arden",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["evision.arden.ac.uk/urd/sits.urd/run/siw_podlinks"],
    )
