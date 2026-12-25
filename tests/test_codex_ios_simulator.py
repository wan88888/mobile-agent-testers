"""Opt-in real iOS Simulator, screenshots, coordinates, and foreground denial without a model."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from mobile.ios import ios_prepare
from mobile.ios_client import IOS


@unittest.skipUnless(os.environ.get("CODEX_IOS_TEST_UDID"), "requires a dedicated booted Simulator, AXe, Pillow and Xcode")
class Simulator(unittest.TestCase):
    def test_screenshot_gesture_and_wrong_foreground(self):
        from PIL import Image
        serial = os.environ["CODEX_IOS_TEST_UDID"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            app = path / "Probe.app"
            app.mkdir()
            bundle = "org.mobileagenttesters.IntegrationProbe"
            info = dict(CFBundleIdentifier=bundle, CFBundleExecutable="Probe", CFBundleName="Probe",
                        CFBundlePackageType="APPL", CFBundleVersion="1", CFBundleShortVersionString="1.0",
                        MinimumOSVersion="15.1", CFBundleSupportedPlatforms=["iPhoneSimulator"],
                        UIDeviceFamily=[1,2], UILaunchScreen={})
            (app / "Info.plist").write_bytes(plistlib.dumps(info))
            sdk = subprocess.check_output(["xcrun","--sdk","iphonesimulator","--show-sdk-path"], text=True).strip()
            arch = os.uname().machine
            subprocess.run(["xcrun","clang","-target",arch + "-apple-ios15.1-simulator","-isysroot",sdk,
                            "-framework","UIKit","-framework","Foundation","-fobjc-arc",
                            str(Path(__file__).parent / "fixtures/ios-probe/App.m"),"-o", str(app / "Probe")], check=True)
            outside = path / "Other.app"
            shutil.copytree(app, outside)
            other_id = bundle + "Other"
            (outside / "Info.plist").write_bytes(plistlib.dumps(dict(info, CFBundleIdentifier=other_id)))
            sim = ["xcrun", "simctl"]
            try:
                env, _ = ios_prepare(serial, bundle, {"device": {}, "locale": "en"}, app)
                with patch.dict(os.environ, env):
                    device = IOS(path)
                    device.capture("01")
                    device.action("tap", (130,160))
                    device.capture("02")
                    def button_pixels(n):
                        with Image.open(path / (n + ".png")) as frame:
                            return frame.crop((25,110,265,205)).tobytes()
                    self.assertNotEqual(button_pixels("01"), button_pixels("02"))
                    subprocess.run(sim + ["install",serial,str(outside)],check=True)
                    subprocess.run(sim + ["launch","--terminate-running-process",serial,other_id],check=True,capture_output=True)
                    time.sleep(1)
                    with self.assertRaisesRegex(ValueError, "not in front"):
                        device.action("tap",(130,160))
                    with self.assertRaisesRegex(ValueError, "not in front"):
                        device.capture("03")
                    self.assertFalse((path / "03.png").exists())
                    device.action("relaunch",())
                    device.capture("04")
                    self.assertEqual(button_pixels("01"), button_pixels("04"))
            finally:
                for name in (bundle,other_id):
                    subprocess.run(sim + ["uninstall",serial,name],capture_output=True)
