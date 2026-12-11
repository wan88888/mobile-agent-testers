"""Restricted non-interactive Codex engine for local Web and mobile QA (POSIX)."""
import json
import os
import re
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from .capabilities import TOOLS
from .selection import DEEPSEEK_MODEL, codex_key_name

SCRIPTS = Path(__file__).resolve().parents[1]
# Prototype capability contract, not a production minimum. Re-qualify the policy on CLI upgrades.
CLI_VERSION = "0.176.0-alpha.10"
DEEPSEEK_URL = "https://api.deepseek.com"
DISABLED = ("shell_tool", "unified_exec", "view_image", "apps", "plugins", "multi_agent_v2",
            "computer_use", "browser_use", "in_app_browser", "image_generation", "code_mode", "memories")


def config(work, out, browser_env, platform="web"):
    # Pass only the environment needed by the selected device bridge.
    tools = TOOLS[platform]
    server = "mobile_" + platform
    if platform == "web":
        bridge_env = {"WEB_PORT": browser_env["WEB_PORT"]}
        script = SCRIPTS / "web/prototype/tools.py"
    elif platform == "ios":
        bridge_env = {k: browser_env[k] for k in ("IOS_AXE", "UDID", "APP_ID")}
        script = SCRIPTS / "mobile/tools.py"
    else:
        bridge_env = {k: browser_env[k] for k in ("ECR_REAL_ADB", "ANDROID_SERIAL", "APP_ID", "APP_COMPONENT")}
        script = SCRIPTS / "mobile/tools.py"
    if platform in ("ios", "android") and browser_env.get("COLOR_FILTER"):
        from color_filter import resolve
        bridge_env["COLOR_FILTER"] = resolve(browser_env["COLOR_FILTER"])
    quote = json.dumps
    bridge = ["-i", "PATH=/usr/bin:/bin", "HOME=" + str(work), "RUNNER_TEMP=" + browser_env["RUNNER_TEMP"],
              *(k + "=" + v for k, v in bridge_env.items()), sys.executable, "-I", str(script), str(out)]
    hook = shlex.join([sys.executable, "-I", str(SCRIPTS / "agents/tool_gate.py"),
                       str(out.parent / "tool-audit.jsonl"), platform])
    grants = "".join(f'[mcp_servers.{server}.tools.{name}]\napproval_mode = "approve"\n' for name in tools)
    return f'''approval_policy = "never"
web_search = "disabled"
default_permissions = "probe"
project_doc_max_bytes = 0
[permissions.probe.filesystem]
":minimal" = "read"
[permissions.probe.network]
enabled = false
[shell_environment_policy]
inherit = "none"
[agents]
enabled = false
[skills]
include_instructions = false
[features]
''' + "".join(f"{key} = false\n" for key in DISABLED) + f'''
[mcp_servers.{server}]
command = "/usr/bin/env"
args = {quote(bridge)}
enabled_tools = {quote(tools)}
required = true
startup_timeout_sec = 30
{grants}
[[hooks.PreToolUse]]
[[hooks.PreToolUse.hooks]]
type = "command"
command = {quote(hook)}
onFailure = "block"
timeout = 5
'''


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


def deepseek_config():
    """Use a fixed Responses endpoint and a vision-capable catalog, scoped to this CLI process."""
    catalog = SCRIPTS / "agents/deepseek-models.json"
    return ('model_provider = "deepseek"\nmodel_reasoning_effort = "low"\n'
            + "model_catalog_json = " + json.dumps(str(catalog)) + "\n"), (
            '\n[model_providers.deepseek]\nname = "DeepSeek"\nwire_api = "responses"\n'
            'env_key = "DEEPSEEK_API_KEY"\nsupports_websockets = false\nbase_url = ' + json.dumps(DEEPSEEK_URL) + "\n")


def parse_events(lines):
    status, complete, usage, calls = None, False, {}, []
    for line in lines:
        try:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError()
        except (ValueError, UnicodeError):
            status = "invalid_jsonl"
            continue
        kind = event.get("type")
        if kind == "turn.completed":
            complete = True
            for k, n in (event.get("usage") or {}).items():
                if k in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens") and type(n) is int:
                    usage[k] = usage.get(k, 0) + n
        elif kind == "turn.failed":
            status = classify_error(str(event.get("error", "")))
        elif kind == "item.completed":
            item = event.get("item") or {}
            if item.get("type") == "mcp_tool_call":
                calls.append([item.get("server"), item.get("tool"), item.get("status")])
    return status or ("completed" if complete else "incomplete"), usage, calls


def execute(out, model, auth, browser_env, prompt, timeout=180, idle=90, platform="web"):
    exe = shutil.which("codex")
    if not exe or subprocess.check_output([exe, "--version"], text=True).strip() != "codex-cli " + CLI_VERSION:
        raise ValueError("unsupported Codex CLI; see docs/codex-web.md for the tested version")
    with tempfile.TemporaryDirectory(prefix="mat-engine-") as tmp:
        base = Path(tmp)
        work, home = base / "empty", base / "state"
        work.mkdir()
        home.mkdir()
        env = dict(HOME=str(base), CODEX_HOME=str(home), PATH="/usr/bin:/bin", LANG="en_US.UTF-8")
        prefix, suffix = "", ""
        deepseek = model == DEEPSEEK_MODEL
        if deepseek and auth != "api-key":
            raise ValueError("DeepSeek requires --auth api-key and LLM_API_KEY")
        if auth == "api-key":
            name = codex_key_name(model)
            key = os.environ.get(name)
            if not key:
                raise ValueError(name + " is missing")
            env["DEEPSEEK_API_KEY" if deepseek else "CODEX_API_KEY"] = key
            if deepseek:
                prefix, suffix = deepseek_config()
        else:
            source = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
            if not source.is_file():
                raise ValueError("this prototype needs a file-backed codex login (ChatGPT)")
            (home / "auth.json").symlink_to(source.resolve())
            check = subprocess.run([exe, "login", "status"], cwd=work, env=env, capture_output=True, timeout=15)
            if check.returncode or b"ChatGPT" not in check.stdout + check.stderr:
                raise ValueError("no active ChatGPT login")
        (home / "config.toml").write_text(prefix + config(work, out, browser_env, platform) + suffix, encoding="utf-8")
        # Only our generated, isolated hook is trusted for this invocation. Sandbox and approvals stay enforced.
        argv = [exe, "exec", "--strict-config", "--ephemeral", "--ignore-rules", "--skip-git-repo-check",
                "--dangerously-bypass-hook-trust", "--json", "-m", model, "-"]
        stream, errors = out.parent / "agent-events.jsonl", out.parent / "agent-errors.txt"
        with stream.open("xb") as stdout, errors.open("xb") as stderr:
            proc = subprocess.Popen(argv, cwd=work, env=env, stdin=subprocess.PIPE, stdout=stdout,
                                    stderr=stderr, start_new_session=True)
            reason = None
            start = last = time.monotonic()
            size = 0
            try:
                proc.stdin.write(prompt.encode())
                proc.stdin.close()
                while proc.poll() is None:
                    now = time.monotonic()
                    total = stream.stat().st_size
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
        return {"engine": "codex", "provider": "deepseek" if deepseek else "openai", "model": model, "auth": auth, "cli": CLI_VERSION,
                "status": reason or status,
                "exit_code": proc.returncode, "seconds": round(time.monotonic() - start, 2),
                "usage": usage, "calls": calls}
