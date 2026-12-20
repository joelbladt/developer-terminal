import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINNED = re.compile(r"^[^\s@]+@[a-f0-9]{40}$")


def main():
    for path in sorted((ROOT / ".github/workflows").glob("*.y*ml")):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = re.match(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", line)
            if match and not PINNED.fullmatch(match.group(1).strip("'\042")):
                raise ValueError(f"{path}: action reference must use a full commit SHA")
    print("PASS: external action references use full commit SHAs")


if __name__ == "__main__":
    main()
