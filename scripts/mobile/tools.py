"""Bounded simulator exploration over stdio MCP. No tool accepts a path, package, URL or shell."""
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]


class Android:
    def __init__(self, out):
        self.out = out
        self.env = dict(os.environ, PATH=str(SCRIPTS / "android/shim") + ":" + os.defpath,
                        ECR_ACTION_LOG=str(out / "actions.tsv"))
        self.package = self.env["APP_ID"]
        self.size = (0, 0)

    def run(self, *argv):
        p = subprocess.run(argv, env=self.env, cwd=self.env["RUNNER_TEMP"], capture_output=True,
                           encoding="utf-8", errors="replace", timeout=70)
        if p.returncode:
            raise ValueError("device command did not complete")
        return p.stdout

    def foreground(self):
        state = self.run("adb", "shell", "dumpsys", "window")
        match = re.search(r"mCurrentFocus=Window\{[^\n]*?\bu\d+ ([\w.]+)/", state)
        return bool(match and match[1] == self.package)

    def require_app_points(self, args):
        # UIAutomator can expose app nodes behind the IME: such taps would be recorded
        # against the wrong selector. Do not send gestures to system surfaces.
        state = self.run("adb", "shell", "dumpsys", "window")
        sources = re.findall(r"type=(ITYPE_IME|ITYPE_STATUS_BAR|ITYPE_NAVIGATION_BAR|ime|statusBars|navigationBars)\s+frame=\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\][^\n]*?visible=(true|false)", state)
        if not sources:
            raise ValueError("unable to verify app touch area on this emulator")
        for _, a, b, c, d, visible in sources:
            if visible == "true" and any(int(a) <= x < int(c) and int(b) <= y < int(d)
                                         for x, y in zip(args[::2], args[1::2])):
                raise ValueError("system UI covers that point; use type_text or back for the keyboard")

    def capture(self, number):
        if not self.foreground():
            raise ValueError("target app is not in front; use relaunch")
        self.run("adb", "shell", "rm", "-f", "/data/local/tmp/ui.xml")
        output = self.run(sys.executable, str(SCRIPTS / "android/screen.py"), str(self.out), number)
        if not self.foreground():
            # Never publish a frame captured while Android was switching apps.
            for suffix in (".png", ".xml"):
                (self.out / (number + suffix)).unlink(missing_ok=True)
            raise ValueError("target app left the foreground")
        # Require a matching accessibility tree too: stale/empty XML gives ECR a
        # plausible but wrong selector even if the screenshot looks fine.
        import xml.etree.ElementTree as ET
        tree = ET.parse(self.out / (number + ".xml"))
        node = tree.find("node")
        if node is None or node.get("package") != self.package:
            raise ValueError("target app did not return its UI tree")
        dims = re.search(r"\(screen (\d+)x(\d+);", output)
        if not dims:
            raise ValueError("unknown viewport")
        self.size = tuple(map(int, dims.groups()))
        # Only expose the device's UI, not the host's screenshot path or global logcat.
        summary = output.partition("\n")[2].split("ERRORS SINCE LAST SCREENSHOT:")[0][:5000]
        return f"Screen {number}. Tap coordinates use REAL pixels {self.size}; image is HALF size.\n" + summary

    def action(self, kind, args):
        if kind != "relaunch" and not self.foreground():
            raise ValueError("target app is not in front; use relaunch")
        if kind in ("tap", "swipe"):
            if not all(type(n) is int and 0 <= n < self.size[i % 2] for i, n in enumerate(args)):
                raise ValueError("point outside the observed viewport")
            self.require_app_points(args)
            self.run("adb", "shell", "input", kind, *map(str, args), *(["400"] if kind == "swipe" else []))
        elif kind == "type_text":
            if not isinstance(args[0], str) or len(args[0]) > 40 or not args[0].isascii() or (args[0] and not args[0].isprintable()):
                raise ValueError("use at most 40 printable ASCII characters")
            self.run(sys.executable, str(SCRIPTS / "android/type.py"), args[0])
        elif kind == "back":
            self.run("adb", "shell", "input", "keyevent", "KEYCODE_BACK")
        elif kind == "relaunch":
            self.run("adb", "shell", "am", "start", "-W", "-n", self.env["APP_COMPONENT"])
        else:
            raise ValueError("unknown device action")
        time.sleep(.45)


