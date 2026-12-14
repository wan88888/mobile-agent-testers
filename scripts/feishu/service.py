"""Serial admission and reconciliation of one bounded job at a time."""
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from .policy import HELP, allowed, mention, parse, public_host
from .report import build_report

ERRORS = (OSError, ValueError, TypeError, AttributeError, KeyError, RuntimeError, subprocess.SubprocessError)
ACTIVE = ("提交中", "执行中", "取消中", "回传中")


def warn(step, error):
    print(f"{step}失败 ({type(error).__name__})", file=sys.stderr)


class Service:
    def __init__(self, cfg, api, db):
        self.cfg, self.api, self.db = cfg, api, db
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE IF NOT EXISTS seen(message TEXT PRIMARY KEY, stamp INTEGER);
            CREATE TABLE IF NOT EXISTS jobs(
                id INTEGER PRIMARY KEY, message TEXT UNIQUE, chat TEXT, sender TEXT,
                url TEXT, state TEXT, created INTEGER, run TEXT UNIQUE,
                sent INTEGER DEFAULT 0, failures INTEGER DEFAULT 0);
            """)
        # Dispatch is non-idempotent. Never guess a run from 'latest' on recovery.
        db.execute("UPDATE jobs SET state='提交结果未知，请检查 Actions' WHERE state='提交中'")
        db.commit()

    def reply(self, message, part, text):
        try:
            self.api.reply(message, part, text=text)
            return True
        except ERRORS as exc:
            warn("飞书回复", exc)
            return False

    def active(self):
        return self.db.execute("SELECT * FROM jobs WHERE state IN (?,?,?,?)", ACTIVE).fetchone()

    def update(self, number, state):
        with self.db:
            self.db.execute("UPDATE jobs SET state=? WHERE id=?", (state, number))

    def receive(self, event):
        item = mention(event)
        if not item or item[0] != self.cfg["bot_id"]:
            return
        chat, sender, message = event["chat_id"], event["sender_id"], event["message_id"]
        if not allowed(self.cfg, chat, sender):
            return
        now = int(time.time())
        with self.db:
            self.db.execute("DELETE FROM seen WHERE stamp<?", (now - 86400,))
            if self.db.execute("SELECT 1 FROM jobs WHERE message=?", (message,)).fetchone():
                return
            if not self.db.execute("INSERT OR IGNORE INTO seen VALUES (?,?)", (message, now)).rowcount:
                return
        action, value = parse(item[1])
        if action == "help":
            return self.reply(message, "help", HELP)
        if action == "invalid_url":
            return self.reply(message, "invalid_url", "网址格式有误，请使用完整的 HTTPS 网址，不含参数、片段或端口。")
        if action != "test":
            job = self.db.execute("SELECT * FROM jobs WHERE id=? AND chat=? AND sender=?",
                                  (value, chat, sender)).fetchone()
            if not job:
                return self.reply(message, "unknown", "未找到你在本群发起的这项任务。")
            if action == "cancel" and job["state"] == "执行中":
                self.update(job["id"], "取消中")
                return self.reply(message, "cancel", f"#{value} 已申请取消，等待 GitHub 确认。")
            if action != "retry" or job["state"] in ACTIVE:
                run_info = f"，GitHub 运行编号 {job['run']}" if job["run"] else ""
                return self.reply(message, "status", f"#{value} {job['state']}{run_info}")
            value = job["url"]
        if not allowed(self.cfg, chat, sender, value):
            if not self.cfg["groups"][chat]["urls"]:
                return self.reply(message, "deny", "本群尚未登记测试网址，请联系管理员添加。当前可发送「自测」。")
            return self.reply(message, "deny", "该网址未获本群授权，请使用已登记的完整网址。")
        if self.active():
            return self.reply(message, "busy", "已有测试正在执行，请稍后再试。")
        count = self.db.execute("SELECT count(*) FROM jobs WHERE created>?", (now - 86400,)).fetchone()[0]
        if count >= self.cfg["daily_limit"]:
            return self.reply(message, "limit", "已达到最近 24 小时的任务上限。")
        if value:
            try:
                valid = public_host(value)
            except OSError:
                valid = False
            if not valid:
                return self.reply(message, "dns", "入口未解析到公开地址，已停止。")
        with self.db:
            number = self.db.execute("""INSERT INTO jobs(message,chat,sender,url,state,created)
                                     VALUES (?,?,?,?,'提交中',?)""", (message, chat, sender, value, now)).lastrowid
        if not self.reply(message, "ack", f"#{number} 已收到，测试完成后将回复一份 HTML 报告。可发送「查询 {number}」。"):
            self.update(number, "无法回复，未提交")
            return
        try:
            run = self.api.dispatch(value)
            with self.db:
                self.db.execute("UPDATE jobs SET state='执行中',run=? WHERE id=?", (run, number))
        except ERRORS + (sqlite3.IntegrityError,) as exc:
            warn("提交", exc)
            self.update(number, "提交结果未知，请检查 Actions")
            return self.reply(message, "error", f"#{number} 未确认提交结果，请先核对 Actions，避免重复付费。")

    def tick(self):
        job = self.active()
        if not job:
            return
        number, message, run = job["id"], job["message"], job["run"]
        if not allowed(self.cfg, job["chat"], job["sender"], job["url"]):
            self.update(number, "授权已撤销，停止回传")
            return
        try:
            result = self.api.status(run)
            if result == "active":
                if job["state"] == "取消中" or time.time() - job["created"] > 1800:
                    self.update(number, "取消中")
                    self.api.cancel(run)
                with self.db:
                    self.db.execute("UPDATE jobs SET failures=0 WHERE id=?", (number,))
                return
            if result != "success" or job["state"] == "取消中":
                state = "已取消" if result == "cancelled" else (
                    "取消前已完成，已停止回传" if result == "success" else "CI 未成功，请检查 Actions")
                self.update(number, state)
                self.reply(message, "end", f"#{number} {state}")
                return
            self.update(number, "回传中")
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.api.collect(run, root / "run")
                file = build_report(root / "run", root / "out", number, not job["url"])
                # A distinct idempotency key also covers upgrades mid-delivery from the multipart format.
                self.api.reply(message, "report-html", file=file)
                with self.db:
                    self.db.execute("UPDATE jobs SET state='已完成', sent=1 WHERE id=?", (number,))
        except ERRORS as exc:
            warn(f"任务 #{number}", exc)
            with self.db:
                self.db.execute("UPDATE jobs SET failures=failures+1 WHERE id=?", (number,))
            if job["failures"] >= 2:
                state = "查询或回传失败，请核对 Actions 和飞书权限"
                self.update(number, state)
                self.reply(message, "failed", f"#{number} {state}，运行编号 {run}。")
