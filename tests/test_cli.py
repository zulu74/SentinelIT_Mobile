import json

from sentinel_mobile.cli import main


def test_scan_json_text(tmp_path, capsys):
    f = tmp_path / "apps.json"
    f.write_text(json.dumps({"com.a": ["android.permission.CAMERA"], "com.b": []}))
    assert main(["scan", "--json", str(f)]) == 0
    out = capsys.readouterr().out
    assert "com.a" in out and out.index("com.a") < out.index("com.b")


def test_scan_json_output_and_min_score(capsys):
    assert main(["scan", "--json", "examples/apps.json", "--output", "json", "--min-score", "20"]) == 0
    data = json.loads(capsys.readouterr().out)
    pkgs = [a["package"] for a in data["apps"]]
    assert pkgs == ["com.example.vpnfree"]


def test_scan_adb_with_fake_runner(capsys):
    def fake(args):
        if "packages" in args:
            return "package:com.example.app\n"
        if "dumpsys" in args:
            return (
                "      android.permission.READ_SMS: granted=true\n"
                "      android.permission.INTERNET: granted=true\n"
            )
        return "com.x/com.x.Svc"

    assert main(["scan", "--adb"], runner=fake) == 0
    out = capsys.readouterr().out
    assert "com.example.app" in out and "com.x/com.x.Svc" in out
