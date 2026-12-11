"""One model selector for the local entry point and workflow planning."""
import re

DEEPSEEK_MODEL = "deepseek-flash"


def codex_key_name(model):
    if model == DEEPSEEK_MODEL:
        return "LLM_API_KEY"
    if model.lower().startswith("deepseek"):
        raise ValueError("use codex:deepseek-flash for DeepSeek screenshot testing")
    return "OPENAI_API_KEY"


def engine_for(model):
    if not model.startswith("codex:"):
        return "claude"
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", model[6:]):
        raise ValueError("codex: requires a model id")
    codex_key_name(model[6:])
    return "codex"
