"""Measure this checkout and remove only previewed, local TestHub caches."""
from collections import defaultdict
from contextlib import contextmanager
import hashlib
import os
import re
import stat
import subprocess
import threading

# These are installation/build destinations, never whole experiments or app roots.
PHASE4 = "runs/phase4-tools/"
PHASE5 = "runs/phase5-tools/"
CACHE_DIRS = {
    PHASE4 + "ios-dd/Build": "iOS 构建产物",
    PHASE4 + "ios-dd/ModuleCache.noindex": "iOS 模块缓存",
    PHASE4 + "ios-dd/SDKStatCaches.noindex": "iOS SDK 缓存",
    PHASE4 + "ios-dd/CompilationCache.noindex": "iOS 编译缓存",
    PHASE5 + "mat-codex-tools/node_modules": "Codex 依赖",
    PHASE5 + "mat-codex-tools/venv": "实验虚拟环境",
    PHASE5 + "claude-cli/node_modules": "Claude 依赖",
}
for prefix in ("demo-app/", PHASE4 + "demo-app/"):
    CACHE_DIRS.update({
        prefix + "node_modules": "演示应用依赖",
        prefix + "ios/Pods": "iOS 依赖",
        prefix + "android/.gradle": "Gradle 缓存",
        prefix + "android/app/.cxx": "Android 编译缓存",
        prefix + "android/app/build": "Android 构建产物",
    })

AVD = PHASE4 + "avds/mat-phase4.avd"
DISKS = {"cache.img", "userdata.img", "userdata-qemu.img", "encryptionkey.img",
         "cache.img.qcow2", "userdata-qemu.img.qcow2", "encryptionkey.img.qcow2"}
EVIDENCE = {"report.md", "summary.md", "findings.json", "facts.json", "trace.json",
            "smoke-actions.json", "progress.jsonl", "agent-output.json", "agent-run.json",
            "report.html", "report.json", "report.zip", "trace.params.json"}
KEEP_DIRS = {".git", "results", "results.enc", "screenshots", "reports", "experiments"}
KEEP_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".enc", ".pem", ".key")
SOURCE_EXT = (".sh", ".py", ".m", ".mm", ".rb", ".swift", ".java", ".kt", ".js",
              ".ts", ".jsx", ".tsx", ".c", ".cpp", ".h", ".ps1", ".command")
CAN_DELETE = (hasattr(os, "O_NOFOLLOW") and
              {os.open, os.unlink, os.rmdir, os.stat} <= os.supports_dir_fd)
LOCK = threading.Lock()


def cache_directory(path):
    if re.fullmatch(PHASE4 + r"private-sdk/ndk/\d+(?:\.\d+){2}", path):
        return "Android NDK 副本"
    if re.fullmatch(PHASE4 + r"gradle-\d+(?:\.\d+){1,2}", path):
        return "Gradle 工具副本"
    return CACHE_DIRS.get(path)


def cache_file(directory, name):
    if directory == AVD and name in DISKS:
        return "Android 模拟器磁盘"
    if directory == PHASE5 + "ci-wheels" and name.endswith(".whl"):
        return "Python 安装包"
    if (directory == "__pycache__" or
            (directory.startswith(("scripts/", "tests/")) and directory.endswith("/__pycache__"))):
        if re.fullmatch(r".+\.(?:cpython|pypy)-\d+\w*(?:\.opt-\d+)?\.pyc", name):
            return "Python 字节码"
    return None


def tracked_files(root):
    if not os.path.lexists(root / ".git"):
        return set()
    result = subprocess.run(["git", "ls-files", "-z"], cwd=root, timeout=10,
                            capture_output=True, check=True)
    return {os.fsdecode(p) for p in result.stdout.split(b"\0") if p}


def allocated(info):
    return info.st_blocks * 512 if hasattr(info, "st_blocks") else info.st_size


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def protected(base, directory, name):
    if name in EVIDENCE or name.endswith(KEEP_EXT):
        return True
    # Installed packages contain third-party source. Keep loose scripts at
    # their roots, and source anywhere in generated build directories.
    if name.endswith(SOURCE_EXT):
        return directory == base or base.endswith(("/build", "/Build", "/.cxx", "/.gradle", ".noindex"))
    return False


