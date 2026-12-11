"""Optional live Chromium + stdio MCP check without a model or any login."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from web.prototype import run as probe


@unittest.skipUnless(os.environ.get("CODEX_WEB_TRANSPORT_TEST") == "1", "requires MCP, Chromium and Pillow")
class Transport(unittest.TestCase):
    def test_pixels_through_stdio_and_false_receipt_rejected(self):
        import asyncio
        import base64
        import io
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        from PIL import Image

        async def client(web):
            params = StdioServerParameters(command=sys.executable,
                                          args=["-I", str(SCRIPTS / "web/prototype/tools.py"), str(web.results)],
                                          env={k: web.browser_env[k] for k in ("RUNNER_TEMP", "WEB_PORT")})
            async with stdio_client(params) as (reader, writer), ClientSession(reader, writer) as session:
                await session.initialize()
                names = {t.name for t in (await session.list_tools()).tools}
                self.assertEqual(names, {"observe", "tap", "finish"})
                frame = await session.call_tool("observe", {})
                for _ in range(2):
                    data = next(c.data for c in frame.content if c.type == "image")
                    img = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
                    pixels = [(x, y) for x in range(0, img.width, 8) for y in range(0, img.height, 8)
                              if img.getpixel((x, y)) == (22, 93, 203)]
                    self.assertTrue(pixels)
                    x, y = (sum(p[i] for p in pixels) // len(pixels) for i in (0, 1))
                    frame = await session.call_tool("tap", {"x": x, "y": y})
                    self.assertFalse(frame.isError)
                result = await session.call_tool("finish", {"receipt": "IIIIII", "score": 9, "issues": [],
                                                            "report": "Viewed frames 01, 02 and 03."})
                self.assertFalse(result.isError)

        def simulated_cli(mission, web):
            asyncio.run(client(web))
            return {"status": "completed"}

        with tempfile.TemporaryDirectory() as tmp, patch.object(probe, "execute", side_effect=simulated_cli):
            dest = Path(tmp) / "new-run"
            self.assertEqual(probe.run("test-model", "api-key", dest), 1)
            self.assertEqual(len(list((dest / "results/amelie").glob("*.png"))), 3)
            self.assertTrue((dest / "results/amelie/report.md").exists())
