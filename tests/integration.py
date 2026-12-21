"""Destructive acceptance tests: run ONLY on a disposable test machine."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = os.name == "nt"
HOME = Path.home()
BAT = "bat" if WINDOWS else "batcat"
PREFIX = ".developer-terminal-backup-"


def run(args, expected=0, env=None):
    result = subprocess.run(
        args, cwd=ROOT, capture_output=True, text=True, errors="replace", env=env, timeout=900
    )
    if result.returncode != expected:
        raise AssertionError(
            f"Exit {result.returncode}, expected {expected}\n{result.stdout}\n{result.stderr}"
        )
    return result


def installer(*args, expected=0):
    if WINDOWS:
        command = ["pwsh", "-NoProfile", "-File", str(ROOT / "scripts/install.ps1")]
    else:
        command = ["bash", str(ROOT / "scripts/install.sh")]
    return run([*command, *args], expected=expected)


def mode(linux, windows):
    return windows if WINDOWS else linux


def backups():
    return set(HOME.glob(PREFIX + "*"))


def snapshot(paths):
    return {path: path.read_bytes() if path.exists() else None for path in paths}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def profile_path():
    if WINDOWS:
        return Path(run(["pwsh", "-NoProfile", "-Command", "$PROFILE"]).stdout.strip())
    return HOME / ".bashrc"


def managed_paths():
    batdir = Path(run([BAT, "--config-dir"]).stdout.strip())
    paths = [
        profile_path(),
        HOME / ".gitconfig",
        HOME / ".config/git/config",
        HOME / ".config/starship.toml",
        HOME / ".config/developer" / mode("cli.sh", "profile.ps1"),
        HOME / ".config/developer" / mode("aliases.sh", "aliases.ps1"),
        batdir / "config",
        batdir / "themes/tokyonight_night.tmTheme",
    ]
    if not WINDOWS:
        paths.append(HOME / ".config/btop/btop.conf")
    for path in paths:
        require(path.is_relative_to(HOME), f"Unsafe test destination: {path}")
    return paths


def events(result):
    records = []
    for line in result.stderr.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("schema") == 1 and "run_id" in record:
            records.append(record)
    require(bool(records), "No structured events")
    require(len({record["run_id"] for record in records}) == 1, "Run IDs differ")
    return {(record["component"], record["event"]) for record in records}


def package_inventory():
    if WINDOWS:
        return None  # Native Windows inventory acceptance belongs to phase 4.3.
    result = run(
        ["dpkg-query", "-W", "-f=${Package}:${Architecture}=${Version} ${db:Status-Status}\\n"]
    )
    return sorted(result.stdout.splitlines())


def cache_snapshot():
    cache = Path(run([BAT, "--cache-dir"]).stdout.strip())
    require(cache.is_relative_to(HOME), "Unsafe bat cache destination")
    files = sorted(path for path in cache.rglob("*") if path.is_file())
    require(bool(files), "Expected populated bat cache after first installation")
    return {
        path: (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns)
        for path in files
    }


class Lifecycle(unittest.TestCase):
    def test_lifecycle(self):
        require(not backups(), "Use a fresh disposable account without existing backups")
        profile = profile_path()
        profile.parent.mkdir(parents=True, exist_ok=True)
        profile.write_bytes(b"# integration sentinel\n")
        gitconfig = HOME / ".gitconfig"
        gitconfig.write_bytes(b"[user]\n\tname = Integration Sentinel\n")
        # Provision real packages through the public installer.
        if os.environ.get("DT_TEST_PROVISION") == "1":
            installer(mode("--packages", "-Packages"))
        else:
            installer()
        first = backups()
        self.assertEqual(len(first), 1)
        backup = next(iter(first))
        paths = managed_paths()
        installed = snapshot(paths)
        self.assertIn(b"# integration sentinel", profile.read_bytes())
        self.assertIn(b"Integration Sentinel", gitconfig.read_bytes())
        self.assertEqual(profile.read_bytes().count(b"# >>> Developer Terminal >>>"), 1)
        manifest = json.loads((ROOT / "shared/downloads.json").read_text())
        theme = next(path for path in paths if path.suffix == ".tmTheme")
        self.assertEqual(
            hashlib.sha256(theme.read_bytes()).hexdigest(),
            manifest["artifacts"]["theme"]["sha256"],
        )
        for executable in ("git", "starship", BAT, "delta", "fzf", "zoxide"):
            run([executable, "--version"])
        timestamps = {path: path.stat().st_mtime_ns for path in paths if path.exists()}
        installer(mode("--check", "-Check"))
        preview = installer(mode("--dry-run", "-DryRun"))
        self.assertIn("CREATE=0, UPDATE=0", preview.stdout)
        self.assertIn(("configuration", "previewed"), events(preview))
        installer()
        self.assertEqual(backups(), first)
        self.assertEqual(snapshot(paths), installed)
        self.assertEqual({path: path.stat().st_mtime_ns for path in timestamps}, timestamps)
        if os.environ.get("DT_TEST_PROVISION") == "1":
            packages_before = package_inventory()
            cache_before = cache_snapshot()
            tools = ("git", "starship", BAT, "delta", "fzf", "zoxide", "tldr")
            versions = {tool: run([tool, "--version"]).stdout for tool in tools}
            if not WINDOWS:
                pipx_before = json.loads(run(["pipx", "list", "--json"]).stdout)
            repeated = installer(mode("--packages", "-Packages"))
            observed = events(repeated)
            self.assertIn(("installer", "provisioning_started"), observed)
            self.assertIn(("installer", "provisioning_completed"), observed)
            mutations = {
                "apt_install_started",
                "starship_install_started",
                "tldr_install_started",
                "winget_install_started",
                "psfzf_install_started",
                "pipx_install_started",
                "pipx_ensurepath_started",
            }
            self.assertEqual({("installer", event) for event in mutations} & observed, set())
            self.assertEqual(package_inventory(), packages_before)
            if not WINDOWS:
                self.assertEqual(json.loads(run(["pipx", "list", "--json"]).stdout), pipx_before)
            self.assertEqual(cache_snapshot(), cache_before)
            self.assertEqual(backups(), first)
            self.assertEqual(snapshot(paths), installed)
            self.assertEqual({path: path.stat().st_mtime_ns for path in timestamps}, timestamps)
            self.assertEqual({tool: run([tool, "--version"]).stdout for tool in tools}, versions)
            print("PASS: repeated package-mode installation without redundant mutations")
        # Force a real conflict after installation; preview and uninstall must reject it.
        profile.write_bytes(profile.read_bytes() + b"# later user edit\n")
        edited = snapshot(paths)
        installer(mode("--uninstall-preview", "-UninstallPreview"), backup.name, expected=4)
        installer(mode("--uninstall", "-Uninstall"), backup.name, expected=4)
        self.assertEqual(snapshot(paths), edited)
        self.assertEqual(backups(), first)
        profile.write_bytes(installed[profile])
        installer(mode("--uninstall-preview", "-UninstallPreview"), backup.name)
        self.assertEqual(snapshot(paths), installed)
        installer(mode("--uninstall", "-Uninstall"), backup.name)
        self.assertEqual(profile.read_bytes(), b"# integration sentinel\n")
        self.assertEqual(gitconfig.read_bytes(), b"[user]\n\tname = Integration Sentinel\n")
        source_manifest = json.loads((backup / "manifest.json").read_text())
        for entry in source_manifest["entries"]:
            path = HOME / entry["path"]
            data = path.read_bytes() if path.exists() else None
            actual = hashlib.sha256(data).hexdigest() if data is not None else None
            self.assertEqual(actual, entry["before"])
        recovery = backups() - first
        self.assertEqual(len(recovery), 1)
        installer(mode("--uninstall", "-Uninstall"), backup.name)
        self.assertEqual(backups(), first | recovery)
        installer(mode("--restore", "-Restore"), str(next(iter(recovery))))
        self.assertEqual(snapshot(paths), installed)
        for executable in ("git", "starship", BAT, "delta", "fzf", "zoxide"):
            self.assertIsNotNone(shutil.which(executable))
        # Invalid modes must fail without modifying files.
        installer(mode("--dry-run", "-DryRun"), mode("--check", "-Check"), expected=2)
        self.assertEqual(snapshot(paths), installed)
        if not WINDOWS and os.environ.get("DT_TEST_PROVISION") == "1":
            result = run(["bash", str(ROOT / "tests/smoke-linux.sh"), "--disposable"])
            print(result.stdout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--disposable", action="store_true")
    args = parser.parse_args()
    if not args.disposable:
        parser.error("Explicit --disposable acknowledgement required")
    os.environ["DT_LOG_FORMAT"] = "json"
    unittest.main(argv=[sys.argv[0]], verbosity=2)


if __name__ == "__main__":
    main()