def save_report(out, screens, report, score, issues):
    if (not isinstance(report, str) or not 30 <= len(report) <= 24000 or type(score) is not int or
            not 0 <= score <= 10 or not isinstance(issues, list) or len(issues) > 30):
        raise ValueError("invalid report")
    written_score = re.search(r"(?i)\b(?:persona\s+)?score\b[^\n\d]{0,15}(\d+)\s*/\s*(\d+)", report)
    if written_score and (int(written_score[1]) != score or int(written_score[2]) != 10):
        raise ValueError("use the same score out of 10 in the report and structured result")
    for issue in issues:
        if (not isinstance(issue, dict) or set(issue) != {"title", "severity", "screen", "screens"}
                or issue["severity"] not in ("blocker", "major", "minor", "cosmetic")
                or not all(isinstance(issue[k], str) and 0 < len(issue[k]) <= 240 for k in ("title", "screen"))
                or not isinstance(issue["screens"], list) or not issue["screens"]
                or any(not isinstance(n, str) or n not in screens for n in issue["screens"])):
            raise ValueError("invalid finding or screenshot reference; cite existing two-digit screen numbers")
    (out / "findings.json").write_text(json.dumps({"score": score, "issues": issues}, indent=2, ensure_ascii=False))
    (out / "report.md").write_text(report + "\n", encoding="utf-8")


def main():
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ImageContent, TextContent
    from pydantic import BaseModel, ConfigDict, Field
    from typing import Annotated, Literal

    class Finding(BaseModel):
        # Publish a concrete JSON schema to the model. Descriptive extras such
        # as steps/actual/expected belong in Markdown, not in findings.json.
        model_config = ConfigDict(extra="ignore", strict=True)
        title: str
        severity: Literal["blocker", "major", "minor", "cosmetic"]
        screen: str
        screens: list[Annotated[str, Field(pattern=r"^[0-9]{2}$")]]

    sys.path.insert(0, str(SCRIPTS))
    import progress
    from agents.capabilities import register_tool

    out = Path(sys.argv[1])
    platform = "ios" if "IOS_AXE" in os.environ else "android"
    if platform == "ios":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from ios_client import IOS
        device = IOS(out)
    else:
        device = Android(out)
    server = FastMCP("mobile-" + platform)
    tool = register_tool(server, platform)
    screens = set()
    commands = 0
    done = False

    def check_progress():
        if progress.stopped():
            raise ValueError("Repeated screens reached LOOP_LIMIT. Submit your report with finish.")

    def frame():
        check_progress()
        if done or len(screens) >= 55:
            raise ValueError("screen budget exhausted; finish the report")
        number = f"{len(screens) + 1:02d}"
        summary = device.capture(number)
        data = (out / (number + ".png")).read_bytes()
        if platform == "ios":  # Android's screen.py already records progress.
            progress.note(number, [summary.partition("\n")[2] or hashlib.sha256(data).hexdigest()])
        screens.add(number)
        return [TextContent(type="text", text=summary),
                ImageContent(type="image", mimeType="image/png", data=base64.b64encode(data).decode())]

    def act(kind, *args):
        nonlocal commands
        check_progress()
        if done or commands >= 35 or len(screens) >= 55 or (not screens and kind != "relaunch"):
            raise ValueError("observe first, or finish if budget exhausted")
        commands += 1
        device.action(kind, args)
        return frame()

    @tool
    def observe():
        """Inspect the current screen and its UI elements."""
        return frame()

    @tool
    def tap(x: int, y: int):
        """Tap in the coordinates reported by observe and return the next screen."""
        return act("tap", x, y)

    @tool
    def swipe(x1: int, y1: int, x2: int, y2: int):
        """Swipe within the current viewport."""
        return act("swipe", x1, y1, x2, y2)

    @tool
    def type_text(text: str):
        """Enter short synthetic text in the focused field. Android replaces it; iOS types at the cursor."""
        return act("type_text", text)

    @tool
    def back():
        """Press Android Back, or swipe back inside the app on iOS."""
        return act("back")

    @tool
    def relaunch():
        """Return to the bound app without clearing its data."""
        return act("relaunch")

    @tool
    def finish(report: Annotated[str, Field(min_length=30, max_length=24000)],
               score: Annotated[int, Field(ge=0, le=10)], issues: list[Finding]):
        """Submit once. Put reproduction steps, actual and expected behavior in report.
        Each structured finding cites existing screenshot IDs. Stop after 'Report saved'."""
        nonlocal done
        if done:
            raise ValueError("report already saved; stop the run")
        if not commands or len(screens) < 2:
            raise ValueError("observe and test before finishing")
        save_report(out, screens, report, score, [issue.model_dump() for issue in issues])
        done = True
        return "Report saved. End the run."

    server.run()


if __name__ == "__main__":
    main()
