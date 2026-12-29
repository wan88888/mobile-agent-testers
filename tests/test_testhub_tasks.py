"""Exercise the workbench without a live GitHub account or model."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import testhub_tasks as jobs

REPO = "example/my-testers"
RUN = "12345"
URL = "https://github.com/" + REPO + "/actions/runs/" + RUN
REQUEST = "a" * 32

# Stand in only for GitHub, so the actual encryption, collection and summary run.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys, shutil, time
from pathlib import Path
base = Path(os.environ["HOME"])
args = sys.argv[1:]
def check(test):
    if not test: sys.exit(2)
check(os.environ.get("GH_REPO") == "example/my-testers")
check(not os.environ.get("SUMMARY_WEBHOOK_URL") and os.environ.get("SUMMARY_GROUPING") == "0")
if args[:3] == ["workflow", "run", "agent-testers.yml"]:
    check("web_personas=smoke" in args and "llm_base_url=deepseek" in args)
    with (base / "dispatch").open("a") as f: f.write("submit\n")
    print("https://github.com/example/my-testers/actions/runs/12345")
elif args[:3] == ["run", "view", "12345"]:
    state = base / "calls"
    n = int(state.read_text()) if state.exists() else 0
    state.write_text(str(n+1))
    status = ["queued", "in_progress", "completed"][min(2, n)]
    end = "success" if n >= 2 else ""
    print(json.dumps(dict(databaseId=12345, workflowName="Agent testers", attempt=1,
         event="workflow_dispatch", status=status, conclusion=end, jobs=[
         dict(name="plan", status="completed", conclusion="success"),
         dict(name="Web · amelie", status=status, conclusion=end,
              steps=[dict(name="Chromium", status=status)])])))
elif args[:2] == ["api", "repos/example/my-testers/actions/runs/12345/artifacts"]:
    print("results-amelie")
elif args[:3] == ["run", "download", "12345"]:
    check(args[4] == "results-amelie")
    shutil.copytree(base / "results.enc", args[args.index("-D")+1])
else:
    sys.exit(3)
'''


def fixture(home):
    key = home / ".mobile-agent-testers/example_my-testers.pem"
    key.parent.mkdir()
    subprocess.run(["openssl", "genrsa", "-out", str(key), "2048"], check=True, capture_output=True)
    subprocess.run(["openssl", "rsa", "-in", str(key), "-pubout", "-out", "results_public.pem"],
                   check=True, cwd=home, capture_output=True)
    person = home / "results/amelie"
    person.mkdir(parents=True)
    (person / "findings.json").write_text('{"score":10,"issues":[]}')
    (person / "report.md").write_text("Offline fixture")
    subprocess.run(["bash", str(jobs.ROOT / "scripts/encrypt_results.sh"), "amelie"],
                   cwd=home, capture_output=True, check=True)
    gh = home / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o700)


class Tasks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.tasks = jobs.Tasks(self.home / "runs", interval=0.01)
        self.tasks.root.mkdir()
        self.addCleanup(self.tasks.stop.set)

    def wait(self):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            item = self.tasks.list()[0]
            if item["finished"]:
                return item
            time.sleep(0.01)
        self.fail("task did not finish")

    @unittest.skipUnless(all(shutil.which(tool) for tool in ("openssl","bash","tar")), "collection tools")
    def test_full_roundtrip(self):
        fixture(self.home)
        with patch.dict(os.environ, HOME=str(self.home), PATH=str(self.home) + os.pathsep + os.environ["PATH"],
                        SUMMARY_WEBHOOK_URL="disabled", SUMMARY_GROUPING="1"):
            flags = {"web_personas":"smoke", "llm_base_url":"deepseek"}
            self.tasks.start(REPO, REQUEST, flags=flags, kind="smoke")
            self.assertEqual(self.tasks.start(REPO, "b"*32, flags=flags)["id"], REQUEST)
            task = self.wait()
            self.assertEqual(task["phase"], "ready", task)
            self.assertEqual(task["conclusion"], "success")
            self.assertEqual(task["jobs"][1]["name"], "Web · amelie")
            dest = self.tasks.root / RUN
            self.assertEqual((dest / "amelie/results/amelie/report.md").read_text(), "Offline fixture")
            self.assertTrue((dest / "SUMMARY.md").is_file())
            self.assertTrue(self.tasks.start(REPO, REQUEST, flags=flags)["finished"])
            self.assertEqual((self.home / "dispatch").read_text(), "submit\n")
            self.assertEqual((self.home / "calls").read_text(), "3")

    def test_ambiguous_dispatch_not_retried(self):
        with patch.object(jobs, "preflight"), patch.object(jobs, "execute", return_value="done") as execute:
            self.tasks.start(REPO, REQUEST, flags={"model":"sonnet"})
            self.assertEqual(self.wait()["message"], jobs.UNKNOWN)
            execute.assert_called_once()

    def test_resume_only_polls_exact_id(self):
        pending = self.tasks.root / ".testhub-12345.pending"
        pending.write_text(REPO)
        (self.tasks.root / ".testhub-99.pending").write_text("invalid repo")
        (self.tasks.root / ".testhub-98.pending").symlink_to(pending)
        with patch.object(jobs, "dispatch") as submit, patch.object(jobs, "preflight"), \
                patch.object(jobs, "snapshot", return_value=("completed", "success", [])) as status, \
                patch.object(jobs, "collect") as collect:
            self.tasks.resume()
            self.assertEqual(self.wait()["phase"], "ready")
            self.assertFalse(pending.exists())
            self.assertEqual(len(self.tasks.list()), 1)
            submit.assert_not_called()
            status.assert_called_once_with(REPO, RUN)
            collect.assert_called_once()

    def test_cross_repo_and_invalid_runs(self):
        for raw in (URL.replace("example", "bad"), "../1", "0", "1;echo", [], None):
            with self.assertRaises(jobs.TaskError):
                self.tasks.start(REPO, REQUEST, run=raw)
        for field, value in (("databaseId",42), ("workflowName","Other"), ("event","push"), ("attempt",2)):
            record = dict(databaseId=12345, workflowName="Agent testers", event="workflow_dispatch", attempt=1)
            record[field] = value
            with patch.object(jobs,"execute",return_value=json.dumps(record)), self.assertRaises(jobs.TaskError):
                jobs.snapshot(REPO, RUN)

    def test_missing_key_stops_before_dispatch(self):
        with patch.dict(os.environ, HOME=str(self.home)), patch.object(jobs,"execute") as execute:
            self.tasks.start(REPO, REQUEST, flags={"model":"sonnet"})
            self.assertEqual(self.wait()["phase"], "error")
            execute.assert_not_called()

    def test_no_overwrite_or_partial_publication(self):
        root = self.tasks.root
        with patch.object(jobs, "execute", side_effect=subprocess.CalledProcessError(1,"bash",output="private")):
            with self.assertRaisesRegex(jobs.TaskError, "解密失败"):
                jobs.collect(REPO, RUN, root, self.home / "key")
        self.assertEqual(list(root.iterdir()), [])
        (root / RUN).symlink_to(self.home)
        with patch.object(jobs, "execute") as execute, self.assertRaises(jobs.TaskError):
            jobs.collect(REPO, RUN, root, self.home / "key")
        execute.assert_not_called()

    def test_track_retries_and_recovers_partial_results(self):
        progress = [{"name":"test","step":"launch"}]
        with patch.object(jobs, "dispatch") as submit, patch.object(jobs, "preflight"), \
                patch.object(jobs, "snapshot", side_effect=[OSError(), ("in_progress","",progress), ("completed","failure",progress)]) as query, \
                patch.object(jobs, "collect") as collect:
            self.tasks.start(REPO, REQUEST, run=URL)
            item = self.wait()
            self.assertEqual(query.call_count, 3)
            submit.assert_not_called()
            collect.assert_called_once()
            self.assertEqual((item["phase"], item["conclusion"]), ("ready", "failure"))
