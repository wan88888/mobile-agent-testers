#!/usr/bin/env python3
"""TestHub 本地工作台。提交并跟踪 GitHub Actions 测试，自动取回本地报告。"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import secrets
import shlex
import shutil
import subprocess
import webbrowser

from scripts.llm_provider import PRESETS, resolve
from scripts.smoke_report import evidence, practice_report
from scripts.testhub_analysis import compare, quality
from scripts.testhub_storage import storage
from scripts.testhub_tasks import REPO, Tasks, TaskError

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
DEMO = ROOT / "dashboard/demo-data/2"
PERSONAS = json.loads((ROOT / "personas.json").read_text(encoding="utf-8"))
PLATFORMS = {p["id"]: p["platform"] for p in PERSONAS}
NAME = r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}"
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/analysis.js": ("analysis.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def repository():
    # Read only the local origin. gh repo view can contact GitHub and select the upstream.
    try:
        result = subprocess.run(["git", "config", "--local", "--get", "remote.origin.url"],
                                cwd=ROOT, capture_output=True, text=True, timeout=3)
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""
    match = re.fullmatch(r"(?:https://github.com/|git@github.com:|ssh://git@github.com/)(" + REPO + ")/?",
                         result.stdout.strip())
    name = match[1].removesuffix(".git") if match else ""
    return name if re.fullmatch(REPO, name) else ""


def context():
    repo = repository()
    home = Path.home() / ".mobile-agent-testers"
    tools = {name: bool(shutil.which(name)) for name in ("gh", "bash", "openssl", "tar", "lark-cli")}
    tools["results_public.pem"] = (ROOT / "results_public.pem").is_file()
    tools["private"] = bool(repo and (home / (repo.replace("/", "_") + ".pem")).is_file())
    tools["feishu.json"] = (home / "feishu.json").is_file()
    models = {key: value[2] for key, value in PRESETS.items()}
    models["deepseek-shared"] = models["deepseek"]
    return dict(repo=repo, tools=tools, personas=PERSONAS, models=models)


def workflow(data):
    """Build only supported inputs. Neither preview nor dispatch takes commands from the client."""
    def field(name, pattern, error):
        value = data.get(name, "")
        if not isinstance(value, str) or not re.fullmatch(pattern, value):
            raise ValueError(error)
        return value

    repo = field("repo", REPO, "请填写运行工作流的仓库，例如 owner/my-testers。")
    kind = field("kind", "smoke|web|android|ios", "请选择测试方式。")
    provider = field("provider", r"[a-z-]+", "请选择模型服务。")
    flags = {f"{platform}_personas": "none" for platform in ("android", "ios", "web")}
    if kind == "smoke":
        flags["web_personas"] = "smoke"
    else:
        selected = data.get("ids")
        if (not isinstance(selected, list) or not selected
                or any(not isinstance(i, str) or PLATFORMS.get(i) != kind for i in selected)):
            raise ValueError("请至少选择一位当前平台的测试员。")
        flags[kind + "_personas"] = ",".join(dict.fromkeys(selected))

    if kind == "web" or (kind == "smoke" and data.get("custom")):
        flags["web_url"] = field("url", r"https?://(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,63}(?:/[a-zA-Z0-9._~/+-]*)?",
                                 "请填写完整的公开 HTTP(S) 网址，去掉账号、端口、参数和片段。")
    elif kind in ("android", "ios") and data.get("custom"):
        flags["source_repo"] = field("source", REPO, "请填写应用源码仓库，例如 owner/app。")
        flags["app_dir"] = field("directory", r"\.|[\w-][\w.-]*(?:/[\w-][\w.-]*)*", "请填写相对目录，仓库根目录用 . 表示。")
        flags["app_id"] = field("app", r"[A-Za-z][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+)+", "请填写应用标识，例如 com.example.app。")

    model = field("model", r"(?:[A-Za-z0-9][A-Za-z0-9._/-]{0,99})?", "请检查模型 ID，勿填写密钥或网址。")
    if provider in PRESETS or provider == "deepseek-shared":
        shared = provider == "deepseek-shared"
        try:
            config = resolve("deepseek" if shared else provider, model)
        except ValueError:
            raise ValueError("请使用服务商支持的视觉模型 ID，或留空使用默认模型。") from None
        # Explicit opt-in to the same endpoint and secret as the Feishu bridge.
        flags["llm_base_url"] = "openai+" + config.base if shared else provider
        secret = "LLM_API_KEY（仅限 DeepSeek 官方密钥）" if shared else config.secret
        if model or shared:
            flags["model"] = config.model
    elif provider == "claude" and kind != "smoke":
        if model and not model.startswith("claude-") and model not in ("sonnet", "opus", "haiku"):
            raise ValueError("请填写 Claude 模型 ID 或留空。")
        flags["model"] = model or "sonnet"
        secret = "CLAUDE_CODE_OAUTH_TOKEN 或 ANTHROPIC_API_KEY"
    elif provider == "codex" and kind != "smoke":
        if model.lower().startswith("deepseek"):
            raise ValueError("请在模型服务中直接选择 DeepSeek。")
        flags["model"] = "codex" + (":" + model if model else "")
        secret = "OPENAI_API_KEY"
    else:
        raise ValueError("请为快速验证选择支持图片的 Chat Completions 服务。")
    return repo, flags, secret


def plan(data):
    repo, flags, secret = workflow(data)
    command = f"gh workflow run agent-testers.yml \\\n  -R {repo}"
    for key, value in flags.items():
        command += " \\\n  -f " + shlex.quote(f"{key}={value}")
    return dict(command=command, secret=secret)


def folders(root):
    if root.is_symlink() or not root.is_dir():
        return []
    try:
        return sorted(p for p in root.iterdir() if re.fullmatch(NAME, p.name)
                      and not p.is_symlink() and p.is_dir())
    except OSError:
        return []


def read(path, limit=500_000):
    # Parents are enumerated by folders() or checked explicitly before descent.
    try:
        if not path.is_symlink() and path.is_file() and path.stat().st_size <= limit:
            return path.read_bytes()
    except OSError:
        pass
    return b""


def record(path):
    try:
        data = json.loads(read(path))
        return data if isinstance(data, dict) else {}
    except (ValueError, RecursionError):
        return {}


def reports(root):
    # Local adapter: results/anna. Decrypted Actions artifact: anna/results/anna.
    for parent in [root] + folders(root):
        results = parent / "results"
        if results.is_symlink() or not results.is_dir():
            continue
        meta = record(results / "agent-run.json")
        if not meta:
            output = record(results / "agent-output.json")
            if output.get("is_error") is True:
                meta = {"status": "error"}
            elif output.get("is_error") is False and output.get("smoke") in ("site_checked", "receipt_verified"):
                meta = {"status": output["smoke"], "platform": "web"}
        people = [p for p in folders(results) if p.name in PLATFORMS or
                  any((p / name).is_file() for name in ("findings.json", "report.md", "facts.json", "trace.json"))]
        if not people and meta:
            yield results, meta
        for person in people:
            yield person, meta


def describe(root, details=False):
    rows = []
    for folder, meta in reports(root):
        missing = folder.name == "results"
        name = "" if missing else folder.name
        facts = record(folder / "facts.json") if not missing else {}
        data = record(folder / "findings.json") if not missing else {}
        issues = data.get("issues")
        valid = isinstance(issues, list) and all(isinstance(i, dict) for i in issues)
        agent = facts.get("agent")
        ended = agent.get("ended") if isinstance(agent, dict) else None
        state = meta.get("status") if ended in (None, "ok") else ended
        state = state or ended
        platform = facts.get("platform") or meta.get("platform") or PLATFORMS.get(name)
        score = data.get("score")
        row = dict(name=name, platform=platform if platform in ("android", "ios", "web") else "",
                   status=state if isinstance(state, str) else "",
                   count=len(issues) if valid else None,
                   score=score if type(score) in (int, float) and 0 <= score <= 10 else None)
        if details and not missing:
            row["issues"] = []
            for issue in issues if valid else []:
                refs = issue.get("screens")
                item = {k: issue[k] if isinstance(issue.get(k), str) else "" for k in ("title", "severity", "screen")}
                if isinstance(issue.get("title"), list):
                    item["title"] = ", ".join(s.strip() for s in issue["title"] if isinstance(s, str) and s.strip())
                item["screens"] = [s for s in refs if isinstance(s, str) and re.fullmatch("[0-9]{1,4}", s)] if isinstance(refs, list) else []
                row["issues"].append(item)
            row["report"] = read(folder / "report.md").decode("utf-8", "replace")
            if platform == "web":
                smoke = evidence(record(folder.parent / "agent-output.json"), data,
                                 record(folder / "smoke-actions.json"),
                                 read(folder / "progress.jsonl"), ended)
                if smoke:
                    row["smoke"] = smoke
                    if smoke["fixture"]:
                        # Legacy model prose could contradict the browser's receipt check.
                        row["report"] = (practice_report(smoke["receipt"], issues)
                                         if valid and smoke["verified"] and len(smoke["steps"]) == 3 else "")
            trace = folder / "trace.json"
            row["trace"] = not trace.is_symlink() and trace.is_file()
            row["shots"] = sorted(p.stem for p in folder.glob("*.png")
                                  if re.fullmatch("[0-9]{1,4}", p.stem) and not p.is_symlink() and p.is_file())
            row["quality"] = quality(row, facts, data, record(trace) if row["trace"] else {})
        rows.append(row)
    result = dict(id=root.name, time=int(root.stat().st_mtime), rows=rows)
    if details:
        result["summary"] = read(root / "SUMMARY.md").decode("utf-8", "replace")
    return result


def history():
    runs = []
    for root in folders(RUNS):
        try:
            info = describe(root)
            if info["rows"] or (root / "SUMMARY.md").is_file():
                runs.append(info)
        except OSError:
            continue
    return sorted(runs, key=lambda run: run["time"], reverse=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, mime="application/json", status=200):
        if mime == "application/json":
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob:; "
                         "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        host = f"127.0.0.1:{self.server.server_port}"
        token = self.headers.get("X-TestHub", "")
        return (self.headers.get("Host") == host and self.headers.get("Origin", "http://" + host) == "http://" + host
                and (self.path in STATIC or secrets.compare_digest(token.encode(), self.server.token.encode())))

    def do_POST(self):
        if not self.allowed() or self.path not in ("/api/plan", "/api/start", "/api/track", "/api/storage/clean"):
            return self.send({}, status=403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, RecursionError):
            return self.send({"error": "请检查输入长度和格式。"}, status=400)
        try:
            if self.path == "/api/storage/clean":
                if any(not task["finished"] for task in self.server.tasks.list()):
                    raise ValueError("有测试任务正在进行，请等待结束后再清理。")
                return self.send(storage(ROOT, data))
            if self.path == "/api/plan":
                return self.send(plan(data))
            if self.path == "/api/start":
                repo, flags, _ = workflow(data)
                task = self.server.tasks.start(repo, data.get("request"), flags=flags, kind=data["kind"])
            else:
                task = self.server.tasks.start(data.get("repo"), data.get("request"), run=data.get("run"))
            self.send(task, status=202)
        except (TaskError, ValueError) as exc:
            self.send({"error": str(exc)}, status=400)

    def do_GET(self):
        if not self.allowed():
            return self.send({}, status=403)
        if self.path in STATIC:
            file, mime = STATIC[self.path]
            return self.send((ROOT / "testhub" / file).read_bytes(), mime + "; charset=utf-8")
        if self.path == "/api/context":
            return self.send(context())
        if self.path == "/api/storage":
            try:
                return self.send(storage(ROOT))
            except ValueError as exc:
                return self.send({"error": str(exc)}, status=400)
        if self.path == "/api/tasks":
            return self.send(self.server.tasks.list())
        if self.path == "/api/runs":
            return self.send(history())
        pair = re.fullmatch(rf"/api/compare/({NAME})/({NAME})", self.path)
        if pair:
            if pair[1] == pair[2]:
                return self.send({"error": "请选择两条不同的记录。"}, status=400)
            roots = {p.name: p for p in folders(RUNS)}
            try:
                runs = [describe(roots[name], True) for name in pair.groups()]
                if all(run["rows"] or run["summary"] for run in runs):
                    return self.send(compare(*runs))
            except (KeyError, OSError):
                pass
            return self.send({"error": "记录已移除或无法读取，请刷新后重新选择。"}, status=404)
        match = re.fullmatch(rf"/api/(demo|runs/({NAME}))(?:/([0-9]{{1,4}})/([0-9]{{1,4}}))?", self.path)
        if match:
            root = RUNS / match[2] if match[2] else DEMO
            if (root in folders(RUNS) if match[2] else root in folders(DEMO.parent) and not DEMO.parent.parent.is_symlink()):
                try:
                    if not match[3]:
                        return self.send(describe(root, True))
                    people = list(reports(root))
                    index = int(match[3])
                    if index < len(people) and people[index][0].name != "results":
                        png = read(people[index][0] / (match[4] + ".png"), 8_000_000)
                        if png.startswith(b"\x89PNG\r\n\x1a\n"):
                            return self.send(png, "image/png")
                except OSError:
                    pass
        self.send({"error": "文件已移除或不可读取，请刷新记录。"}, status=404)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0, help="指定本地端口，默认自动选择")
    parser.add_argument("--no-browser", action="store_true", help="只打印本地链接")
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except (OSError, OverflowError) as exc:
        parser.exit(1, f"无法监听端口，请去掉 --port 重试。{exc}\n")
    with server:
        server.tasks = Tasks(RUNS)
        server.tasks.resume()
        server.token = secrets.token_urlsafe()
        url = f"http://127.0.0.1:{server.server_port}/#{server.token}"
        print(f"TestHub  {url}\n链接可提交测试、访问本机报告和清理缓存，请勿分享。按 Ctrl+C 停止。", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.tasks.stop.set()


if __name__ == "__main__":
    main()
