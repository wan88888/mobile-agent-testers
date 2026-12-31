"""Offline contracts for the TestHub preview and restricted local report reader."""
from http.client import HTTPConnection
import json
from pathlib import Path
import re
import shlex
import tempfile
import threading
import unittest
from unittest.mock import patch

import testhub


class Preview(unittest.TestCase):
    def plan(self, **options):
        params = dict(repo="me/fork", kind="smoke", provider="deepseek")
        return testhub.plan({**params, **options})

    def test_fork_and_smoke(self):
        for provider, (_, secret, _) in testhub.PRESETS.items():
            with self.subTest(provider=provider):
                result = self.plan(provider=provider)
                self.assertEqual(result["secret"], secret)
                args = shlex.split(result["command"].replace("\\\n", ""))
                self.assertEqual(args[:5], ["gh", "workflow", "run", "agent-testers.yml", "-R"])
                self.assertEqual(args[5], "me/fork")
                self.assertEqual(args[6:], ["-f", "android_personas=none", "-f", "ios_personas=none",
                                            "-f", "web_personas=smoke", "-f", "llm_base_url=" + provider])

    def test_shared_key_requires_explicit_choice(self):
        shared = self.plan(provider="deepseek-shared")
        self.assertIn("LLM_API_KEY", shared["secret"])
        self.assertIn("llm_base_url=openai+https://api.deepseek.com", shared["command"])
        self.assertIn("model=deepseek-flash", shared["command"])
        self.assertNotIn("LLM_API_KEY", self.plan()["secret"])

    def test_platform_selection(self):
        command = self.plan(kind="android", ids=["anna","malik","anna"], provider="codex", model="gpt-5",
                            custom=True, source="me/app", directory="app/android", app="com.example.app")["command"]
        for arg in ("model=codex:gpt-5", "android_personas=anna,malik", "ios_personas=none", "web_personas=none",
                    "source_repo=me/app", "app_dir=app/android", "app_id=com.example.app"):
            self.assertIn(arg, command)
        self.assertNotIn("llm_base_url", command)
        site = self.plan(kind="web", ids=["amelie"], url="https://example.org/test", provider="claude")
        self.assertIn("web_url=https://example.org/test", site["command"])
        self.assertIn("ios_personas=clara", self.plan(kind="ios", ids=["clara"])["command"])

    def test_invalid_commands(self):
        for options in (dict(kind="ios", ids=["anna"]), dict(kind="android", ids=[]),
                        dict(provider="codex"), dict(provider="claude"), dict(provider="https://untrusted"),
                        dict(repo="-R/other"), dict(repo="me/repo\necho fail"), dict(model="$(echo bad)"),
                        dict(custom=True, url=""), dict(custom=True, url="https://user:pass@example.org"),
                        dict(custom=True, url="https://example.org/?token=private"),
                        dict(kind="ios", ids=["clara"], custom=True, source="me/app", directory="../", app="a.b")):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.plan(**options)

    def test_unique_ids(self):
        html = (testhub.ROOT / "testhub/index.html").read_text(encoding="utf-8")
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)))


