# SentinelIT Mobile: Android App Risk Analyzer

[![CI](https://github.com/zulu74/SentinelIT_Mobile/actions/workflows/ci.yml/badge.svg)](https://github.com/zulu74/SentinelIT_Mobile/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Dependencies](https://img.shields.io/badge/runtime%20dependencies-0-brightgreen)

Two small, tested building blocks for a mobile-security app, written in plain Python:

1. **Permission-risk scoring.** Reads what an Android app has actually been *granted* and ranks it, with reasons.
2. **PIN guard.** A passphrase check using scrypt, per-secret salts, constant-time comparison and exponential lockout.

> **Honest status:** this is an early project. There is **no Android app or user
> interface yet**, and nothing here blocks, quarantines or removes apps. It reports. An earlier
> version of this repository described a Kivy app that was never published; that
> description has been removed rather than left to mislead.

## Try it

```bash
git clone https://github.com/zulu74/SentinelIT_Mobile.git && cd SentinelIT_Mobile
python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"

python -m sentinel_mobile scan --json examples/apps.json   # works with no phone
python -m sentinel_mobile scan --adb --min-score 20        # a phone with USB debugging on
pytest -q                                                  # 25 tests, ~96% coverage
```

```
CRITICAL  71  com.example.vpnfree
           - BIND_ACCESSIBILITY_SERVICE granted (+25)
           - SYSTEM_ALERT_WINDOW granted (+15)
           - ACCESS_FINE_LOCATION granted (+6)
           - Overlay plus accessibility: a pattern used by banking trojans (+25)
LOW         6  com.example.flashlight
           - CAMERA granted (+6)
```

`--adb` needs [Android platform-tools](https://developer.android.com/tools/releases/platform-tools).
It runs `pm list packages -3` and `dumpsys package <pkg>` for each user-installed app. Commands are
passed as argument lists, never through a shell, and package names are validated first.
The tool also lists enabled accessibility services, which are a common abuse path.

## How scoring works

Each sensitive permission that is **granted** adds a weight (for example accessibility service +25,
device admin +20, SMS read +15, camera +6). Three combinations add more: SMS plus internet, overlay
plus accessibility, and microphone plus camera plus background location. Scores cap at 100 and map to
LOW (0-19), MEDIUM (20-39), HIGH (40-69), CRITICAL (70+). See [`risk.py`](src/sentinel_mobile/risk.py).

This is triage, not a verdict. A genuine banking app may read SMS. The score tells you where to look first.

**Known limits** (also in [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md)): special access such as
"draw over other apps" is controlled by app-ops and does not appear as a granted permission in
`dumpsys`, so it is under-reported; the weights are my judgement, not trained on data; static
permissions say nothing about runtime behaviour.

## PIN guard

```python
from sentinel_mobile import PinGuard
g = PinGuard()
g.set_secret("correct horse battery")      # min 8 characters
g.verify("wrong").ok                        # False; 3 failures lock for 30 s, doubling to 15 min
```

Replaces an earlier unsalted SHA-256 comparison. While locked, no hashing happens, so the lockout
cannot be used to burn CPU, and even the correct secret is refused until it expires.

## Roadmap

- Android front end (Kivy or native) that calls this core
- Read app-ops for overlay access
- Compare scores with Play Protect and a public malware-permission dataset to tune the weights

## Licence and security

MIT, see [LICENSE](LICENSE). Report vulnerabilities by email, see [SECURITY.md](SECURITY.md).
