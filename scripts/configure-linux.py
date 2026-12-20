import json
import os
import re
import shutil
from pathlib import Path

home = Path.home()
root = Path(os.environ["DT_ROOT"])
backup = Path(os.environ["DT_BACKUP"])


def save(path):
    if path.is_file():
        dest = backup / path.relative_to(home)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)


def write(path, content):
    save(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


for src, dst in [
    ("shared/starship.toml", ".config/starship.toml"),
    ("ubuntu/cli.sh", ".config/developer/cli.sh"),
    ("ubuntu/aliases.sh", ".config/developer/aliases.sh"),
]:
    write(home / dst, (root / src).read_text())
for name in [".gitconfig", ".config/git/config"]:
    save(home / name)
rc = home / ".bashrc"
s = rc.read_text() if rc.exists() else ""
for label in ["Starship Prompt", "Developer CLI", "Developer Terminal"]:
    s = re.sub(
        r"(?ms)^# >>> " + label + r" >>>\s*\n.*?^# <<< " + label + r" <<<[^\n]*\n?",
        "",
        s,
    )
block = """# >>> Developer Terminal >>>
if [ -r "$HOME/.config/developer/cli.sh" ]; then
    source "$HOME/.config/developer/cli.sh"
fi
# <<< Developer Terminal <<<
"""
write(rc, s.rstrip() + "\n\n" + block)
# Preserve all unrelated btop options. Only configure when its packaged theme exists.
if Path("/usr/share/btop/themes/tokyo-night.theme").is_file():
    p = home / ".config/btop/btop.conf"
    s = p.read_text() if p.exists() else ""
    for key, value in json.loads((root / "ubuntu/btop-settings.json").read_text()).items():
        pattern = r"(?m)^\s*" + re.escape(key) + r"\s*=.*$"
        if re.search(pattern, s):
            s = re.sub(pattern, lambda _: f"{key} = {value}", s)
        else:
            s += f"\n{key} = {value}\n"
    write(p, s)
else:
    print("btop Tokyo Night theme not found; configure in btop manually.")
