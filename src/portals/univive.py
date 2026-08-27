"""Univive (Agent Portal) login automation.

Standard server-rendered Bootstrap login form (POST to /agent/login). After
authenticating, the "All Applications" list (/agent/my-uap-apps) is filtered
by the exact reference ID text in its table rows — the top-nav "Univive Ref"
search box was tried first but its AJAX autocomplete does an unordered fuzzy
match and returned a different lead on different runs for the same input, so
the table lookup is used instead for a deterministic match. Opening a row's
link lands on the lead's full-profile page in a new tab
(`target="_blank"`), which exposes an "Enrollment Requirements" and an
"Enrollment Documents" button — both `open_dynamic_modal` triggers that
AJAX-load a Bootstrap modal from a `data-url`. We click them and scrape
whatever the resulting modal renders, including any downloadable documents.
"""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")
DOCUMENTS_DIR = Path("downloads") / "univive"

CONTENT_TYPE_EXTENSIONS = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}


class UniviveLocators:
    """Stable locators for the Univive agent portal."""

    EMAIL_INPUT = 'input[name="email"]'
    PASSWORD_INPUT = 'input[name="password"]'
    SIGN_IN_BUTTON_TEXT = "Sign in"

    LOGIN_URL_PATTERN = re.compile(r"agent-portal\.univive\.com/agent/login", re.I)
    # The login form itself lives at the bare "/agent" path (no "/login" suffix);
    # any sub-path other than "/agent/login" means the dashboard has loaded.
    AUTHENTICATED_URL_PATTERN = re.compile(
        r"agent-portal\.univive\.com/agent/(?!login\b)[a-zA-Z]", re.I
    )

    ALL_APPLICATIONS_LINK = 'a:has-text("All Applications")'
    APPLICATIONS_URL_PATTERN = re.compile(r"/agent/my-uap-apps", re.I)
    TABLE_ROWS = "table tbody tr"

    ENROLLMENT_REQUIREMENTS_TRIGGER = (
        '.open_dynamic_modal[data-title="Enrollment Requirements"]'
    )
    ENROLLMENT_DOCUMENTS_TRIGGER = '.open_dynamic_modal[data-title="Enrollment Documents"]'
    MODAL_CONTAINER = ".modal.show, .modal.in"
    MODAL_CLOSE_BUTTON = '[data-dismiss="modal"], .btn-close, .close'
    DOCUMENT_LINK_SELECTOR = 'a[href*="download-media"]'


