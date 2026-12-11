import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from agents import codex
from web.prototype.tools import Session


class CodexContract(unittest.TestCase):
    def test_tool_policy_denies_non_probe_tools(self):
        for tool in ("mcp__mobile_web__tap", "Bash", "apply_patch", "mcp__other__tap", "mcp__mobile_web__url"):
            result = subprocess.run([sys.executable, str(SCRIPTS / "agents/tool_gate.py")],
                                    input=json.dumps({"tool_name": tool}), text=True, capture_output=True)
            self.assertEqual(result.returncode == 0, tool == "mcp__mobile_web__tap")

    def test_web_prototype_never_falls_back_to_mobile_or_claude(self):
        p = subprocess.run([sys.executable, str(SCRIPTS / "run_agent.py"), "android",
                            "--model", "codex:m", "--prompt", "mission"], capture_output=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(b"for Android/iOS specify --device", p.stderr)

    def test_events_and_incomplete_stream(self):
        done = json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "cached_input_tokens": 8,
                                                                 "output_tokens": 2}})
        self.assertEqual(codex.parse_events([done, done])[:2], ("completed", {"input_tokens": 20,
                         "cached_input_tokens": 16, "output_tokens": 4}))
        for lines, expected in (([], "incomplete"), ([done, "{"], "invalid_jsonl"),
                                (['{"type":"turn.failed"}', done], "turn_failed")):
            self.assertEqual(codex.parse_events(lines)[0], expected)

    def test_api_mode_only_supplies_key_to_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "results/test"
            out.mkdir(parents=True)
            cli = Path(tmp) / "codex"
            cli.write_text("#!" + sys.executable + "\n" + """import json, os, sys
if sys.argv[1] == "--version":
    print("codex-cli """ + codex.CLI_VERSION + """")
    sys.exit(0)
assert os.environ.get("CODEX_API_KEY") == "test-key"
assert "GITHUB_TOKEN" not in os.environ and "OPENAI_API_KEY" not in os.environ
assert os.getcwd() != os.environ["CODEX_HOME"]
assert sys.stdin.read() == "mission"
print(json.dumps({"type": "turn.completed", "usage": {"output_tokens": 11}}))
""")
            cli.chmod(0o700)
            with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "GITHUB_TOKEN": "sentinel"}), \
                    patch("agents.codex.shutil.which", return_value=str(cli)):
                result = codex.execute(out, "test-model", "api-key", {"WEB_PORT": "1", "RUNNER_TEMP": tmp}, "mission")
                self.assertEqual(result["status"], "completed")
                self.assertEqual(result["usage"], {"output_tokens": 11})
            cfg = codex.config(out, out, {"WEB_PORT": "1", "RUNNER_TEMP": tmp})
            self.assertNotIn("test-key", cfg)
            self.assertIn('"/usr/bin/env"', cfg)
            self.assertIn('"tap", "finish"', cfg)

    def test_bridge_enforces_order_bounds_budget_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            obj = Session(Path(tmp))

            def call(kind, *args):
                if kind == "screen":
                    Path(args[0]).write_bytes(b"fake PNG for a transport test")
                    return {"w": 390, "h": 800}
                self.assertEqual((kind, args), ("tap", ("100", "300")))
                return {"ok": True}
            with patch("web.prototype.tools.call", side_effect=call):
                with self.assertRaises(ValueError):
                    obj.tap(100, 300)
                obj.observe()
                with self.assertRaises(ValueError):
                    obj.tap(390, 800)
                obj.tap(100, 300)
                obj.tap(100, 300)
                invalid = {"severity": "minor", "title": "Issue", "screen": "Home", "screens": ["99"]}
                with self.assertRaises(ValueError):
                    obj.finish("ABCDEF", "This report is long enough.", 7, [invalid])
                self.assertFalse((obj.out / "findings.json").exists())
                obj.finish("ABCDEF", "Evidence in screenshots 01, 02 and 03.", 8, [])
                with self.assertRaises(ValueError):
                    obj.tap(100, 300)
                self.assertEqual(json.loads((obj.out / "findings.json").read_text()), {"score": 8, "issues": []})
                self.assertEqual(len(list(obj.out.glob("*.png"))), 3)

    def test_supervisor_stops_descendant_after_leader_exits(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "leaked"
            child = "import time; from pathlib import Path; time.sleep(1); Path(%r).touch()" % str(marker)
            proc = subprocess.Popen([sys.executable, "-c", "import subprocess,sys; "
                                     "subprocess.Popen([sys.executable,'-c',sys.argv[1]])", child],
                                    start_new_session=True)
            proc.wait(timeout=5)
            codex.stop_group(proc)
            time.sleep(1.05)
            self.assertFalse(marker.exists())
