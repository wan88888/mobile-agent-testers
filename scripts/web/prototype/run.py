"""Host-side visual acceptance probe. The expected receipt never enters the model prompt or tool environment."""
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from agents import Mission, WebSession, execute
from agents.runtime import stop_group
from agents.selection import select_model
from .challenge import serve

ROOT = Path(__file__).resolve().parents[3]


def run(model, auth, destination, engine="codex"):
    selector = engine + ":" + model
    selected = select_model(selector)
    from importlib.util import find_spec
    if any(find_spec(p) is None for p in ("mcp", "playwright")):
        raise ValueError("install the Web prototype dependencies first (docs/codex-web.md)")
    out = Path(destination).resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    results = out / "results" / "amelie"
    results.mkdir(parents=True)
    account = next(p for p in json.loads((ROOT / "personas.json").read_text()) if p["id"] == "amelie")
    prompt = (f"You are the QA tester {account['id']}. Profile: {account['profile']}. "
              "Inspect the phone using the observe tool. Follow the on-screen instructions by calling tap "
              "with coordinates from the latest PNG. After the second correct tap read the receipt in the new PNG. "
              "Call finish with that exact receipt, an English Markdown QA report citing screenshot numbers, "
              "a score and an issues array. Do not invent issues. Then stop.")
    record = {"engine": engine, "model": selected.model, "provider": selected.provider, "auth": auth, "status": "setup_error"}
    previous = signal.getsignal(signal.SIGTERM)

    def interrupt(*_):
        raise KeyboardInterrupt()

    signal.signal(signal.SIGTERM, interrupt)
    try:
        with tempfile.TemporaryDirectory(prefix="mat-browser-") as tmp, serve() as (url, expected):
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            env = dict(PATH=os.defpath, HOME=str(Path.home()), RUNNER_TEMP=tmp, WEB_PORT=str(port),
                       WEB_DEVICE=account["device"]["emulate"], WEB_URL=url, LOCALE=account["locale"],
                       THEME=account["device"]["theme"])
            if os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
                env["PLAYWRIGHT_BROWSERS_PATH"] = os.environ["PLAYWRIGHT_BROWSERS_PATH"]
            with (out / "browser.log").open("wb") as log:
                proc = subprocess.Popen([sys.executable, str(ROOT / "scripts/web/browser.py"), "serve"],
                                        cwd=tmp, env=env, stdout=log, stderr=log, start_new_session=True)
                try:
                    keyfile = Path(tmp) / f"web-browser-{port}.key"
                    for _ in range(200):
                        if proc.poll() is not None:
                            raise ValueError("browser startup failed; see private browser.log")
                        if keyfile.exists():
                            break
                        time.sleep(.1)
                    else:
                        raise ValueError("browser readiness timed out")
                    record = execute(Mission("web", selector, prompt), WebSession(results, auth, env))
                    receipt = results / "receipt.txt"
                    if record["status"] == "completed":
                        audit = results.parent / "tool-audit.jsonl"
                        allowed = {json.loads(line)["tool"] for line in audit.read_text().splitlines()} if audit.exists() else set()
                        guarded = all("mcp__mobile_web__" + name in allowed for name in ("observe", "tap", "finish"))
                        images = sorted(results.glob("[0-9][0-9].png"))
                        record["screenshots"] = len(images)
                        record["distinct_frames"] = len({hashlib.sha256(p.read_bytes()).digest() for p in images})
                        ok = (receipt.exists() and receipt.read_text() == expected and
                              (results / "report.md").is_file() and (results / "findings.json").is_file())
                        record["status"] = "verified" if ok and guarded and record["distinct_frames"] >= 3 else "unverified_report"
                finally:
                    # Graceful shutdown lets Playwright reap the browser and its helper processes.
                    if proc.poll() is None and keyfile.exists():
                        try:
                            subprocess.run([sys.executable, str(ROOT / "scripts/web/browser.py"), "stop"],
                                           cwd=tmp, env=env, capture_output=True, timeout=4)
                            proc.wait(timeout=4)
                        except subprocess.TimeoutExpired:
                            pass
                    stop_group(proc)
    except OSError:
        if record["status"] == "verified":
            record["status"] = "cleanup_error"
        raise
    except KeyboardInterrupt:
        record["status"] = "cancelled"
    finally:
        signal.signal(signal.SIGTERM, previous)
        (out / "results/agent-run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"Web visual probe: {record['status']} ({out})")
    return 0 if record["status"] == "verified" else 1
