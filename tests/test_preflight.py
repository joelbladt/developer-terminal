import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PreflightTests(unittest.TestCase):
    def run_bash(self, script, *args):
        return subprocess.run(
            ["bash", "--noprofile", "--norc", "-c", script, "test", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_invalid_arguments(self):
        for args in [("--unknown",), ("--check", "--packages")]:
            with self.subTest(args=args):
                result = self.run_bash('bash scripts/install.sh "$@"', *args)
                self.assertEqual(result.returncode, 2)

    def test_missing_command(self):
        result = self.run_bash(
            "source scripts/preflight.sh; dt_require_commands __dt_nonexistent_command__"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing command", result.stderr)

    def test_destination_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            regular = root / "regular"
            regular.write_text("unchanged", encoding="utf-8")
            link = root / "link"
            link.symlink_to(regular)
            for path, expected in [
                (root / "nested/file", 0),
                (regular, 0),
                (link, 1),
                (root, 1),
                (regular / "child", 1),
            ]:
                with self.subTest(path=path):
                    result = self.run_bash(
                        'source scripts/preflight.sh; dt_check_destination "$1"', str(path)
                    )
                    self.assertEqual(result.returncode, expected, result.stderr)
            self.assertEqual(regular.read_text(encoding="utf-8"), "unchanged")
            self.assertFalse((root / "nested").exists())

    @unittest.skipUnless(getattr(os, "geteuid", lambda: -1)() == 0, "root rejection requires root")
    def test_root_rejected(self):
        result = self.run_bash("bash scripts/install.sh --check")
        self.assertEqual(result.returncode, 3)
        self.assertIn("regular user", result.stderr)


if __name__ == "__main__":
    unittest.main()
