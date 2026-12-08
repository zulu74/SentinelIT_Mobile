"""Parsers for `adb shell` output, plus a safe runner.

Parsing is separate from running so it can be tested with saved output.
"""
from __future__ import annotations

import re
import subprocess
from collections.abc import Callable

PACKAGE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
_PERM_LINE = re.compile(r"^\s+([A-Za-z0-9_.]+\.permission\.[A-Z0-9_]+):\s+granted=(true|false)")


def parse_package_list(output: str) -> list[str]:
    """Parse `pm list packages` output ('package:com.example.app'). Invalid names are dropped."""
    names = []
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("package:"):
            name = line[len("package:"):].split("=")[-1].strip()
            if PACKAGE_RE.match(name):
                names.append(name)
    return sorted(set(names))


def parse_dumpsys_permissions(output: str) -> set[str]:
    """Return permissions with granted=true from `dumpsys package <pkg>` output.

    Limitation: special access such as SYSTEM_ALERT_WINDOW is controlled by app-ops
    and is not shown as `granted=` here, so it must be checked separately.
    """
    granted = set()
    for line in output.splitlines():
        m = _PERM_LINE.match(line)
        if m and m.group(2) == "true":
            granted.add(m.group(1))
    return granted


def parse_accessibility_services(output: str) -> list[str]:
    """Parse `settings get secure enabled_accessibility_services` ('a/b.C:d/e.F' or 'null')."""
    text = output.strip()
    if not text or text == "null":
        return []
    return [part for part in text.split(":") if "/" in part]


Runner = Callable[[list[str]], str]


def adb_runner(serial: str | None = None, timeout: int = 30) -> Runner:
    """Build a runner that calls adb with an argument list (never through a shell)."""
    base = ["adb"] + (["-s", serial] if serial else [])

    def run(args: list[str]) -> str:
        done = subprocess.run(  # noqa: S603  (fixed argv, no shell)
            base + args, capture_output=True, text=True, timeout=timeout, check=True
        )
        return done.stdout

    return run


def collect(run: Runner) -> tuple[dict[str, set[str]], list[str]]:
    """Return ({package: granted_permissions}, enabled_accessibility_services)."""
    packages = parse_package_list(run(["shell", "pm", "list", "packages", "-3"]))
    apps = {pkg: parse_dumpsys_permissions(run(["shell", "dumpsys", "package", pkg])) for pkg in packages}
    services = parse_accessibility_services(
        run(["shell", "settings", "get", "secure", "enabled_accessibility_services"])
    )
    return apps, services
