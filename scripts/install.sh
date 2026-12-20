#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if (( $# > 1 )); then echo 'Usage: install.sh [--packages|--check]'; exit 2; fi
case ${1:-} in --packages|--check|'') ;; *) echo 'Usage: install.sh [--packages|--check]'; exit 2;; esac
# shellcheck source=scripts/preflight.sh
source "$root/scripts/preflight.sh"
export PATH="$HOME/.local/bin:$PATH"
dt_preflight "${1:-}" "$root" || exit 3
if [[ ${1:-} != --packages ]]; then
    dt_check_tools "$root" || exit 3
fi
if [[ ${1:-} == --check ]]; then
    echo "[PREFLIGHT] PASS (config-only mode; no files modified)."
    exit 0
fi
if [[ ${1:-} == --packages ]]; then
    sudo -v || exit 3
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
if [[ ${1:-} == --packages ]]; then dt_check_tools "$root" || exit 3; fi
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
