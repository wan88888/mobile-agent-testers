"""Small CLI adapters. Do not forward subprocess logs or use a shell for group input."""
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
HOME = Path.home() / ".mobile-agent-testers"
ENV = dict(os.environ, GH_PROMPT_DISABLED="1", GH_HOST="github.com", GH_PAGER="cat",
           LARKSUITE_CLI_NO_UPDATE_NOTIFIER="1", LARKSUITE_CLI_NO_SKILLS_NOTIFIER="1")


def command(*args, cwd=ROOT, timeout=30, env=ENV):
    proc = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, timeout=timeout, env=env, text=True, check=True)
    return proc.stdout.strip()


def identity():
    auth = json.loads(command("lark-cli", "auth", "status", "--json"))
    if not auth["identities"]["bot"]["available"]:
        raise RuntimeError("飞书机器人身份不可用")
    return auth["appId"], auth["identities"].get("user", {}).get("openId")


def messages(stream, stop):
    """Drain both pipes continuously, including while collecting a run."""
    for line in stream:
        if stop.is_set():
            return
        try:
            yield json.loads(line)
        except ValueError:
            print("忽略格式无效的事件", file=sys.stderr)


def events(timeout=0):
    args = ["lark-cli", "event", "consume", "im.message.receive_v1", "--as", "bot"]
    if timeout:
        args.extend(["--timeout", f"{timeout}s"])
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=ENV)
    pending = queue.Queue(maxsize=200)
    stop = threading.Event()
    ready = threading.Event()

    def receive():
        while not ready.wait(.2):
            if stop.is_set():
                return
        for event in messages(proc.stdout, stop):
            try:
                pending.put_nowait(event)
            except queue.Full:
                print("事件队列已满，已丢弃消息", file=sys.stderr)

    def diagnostics():
        for line in proc.stderr:
            if "[event] ready event_key=im.message.receive_v1" in line:
                ready.set()
            elif "drop" in line.lower() or "warn" in line.lower():
                print("飞书事件流告警，请检查订阅及处理速度", file=sys.stderr)

    readers = [threading.Thread(target=f, daemon=True) for f in (receive, diagnostics)]
    for thread in readers:
        thread.start()
    try:
        deadline = time.monotonic() + 40
        while not ready.wait(.2):
            if proc.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("飞书长连接未就绪，请检查事件订阅")
        print("飞书事件监听已就绪", flush=True)
        while proc.poll() is None or readers[0].is_alive() or not pending.empty():
            try:
                event = pending.get(timeout=1)
            except queue.Empty:
                event = None
            yield event
        if not timeout or proc.returncode:
            raise RuntimeError("飞书事件监听已断开，请重启服务")
    finally:
        stop.set()
        proc.stdin.close()
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=10)
        for thread in readers:
            thread.join(timeout=2)
        proc.stdout.close()
        proc.stderr.close()


class Clients:
    def __init__(self, repo, dry_run=False):
        self.repo = repo
        self.dry_run = dry_run
        self.key = HOME / (repo.replace("/", "_") + ".pem")

    def reply(self, message, part, text=None, file=None):
        uid = hashlib.sha256(f"{message}:{part}".encode()).hexdigest()[:40]
        args = ["lark-cli", "im", "+messages-reply", "--as", "bot", "--message-id", message,
                "--idempotency-key", uid]
        if file:
            args.extend(["--image" if file.suffix == ".png" else "--file", "./" + file.name])
        else:
            args.extend(["--text", text])
        if self.dry_run:
            args.append("--dry-run")
        result = json.loads(command(*args, cwd=file.parent if file else ROOT))
        if result.get("ok") is not True or result.get("identity") != "bot":
            raise RuntimeError("飞书回复失败")

    def gh(self, *args):
        if self.dry_run:
            raise RuntimeError("预览模式禁止触发 GitHub")
        return command("gh", *args, "-R", self.repo)

    def dispatch(self, url):
        args = ["workflow", "run", "agent-testers.yml", "--ref", "main",
                "-f", "web_personas=smoke", "-f", "android_personas=none", "-f", "ios_personas=none",
                "-f", "llm_base_url=openai+https://api.deepseek.com", "-f", "model=deepseek-flash"]
        if url:
            args.extend(["-f", "web_url=" + url])
        output = self.gh(*args)
        ids = re.findall(r"https://github\.com/" + re.escape(self.repo) +
                         r"/actions/runs/([1-9][0-9]*)(?=\s|$)", output)
        if len(ids) != 1:
            raise ValueError("unknown dispatch result")
        return ids[0]

    def status(self, run):
        item = json.loads(self.gh("run", "view", run, "--json",
                                  "databaseId,attempt,headBranch,event,workflowName,status,conclusion"))
        if (str(item["databaseId"]) != run or item["attempt"] != 1 or item["headBranch"] != "main"
                or item["event"] != "workflow_dispatch" or item["workflowName"] != "Agent testers"):
            raise ValueError("unexpected workflow")
        return item["conclusion"] if item["status"] == "completed" else "active"

    def cancel(self, run):
        self.gh("run", "cancel", run)

    def collect(self, run, dest):
        if self.dry_run:
            raise RuntimeError("预览模式禁止下载")
        command("bash", "scripts/collect.sh", run, str(self.key), str(dest), timeout=180,
                env=dict(ENV, GH_REPO=self.repo, SUMMARY_GROUPING="0", SUMMARY_WEBHOOK_URL=""))
