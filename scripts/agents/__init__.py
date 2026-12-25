"""Dispatch a prepared QA mission. Platform setup and artifact scoring stay with the caller."""
from dataclasses import dataclass
import os
import tempfile
from pathlib import Path
from typing import Mapping

from .selection import engine_for, select_model


@dataclass(frozen=True)
class Mission:
    platform: str
    model: str
    prompt: str
    turns: int = 400


@dataclass(frozen=True)
class WebSession:
    results: Path
    auth: str
    browser_env: Mapping[str, str]


@dataclass(frozen=True)
class MobileSession:
    results: Path
    auth: str
    device_env: Mapping[str, str]


def preflight(selected, auth):
    """Check the CLI and required credentials before resetting an app."""
    if selected.engine == "claude":
        raise ValueError("a mobile session requires an explicit CLI prefix")
    if selected.engine == "codex":
        from . import codex
        codex.check_cli()
        if auth == "api-key" and not os.environ.get(selected.key):
            raise ValueError(selected.key + " is missing")
        if selected.provider == "deepseek" and auth != "api-key":
            raise ValueError("DeepSeek requires --auth api-key and LLM_API_KEY")
        if auth == "chatgpt":
            codex.login_file()
        return
    from . import clients
    with tempfile.TemporaryDirectory(prefix="mat-check-") as tmp:
        clients.prepare(selected, Path(tmp))


def execute(mission: Mission, web=None):
    selected = select_model(mission.model)
    if selected.engine != "claude":
        if mission.platform in ("android", "ios") and isinstance(web, MobileSession):
            env, timeout, idle = web.device_env, 1200, 120
        elif mission.platform == "web" and isinstance(web, WebSession):
            env, timeout, idle = web.browser_env, 180, 90
        else:
            raise ValueError(f"{selected.engine} requires an isolated {mission.platform} session")
        if selected.engine == "codex":
            from . import codex
            return codex.execute(web.results, selected.model, web.auth, env, mission.prompt,
                                 timeout=timeout, idle=idle, platform=mission.platform)
        from . import clients
        return clients.execute(selected, web.results, web.auth, env, mission.prompt, mission.platform,
                               timeout=timeout, idle=idle)
    if web is not None:
        raise ValueError("a visual probe requires an explicit CLI prefix")
    from . import claude
    argv = claude.exploration(mission.platform, mission.prompt, mission.model, mission.turns,
                              os.environ.get("AGENT_TOOLS", "Bash,Read,Write,Edit"))
    # Keep the runner's argv, streams, exit and signals identical to invoking the CLI directly.
    os.execvp(argv[0], argv)
