"""Opt-in real CLI / loopback Responses API test. No real API key or model inference."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agents import codex


@unittest.skipUnless(os.environ.get("CODEX_KEY_TRANSPORT_TEST") == "1", "requires the pinned Codex CLI and MCP")
class KeyTransport(unittest.TestCase):
    def test_exec_uses_api_bearer_and_classifies_401(self):
        result = self.exec_fixture(accept=False)
        self.assertEqual(result["status"], "auth")

    def test_exec_completes_with_fixture_bearer_and_usage(self):
        result = self.exec_fixture(accept=True)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["usage"].get("input_tokens"), 12)
        self.assertEqual(result["usage"].get("output_tokens"), 3)

    def test_deepseek_responses_uses_own_key_and_preserves_image(self):
        result = self.exec_fixture(accept=True, deepseek=True)
        self.assertEqual((result["provider"], result["status"]), ("deepseek", "completed"))

    def exec_fixture(self, accept, deepseek=False):
        seen = []
        requests = []
        route = "/responses" if deepseek else "/v1/responses"
        class LocalAPI(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                if self.path.startswith("/v1/responses"):
                    if accept:
                        self.send_error(426)  # HTTP SSE fixture, no WebSocket transport
                    else:
                        self.reject()
                else:
                    self.send_error(404)

            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
                if not accept or self.headers.get("Authorization") != "Bearer offline-test-only":
                    self.reject()
                    return
                seen.append((self.path, True))
                item = {"type":"message", "id":"msg_fixture", "role":"assistant", "status":"completed",
                        "content":[{"type":"output_text", "text":"OK", "annotations":[]}]}
                response = {"id":"resp_fixture", "object":"response", "status":"completed", "output":[item],
                            "usage":{"input_tokens":12, "output_tokens":3, "total_tokens":15}}
                events = [
                    {"type":"response.created", "response":dict(response, status="in_progress", output=[])},
                    {"type":"response.output_item.added", "output_index":0, "item":dict(item, status="in_progress", content=[])},
                    {"type":"response.output_text.delta", "output_index":0, "item_id":item["id"], "content_index":0, "delta":"OK"},
                    {"type":"response.output_item.done", "output_index":0, "item":item},
                    {"type":"response.completed", "response":response},
                ]
                body = "".join("data: " + json.dumps(e) + "\n\n" for e in events).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def reject(self):
                seen.append((self.path, self.headers.get("Authorization") == "Bearer offline-test-only"))
                body = b'{"error":{"message":"Unauthorized","type":"invalid_request_error","code":"invalid_api_key"}}'
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with ThreadingHTTPServer(("127.0.0.1", 0), LocalAPI) as http, tempfile.TemporaryDirectory() as tmp:
            threading.Thread(target=http.serve_forever, daemon=True).start()
            out = Path(tmp) / "results" / "fixture"
            out.mkdir(parents=True)
            endpoint = f"http://127.0.0.1:{http.server_port}/v1"
            if deepseek:
                from PIL import Image
                sample = Path(tmp) / "screen.png"
                Image.new("RGB", (48, 48), (0, 120, 255)).save(sample)
            # Keep the real API provider, auth selection, CLI argv and adapter unchanged.
            # Only the address/proxies are injected in the test child, never in CI or production.
            base_config = codex.config
            def config(*a, **kw):
                return "openai_base_url = " + json.dumps(endpoint) + "\n" + base_config(*a, **kw)
            original = codex.subprocess.Popen
            def launch(*args, **kwargs):
                if "env" in kwargs and "CODEX_HOME" in kwargs["env"]:
                    if deepseek:
                        self.assertNotIn("CODEX_API_KEY", kwargs["env"])
                        self.assertNotIn("OPENAI_API_KEY", kwargs["env"])
                        args = ([*args[0][:-1], "--image", str(sample), "-"], *args[1:])
                    kwargs["env"].update(OPENAI_BASE_URL=endpoint, NO_PROXY="127.0.0.1,localhost",
                                         HTTPS_PROXY="http://127.0.0.1:1", HTTP_PROXY="http://127.0.0.1:1")
                return original(*args, **kwargs)
            try:
                with patch.dict(os.environ, OPENAI_API_KEY="wrong-provider" if deepseek else "offline-test-only", LLM_API_KEY="offline-test-only"), patch.object(codex.subprocess, "Popen", launch), patch.object(codex, "config", config), patch.object(codex, "DEEPSEEK_URL", endpoint[:-3]):
                    status = codex.execute(out, "deepseek-flash" if deepseek else "gpt-6.2-sol", "api-key", {"RUNNER_TEMP":tmp, "WEB_PORT":"1"},
                                           "Reply OK", timeout=80, idle=45)
                log = out.parent / "agent-errors.txt"
                self.assertTrue(seen, (status["status"], log.read_text(errors="replace")[-1000:] if log.exists() else ""))

                self.assertTrue(all(path.split("?")[0] == route and ok for path, ok in seen))
                if deepseek:
                    self.assertEqual(requests[0]["model"], "deepseek-flash")
                    self.assertIn("data:image/", json.dumps(requests[0]["input"]))
                    self.assertIn("observe", json.dumps(requests[0]["tools"]))
                return status
            finally:
                http.shutdown()