class UnivivePortal(BasePortal):
    """Login handler for the Univive agent portal."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000

    def is_logged_in(self, page: Page) -> bool:
        return bool(UniviveLocators.AUTHENTICATED_URL_PATTERN.search(page.url))

    def login(self, page: Page, *, ref_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            if not self.is_logged_in(page):
                self._fill_form(page, creds.email, creds.password)
                self._submit_login(page)
                self._wait_for_login_completion(page)

            if ref_id:
                detail_page, details = self._open_application(page, ref_id)
                return LoginResult(
                    portal=portal_name,
                    success=True,
                    message=f"Logged in and fetched details for application ref {ref_id}.",
                    final_url=detail_page.url,
                    opened_urls=[detail_page.url],
                    app_id=ref_id,
                    student_details=details,
                )

            return LoginResult(
                portal=portal_name,
                success=True,
                message="Logged in to Univive agent portal.",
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
        loc = UniviveLocators

        email_input = page.locator(loc.EMAIL_INPUT).first
        email_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        email_input.click()
        email_input.fill(email)

        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.click()
        password_input.fill(password)

    def _submit_login(self, page: Page) -> None:
        loc = UniviveLocators
        sign_in = page.get_by_role("button", name=loc.SIGN_IN_BUTTON_TEXT, exact=True).first
        sign_in.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        sign_in.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        loc = UniviveLocators

        page.wait_for_url(
            lambda url: not loc.LOGIN_URL_PATTERN.search(url),
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

        self._save_debug_screenshot(page, "post_login")

        if not self.is_logged_in(page):
            raise PlaywrightTimeoutError(
                f"Still on login page after submit — check credentials. URL: {page.url}"
            )

        self._dismiss_onboarding_modal(page)

    def _dismiss_onboarding_modal(self, page: Page) -> None:
        """First login shows a "company profile is incomplete" modal that blocks clicks."""
        remind_later = page.get_by_role("button", name="Remind Me Later", exact=True).first
        try:
            if remind_later.is_visible(timeout=3_000):
                remind_later.click()
                page.wait_for_timeout(500)
        except PlaywrightTimeoutError:
            pass

    def _open_application(self, page: Page, ref_id: str) -> tuple[Page, dict]:
        detail_page = self._search_and_open_ref(page, ref_id)

        requirements = self._open_modal(
            detail_page,
            UniviveLocators.ENROLLMENT_REQUIREMENTS_TRIGGER,
            "enrollment_requirements",
            ref_id,
        )
        documents_modal = self._open_modal(
            detail_page,
            UniviveLocators.ENROLLMENT_DOCUMENTS_TRIGGER,
            "enrollment_documents",
            ref_id,
        )

        details = {
            "ref_id": ref_id,
            "page_url": detail_page.url,
            "enrollment_requirements": requirements["text"],
            "enrollment_documents": documents_modal["text"],
            "documents": requirements["documents"] + documents_modal["documents"],
        }
        return detail_page, details

    def _search_and_open_ref(self, page: Page, ref_id: str) -> Page:
        """Find the exact ref ID in the All Applications table and open its detail page."""
        loc = UniviveLocators

        if not loc.APPLICATIONS_URL_PATTERN.search(page.url):
            link = page.locator(loc.ALL_APPLICATIONS_LINK).first
            link.wait_for(state="visible", timeout=self.TIMEOUT_MS)
            link.click()
            page.wait_for_url(loc.APPLICATIONS_URL_PATTERN, timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

        row = page.locator(loc.TABLE_ROWS).filter(has_text=ref_id).first
        try:
            row.wait_for(state="visible", timeout=15_000)
        except PlaywrightTimeoutError:
            self._save_debug_screenshot(page, "search_not_found")
            raise PlaywrightTimeoutError(
                f"No application row found matching ref ID '{ref_id}' in All Applications."
            ) from None

        link = row.get_by_role("link").first
        target = link if link.count() > 0 else row

        with page.context.expect_page(timeout=self.TIMEOUT_MS) as new_page_info:
            target.click()

        detail_page = new_page_info.value
        detail_page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        detail_page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)
        detail_page.wait_for_timeout(1_500)
        return detail_page

    def _open_modal(
        self, page: Page, trigger_selector: str, label: str, ref_id: str
    ) -> dict:
        loc = UniviveLocators

        trigger = page.locator(trigger_selector).first
        if trigger.count() == 0:
            return {"text": None, "documents": []}

        trigger.scroll_into_view_if_needed()
        modal = page.locator(loc.MODAL_CONTAINER).last

        try:
            # The profile page can be heavy (dozens of other modal triggers on
            # the same page), so the first click occasionally doesn't register
            # before we start waiting — retry once rather than failing outright.
            trigger.click()
            try:
                modal.wait_for(state="visible", timeout=15_000)
            except PlaywrightTimeoutError:
                trigger.click()
                modal.wait_for(state="visible", timeout=self.TIMEOUT_MS)

            page.wait_for_timeout(1_000)
            content = modal.inner_text().strip()
            document_links = self._extract_document_links(modal)
        except PlaywrightTimeoutError:
            self._save_debug_screenshot(page, f"{label}_modal_timeout")
            return {"text": None, "documents": []}

        documents = [
            {
                "name": link.get("name"),
                "url": link["url"],
                "local_path": self._download_document(page, ref_id, link["url"], link.get("name")),
            }
            for link in document_links
        ]

        try:
            close_button = modal.locator(loc.MODAL_CLOSE_BUTTON).first
            if close_button.count() > 0:
                close_button.click()
            else:
                page.keyboard.press("Escape")
            modal.wait_for(state="hidden", timeout=10_000)
        except Exception:
            pass

        return {"text": content or None, "documents": documents}

    def _extract_document_links(self, modal: Locator) -> list[dict[str, str | None]]:
        loc = UniviveLocators
        return modal.evaluate(
            """(root, selector) => {
                const anchors = Array.from(root.querySelectorAll(selector));
                return anchors.map((a) => {
                    const item = a.closest('.single_radius_list_item') || a.closest('tr');
                    const label = item ? (item.querySelector('strong')?.textContent || '').trim() : '';
                    return { name: label || null, url: a.href };
                });
            }""",
            loc.DOCUMENT_LINK_SELECTOR,
        )

    def _download_document(
        self, page: Page, ref_id: str, url: str, name: str | None
    ) -> str | None:
        try:
            response = page.context.request.get(url)
            if not response.ok:
                return None

            content_type = response.headers.get("content-type", "").split(";")[0].strip()
            extension = CONTENT_TYPE_EXTENSIONS.get(content_type, "")

            slug = url.rstrip("/").split("/")[-1]
            base_name = re.sub(r"[^A-Za-z0-9_-]+", "_", name or slug).strip("_") or slug

            dest_dir = DOCUMENTS_DIR / ref_id
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_path = dest_dir / f"{base_name}{extension}"
            dest_path.write_bytes(response.body())

            return str(dest_path)
        except Exception:
            return None

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"univive_{label}.png"
        try:
            page.screenshot(path=str(path), full_page=True)
        except Exception:
            pass


def load_univive_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="Univive",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns or ["agent-portal.univive.com/agent"],
    )
