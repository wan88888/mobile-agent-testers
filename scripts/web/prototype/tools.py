"""Trusted stdio MCP bridge for the visual probe; no caller-supplied paths, URLs or shell."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from browser import call


class Session:
    def __init__(self, out):
        self.out = out
        self.frames = 0
        self.taps = 0
        self.done = False
        self.size = (0, 0)

    def observe(self):
        if self.done or self.frames >= 14:
            raise ValueError("observation budget exhausted")
        name = f"{self.frames + 1:02d}"
        png = self.out / (name + ".png")
        state = call("screen", str(png))
        self.size = state["w"], state["h"]
        self.frames += 1
        return name, png.read_bytes()

    def tap(self, x, y):
        if (self.done or self.taps >= 6 or self.frames >= 14 or type(x) is not int or type(y) is not int
                or not (0 <= x < self.size[0] and 0 <= y < self.size[1])):
            raise ValueError("tap outside observed viewport or action budget")
        result = call("tap", str(x), str(y))
        if not result.get("ok"):
            raise ValueError("browser refused tap")
        self.taps += 1
        with (self.out / "actions.jsonl").open("a") as f:
            f.write(json.dumps(dict(action="tap", x=x, y=y, before=f"{self.frames:02d}")) + "\n")
        return self.observe()

    def finish(self, receipt, report, score, issues):
        if self.done or self.taps < 2 or self.frames < 3:
            raise ValueError("observe and verify the result first")
        if not (isinstance(receipt, str) and len(receipt) == 6 and receipt.isascii() and receipt.isalpha()
                and isinstance(report, str) and 20 <= len(report) <= 16000 and type(score) is int and 0 <= score <= 10
                and isinstance(issues, list) and len(issues) <= 20):
            raise ValueError("invalid result")
        fields = {"title", "severity", "screen", "screens"}
        for issue in issues:
            if (not isinstance(issue, dict) or set(issue) != fields
                    or issue["severity"] not in ("blocker", "major", "minor", "cosmetic")
                    or not all(isinstance(issue[k], str) and 0 < len(issue[k]) <= 200 for k in ("title", "screen"))
                    or not isinstance(issue["screens"], list) or not issue["screens"]
                    or not all(i in {f"{n:02d}" for n in range(1, self.frames + 1)} for i in issue["screens"])):
                raise ValueError("invalid issue or screenshot reference")
        (self.out / "report.md").write_text(report + "\n", encoding="utf-8")
        (self.out / "findings.json").write_text(json.dumps({"score": score, "issues": issues},
                                                          ensure_ascii=False, indent=2), encoding="utf-8")
        (self.out / "receipt.txt").write_text(receipt, encoding="ascii")
        self.done = True


def main():
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ImageContent, TextContent
    import base64
    import hashlib
    server = FastMCP("mobile-web")
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import progress
    from agents.capabilities import register_tool
    tool = register_tool(server, "web")
    session = Session(Path(sys.argv[1]))

    def frame(snapshot):
        name, png = snapshot
        progress.note(name, [hashlib.sha256(png).hexdigest()])
        return [TextContent(type="text", text=f"Screenshot {name}: {session.size[0]}x{session.size[1]} CSS pixels"),
                ImageContent(type="image", mimeType="image/png", data=base64.b64encode(png).decode())]

    @tool
    def observe():
        """Look at the current viewport. Returns an actual PNG."""
        if progress.stopped():
            raise ValueError("Repeated screens reached LOOP_LIMIT. Submit your report with finish.")
        return frame(session.observe())

    @tool
    def tap(x: int, y: int):
        """Tap a point from the latest screenshot and look at the resulting PNG."""
        if progress.stopped():
            raise ValueError("Repeated screens reached LOOP_LIMIT. Submit your report with finish.")
        return frame(session.tap(x, y))

    @tool
    def finish(receipt: str, report: str, score: int, issues: list):
        """Submit the visible receipt, Markdown QA report, score (0-10), and verified issues (empty list if none)."""
        session.finish(receipt, report, score, issues)
        return "Report saved; end the run."

    server.run()


if __name__ == "__main__":
    main()
