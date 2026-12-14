"""Offline tests. No bot, network, model, GitHub account or private keys needed."""
import base64
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from scripts.feishu import clients, policy, report, service
from scripts.feishu.__main__ import pair, probe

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
                      dict(mentions=[{}, {}]), dict(message_type="interactive"), dict(message_id="../../"),
                      dict(create_time="1111111111111"), dict(create_time=None), dict(content=None),
                      dict(type="message"), dict(sender_id="")]:
            with self.subTest(extra=extra):
                self.assertIsNone(policy.mention(event(**extra)))
        self.assertEqual(policy.mention(event(content="@_user_1 自测。")), ("ou_bot", "自测"))

    def test_desktop_rich_text_mention(self):
        for command in ("绑定 12345678", "帮助", "自测"):
            msg = event(message_type="post", content="@TestHub " + command + "\n",
                        mentions=[dict(id="ou_bot", name="TestHub", key="@_user_1")])
            self.assertEqual(policy.mention(msg), ("ou_bot", command))
            self.assertIsNone(policy.mention(dict(msg, mentions=[])))

    def test_command_grammar(self):
        for prefix in ("帮我测试一下", "请帮我测一下这个网站 ", "测试：", "测试网页 "):
            self.assertEqual(policy.parse(prefix + URL), ("test", URL))
        for text in ("测试 " + URL + " /other", "执行 rm", "查询 -1", "测试 App", "https://demo.example.org"):
            self.assertEqual(policy.parse(text)[0], "help")

    def test_website_suffix_and_unexpected_input(self):
        for text in ("测试" + URL + "这个网站", "请帮我测试一下 " + URL + " 这个网页"):
            self.assertEqual(policy.parse(text), ("test", URL))
        for suffix in ("?token=abc这个网站", "#x", "这个网站并登录", "这个网站/child"):
            self.assertEqual(policy.parse("测试" + URL + suffix), ("invalid_url", None))

    def test_root_slash_only(self):
        cfg = config()
        root = "https://demo.example.org"
        for registered in (root, root + "/"):
            cfg["groups"]["oc_a"]["urls"] = [registered]
            for url in (root, root + "/"):
                self.assertTrue(policy.allowed(cfg, "oc_a", "ou_a", url))
                self.assertFalse(policy.allowed(cfg, "oc_b", "ou_a", url))
            for url in (root + "//", root + "/start", root + ".evil.org", "https://www.demo.example.org"):
                self.assertFalse(policy.allowed(cfg, "oc_a", "ou_a", url))
        self.assertFalse(policy.allowed(cfg, "oc_b", "ou_a", URL + "/"))

    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("scripts.feishu.__main__.Clients")
    @patch("scripts.feishu.__main__.events")
    @patch("scripts.feishu.__main__.load_config", return_value=config())
    def test_probe_only_previews_authorized_help(self, load, events, client, output):
        events.return_value = (e for e in [
            None, event("帮助", 1, sender_id="ou_other"), event("帮助", 2, chat_id="oc_other"),
            event("自测", 3), event("帮助", 4, message_type="post")])
        probe(Path("local.json"))
        client.assert_called_once_with("owner/testers", dry_run=True)
        client.return_value.reply.assert_called_once_with("om_4", "help", text=policy.HELP)
        client.return_value.dispatch.assert_not_called()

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
                                               event("绑定 abcd", message_type="post")])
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
    def test_website_suffix_respects_group_policy(self, public):
        url = "https://demo.example.org"
        self.cfg["groups"]["oc_a"]["urls"] = []
        self.svc.receive(event("测试" + url + "这个网站"))
        self.assertIn("尚未登记", self.api.reply.call_args.kwargs["text"])
        self.cfg["groups"]["oc_a"]["urls"].append(url)
        self.svc.receive(event("测试" + url + "/other这个网站", 2))
        self.assertIn("未获本群授权", self.api.reply.call_args.kwargs["text"])
        self.svc.receive(event("测试" + url + "?token=private这个网站", 3))
        self.assertEqual(self.api.reply.call_args.args[1], "invalid_url")
        self.assertNotIn("private", self.api.reply.call_args.kwargs["text"])
        self.api.dispatch.assert_not_called()
        public.assert_not_called()
        public.return_value = True
        self.svc.receive(event("测试" + url + "这个网站", 4))
        self.api.dispatch.assert_called_once_with(url)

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

    def test_one_ack_one_html_and_no_summary(self):
        self.api.status.return_value = "success"
        def collect(run, dest):
            data = make_run(dest)
            (data / "findings.json").write_text('{"score":10,"issues":[]}')
        self.api.collect.side_effect = collect
        self.svc.receive(event())
        self.svc.tick()
        self.svc.tick()
        ack, result = self.api.reply.call_args_list
        self.assertEqual(ack.args, ("om_1", "ack"))
        self.assertEqual(result.args, ("om_1", "report-html"))
        self.assertEqual(result.kwargs["file"].name, "TestHub-1-未发现缺陷.html")
        self.assertNotIn("text", result.kwargs)
        self.svc.receive(event("查询 1", 2))
        self.assertIn("运行编号 123", self.api.reply.call_args.kwargs["text"])

    def test_return_to_original_and_retry_with_same_key(self):
        self.api.reply.side_effect = [None, OSError(), None]
        self.api.status.return_value = "success"
        self.api.collect.side_effect = lambda run, dest: make_run(dest)
        self.svc.receive(event())
        self.svc.tick()
        self.assertEqual(self.svc.active()["state"], "回传中")
        self.svc = service.Service(self.cfg, self.api, self.db)
        self.svc.tick()
        self.assertIsNone(self.svc.active())
        self.assertEqual(len(self.api.reply.call_args_list), 3)
        for call in self.api.reply.call_args_list[1:]:
            self.assertEqual(call.args, ("om_1", "report-html"))
            self.assertEqual(call.kwargs["file"].name, "TestHub-1-1个疑似缺陷.html")


