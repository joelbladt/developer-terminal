"""Reverse an explicitly selected chain of committed configuration installations."""

import json
import re
from pathlib import Path

from events import emit
from transaction import PREFIX, apply_transaction, digest, file_state, safe_path


def backup_names(selection):
    names = selection.split(",")
    pattern = re.escape(PREFIX) + r"[A-Za-z0-9_-]+"
    if not all(re.fullmatch(pattern, name) for name in names):
        raise ValueError("Provide comma-separated backup directory names, newest first.")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate backup directory in uninstall chain.")
    return names


def read_backup(home, name, allowed):
    backup = safe_path(home, home / name)
    manifest_path = safe_path(home, backup / "manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest.get("schema") != 1
        or manifest.get("state") != "committed"
        or manifest.get("operation", "install") != "install"
    ):
        raise ValueError(f"Not a committed installation backup: {name}")
    entries = {}
    for index, entry in enumerate(manifest["entries"]):
        relative = Path(entry["path"])
        if relative.is_absolute():
            raise ValueError("Absolute backup destination is not allowed.")
        path = safe_path(home, home / relative)
        if path not in allowed or path in entries:
            raise ValueError(f"Unexpected or duplicate backup destination: {path}")
        payload_name = f"{index:03d}.bin"
        if entry["payload"] != payload_name:
            raise ValueError("Unexpected payload name.")
        if not re.fullmatch(r"[a-f0-9]{64}", entry["after"]):
            raise ValueError("Invalid installation content hash.")
        data = None
        mode = entry["mode"]
        if entry["before"] is not None:
            payload = safe_path(home, backup / payload_name)
            data, _ = file_state(payload)
            if data is None or digest(data) != entry["before"]:
                raise ValueError(f"Corrupted backup: {payload}")
            if type(mode) is not int or not 0 <= mode <= 0o777:
                raise ValueError("Invalid backup file permissions.")
        elif mode is not None:
            raise ValueError("Invalid absent-file backup entry.")
        entries[path] = (entry["after"], data, mode)
    if not entries:
        raise ValueError(f"Empty backup manifest: {name}")
    return entries


def uninstall_plan(home, selection, allowed):
    # Simulate the chain first, without changing any source backup or managed file.
    latest = {}
    baseline = {}
    modes = {}
    for name in backup_names(selection):
        for path, (after, before, mode) in read_backup(home, name, allowed).items():
            if path in baseline and digest(baseline[path]) != after:
                raise ValueError(f"Discontinuous or misordered backup chain: {path}")
            latest.setdefault(path, after)
            baseline[path] = before
            modes[path] = mode
    originals = {}
    for path, target in baseline.items():
        safe_path(home, path)
        originals[path] = file_state(path)
        current = digest(originals[path][0])
        if current not in (latest[path], digest(target)):
            raise ValueError(f"Uninstall conflict: {path}; no files changed.")
    return baseline, originals, modes


def uninstall(home, selection, allowed, validate, *, preview=False):
    emit("uninstall", "started")
    changes, originals, modes = uninstall_plan(home, selection, allowed)
    count = 0
    for path, desired in changes.items():
        original, _ = originals[path]
        if original == desired:
            action = "UNCHANGED"
        elif desired is None:
            action = "REMOVE"
        else:
            action = "RESTORE"
        if action != "UNCHANGED":
            count += 1
        print(f"[UNINSTALL] {action}: {path.relative_to(home)}")
    if preview:
        emit("uninstall", "previewed", count=count)
        print("[UNINSTALL] Preview only; no managed files or backups changed.")
        return None
    backup = apply_transaction(
        home, changes, originals, validate, operation="uninstall", desired_modes=modes
    )
    emit("uninstall", "completed", count=count)
    if backup is not None:
        print(f"Uninstall committed. Recovery backup: {backup}")
    return backup
