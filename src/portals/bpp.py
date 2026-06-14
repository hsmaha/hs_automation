"""BPP North America partnerships portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class BppLocators:
    """Stable locators for BPP North America (Wix) login form."""

    EMAIL_INPUT = 'input[name="email"]'
    PASSWORD_INPUT = 'input[name="password"]'
    LOGIN_BUTTON = (
        'button[data-testid="buttonElement"][aria-label="Log In"], '
        'button[data-testid="buttonElement"]:has-text("Log In")'
    )
    HEADER_LOG_IN = (
        'a:has-text("Log In"), button:has-text("Log In"), '
        '[data-testid="linkElement"]:has-text("Log In")'
    )
    ERROR_MESSAGE = "#comp-m4vo65jb1"

    APPLICATION_PIPELINE_URL = (
        "https://partnerships.bppnorthamerica.com/application-pipeline"
    )
    PIPELINE_URL_PATTERN = re.compile(
        r"partnerships\.bppnorthamerica\.com/application-pipeline",
        re.I,
    )
    SEARCH_INPUT = 'input[name="application-id, bpp record id, name, email, status"]'
    PIPELINE_TABLE_ROWS = "table tbody tr"
    RECORD_ID_PATTERN = re.compile(r"^P-\d{7}$", re.I)

    PORTAL_URL_PATTERN = re.compile(r"partnerships\.bppnorthamerica\.com", re.I)


class BppPortal(BasePortal):
    """Login handler for BPP North America partnerships portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        if not BppLocators.PORTAL_URL_PATTERN.search(page.url):
            return False
        if page.locator(BppLocators.EMAIL_INPUT).first.is_visible():
            return False
        return not page.locator(BppLocators.HEADER_LOG_IN).first.is_visible()

    def login(
        self,
        page: Page,
        *,
        app_id: str | None = None,
        record_id: str | None = None,
    ) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_timeout(2_000)

            if not self.is_logged_in(page):
                self._open_login_form(page)
                self._submit_credentials(page, creds.email, creds.password)
                self._submit_login(page)
                self._wait_for_login_completion(page)

            if record_id:
                student_details = self._fetch_record_details(page, record_id)
                return LoginResult(
                    portal=portal_name,
                    success=True,
                    message=f"Logged in and fetched details for BPP record {record_id}.",
                    final_url=page.url,
                    record_id=record_id,
                    student_details=student_details,
                )

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to BPP partnerships portal.",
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

    def _open_login_form(self, page: Page) -> None:
        loc = BppLocators
        email_input = page.locator(loc.EMAIL_INPUT).first

        try:
            email_input.wait_for(state="visible", timeout=5_000)
            return
        except PlaywrightTimeoutError:
            pass

        header_login = page.locator(loc.HEADER_LOG_IN).first
        header_login.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        header_login.click()

        email_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)

    def _submit_credentials(self, page: Page, email: str, password: str) -> None:
        loc = BppLocators

        email_input = page.locator(loc.EMAIL_INPUT).first
        email_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        email_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

    def _submit_login(self, page: Page) -> None:
        loc = BppLocators
        login_button = page.locator(loc.LOGIN_BUTTON).first
        login_button.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        login_button.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = BppLocators

        page.locator(loc.EMAIL_INPUT).first.wait_for(
            state="hidden",
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        if page.locator(loc.EMAIL_INPUT).first.is_visible():
            error_text = self._read_login_error(page)
            if error_text:
                raise PlaywrightTimeoutError(f"Login rejected: {error_text}")
            raise PlaywrightTimeoutError("Login form still visible after submit.")

        if page.locator(loc.HEADER_LOG_IN).first.is_visible():
            raise PlaywrightTimeoutError("Login header still visible after submit.")

    def _go_to_application_pipeline(self, page: Page) -> None:
        loc = BppLocators

        if loc.PIPELINE_URL_PATTERN.search(page.url):
            page.wait_for_timeout(2_000)
            return

        page.goto(
            loc.APPLICATION_PIPELINE_URL,
            wait_until="domcontentloaded",
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_timeout(3_000)
        page.locator(loc.SEARCH_INPUT).first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )

    def _fetch_record_details(self, page: Page, record_id: str) -> dict[str, str | None]:
        loc = BppLocators
        self._go_to_application_pipeline(page)

        search_input = page.locator(loc.SEARCH_INPUT).first
        search_input.fill(record_id)
        page.wait_for_timeout(2_000)

        row = page.locator(loc.PIPELINE_TABLE_ROWS).filter(has_text=record_id).first
        row.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        row.locator("td").nth(1).click()
        page.wait_for_timeout(2_000)
        page.get_by_text(f"BPP Record ID: {record_id}").first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )

        return self._extract_student_details(page, record_id)

    def _extract_student_details(self, page: Page, record_id: str) -> dict[str, str | None]:
        return page.evaluate(
            """([recordId]) => {
                const normalize = (value) => {
                    const text = (value ?? '').trim();
                    return text || null;
                };

                const tableData = {};
                const row = Array.from(document.querySelectorAll('table tbody tr'))
                    .find((tr) => tr.innerText.includes(recordId));
                if (row) {
                    const headers = Array.from(document.querySelectorAll('table th'))
                        .map((th) => th.innerText.trim());
                    const cells = Array.from(row.querySelectorAll('td'))
                        .map((td) => td.innerText.trim());
                    headers.forEach((header, index) => {
                        if (header) {
                            tableData[header] = cells[index] ?? '';
                        }
                    });
                }

                const lines = document.body.innerText
                    .split('\\n')
                    .map((line) => line.trim())
                    .filter(Boolean);
                const startIdx = lines.findIndex((line) => line.startsWith('BPP Record ID:'));
                const detailLines = startIdx >= 0 ? lines.slice(startIdx, startIdx + 60) : [];

                const detailFields = {};
                for (const line of detailLines) {
                    const colonIdx = line.indexOf(':');
                    if (colonIdx <= 0) {
                        continue;
                    }
                    const key = line.slice(0, colonIdx).trim();
                    const value = line.slice(colonIdx + 1).trim();
                    if (!key) {
                        continue;
                    }
                    detailFields[key] = value;
                }

                let conversionProbability = null;
                for (let index = 0; index < detailLines.length; index += 1) {
                    if (detailLines[index] !== 'Conversion Probability') {
                        continue;
                    }
                    for (let offset = 1; offset <= 4; offset += 1) {
                        const candidate = detailLines[index + offset];
                        if (candidate && /%$/.test(candidate)) {
                            conversionProbability = candidate.trim();
                            break;
                        }
                    }
                    break;
                }

                const statusValues = detailLines
                    .filter((line) => line.startsWith('Status:'))
                    .map((line) => line.slice('Status:'.length).trim())
                    .filter(Boolean);

                return {
                    bpp_record_id: normalize(detailFields['BPP Record ID'] || tableData['BPP Record ID']),
                    application_id: normalize(detailFields['Application ID'] || tableData['Application ID']),
                    full_name: normalize(detailFields['Student Name'] || tableData['Full Name']),
                    email: normalize(tableData['Email']),
                    birthdate: normalize(detailFields['Birthdate']),
                    app_portal_username: normalize(detailFields['App Portal Username']),
                    app_portal_password: normalize(detailFields['App Portal Password']),
                    institution: normalize(detailFields['Institution'] || tableData['Institution Name']),
                    program: normalize(detailFields['Program'] || tableData['Program']),
                    intake: normalize(detailFields['Intake'] || tableData['Intake']),
                    status: normalize(statusValues.at(-1) || detailFields['Status'] || tableData['Status']),
                    status_remark: normalize(
                        detailFields['Status Remarks'] || tableData['Status Remark']
                    ),
                    conversion_probability: normalize(conversionProbability),
                    stage_duration: normalize(detailFields['Stage Duration']),
                    offer_issued_date: normalize(detailFields['Offer Issued Date']),
                    scholarship_amount: normalize(detailFields['Scholarship Amount']),
                    acceptance_deadline: normalize(detailFields['Acceptance Deadline']),
                    scholarship_feedback: normalize(detailFields['Scholarship Feedback']),
                    intent_to_enroll: normalize(detailFields['Intent to Enroll']),
                    committed: normalize(detailFields['Committed']),
                    bank_documents: normalize(detailFields['Bank Documents']),
                    affidavit_of_support: normalize(detailFields['Affidavit of Support']),
                    i20_issued_date: normalize(detailFields['I-20 Issued Date']),
                    visa_booking_date: normalize(detailFields['Visa Booking Date']),
                    visa_granted: normalize(detailFields['Visa Granted']),
                    visa_interview_date: normalize(detailFields['Visa Interview Date']),
                    visa_rejected: normalize(detailFields['Visa Rejected']),
                    enrolled_in_classes: normalize(detailFields['Enrolled in Classes']),
                };
            }""",
            [record_id],
        )

    def _read_login_error(self, page: Page) -> str | None:
        loc = BppLocators
        error_block = page.locator(loc.ERROR_MESSAGE)
        if error_block.count() == 0 or not error_block.first.is_visible():
            return None

        text = error_block.first.inner_text(timeout=2_000).strip()
        if not text or "If an error occurs, a message will show here." in text:
            return None
        return text

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"bpp_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_bpp_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="BPP",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or [
            "partnerships.bppnorthamerica.com/application-pipeline",
            "partnerships.bppnorthamerica.com/agency-app-records",
        ],
    )
