"""Resolve the workflow's llm_base_url without ever printing credentials."""
import os
import re
import sys
from typing import NamedTuple
from urllib.parse import urlsplit


class Provider(NamedTuple):
    protocol: str
    base: str
    secret: str
    model: str


# Only constants from here may be used to index GitHub secrets.
PRESETS = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY", "gpt-5-mini"),
    "deepseek": ("https://api.deepseek.com", "DEEPSEEK_API_KEY", "deepseek-flash"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "gemini-3.6-flash"),
    "kimi": ("https://api.moonshot.ai/v1", "KIMI_API_KEY", "kimi-k3.1-pro"),
    "kimi-cn": ("https://api.moonshot.cn/v1", "KIMI_CN_API_KEY", "kimi-k3.1-pro"),
    "agnes": ("https://apihub.agnes-ai.com/v1", "AGNES_API_KEY", "agnes-3.0-flash"),
}


def resolve(selector, model):
    if selector != selector.strip():
        raise ValueError("Remove surrounding whitespace from llm_base_url")
    model = model.strip()
    name = selector.lower()
    # Named presets and openai+ URLs use the vision agent even for model IDs like gemini-*.
    # With no endpoint, each CLI receives its native key directly. Custom endpoints use LLM_API_KEY.
    cli, _, detail = model.partition(":")
    if not name or selector.startswith(("https://", "http://")):
        if cli == "codex":
            if name and not detail:
                raise ValueError("Use codex:<model> with a custom Responses endpoint")
            return Provider("codex", selector, "LLM_API_KEY" if name else "", model)
        if cli in ("gemini", "opencode"):
            if name:
                raise ValueError(f"Leave llm_base_url empty for {cli}")
            if cli == "opencode":
                if not re.fullmatch(r".+/.+", detail):
                    raise ValueError("Use opencode:<provider>/<model>")
                return Provider("opencode", "", "LLM_API_KEY", model)
            return Provider("gemini", "", "", model)
    if not name:
        return Provider("claude", "", "", model or "sonnet")
    if name == "chatgpt":
        name = "openai"
    if name in PRESETS:
        base, secret, default = PRESETS[name]
        if model in ("", "sonnet", "default"):
            model = default
    elif selector.startswith(("https://", "http://")):
        # Existing Messages endpoints are handled by Claude Code.
        return Provider("anthropic", selector, "LLM_API_KEY", model)
    elif selector.startswith("openai+"):
        base, secret = selector[len("openai+"):].rstrip("/"), "LLM_API_KEY"
        try:
            url = urlsplit(base)
            valid = (url.scheme == "https" and url.hostname and url.username is None
                     and not url.query and not url.fragment and not re.search(r"[\s\\]", base))
        except ValueError:
            valid = False
        if not valid:
            raise ValueError("Use openai+https://host/v1 without credentials, query or fragment")
    else:
        raise ValueError("Unknown llm_base_url. Use openai, chatgpt, deepseek, gemini, kimi, kimi-cn, "
                         "agnes, openai+https://host/v1 or an Anthropic API URL")
    if model in ("sonnet", "haiku", "opus", "default") or not re.fullmatch(r"[a-zA-Z0-9][\w./:@+-]*", model):
        raise ValueError("Set the model input to the provider's vision model ID")
    return Provider("chat", base, secret, model)


def configured(env):
    return resolve(env.get("LLM_BASE_URL", ""), env.get("MODEL", ""))


def api_key(provider, env):
    # Actions maps the single selected secret to LLM_API_KEY. Local runs
    # can use the provider's named environment variable directly.
    key = env.get(provider.secret)
    if env.get("GITHUB_ACTIONS") == "true":
        key = env.get("LLM_API_KEY")
    key = (key or "").strip()
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError(f"Set the {provider.secret} secret for this provider")
    return key


def preflight(provider, env):
    """Offline. Check only credentials for the selected protocol before CI builds anything."""
    if env.get("WEB_SMOKE") == "1" and provider.protocol != "chat":
        raise ValueError("Web smoke needs a Chat Completions provider in llm_base_url")
    if provider.protocol in ("codex", "gemini") and not provider.base:
        key = "OPENAI_API_KEY" if provider.protocol == "codex" else "GEMINI_API_KEY"
        if not env.get(key, "").strip():
            raise ValueError(f"Set the {key} secret for this CLI")
    elif provider.protocol == "claude":
        if not any(env.get(name, "").strip() for name in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")):
            raise ValueError("Set CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY, or choose llm_base_url")
    else:
        if provider.protocol == "anthropic" and provider.model in ("", "sonnet", "haiku", "opus", "default"):
            raise ValueError("For an Anthropic-compatible URL, set model to the provider's model ID")
        api_key(provider, env)


if __name__ == "__main__":
    try:
        provider = configured(os.environ)
        if sys.argv[1:] == ["--plan"]:
            print("protocol=" + provider.protocol)
            print("llm_secret=" + provider.secret)
        elif sys.argv[1:] == ["--check"]:
            preflight(provider, os.environ)
            print("Model configuration and credential presence checked (offline)")
        else:
            api_key(provider, os.environ)
            print(provider.model)
    except ValueError as exc:
        sys.exit(str(exc))
