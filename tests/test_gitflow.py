import os
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO = "example/developer-terminal"


class GitflowPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        workflow = yaml.safe_load(
            (ROOT / ".github/workflows/gitflow.yml").read_text(encoding="utf-8")
        )
        cls.script = workflow["jobs"]["branch-policy"]["steps"][0]["run"]

    def test_branch_policy(self):
        cases = [
            ("feature/test", "develop", REPO, "contributor", True),
            ("feature/test", "develop", "fork/repo", "contributor", True),
            ("release/1.0.0", "main", REPO, "maintainer", True),
            ("release/1.0.0", "develop", REPO, "maintainer", True),
            ("hotfix/1.0.1", "main", REPO, "maintainer", True),
            ("hotfix/1.0.1", "develop", REPO, "maintainer", True),
            ("dependabot/update", "develop", REPO, "dependabot[bot]", True),
            ("dependabot/update", "develop", REPO, "contributor", False),
            ("dependabot/update", "develop", "fork/repo", "dependabot[bot]", False),
            ("dependabot/update", "main", REPO, "dependabot[bot]", False),
            ("feature/test", "main", REPO, "contributor", False),
            ("develop", "main", REPO, "maintainer", False),
            ("main", "develop", REPO, "maintainer", False),
            ("release/1.0.0", "main", "fork/repo", "contributor", False),
            ("hotfix/1.0.1", "main", "fork/repo", "contributor", False),
            ("misc/test", "develop", REPO, "contributor", False),
            ("feature/", "develop", REPO, "contributor", False),
            ("feature/$(exit 1)", "develop", REPO, "contributor", True),
        ]
        for source, target, head_repo, author, allowed in cases:
            with self.subTest(source=source, target=target, author=author, head_repo=head_repo):
                env = {
                    **os.environ,
                    "SOURCE": source,
                    "TARGET": target,
                    "HEAD_REPO": head_repo,
                    "BASE_REPO": REPO,
                    "AUTHOR": author,
                }
                result = subprocess.run(
                    ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", self.script],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode == 0, allowed, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
