"""Android app permission-risk analysis and a hardened PIN guard (stdlib only)."""
from .adb import parse_accessibility_services, parse_dumpsys_permissions, parse_package_list
from .pin_guard import PinGuard, VerifyResult
from .risk import AppRisk, Level, score_app

__all__ = [
    "AppRisk",
    "Level",
    "PinGuard",
    "VerifyResult",
    "parse_accessibility_services",
    "parse_dumpsys_permissions",
    "parse_package_list",
    "score_app",
]
__version__ = "0.1.0"
