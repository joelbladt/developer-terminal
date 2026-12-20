import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from transaction import apply_transaction, file_state, restore  # noqa: E402
from uninstall import uninstall, uninstall_plan  # noqa: E402


class UninstallTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.home = Path(self.directory.name).absolute()
        self.profile = self.home / "profile"
        self.profile.write_bytes(b"original")
        self.created = self.home / "created"
        self.allowed = {self.profile, self.created}
        self.first = self.install({self.profile: b"first", self.created: b"created"})
        self.second = self.install({self.profile: b"second"})
        self.chain = f"{self.second.name},{self.first.name}"

    def install(self, changes):
        originals = {path: file_state(path) for path in changes}
        return apply_transaction(self.home, changes, originals, lambda: None)

    def test_chain_and_recovery(self):
        recovery = uninstall(self.home, self.chain, self.allowed, lambda: None)
        self.assertEqual(self.profile.read_bytes(), b"original")
        self.assertFalse(self.created.exists())
        manifest = json.loads((recovery / "manifest.json").read_text())
        self.assertEqual(manifest["operation"], "uninstall")
        self.assertIsNone(uninstall(self.home, self.chain, self.allowed, self.fail))
        restore(self.home, recovery, self.allowed)
        self.assertEqual(self.profile.read_bytes(), b"second")
        self.assertEqual(self.created.read_bytes(), b"created")

    def test_preview(self):
        before = set(self.home.iterdir())
        states = {path: file_state(path) for path in self.allowed}
        uninstall(self.home, self.chain, self.allowed, self.fail, preview=True)
        self.assertEqual(set(self.home.iterdir()), before)
        self.assertEqual({path: file_state(path) for path in self.allowed}, states)

    def test_conflict(self):
        self.created.write_bytes(b"user edits")
        with self.assertRaisesRegex(ValueError, "Uninstall conflict"):
            uninstall(self.home, self.chain, self.allowed, self.fail)
        self.assertEqual(self.profile.read_bytes(), b"second")
        self.assertEqual(self.created.read_bytes(), b"user edits")

    def test_wrong_order(self):
        with self.assertRaisesRegex(ValueError, "Discontinuous"):
            uninstall_plan(self.home, f"{self.first.name},{self.second.name}", self.allowed)

    def test_corruption(self):
        (self.first / "000.bin").write_bytes(b"corrupted")
        with self.assertRaisesRegex(ValueError, "Corrupted backup"):
            uninstall_plan(self.home, self.chain, self.allowed)

    def test_invalid_selection(self):
        for selection in ("../outside", f"{self.first.name},{self.first.name}", ""):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                uninstall_plan(self.home, selection, self.allowed)

    def test_rollback(self):
        def fail():
            raise RuntimeError("cache validation failed")

        with self.assertRaisesRegex(RuntimeError, "cache validation failed"):
            uninstall(self.home, self.chain, self.allowed, fail)
        self.assertEqual(self.profile.read_bytes(), b"second")
        self.assertEqual(self.created.read_bytes(), b"created")

    def test_recovery_backup_not_installation(self):
        recovery = uninstall(self.home, self.chain, self.allowed, lambda: None)
        with self.assertRaisesRegex(ValueError, "Not a committed installation"):
            uninstall_plan(self.home, recovery.name, self.allowed)


if __name__ == "__main__":
    unittest.main()
