"""Configuration loading for portal credentials."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

from src.portals.applyboard import load_applyboard_credentials
from src.portals.base import PortalCredentials
from src.portals.bpp import load_bpp_credentials
from src.portals.crizac import load_crizac_credentials

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_env() -> None:
    env_path = PROJECT_ROOT / ".env"
    load_dotenv(env_path)


def load_portal_config() -> dict:
    config_path = CONFIG_DIR / "portals.yaml"
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def get_applyboard_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["applyboard"]

    login_url = os.getenv("APPLYBOARD_URL", "").strip()
    email = os.getenv("APPLYBOARD_EMAIL", "").strip()
    password = os.getenv("APPLYBOARD_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing ApplyBoard credentials. Set APPLYBOARD_URL, "
            "APPLYBOARD_EMAIL, and APPLYBOARD_PASSWORD in .env"
        )

    return load_applyboard_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_crizac_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["crizac"]

    login_url = os.getenv("CRIZAC_URL", "").strip()
    email = os.getenv("CRIZAC_EMAIL", "").strip()
    password = os.getenv("CRIZAC_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Crizac credentials. Set CRIZAC_URL, "
            "CRIZAC_EMAIL, and CRIZAC_PASSWORD in .env"
        )

    return load_crizac_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_bpp_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["bpp"]

    login_url = os.getenv("BPP_URL", "").strip()
    email = os.getenv("BPP_EMAIL", "").strip()
    password = os.getenv("BPP_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing BPP credentials. Set BPP_URL, "
            "BPP_EMAIL, and BPP_PASSWORD in .env"
        )

    return load_bpp_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_crizac_session_dir() -> Path:
    load_env()
    session_dir = os.getenv("CRIZAC_SESSION_DIR", "").strip()
    if session_dir:
        return Path(session_dir)
    return PROJECT_ROOT / ".sessions" / "crizac-profile"


def get_browser_settings() -> dict:
    load_env()
    headless = os.getenv("HEADLESS", "true").lower() in {"1", "true", "yes"}
    slow_mo = int(os.getenv("SLOW_MO", "0"))
    channel = os.getenv("BROWSER_CHANNEL", "chrome").strip() or "chrome"
    return {"headless": headless, "slow_mo": slow_mo, "channel": channel}
