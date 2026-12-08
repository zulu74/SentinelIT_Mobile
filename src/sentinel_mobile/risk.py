"""Permission-based risk scoring for Android apps.

This is a triage heuristic, not a malware verdict. Many legitimate apps hold
risky permissions (a banking app may read SMS). The score says how much
attention an app deserves; the reasons say why. Weights and combinations are
design choices documented here so they can be challenged and tuned.

Only *granted* permissions should be passed in. A requested-but-denied
permission carries no risk.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

P = "android.permission."

# Weight of each sensitive permission when granted.
WEIGHTS: dict[str, int] = {
    P + "BIND_ACCESSIBILITY_SERVICE": 25,          # can read the screen and act as the user
    P + "BIND_NOTIFICATION_LISTENER_SERVICE": 20,  # can read notifications, including OTPs
    P + "BIND_DEVICE_ADMIN": 20,                   # can resist uninstall, lock or wipe
    P + "SYSTEM_ALERT_WINDOW": 15,                 # draw over other apps (overlay attacks)
    P + "REQUEST_INSTALL_PACKAGES": 15,            # side-load other apps
    P + "READ_SMS": 15,
    P + "SEND_SMS": 15,
    P + "RECEIVE_SMS": 10,
    P + "READ_CALL_LOG": 10,
    P + "PROCESS_OUTGOING_CALLS": 10,
    P + "RECORD_AUDIO": 10,
    P + "ACCESS_BACKGROUND_LOCATION": 10,
    P + "MANAGE_EXTERNAL_STORAGE": 10,             # all-files access
    P + "READ_CONTACTS": 8,
    P + "ACCESS_FINE_LOCATION": 6,
    P + "CAMERA": 6,
    P + "CALL_PHONE": 6,
    P + "READ_PHONE_STATE": 4,
    P + "QUERY_ALL_PACKAGES": 4,
}

SMS_READ = {P + "READ_SMS", P + "RECEIVE_SMS"}
INTERNET = P + "INTERNET"


class Level(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class AppRisk:
    package: str
    score: int
    level: Level
    reasons: list[str] = field(default_factory=list)


def _level(score: int) -> Level:
    if score >= 70:
        return Level.CRITICAL
    if score >= 40:
        return Level.HIGH
    if score >= 20:
        return Level.MEDIUM
    return Level.LOW


def score_app(package: str, granted: set[str] | frozenset[str] | list[str]) -> AppRisk:
    """Score one app from its granted permissions. Score is capped at 100."""
    perms = set(granted)
    score = 0
    reasons: list[str] = []

    for perm, weight in sorted(WEIGHTS.items(), key=lambda kv: -kv[1]):
        if perm in perms:
            score += weight
            reasons.append(f"{perm.removeprefix(P)} granted (+{weight})")

    if perms & SMS_READ and INTERNET in perms:
        score += 15
        reasons.append("Can read SMS (one-time codes) and reach the internet (+15)")
    if P + "SYSTEM_ALERT_WINDOW" in perms and P + "BIND_ACCESSIBILITY_SERVICE" in perms:
        score += 25
        reasons.append("Overlay plus accessibility: a pattern used by banking trojans (+25)")
    if {P + "RECORD_AUDIO", P + "CAMERA", P + "ACCESS_BACKGROUND_LOCATION"} <= perms:
        score += 10
        reasons.append("Microphone, camera and background location together (+10)")

    score = min(score, 100)
    return AppRisk(package=package, score=score, level=_level(score), reasons=reasons)
