"""Disk cleanup must be limited to the preview, even in a changing checkout."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import testhub_storage as disk


@unittest.skipUnless(disk.CAN_DELETE, "requires descriptor-relative operations")
class Storage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "checkout"
        self.root.mkdir()

    def put(self, path):
        path = self.root / path
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(b"x" * 8192)
        return path

    def clean(self, summary, emulator=False):
        return disk.storage(self.root, dict(snapshot=summary["snapshot"], emulator=emulator))

    def test_cleanup_preserves_experiments_and_reports(self):
        retained = [self.put(path) for path in (
            "runs/42/person/results/person/report.md", "runs/42/results/01.png", "runs/42/agent-output.json",
            "runs/42/node_modules/custom.bin", "runs/42/results.enc/report", "scripts/build/check.py",
            "scripts/__pycache__/script.py", "runs/.testhub-42.pending", "runs/phase5-tools/replay-bin/tool",
            "runs/phase5-tools/ci-wheels/replay.sh", "runs/phase4-tools/demo-app/App.js",
            "runs/phase4-tools/demo-app/android/app/src/Main.java", "runs/phase4-tools/probe-01.png",
            "runs/phase4-tools/ios-smoke.py", "runs/phase4-tools/driver-experiment/compile.sh",
            "runs/phase4-tools/ios-dd/Logs/build.log", "runs/phase4-tools/ios-dd/Build/results/log",
            "runs/phase4-tools/ios-dd/Build/Products/test.sh", "runs/phase4-tools/demo-app/node_modules/report.md",
            "demo-app/node_modules/screen.png", "demo-app/node_modules/custom/.git/config",
            "demo-app/node_modules/custom/mine.txt", disk.AVD + "/config.ini",
        )]
        disposable = [self.put(path) for path in (
            "__pycache__/testhub.cpython-312.pyc", "scripts/web/__pycache__/foo.cpython-39.opt-1.pyc",
            "runs/phase4-tools/gradle-8.14.3/lib/a.jar", "runs/phase4-tools/ios-dd/Build/Products/app.bin",
            "runs/phase4-tools/private-sdk/ndk/27.1.12297006/tools/cc",
            "runs/phase4-tools/demo-app/android/app/build/example.apk",
            "runs/phase4-tools/demo-app/ios/Pods/lib/a.a", "runs/phase5-tools/ci-wheels/pkg.whl",
            "runs/phase5-tools/mat-codex-tools/venv/lib/package/__init__.py",
            "runs/phase5-tools/claude-cli/node_modules/pkg/file.js", "demo-app/node_modules/pkg/file.js",
        )]
        avd = self.put(disk.AVD + "/userdata-qemu.img.qcow2")
        preview = disk.storage(self.root)
        self.assertEqual(preview["total"], sum(preview["sizes"].values()))
        self.assertEqual(preview["sizes"]["cache"], sum(disk.allocated(p.stat()) for p in disposable))
        self.assertEqual(preview["sizes"]["emulator"], disk.allocated(avd.stat()))
        self.assertTrue(all(p.exists() for p in disposable))
        after = self.clean(preview)
        self.assertEqual(after["failed"], 0)
        self.assertEqual(after["removed"], preview["sizes"]["cache"])
        self.assertEqual(after["sizes"]["cache"], 0)
        self.assertTrue(avd.exists())
        self.assertFalse(any(p.exists() for p in disposable))
        self.assertEqual(self.clean(after)["removed"], 0)
        self.clean(after, True)
        self.assertFalse(avd.exists())
        for path in retained:
            self.assertEqual(path.read_bytes(), b"x" * 8192)

    def test_links_and_sparse_disks(self):
        other = self.put("../global-sdk/secret")
        (self.root / "runs").symlink_to(other.parent)
        (self.root / "demo-app").mkdir()
        (self.root / "demo-app/node_modules").symlink_to(other.parent)
        os.link(other, self.root / "a")
        os.link(other, self.root / "b")
        summary = disk.storage(self.root)
        self.assertEqual(summary["total"], disk.allocated(other.stat()))
        self.assertEqual(summary["groups"], [])
        (self.root / "runs").unlink()
        sparse = self.put(disk.AVD + "/userdata-qemu.img")
        with sparse.open("ab") as f:
            f.truncate(128 * 1024 * 1024)
        self.put(disk.PHASE4 + "demo-app/node_modules/test.cache")
        link = self.root / disk.PHASE4 / "demo-app/node_modules/link"
        link.symlink_to(other.parent)
        summary = disk.storage(self.root)
        self.assertEqual(summary["sizes"]["emulator"], sparse.stat().st_blocks * 512)
        self.clean(summary, True)
        self.assertTrue(link.is_symlink())
        self.assertTrue(other.exists())

    def test_changed_preview_and_bad_input(self):
        item = self.put("demo-app/node_modules/pkg/file.dat")
        snapshot = disk.storage(self.root)
        for invalid in ({"path": "runs"}, {"snapshot": snapshot["snapshot"], "emulator": "false"},
                        {"snapshot": snapshot["snapshot"], "emulator": False, "paths": ["demo-app"]}):
            with self.assertRaises(ValueError):
                disk.storage(self.root, invalid)
        item.write_bytes(b"new")
        with self.assertRaises(ValueError):
            self.clean(snapshot)
        self.assertTrue(item.exists())

    def test_link_swap_after_scan_and_partial_failure(self):
        item = self.put("demo-app/node_modules/pkg/file.dat")
        other = self.put("../external/file.dat")
        sibling = self.put("demo-app/node_modules/good.dat")
        _, files, dirs = disk.scan(self.root)
        item.parent.rename(self.root / "moved")
        item.parent.symlink_to(other.parent)
        removed, failed = disk.remove(self.root, files, dirs, False)
        self.assertEqual(failed, 1)
        self.assertGreater(removed, 0)
        self.assertFalse(sibling.exists())
        self.assertTrue(other.exists())
        self.assertTrue((self.root / "moved/file.dat").exists())

    def test_git_files_and_unavailable_index(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        item = self.put("demo-app/node_modules/owned.bin")
        subprocess.run(["git", "add", "-f", "demo-app/node_modules/owned.bin"], cwd=self.root, check=True)
        cache = self.put("demo-app/node_modules/cache.bin")
        with patch.object(disk, "tracked_files", side_effect=OSError):
            preview = disk.storage(self.root)
            self.assertTrue(preview["warning"])
            with self.assertRaises(ValueError):
                self.clean(preview)
        self.assertTrue(cache.exists())
        self.clean(disk.storage(self.root))
        self.assertTrue(item.exists())
        self.assertFalse(cache.exists())
