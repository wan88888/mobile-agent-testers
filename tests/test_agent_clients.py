"""Credential-free checks of each noninteractive client contract."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from agents import Mission, MobileSession, WebSession, execute
from agents import clients
from agents.capabilities import TOOLS, register_tool
from agents.selection import select_model
from ci_agent import select


class Clients(unittest.TestCase):
    def test_select_and_plan(self):
        for selector, provider, key in (
            ("opencode:openai/gpt-5", "openai", "OPENAI_API_KEY"),
            ("opencode:anthropic/claude-sonnet-4-6", "anthropic", "ANTHROPIC_API_KEY"),
            ("opencode:google/gemini-2.5-flash", "google", "GEMINI_API_KEY"),
            ("gemini:gemini-2.5-flash", "google", "GEMINI_API_KEY"),
            ("goose:openai/gpt-4o", "openai", "OPENAI_API_KEY"),
            ("goose:anthropic/claude-sonnet-4-6", "anthropic", "ANTHROPIC_API_KEY"),
            ("codex:deepseek-flash", "deepseek", "LLM_API_KEY"),
        ):
            with self.subTest(selector=selector):
                selected = select_model(selector)
                self.assertEqual((selected.provider, selected.key), (provider, key))
                inputs = dict(model=selector, web_personas="amelie", web_url="local:visual-probe")
                output = subprocess.check_output([sys.executable, str(SCRIPTS / "ci_agent.py"), "plan"],
                                                 env={"DISPATCH_INPUTS": json.dumps(inputs)}, text=True)
                self.assertEqual(output.splitlines(), ["engine=" + selector.split(":")[0], "key=" + key])
                for extra in (dict(web_url="https://example.invalid"), dict(record_video=True),
                              dict(llm_base_url="https://example.invalid"), dict(map="robot")):
                    with self.assertRaises(ValueError):
                        select(dict(inputs, **extra))

    def test_invalid_selectors_and_mismatched_sessions(self):
        for bad in ("gemini:", "gemini:--flag", "opencode:openai/", "goose:/model", "goose:unknown/model",
                    "opencode:model", "opencode:openai/a/b", "goose:openai/m\nkey=other"):
            with self.assertRaises(ValueError):
                select_model(bad)
        for engine in ("opencode:openai/m", "gemini:m", "goose:openai/m"):
            with self.assertRaises(ValueError):
                execute(Mission("android", engine, "test"), WebSession(Path(), "api-key", {}))
            with self.assertRaises(ValueError):
                execute(Mission("web", engine, "test"))
            with self.assertRaisesRegex(ValueError, "api-key"):
                execute(Mission("ios", engine, "test"), MobileSession(Path(), "chatgpt", {}))

    def test_platform_config_and_key_isolation(self):
        for selector in ("opencode:google/m", "gemini:m", "goose:openai/m"):
            selected = select_model(selector)
            engine = selected.engine
            version = subprocess.CompletedProcess([], 0, clients.VERSIONS[engine])
            with self.subTest(engine=engine), tempfile.TemporaryDirectory() as tmp, \
                    patch.dict(os.environ, {selected.key: "key-only", "GITHUB_TOKEN": "sentinel"}, clear=True), \
                    patch("agents.clients.shutil.which", side_effect=lambda name: "/bin/" + name), \
                    patch("agents.clients.subprocess.run", return_value=version):
                base = Path(tmp)
                exe, env = clients.prepare(selected, base)
                self.assertNotIn("GITHUB_TOKEN", env)
                self.assertEqual(env["GOOGLE_GENERATIVE_AI_API_KEY" if engine == "opencode" else selected.key],
                                 "key-only")
                session = dict(IOS_AXE="/opt/axe", UDID="device", APP_ID="org.demo", RUNNER_TEMP=tmp,
                               WEB_PORT="unused", GITHUB_TOKEN="sentinel")
                bridge = clients.bridge_command(base, base / "a b", session, "ios", audit=True)
                self.assertIn("UDID=device", bridge)
                self.assertTrue(any(arg.startswith("MAT_AUDIT=") for arg in bridge))
                argv = clients.configure(selected, exe, env, base, bridge, "ios")
                self.assertNotRegex(str(argv) + "".join(f.read_text() for f in base.rglob("*") if f.is_file()),
                                    r"key-only|sentinel|unused|mobileweb")
                if engine == "opencode":
                    config = json.loads(Path(env["OPENCODE_CONFIG"]).read_text())
                    self.assertEqual(config["permission"], {"*": "deny", **{
                        "mobileios_" + tool: "allow" for tool in TOOLS["ios"]}})
                if engine == "gemini":
                    policy = Path(argv[argv.index("--admin-policy") + 1]).read_text()
                    self.assertIn('decision = "deny"', policy)
                    self.assertIn('mcpName = "mobileios"', policy)
                    self.assertNotIn("--yolo", argv)
                if engine == "goose":
                    self.assertIn("--no-profile", argv)
                    extension = argv[argv.index("--with-extension") + 1]
                    self.assertEqual(shlex.split(extension.partition(":")[2]), bridge)

    def test_events_require_engine_specific_completion(self):
        for engine, final in (
            ("opencode", {"type": "step_finish", "part": {"reason": "stop", "tokens": {"input": 5}}}),
            ("gemini", {"type": "result", "status": "success", "stats": {"input_tokens": 5}}),
            ("goose", {"type": "complete", "input_tokens": 5}),
        ):
            event = json.dumps(final)
            self.assertEqual(clients.parse_events(engine, [event])[:2], ("completed", {"input_tokens": 5}))
            self.assertEqual(clients.parse_events(engine, [event, "{"])[0], "invalid_jsonl")
            self.assertEqual(clients.parse_events(engine, ['{"type":"error","error":"Unauthorized"}', event])[0],
                             "auth")
            self.assertEqual(clients.parse_events(engine, [])[0], "incomplete")
        self.assertEqual(clients.parse_events("opencode", ['{"type":"complete"}'])[0], "incomplete")

    def test_audit_follows_successful_device_calls_only(self):
        class Server:
            def tool(self):
                return lambda fn: fn

        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, MAT_AUDIT=tmp + "/audit"):
            tool = register_tool(Server(), "web")

            @tool
            def finish(allowed):
                if not allowed:
                    raise ValueError("bad evidence")

            with self.assertRaises(ValueError):
                finish(False)
            path = Path(tmp) / "audit"
            self.assertFalse(path.exists())
            finish(True)
            self.assertEqual(json.loads(path.read_text()), {"tool": "mcp__mobile_web__finish", "allowed": True})
            with self.assertRaises(ValueError):
                tool(lambda: None)
