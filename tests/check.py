import json
import shutil
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    with (ROOT / "shared/starship.toml").open("rb") as stream:
        tomllib.load(stream)
    for path in ROOT.rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    if shutil.which("git"):
        subprocess.run(
            ["git", "config", "--file", str(ROOT / "shared/delta.gitconfig"), "--list"],
            check=True,
            capture_output=True,
        )
    else:
        raise RuntimeError("git is required for validation")
    if shutil.which("bash"):
        for path in ROOT.rglob("*.sh"):
            subprocess.run(["bash", "-n", str(path)], check=True)
    for path in ROOT.rglob("*.py"):
        compile(path.read_text(encoding="utf-8"), str(path), "exec")
    for path in [ROOT / "ubuntu/aliases.sh", ROOT / "windows/aliases.ps1"]:
        source = path.read_text(encoding="utf-8")
        if "workspace" in source or "masterschool" in source.lower():
            raise ValueError(f"Unexpected project-specific alias: {path}")
    print("PASS: available static checks")


if __name__ == "__main__":
    main()
