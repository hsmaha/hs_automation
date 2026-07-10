"""Base portal login interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from playwright.sync_api import Browser, BrowserContext, Page, Playwright

from .stealth import IGNORE_DEFAULT_ARGS, STEALTH_ARGS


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
    record_id: str | None = None
    requirements: dict | None = None
    student_details: dict | None = None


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
        args=STEALTH_ARGS,
        ignore_default_args=IGNORE_DEFAULT_ARGS,
    )
    context = browser.new_context(
        viewport={"width": 1280, "height": 800},
        user_agent=_DEFAULT_USER_AGENT,
        locale="en-US",
        timezone_id="America/New_York",
    )
    return browser, context


def create_persistent_browser_context(
    playwright: Playwright,
    user_data_dir: str,
    *,
    headless: bool = True,
    slow_mo: int = 0,
    channel: str = "chrome",
) -> BrowserContext:
    """Launch Chrome with a saved profile so cookies (e.g. trusted device) persist."""
    Path(user_data_dir).mkdir(parents=True, exist_ok=True)
    return playwright.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        channel=channel,
        headless=headless,
        slow_mo=slow_mo,
        args=STEALTH_ARGS,
        ignore_default_args=IGNORE_DEFAULT_ARGS,
        viewport={"width": 1280, "height": 800},
        user_agent=_DEFAULT_USER_AGENT,
        locale="en-US",
        timezone_id="America/New_York",
    )


_DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
