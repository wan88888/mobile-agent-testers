"""Offline tests. No bot, network, model, GitHub account or private keys needed."""
import csv
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from scripts.feishu import clients, policy, report, service
from scripts.feishu.__main__ import pair

URL = "https://demo.example.org/start"
PNG = b"\x89PNG\r\n\x1a\n"


def config():
    return policy.validate({
        "repo": "owner/testers", "daily_limit": 3, "app_id": "cli_app", "bot_id": "ou_bot",
        "groups": {g: {"users": ["ou_a", "ou_b"], "urls": [URL]} for g in ("oc_a", "oc_b")},
    })


def event(text="自测", number=1, **extra):
    msg = dict(type="im.message.receive_v1", chat_type="group", message_type="text", sender_type="user",
               chat_id="oc_a", sender_id="ou_a", message_id=f"om_{number}", create_time=str(int(time.time()*1000)),
               mentions=[dict(id="ou_bot", key="@_user_1", name="质检员")], content="@质检员 " + text)
    return dict(msg, **extra)


def make_run(root, fixture=True):
    result = Path(root) / "amelie" / "results"
    data = result / "amelie"
    data.mkdir(parents=True)
    (result / "agent-output.json").write_text(json.dumps(dict(
        is_error=False, requests=3, smoke="receipt_verified" if fixture else "site_checked")))
    (data / "report.md").write_text("Found one problem.\nAuthorization: Bearer PRIVATE\nuser@example.org")
    issues = [dict(severity="minor", title=" =HYPERLINK(1)", screen="@menu", screens=["02"])]
    (data / "findings.json").write_text(json.dumps(dict(score=8, issues=issues)))
    for n in range(1, 5 if fixture else 3):
        (data / f"0{n}.png").write_bytes(PNG)
    (data / "private.png").write_bytes(PNG)
    return data


class InputTests(unittest.TestCase):
    def test_only_explicit_group_mentions(self):
        for extra in [dict(sender_type="bot"), dict(chat_type="p2p"), dict(mentions=[]),
                      dict(mentions=[{}, {}]), dict(message_type="post"), dict(message_id="../../"),
                      dict(create_time="1111111111111"), dict(create_time=None), dict(content=None),
                      dict(type="message"), dict(sender_id="")]:
            with self.subTest(extra=extra):
                self.assertIsNone(policy.mention(event(**extra)))
        self.assertEqual(policy.mention(event(content="@_user_1 自测。")), ("ou_bot", "自测"))

    def test_command_grammar(self):
        for prefix in ("帮我测试一下", "请帮我测一下这个网站 ", "测试：", "测试网页 "):
            self.assertEqual(policy.parse(prefix + URL), ("test", URL))
        for text in ("测试 " + URL + " /other", "执行 rm", "查询 -1", "测试 App", "https://demo.example.org"):
            self.assertEqual(policy.parse(text)[0], "help")

    def test_invalid_urls(self):
        for bad in ("http://x.com", "https://a.local", "https://127.0.0.1", "https://[::1]",
                    "https://x@example.org", URL + "?secret=1", URL + "#frag", URL + "/../x",
                    "https://a.com:999", URL + "%20", URL + "\\x", URL + "\n"):
            with self.subTest(url=bad), self.assertRaises(ValueError):
                policy.check_url(bad)
        with patch("socket.getaddrinfo", return_value=[(0,0,0,0,("10.0.0.1", 443))]):
            self.assertFalse(policy.public_host(URL))

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_pair_only_current_user_with_challenge(self, output):
        with tempfile.TemporaryDirectory() as tmp, patch("scripts.feishu.__main__.identity", return_value=("cli_app","ou_a")), \
                patch("secrets.token_hex", return_value="abcd"), patch("scripts.feishu.__main__.events") as events:
            events.return_value = (e for e in [event("绑定 abcd", sender_id="ou_b", chat_id="oc_b"),
                                               event("绑定 abcd")])
            path = Path(tmp) / "local.json"
            pair("owner/testers", path)
            self.assertEqual(json.loads(path.read_text())["groups"], {"oc_a": {"users": ["ou_a"], "urls": []}})
            with self.assertRaises(RuntimeError):
                pair("owner/testers", path)


