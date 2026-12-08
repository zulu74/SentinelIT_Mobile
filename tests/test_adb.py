import pytest

from sentinel_mobile import parse_accessibility_services, parse_dumpsys_permissions, parse_package_list
from sentinel_mobile.adb import collect

DUMPSYS = """
Packages:
  Package [com.example.app] (abc123):
    requested permissions:
      android.permission.INTERNET
      android.permission.CAMERA
    install permissions:
      android.permission.INTERNET: granted=true
    User 0: ceDataInode=1 installed=true
      runtime permissions:
        android.permission.CAMERA: granted=true, flags=[ USER_SET]
        android.permission.READ_CONTACTS: granted=false, flags=[ USER_SET]
        com.vendor.permission.CUSTOM_THING: granted=true
"""


def test_parse_dumpsys_only_granted():
    assert parse_dumpsys_permissions(DUMPSYS) == {
        "android.permission.INTERNET",
        "android.permission.CAMERA",
        "com.vendor.permission.CUSTOM_THING",
    }


def test_parse_package_list_drops_junk_and_dedupes():
    out = (
        "package:com.a.b\npackage:/data/app/x.apk=com.c.d\n"
        "package:bad name; rm -rf\nnoise\npackage:com.a.b\n"
    )
    assert parse_package_list(out) == ["com.a.b", "com.c.d"]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("null\n", []),
        ("", []),
        ("com.a/com.a.Svc\n", ["com.a/com.a.Svc"]),
        ("com.a/com.a.Svc:com.b/com.b.Svc", ["com.a/com.a.Svc", "com.b/com.b.Svc"]),
    ],
)
def test_parse_accessibility(text, expected):
    assert parse_accessibility_services(text) == expected


def test_collect_uses_runner_without_shell():
    calls = []

    def fake(args):
        calls.append(args)
        if args[:4] == ["shell", "pm", "list", "packages"]:
            return "package:com.example.app\n"
        if args[:3] == ["shell", "dumpsys", "package"]:
            return DUMPSYS
        return "null"

    apps, services = collect(fake)
    assert list(apps) == ["com.example.app"] and services == []
    assert all(isinstance(a, list) for a in calls)
