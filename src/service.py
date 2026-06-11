"""Shared automation runner for CLI and API."""

from __future__ import annotations

import re
import time

from playwright.sync_api import sync_playwright

from src.config import get_applyboard_credentials, get_browser_settings
from src.portals import ApplyBoardPortal, LoginResult, create_browser_context

APP_ID_PATTERN = re.compile(r"^\d{7}$")


def validate_app_id(app_id: str) -> str:
    app_id = app_id.strip()
    if not APP_ID_PATTERN.match(app_id):
        raise ValueError("app_id must be a 7-digit number (e.g. 5603417)")
    return app_id


def run_applyboard(
    *,
    app_id: str | None = None,
    keep_open: bool = False,
) -> LoginResult:
    if app_id is not None:
        app_id = validate_app_id(app_id)

    credentials = get_applyboard_credentials()
    browser_settings = get_browser_settings()
    portal = ApplyBoardPortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page, app_id=app_id)

            if result.success and keep_open and not browser_settings["headless"]:
                print("\nBrowser session is open. Press Ctrl+C to close.")
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\nClosing browser...")

            return result
        finally:
            context.close()
            browser.close()
