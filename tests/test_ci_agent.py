import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ci_agent import plan, record_facts, run, select


class AgentDispatch(unittest.TestCase):
    def test_standard_dispatch_keeps_platform_features_and_custom_providers(self):
        for model in ("sonnet", "gemini", "gemini:gemini-2.5-flash", "codex", "codex:gpt-5",
                      "opencode:openrouter/vendor/model"):
            with self.subTest(model=model):
                self.assertIsNone(plan(dict(model=model, web_url="https://example.invalid",
                                            web_personas="all", brief="briefs/map.md", map="robot+agent")))
        for model in ("vendor/custom", "codex:azure/deployment", "codex:deepseek-flash"):
            self.assertIsNone(plan(dict(model=model, llm_base_url="https://example.invalid")))

    def test_isolated_dispatch_selects_only_the_requested_provider(self):
        for model, engine, key in (("mcp:codex:gpt-5", "codex", "OPENAI_API_KEY"),
                                   ("mcp:opencode:google/gemini", "opencode", "GEMINI_API_KEY"),
                                   ("mcp:gemini:flash", "gemini", "GEMINI_API_KEY"),
                                   ("goose:anthropic/sonnet", "goose", "ANTHROPIC_API_KEY"),
                                   ("codex:deepseek-flash", "codex", "LLM_API_KEY")):
            with self.subTest(model=model):
                selected = plan(dict(model=model))
                self.assertEqual((selected.engine, selected.key), (engine, key))
        for model in ("mcp:codex", "mcp:sonnet", "goose", "goose:google/m", "mcp:opencode:unknown/m"):
            with self.subTest(model=model), self.assertRaises(ValueError):
                plan(dict(model=model))
        with self.assertRaises(ValueError):
            plan(dict(model="goose:openai/m", web_personas="amelie", web_url="https://example.invalid"))

    def test_isolated_screens_and_usage_reach_ci_policy(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"FAIL_ON": "agent"}, clear=True):
            out = Path(tmp)
            results = out / "results"
            folder = results / "amelie"
            folder.mkdir(parents=True)
            (folder / "findings.json").write_text('{"issues":[]}')
            (results / "agent-run.json").write_text(json.dumps({
                "status": "verified", "calls": [["observe"]], "usage": {"input_tokens": 14}}))
            selected = plan({"model": "goose:openai/demo"})
            # The intentional failure must not log a workflow error annotation.
            from functools import partial
            with patch("ci_agent.subprocess.run", partial(subprocess.run, capture_output=True)):
                self.assertNotEqual(record_facts(out, "web", "amelie", selected, 0), 0)
            (results / "bridge-progress.jsonl").write_text('{"nn":"01","state":"start"}\n')
            self.assertEqual(record_facts(out, "web", "amelie", selected, 0), 0)
            facts = json.loads((folder / "facts.json").read_text())
            self.assertEqual(facts["agent"]["ended"], "ok")
            self.assertEqual(facts["screens"]["taken"], 1)
            summary = json.loads((results / "agent-output.json").read_text())
            self.assertEqual(summary["modelUsage"]["demo"]["inputTokens"], 14)

    def test_existing_invocations_and_explicit_opt_in(self):
        for inputs in ({}, {"model":"sonnet"}, {"model":"vendor/custom", "llm_base_url":"https://example.invalid"}):
            self.assertEqual(select(inputs), "claude")
        self.assertEqual(select({"model":"codex:gpt-6.2-sol","replay_path":True}), "codex")
        self.assertEqual(select({"model":"codex:deepseek-flash"}), "codex")
        with self.assertRaises(ValueError):
            select({"model":"codex:deepseek-v4-pro"})
        with patch.dict(os.environ, {"MODEL":"codex:deepseek-flash","PERSONA":"anna","OPENAI_API_KEY":"wrong-provider"}, clear=True):
            with self.assertRaisesRegex(ValueError, "LLM_API_KEY"):
                run("android")
        for extras in ({"model":"codex:"},{"brief":"briefs/map.md"},{"bug_report":"#1"},{"map":"robot"},
                       {"llm_base_url":"https://example.invalid"},{"repair":"2"},{"replay_traces":"traces/demo-app"},
                       {"web_personas":"amelie","web_url":"https://example.invalid"}):
            with self.subTest(extras=extras), self.assertRaises(ValueError):
                select(dict({"model":"codex:m"}, **extras))
        self.assertEqual(select(dict(model="codex:m",web_personas="amelie",web_url="local:visual-probe")),"codex")

    def test_failed_replay_propagates_and_keeps_encrypted_artifact_inputs(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, dict(
            RUNNER_TEMP=tmp, OPENAI_API_KEY="fixture", REPLAY_PATH="true", APP_ID="org.demo",
            MODEL="codex:m", PERSONA="anna"), clear=True):
            cwd = os.getcwd()
            self.addCleanup(os.chdir,cwd)
            os.chdir(tmp)
            def command(argv, **kw):
                if argv[1].endswith("run_facts.py"):
                    self.assertNotIn("OPENAI_API_KEY", kw["env"])
                    return subprocess.CompletedProcess(argv, 0)
                if argv[1].endswith("verify_android.py"):
                    self.assertNotIn("OPENAI_API_KEY",kw["env"])
                    return subprocess.CompletedProcess(argv,1)
                self.assertTrue(argv[1].endswith("/scripts/run_agent.py"))
                self.assertEqual(argv[argv.index("--auth")+1],"api-key")
                self.assertEqual(argv[argv.index("--device")+1],"emulator-5554")
                dest = Path(argv[argv.index("--out")+1])
                (dest/"results/anna").mkdir(parents=True)
                (dest/"results/agent-run.json").write_text('{"status":"finished"}')
                (dest/"results/anna/report.md").write_text("test")
                (dest/"mission.txt").write_text("blind mission")
                return subprocess.CompletedProcess(argv,0)
            with patch("ci_agent.subprocess.run",side_effect=command), patch("ci_agent.subprocess.check_output",return_value="emulator-5554"):
                self.assertEqual(run("android"),1)
            self.assertTrue(Path("results/anna/report.md").exists())
            self.assertTrue(Path("results/run-metadata/mission.txt").exists())
            os.chdir(cwd)
