"""Plan configuration changes, then apply one journaled file transaction."""

import argparse
import json
import os
import plistlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from downloads import verified_or_fetch
from events import emit
from transaction import apply_transaction, file_state, installation_lock, restore, safe_path
from uninstall import uninstall

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.check_output(args, stderr=subprocess.PIPE)


def git_destination(home):
    if os.environ.get("GIT_CONFIG_GLOBAL"):
        raise ValueError("GIT_CONFIG_GLOBAL overrides are not supported by this installer.")
    if os.environ.get("HOME") and Path(os.environ["HOME"]).absolute() != home:
        raise ValueError("HOME differs from the installer home; reconcile Git paths first.")
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    if not xdg.is_absolute():
        raise ValueError("XDG_CONFIG_HOME must be absolute.")
    primary = safe_path(home, home / ".gitconfig")
    alternate = safe_path(home, xdg / "git/config")
    return alternate if not primary.exists() and alternate.exists() else primary


def destinations(home, platform, profile):
    bat = "bat" if platform == "windows" else "batcat"
    batdir = Path(run(bat, "--config-dir").decode().strip())
    if not batdir.is_absolute():
        raise ValueError("bat returned a non-absolute config directory.")
    alias = "aliases.ps1" if platform == "windows" else "aliases.sh"
    shell = "profile.ps1" if platform == "windows" else "cli.sh"
    paths = {
        "starship": home / ".config/starship.toml",
        "aliases": home / ".config/developer" / alias,
        "shell": home / ".config/developer" / shell,
        "profile": profile if platform == "windows" else home / ".bashrc",
        "bat": batdir / "config",
        "theme": batdir / "themes/tokyonight_night.tmTheme",
        "git": git_destination(home),
    }
    if platform == "linux":
        paths["btop"] = home / ".config/btop/btop.conf"
    paths = {key: safe_path(home, value) for key, value in paths.items()}
    if len(set(paths.values())) != len(paths):
        raise ValueError("Managed destination paths overlap.")
    return bat, paths


def read_text(data):
    return "" if data is None else data.decode("utf-8-sig")


def profile_content(data, platform):
    source = read_text(data)
    if platform == "windows":
        labels = ["Starship Prompt", "Pager Configuration", "Developer CLI", "Developer Aliases"]
        block = '. "$HOME/.config/developer/profile.ps1"'
    else:
        labels = ["Starship Prompt", "Developer CLI"]
        block = (
            'if [ -r "$HOME/.config/developer/cli.sh" ]; then\n'
            '    source "$HOME/.config/developer/cli.sh"\nfi'
        )
    for label in [*labels, "Developer Terminal"]:
        start = f"# >>> {label} >>>"
        end = f"# <<< {label} <<<"
        if source.count(start) != source.count(end) or source.count(start) > 1:
            raise ValueError(f"Malformed or duplicate profile block: {label}")
        source = re.sub(
            r"(?ms)^"
            + re.escape(start)
            + r"[^\r\n]*\r?\n.*?^"
            + re.escape(end)
            + r"[^\r\n]*\r?\n?",
            "",
            source,
        )
        if start in source or end in source:
            raise ValueError(f"Unmatched profile block: {label}")
    prefix = source.rstrip()
    if prefix:
        prefix += "\n\n"
    managed_block = f"# >>> Developer Terminal >>>\n{block}\n# <<< Developer Terminal <<<\n"
    return (prefix + managed_block).encode()


def git_content(data):
    with tempfile.TemporaryDirectory() as directory:
        staged = Path(directory) / "gitconfig"
        staged.write_bytes(data or b"")
        entries = run(
            "git", "config", "--file", str(ROOT / "shared/delta.gitconfig"), "--null", "--list"
        )
        for entry in entries.decode().split("\0"):
            if not entry:
                continue
            key, value = entry.split("\n", 1)
            run(
                "git", "config", "--file", str(staged), "--no-includes", "--replace-all", key, value
            )
        return staged.read_bytes()


def btop_content(data):
    source = read_text(data)
    settings = json.loads((ROOT / "ubuntu/btop-settings.json").read_text())
    for key, value in settings.items():
        pattern = r"(?m)^[ \t]*" + re.escape(key) + r"[ \t]*=.*$"
        if re.search(pattern, source):
            source = re.sub(pattern, lambda _: f"{key} = {value}", source)
        else:
            if source and not source.endswith("\n"):
                source += "\n"
            source += f"{key} = {value}\n"
    return source.encode()


