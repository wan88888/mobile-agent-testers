"""Isolated API-key CLI clients using the same device MCP server as Codex."""
import json
import os
from functools import partial
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

from .capabilities import TOOLS
from .runtime import bridge_command, classify_error, supervise

VERSIONS = {"opencode": "1.19.6", "gemini": "0.73.0", "goose": "1.63.0"}


def prepare(selection, base):
    engine = selection.engine
    exe = shutil.which(engine)
    if not exe:
        raise ValueError(f"install {engine} {VERSIONS[engine]} first (docs/agent-cli.md)")
    env = dict(HOME=str(base), TMPDIR=str(base), PATH="/usr/bin:/bin", LANG="en_US.UTF-8", NO_COLOR="1")
    if engine in ("opencode", "gemini"):
        node = shutil.which("node")
        if not node:
            raise ValueError(f"{engine} requires Node.js")
        env["PATH"] = str(Path(node).parent) + ":" + env["PATH"]
    version = subprocess.run([exe, "--version"], cwd=base, env=env, text=True,
                             capture_output=True, timeout=20)
    if version.returncode or version.stdout.strip().split()[-1:] != [VERSIONS[engine]]:
        raise ValueError(f"expected {engine} {VERSIONS[engine]} (docs/agent-cli.md)")
    key = os.environ.get(selection.key)
    if not key:
        raise ValueError(selection.key + " is missing")
    env["GOOGLE_GENERATIVE_AI_API_KEY" if engine == "opencode" and selection.provider == "google"
        else selection.key] = key
    return exe, env


def configure(selection, exe, env, base, bridge, platform):
    server = "mobile" + platform
    tools = TOOLS[platform]
    model, provider = selection.model, selection.provider
    if selection.engine == "opencode":
        config = {
            "enabled_providers": [provider], "autoupdate": False, "share": "disabled",
            "permission": {"*": "deny", **{server + "_" + name: "allow" for name in tools}},
            "mcp": {server: {"type": "local", "command": bridge, "timeout": 90000}},
        }
        path = base / "opencode.json"
        path.write_text(json.dumps(config))
        env.update(OPENCODE_CONFIG=str(path), OPENCODE_DISABLE_MODELS_FETCH="1",
                   OPENCODE_DISABLE_AUTOUPDATE="1", OPENCODE_DISABLE_DEFAULT_PLUGINS="1",
                   OPENCODE_DISABLE_CLAUDE_CODE="1")
        return [exe, "run", "--pure", "--format", "json", "-m", provider + "/" + model]
    if selection.engine == "gemini":
        settings = {
            "security": {"auth": {"selectedType": "gemini-api-key"}},
            "general": {"enableAutoUpdate": False}, "telemetry": {"enabled": False},
            "tools": {"core": []},
            "mcpServers": {server: {"command": bridge[0], "args": bridge[1:], "includeTools": tools,
                                    "timeout": 90000}},
        }
        directory = base / ".gemini"
        directory.mkdir(exist_ok=True)
        (directory / "settings.json").write_text(json.dumps(settings))
        policy = directory / "device.toml"
        policy.write_text(f'''[[rule]]
toolName = "*"
decision = "deny"
priority = 900

[[rule]]
mcpName = "{server}"
toolName = {json.dumps(tools)}
decision = "allow"
priority = 950
''')
        return [exe, "-m", model, "--output-format", "stream-json", "--admin-policy", str(policy),
                "--skip-trust", "--prompt", "Perform the supplied QA mission."]
    if selection.engine == "goose":
        env.update(GOOSE_DISABLE_KEYRING="1", GOOSE_TELEMETRY_ENABLED="false")
        return [exe, "run", "--quiet", "--no-profile", "--no-session", "--provider", provider, "--model", model,
                "--output-format", "stream-json", "--with-extension", server + ":" + shlex.join(bridge),
                "--max-turns", "65", "--instructions", "-"]
    raise ValueError("unsupported CLI")


def parse_events(engine, lines):
    status, usage = "incomplete", {}
    for line in lines:
        try:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError()
        except (ValueError, UnicodeError):
            return "invalid_jsonl", usage, []
        kind = event.get("type")
        if kind == "error" or event.get("status") == "error":
            return classify_error(str(event)), usage, []
        if engine == "opencode" and kind == "step_finish":
            step = event.get("part", {})
            if not isinstance(step, dict) or not isinstance(step.get("tokens", {}), dict):
                return "invalid_jsonl", usage, []
            tokens = step.get("tokens", {})
            for name in ("input", "output"):
                count = tokens.get(name)
                if type(count) is int:
                    key = name + "_tokens"
                    usage[key] = usage.get(key, 0) + count
            status = "completed" if step.get("reason") == "stop" else "incomplete"
        elif ((engine == "goose" and kind == "complete") or
              (engine == "gemini" and kind == "result" and event.get("status") == "success")):
            status = "completed"
            stats = event if kind == "complete" else event.get("stats", {})
            if not isinstance(stats, dict):
                return "invalid_jsonl", usage, []
            usage = {key: stats[key] for key in ("input_tokens", "output_tokens", "cached_tokens")
                     if type(stats.get(key)) is int}
    return status, usage, []


def execute(selection, out, auth, device_env, prompt, platform, timeout=180, idle=90):
    if auth != "api-key":
        raise ValueError(f"{selection.engine} requires --auth api-key")
    with tempfile.TemporaryDirectory(prefix="mat-engine-") as tmp:
        base = Path(tmp)
        work = base / "empty"
        work.mkdir()
        exe, env = prepare(selection, base)
        bridge = bridge_command(work, out, device_env, platform, audit=True)
        argv = configure(selection, exe, env, base, bridge, platform)
        result = supervise(argv, work, env, out, prompt, timeout, idle, partial(parse_events, selection.engine))
        audit = out.parent / "tool-audit.jsonl"
        if audit.is_file():
            for line in audit.read_text().splitlines():
                _, server, name = json.loads(line)["tool"].split("__")
                result["calls"].append([server, name, "completed"])
        return {"engine": selection.engine, "provider": selection.provider, "model": selection.model,
                "auth": auth, "cli": VERSIONS[selection.engine], **result}
