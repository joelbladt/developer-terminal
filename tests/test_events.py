import contextlib
import io
import json
import os
import unittest
from unittest.mock import patch

from scripts.events import emit


class EventTests(unittest.TestCase):
    def test_json_event(self):
        output = io.StringIO()
        with patch.dict(os.environ, {"DT_LOG_FORMAT": "json"}), contextlib.redirect_stderr(output):
            emit("transaction", "backup_verified", count=2)
        record = json.loads(output.getvalue())
        self.assertEqual(record["schema"], 1)
        self.assertEqual(record["event"], "backup_verified")
        self.assertEqual(record["count"], 2)
        self.assertRegex(record["run_id"], r"^[a-f0-9]{32}$")
        self.assertEqual(record["level"], "INFO")

    def test_default_is_quiet(self):
        output = io.StringIO()
        with patch.dict(os.environ, {"DT_LOG_FORMAT": ""}), contextlib.redirect_stderr(output):
            emit("transaction", "noop")
        self.assertEqual(output.getvalue(), "")

    def test_reject_arbitrary_fields(self):
        with patch.dict(os.environ, {"DT_LOG_FORMAT": "json"}):
            with self.assertRaises(ValueError):
                emit("transaction", "secret contents")
            with self.assertRaises(ValueError):
                emit("transaction", "noop", count="secret contents")

    def test_failed_output_does_not_break_install(self):
        with patch.dict(os.environ, {"DT_LOG_FORMAT": "json"}):
            with patch("builtins.print", side_effect=OSError("closed stream")):
                emit("transaction", "committed")


if __name__ == "__main__":
    unittest.main()
