"""Opt-in real CLI + MCP + Chromium integration with scripted localhost API responses."""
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
from agents import clients, codex
from agents.selection import select_model
from web.prototype import challenge, run

MODELS = {"opencode": "openai/gpt-5", "gemini": "gemini-2.5-flash", "goose": "openai/gpt-4o", "codex": "gpt-5"}
STEPS = [("observe", {}), ("tap", {"x": 65, "y": 180}), ("tap", {"x": 190, "y": 310}),
         ("finish", {"score": 9, "issues": [], "report": "Tapped both targets. Screens 01, 02, 03.",
                     "receipt": "ABCDEF"})]


def responses(name, args, index, namespace):
    if name:
        item = dict(id=f"fc_{index}", type="function_call", call_id=f"call_{index}",
                    name=name, arguments=json.dumps(args), status="completed")
        if namespace:
            item["namespace"] = namespace
        start = dict(item, arguments="")
    else:
        item = dict(id="msg_1", role="assistant", type="message", status="completed",
                    content=[dict(type="output_text", text="OK", annotations=[])])
        start = dict(item, content=[])
    result = dict(id=f"resp_{index}", object="response", created_at=1723467061, model="gpt-5",
                  status="completed", output=[item], usage=dict(input_tokens=12, output_tokens=3, total_tokens=15))
    return [
        dict(type="response.created", response=dict(result, status="in_progress", output=[])),
        dict(type="response.output_item.added", output_index=0, item=dict(start, status="in_progress")),
        dict(type="response.function_call_arguments.delta" if name else "response.output_text.delta",
             output_index=0, item_id=item["id"], content_index=0, delta=json.dumps(args) if name else "OK"),
        dict(type="response.output_item.done", output_index=0, item=item),
        dict(type="response.completed", response=result),
    ]


def chat(name, args, index):
    message = dict(tool_calls=[dict(index=0, id=f"call_{index}", type="function",
                                    function=dict(name=name, arguments=json.dumps(args)))]) if name else dict(content="OK")
    return [dict(id=f"chatcmpl-{index}", object="chat.completion.chunk", created=1723467061, model="gpt-4o",
                 choices=[dict(index=0, delta=delta, finish_reason=reason)],
                 usage=dict(prompt_tokens=12, completion_tokens=3, total_tokens=15))
            for delta, reason in [(dict(message, role="assistant"), None), ({}, "tool_calls" if name else "stop")]]


def gemini(name, args):
    part = dict(functionCall=dict(name=name, args=args)) if name else dict(text="OK")
    return [dict(candidates=[dict(content=dict(role="model", parts=[part]), finishReason="STOP", index=0)],
                 usageMetadata=dict(promptTokenCount=12, candidatesTokenCount=3, totalTokenCount=15))]


class LocalAPI(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_GET(self):
        self.send_error(426)  # force Codex to use HTTP streaming

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        if "countTokens" in self.path:
            self.reply("application/json", '{"totalTokens": 12}')
            return
        tools = json.loads(raw).get("tools") or []
        namespace = next((t for t in tools if t.get("name") == "mcp__mobile_web"), {})
        if namespace:
            tools = namespace["tools"]
        elif tools and "functionDeclarations" in tools[0]:
            tools = tools[0]["functionDeclarations"]
        names = [t.get("function", t).get("name", "") for t in tools]
        name, args = None, {}
        # Some clients also send a session-title prompt with no tools.
        if tools:
            self.server.turns.append((names, b"iVBORw0KGgo" in raw))
            if len(self.server.turns) <= len(STEPS):
                action, args = STEPS[len(self.server.turns) - 1]
                name = next((t for t in names if t.endswith(action)), None)
        index = len(self.server.turns)
        if "streamGenerateContent" in self.path:
            events = gemini(name, args)
        elif "chat/completions" in self.path:
            events = chat(name, args, index)
        else:
            events = responses(name, args, index, namespace.get("name"))
        body = "".join(("event: " + e["type"] + "\n" if "type" in e else "") +
                       "data: " + json.dumps(e) + "\n\n" for e in events)
        if "chat/completions" in self.path:
            body += "data: [DONE]\n\n"
        self.reply("text/event-stream", body)

    def reply(self, mime, body):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body.encode())


@unittest.skipUnless(os.environ.get("MAT_CLI_TEST"), "requires selected CLI, MCP, Playwright and Chromium")
class WebTransport(unittest.TestCase):
    def test_selected_cli(self):
        engine = os.environ["MAT_CLI_TEST"]
        model = MODELS[engine]
        key = select_model(engine + ":" + model).key
        with ThreadingHTTPServer(("127.0.0.1", 0), LocalAPI) as http, tempfile.TemporaryDirectory() as tmp:
            http.turns = []
            threading.Thread(target=http.serve_forever, daemon=True).start()
            self.addCleanup(http.shutdown)
            url = f"http://127.0.0.1:{http.server_port}"
            original, codex_config = clients.configure, codex.config

            def configure(selected, exe, env, base, *args):
                argv = original(selected, exe, env, base, *args)
                env.update(OPENAI_HOST=url, GOOGLE_GEMINI_BASE_URL=url, HTTPS_PROXY="http://127.0.0.1:1",
                           NO_PROXY="localhost,127.0.0.1")
                if selected.engine == "opencode":
                    path = Path(env["OPENCODE_CONFIG"])
                    config = json.loads(path.read_text())
                    config["provider"] = {"openai": {"options": {"baseURL": url + "/v1"}}}
                    path.write_text(json.dumps(config))
                return argv

            def config(*args):
                return f'openai_base_url = "{url}/v1"\n' + codex_config(*args)

            out = Path(tmp) / "probe"
            with patch.dict(os.environ, {key: "offline-test-only"}), patch.object(clients, "configure", configure), \
                    patch.object(codex, "config", config), patch.object(challenge.secrets, "SystemRandom") as rng:
                rng.return_value.sample.return_value = [(65, 180), (190, 310)]
                rng.return_value.choices.return_value = list("ABCDEF")
                status = run.run(model, "api-key", out, engine)
            record = json.loads((out / "results/agent-run.json").read_text())
            self.assertEqual(status, 0, record)
            self.assertEqual((record["engine"], record["status"], record["distinct_frames"]), (engine, "verified", 3))
            self.assertEqual([c[1] for c in record["calls"]], [action for action, _ in STEPS])
            self.assertTrue(record["usage"]["input_tokens"])
            notes = (out / "results/bridge-progress.jsonl").read_text().splitlines()
            self.assertEqual(len({json.loads(note)["state"] for note in notes}), 3)
            self.assertEqual([png for _, png in http.turns[:4]], [False, True, True, True])
            self.assertEqual({name.rsplit("_", 1)[-1] for name in http.turns[0][0] if name != "load_skill"},
                             {"observe", "tap", "finish"})
