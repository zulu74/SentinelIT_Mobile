import pytest

from sentinel_mobile import Level, score_app
from sentinel_mobile.risk import WEIGHTS

P = "android.permission."


def test_no_sensitive_permissions_is_low():
    r = score_app("com.example.notes", {P + "INTERNET"})
    assert (r.score, r.level, r.reasons) == (0, Level.LOW, [])


def test_overlay_plus_accessibility_is_critical_with_reasons():
    r = score_app("com.bad", {P + "SYSTEM_ALERT_WINDOW", P + "BIND_ACCESSIBILITY_SERVICE", P + "INTERNET"})
    assert r.level in {Level.HIGH, Level.CRITICAL}
    assert r.score == 15 + 25 + 25
    assert any("banking trojans" in x for x in r.reasons)


def test_sms_plus_internet_combination():
    with_net = score_app("a", {P + "READ_SMS", P + "INTERNET"})
    without = score_app("a", {P + "READ_SMS"})
    assert with_net.score == without.score + 15


def test_score_is_capped_at_100():
    everything = set(WEIGHTS) | {P + "INTERNET"}
    assert score_app("x", everything).score == 100


@pytest.mark.parametrize(
    "score_perms,level",
    [
        (set(), Level.LOW),
        ({P + "CAMERA", P + "READ_CONTACTS", P + "RECORD_AUDIO"}, Level.MEDIUM),  # 24
        ({P + "BIND_DEVICE_ADMIN", P + "READ_SMS", P + "SEND_SMS"}, Level.HIGH),  # 50
    ],
)
def test_levels(score_perms, level):
    assert score_app("x", score_perms).level == level


def test_input_is_not_mutated_and_order_is_irrelevant():
    perms = [P + "CAMERA", P + "READ_SMS"]
    a = score_app("x", perms)
    b = score_app("x", list(reversed(perms)))
    assert a == b and perms == [P + "CAMERA", P + "READ_SMS"]
