"""Dispatch a prepared QA mission. Platform setup and artifact scoring stay with the caller."""
from dataclasses import dataclass
import os
from pathlib import Path
from typing import Mapping

from .selection import engine_for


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


def execute(mission: Mission, web=None):
    if engine_for(mission.model) == "codex":
        if mission.platform in ("android", "ios") and isinstance(web, MobileSession):
            from . import codex
            return codex.execute(web.results, mission.model[6:], web.auth, web.device_env, mission.prompt,
                                 timeout=1200, idle=120, platform=mission.platform)
        if mission.platform != "web" or not isinstance(web, WebSession):
            raise ValueError("Codex requires an isolated Web session")
        from . import codex
        return codex.execute(web.results, mission.model[6:], web.auth, web.browser_env, mission.prompt)
    if web is not None:
        raise ValueError("a visual probe requires an explicit codex: model")
    from . import claude
    argv = claude.exploration(mission.platform, mission.prompt, mission.model, mission.turns,
                              os.environ.get("AGENT_TOOLS", "Bash,Read,Write,Edit"))
    # Keep the runner's argv, streams, exit and signals identical to invoking the CLI directly.
    os.execvp(argv[0], argv)