def scan(root):
    """Return a public summary and a private, exact list of files for this snapshot."""
    warning = ""
    try:
        tracked = tracked_files(root)
    except (OSError, subprocess.SubprocessError):
        tracked = set()
        warning = "无法核对 Git 文件清单，已暂停清理。"
    if not CAN_DELETE:
        warning = "当前系统不支持安全的目录操作，仅提供统计。"
    totals = dict(project=0, git=0, runs=0, cache=0, emulator=0)
    groups = {}
    files = defaultdict(list)
    directories = {}
    seen = set()
    errors = []
    device = root.stat().st_dev
    digest = hashlib.sha256()
    for parent, dirs, names in os.walk(root, onerror=errors.append):
        directory = os.path.relpath(parent, root).replace(os.sep, "/")
        prefix = "" if directory == "." else directory + "/"
        category = {".git": "git", "runs": "runs"}.get(directory.split("/")[0], "project")
        target = directories.get(directory)
        if target and (".git" in dirs or ".git" in names):
            target = None
        # Never descend through a link, a junction or another device.
        for name in sorted(dirs):
            path = prefix + name
            try:
                info = os.lstat(os.path.join(parent, name))
                if (not stat.S_ISDIR(info.st_mode) or info.st_dev != device
                        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                    dirs.remove(name)
                    continue
                label = cache_directory(path)
                if label:
                    directories[path] = (path, label)
                elif target and name.lower() not in KEEP_DIRS and not name.endswith(".xcresult"):
                    directories[path] = target
            except OSError as exc:
                errors.append(exc)
                dirs.remove(name)
        dirs.sort()
        for name in sorted(names):
            try:
                info = os.lstat(os.path.join(parent, name))
            except OSError as exc:
                errors.append(exc)
                continue
            if not stat.S_ISREG(info.st_mode) or info.st_dev != device:
                continue
            if info.st_nlink > 1:
                key = info.st_dev, info.st_ino
                if key in seen:
                    continue
                seen.add(key)
            size = allocated(info)
            path = prefix + name
            base, label = target or (directory, cache_file(directory, name))
            if not label or path in tracked or info.st_nlink != 1 or protected(base, directory, name.lower()):
                totals[category] += size
                continue
            optional = base == AVD
            totals["emulator" if optional else "cache"] += size
            group = groups.setdefault(base, dict(path=base, label=label, size=0, count=0, optional=optional))
            group["size"] += size
            group["count"] += 1
            stamp = identity(info)
            files[directory].append((name, stamp))
            digest.update(os.fsencode(path) + b"\0" + str(stamp).encode())
    if errors:
        warning = "部分文件无法读取，统计不完整。请重新扫描后再清理。"
    summary = dict(total=sum(totals.values()), sizes=totals, warning=warning,
                   groups=sorted(groups.values(), key=lambda item: -item["size"]),
                   snapshot=digest.hexdigest())
    return summary, files, directories


@contextmanager
def open_directory(root_fd, path):
    """Resolve every component relative to an open parent, including on Python 3.9."""
    fd = os.dup(root_fd)
    try:
        for name in path.split("/"):
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def remove(root, files, directories, emulator):
    # No recursive deletion. New entries and changed files survive a concurrent build.
    failed = 0
    removed = 0
    prune = set()
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for directory, entries in files.items():
            if directory == AVD and not emulator:
                continue
            try:
                with open_directory(root_fd, directory) as fd:
                    for name, stamp in entries:
                        try:
                            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                            if identity(info) != stamp or not stat.S_ISREG(info.st_mode):
                                failed += 1
                                continue
                            os.unlink(name, dir_fd=fd)
                            removed += allocated(info)
                            path = directory
                            while path in directories and path not in prune:
                                prune.add(path)
                                path = path.rsplit("/", 1)[0]
                        except OSError:
                            failed += 1
            except OSError:
                failed += len(entries)
        # Only prune empty directories under the selected build/install roots.
        for path in sorted(prune, reverse=True):
            parent, name = path.rsplit("/", 1)
            try:
                with open_directory(root_fd, parent) as fd:
                    os.rmdir(name, dir_fd=fd)
            except OSError:
                pass  # A protected file, link or concurrent build can keep this nonempty.
    finally:
        os.close(root_fd)
    return removed, failed


def storage(root, request=None):
    if not LOCK.acquire(blocking=False):
        raise ValueError("正在扫描或清理，请稍后再试。")
    try:
        summary, files, directories = scan(root)
        if request is None:
            return summary
        if (set(request) != {"snapshot", "emulator"} or type(request["emulator"]) is not bool
                or request["snapshot"] != summary["snapshot"]):
            raise ValueError("清理范围已变化，请重新扫描并核对清单。")
        if summary["warning"]:
            raise ValueError(summary["warning"])
        removed, failed = remove(root, files, directories, request["emulator"])
        result = scan(root)[0]
        result.update(removed=removed, failed=failed)
        return result
    except OSError as exc:
        raise ValueError("无法访问项目目录，请检查权限并重新扫描。") from exc
    finally:
        LOCK.release()
