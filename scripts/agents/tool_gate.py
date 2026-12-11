"""Deny other local Codex tools before execution. No logging of tool inputs."""
import json
import sys

from pathlib import Path

# The CLI uses python -I; load the checked-in policy only from our directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from capabilities import TOOLS


def main():
    name = json.load(sys.stdin).get("tool_name")
    platform = sys.argv[2] if len(sys.argv) == 3 else "web"
    allowed = name in {"mcp__mobile_" + platform + "__" + t for t in TOOLS.get(platform, ())}
    if len(sys.argv) >= 2:
        with open(sys.argv[1], "a", encoding="utf-8") as audit:
            audit.write(json.dumps({"tool": name if allowed else "other", "allowed": allowed}) + "\n")
    if not allowed:
        print("Only the selected device tools are permitted.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