class JobTests(unittest.TestCase):
    def setUp(self):
        quiet = patch("sys.stderr", new_callable=io.StringIO)
        self.stderr = quiet.start()
        self.addCleanup(quiet.stop)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.api = Mock()
        self.api.dispatch.return_value = "123"
        self.cfg = config()
        self.svc = service.Service(self.cfg, self.api, self.db)

    def test_no_access(self):
        for kwargs in [dict(chat_id="oc_z"), dict(sender_id="ou_z"), dict(mentions=[dict(id="ou_wrong")])]:
            self.svc.receive(event(**kwargs))
        self.assertFalse(self.api.mock_calls)

    def test_dedup_restart_and_isolation(self):
        self.svc.receive(event())
        self.svc = service.Service(self.cfg, self.api, self.db)
        self.svc.receive(event())
        self.svc.receive(event("取消 1", 2, chat_id="oc_b"))
        self.svc.receive(event("查询 1", 3, sender_id="ou_b"))
        self.assertEqual(self.api.reply.call_args.args[1], "unknown")
        self.svc.receive(event("查询 #1", 4))
        self.assertIn("执行中", self.api.reply.call_args.kwargs["text"])
        self.svc.receive(event("自测", 5))
        self.api.dispatch.assert_called_once_with("")
        self.assertEqual(self.svc.active()["state"], "执行中")
        self.assertEqual(self.api.reply.call_args.args[1], "busy")

    def test_cancel_and_retry(self):
        self.svc.receive(event())
        self.svc.receive(event("取消 1", 2))
        self.api.status.side_effect = ["active", "cancelled"]
        self.svc.tick()
        self.api.cancel.assert_called_once_with("123")
        self.svc.tick()
        self.api.collect.assert_not_called()
        self.assertIsNone(self.svc.active())
        self.api.dispatch.return_value = "456"
        self.svc.receive(event("重测 1", 3))
        self.assertEqual(self.svc.active()["run"], "456")

    @patch("scripts.feishu.service.public_host")
    def test_exact_url_and_recheck(self, public):
        for i, url in enumerate([URL + "?k=foo", URL + "/child", URL + ".evil", "https://other.example.org"]):
            self.svc.receive(event("测试 " + url, i))
        public.assert_not_called()
        public.side_effect = [False, True]
        self.svc.receive(event("测试 " + URL, 10))
        self.api.dispatch.assert_not_called()
        self.svc.receive(event("帮我测试一下" + URL, 11))
        self.api.dispatch.assert_called_once_with(URL)
        self.cfg["groups"]["oc_a"]["urls"] = []
        self.svc.tick()
        self.api.collect.assert_not_called()
        self.svc.receive(event("重测 1", 12))
        self.assertEqual(self.api.reply.call_args.args[1], "deny")

    def test_failed_ack_no_dispatch(self):
        self.api.reply.side_effect = RuntimeError("private")
        self.svc.receive(event())
        self.api.dispatch.assert_not_called()
        self.assertNotIn("private", self.stderr.getvalue())

    def test_limit_even_if_dispatch_unknown(self):
        self.cfg["daily_limit"] = 1
        self.api.dispatch.side_effect = ValueError()
        self.svc.receive(event())
        self.svc.receive(event("自测", 2))
        self.api.dispatch.assert_called_once()
        self.assertEqual(self.api.reply.call_args.args[1], "limit")

    def test_no_failed_report(self):
        self.api.status.return_value = "failure"
        self.svc.receive(event())
        self.svc.tick()
        self.api.collect.assert_not_called()
        self.assertIn("未成功", self.api.reply.call_args.kwargs["text"])

    def test_return_to_original_and_resume_partial_upload(self):
        delivered = []
        def reply(mid, key, text=None, file=None):
            self.assertEqual(mid, "om_1")
            if key == "part-2" and not delivered.count("fail"):
                delivered.append("fail")
                raise OSError()
            delivered.append(file.name if file else text)
        self.api.reply.side_effect = reply
        self.api.status.return_value = "success"
        self.api.collect.side_effect = lambda run, dest: make_run(dest)
        self.svc.receive(event())
        self.svc.tick()
        self.assertEqual(self.svc.active()["sent"], 2)
        self.svc = service.Service(self.cfg, self.api, self.db)
        self.svc.tick()
        self.assertIsNone(self.svc.active())
        self.assertEqual(delivered[2:-1], ["web-1-report.txt","web-1-issues.csv","fail","01.png","02.png","03.png","04.png"])
        self.assertIn("1 个疑似缺陷", delivered[-1])


class OutputTests(unittest.TestCase):
    def test_sanitization_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = make_run(root, fixture=False)
            summary, files = report.bundle(root, root / "out", 1, False)
            self.assertIn("02.png", summary)
            self.assertEqual(len(files), 4)
            self.assertNotIn("PRIVATE", files[0].read_text())
            self.assertNotIn("user@example.org", files[0].read_text())
            rows = list(csv.reader(io.StringIO(files[1].read_text(encoding="utf-8-sig"))))
            self.assertEqual(rows[1], ["minor", "'=HYPERLINK(1)", "'@menu", "02.png"])
            with self.assertRaises(ValueError):
                report.bundle(root, root / "out", 1, True)
            (data / "02.png").unlink()
            with self.assertRaises(ValueError):
                report.bundle(root, root / "out", 1, False)

    @patch("scripts.feishu.clients.command")
    def test_fixed_dispatch(self, command):
        api = clients.Clients("owner/testers")
        command.return_value = "https://github.com/owner/testers/actions/runs/123"
        self.assertEqual(api.dispatch(URL), "123")
        args = command.call_args.args
        for arg in ("web_personas=smoke", "main", "ios_personas=none", "android_personas=none",
                    "model=deepseek-flash", "llm_base_url=openai+https://api.deepseek.com", "web_url="+URL):
            self.assertIn(arg, args)
        for value in ("", "https://github.com/other/testers/actions/runs/123"):
            command.return_value = value
            with self.assertRaises(ValueError):
                api.dispatch(URL)

    @patch("scripts.feishu.clients.command")
    def test_never_collect_an_unrelated_run_or_rerun(self, command):
        api = clients.Clients("owner/testers")
        run = dict(databaseId=123, attempt=1, headBranch="main", event="workflow_dispatch",
                   workflowName="Agent testers", status="completed", conclusion="success")
        command.return_value = json.dumps(run)
        self.assertEqual(api.status("123"), "success")
        for extra in (dict(databaseId=124), dict(attempt=2), dict(headBranch="dev"), dict(event="push")):
            command.return_value = json.dumps(dict(run, **extra))
            with self.assertRaises(ValueError):
                api.status("123")

    @patch("scripts.feishu.clients.command")
    def test_cli_dry_run(self, command):
        command.return_value = '{"ok":true,"identity":"bot"}'
        api = clients.Clients("", dry_run=True)
        api.reply("om_one", "part-2", file=Path("/tmp/01.png"))
        args = command.call_args.args
        self.assertEqual(args[-3:], ("--image", "./01.png", "--dry-run"))
        self.assertIn("om_one", args)
        self.assertIn("bot", args)
        with self.assertRaises(RuntimeError):
            api.dispatch("")