class LocalReports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.runs = Path(tmp.name) / "runs"
        runs = patch.object(testhub, "RUNS", self.runs)
        runs.start()
        self.addCleanup(runs.stop)
        self.folder = self.runs / "42/anna/results/anna"
        self.folder.mkdir(parents=True)
        (self.folder / "findings.json").write_text(json.dumps(dict(score=8, issues=[
            dict(title="<script>", screens=["01", "../../private", 2], severity="major")])))
        (self.folder / "01.png").write_bytes(b"\x89PNG\r\n\x1a\nexample")
        (self.folder / "trace.params.json").write_text("private")

    def test_local_and_collected(self):
        other = self.runs / "web-check/results/amelie"
        other.mkdir(parents=True)
        (other / "findings.json").write_text('{"issues":[]}')
        (other.parent / "agent-run.json").write_text('{"status":"unverified_report"}')
        index = {r["id"]: r["rows"][0] for r in testhub.history()}
        self.assertEqual(index["42"]["count"], 1)
        self.assertEqual(index["web-check"]["count"], 0)
        self.assertEqual(index["web-check"]["status"], "unverified_report")
        self.assertNotIn("issues", index["42"])
        detail = testhub.describe(self.runs / "42", True)
        self.assertEqual(detail["rows"][0]["issues"][0]["screens"], ["01"])
        self.assertNotIn("private", str(detail))

    def test_invalid_findings_are_not_clean(self):
        for raw in ("{", "[]", '{"issues":[1]}', '{"issues":null}'):
            (self.folder / "findings.json").write_text(raw)
            self.assertIsNone(testhub.history()[0]["rows"][0]["count"])
        (self.folder.parent / "agent-output.json").write_text('{"is_error":true}')
        self.assertEqual(testhub.history()[0]["rows"][0]["status"], "error")

    def smoke_row(self, output, findings, log=None, ended="ok"):
        person = self.runs / "web/results/amelie"
        person.mkdir(parents=True, exist_ok=True)
        (person.parent / "agent-output.json").write_text(json.dumps(output))
        (person / "facts.json").write_text(json.dumps({"platform": "web", "agent": {"ended": ended}}))
        (person / "findings.json").write_text(json.dumps(findings))
        (person / "report.md").write_text("Not tested because no taps remained")
        if log is not None:
            (person / "smoke-actions.json").write_text(json.dumps(log))
        return testhub.describe(self.runs / "web", True)["rows"][0]

    def test_verified_legacy_receipt_overrides_generic_ok_and_model_prose(self):
        output = dict(is_error=False, smoke="receipt_verified")
        findings = dict(receipt="37157", issues=[], score=10)
        row = self.smoke_row(output, findings)
        self.assertEqual(row["smoke"]["steps"], [])
        self.assertNotIn("Not tested", row["report"])
        progress = self.runs / "web/results/amelie/progress.jsonl"
        frames = [["Start a practice order", "Start"], ["Review your order", "Confirm"],
                  ["Order confirmed", "Show receipt"], ["Receipt"]]
        lines = [json.dumps({"nn": f"{i:02d}", "texts": texts}) for i, texts in enumerate(frames, 1)]
        progress.write_text("\n".join(lines))
        row = self.smoke_row(output, findings)
        self.assertEqual(row["status"], "receipt_verified")
        self.assertEqual(row["smoke"]["receipt"], "37157")
        self.assertTrue(row["smoke"]["inferred"])
        steps = row["smoke"]["steps"]
        self.assertEqual([s["button"] for s in steps], ["Start", "Confirm", "Show receipt"])
        self.assertEqual([s["after"] for s in steps], ["02", "03", "04"])
        self.assertIn("37157", row["report"])
        self.assertNotIn("Not tested", row["report"])
        progress.write_text("\n".join([lines[0], lines[2], lines[3]]))
        self.assertEqual(self.smoke_row(output, findings)["smoke"]["steps"], [])

    def test_runner_only_can_verify_a_receipt(self):
        output = dict(is_error=False, smoke="receipt_verified")
        findings = dict(receipt="37157", issues=[])
        log = dict(fixture=True, verifiedReceipt="37157",
                   actions=[dict(action="tap", args=[120, 203], note="private")] * 3)
        row = self.smoke_row(output, findings, log)
        self.assertTrue(row["smoke"]["verified"])
        self.assertEqual(row["smoke"]["steps"][0]["point"], [120, 203])
        self.assertNotIn("private", str(row))
        self.assertFalse(self.smoke_row(output, findings, log, ended="stuck")["smoke"]["verified"])
        self.assertFalse(self.smoke_row(dict(output, is_error=True), findings, log)["smoke"]["verified"])
        self.assertFalse(self.smoke_row({}, findings, log)["smoke"]["verified"])
        findings["receipt"] = "12345"
        self.assertFalse(self.smoke_row(output, findings, log)["smoke"]["verified"])

    def test_site_smoke_uses_real_gestures_without_practice_order(self):
        log = dict(fixture=False, actions=[dict(action="scroll", args=["down"])])
        row = self.smoke_row(dict(is_error=False, smoke="site_checked"), dict(issues=[]), log)
        self.assertEqual(row["status"], "site_checked")
        self.assertFalse(row["smoke"]["fixture"])
        self.assertEqual(row["smoke"]["steps"][0]["title"], "向下滚动")
        self.assertTrue(row["report"])

    def test_no_symlink_descent(self):
        (self.runs / "shortcut").symlink_to(self.runs / "42")
        (self.runs / "42/results").symlink_to(self.folder.parent)
        (self.folder / "report.md").symlink_to(self.folder / "trace.params.json")
        (self.folder / "02.png").symlink_to(self.folder / "01.png")
        self.assertEqual([r["id"] for r in testhub.history()], ["42"])
        rows = testhub.describe(self.runs / "42", True)["rows"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["report"], "")
        self.assertEqual(rows[0]["shots"], ["01"])

    def test_loopback_api(self):
        server = testhub.ThreadingHTTPServer(("127.0.0.1", 0), testhub.Handler)
        self.addCleanup(server.server_close)
        server.token = "test-token"
        server.tasks = testhub.Tasks(self.runs)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)

        def request(path, data=None, **headers):
            conn = HTTPConnection(*server.server_address, timeout=3)
            try:
                conn.request("POST" if data else "GET", path, data, {"X-TestHub": server.token, **headers})
                resp = conn.getresponse()
                return resp.status, resp.read()
            finally:
                conn.close()

        self.assertEqual(request("/api/runs", **{"X-TestHub": ""})[0], 403)
        self.assertEqual(request("/api/runs", Host="other.example")[0], 403)
        self.assertEqual(request("/api/runs", Origin="https://other.example")[0], 403)
        self.assertEqual(request("/api/runs/42/0/01")[0], 200)
        self.assertEqual(request("/analysis.js")[0], 200)
        self.assertEqual(request("/api/compare/42/43", **{"X-TestHub": ""})[0], 403)
        self.assertEqual(request("/api/compare/42/42")[0], 400)
        self.assertEqual(request("/api/compare/42/..")[0], 404)
        self.assertEqual(request("/api/compare/42/43")[0], 404)
        (self.runs / "shortcut").symlink_to(self.runs / "42")
        self.assertEqual(request("/api/compare/42/shortcut")[0], 404)
        other = self.runs / "43/results/anna"
        other.mkdir(parents=True)
        (other / "findings.json").write_text('{"score":7,"issues":[]}')
        status, comparison = request("/api/compare/42/43")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(comparison)["issues"]["onlyA"][0]["a"][0]["screens"], ["01"])
        self.assertNotIn(b"private", comparison)
        self.assertEqual(request("/api/plan", '{"kind":"web"}')[0], 400)
        self.assertEqual(request("/api/plan", '{"kind":"smoke","repo":"a/b","provider":"openai"}')[0], 200)
        for path in ("/api/runs/42/0/../01", "/api/runs/42/0/trace.params.json", "/runs/42/SUMMARY.md",
                     "/api/runs/42/0/9999", "/api/runs/..", "/testhub.py"):
            self.assertEqual(request(path)[0], 404)
        self.assertEqual(request("/api/demo")[0], 200)
        with patch.object(testhub, "ROOT", self.runs.parent):
            self.assertEqual(request("/api/storage", **{"X-TestHub": ""})[0], 403)
            cleanup = "/api/storage/clean"
            self.assertEqual(request(cleanup)[0], 404)
            self.assertEqual(request(cleanup, "{}", Origin="https://other.example")[0], 403)
            self.assertEqual(request(cleanup, "{}", **{"X-TestHub": ""})[0], 403)
            self.assertEqual(request(cleanup, '{"path":"runs"}')[0], 400)
            cache = self.runs.parent / "__pycache__/sample.cpython-39.pyc"
            cache.parent.mkdir()
            cache.write_bytes(b"example")
            preview = json.loads(request("/api/storage")[1])
            body = json.dumps(dict(snapshot=preview["snapshot"], emulator=False))
            with patch.object(server.tasks, "list", return_value=[dict(finished=False)]):
                self.assertEqual(request(cleanup, body)[0], 400)
            self.assertTrue(cache.exists())
            if not preview["warning"]:
                self.assertEqual(request(cleanup, body)[0], 200)
                self.assertFalse(cache.exists())
                self.assertEqual(request("/api/runs/42/0/01")[0], 200)
        with patch.object(server.tasks, "_work") as worker:
            payload = dict(kind="smoke", repo="a/b", provider="deepseek", request="a" * 32, command="arbitrary")
            self.assertEqual(request("/api/start", json.dumps(payload), Origin="https://other.example")[0], 403)
            self.assertEqual(request("/api/start", json.dumps(payload), **{"X-TestHub": ""})[0], 403)
            self.assertEqual(request("/api/start", json.dumps(dict(payload, kind="bad")))[0], 400)
            self.assertEqual(request("/api/track", json.dumps(dict(payload, run="../42")))[0], 400)
            worker.assert_not_called()
            self.assertEqual(request("/api/start", json.dumps(payload))[0], 202)
            self.assertEqual(request("/api/start", json.dumps(payload))[0], 202)
            self.assertEqual(len(json.loads(request("/api/tasks")[1])), 1)
            worker.assert_called_once()
            self.assertNotIn("command", worker.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
