import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ci_agent import run, select


class AgentDispatch(unittest.TestCase):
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
                if argv[1].endswith("verify_android.py"):
                    self.assertNotIn("OPENAI_API_KEY",kw["env"])
                    return subprocess.CompletedProcess(argv,1)
                self.assertTrue(argv[1].endswith("/scripts/run_agent.py"))
                self.assertEqual(argv[argv.index("--auth")+1],"api-key")
                self.assertEqual(argv[argv.index("--device")+1],"emulator-5554")
                dest = Path(argv[argv.index("--out")+1])
                (dest/"results/anna").mkdir(parents=True)
                (dest/"results/anna/report.md").write_text("test")
                (dest/"mission.txt").write_text("blind mission")
                return subprocess.CompletedProcess(argv,0)
            with patch("ci_agent.subprocess.run",side_effect=command), patch("ci_agent.subprocess.check_output",return_value="emulator-5554"):
                self.assertEqual(run("android"),1)
            self.assertTrue(Path("results/anna/report.md").exists())
            self.assertTrue(Path("results/run-metadata/mission.txt").exists())
            os.chdir(cwd)
