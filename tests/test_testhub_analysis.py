"""Comparison and quality data use the same local report reader as TestHub."""
import json
from pathlib import Path
import tempfile
import unittest

import testhub


class Analysis(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, run, name="anna", platform="android", findings=None, facts=None, prefix=""):
        folder = self.root / run / prefix / "results" / name
        folder.mkdir(parents=True, exist_ok=True)
        if findings is not None:
            (folder / "findings.json").write_text(json.dumps(findings))
        (folder / "facts.json").write_text(json.dumps({"platform": platform, **(facts or {})}))
        return folder

    def compare(self):
        return testhub.compare(*(testhub.describe(self.root / run, True) for run in ("a", "b")))

    def test_matched_metrics_and_evidence(self):
        self.put("a", findings=dict(issues=[dict(title="Log\nin", severity="major"),
                                            dict(title="Menu", severity="minor")],
                                    score=5, goal_reached="partly", actions=5))
        self.put("a", "malik", findings=dict(issues=[dict(title="Unpaired")], score=1))
        b = self.put("b", findings=dict(issues=[
            dict(title="log IN", severity="minor", screens=["01", "03", "../private"]),
            dict(title=["Sync", "failure"], severity="blocker")], score=7, goal_reached="yes", actions=3))
        (b / "01.png").touch()
        result = self.compare()
        self.assertEqual(result["shared"], 1)
        self.assertEqual(result["a"]["metrics"]["score"], 5)
        self.assertEqual(result["b"]["metrics"]["goals"], [1, 0, 0])
        self.assertEqual(result["b"]["metrics"]["levels"], [1, 0, 1, 0])
        self.assertEqual(result["b"]["metrics"]["actions"], 3)
        self.assertFalse(result["a"]["people"][1]["matched"])
        issues = result["issues"]
        self.assertEqual(issues["onlyA"][0]["title"], "Menu")
        self.assertEqual(issues["onlyB"][0]["title"], "Sync, failure")
        self.assertEqual(issues["both"][0]["b"][0]["screens"], ["01"])

    def test_scores_median_missing_and_deduplication(self):
        for i, name in enumerate(("anna", "malik", "other")):
            self.put("a", name, findings=dict(issues=[], score=4+i, actions=[1, 9, 2][i]))
            self.put("b", name, findings=dict(issues=[dict(title="Sync")], score=5 if i else None))
        result = self.compare()
        self.assertEqual(result["a"]["metrics"]["score"], 5)
        self.assertEqual(result["a"]["metrics"]["actions"], 2)
        self.assertIsNone(result["b"]["metrics"]["score"])
        self.assertEqual(result["b"]["metrics"]["count"], 3)
        self.assertEqual(len(result["issues"]["onlyB"]), 1)
        self.assertEqual(len(result["issues"]["onlyB"][0]["b"]), 3)

    def test_platform_mismatch_and_duplicate_names(self):
        self.put("a", findings=dict(issues=[]))
        self.put("b", platform="ios", findings=dict(issues=[]))
        self.assertFalse(self.compare()["shared"])
        self.put("b", findings=dict(issues=[]))
        self.put("b", prefix="duplicate", findings=dict(issues=[]))
        self.assertEqual(self.compare()["shared"], 0)
        self.assertIsNone(self.compare()["issues"])

    def test_incomplete_reports_do_not_imply_fixes(self):
        self.put("a", findings=dict(issues=[dict(title="Missing")]))
        self.put("b")
        self.assertIsNone(self.compare()["b"]["metrics"]["count"])
        self.assertIsNone(self.compare()["issues"])
        self.put("b", findings=dict(issues=[]), facts={"agent": {"ended": "stuck"}})
        self.assertFalse(self.compare()["complete"])
        self.assertIsNone(self.compare()["issues"])
        self.put("b", findings=dict(issues=[{}]))
        self.assertIsNone(self.compare()["issues"])

    def test_quality_and_trace_privacy(self):
        a = self.put("a", findings=dict(issues=[]), facts={
            "screens": dict(taken=8, distinct=4, unread=1, actionsWithNoEffect=2, longestWithNothingNew=3),
            "app": dict(crashes=1, notResponding=0), "keptTraces": dict(replayed=3, broken=1)})
        (a / "trace.json").write_text(json.dumps({"schema": "ecr.trace/0",
            "steps": [{"action": {"kind": "tapOn", "target": "private-selector"}}]}))
        b = self.put("b", findings=dict(issues=[], actions=True),
                     facts={"app": [], "screens": dict(taken=-1, distinct=False), "keptTraces": "invalid"})
        (b / "trace.json").symlink_to(a / "trace.json")
        result = self.compare()
        metrics = result["a"]["metrics"]
        self.assertEqual([metrics[k] for k in ("actions", "crashes", "notResponding", "replayed", "broken",
                                              "distinct", "actionsWithNoEffect")], [1, 1, 0, 3, 1, 4, 2])
        for key in ("taken", "distinct", "actions", "crashes", "replayed"):
            self.assertIsNone(result["b"]["metrics"][key])
        self.assertNotIn("private-selector", json.dumps(result))

    def test_web_unverified_receipt_and_mobile_only_metrics(self):
        for run in ("a", "b"):
            d = self.put(run, "amelie", "web", dict(issues=[], receipt="12345"), {"app": {"crashes": 0}})
            (d.parent / "agent-output.json").write_text('{"smoke":"receipt_verified","is_error":false}')
            (d / "smoke-actions.json").write_text(json.dumps(dict(fixture=True,
                verifiedReceipt="12345" if run == "a" else "00000", actions=[dict(action="tap", args=[3, 4])])))
        result = self.compare()
        self.assertIsNone(result["a"]["metrics"]["crashes"])
        self.assertEqual(result["a"]["metrics"]["actions"], 1)
        self.assertEqual(result["a"]["people"][0]["quality"]["source"], "log")
        self.assertFalse(result["complete"])
