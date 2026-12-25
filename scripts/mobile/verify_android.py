"""Verify a recorded Android run without an agent or login. Returns nonzero unless the full trace replays."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import dashboard
import ecr_trace


def verify(run_dir, persona, ecr):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", persona):
        raise ValueError("invalid persona")
    folder = run_dir / "results" / persona
    manifest = json.loads((folder / "device.json").read_text())
    serial = manifest["device"]["serial"]
    if manifest["platform"] != "android" or not re.fullmatch(r"emulator-[0-9]+", serial):
        raise ValueError("not an Android emulator run")
    metadata = run_dir if (run_dir / "sealed-evidence.json").is_file() else run_dir / "results/run-metadata"
    for rel, expected in json.loads((metadata / "sealed-evidence.json").read_text()).items():
        path = ((metadata if rel == "mission.txt" else run_dir) / rel).resolve()
        if run_dir not in path.parents or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("sealed exploration evidence changed")
    trace_file = folder / "trace.json"
    trace = json.loads(trace_file.read_text())
    steps = trace["steps"]
    if len(steps) < 2 or steps[0]["action"].get("appId") != manifest["app_id"]:
        raise ValueError("trace does not belong to the selected app")
    proofs = {"trace_sha256": hashlib.sha256(trace_file.read_bytes()).hexdigest(), "steps": len(steps)}
    data = dashboard.load_run([run_dir])
    seen = next(p for p in data["personas"] if p["key"].split("/")[-1] == persona)
    screens = set(seen["screens"])
    pngs = {p.stem for p in folder.glob("[0-9][0-9].png")}
    if screens != pngs or any(not (folder / (name + ".png")).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
                              or not ecr_trace.read_screen(folder / (name + ".xml")) for name in pngs):
        raise ValueError("Dashboard frames, PNGs and UI trees do not match")
    issues = json.loads((folder / "findings.json").read_text())["issues"]
    if len(screens) < 2 or not (folder / "report.md").is_file() or any(
            not issue["screens"] or not set(issue["screens"]).issubset(screens) for issue in issues):
        raise ValueError("missing report or screenshot evidence")
    proofs.update(screens=len(screens), dashboard_groups=len(data["groups"]), issues=len(issues))
    with tempfile.TemporaryDirectory(prefix="mat-replay-") as tmp:
        # No inherited PATH, model credentials or shared Codex/Claude home. Bind Maestro as well as adb.
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        for name in ("adb", "node", "maestro"):
            binary = shutil.which(name)
            if not binary:
                raise ValueError(f"{name} not found")
            if name == "maestro":
                wrapped = bin_dir / name
                wrapped.write_text('#!/bin/sh\nexec ' + shlex.quote(binary) + ' --device "$ANDROID_SERIAL" "$@"\n')
                wrapped.chmod(0o700)
            else:
                (bin_dir / name).symlink_to(Path(binary).resolve())
        env = {k: os.environ[k] for k in ("ANDROID_HOME", "JAVA_HOME", "LANG") if k in os.environ}
        env.update(PATH=str(bin_dir) + ":" + os.defpath, HOME=tmp, ANDROID_SERIAL=serial,
                   MAESTRO_CLI_NO_ANALYTICS="1", MAESTRO_NO_ANALYTICS="1")
        if subprocess.check_output(["adb", "shell", "getprop", "ro.kernel.qemu"], env=env).strip() != b"1":
            raise ValueError("recorded emulator is not connected")
        if manifest.get("apk_sha256"):
            package = manifest["app_id"]
            if not re.fullmatch(r"[A-Za-z][\w]*(?:\.[A-Za-z][\w]*)+", package, re.ASCII):
                raise ValueError("invalid package in manifest")
            paths = subprocess.check_output(["adb", "shell", "pm", "path", package], env=env, text=True).splitlines()
            if len(paths) != 1 or not re.fullmatch(r"package:/[a-zA-Z0-9/_.+=~-]+", paths[0]):
                raise ValueError("cannot verify installed base APK")
            installed = subprocess.check_output(["adb", "shell", "sha256sum", paths[0][8:]], env=env, text=True)
            if installed.split()[0] != manifest["apk_sha256"]:
                raise ValueError("installed APK differs from the exploration build")
        subprocess.run([sys.executable, str(SCRIPTS / "ecr_replay.py"), str(folder), "--ecr", str(ecr),
                        "--persona", persona], env=env, check=True)
    result = json.loads((folder / "replay.json").read_text())
    proofs["replay"] = result["status"]
    proofs["fresh_start"] = result.get("freshStart") is True
    proofs["same_trace"] = hashlib.sha256(trace_file.read_bytes()).hexdigest() == proofs["trace_sha256"]
    (folder / "acceptance.json").write_text(json.dumps(proofs, indent=2))
    return proofs["same_trace"] and proofs["fresh_start"] and result["steps"] == len(steps) and result["status"] == "pass"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--persona", required=True)
    parser.add_argument("--ecr", type=Path, required=True)
    args = parser.parse_args()
    sys.exit(0 if verify(args.run.resolve(), args.persona, args.ecr.resolve()) else 1)
