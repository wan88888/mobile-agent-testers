"""Restricted non-interactive Codex engine for local Web and mobile QA (POSIX)."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

from .capabilities import TOOLS
from .runtime import bridge_command, classify_error, stop_group, supervise
from .selection import DEEPSEEK_MODEL, codex_key_name

SCRIPTS = Path(__file__).resolve().parents[1]
# Prototype capability contract, not a production minimum. Re-qualify the policy on CLI upgrades.
CLI_VERSION = "0.176.0-alpha.10"
SUPPORTED_VERSIONS = (CLI_VERSION, "0.177.1")
DEEPSEEK_URL = "https://api.deepseek.com"
DISABLED = ("shell_tool", "unified_exec", "view_image", "apps", "plugins", "multi_agent_v2",
            "computer_use", "browser_use", "in_app_browser", "image_generation", "code_mode", "memories")


def config(work, out, browser_env, platform="web"):
    tools = TOOLS[platform]
    server = "mobile_" + platform
    quote = json.dumps
    bridge = bridge_command(work, out, browser_env, platform)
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
args = {quote(bridge[1:])}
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


def login_file():
    source = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
    if not source.is_file():
        raise ValueError("this prototype needs a file-backed codex login (ChatGPT)")
    return source.resolve()


def check_cli():
    exe = shutil.which("codex")
    version = subprocess.check_output([exe, "--version"], text=True, timeout=20).strip() if exe else ""
    if version not in {"codex-cli " + v for v in SUPPORTED_VERSIONS}:
        raise ValueError("unsupported Codex CLI; see docs/codex-web.md for the tested version")
    return exe, version.split()[1]


def execute(out, model, auth, browser_env, prompt, timeout=180, idle=90, platform="web"):
    exe, version = check_cli()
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
            (home / "auth.json").symlink_to(login_file())
            check = subprocess.run([exe, "login", "status"], cwd=work, env=env, capture_output=True, timeout=15)
            if check.returncode or b"ChatGPT" not in check.stdout + check.stderr:
                raise ValueError("no active ChatGPT login")
        (home / "config.toml").write_text(prefix + config(work, out, browser_env, platform) + suffix, encoding="utf-8")
        # Only our generated, isolated hook is trusted for this invocation. Sandbox and approvals stay enforced.
        argv = [exe, "exec", "--strict-config", "--ephemeral", "--ignore-rules", "--skip-git-repo-check",
                "--dangerously-bypass-hook-trust", "--json", "-m", model, "-"]
        return {"engine": "codex", "provider": "deepseek" if deepseek else "openai",
                "model": model, "auth": auth, "cli": version,
                **supervise(argv, work, env, out, prompt, timeout, idle, parse_events)}
