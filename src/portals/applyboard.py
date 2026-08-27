"""ApplyBoard (Okta) portal login automation."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .base import BasePortal, LoginResult, PortalCredentials

SCREENSHOT_DIR = Path("screenshots")


class ApplyBoardLocators:
    """Stable locators for ApplyBoard identity login (Okta)."""

    # Auth method chooser — "Continue with email or phone"
    AUTH_CHOOSER_HEADING = 'p:has-text("Continue with email or phone")'
    EMAIL_ADDRESS_BUTTON = 'button:has(span:text-is("Email Address"))'
    PHONE_NUMBER_BUTTON = 'button:has(span:text-is("Phone Number"))'

    # Email / password form (Okta)
    IDENTIFIER_INPUT = (
        'input[name="identifier"], input[type="email"], input[autocomplete="username"]'
    )
    PASSWORD_INPUT = 'input[name="credentials.passcode"], input[type="password"]'

    # Submit actions
    NEXT_BUTTON = (
        'input[type="submit"], button[type="submit"], '
        'button:has-text("Next"), button:has-text("Continue")'
    )
    SIGN_IN_BUTTON = (
        'input[type="submit"], button[type="submit"], '
        'button:has-text("Verify"), button:has-text("Sign in"), '
        'button:has-text("Log in")'
    )

    # Applications page (direct navigation after login)
    APPLICATIONS_URL = "https://www.applyboard.com/applications"
    APPLICATIONS_LIST_URL_PATTERN = re.compile(r"applyboard\.com/applications/?$", re.I)
    APPLICATIONS_URL_PATTERN = re.compile(r"applyboard\.com/applications", re.I)

    @staticmethod
    def application_url(app_id: str) -> str:
        return f"{ApplyBoardLocators.APPLICATIONS_URL}/{app_id}"

    @staticmethod
    def application_url_pattern(app_id: str) -> re.Pattern[str]:
        return re.compile(rf"applyboard\.com/applications/{re.escape(app_id)}", re.I)

    @staticmethod
    def requirements_url(app_id: str) -> str:
        return f"{ApplyBoardLocators.APPLICATIONS_URL}/{app_id}/requirements"

    @staticmethod
    def requirements_url_pattern(app_id: str) -> re.Pattern[str]:
        return re.compile(
            rf"applyboard\.com/applications/{re.escape(app_id)}/requirements",
            re.I,
        )

    # Requirements tab
    REQUIREMENTS_TAB = 'role=tab[name="Requirements"]'
    PENDING_ICON = 'svg[aria-label="To be completed by applicant"]'
    IN_REVIEW_ICON = 'svg[aria-label="In review by ApplyBoard"]'
    # Always rendered on the Requirements tab, regardless of whether any
    # status bucket (Pending/Approved/Rejected/In Review) has items.
    REQUIREMENTS_FILTERS_BUTTON = 'button:has-text("Filters")'

    AUTHENTICATED_URL = re.compile(
        r"https://(www\.)?applyboard\.com(?!/oauth)",
        re.I,
    )

    # Applications list table
    APPLICATION_TABLE_ROWS = "table tbody tr"
    APPLICATION_ID_PATTERN = re.compile(r"^\d{7}$")
    APPLICATIONS_PAGE_INDICATOR = re.compile(r"of \d+")


class ApplyBoardPortal(BasePortal):
    """Login handler for ApplyBoard identity (Okta-based SSO)."""

    TIMEOUT_MS = 60_000
    POST_LOGIN_SETTLE_MS = 3_000
    APPLICATIONS_TO_OPEN = 2

    def __init__(self, credentials: PortalCredentials) -> None:
        super().__init__(credentials)
        self._requirements_api_urls: dict[str, str] = {}

    def is_logged_in(self, page: Page) -> bool:
        if "id.applyboard.com" in page.url.lower():
            return False
        if page.locator(ApplyBoardLocators.IDENTIFIER_INPUT).first.is_visible():
            return False
        if page.get_by_text("Continue with email or phone").is_visible():
            return False
        return bool(ApplyBoardLocators.AUTHENTICATED_URL.search(page.url))

    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        creds = self.credentials
        portal_name = creds.name

        try:
            page.goto(creds.login_url, wait_until="domcontentloaded", timeout=self.TIMEOUT_MS)
            page.wait_for_load_state("networkidle", timeout=self.TIMEOUT_MS)

            self._select_email_login(page)
            self._submit_identifier(page, creds.email)
            self._submit_password(page, creds.password)
            self._wait_for_login_completion(page)
            self._go_to_applications(page)

            if app_id:
                opened_urls = [self._open_application_by_id(page, app_id)]
                self._go_to_requirements(page, app_id)
                requirements = self._extract_requirements(page)
                requirements = self._enrich_pending_detail_urls(page, requirements)
                message = (
                    f"Logged in, opened application {app_id}, "
                    f"and extracted requirements."
                )
            else:
                opened_urls = self._open_application_tabs(
                    page, count=self.APPLICATIONS_TO_OPEN
                )
                requirements = None
                message = (
                    f"Logged in, opened Applications page, "
                    f"and opened {len(opened_urls)} application tab(s)."
                )

            return LoginResult(
                portal=portal_name,
                success=True,
                message=message,
                final_url=page.url,
                opened_urls=opened_urls,
                app_id=app_id,
                requirements=requirements,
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

    def _select_email_login(self, page: Page) -> None:
        loc = ApplyBoardLocators
        auth_heading = page.locator(loc.AUTH_CHOOSER_HEADING)
        email_button = page.locator(loc.EMAIL_ADDRESS_BUTTON)

        auth_heading.or_(page.locator(loc.IDENTIFIER_INPUT)).first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )

        if email_button.is_visible():
            email_button.click()
            page.locator(loc.IDENTIFIER_INPUT).first.wait_for(
                state="visible",
                timeout=self.TIMEOUT_MS,
            )

    def _submit_identifier(self, page: Page, email: str) -> None:
        loc = ApplyBoardLocators
        identifier = page.locator(loc.IDENTIFIER_INPUT).first
        identifier.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        identifier.fill(email)

        submit = page.locator(loc.NEXT_BUTTON).first
        submit.click()

    def _submit_password(self, page: Page, password: str) -> None:
        loc = ApplyBoardLocators
        password_input = page.locator(loc.PASSWORD_INPUT).first
        password_input.wait_for(state="visible", timeout=self.TIMEOUT_MS)
        password_input.fill(password)

        submit = page.locator(loc.SIGN_IN_BUTTON).first
        submit.click()

    def _wait_for_login_completion(self, page: Page) -> None:
        """Wait until OAuth finishes — agent dashboard at /agent means login succeeded."""
        loc = ApplyBoardLocators

        page.wait_for_url(
            lambda url: "id.applyboard.com" not in url,
            timeout=self.TIMEOUT_MS,
        )

        page.wait_for_url(loc.AUTHENTICATED_URL, timeout=self.TIMEOUT_MS)
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        page.wait_for_timeout(self.POST_LOGIN_SETTLE_MS)

    def _go_to_applications(self, page: Page) -> None:
        """Change URL in the same tab after login (keeps session cookies)."""
        loc = ApplyBoardLocators

        if loc.APPLICATIONS_LIST_URL_PATTERN.search(page.url):
            return

        page.evaluate(
            """(url) => {
                window.location.href = url;
            }""",
            loc.APPLICATIONS_URL,
        )

        try:
            page.wait_for_url(loc.APPLICATIONS_LIST_URL_PATTERN, timeout=30_000)
        except PlaywrightTimeoutError:
            page.evaluate(
                "() => { window.location.pathname = '/applications'; }"
            )
            page.wait_for_url(loc.APPLICATIONS_LIST_URL_PATTERN, timeout=30_000)

        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)

        if "id.applyboard.com" in page.url:
            raise PlaywrightTimeoutError(
                f"Redirected back to login when opening Applications. URL: {page.url}"
            )

    def _wait_for_applications_table(self, page: Page) -> None:
        loc = ApplyBoardLocators
        page.get_by_text(loc.APPLICATIONS_PAGE_INDICATOR).first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )
        page.locator(loc.APPLICATION_TABLE_ROWS).first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )

    def _open_application_by_id(self, page: Page, app_id: str) -> str:
        """Change URL from /applications to /applications/{app_id} in the same tab."""
        loc = ApplyBoardLocators
        app_url = loc.application_url(app_id)
        app_pattern = loc.application_url_pattern(app_id)

        page.evaluate(
            """(url) => {
                window.location.href = url;
            }""",
            app_url,
        )

        try:
            page.wait_for_url(app_pattern, timeout=30_000)
        except PlaywrightTimeoutError:
            page.evaluate(
                "(appId) => { window.location.pathname = '/applications/' + appId; }",
                app_id,
            )
            page.wait_for_url(app_pattern, timeout=30_000)

        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)

        if "id.applyboard.com" in page.url:
            raise PlaywrightTimeoutError(
                f"Redirected back to login when opening application {app_id}. "
                f"URL: {page.url}"
            )

        return page.url

    def _go_to_requirements(self, page: Page, app_id: str) -> None:
        """Navigate to the Requirements tab for an application."""
        loc = ApplyBoardLocators
        requirements_url = loc.requirements_url(app_id)
        requirements_pattern = loc.requirements_url_pattern(app_id)

        self._requirements_api_urls = {}
        page.on("response", lambda response: self._capture_requirement_api(response, app_id))

        if not requirements_pattern.search(page.url):
            page.evaluate(
                """(url) => {
                    window.location.href = url;
                }""",
                requirements_url,
            )
            page.wait_for_url(requirements_pattern, timeout=30_000)

        page.get_by_role("tab", name="Requirements").wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
        # Not every application has pending requirements (e.g. all items are
        # Rejected/In Review), so a "Pending (N)" header may never render.
        # The Filters button is present regardless of which buckets have items.
        page.locator(loc.REQUIREMENTS_FILTERS_BUTTON).first.wait_for(
            state="visible",
            timeout=self.TIMEOUT_MS,
        )
        page.wait_for_timeout(1_500)

    def _extract_requirements(self, page: Page) -> dict[str, list[dict[str, str | None]]]:
        """Scrape pending and in-review requirement names from the Requirements tab."""
        loc = ApplyBoardLocators

        try:
            page.locator(loc.PENDING_ICON).or_(page.locator(loc.IN_REVIEW_ICON)).first.wait_for(
                state="visible",
                timeout=10_000,
            )
        except PlaywrightTimeoutError:
            # Neither bucket has items (e.g. everything is Approved/Rejected) —
            # that's a valid state, not a failure.
            pass

        return page.evaluate(
            """() => {
                const dedupeByName = (items) => {
                    const seen = new Map();
                    for (const item of items) {
                        if (!seen.has(item.name)) {
                            seen.set(item.name, item);
                        }
                    }
                    return Array.from(seen.values());
                };

                const getRequirementName = (section) => {
                    const h3 = section.querySelector('h3');
                    if (!h3) return null;
                    const titleNode = h3.querySelector(':scope > div > div:first-child');
                    return (titleNode?.textContent || h3.textContent || '').trim() || null;
                };

                const findAccordionRegion = (matchesHeading) => {
                    const button = Array.from(document.querySelectorAll('button')).find(
                        (btn) => {
                            const text = btn.textContent || '';
                            return matchesHeading(text) && btn.hasAttribute('aria-controls');
                        }
                    );
                    if (!button) return null;

                    const regionId = button.getAttribute('aria-controls');
                    if (regionId) {
                        return document.getElementById(regionId);
                    }

                    const accordionItem = button.closest('[data-element="accordionItem"]');
                    return accordionItem
                        ? accordionItem.querySelector('[role="region"]')
                        : null;
                };

                const getDetailUrl = (section) => {
                    const link = section.querySelector('a[href*="/requirements/"]');
                    if (link) return link.href;

                    const hrefMatch = section.outerHTML.match(
                        /href="(\\/applications\\/\\d+\\/requirements\\/[^"?]+)"/
                    );
                    if (hrefMatch) {
                        return new URL(hrefMatch[1], window.location.origin).href;
                    }
                    return null;
                };

                const parseAccordion = (region, iconLabel) => {
                    if (!region) return [];
                    const items = [];

                    region.querySelectorAll('section[aria-labelledby]').forEach((section) => {
                        const icon = section.querySelector(`svg[aria-label="${iconLabel}"]`);
                        if (!icon) return;

                        const name = getRequirementName(section);
                        if (!name) return;

                        items.push({
                            name,
                            detail_url: getDetailUrl(section),
                        });
                    });

                    return dedupeByName(items);
                };

                // Accordion headers include counts e.g. "Pending (2)" — filter bar buttons do not
                const pendingRegion = findAccordionRegion(
                    (text) => /Pending\\s*\\(\\d+\\)/i.test(text)
                );
                const inReviewRegion = findAccordionRegion(
                    (text) => /By ApplyBoard/i.test(text) && /\\(\\d+\\)/.test(text)
                );

                return {
                    pending: parseAccordion(
                        pendingRegion,
                        'To be completed by applicant'
                    ),
                    in_review: parseAccordion(
                        inReviewRegion,
                        'In review by ApplyBoard'
                    ),
                };
            }"""
        )

    def _absolute_url(self, href: str | None) -> str | None:
        if not href:
            return None
        if href.startswith("http"):
            return href
        if href.startswith("/"):
            return f"https://www.applyboard.com{href}"
        return href

    def _capture_requirement_api(self, response, app_id: str) -> None:
        try:
            if not response.ok:
                return
            content_type = response.headers.get("content-type", "")
            if "json" not in content_type:
                return
            if app_id not in response.url:
                return
            payload = response.json()
            self._walk_requirement_payload(payload, app_id)
        except Exception:
            return

    def _walk_requirement_payload(self, payload, app_id: str) -> None:
        if isinstance(payload, list):
            for item in payload:
                self._walk_requirement_payload(item, app_id)
            return

        if not isinstance(payload, dict):
            return

        name = (
            payload.get("name")
            or payload.get("title")
            or payload.get("requirementName")
            or payload.get("label")
        )
        req_id = (
            payload.get("slug")
            or payload.get("id")
            or payload.get("requirementId")
            or payload.get("requirement_id")
        )
        href = payload.get("href") or payload.get("url") or payload.get("detailUrl")

        if name and isinstance(name, str):
            name = name.strip()
            if href and isinstance(href, str):
                url = self._absolute_url(href)
                if url:
                    self._requirements_api_urls[name] = url
            elif req_id and isinstance(req_id, str) and "/" not in req_id:
                self._requirements_api_urls[name] = (
                    f"https://www.applyboard.com/applications/{app_id}/requirements/{req_id}"
                )

        for value in payload.values():
            if isinstance(value, (dict, list)):
                self._walk_requirement_payload(value, app_id)

    def _enrich_pending_detail_urls(
        self, page: Page, requirements: dict[str, list[dict[str, str | None]]]
    ) -> dict[str, list[dict[str, str | None]]]:
        """Resolve detail URLs for pending items from API data or the row menu."""
        pending_items = requirements.get("pending", [])
        if not pending_items:
            return requirements

        for item in pending_items:
            if item.get("detail_url"):
                continue
            api_url = self._requirements_api_urls.get(item["name"])
            if api_url:
                item["detail_url"] = api_url

        pending_button = page.get_by_role(
            "button", name=re.compile(r"Pending\s*\(\d+\)", re.I)
        ).first
        region_id = pending_button.get_attribute("aria-controls")
        if not region_id:
            return requirements

        pending_region = page.locator(f"#{region_id}")
        sections = pending_region.locator("section[aria-labelledby]").filter(
            has=page.locator(ApplyBoardLocators.PENDING_ICON)
        )

        name_to_url: dict[str, str] = {}

        for index in range(sections.count()):
            section = sections.nth(index)
            name = section.locator("h3 div div").first.inner_text().strip()
            if not name or name in name_to_url:
                continue

            pending_item = next(
                (item for item in pending_items if item["name"] == name),
                None,
            )
            if pending_item and pending_item.get("detail_url"):
                name_to_url[name] = pending_item["detail_url"]
                continue

            link = section.locator('a[href*="/requirements/"]')
            if link.count() > 0:
                href = link.first.get_attribute("href")
                url = self._absolute_url(href)
                if url:
                    name_to_url[name] = url
                continue

            clicked_url = self._try_requirement_url_from_click(page, section)
            if clicked_url:
                name_to_url[name] = clicked_url
                continue

            more_menu = section.locator('button[aria-label="More options menu"]')
            if more_menu.count() == 0:
                continue

            more_menu.first.click()
            page.wait_for_timeout(400)

            menu_link = page.locator(
                '[role="menu"] a[href*="/requirements/"], '
                '[role="menuitem"][href*="/requirements/"]'
            ).first

            try:
                if menu_link.is_visible(timeout=2_000):
                    href = menu_link.get_attribute("href")
                    url = self._absolute_url(href)
                    if url:
                        name_to_url[name] = url
            except PlaywrightTimeoutError:
                pass
            finally:
                page.keyboard.press("Escape")
                page.wait_for_timeout(200)

        for item in pending_items:
            if item.get("detail_url") is None and item["name"] in name_to_url:
                item["detail_url"] = name_to_url[item["name"]]

        return requirements

    def _try_requirement_url_from_click(self, page: Page, section) -> str | None:
        """Click the requirement title and capture the detail URL if navigation occurs."""
        requirements_pattern = re.compile(r"/applications/\d+/requirements/[^/?#]+")
        start_url = page.url
        title = section.locator("h3").first

        try:
            title.click(timeout=3_000)
            page.wait_for_timeout(1_000)
            if requirements_pattern.search(page.url) and page.url != start_url:
                captured = page.url
                page.goto(start_url, wait_until="domcontentloaded")
                return captured
            if page.url != start_url:
                page.goto(start_url, wait_until="domcontentloaded")
        except Exception:
            if page.url != start_url:
                try:
                    page.goto(start_url, wait_until="domcontentloaded")
                except Exception:
                    pass
        return None

    def _open_application_tabs(self, page: Page, *, count: int = 2) -> list[str]:
        """Click application ID links — each opens in a new browser tab."""
        loc = ApplyBoardLocators
        self._wait_for_applications_table(page)

        rows = page.locator(loc.APPLICATION_TABLE_ROWS)
        opened_urls: list[str] = []

        for row_index in range(rows.count()):
            if len(opened_urls) >= count:
                break

            row = rows.nth(row_index)
            app_link = row.get_by_role("link", name=loc.APPLICATION_ID_PATTERN).first

            if app_link.count() == 0:
                continue

            app_id = app_link.inner_text().strip()

            with page.context.expect_page(timeout=self.TIMEOUT_MS) as new_page_info:
                app_link.click()

            new_page = new_page_info.value
            new_page.wait_for_load_state("domcontentloaded", timeout=self.TIMEOUT_MS)
            opened_urls.append(new_page.url)
            print(f"  Opened application {app_id}: {new_page.url}")
            page.wait_for_timeout(500)

        if len(opened_urls) < count:
            raise PlaywrightTimeoutError(
                f"Expected to open {count} applications, but only opened {len(opened_urls)}."
            )

        return opened_urls

    def _save_debug_screenshot(self, page: Page, label: str) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"applyboard_{label}.png"
        page.screenshot(path=str(path), full_page=True)


def load_applyboard_credentials(
    login_url: str,
    email: str,
    password: str,
    success_url_patterns: list[str] | None = None,
) -> PortalCredentials:
    return PortalCredentials(
        name="ApplyBoard",
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=success_url_patterns
        or ["www.applyboard.com/agent", "www.applyboard.com/applications"],
    )
