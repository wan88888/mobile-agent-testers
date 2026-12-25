import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import ecr_trace
from agents import codex
from mobile.run import android_prepare, blind_prompt
from mobile.tools import Android, save_report


class AndroidAdapter(unittest.TestCase):
    def test_device_scope_and_config_secrets(self):
        with self.assertRaisesRegex(ValueError, "emulator serial"):
            android_prepare("usb-001", "com.example.tinytodo", {}, None)
        env = {"RUNNER_TEMP": "/tmp/run", "ANDROID_SERIAL": "emulator-5574", "APP_ID": "org.test", "APP_COMPONENT": "org.test/.Main",
               "ECR_REAL_ADB": "/opt/tools/adb", "COLOR_FILTER": "deuteranopia", "GITHUB_TOKEN": "private-sentinel", "CODEX_API_KEY": "other-sentinel"}
        cfg = codex.config(Path("/tmp/worker"), Path("/tmp/results/p"), env, "android")
        self.assertIn("ANDROID_SERIAL=emulator-5574", cfg)
        self.assertIn("COLOR_FILTER=deuteranopia", cfg)
        self.assertNotIn("sentinel", cfg)
        self.assertNotIn("mobile_web", cfg)
        with tempfile.TemporaryDirectory() as tmp:
            for tool, allow in (("mcp__mobile_android__tap", True), ("mcp__mobile_web__tap", False),
                                ("mcp__mobile_android__shell", False), ("Bash", False)):
                p = subprocess.run([sys.executable, "-I", str(SCRIPTS / "agents/tool_gate.py"),
                                    str(Path(tmp) / "audit"), "android"], input=json.dumps({"tool_name": tool}),
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode == 0, allow)

    def test_no_controls_outside_target_and_no_out_of_bounds_taps(self):
        device = Android.__new__(Android)
        device.size = (640, 1280)
        with patch.object(device, "foreground", return_value=False), patch.object(device, "run") as call:
            with self.assertRaisesRegex(ValueError, "not in front"):
                device.action("tap", (10, 10))
            call.assert_not_called()
        with patch.object(device, "foreground", return_value=True), patch.object(device, "run") as call:
            for args in ((-1, 10), (640, 100), (1, 1280)):
                with self.assertRaises(ValueError):
                    device.action("tap", args)
            call.assert_not_called()

    def test_index_counts_only_rows_maestro_can_see(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "01.xml"
            tree.write_text('<hierarchy><node bounds="[0,0][100,100]" package="org.test">'
                            '<node text="x" bounds="[0,0][0,0]"/><node text="x" bounds="[10,5][20,15]"/>'
                            '<node text="x" bounds="[10,20][20,30]"/></node></hierarchy>')
            lines = [f"0\tscreen\t{tree}\t100\t100", "0\tadb\tshell\tinput\ttap\t15\t25"]
            def index(visible):
                trace, _, _ = ecr_trace.build(lines, {"id": "p"}, "org.test", "2026-01-01", visible_only=visible)
                return trace["steps"][-1]["action"]["target"]["index"]
            self.assertEqual(index(True), 1)
            self.assertEqual(index(False), 2)  # legacy compilation stays unchanged

    def test_touch_under_keyboard_is_not_sent_or_recorded(self):
        device = Android.__new__(Android)
        state = "InsetsSource type=ITYPE_IME frame=[0,400][800,900] visibleFrame=[0,400][800,900] visible=true"
        with patch.object(device, "run", return_value=state):
            device.require_app_points((3, 300))
            for args in ((3, 400), (4, 250, 5, 850)):
                with self.assertRaisesRegex(ValueError, "keyboard"):
                    device.require_app_points(args)

    def test_missing_evidence_cannot_be_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            issue = dict(title="Example", severity="major", screen="Page", screens=["99"])
            with self.assertRaises(ValueError):
                save_report(Path(tmp), {"01", "02"}, "Test report with an observation and expected behavior", 5, [issue])
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_prompt_has_only_persona_and_mission(self):
        p = blind_prompt("android", dict(id="anna", profile="QA", goal="Create an item"), {"api": "30"})
        self.assertIn("Create an item", p)
        self.assertNotRegex(p, r"(?i)BUGS\.md|demo-app|trace\.json|traces/|App\.js")


class IOSAdapter(unittest.TestCase):
    def test_refuse_device_bundle_wrong_bundle_and_system_app(self):
        from mobile.ios import check_app
        import plistlib
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / "Tiny.app"
            app.mkdir()
            for bundle, expected, platforms in (("org.test", "org.test", ["iPhoneOS"]),
                                               ("org.test", "org.other", ["iPhoneSimulator"]),
                                               ("com.apple.test", "com.apple.test", ["iPhoneSimulator"])):
                (app / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle,
                                                                "CFBundleSupportedPlatforms": platforms}))
                with self.assertRaises(ValueError):
                    check_app(app, expected)

    def test_only_scoped_bridge_in_ios_mcp_environment(self):
        cfg = codex.config(Path("/tmp/worker"), Path("/tmp/results/p"),
                           {"RUNNER_TEMP": "/tmp/tmpdir", "IOS_AXE": "/tmp/axe", "UDID": "known-sim", "APP_ID": "org.test",
                            "OPENAI_API_KEY": "private-sentinel"}, "ios")
        self.assertIn("UDID=known-sim", cfg)
        for name in ("private-sentinel", "mobile_android", "mobile_web", "ECR_REAL_ADB"):
            self.assertNotIn(name, cfg)
