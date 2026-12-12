"""Closed per-session tool sets shared by the CLI config and its pre-execution hook."""
from functools import wraps
import json
import os

TOOLS = {
    "web": ("observe", "tap", "finish"),
    "ios": ("observe", "tap", "swipe", "type_text", "back", "relaunch", "finish"),
    "android": ("observe", "tap", "swipe", "type_text", "back", "relaunch", "finish"),
}


def register_tool(server, platform):
    """Audit successful bridge calls for clients without Codex's pre-tool hook."""
    audit = os.environ.get("MAT_AUDIT")

    def register(fn):
        if fn.__name__ not in TOOLS[platform]:
            raise ValueError("unexpected device tool")

        @wraps(fn)
        def checked(*args, **kwargs):
            result = fn(*args, **kwargs)
            if audit:
                with open(audit, "a", encoding="utf-8") as log:
                    log.write(json.dumps({"tool": f"mcp__mobile_{platform}__{fn.__name__}", "allowed": True}) + "\n")
            return result

        return server.tool()(checked)
    return register
