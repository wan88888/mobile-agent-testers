"""Pre-build credential checks and the short visual Web test. No paid calls."""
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
import chat_agent
import llm_provider


class Plan(unittest.TestCase):
    def plan(self, **inputs):
        env = dict(A="anna", I="none", W="none", U="", MAP="none", REPLAY_TRACES="", REPAIR="",
                   HAS_PASSPHRASE="true", PATH=os.environ["PATH"])
        proc = subprocess.run(["bash", "scripts/plan.sh"], env={**env, **inputs}, cwd=ROOT,
                              capture_output=True, text=True)
        if proc.returncode:
            raise ValueError(proc.stderr)
        return dict(line.split("=", 1) for line in proc.stdout.splitlines())

    def test_smoke_disables_mobile_and_requires_no_build_secret(self):
        plan = self.plan(W="smoke", I="clara", HAS_PASSPHRASE="false")
        self.assertEqual((plan["android"], plan["ios"], plan["smoke"], plan["needs_model"]), ("[]", "[]", "1", "1"))
        self.assertEqual([row["persona"] for row in json.loads(plan["web"])], ["amelie"])
        with self.assertRaisesRegex(ValueError, "ARTIFACT_PASSPHRASE"):
            self.plan(HAS_PASSPHRASE="false")
        with self.assertRaisesRegex(ValueError, "web_url"):
            self.plan(W="tom")

    def test_local_probe_requires_adapter_and_preserves_build_checks(self):
        inputs = dict(W="amelie", U="local:visual-probe", HAS_PASSPHRASE="false")
        with self.assertRaisesRegex(ValueError, "isolated CLI"):
            self.plan(A="none", **inputs)
        with self.assertRaisesRegex(ValueError, "ARTIFACT_PASSPHRASE"):
            self.plan(MAT_ENGINE="codex", **inputs)
        plan = self.plan(A="none", MAT_ENGINE="codex", **inputs)
        self.assertEqual([row["persona"] for row in json.loads(plan["web"])], ["amelie"])
        self.assertEqual(plan["smoke"], "0")

    def test_replays_robots_and_mixed_runs(self):
        for case in ({"REPLAY_TRACES": "traces/demo"}, {"REPLAY_TRACES": "x", "REPAIR": "0"},
                     {"MAP": "robot"}, {"MAP": "changes"}):
            self.assertEqual(self.plan(**case)["needs_model"], "0")
        for case in ({"REPLAY_TRACES": "x", "REPAIR": "3, public"}, {"MAP": "robot+agent"}, {}):
            self.assertEqual(self.plan(**case)["android_agent"], "1")
        mixed = self.plan(MAP="robot", W="tom", U="https://example.org")
        self.assertEqual((mixed["android_agent"], mixed["needs_model"]), ("0", "1"))

    def test_preflight_never_prints_credentials(self):
        for name, (_, secret, _) in llm_provider.PRESETS.items():
            for value in ("", "fake-private", "fake-private\ninjected"):
                env = dict(GITHUB_ACTIONS="true", LLM_BASE_URL=name, LLM_API_KEY=value, WEB_SMOKE="1")
                p = subprocess.run([sys.executable, "scripts/llm_provider.py", "--check"], env=env,
                                   cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(p.returncode == 0, value == "fake-private")
                self.assertNotIn("fake-private", p.stdout + p.stderr)
                if p.returncode:
                    self.assertIn(secret, p.stderr)

    def test_preflight_legacy_paths(self):
        claude = llm_provider.resolve("", "sonnet")
        with self.assertRaisesRegex(ValueError, "CLAUDE_CODE_OAUTH_TOKEN"):
            llm_provider.preflight(claude, {"LLM_API_KEY": "unrelated"})
        for key in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"):
            llm_provider.preflight(claude, {key: "ok"})
        with self.assertRaisesRegex(ValueError, "Chat Completions"):
            llm_provider.preflight(claude, {"WEB_SMOKE": "1"})
        with self.assertRaisesRegex(ValueError, "model ID"):
            llm_provider.preflight(llm_provider.resolve("https://example.org", "sonnet"), {"LLM_API_KEY": "ok"})
        llm_provider.preflight(llm_provider.resolve("https://example.org", "vision"), {"LLM_API_KEY": "ok"})


class Smoke(unittest.TestCase):
    def test_limit_counts_http_retries_and_stops_at_five(self):
        chat = chat_agent.Chat(dict(LLM_BASE_URL="deepseek", DEEPSEEK_API_KEY="test", WEB_SMOKE="1"))
        chat.http = Mock()
        chat.http.open.side_effect = [HTTPError("url", 503, "unavailable", {}, io.BytesIO()) for _ in range(5)]
        with patch.object(chat_agent.time, "sleep"):
            for _ in range(3):
                with self.assertRaises(RuntimeError):
                    chat.ask("task", "screen", Path(__file__))
        self.assertEqual(chat.http.open.call_count, 5)

    def test_rejects_premature_finish_and_incorrect_receipt(self):
        answer = {"findings": {"receipt": "12345"}}
        with self.assertRaises(ValueError):
            chat_agent.verify_smoke(answer, 2, True)
        with self.assertRaises(ValueError):
            chat_agent.verify_smoke({}, 3, True)
        with patch.object(chat_agent, "run_tool", side_effect=subprocess.CalledProcessError(1, "test")):
            with self.assertRaises(ValueError):
                chat_agent.verify_smoke(answer, 3, True)

    def test_three_taps_and_private_receipt_check(self):
        def tool(argv):
            if argv[1].endswith("screen.py"):
                return "screenshot: screen (412x839 CSS px; positions on image)"
            if argv[1].endswith("browser.py"):
                self.assertEqual(argv[2:], ["verify-receipt", "12345"])
            else:
                self.assertEqual(argv[2:], ["tap", "100", "230"])

        chat = Mock()
        done = {"action": "finish", "report": "No taps remained. Not tested.", "findings": {"score": 9, "issues": [],
                                                                           "receipt": "12345"}}
        chat.ask.side_effect = ['{"action":"tap","args":[100,230]}'] * 3 + [json.dumps(done)]
        with tempfile.TemporaryDirectory() as path, patch.object(chat_agent, "run_tool", side_effect=tool) as run, \
                patch.dict(os.environ, WEB_SMOKE="1", WEB_URL="about:blank", PERSONA="amelie"):
            chat_agent.explore(chat, "web", Path(path), "ignored")
            self.assertTrue((Path(path) / "findings.json").is_file())
            report = (Path(path) / "report.md").read_text(encoding="utf-8")
            self.assertNotIn("Not tested", report)
            self.assertIn("12345", report)
            self.assertIn("Show receipt", report)
            log = json.loads((Path(path) / "smoke-actions.json").read_text())
            self.assertEqual(log["verifiedReceipt"], "12345")
            self.assertEqual(log["actions"], [{"action": "tap", "args": [100, 230]}] * 3)
            self.assertEqual(run.call_count, 8)
            self.assertEqual(chat.ask.call_count, 4)
            self.assertNotIn("12345", str(chat.ask.call_args_list))

    def test_external_site_stops_at_three_actions(self):
        chat = Mock()
        chat.ask.return_value = '{"action":"scroll","args":["down"]}'
        with tempfile.TemporaryDirectory() as path, \
                patch.object(chat_agent, "run_tool", return_value="screen (412x839 CSS px)") as run, \
                patch.dict(os.environ, WEB_SMOKE="1", WEB_URL="https://example.org", PERSONA="amelie"):
            with self.assertRaisesRegex(RuntimeError, "Invalid agent response"):
                chat_agent.explore(chat, "web", Path(path), "ignored")
            log = json.loads((Path(path) / "smoke-actions.json").read_text())
            self.assertEqual(log["actions"], [{"action": "scroll", "args": ["down"]}] * 3)
        self.assertEqual(sum(call.args[0][0] == "bash" for call in run.call_args_list), 3)


if __name__ == "__main__":
    unittest.main()
