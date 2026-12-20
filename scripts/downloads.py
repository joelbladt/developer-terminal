"""Download only explicitly pinned artifacts; verify bytes before use."""

import argparse
import hashlib
import io
import json
import os
import platform
import plistlib
import re
import sys
import tarfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from events import emit
from transaction import atomic_write, safe_path

MANIFEST = Path(__file__).resolve().parents[1] / "shared/downloads.json"
HOSTS = {
    "github.com",
    "raw.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
}


def require_https(url):
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
    ):
        raise ValueError("Unapproved download URL.")


class RestrictedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def load_manifest():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["schema"] != 1:
        raise ValueError("Unsupported download manifest.")
    return manifest["artifacts"]


def download(entry, opener=None):
    emit("download", "started")
    try:
        data = _download(entry, opener)
    except Exception:
        emit("download", "failed", "ERROR")
        raise
    emit("download", "verified", count=len(data))
    return data


def _download(entry, opener=None):
    require_https(entry["url"])
    if not re.fullmatch(r"[a-f0-9]{64}", entry["sha256"]):
        raise ValueError("Invalid pinned SHA-256.")
    size, limit = entry["size"], entry["max_bytes"]
    if not 0 < size <= limit <= 32_000_000:
        raise ValueError("Invalid download size policy.")
    opener = opener or urllib.request.build_opener(RestrictedRedirect())
    request = urllib.request.Request(entry["url"], headers={"Accept-Encoding": "identity"})
    deadline = time.monotonic() + 120
    data = bytearray()
    with opener.open(request, timeout=15) as response:
        require_https(response.geturl())
        length = response.headers.get("Content-Length")
        if length is not None and int(length) != size:
            raise ValueError("Unexpected Content-Length.")
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError("Download deadline exceeded.")
            chunk = response.read(min(65536, size + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
            if len(data) > size:
                raise ValueError("Download exceeded pinned size.")
    if len(data) != size:
        raise ValueError("Unexpected download size.")
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("Download SHA-256 mismatch.")
    return bytes(data)


def fetch(name):
    return download(load_manifest()[name])


def verified_or_fetch(name, existing):
    entry = load_manifest()[name]
    if (
        existing is not None
        and len(existing) == entry["size"]
        and hashlib.sha256(existing).hexdigest() == entry["sha256"]
    ):
        emit("download", "reused", count=len(existing))
        return existing
    return download(entry)


def validate_theme(data):
    # Upstream Tokyo Night begins with DOCTYPE, not an XML declaration.
    if not isinstance(plistlib.loads(data, fmt=plistlib.FMT_XML), dict):
        raise ValueError("Invalid theme dictionary.")


def starship_binary(data):
    # Never extract archive paths to the filesystem.
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        members = archive.getmembers()
        if len(members) != 1:
            raise ValueError("Unexpected Starship archive layout.")
        member = members[0]
        if (
            member.name not in ("starship", "./starship")
            or not member.isfile()
            or not 0 < member.size <= 32_000_000
        ):
            raise ValueError("Unexpected Starship archive member.")
        with archive.extractfile(member) as stream:
            binary = stream.read(32_000_001)
        if len(binary) != member.size or not binary.startswith(b"\x7fELF"):
            raise ValueError("Invalid Starship executable.")
        return binary


def install_starship():
    if platform.system() != "Linux" or os.geteuid() == 0:
        raise ValueError("Starship provisioning requires an unprivileged Linux user.")
    machine = platform.machine()
    if machine not in ("x86_64", "aarch64"):
        raise ValueError("Unsupported Starship architecture; install it manually.")
    home = Path.home().absolute()
    target = safe_path(home, home / ".local/bin/starship")
    binary = starship_binary(fetch(f"starship-{machine}"))
    if target.exists():
        raise ValueError("Starship destination already exists; refusing to overwrite.")
    atomic_write(target, binary, 0o755)
    print("Installed verified Starship v1.28.1.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["check-theme", "install-starship", "check-artifacts"])
    args = parser.parse_args()
    try:
        if args.action == "check-theme":
            validate_theme(fetch("theme"))
        elif args.action == "install-starship":
            install_starship()
        else:
            for name in load_manifest():
                data = fetch(name)
                if name == "theme":
                    validate_theme(data)
                elif name.startswith("starship-"):
                    starship_binary(data)
                print(f"Verified {name}")
    except Exception as error:
        print(f"[DOWNLOAD] {error}", file=sys.stderr)
        return 5
    return 0


if __name__ == "__main__":
    sys.exit(main())
