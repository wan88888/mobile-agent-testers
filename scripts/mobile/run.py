"""Explore one explicitly selected emulator and keep the model separate from the build and scoring workspace."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from agents import Mission, MobileSession, execute, preflight
from agents.selection import select_model
import color_filter

SCRIPTS = Path(__file__).resolve().parents[1]
ROOT = SCRIPTS.parent


def blind_prompt(platform, persona, settings):
    return (f"You are a QA tester. Platform: {platform}. Persona: {persona['id']}, {persona['profile']} "
            f"Goal: {persona['goal']} Device settings: {settings}. Explore the open app as a new user. "
            "Start with observe. Use only the provided device tools. After each action inspect the new image "
            "and visible elements. Try normal use and edge cases; verify suspected problems by repeating them. "
            "Use synthetic data only. Exercise the main user journey; budget roughly 22 actions, at most 35. "
            "Finish by submitting a Markdown report with device, numbered screenshots, steps, actual and expected "
            "behavior, severity and persona score (0 to 10, also used in the structured result). For structured issues supply title, severity, screen and screens "
            "(two-digit screenshot IDs). Report only observed problems. You may report no issues.")


def cli(*argv, env=None, timeout=90):
    return subprocess.run(argv, env=env, check=True, timeout=timeout, capture_output=True,
                          encoding="utf-8", errors="replace").stdout.strip()


def check_apk(apk, package):
    tool = shutil.which("aapt2")
    if not tool:
        sdk = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or "/nonexistent")
        versions = [p for p in (sdk / "build-tools").glob("*/aapt2")
                    if re.fullmatch(r"\d+(?:\.\d+)*", p.parent.name)]
        if versions:
            tool = str(max(versions, key=lambda p: tuple(map(int, p.parent.name.split(".")))))
    if not tool:
        raise ValueError("aapt2 is required to verify the APK package before installing")
    identity = re.search(r"^package: name='([^']+)'", cli(tool, "dump", "badging", str(apk)), re.MULTILINE)
    if not identity or identity[1] != package:
        raise ValueError("APK package does not match --app-id")


def android_prepare(serial, package, persona, apk):
    if not re.fullmatch(r"emulator-[0-9]+", serial):
        raise ValueError("Android requires an explicit emulator serial; physical devices are not supported")
    adb = shutil.which("adb")
    if not adb:
        raise ValueError("adb not found")
    def device(*args):
        return cli(adb, "-s", serial, *args)
    if device("shell", "getprop", "ro.kernel.qemu") != "1":
        raise ValueError("target is not an emulator")
    if apk:
        artifact = Path(apk).resolve(strict=True)
        check_apk(artifact, package)
        device("install", "-r", str(artifact))
    if not device("shell", "pm", "path", package).startswith("package:"):
        raise ValueError("app not installed")
    if device("shell", "pm", "clear", package) != "Success":
        raise ValueError("could not reset the selected package")
    requested = persona["device"]
    device("shell", "settings", "put", "system", "font_scale", str(requested.get("font_scale", 1.0)))
    device("shell", "cmd", "uimode", "night", "yes" if requested.get("theme") == "dark" else "no")
    resolved = device("shell", "cmd", "package", "resolve-activity", "--brief", "-a", "android.intent.action.MAIN",
                      "-c", "android.intent.category.LAUNCHER", "-p", package).splitlines()
    if not resolved or not re.fullmatch(re.escape(package) + r"/[A-Za-z0-9_.]+", resolved[-1]):
        raise ValueError("could not resolve target launcher activity")
    component = resolved[-1]
    device("shell", "am", "start", "-W", "-n", component)
    time.sleep(2)
    locale = device("shell", "getprop", "persist.sys.locale") or device("shell", "getprop", "ro.product.locale")
    settings = {"serial": serial, "api": device("shell", "getprop", "ro.build.version.sdk"),
                "locale": locale, "requested_locale": persona["locale"],
                "font_scale": device("shell", "settings", "get", "system", "font_scale"),
                "theme": device("shell", "cmd", "uimode", "night"), "display": device("shell", "wm", "size")}
    return {"ECR_REAL_ADB": str(Path(adb).resolve()), "ANDROID_SERIAL": serial, "APP_ID": package, "APP_COMPONENT": component}, settings


def run(args):
    if not args.fresh or not args.out or not args.device or not args.app_id or not args.persona or args.prompt:
        raise ValueError("use --fresh --out NEW_DIR --device ID --app-id PACKAGE --persona ID; no custom prompt")
    pattern = (r"[A-Za-z][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)+" if args.platform == "ios" else
               r"[A-Za-z][\w]*(?:\.[A-Za-z][\w]*)+")
    if not re.fullmatch(pattern, args.app_id, re.ASCII):
        raise ValueError("invalid package")
    if (args.platform == "ios" and args.apk) or (args.platform == "android" and args.app):
        raise ValueError("use --apk for Android and --app for iOS")
    personas = json.loads((ROOT / "personas.json").read_text())
    persona = next((p for p in personas if p["id"] == args.persona and p["platform"] == args.platform), None)
    if persona is None:
        raise ValueError("unknown persona for platform")
    selected = select_model(args.model)
    preflight(selected, args.auth)
    out = Path(args.out).resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    folder = out / "results" / persona["id"]
    folder.mkdir(parents=True)
    status = {"engine": selected.engine, "model": selected.model, "provider": selected.provider, "platform": args.platform, "status": "setup_error"}
    def interrupt(*_):
        raise KeyboardInterrupt()
    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        with tempfile.TemporaryDirectory(prefix="mat-device-") as scratch:
            if args.platform == "android":
                device_env, settings = android_prepare(args.device, args.app_id, persona, args.apk)
            else:
                from .ios import ios_prepare
                device_env, settings = ios_prepare(args.device, args.app_id, persona, args.app)
            selected_filter = color_filter.resolve(persona["device"].get("color_filter") or "")
            if selected_filter:
                device_env["COLOR_FILTER"] = settings["color_filter"] = selected_filter
            manifest = {"platform": args.platform, "persona": persona["id"], "app_id": args.app_id, "device": settings}
            if args.apk:
                manifest["apk_sha256"] = hashlib.sha256(Path(args.apk).read_bytes()).hexdigest()
            (folder / "device.json").write_text(json.dumps(manifest, indent=2))
            prompt = blind_prompt(args.platform, persona, settings)
            (out / "mission.txt").write_text(prompt)
            status = execute(Mission(args.platform, args.model, prompt),
                             MobileSession(folder, args.auth, dict(device_env, RUNNER_TEMP=scratch)))
        status["platform"] = args.platform
        reports = [folder / f for f in ("report.md", "findings.json")]
        audit = folder.parent / "tool-audit.jsonl"
        permitted = [json.loads(line) for line in audit.read_text().splitlines()] if audit.is_file() else []
        if status["status"] == "completed":
            confirmed = all(r.is_file() and r.stat().st_size for r in reports) and any(
                r["allowed"] and r["tool"] == "mcp__mobile_" + args.platform + "__finish" for r in permitted)
            status["status"] = "finished" if confirmed else "incomplete_report"
        if args.platform == "android":
            cli(sys.executable, str(SCRIPTS / "ecr_trace.py"), str(folder), "--persona", persona["id"],
                "--app-id", args.app_id, "--personas", str(ROOT / "personas.json"), "--visible-only", "--model", selected.model)
        status["screenshots"] = len(list(folder.glob("[0-9][0-9].png")))
        status["trace"] = (folder / "trace.json").is_file()
        if args.platform == "android" and not status["trace"] and status["status"] == "finished":
            status["status"] = "incomplete_trace"
        if status["status"] == "finished":
            evidence = [out / "mission.txt", audit, folder.parent / "agent-events.jsonl"] + [p for p in folder.iterdir() if p.is_file()]
            (out / "sealed-evidence.json").write_text(json.dumps({
                p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(evidence) if p.is_file()}, indent=2))
    except KeyboardInterrupt:
        status["status"] = "cancelled"
    finally:
        (folder.parent / "agent-run.json").write_text(json.dumps(status, indent=2))
        signal.signal(signal.SIGTERM, previous)
    print(f"{args.platform}: {status['status']} ({out})")
    return 0 if status["status"] == "finished" else 1
