"""One model selector for the local entry point and workflow planning."""
from dataclasses import dataclass
import re

DEEPSEEK_MODEL = "deepseek-flash"
PROVIDERS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "google": "GEMINI_API_KEY"}
MODEL_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]*")


@dataclass(frozen=True)
class Selection:
    engine: str
    model: str
    provider: str = ""

    @property
    def key(self):
        if self.engine == "claude":
            return None
        if self.engine == "codex":
            return codex_key_name(self.model)
        return PROVIDERS[self.provider]


def codex_key_name(model):
    if model == DEEPSEEK_MODEL:
        return "LLM_API_KEY"
    if model.lower().startswith("deepseek"):
        raise ValueError("use codex:deepseek-flash for DeepSeek screenshot testing")
    return "OPENAI_API_KEY"


def select_model(value):
    engine, sep, model = value.partition(":")
    if not sep or engine not in ("codex", "opencode", "gemini", "goose"):
        return Selection("claude", value)
    if engine in ("opencode", "goose"):
        provider, _, model = model.partition("/")
        supported = ("openai", "anthropic", "google") if engine == "opencode" else ("openai", "anthropic")
        if provider not in supported or not MODEL_ID.fullmatch(model):
            raise ValueError(f"use {engine}:PROVIDER/MODEL with provider " + ", ".join(supported))
    else:
        if not MODEL_ID.fullmatch(model):
            raise ValueError(f"{engine}: requires a model id")
        provider = "google" if engine == "gemini" else "openai"
        if engine == "codex" and codex_key_name(model) == "LLM_API_KEY":
            provider = "deepseek"
    return Selection(engine, model, provider)


def engine_for(model):
    return select_model(model).engine
