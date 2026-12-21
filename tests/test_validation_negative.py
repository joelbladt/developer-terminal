"""Exercise the actual validation entry point against isolated invalid fixtures."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NegativeValidationTests(unittest.TestCase):
    def test_static_validation_rejects_and_recovers(self):
        for relative, invalid in (
            ("shared/negative.json", "{broken"),
            ("ubuntu/negative.sh", "if then\n"),
            ("shared/negative.py", "def broken(\n"),
        ):
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in ("shared", "ubuntu", "windows", "tests"):
                    shutil.copytree(
                        ROOT / name, root / name, ignore=shutil.ignore_patterns("__pycache__")
                    )
                command = [sys.executable, str(root / "tests/check.py")]
                baseline = subprocess.run(command, capture_output=True, check=False)
                self.assertEqual(baseline.returncode, 0, baseline.stderr)
                fixture = root / relative
                fixture.write_text(invalid, encoding="utf-8")
                failed = subprocess.run(command, capture_output=True, check=False)
                self.assertNotEqual(failed.returncode, 0)
                fixture.unlink()
                repaired = subprocess.run(command, capture_output=True, check=False)
                self.assertEqual(repaired.returncode, 0, repaired.stderr)


if __name__ == "__main__":
    unittest.main()