def plan(paths, platform, originals):
    folder = "windows" if platform == "windows" else "ubuntu"
    alias = "aliases.ps1" if platform == "windows" else "aliases.sh"
    shell = "profile.ps1" if platform == "windows" else "cli.sh"
    theme = verified_or_fetch("theme", originals[paths["theme"]][0])
    if not isinstance(plistlib.loads(theme), dict):
        raise ValueError("Invalid or oversized theme.")
    changes = {
        paths["starship"]: (ROOT / "shared/starship.toml").read_bytes(),
        paths["shell"]: (ROOT / folder / shell).read_bytes(),
        paths["aliases"]: (ROOT / folder / alias).read_bytes(),
        paths["profile"]: profile_content(originals[paths["profile"]][0], platform),
        paths["theme"]: theme,
        paths["bat"]: (ROOT / "shared/bat.conf").read_bytes(),
        paths["git"]: git_content(originals[paths["git"]][0]),
    }
    if platform == "linux" and Path("/usr/share/btop/themes/tokyo-night.theme").is_file():
        changes[paths["btop"]] = btop_content(originals[paths["btop"]][0])
    emit("configuration", "planned", count=len(changes))
    return changes


def preview(home, changes, originals):
    counts = {"CREATE": 0, "UPDATE": 0, "UNCHANGED": 0}
    for path, data in changes.items():
        original, _ = originals[path]
        if original is None:
            action = "CREATE"
        elif original == data:
            action = "UNCHANGED"
        else:
            action = "UPDATE"
        counts[action] += 1
        print(f"[DRY-RUN] {action}: {path.relative_to(home)}")
    print("[DRY-RUN] " + ", ".join(f"{key}={value}" for key, value in counts.items()))
    if counts["CREATE"] or counts["UPDATE"]:
        print("[DRY-RUN] Would create a delta backup and rebuild the bat cache.")
    else:
        print("[DRY-RUN] No configuration changes required.")
    print("[DRY-RUN] No managed files, backups or packages changed.")
    emit("configuration", "previewed", count=counts["CREATE"] + counts["UPDATE"])
    return counts


def preview_configuration(home, platform, profile):
    _, paths = destinations(home, platform, profile)
    originals = {path: file_state(path) for path in paths.values()}
    changes = plan(paths, platform, originals)
    for path in changes:
        safe_path(home, path)
        if file_state(path) != originals[path]:
            raise ValueError(f"Changed since planning: {path}")
    return preview(home, changes, originals)


def rebuild(bat):
    subprocess.run([bat, "cache", "--build"], check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", required=True, type=Path)
    parser.add_argument("--platform", required=True, choices=["linux", "windows"])
    parser.add_argument("--profile", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--restore", type=Path)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--uninstall")
    mode.add_argument("--uninstall-preview")
    args = parser.parse_args()
    home = args.home.absolute()
    if args.platform == "windows" and args.profile is None:
        parser.error("--profile is required on Windows")
    if (args.platform == "windows") != (os.name == "nt"):
        parser.error("Platform does not match the current OS")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        parser.error("Do not run as root")
    emit("configuration", "started")
    try:
        if args.dry_run:
            preview_configuration(home, args.platform, args.profile)
            emit("configuration", "completed", code=0)
            return 0
        if args.uninstall_preview is not None:
            _, paths = destinations(home, args.platform, args.profile)
            uninstall(home, args.uninstall_preview, set(paths.values()), lambda: None, preview=True)
            emit("configuration", "completed", code=0)
            return 0
        with installation_lock(home):
            bat, paths = destinations(home, args.platform, args.profile)
            if args.uninstall is not None:
                uninstall(home, args.uninstall, set(paths.values()), lambda: rebuild(bat))
            elif args.restore:
                restore(home, args.restore.absolute(), set(paths.values()))
                try:
                    rebuild(bat)
                except subprocess.CalledProcessError:
                    emit("configuration", "cache_warning", "WARNING")
                    print("Restore complete; rebuild the bat cache manually.", file=sys.stderr)
            else:
                originals = {path: file_state(path) for path in paths.values()}
                changes = plan(paths, args.platform, originals)
                backup = apply_transaction(home, changes, originals, lambda: rebuild(bat))
                if backup is not None:
                    print(f"Installation committed. Backup: {backup}")
    except Exception as error:
        emit("configuration", "failed", "ERROR", code=4)
        print(f"[CONFIGURATION] {error}", file=sys.stderr)
        return 4
    emit("configuration", "completed", code=0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
