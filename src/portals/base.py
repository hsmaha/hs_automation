"""Base portal login interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from playwright.sync_api import Browser, BrowserContext, Page, Playwright


@dataclass
class PortalCredentials:
    name: str
    login_url: str
    email: str
    password: str
    success_url_patterns: list[str]


@dataclass
class LoginResult:
    portal: str
    success: bool
    message: str
    final_url: str | None = None
    opened_urls: list[str] | None = None
    app_id: str | None = None
    requirements: dict | None = None


class BasePortal(ABC):
    """Abstract base for university admission portal logins."""

    def __init__(self, credentials: PortalCredentials) -> None:
        self.credentials = credentials

    @abstractmethod
    def login(self, page: Page, *, app_id: str | None = None) -> LoginResult:
        """Perform login on the given Playwright page."""

    def is_logged_in(self, page: Page) -> bool:
        current_url = page.url.lower()
        return any(
            pattern.lower() in current_url
            for pattern in self.credentials.success_url_patterns
        )


def create_browser_context(
    playwright: Playwright,
    *,
    headless: bool = True,
    slow_mo: int = 0,
    channel: str = "chrome",
) -> tuple[Browser, BrowserContext]:
    browser = playwright.chromium.launch(
        channel=channel,
        headless=headless,
        slow_mo=slow_mo,
    )
    context = browser.new_context(
        viewport={"width": 1280, "height": 800},
        user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    )
    return browser, context
