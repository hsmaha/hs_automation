"""Portal login implementations."""

from .adventus import AdventusPortal, load_adventus_credentials
from .applyboard import ApplyBoardPortal, load_applyboard_credentials
from .arden import ArdenPortal, load_arden_credentials
from .base import (
    BasePortal,
    LoginResult,
    PortalCredentials,
    create_browser_context,
    create_persistent_browser_context,
)
from .bpp import BppPortal, load_bpp_credentials
from .crizac import CrizacPortal, load_crizac_credentials
from .globalacademia import GlobalAcademiaPortal, load_globalacademia_credentials
from .gus import GUSPortal, load_gus_credentials
from .into import IntoPortal, load_into_credentials
from .msm import MSMPortal, load_msm_credentials
from .murdoch import MurdochPortal, load_murdoch_credentials
from .newcastle import NewcastlePortal, load_newcastle_credentials
from .stmary import StMaryPortal, load_stmary_credentials
from .studygroup import StudyGroupPortal, load_studygroup_credentials
from .univive import UnivivePortal, load_univive_credentials

__all__ = [
    "AdventusPortal",
    "ApplyBoardPortal",
    "ArdenPortal",
    "BasePortal",
    "BppPortal",
    "CrizacPortal",
    "GUSPortal",
    "GlobalAcademiaPortal",
    "IntoPortal",
    "LoginResult",
    "MSMPortal",
    "MurdochPortal",
    "NewcastlePortal",
    "PortalCredentials",
    "StMaryPortal",
    "StudyGroupPortal",
    "UnivivePortal",
    "create_browser_context",
    "create_persistent_browser_context",
    "load_adventus_credentials",
    "load_applyboard_credentials",
    "load_arden_credentials",
    "load_bpp_credentials",
    "load_crizac_credentials",
    "load_globalacademia_credentials",
    "load_gus_credentials",
    "load_into_credentials",
    "load_msm_credentials",
    "load_murdoch_credentials",
    "load_newcastle_credentials",
    "load_stmary_credentials",
    "load_studygroup_credentials",
    "load_univive_credentials",
]
