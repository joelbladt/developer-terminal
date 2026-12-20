#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ ${1:-} == --restore && $# == 2 ]]; then
    exec python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux --restore "$2"
fi
if (( $# > 1 )); then echo 'Usage: install.sh [--packages|--check|--restore BACKUP]'; exit 2; fi
case ${1:-} in --packages|--check|'') ;; *) echo 'Usage: install.sh [--packages|--check|--restore BACKUP]'; exit 2;; esac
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
python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux
if command -v tldr >/dev/null; then tldr --update || echo 'TLDR cache update failed; retry manually.'; fi
printf 'Done. Open a new Bash session.\n'
