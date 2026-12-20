import contextlib
import io
import plistlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from configure import plan, preview_configuration  # noqa: E402
from transaction import file_state  # noqa: E402


class DryRunTests(unittest.TestCase):
    def test_preview_matches_plan_without_mutations(self):
        for platform in ("linux", "windows"):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as directory:
                home = Path(directory).absolute()
                paths = {
                    "starship": home / "starship",
                    "shell": home / "shell",
                    "aliases": home / "aliases",
                    "profile": home / "profile",
                    "theme": home / "theme",
                    "bat": home / "bat",
                    "git": home / "git",
                    "btop": home / "btop",
                }
                paths["profile"].write_bytes(b"# private user settings\n")
                theme = plistlib.dumps({"name": "test"})
                paths["theme"].write_bytes(theme)
                snapshot = {path: file_state(path) for path in paths.values()}
                before = {path: path.stat().st_mtime_ns for path in paths.values() if path.exists()}
                output = io.StringIO()
                with (
                    patch("configure.destinations", return_value=("bat", paths)),
                    patch("configure.verified_or_fetch", return_value=theme),
                    patch("configure.apply_transaction") as apply,
                    patch("configure.installation_lock") as lock,
                    patch("configure.rebuild") as rebuild,
                    contextlib.redirect_stdout(output),
                ):
                    expected = plan(paths, platform, snapshot)
                    counts = preview_configuration(home, platform, paths["profile"])
                    apply.assert_not_called()
                    lock.assert_not_called()
                    rebuild.assert_not_called()
                self.assertEqual(sum(counts.values()), len(expected))
                for path, data in expected.items():
                    original = snapshot[path][0]
                    if original is None:
                        action = "CREATE"
                    elif original == data:
                        action = "UNCHANGED"
                    else:
                        action = "UPDATE"
                    self.assertIn(f"{action}: {path.name}", output.getvalue())
                self.assertNotIn("private user settings", output.getvalue())
                self.assertEqual({path: file_state(path) for path in paths.values()}, snapshot)
                self.assertEqual({path: path.stat().st_mtime_ns for path in before}, before)
                self.assertEqual(set(home.iterdir()), set(before))


if __name__ == "__main__":
    unittest.main()
