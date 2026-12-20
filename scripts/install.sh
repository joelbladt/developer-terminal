#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ ${1:-} == --restore && $# == 2 ]]; then
    exec python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux --restore "$2"
fi
if (( $# > 1 )); then echo 'Usage: install.sh [--packages|--check|--dry-run|--restore BACKUP]'; exit 2; fi
case ${1:-} in --packages|--check|--dry-run|'') ;; *) echo 'Usage: install.sh [--packages|--check|--dry-run|--restore BACKUP]'; exit 2;; esac
# shellcheck source=scripts/preflight.sh
source "$root/scripts/preflight.sh"
export PATH="$HOME/.local/bin:$PATH"
dt_preflight "${1:-}" "$root" || exit 3
if [[ ${1:-} != --packages ]]; then
    dt_check_tools "$root" "${1:-}" || exit 3
fi
if [[ ${1:-} == --check ]]; then
    echo "[PREFLIGHT] PASS (config-only mode; no files modified)."
    exit 0
fi
if [[ ${1:-} == --dry-run ]]; then
    exec python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux --dry-run
fi
if [[ ${1:-} == --packages ]]; then
    missing=()
    for package in git curl ca-certificates less bat git-delta btop fzf zoxide tree shellcheck bash-completion pipx python3 python3-venv; do
        if [[ $(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true) != installed ]]; then
            missing+=("$package")
        fi
    done
    if (( ${#missing[@]} )); then
        sudo -v || exit 3
        sudo apt-get update
        sudo apt-get install -y "${missing[@]}"
    fi
    if ! command -v starship >/dev/null; then
        python3 -B "$root/scripts/downloads.py" install-starship
    fi
    if ! pipx runpip tldr show tldr >/dev/null 2>&1 && ! command -v tldr >/dev/null; then
        pipx install tldr
        pipx ensurepath
    fi
fi
if [[ ${1:-} == --packages ]]; then dt_check_tools "$root" || exit 3; fi
python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux
printf 'Done. Open a new Bash session. Run tldr --update manually if needed.\n'
