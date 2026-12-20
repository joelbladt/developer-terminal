import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from configure import git_content, profile_content  # noqa: E402
from downloads import verified_or_fetch  # noqa: E402
from transaction import apply_transaction, file_state, restore  # noqa: E402


class IdempotencyTests(unittest.TestCase):
    def test_profile_converges(self):
        for platform in ("linux", "windows"):
            for original in (None, b"", b"# user settings\n"):
                with self.subTest(platform=platform, original=original):
                    first = profile_content(original, platform)
                    self.assertEqual(profile_content(first, platform), first)
                    self.assertEqual(first.count(b"# >>> Developer Terminal >>>"), 1)
                    if original:
                        self.assertIn(original, first)

    def test_git_converges(self):
        first = git_content(b"[user]\n\tname = Example\n")
        self.assertEqual(git_content(first), first)
        self.assertIn(b"name = Example", first)

    def test_verified_theme_reuse(self):
        data = b"theme"
        entry = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        with patch("downloads.load_manifest", return_value={"theme": entry}):
            with patch("downloads.download", return_value=data) as fetch:
                self.assertEqual(verified_or_fetch("theme", data), data)
                fetch.assert_not_called()
                self.assertEqual(verified_or_fetch("theme", b"wrong"), data)
                fetch.assert_called_once_with(entry)

    def test_noop_and_delta_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).absolute()
            first = home / "first"
            second = home / "second"
            first.write_bytes(b"same")
            second.write_bytes(b"old")
            changes = {first: b"same", second: b"new"}
            before = first.stat().st_mtime_ns
            originals = {path: file_state(path) for path in changes}
            backup = apply_transaction(home, changes, originals, lambda: None)
            manifest = json.loads((backup / "manifest.json").read_text())
            self.assertEqual([item["path"] for item in manifest["entries"]], ["second"])
            self.assertEqual(first.stat().st_mtime_ns, before)
            originals = {path: file_state(path) for path in changes}
            with patch("transaction.create_backup") as create:
                result = apply_transaction(home, changes, originals, self.fail)
                self.assertIsNone(result)
                create.assert_not_called()
            self.assertEqual(len(list(home.glob(".developer-terminal-backup-*"))), 1)
            restore(home, backup, set(changes))
            self.assertEqual(second.read_bytes(), b"old")
            self.assertEqual(first.read_bytes(), b"same")


if __name__ == "__main__":
    unittest.main()
