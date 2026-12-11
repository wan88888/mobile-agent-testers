"""One model selector for the local entry point and workflow planning."""
import re


def engine_for(model):
    if not model.startswith("codex:"):
        return "claude"
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", model[6:]):
        raise ValueError("codex: requires an OpenAI model id")
    return "codex"
