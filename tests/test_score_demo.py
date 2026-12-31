"""scripts/score_demo.py: which planted bugs a report is about, and nothing of its text in the log."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import score_demo  # noqa: E402

TITLES = {
    "Valid email with a + is rejected": {1}, "Sign-up only says 'Something went wrong'": {2},
    "Password length rule never shown": {3}, "Keyboard covers the Continue button": {4},
    "Search is case-sensitive": {5}, "Empty tasks can be added": {6}, "Header text cut off at 200% font": {7},
    "Counter says '1 tasks'": {8}, "Blank screen when the search finds nothing": {9},
    "Task text unreadable in dark mode": {10}, "Delete 'x' is tiny and has no undo": {11},
    "Tasks are lost after a relaunch": set(), "Add button misaligned": set(),
}


class Score(unittest.TestCase):
    def test_each_planted_bug_is_known_by_its_words(self):
        for title, bugs in TITLES.items():
            self.assertEqual(score_demo.bugs_in(title), bugs, title)

    def test_every_bug_of_the_list_has_words(self):
        rows = [line for line in (ROOT / "demo-app/BUGS.md").read_text(encoding="utf-8").splitlines() if line[2:3].isdigit()]
        self.assertEqual(len(rows), len(score_demo.WORDS))

    def run_summary(self, reports):
        with tempfile.TemporaryDirectory() as d:
            for persona, report in reports.items():
                folder = Path(d, persona, "results", persona)
                folder.mkdir(parents=True)
                (folder / "findings.json").write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                score_demo.main([d])
        return out.getvalue().splitlines()

    def test_empty_report_keeps_its_tester_in_the_summary(self):
        lines = self.run_summary({"malik": {"issues": [{"title": "Search is case-sensitive"}]},
                                  "anna": {"issues": []}, "missing": {}, "malformed": {"issues": [3]}})
        self.assertEqual(lines, ["anna: 0 of 11 (none), 0 reports, 0 about something else",
                                 "malik: 1 of 11 (5), 1 reports, 0 about something else",
                                 "together: 1 of 11 (5), 1 reports, 0 about something else"])

    def test_every_tester_reported_zero_issues(self):
        lines = self.run_summary({"anna": {"issues": []}, "malik": {"issues": []}})
        self.assertEqual(lines, [f"{name}: 0 of 11 (none), 0 reports, 0 about something else"
                                 for name in ("anna", "malik", "together")])

    def test_the_log_gets_numbers_only(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "anna"
            folder.mkdir()
            (folder / "findings.json").write_text(json.dumps({"issues": [{"title": t} for t in TITLES] + [3]}), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                score_demo.main([str(folder), "--one"])
                score_demo.main([d + "/missing", "--one"])
        self.assertEqual(out.getvalue(), "demo score: anna: 11 of 11 (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), 13 reports, 2 about something else\n"
                                         "demo score: missing: 0 of 11 (none), 0 reports, 0 about something else\n")


if __name__ == "__main__":
    unittest.main()
