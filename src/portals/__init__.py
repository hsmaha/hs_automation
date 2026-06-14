"""Portal login implementations."""

from .applyboard import ApplyBoardPortal, load_applyboard_credentials
from .base import (
    BasePortal,
    LoginResult,
    PortalCredentials,
    create_browser_context,
    create_persistent_browser_context,
)
from .bpp import BppPortal, load_bpp_credentials
from .crizac import CrizacPortal, load_crizac_credentials

__all__ = [
    "ApplyBoardPortal",
    "BasePortal",
    "BppPortal",
    "CrizacPortal",
    "LoginResult",
    "PortalCredentials",
    "create_browser_context",
    "create_persistent_browser_context",
    "load_applyboard_credentials",
    "load_bpp_credentials",
    "load_crizac_credentials",
]
