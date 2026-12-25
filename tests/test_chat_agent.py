"""Offline contracts for the provider presets, API transport and bounded agent."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import agent_status
import chat_agent as agent
import llm_provider
import repair


class Providers(unittest.TestCase):
    def test_presets_and_actions_secret_selection(self):
        for name, host in {
            "openai": "api.openai.com/v1", "chatgpt": "api.openai.com/v1",
            "deepseek": "api.deepseek.com", "gemini": "generativelanguage.googleapis.com/v1beta/openai",
            "kimi": "api.moonshot.ai/v1", "kimi-cn": "api.moonshot.cn/v1", "agnes": "apihub.agnes-ai.com/v1",
        }.items():
            with self.subTest(name=name):
                secret = ("openai" if name == "chatgpt" else name).upper().replace("-", "_") + "_API_KEY"
                env = {"LLM_BASE_URL": name.upper(), "MODEL": "sonnet", secret: "private-token",
                       "CLAUDE_CODE_OAUTH_TOKEN": "unrelated-token", "PATH": os.environ["PATH"]}
                chat = agent.Chat(env)
                self.assertEqual(chat.key, "private-token")
                self.assertEqual(chat.provider.base, "https://" + host)
                self.assertNotEqual(chat.provider.model, "sonnet")
                plan = subprocess.check_output([sys.executable, "scripts/llm_provider.py", "--plan"],
                                               cwd=ROOT, env=env, text=True)
                self.assertEqual(plan, f"protocol=chat\nllm_secret={secret}\n")
                with patch.dict(os.environ, env, clear=True):
                    self.assertEqual(agent_status.secret_name(), secret)
                shell = subprocess.run(["bash", "-uc", 'source scripts/llm_env.sh || exit 3; '
                                        'echo "$LLM_CHAT $MODEL ${CLAUDE_CODE_OAUTH_TOKEN-unset}"'],
                                       cwd=ROOT, env=env, capture_output=True, text=True)
                self.assertEqual(shell.returncode, 0, shell.stderr)
                self.assertIn(f"1 {chat.provider.model} unset", shell.stdout)
                self.assertNotIn("token", shell.stdout + shell.stderr)

    def test_custom_url_must_use_generic_key_and_explicit_model(self):
        env = {"LLM_BASE_URL": "openai+https://gateway.example/v1/", "OPENAI_API_KEY": "wrong"}
        with self.assertRaisesRegex(ValueError, "model input"):
            agent.Chat(env)
        env["MODEL"] = "org/vision-v1"
        with self.assertRaisesRegex(ValueError, "LLM_API_KEY"):
            agent.Chat(env)
        chat = agent.Chat(dict(env, LLM_API_KEY="custom"))
        self.assertEqual(chat.key, "custom")
        self.assertEqual(chat.provider.base, "https://gateway.example/v1")
        self.assertEqual(chat.provider.model, env["MODEL"])

    def test_invalid_selector_or_credentials(self):
        for selector in ("unknown", "openai+http://example.org", "openai+https://user:x@example.org",
                         "openai+https://host?token=foo", "openai+https://host/#x", "openai\nllm_secret=other"):
            with self.assertRaises(ValueError):
                llm_provider.resolve(selector, "model")
        with self.assertRaisesRegex(ValueError, "GEMINI_API_KEY"):
            agent.Chat({"LLM_BASE_URL": "gemini", "OPENAI_API_KEY": "wrong", "LLM_API_KEY": "other"})

    def test_cli_and_vision_routes_agree_with_the_runner(self):
        for selector, model, protocol, key in (
            ("", "codex", "codex", "OPENAI_API_KEY"),
            ("https://example.org/v1", "codex:deployment", "codex", "LLM_API_KEY"),
            ("", "gemini:vision", "gemini", "GEMINI_API_KEY"),
            ("", "opencode:provider/vision", "opencode", "LLM_API_KEY"),
            ("gemini", "gemini-vision", "chat", "LLM_API_KEY"),
            ("openai+https://api.deepseek.com", "deepseek-flash", "chat", "LLM_API_KEY"),
        ):
            with self.subTest(selector=selector, model=model):
                env = dict(PATH=os.environ["PATH"], MODEL=model, LLM_BASE_URL=selector, GITHUB_ACTIONS="true")
                provider = llm_provider.configured(env)
                self.assertEqual(provider.protocol, protocol)
                with self.assertRaises(ValueError):
                    llm_provider.preflight(provider, env)
                env[key] = "fake"
                llm_provider.preflight(provider, env)
                script = 'source scripts/llm_env.sh || exit 1; echo "$AGENT_CLI"'
                result = subprocess.check_output(["bash", "-uc", script], cwd=ROOT, env=env, text=True)
                self.assertEqual(result.splitlines()[-1], protocol)

    def test_workflow_routes_only_selected_key(self):
        workflow = (ROOT / ".github/workflows/agent-testers.yml").read_text()
        self.assertEqual(workflow.count("secrets[needs.plan.outputs.llm_secret]"), 3)
        self.assertEqual(workflow.count("protocol == 'claude' && secrets.ANTHROPIC_API_KEY"), 1)
        self.assertEqual(workflow.count("protocol == 'claude' || needs.plan.outputs.mcp_key == "
                                        "'ANTHROPIC_API_KEY') && secrets.ANTHROPIC_API_KEY"), 3)
        android = workflow.split("\n  android:", 1)[1].split("\n  ios:", 1)[0]
        keys = [line for line in android.splitlines() if "secrets." in line or "secrets[" in line]
        agent_keys = [line for line in keys if "API_KEY:" in line or "CLAUDE_CODE_OAUTH_TOKEN:" in line]
        self.assertEqual(len(agent_keys), 5)
        for line in agent_keys:
            self.assertIn("android_agent == '1'", line)
        self.assertLess(workflow.index("llm_provider.py --check"), workflow.index("  build-android:"))


class Agent(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        env = patch.dict(os.environ, {"PERSONA": "anna", "BRIEF": "AGENT_BRIEF.md", "LLM_BASE_URL": "gemini",
                                     "GITHUB_ACTIONS": "true", "LLM_API_KEY": "private-token", "PATH": os.environ["PATH"]}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.out = Path("results/anna")
        self.out.mkdir(parents=True)
        for name in ("AGENT_BRIEF.md", "personas.json"):
            Path(name).write_bytes((ROOT / name).read_bytes())
        self.png = self.out / "01.png"
        self.png.write_bytes(b"png")
        self.chat = agent.Chat(os.environ)

    @staticmethod
    def reply(message):
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(message)}}],
                                      "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode())

    def test_screenshot_action_followup_and_report(self):
        def tool(argv):
            if argv[1].endswith("screen.py"):
                (self.out / (argv[-1] + ".png")).write_bytes(b"png")
                return "screenshot: screen (screen 360x800; image is half size)"
            self.assertEqual(argv, ["adb", "shell", "input", "tap", "50", "32"])
        findings = {"score": 8, "issues": [{"severity": "minor", "screen": "home", "screens": ["02"],
                                            "title": "cropped button"}]}
        replies = [self.reply({"action": "tap", "args": [50, 32], "note": "opened menu"}),
                   self.reply({"action": "finish", "report": "Private QA report", "findings": findings})]
        with patch.object(agent, "run_tool", side_effect=tool) as run, patch.object(agent.time, "sleep"), \
                patch.object(agent, "build_opener") as http, patch("sys.stdout", new_callable=io.StringIO) as out:
            http.return_value.open.side_effect = replies
            self.assertEqual(agent.main("android", str(self.out), "Explore"), 0)
            req = http.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, self.chat.provider.base + "/chat/completions")
            self.assertEqual(req.get_header("Authorization"), "Bearer private-token")
            self.assertNotIn(b"private-token", req.data)
            content = json.loads(req.data)["messages"][1]["content"]
            self.assertIn("opened menu", content[0]["text"])
            self.assertEqual(content[1]["image_url"]["url"], "data:image/png;base64,cG5n")
            self.assertEqual(run.call_count, 3)
            result = json.loads(out.getvalue())
        self.assertEqual(result["num_turns"], 2)
        self.assertEqual(result["usage"], {"input_tokens": 20, "output_tokens": 10})
        self.assertEqual(json.loads((self.out / "findings.json").read_text()), findings)
        self.assertIn("Private QA report", (self.out / "report.md").read_text())

    def test_retry_bad_answers_on_same_screen_without_running_them(self):
        bad = {"action": "finish", "report": "Report", "findings": {"score": 7, "issues": [
            {"severity": "major", "title": "Issue", "screen": "Home", "screens": ["99"]}]}}
        with patch.object(agent, "run_tool", return_value="screenshot: 01.png (360x800 CSS px; ...)") as run, \
                patch.object(self.chat, "ask", side_effect=["invalid", '{"action":"bash"}', json.dumps(bad)]):
            with self.assertRaisesRegex(RuntimeError, "three attempts"):
                agent.explore(self.chat, "web", self.out, "Explore")
        self.assertEqual(run.call_count, 1)
        self.assertFalse((self.out / "report.md").exists())

    def test_map_uses_robot_report_and_writes_separate_results(self):
        folder = self.out / "agent"
        folder.mkdir()
        Path("briefs").mkdir()
        Path("briefs/map.md").write_text("Map the test app")
        robot = self.out / "report.md"
        robot.write_text("Blocked sign-in")
        findings = {"mode": "map", "issues": [], "screens_found": [{"name": "Home", "screens": ["01"]}]}
        response = json.dumps({"action": "finish", "report": "Agent map", "findings": findings})
        with patch.object(agent, "run_tool", return_value="screenshot: 01.png (screen 600x800; ...)"), \
                patch.object(self.chat, "ask", return_value=response) as ask:
            agent.explore(self.chat, "android", folder, "Explore")
        self.assertIn("Map the test app", ask.call_args.args[0])
        self.assertIn("Blocked sign-in", ask.call_args.args[1])
        self.assertEqual(robot.read_text(), "Blocked sign-in")
        self.assertEqual(json.loads((folder / "findings.json").read_text()), findings)

    def test_no_arbitrary_commands_or_paths(self):
        for kind, args in (("url", ["file:///tmp"]), ("bash", ["ls"]), ("tap", [True, 1]),
                           ("swipe", [0, 0, 301, 10]), ("back", [";ls"]), ("type", ["a", "b"])):
            with self.assertRaises(ValueError):
                agent.command("android", kind, args, (300, 600))
        self.assertEqual(agent.command("ios", "tap", [5, 6], (100, 100)),
                         ["bash", "scripts/ios/gesture.sh", "tap", "5", "6"])
        self.assertEqual(agent.command("web", "choose", [10, 8, "New York"], (100, 100))[-1], "New York")
        os.environ["BRIEF"] = "../private.md"
        with self.assertRaises(ValueError):
            agent.instructions("android", self.out, "test")
        with patch.object(subprocess, "run") as runner:
            agent.run_tool(["sleep", "2"])
            self.assertNotIn("LLM_API_KEY", runner.call_args.kwargs["env"])

    def test_retry_only_transient_and_hide_error_body(self):
        def error(code):
            return HTTPError("https://host", code, "private-token", {}, io.BytesIO(b"private-token"))
        with patch.object(self.chat.http, "open", side_effect=[error(429), error(401)]) as send, \
                patch.object(agent.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "^API error: 401$"):
                self.chat.ask("mission", "screen", self.png)
            self.assertEqual(send.call_count, 2)
        self.assertIsNone(agent.NoRedirect().redirect_request(None, None, 302, "", {}, "https://elsewhere"))

    def test_repair_uses_only_requested_screenshot(self):
        run = Mock(return_value=(0, json.dumps({"result": '{"stepId":"s2"}'})))
        proposal, _ = repair.ask_agent("repair prompt", {"LLM_CHAT": "1"}, run, self.out, self.png)
        self.assertEqual(proposal, {"stepId": "s2"})
        self.assertEqual(run.call_args.args[0], ["python3", "scripts/chat_agent.py", "repair",
                                                  str(self.png), "repair prompt"])


if __name__ == "__main__":
    unittest.main()
