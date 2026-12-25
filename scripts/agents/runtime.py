"""Shared stdio bridge and process supervision for isolated CLI runs."""
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

SCRIPTS = Path(__file__).resolve().parents[1]


def bridge_command(work, out, browser_env, platform, audit=False):
    # Pass only the environment needed by the selected device bridge.
    if platform == "web":
        bridge_env = {"WEB_PORT": browser_env["WEB_PORT"]}
        script = SCRIPTS / "web/prototype/tools.py"
    elif platform == "ios":
        bridge_env = {k: browser_env[k] for k in ("IOS_AXE", "UDID", "APP_ID")}
        script = SCRIPTS / "mobile/tools.py"
    elif platform == "android":
        bridge_env = {k: browser_env[k] for k in ("ECR_REAL_ADB", "ANDROID_SERIAL", "APP_ID", "APP_COMPONENT")}
        script = SCRIPTS / "mobile/tools.py"
    else:
        raise ValueError("unknown bridge platform")
    if platform in ("ios", "android") and browser_env.get("COLOR_FILTER"):
        from color_filter import resolve
        bridge_env["COLOR_FILTER"] = resolve(browser_env["COLOR_FILTER"])
    bridge_env["PROGRESS_LOG"] = str(out.parent / "bridge-progress.jsonl")
    if os.environ.get("LOOP_LIMIT", "").isdigit():
        bridge_env["LOOP_LIMIT"] = os.environ["LOOP_LIMIT"]
    if audit:
        bridge_env["MAT_AUDIT"] = str(out.parent / "tool-audit.jsonl")
    return ["/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "HOME=" + str(work), "RUNNER_TEMP=" + browser_env["RUNNER_TEMP"],
            *(k + "=" + v for k, v in bridge_env.items()), sys.executable, "-I", str(script), str(out)]


def stop_group(proc):
    # A leader may have exited before its transports or their children.
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        for _ in range(20):
            proc.poll()
            time.sleep(0.05)
            os.killpg(proc.pid, 0)
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except PermissionError:
        # macOS can leave a protected system helper as the only member after
        # the CLI exits. Do not turn the completed run into a cleanup error.
        if proc.poll() is None:
            raise
    proc.wait()


def classify_error(text):
    text = text.lower()
    for reason, pattern in (("auth", r"unauthorized|invalid api key|not logged in|401 unauthorized"),
                            ("credit", r"insufficient_quota|billing|insufficient credit"),
                            ("rate_limit", r"rate limit|too many requests|429 too many"),
                            ("network_error", r"failed to connect|connection refused|error sending request"),
                            ("usage_limit", r"usage limit|usage_limit_reached")):
        if re.search(pattern, text):
            return reason
    return "turn_failed"


def supervise(argv, work, env, out, prompt, timeout, idle, parse_events):
    audit = out.parent / "tool-audit.jsonl"
    stream, errors = out.parent / "agent-events.jsonl", out.parent / "agent-errors.txt"
    with stream.open("xb") as stdout, errors.open("xb") as stderr:
        proc = subprocess.Popen(argv, cwd=work, env=env, stdin=subprocess.PIPE, stdout=stdout,
                                stderr=stderr, start_new_session=True)
        reason = None
        start = last = time.monotonic()
        size = 0
        try:
            if prompt:
                proc.stdin.write(prompt.encode())
            proc.stdin.close()
            while proc.poll() is None:
                now = time.monotonic()
                total = stream.stat().st_size
                if audit.exists():
                    total += audit.stat().st_size
                if total != size:
                    last, size = now, total
                if now - start > timeout or now - last > idle:
                    reason = "timeout" if now - start > timeout else "idle_timeout"
                    break
                time.sleep(.2)
        finally:
            stop_group(proc)
    with stream.open("rb") as f:
        status, usage, calls = parse_events(f)
    if proc.returncode and status in ("completed", "incomplete"):
        hint = classify_error(errors.read_text(errors="replace")[-8192:])
        status = "cli_error" if hint == "turn_failed" else hint
    return {"status": reason or status, "exit_code": proc.returncode,
            "seconds": round(time.monotonic() - start, 2), "usage": usage, "calls": calls}
