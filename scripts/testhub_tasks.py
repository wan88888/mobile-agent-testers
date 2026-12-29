"""Background GitHub Actions jobs for TestHub. Only known run IDs can be resumed."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time

REPO = r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*"
RUN = r"[1-9][0-9]{0,19}"
ROOT = Path(__file__).resolve().parents[1]
UNKNOWN = "无法确认提交结果。请先在仓库 Actions 页面核对，再用运行链接接入，避免重复计费。"


class TaskError(Exception):
    """Only fixed, user-facing messages may be returned to the browser."""


def check_repo(repo):
    if not isinstance(repo, str) or not re.fullmatch(REPO, repo):
        raise TaskError("请检查工作流仓库名称。")


def run_id(repo, value):
    check_repo(repo)
    prefix = "https://github.com/" + repo + "/actions/runs/"
    match = re.fullmatch(rf"(?:{re.escape(prefix)})?({RUN})/?", value if isinstance(value, str) else "", re.I)
    if not match:
        raise TaskError("请填写运行编号或同一仓库的 GitHub Actions 运行链接。")
    return match[1]


def execute(repo, *args, timeout=45):
    # Never use a shell to interpret workflow fields. Collection must not opt into
    # model grouping or forward the decrypted summary to an inherited webhook.
    env = dict(os.environ, GH_REPO=repo, GH_HOST="github.com", GH_PROMPT_DISABLED="1",
               GH_PAGER="cat", GH_NO_UPDATE_NOTIFIER="1", NO_COLOR="1",
               SUMMARY_GROUPING="0", SUMMARY_WEBHOOK_URL="")
    env.pop("BASH_ENV", None)
    return subprocess.run(args, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=timeout, text=True, errors="replace", check=True).stdout


def dispatch(repo, flags):
    args = ["gh", "workflow", "run", "agent-testers.yml", "-R", repo]
    for key, val in flags.items():
        args.extend(["-f", f"{key}={val}"])
    try:
        output = execute(repo, *args)
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr or ""
        if exc.returncode == 4 or "HTTP 401" in stderr:
            raise TaskError("GitHub 登录已失效，请检查 gh auth status。") from None
        if re.search(r"HTTP (403|404|422)\b", stderr):
            raise TaskError("GitHub 拒绝提交，请检查仓库、Actions 写权限和默认分支上的工作流。") from None
        raise TaskError(UNKNOWN) from None
    except (OSError, subprocess.SubprocessError):
        raise TaskError(UNKNOWN) from None
    ids = re.findall(r"https://github\.com/" + re.escape(repo) + rf"/actions/runs/({RUN})(?=\s|$)", output, re.I)
    if len(ids) != 1:
        raise TaskError(UNKNOWN)
    return ids[0]


def snapshot(repo, run):
    fields = "databaseId,workflowName,event,attempt,status,conclusion,jobs"
    data = json.loads(execute(repo, "gh", "run", "view", run, "-R", repo, "--json", fields))
    if (str(data["databaseId"]) != run or data["workflowName"] != "Agent testers"
            or data["event"] != "workflow_dispatch"):
        raise TaskError("运行编号与 Agent testers 手动工作流不匹配，已停止跟踪。")
    if data["attempt"] != 1:
        raise TaskError("该任务在 GitHub 上重新运行过，无法区分多次运行的附件。请发起独立测试。")
    jobs = []
    for job in data.get("jobs") or []:
        step = next((s["name"] for s in job.get("steps", []) if s["status"] == "in_progress"), "")
        jobs.append(dict(name=job["name"][:160], status=job["status"], step=step[:160],
                         conclusion=job.get("conclusion") or ""))
    return data["status"], data.get("conclusion") or "", jobs


def preflight(repo, root):
    missing = [tool for tool in ("gh", "bash", "openssl", "tar") if not shutil.which(tool)]
    if missing:
        raise TaskError("缺少本机工具，请在「环境检查」中核对 " + "、".join(missing) + "。")
    key = Path.home() / ".mobile-agent-testers" / (repo.replace("/", "_") + ".pem")
    if not key.is_file() or not os.access(key, os.R_OK):
        raise TaskError("找不到该仓库的本机解密私钥，请核对仓库大小写和 ~/.mobile-agent-testers/ 下的密钥。")
    if root.is_symlink():
        raise TaskError("runs 目录不能是符号链接。")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return key


def collect(repo, run, root, key):
    target = root / run
    if root.is_symlink() or target.exists() or target.is_symlink():
        raise TaskError("已有同编号目录，未覆盖文件。请在「测试记录」中核对。")
    # Keep partial downloads and plaintext out of history. collect.sh cleans its
    # enc/ directory on entry, so always give it a brand new private workspace.
    with tempfile.TemporaryDirectory(dir=root, prefix=".collect-") as temp:
        dest = Path(temp) / run
        dest.mkdir(mode=0o700)
        try:
            execute(repo, "bash", "scripts/collect.sh", run, str(key), str(dest), timeout=600)
        except subprocess.CalledProcessError as exc:
            if "No results to decrypt" in (exc.stdout or ""):
                raise TaskError("没有可下载的报告。请检查工作流是否生成附件，或附件是否已过期。") from None
            raise TaskError("下载或解密失败，请核对 GitHub 权限、网络和该仓库的解密私钥。") from None
        except subprocess.TimeoutExpired:
            raise TaskError("下载超时，请检查网络后重试取回。") from None
        if not any((folder / "results").is_dir() for folder in dest.iterdir() if folder.name != "enc"):
            raise TaskError("附件中没有结果目录，请检查工作流输出。")
        if target.exists() or target.is_symlink():
            raise TaskError("已有同编号目录，未覆盖文件。")
        dest.rename(target)


class Tasks:
    def __init__(self, root, interval=12):
        self.root = root
        self.interval = interval
        self.lock = threading.Lock()
        self.items = {}
        self.active = {}
        self.stop = threading.Event()

    def list(self):
        with self.lock:
            return [dict(item) for item in reversed(self.items.values())]

    def resume(self):
        """Recover only exact run IDs. Never persist dispatch inputs or re-submit."""
        if self.root.is_symlink() or not self.root.is_dir():
            return
        for path in self.root.glob(".testhub-*.pending"):
            match = re.fullmatch(rf"\.testhub-({RUN})\.pending", path.name)
            try:
                if not match or path.is_symlink() or not path.is_file() or path.stat().st_size > 512:
                    continue
                self.start(path.read_text(encoding="utf-8"), secrets.token_hex(16), run=match[1])
            except (TaskError, ValueError, OSError):
                continue

    def start(self, repo, request, *, flags=None, run="", kind="import"):
        check_repo(repo)
        if not isinstance(request, str) or not re.fullmatch("[a-f0-9]{32}", request):
            raise TaskError("请求编号无效，请刷新页面。")
        if flags is None:
            run = run_id(repo, run)
        identity = (repo.lower(), run or tuple(sorted(flags.items())))
        with self.lock:
            if request in self.items:
                return dict(self.items[request])
            if identity in self.active:
                return dict(self.items[self.active[identity]])
            if run:
                for other in self.items.values():
                    if not other["finished"] and other["run"] == run and other["repo"].lower() == repo.lower():
                        return dict(other)
            item = dict(id=request, repo=repo, kind=kind, run=run, phase="checking", jobs=[],
                        conclusion="", message="", started=int(time.time()), finished=False)
            self.items[request] = item
            self.active[identity] = request
            threading.Thread(target=self._work, args=(item, flags, identity), daemon=True).start()
            return dict(item)

    def _update(self, item, **values):
        with self.lock:
            item.update(values)

    def _work(self, item, flags, identity):
        repo, run = item["repo"], item["run"]
        message = ""
        marker = None
        try:
            key = preflight(repo, self.root)
            if flags is not None:
                self._update(item, phase="submitting")
                run = dispatch(repo, flags)
                self._update(item, run=run)
            with tempfile.NamedTemporaryFile(dir=self.root, prefix=".tracking-", delete=False) as file:
                file.write(repo.encode())
            marker = self.root / f".testhub-{run}.pending"
            os.replace(file.name, marker)
            self._update(item, phase="queued")
            failures = 0
            while not self.stop.is_set():
                try:
                    status, conclusion, jobs = snapshot(repo, run)
                except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
                    failures += 1
                    if failures >= 5:
                        raise TaskError("连续查询失败，请核对运行编号、gh 登录和网络后重新跟踪。") from None
                    self._update(item, message=f"查询暂时失败，正在重试（{failures}/5）。")
                else:
                    failures = 0
                    if status == "completed":
                        self._update(item, phase="collecting", jobs=jobs, conclusion=conclusion, message="")
                        collect(repo, run, self.root, key)
                        break
                    phase = "running" if status == "in_progress" else "queued"
                    self._update(item, phase=phase, jobs=jobs, message="")
                self.stop.wait(self.interval)
            else:
                return
        except TaskError as exc:
            message = str(exc)
        except Exception:
            # CLI exceptions may include the raw arguments or decrypted output.
            message = "本地处理失败，请检查目录权限、可用空间和工具配置。"
        if marker:
            try:
                marker.unlink(missing_ok=True)
            except OSError:
                pass
        with self.lock:
            self.active.pop(identity)
            item.update(phase="error" if message else "ready", message=message, finished=True)
