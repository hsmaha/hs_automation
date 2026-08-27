"""Configuration loading for portal credentials."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

from src.portals.adventus import load_adventus_credentials
from src.portals.applyboard import load_applyboard_credentials
from src.portals.arden import load_arden_credentials
from src.portals.base import PortalCredentials
from src.portals.bpp import load_bpp_credentials
from src.portals.crizac import load_crizac_credentials
from src.portals.globalacademia import load_globalacademia_credentials
from src.portals.gus import load_gus_credentials
from src.portals.into import load_into_credentials
from src.portals.msm import load_msm_credentials
from src.portals.murdoch import load_murdoch_credentials
from src.portals.newcastle import load_newcastle_credentials
from src.portals.stmary import load_stmary_credentials
from src.portals.studygroup import load_studygroup_credentials
from src.portals.univive import load_univive_credentials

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


def get_msm_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["msm"]

    login_url = os.getenv("MSM_URL", "").strip()
    email = os.getenv("MSM_EMAIL", "").strip()
    password = os.getenv("MSM_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing MSM Unify credentials. Set MSM_URL, "
            "MSM_EMAIL, and MSM_PASSWORD in .env"
        )

    return load_msm_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_msm_session_dir() -> Path:
    load_env()
    session_dir = os.getenv("MSM_SESSION_DIR", "").strip()
    if session_dir:
        return Path(session_dir)
    return PROJECT_ROOT / ".sessions" / "msm-profile"


def get_arden_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["arden"]

    login_url = os.getenv("ARDEN_URL", "").strip()
    email = os.getenv("ARDEN_EMAIL", "").strip()
    password = os.getenv("ARDEN_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Arden credentials. Set ARDEN_URL, "
            "ARDEN_EMAIL, and ARDEN_PASSWORD in .env"
        )

    return load_arden_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_murdoch_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["murdoch"]

    login_url = os.getenv("MURDOCH_URL", "").strip()
    email = os.getenv("MURDOCH_EMAIL", "").strip()
    password = os.getenv("MURDOCH_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Murdoch credentials. Set MURDOCH_URL, "
            "MURDOCH_EMAIL, and MURDOCH_PASSWORD in .env"
        )

    return load_murdoch_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_into_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["into"]

    login_url = os.getenv("INTO_URL", "").strip()
    email = os.getenv("INTO_EMAIL", "").strip()
    password = os.getenv("INTO_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing INTO credentials. Set INTO_URL, "
            "INTO_EMAIL, and INTO_PASSWORD in .env"
        )

    return load_into_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_newcastle_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["newcastle"]

    login_url = os.getenv("NEWCASTLE_URL", "").strip()
    email = os.getenv("NEWCASTLE_EMAIL", "").strip()
    password = os.getenv("NEWCASTLE_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Newcastle credentials. Set NEWCASTLE_URL, "
            "NEWCASTLE_EMAIL, and NEWCASTLE_PASSWORD in .env"
        )

    return load_newcastle_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_adventus_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["adventus"]

    login_url = os.getenv("ADVENTUS_URL", "").strip()
    email = os.getenv("ADVENTUS_EMAIL", "").strip()
    password = os.getenv("ADVENTUS_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Adventus credentials. Set ADVENTUS_URL, "
            "ADVENTUS_EMAIL, and ADVENTUS_PASSWORD in .env"
        )

    return load_adventus_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_globalacademia_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["globalacademia"]

    login_url = os.getenv("GLOBALACADEMIA_URL", "").strip()
    email = os.getenv("GLOBALACADEMIA_EMAIL", "").strip()
    password = os.getenv("GLOBALACADEMIA_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Global Academia credentials. Set GLOBALACADEMIA_URL, "
            "GLOBALACADEMIA_EMAIL, and GLOBALACADEMIA_PASSWORD in .env"
        )

    return load_globalacademia_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_gus_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["gus"]

    login_url = os.getenv("GUS_URL", "").strip()
    email = os.getenv("GUS_EMAIL", "").strip()
    password = os.getenv("GUS_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing GUS credentials. Set GUS_URL, GUS_EMAIL, and GUS_PASSWORD in .env"
        )

    return load_gus_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_gus_session_dir() -> Path:
    load_env()
    session_dir = os.getenv("GUS_SESSION_DIR", "").strip()
    if session_dir:
        return Path(session_dir)
    return PROJECT_ROOT / ".sessions" / "gus-profile"


def get_stmary_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["stmary"]

    login_url = os.getenv("STMARY_URL", "").strip()
    email = os.getenv("STMARY_EMAIL", "").strip()
    password = os.getenv("STMARY_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing St Mary's credentials. Set STMARY_URL, "
            "STMARY_EMAIL, and STMARY_PASSWORD in .env"
        )

    return load_stmary_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_studygroup_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["studygroup"]

    login_url = os.getenv("STUDYGROUP_URL", "").strip()
    email = os.getenv("STUDYGROUP_EMAIL", "").strip()
    password = os.getenv("STUDYGROUP_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Study Group credentials. Set STUDYGROUP_URL, "
            "STUDYGROUP_EMAIL, and STUDYGROUP_PASSWORD in .env"
        )

    return load_studygroup_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_univive_credentials() -> PortalCredentials:
    load_env()
    config = load_portal_config()
    portal = config["portals"]["univive"]

    login_url = os.getenv("UNIVIVE_URL", "").strip()
    email = os.getenv("UNIVIVE_EMAIL", "").strip()
    password = os.getenv("UNIVIVE_PASSWORD", "").strip()

    if not all([login_url, email, password]):
        raise ValueError(
            "Missing Univive credentials. Set UNIVIVE_URL, "
            "UNIVIVE_EMAIL, and UNIVIVE_PASSWORD in .env"
        )

    return load_univive_credentials(
        login_url=login_url,
        email=email,
        password=password,
        success_url_patterns=portal.get("success_url_patterns"),
    )


def get_browser_settings() -> dict:
    load_env()
    headless = os.getenv("HEADLESS", "true").lower() in {"1", "true", "yes"}
    slow_mo = int(os.getenv("SLOW_MO", "0"))
    channel = os.getenv("BROWSER_CHANNEL", "chrome").strip() or "chrome"
    return {"headless": headless, "slow_mo": slow_mo, "channel": channel}
