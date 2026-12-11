"""Check the schema and report the real MCP tool produces (no device or model)."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mobile import tools


def submit(folder, frames, args):
    from mcp.server.fastmcp import FastMCP

    async def drive(server):
        await server.call_tool("observe", {})
        for _ in range(1, frames):
            await server.call_tool("tap", {"x": 1, "y": 1})
        return await server.call_tool("finish", args)

    def capture(number):
        (folder / (number + ".png")).write_bytes(b"fixture")
        return "test screen " + number

    with patch.dict(os.environ, {"APP_ID": "org.demo"}, clear=True), patch.object(sys, "argv", ["mcp", str(folder)]), \
            patch.object(tools.Android, "capture", side_effect=capture), patch.object(tools.Android, "action"), \
            patch.object(FastMCP, "run", lambda server: asyncio.run(drive(server))):
        tools.main()


@unittest.skipUnless(importlib.util.find_spec("mcp"), "requires MCP")
class MobileFinish(unittest.TestCase):
    def test_supplemental_prose_does_not_discard_a_valid_finding(self):
        from mcp.server.fastmcp.exceptions import ToolError
        issue = dict(title="Empty task", severity="major", screen="List", screens=["02"])
        args = dict(report="The empty field added a blank row on screen 02.", score=5,
                    issues=[dict(issue, steps="Tap Add", actual="Blank row", expected="Validation")])
        with tempfile.TemporaryDirectory() as tmp:
            submit(Path(tmp), 2, args)
            result = json.loads((Path(tmp) / "findings.json").read_text())
            self.assertEqual(result, {"score": 5, "issues": [issue]})
        with tempfile.TemporaryDirectory() as tmp:
            args["issues"][0]["screens"] = ["03"]
            with self.assertRaisesRegex(ToolError, "screenshot reference"):
                submit(Path(tmp), 2, args)
            self.assertFalse((Path(tmp) / "report.md").exists())
