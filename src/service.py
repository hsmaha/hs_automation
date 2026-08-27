"""Shared automation runner for CLI and API."""

from __future__ import annotations

import re
import time

from playwright.sync_api import sync_playwright

from src.config import (
    get_adventus_credentials,
    get_applyboard_credentials,
    get_arden_credentials,
    get_browser_settings,
    get_bpp_credentials,
    get_crizac_credentials,
    get_crizac_session_dir,
    get_globalacademia_credentials,
    get_gus_credentials,
    get_gus_session_dir,
    get_into_credentials,
    get_msm_credentials,
    get_msm_session_dir,
    get_murdoch_credentials,
    get_newcastle_credentials,
    get_stmary_credentials,
    get_studygroup_credentials,
    get_univive_credentials,
)
from src.portals import (
    AdventusPortal,
    ApplyBoardPortal,
    ArdenPortal,
    BppPortal,
    CrizacPortal,
    GlobalAcademiaPortal,
    GUSPortal,
    IntoPortal,
    LoginResult,
    MSMPortal,
    MurdochPortal,
    NewcastlePortal,
    StMaryPortal,
    StudyGroupPortal,
    UnivivePortal,
    create_browser_context,
    create_persistent_browser_context,
)

APP_ID_PATTERN = re.compile(r"^\d{7}$")
BPP_RECORD_ID_PATTERN = re.compile(r"^P-\d{7}$", re.I)
ARDEN_STUDENT_ID_PATTERN = re.compile(r"^\d{6,10}$")
STUDYGROUP_STUDENT_ID_PATTERN = re.compile(r"^\d{6,10}$")
GLOBALACADEMIA_APP_ID_PATTERN = re.compile(r"^APP-\d{5,10}$", re.I)
UNIVIVE_REF_ID_PATTERN = re.compile(r"^\d{6,10}$")


def validate_app_id(app_id: str) -> str:
    app_id = app_id.strip()
    if not APP_ID_PATTERN.match(app_id):
        raise ValueError("app_id must be a 7-digit number (e.g. 5603417)")
    return app_id


def validate_bpp_record_id(record_id: str) -> str:
    record_id = record_id.strip().upper()
    if not BPP_RECORD_ID_PATTERN.match(record_id):
        raise ValueError("record_id must match format P-####### (e.g. P-0750935)")
    return record_id


def validate_arden_student_id(student_id: str) -> str:
    student_id = student_id.strip()
    if not ARDEN_STUDENT_ID_PATTERN.match(student_id):
        raise ValueError("student_id must be a 6-10 digit number (e.g. 25209535)")
    return student_id


def validate_studygroup_student_id(student_id: str) -> str:
    student_id = student_id.strip()
    if not STUDYGROUP_STUDENT_ID_PATTERN.match(student_id):
        raise ValueError("student_id must be a 6-10 digit number (e.g. 2989861)")
    return student_id


def validate_globalacademia_app_id(app_id: str) -> str:
    app_id = app_id.strip().upper()
    if not GLOBALACADEMIA_APP_ID_PATTERN.match(app_id):
        raise ValueError("app_id must match format APP-####### (e.g. APP-00000786)")
    return app_id


def validate_univive_ref_id(ref_id: str) -> str:
    ref_id = ref_id.strip()
    if not UNIVIVE_REF_ID_PATTERN.match(ref_id):
        raise ValueError("ref_id must be a 6-10 digit number (e.g. 1211861)")
    return ref_id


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


