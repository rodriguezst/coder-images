import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    "sync_upstream", Path(__file__).resolve().parents[1] / "scripts/sync-upstream.py"
)
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class UpstreamSyncTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.files = {
            "LICENSE.md": ("LICENSE.md", b"Upstream license\n", "100644"),
            "base/ubuntu.Dockerfile": ("images/base/ubuntu.Dockerfile", b"FROM ubuntu:resolute\n", "100644"),
            "base/key.gpg": ("images/base/key.gpg", b"\0binary\xffkey", "100644"),
        }
        self.lock = {"repository": "coder/images", "ref": "main", "commit": "a" * 40, "files": {}}
        for destination, (source, data, mode) in self.files.items():
            path = self.root / destination
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(0o644)
            self.lock["files"][destination] = {"source": source, "sha256": sync.sha256(data), "mode": mode}
        (self.root / sync.LOCK_FILE).write_text(json.dumps(self.lock) + "\n")

    def apply(self, files):
        with contextlib.redirect_stdout(io.StringIO()):
            return sync.apply_snapshot(self.root, self.lock, "b" * 40, files)

    def test_unchanged_files_do_not_advance_the_lock_commit(self):
        before = (self.root / sync.LOCK_FILE).read_bytes()
        self.assertFalse(self.apply(self.files))
        self.assertEqual(before, (self.root / sync.LOCK_FILE).read_bytes())

    def test_add_update_delete_and_binary_files(self):
        files = dict(self.files)
        del files["base/key.gpg"]
        files["base/ubuntu.Dockerfile"] = ("images/base/ubuntu.Dockerfile", b"FROM ubuntu:new\n", "100644")
        files["base/keys/new.gpg"] = ("images/base/keys/new.gpg", b"\xff\0new-key", "100644")
        files["base/setup.sh"] = ("images/base/setup.sh", b"#!/bin/sh\n", "100755")
        node = self.root / "node/Dockerfile"
        node.parent.mkdir()
        node.write_text("Our Node image\n")
        self.assertTrue(self.apply(files))
        self.assertFalse((self.root / "base/key.gpg").exists())
        self.assertEqual((self.root / "base/keys/new.gpg").read_bytes(), b"\xff\0new-key")
        self.assertTrue((self.root / "base/setup.sh").stat().st_mode & 0o111)
        self.assertEqual(node.read_text(), "Our Node image\n")
        lock = json.loads((self.root / sync.LOCK_FILE).read_text())
        self.assertEqual(lock["commit"], "b" * 40)
        sync.verify_local(self.root, lock)

    def test_refuses_to_overwrite_a_local_edit(self):
        path = self.root / "base/ubuntu.Dockerfile"
        path.write_text("Our accidental edit\n")
        with self.assertRaisesRegex(ValueError, "Local edit"):
            self.apply(self.files)
        self.assertEqual(path.read_text(), "Our accidental edit\n")

    def test_rejects_untracked_files_in_base(self):
        (self.root / "base/local.sh").write_text("not upstream")
        with self.assertRaisesRegex(ValueError, "Untracked file"):
            sync.verify_local(self.root, self.lock)

    def test_rejects_path_traversal_and_other_upstream_directories(self):
        for source in ("../escape", "/etc/passwd", "images/base/../../escape", "images/node/Dockerfile"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                sync.local_path(source)

    def test_rejects_symlinked_mirror_files(self):
        key = self.root / "base/key.gpg"
        key.unlink()
        key.symlink_to(self.root / "LICENSE.md")
        with self.assertRaisesRegex(ValueError, "nonregular"):
            sync.verify_local(self.root, self.lock)

    def test_rejects_local_executable_mode_changes(self):
        (self.root / "base/ubuntu.Dockerfile").chmod(0o755)
        with self.assertRaisesRegex(ValueError, "mode change"):
            sync.verify_local(self.root, self.lock)


if __name__ == "__main__":
    unittest.main()
