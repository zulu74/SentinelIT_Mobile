"""Usage:
    python -m sentinel_mobile scan --adb [--serial SERIAL]   # a USB-debugging phone
    python -m sentinel_mobile scan --json apps.json          # {"com.pkg": ["android.permission.X"]}
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .adb import adb_runner, collect
from .risk import score_app


def main(argv: list[str] | None = None, runner=None) -> int:
    p = argparse.ArgumentParser(prog="sentinel_mobile", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="score apps by granted permissions")
    src = s.add_mutually_exclusive_group(required=True)
    src.add_argument("--adb", action="store_true", help="read from a connected device")
    src.add_argument("--json", help="read permissions from a JSON file")
    s.add_argument("--serial", help="adb device serial")
    s.add_argument("--min-score", type=int, default=0, help="hide apps below this score")
    s.add_argument("--output", choices=["text", "json"], default="text")
    a = p.parse_args(argv)

    services: list[str] = []
    if a.adb:
        apps, services = collect(runner or adb_runner(a.serial))
    else:
        raw = json.loads(Path(a.json).read_text(encoding="utf-8"))
        apps = {k: set(v) for k, v in raw.items()}

    results = sorted((score_app(k, v) for k, v in apps.items()), key=lambda r: (-r.score, r.package))
    results = [r for r in results if r.score >= a.min_score]

    if a.output == "json":
        json.dump(
            {
                "accessibility_services": services,
                "apps": [
                    {"package": r.package, "score": r.score, "level": r.level.value, "reasons": r.reasons}
                    for r in results
                ],
            },
            sys.stdout,
            indent=2,
        )
        print()
        return 0

    for r in results:
        print(f"{r.level.value:<8} {r.score:>3}  {r.package}")
        for reason in r.reasons:
            print(f"           - {reason}")
    if services:
        print("\nEnabled accessibility services (review each one):")
        for svc in services:
            print(f"  - {svc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