def run_crizac(*, keep_open: bool = False, bootstrap: bool = False) -> LoginResult:
    credentials = get_crizac_credentials()
    browser_settings = get_browser_settings()
    portal = CrizacPortal(credentials)
    session_dir = get_crizac_session_dir()

    with sync_playwright() as playwright:
        context = create_persistent_browser_context(
            playwright,
            str(session_dir),
            headless=False if bootstrap else browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            if bootstrap:
                result = portal.bootstrap_session(page)
            else:
                result = portal.login(page)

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


def run_msm(*, keep_open: bool = False, bootstrap: bool = False) -> LoginResult:
    credentials = get_msm_credentials()
    browser_settings = get_browser_settings()
    portal = MSMPortal(credentials)
    session_dir = get_msm_session_dir()

    with sync_playwright() as playwright:
        context = create_persistent_browser_context(
            playwright,
            str(session_dir),
            headless=False if bootstrap else browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            if bootstrap:
                result = portal.bootstrap_session(page)
            else:
                result = portal.login(page)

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


def run_gus(*, keep_open: bool = False, bootstrap: bool = False) -> LoginResult:
    credentials = get_gus_credentials()
    browser_settings = get_browser_settings()
    portal = GUSPortal(credentials)
    session_dir = get_gus_session_dir()

    with sync_playwright() as playwright:
        context = create_persistent_browser_context(
            playwright,
            str(session_dir),
            headless=False if bootstrap else browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            result = portal.login(page)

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


def run_globalacademia(
    *,
    app_id: str | None = None,
    keep_open: bool = False,
) -> LoginResult:
    if app_id is not None:
        app_id = validate_globalacademia_app_id(app_id)

    credentials = get_globalacademia_credentials()
    browser_settings = get_browser_settings()
    portal = GlobalAcademiaPortal(credentials)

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


def run_arden(*, student_id: str | None = None, keep_open: bool = False) -> LoginResult:
    if student_id is not None:
        student_id = validate_arden_student_id(student_id)

    credentials = get_arden_credentials()
    browser_settings = get_browser_settings()
    portal = ArdenPortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page, student_id=student_id)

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


def run_newcastle(*, keep_open: bool = False) -> LoginResult:
    credentials = get_newcastle_credentials()
    browser_settings = get_browser_settings()
    portal = NewcastlePortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page)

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


def run_murdoch(*, keep_open: bool = False) -> LoginResult:
    credentials = get_murdoch_credentials()
    browser_settings = get_browser_settings()
    portal = MurdochPortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page)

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


def run_into(*, keep_open: bool = False) -> LoginResult:
    credentials = get_into_credentials()
    browser_settings = get_browser_settings()
    portal = IntoPortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page)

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


def run_adventus(*, keep_open: bool = False) -> LoginResult:
    credentials = get_adventus_credentials()
    browser_settings = get_browser_settings()
    portal = AdventusPortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page)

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


def run_stmary(*, keep_open: bool = False) -> LoginResult:
    credentials = get_stmary_credentials()
    browser_settings = get_browser_settings()
    portal = StMaryPortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page)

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


def run_bpp(*, record_id: str | None = None, keep_open: bool = False) -> LoginResult:
    if record_id is not None:
        record_id = validate_bpp_record_id(record_id)

    credentials = get_bpp_credentials()
    browser_settings = get_browser_settings()
    portal = BppPortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page, record_id=record_id)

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


def run_studygroup(*, app_id: str | None = None, keep_open: bool = False) -> LoginResult:
    if app_id is not None:
        app_id = validate_studygroup_student_id(app_id)

    credentials = get_studygroup_credentials()
    browser_settings = get_browser_settings()
    portal = StudyGroupPortal(credentials)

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


def run_univive(*, ref_id: str | None = None, keep_open: bool = False) -> LoginResult:
    if ref_id is not None:
        ref_id = validate_univive_ref_id(ref_id)

    credentials = get_univive_credentials()
    browser_settings = get_browser_settings()
    portal = UnivivePortal(credentials)

    with sync_playwright() as playwright:
        browser, context = create_browser_context(
            playwright,
            headless=browser_settings["headless"],
            slow_mo=browser_settings["slow_mo"],
            channel=browser_settings["channel"],
        )
        page = context.new_page()

        try:
            result = portal.login(page, ref_id=ref_id)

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
