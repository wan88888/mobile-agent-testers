"""A single Simulator and one AXe UI session. Only the host prepares the application."""
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import time
import uuid



def command(*args, timeout=90):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=timeout).stdout.strip()


def check_app(app, bundle):
    app = Path(app).resolve(strict=True)
    with (app / "Info.plist").open("rb") as file:
        info = plistlib.load(file)
    if (app.suffix != ".app" or bundle.startswith("com.apple.")
            or info.get("CFBundleIdentifier") != bundle or "iPhoneSimulator" not in info.get("CFBundleSupportedPlatforms", [])):
        raise ValueError("expected a matching simulator .app, not a device or system app")
    return app


def ios_prepare(serial, bundle, persona, app):
    udid = str(uuid.UUID(serial)).upper()
    if not app:
        raise ValueError("--app SIMULATOR.app is required for a fresh iOS session")
    axe = shutil.which("axe")
    if not axe or command(axe, "--version") != "v2.2.0":
        raise ValueError("this iOS bridge requires AXe v2.2.0")
    artifact = check_app(app, bundle)
    def sim(*args):
        return command("/usr/bin/xcrun", "simctl", *args)
    devices = json.loads(sim("list", "devices", "-j"))["devices"]
    selected = [(rt, d) for rt, values in devices.items() for d in values if d["udid"] == udid and d["state"] == "Booted"
                and d.get("isAvailable") and ".SimRuntime.iOS-" in rt]
    if len(selected) != 1:
        raise ValueError("iOS requires an explicit booted iOS Simulator UDID")
    runtime, info = selected[0]
    # Missing app is normal on the first run. An uninstall failure is not.
    installed = subprocess.run(["/usr/bin/xcrun", "simctl", "get_app_container", udid, bundle], capture_output=True)
    if installed.returncode == 0:
        sim("uninstall", udid, bundle)
    sim("install", udid, str(artifact))
    settings = persona["device"]
    sim("ui", udid, "appearance", settings.get("theme", "light"))
    sim("ui", udid, "content_size", settings.get("text_size", "large"))
    locale = sim("spawn", udid, "defaults", "read", "NSGlobalDomain", "AppleLocale")
    meta = {"udid": udid, "name": info["name"], "model": info.get("deviceTypeIdentifier", info["name"]), "runtime": runtime.split(".")[-1], "locale": locale,
            "requested_locale": persona["locale"], "theme": sim("ui", udid, "appearance"),
            "text_size": sim("ui", udid, "content_size")}
    sim("launch", "--terminate-running-process", udid, bundle)
    time.sleep(2)
    return {"IOS_AXE": str(Path(axe).absolute()), "UDID": udid, "APP_ID": bundle}, meta
