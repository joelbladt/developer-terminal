#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
[[ $EUID -ne 0 ]] || { echo 'Run as your regular user, not root.' >&2; exit 1; }
case ${1:-} in --packages|'') ;; *) echo 'Usage: install.sh [--packages]'; exit 2;; esac
export PATH="$HOME/.local/bin:$PATH"
if [[ ${1:-} == --packages ]]; then
    sudo apt-get update
    sudo apt-get install -y git curl ca-certificates less bat git-delta btop fzf zoxide tree shellcheck bash-completion pipx python3 python3-venv
    if ! command -v starship >/dev/null; then
        mkdir -p "$HOME/.local/bin"
        installer=$(mktemp)
        curl -fsSL https://starship.rs/install.sh -o "$installer"
        sh "$installer" -y -b "$HOME/.local/bin"
        rm -f -- "$installer"
    fi
    pipx ensurepath
    pipx install tldr
fi
for tool in git curl batcat delta starship fzf zoxide python3; do
    command -v "$tool" >/dev/null || { echo "Missing $tool; run with --packages." >&2; exit 1; }
done
backup=$(mktemp -d "$HOME/.developer-terminal-backup.XXXXXX")
chmod 700 "$backup"
export DT_ROOT="$root" DT_BACKUP="$backup"
# Copy existing files before changes; backups are local and may contain private data.
python3 "$root/scripts/configure-linux.py"
batdir=$(batcat --config-dir)
mkdir -p "$batdir/themes"
for f in config themes/tokyonight_night.tmTheme; do
    if [[ -f $batdir/$f ]]; then mkdir -p "$backup/bat/$(dirname "$f")"; cp -p -- "$batdir/$f" "$backup/bat/$f"; fi
done
theme=$(mktemp)
trap 'rm -f -- "$theme"' EXIT
curl -fsSL https://raw.githubusercontent.com/folke/tokyonight.nvim/main/extras/sublime/tokyonight_night.tmTheme -o "$theme"
python3 -c 'import plistlib,sys; plistlib.load(open(sys.argv[1], "rb"))' "$theme"
cp -- "$theme" "$batdir/themes/tokyonight_night.tmTheme"
cp -- "$root/shared/bat.conf" "$batdir/config"
batcat cache --build
# Apply only the explicitly managed Git keys, not identity or credential settings.
while IFS= read -r -d '' entry; do
    key=${entry%%$'\n'*}; value=${entry#*$'\n'}
    git config --global --replace-all "$key" "$value"
done < <(git config --file "$root/shared/delta.gitconfig" --null --list)
if command -v tldr >/dev/null; then tldr --update || echo 'TLDR cache update failed; retry manually.'; fi
printf 'Done. Backup: %s\nOpen a new Bash session.\n' "$backup"
