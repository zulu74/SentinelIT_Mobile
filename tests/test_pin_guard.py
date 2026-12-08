import pytest

from sentinel_mobile import PinGuard


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def make():
    clock = Clock()
    g = PinGuard(clock)
    g.set_secret("correct horse battery")
    return g, clock


def test_correct_secret_and_wrong_secret():
    g, _ = make()
    assert g.verify("correct horse battery").ok
    r = g.verify("nope nope nope")
    assert not r.ok and r.reason == "wrong secret"


def test_short_secret_rejected():
    with pytest.raises(ValueError):
        PinGuard().set_secret("short")


def test_no_secret_set():
    assert PinGuard().verify("anything").reason == "no secret set"


def test_lockout_after_three_failures_and_backoff():
    g, clock = make()
    for _ in range(2):
        assert g.verify("bad bad bad").locked_for == 0
    r = g.verify("bad bad bad")
    assert r.locked_for == 30
    # While locked even the right secret is refused (no hashing, no oracle).
    assert g.verify("correct horse battery") .reason == "locked"
    clock.t += 31
    assert g.verify("bad bad bad").locked_for == 60   # doubles
    clock.t += 61
    assert g.verify("bad bad bad").locked_for == 120


def test_backoff_is_capped():
    g, clock = make()
    for _ in range(30):
        clock.t += 10_000
        r = g.verify("bad bad bad")
    assert r.locked_for == 900


def test_success_resets_failures():
    g, clock = make()
    g.verify("bad bad bad")
    g.verify("bad bad bad")
    assert g.verify("correct horse battery").ok and g.failures == 0


def test_round_trip_and_unique_salts():
    g, _ = make()
    again = PinGuard.from_dict(g.to_dict())
    assert again.verify("correct horse battery").ok
    other = PinGuard()
    other.set_secret("correct horse battery")
    assert other.to_dict()["salt"] != g.to_dict()["salt"]
    assert "correct" not in str(g.to_dict())
