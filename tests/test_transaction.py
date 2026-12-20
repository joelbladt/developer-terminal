import json
import tempfile
import unittest
from pathlib import Path

from scripts.transaction import apply_transaction, file_state, installation_lock, restore


class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.home = Path(self.directory.name).absolute()
        self.existing = self.home / "existing"
        self.existing.write_bytes(b"old")
        self.new = self.home / "nested/new"
        self.changes = {self.existing: b"new", self.new: b"created"}
        self.originals = {path: file_state(path) for path in self.changes}

    def install(self, validate=lambda: None):
        return apply_transaction(self.home, self.changes, self.originals, validate)

    def test_commit_and_restore(self):
        backup = self.install()
        self.assertEqual(self.existing.read_bytes(), b"new")
        self.assertEqual(self.new.read_bytes(), b"created")
        manifest = json.loads((backup / "manifest.json").read_text())
        self.assertEqual(manifest["state"], "committed")
        self.assertIsNone(manifest["entries"][1]["before"])
        restore(self.home, backup, set(self.changes))
        self.assertEqual(self.existing.read_bytes(), b"old")
        self.assertFalse(self.new.exists())

    def test_automatic_rollback(self):
        def fail():
            raise RuntimeError("validation failed")

        with self.assertRaisesRegex(RuntimeError, "validation failed"):
            self.install(fail)
        self.assertEqual(self.existing.read_bytes(), b"old")
        self.assertFalse(self.new.exists())
        backup = next(self.home.glob(".developer-terminal-backup-*"))
        manifest = json.loads((backup / "manifest.json").read_text())
        self.assertEqual(manifest["state"], "restored")

    def test_conflict_prevents_restore(self):
        backup = self.install()
        self.existing.write_bytes(b"user edits")
        with self.assertRaisesRegex(ValueError, "Restore conflict"):
            restore(self.home, backup, set(self.changes))
        self.assertEqual(self.existing.read_bytes(), b"user edits")
        self.assertEqual(self.new.read_bytes(), b"created")

    def test_corruption_prevents_restore(self):
        backup = self.install()
        (backup / "000.bin").write_bytes(b"corrupted")
        with self.assertRaisesRegex(ValueError, "Corrupted backup"):
            restore(self.home, backup, set(self.changes))
        self.assertEqual(self.existing.read_bytes(), b"new")
        self.assertTrue(self.new.exists())

    def test_concurrent_change_before_backup(self):
        self.existing.write_bytes(b"user edits")
        with self.assertRaisesRegex(ValueError, "Changed since planning"):
            self.install()
        self.assertEqual(self.existing.read_bytes(), b"user edits")
        self.assertFalse(self.new.exists())

    def test_destination_allowlist(self):
        backup = self.install()
        with self.assertRaisesRegex(ValueError, "Unexpected or duplicate"):
            restore(self.home, backup, {self.new})
        self.assertEqual(self.existing.read_bytes(), b"new")
        self.assertTrue(self.new.exists())

    def test_lock(self):
        with installation_lock(self.home):
            with self.assertRaises(FileExistsError):
                with installation_lock(self.home):
                    self.fail("Lock must reject a second transaction")
        self.assertFalse((self.home / ".developer-terminal.lock").exists())


if __name__ == "__main__":
    unittest.main()
