"""Journaled local configuration transactions."""

import csv
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

if __package__:
    from .events import emit
else:
    from events import emit

PREFIX = ".developer-terminal-backup-"


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def safe_path(home, path):
    home = Path(home).absolute()
    path = Path(path).absolute()
    relative = path.relative_to(home)
    if not relative.parts or ".." in relative.parts:
        raise ValueError(f"Unsafe destination: {path}")
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        attributes = getattr(info, "st_file_attributes", 0)
        if stat.S_ISLNK(info.st_mode) or attributes & 0x400:
            raise ValueError(f"Symlink or reparse point: {part}")
        if part != path and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Parent is not a directory: {part}")
        if part == home:
            break
    return path


def file_state(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None, None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Not a regular file: {path}")
    return path.read_bytes(), stat.S_IMODE(info.st_mode)


def file_hash(path):
    return digest(file_state(path)[0])


def atomic_write(path, data, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".dt-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        if os.name == "nt" and path.exists():
            # Preserve the existing DACL where supported by ReplaceFileW.
            import ctypes
            from ctypes import wintypes

            replace = ctypes.WinDLL("kernel32", use_last_error=True).ReplaceFileW
            replace.argtypes = [
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
                wintypes.DWORD,
                wintypes.LPVOID,
                wintypes.LPVOID,
            ]
            replace.restype = wintypes.BOOL
            if not replace(str(path), str(temporary), None, 0, None, None):
                raise ctypes.WinError(ctypes.get_last_error())
        else:
            os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def restrict_directory(path):
    if os.name == "nt":
        account = subprocess.check_output(["whoami", "/user", "/fo", "csv", "/nh"], encoding="oem")
        sid = next(csv.reader(account.splitlines()))[1]
        subprocess.run(
            ["icacls", str(path), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F"],
            check=True,
            capture_output=True,
        )
    else:
        path.chmod(0o700)


@contextmanager
def installation_lock(home):
    lock = safe_path(home, home / ".developer-terminal.lock")
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        lock.unlink()


def write_manifest(backup, manifest):
    atomic_write(backup / "manifest.json", (json.dumps(manifest, indent=2) + "\n").encode())


def create_backup(home, changes, originals, *, operation="install"):
    backup = Path(tempfile.mkdtemp(prefix=PREFIX, dir=home))
    try:
        restrict_directory(backup)
        entries = []
        for index, (destination, desired) in enumerate(changes.items()):
            path = safe_path(home, destination)
            original, mode = originals[path]
            if file_state(path) != (original, mode):
                raise ValueError(f"Changed since planning: {path}")
            name = f"{index:03d}.bin"
            if original is not None:
                atomic_write(backup / name, original)
                if file_hash(backup / name) != digest(original):
                    raise ValueError(f"Backup verification failed: {path}")
            entries.append(
                {
                    "path": str(path.relative_to(home)),
                    "payload": name,
                    "before": digest(original),
                    "after": digest(desired),
                    "mode": mode,
                }
            )
        manifest = {"schema": 1, "state": "prepared", "operation": operation, "entries": entries}
        write_manifest(backup, manifest)
        return backup, manifest
    except BaseException:
        # No managed file has been changed at this point.
        shutil.rmtree(backup)
        raise


def restore(home, backup, allowed, *, automatic=False):
    emit("restore", "started")
    backup = safe_path(home, backup)
    if backup.parent != home or not backup.name.startswith(PREFIX) or not backup.is_dir():
        raise ValueError("Select a Developer Terminal backup directory directly in HOME.")
    manifest_path = safe_path(home, backup / "manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != 1 or manifest.get("state") not in {"prepared", "committed"}:
        raise ValueError("Unsupported or already restored backup manifest.")
    plan = []
    seen = set()
    for index, entry in enumerate(manifest["entries"]):
        relative = Path(entry["path"])
        if relative.is_absolute():
            raise ValueError("Absolute backup destination is not allowed.")
        path = safe_path(home, home / relative)
        if path not in allowed or path in seen:
            raise ValueError(f"Unexpected or duplicate backup destination: {path}")
        seen.add(path)
        if entry["payload"] != f"{index:03d}.bin":
            raise ValueError("Unexpected payload name.")
        if entry["before"] is None:
            data = None
        else:
            payload = safe_path(home, backup / entry["payload"])
            data = payload.read_bytes()
            if digest(data) != entry["before"]:
                raise ValueError(f"Corrupted backup: {payload}")
        current = file_hash(path)
        if current not in (entry["before"], entry["after"]):
            raise ValueError(f"Restore conflict: {path}; no files restored.")
        if current != entry["before"]:
            plan.append((path, data, entry["mode"], current))
    # Validate all entries before the first write.
    for path, data, mode, expected in reversed(plan):
        safe_path(home, path)
        if file_hash(path) != expected:
            raise ValueError(f"Concurrent modification during restore: {path}")
        if data is None:
            path.unlink()
        else:
            atomic_write(path, data, mode)
    manifest["state"] = "restored"
    write_manifest(backup, manifest)
    emit("restore", "completed", count=len(plan))
    print(f"{'Automatic rollback' if automatic else 'Restore'} complete: {backup}")


def apply_transaction(
    home, changes, originals, validate, *, operation="install", desired_modes=None
):
    # Reject stale plans, including paths that would otherwise be skipped.
    for path in changes:
        safe_path(home, path)
        if file_state(path) != originals[path]:
            raise ValueError(f"Changed since planning: {path}")
    changes = {path: data for path, data in changes.items() if originals[path][0] != data}
    if not changes:
        emit("transaction", "noop", count=0)
        print("Configuration already up to date; no backup created.")
        return None
    backup, manifest = create_backup(home, changes, originals, operation=operation)
    emit("transaction", "backup_verified", count=len(changes))
    print(f"Verified backup: {backup}", flush=True)
    try:
        for entry, (path, data) in zip(manifest["entries"], changes.items(), strict=True):
            safe_path(home, path)
            if file_hash(path) != entry["before"]:
                raise ValueError(f"Concurrent modification: {path}")
            if entry["before"] != entry["after"]:
                mode = entry["mode"] if entry["mode"] is not None else 0o600
                if data is None:
                    path.unlink()
                else:
                    if desired_modes is not None and desired_modes[path] is not None:
                        mode = desired_modes[path]
                    atomic_write(path, data, mode)
        validate()
        manifest["state"] = "committed"
        write_manifest(backup, manifest)
        emit("transaction", "committed", count=len(changes))
    except BaseException:
        emit("transaction", "rollback_started", "WARNING")
        try:
            restore(home, backup, set(changes), automatic=True)
            try:
                validate()
            except Exception:
                print("Rollback restored files; rebuild the bat cache manually.", flush=True)
        except Exception as error:
            emit("transaction", "rollback_failed", "ERROR")
            print(f"Rollback incomplete: {error}. Retain backup: {backup}", flush=True)
        raise
    return backup