class OutputTests(unittest.TestCase):
    def test_sanitization_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = make_run(root, fixture=False)
            info = json.loads((data / "findings.json").read_text())
            info["issues"].append(dict(severity="major", title="<script>abc</script>",
                                       screen="A & B", screens=["02", "02"]))
            (data / "findings.json").write_text(json.dumps(info))
            (data / "02.png").write_bytes(PNG + b"02")
            file = report.build_report(root, root / "out", 1, False)
            self.assertEqual(list(file.parent.iterdir()), [file])
            html = file.read_text(encoding="utf-8")
            self.assertNotIn("PRIVATE", html)
            self.assertNotIn("user@example.org", html)
            self.assertIn("2 个疑似缺陷", html)
            self.assertIn("&lt;script&gt;abc&lt;/script&gt;", html)
            self.assertNotIn("<script>", html)
            self.assertIn("A &amp; B", html)
            self.assertEqual(html.count('href="#shot-02"'), 2)
            self.assertEqual(html.count("data:image/png;base64,"), 1)
            self.assertIn(base64.b64encode(PNG + b"02").decode(), html)
            self.assertNotIn("shot-01", html)
            with self.assertRaises(ValueError):
                report.build_report(root, root / "out", 1, True)
            (data / "02.png").unlink()
            with self.assertRaises(ValueError):
                report.build_report(root, root / "out", 1, False)

    def test_no_issues_no_evidence_or_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = make_run(root)
            (data / "findings.json").write_text('{"score":10,"issues":[]}')
            file = report.build_report(root, root / "out", 1, True)
            self.assertEqual(list(file.parent.iterdir()), [file])
            html = file.read_text(encoding="utf-8")
            self.assertIn("未发现缺陷", html)
            for value in ("<img", "base64,", "截图证据", "疑似缺陷清单", "01.png"):
                self.assertNotIn(value, html)

    def test_unsafe_or_invalid_evidence_is_never_uploaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = make_run(root)
            (data / "02.png").write_bytes(b"not an image")
            with self.assertRaises(ValueError):
                report.build_report(root, root / "out", 1, True)
            info = json.loads((data / "findings.json").read_text())
            for ref in ["../private", "private", "05", '01" onload="x']:
                info["issues"][0]["screens"] = [ref]
                (data / "findings.json").write_text(json.dumps(info))
                with self.assertRaises(ValueError):
                    report.build_report(root, root / "out", 1, True)
            self.assertFalse((root / "out").exists())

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
        api.reply("om_one", "report-html", file=Path("/tmp/report.html"))
        args = command.call_args.args
        self.assertEqual(args[-3:], ("--file", "./report.html", "--dry-run"))
        self.assertIn("om_one", args)
        self.assertIn("bot", args)
        with self.assertRaises(RuntimeError):
            api.dispatch("")
