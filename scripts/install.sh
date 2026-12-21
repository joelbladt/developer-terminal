#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
dt_event() {
    if [[ ${DT_LOG_FORMAT:-} != json ]]; then return 0; fi
    local event=$1 level=$2 code=$3 timestamp
    timestamp=$(date -u +%Y-%m-%dT%H:%M:%SZ) || return 0
    printf '{"schema":1,"timestamp":"%s","run_id":"%s","level":"%s","component":"installer","event":"%s","code":%d}\n' \
        "$timestamp" "$DT_RUN_ID" "$level" "$event" "$code" >&2 || true
}
if [[ ${DT_LOG_FORMAT:-} == json ]]; then
    DT_RUN_ID=$(tr -d '-' </proc/sys/kernel/random/uuid)
    export DT_RUN_ID
fi
dt_finish() {
    local status=$?
    if (( status == 0 )); then dt_event completed INFO "$status"; else dt_event failed ERROR "$status"; fi
}
trap dt_finish EXIT
dt_event started INFO 0
export PATH="$HOME/.local/bin:$PATH"
if [[ ${1:-} == --uninstall || ${1:-} == --uninstall-preview ]] && (( $# == 2 )); then
    python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux "$1" "$2"
    exit $?
fi
if [[ ${1:-} == --restore && $# == 2 ]]; then
    python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux --restore "$2"
    exit $?
fi
if (( $# > 1 )); then echo 'Usage: install.sh [--packages|--check|--dry-run|--restore BACKUP|--uninstall CHAIN|--uninstall-preview CHAIN]'; exit 2; fi
case ${1:-} in --packages|--check|--dry-run|'') ;; *) echo 'Usage: install.sh [--packages|--check|--dry-run|--restore BACKUP|--uninstall CHAIN|--uninstall-preview CHAIN]'; exit 2;; esac
# shellcheck source=scripts/preflight.sh
source "$root/scripts/preflight.sh"
dt_event preflight_started INFO 0
dt_preflight "${1:-}" "$root" || { dt_event preflight_failed ERROR 3; exit 3; }
if [[ ${1:-} != --packages ]]; then
    dt_check_tools "$root" "${1:-}" || { dt_event preflight_failed ERROR 3; exit 3; }
fi
dt_event preflight_completed INFO 0
if [[ ${1:-} == --check ]]; then
    echo "[PREFLIGHT] PASS (config-only mode; no files modified)."
    exit 0
fi
if [[ ${1:-} == --dry-run ]]; then
    python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux --dry-run
    exit $?
fi
if [[ ${1:-} == --packages ]]; then
    dt_event provisioning_started INFO 0
    missing=()
    for package in git curl ca-certificates less bat git-delta btop fzf zoxide tree shellcheck bash-completion pipx python3 python3-venv; do
        if [[ $(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true) != installed ]]; then
            missing+=("$package")
        fi
    done
    if (( ${#missing[@]} )); then
        dt_event apt_install_started INFO 0
        sudo -v || exit 3
        sudo apt-get update
        sudo apt-get install -y "${missing[@]}"
    fi
    if ! command -v starship >/dev/null; then
        dt_event starship_install_started INFO 0
        python3 -B "$root/scripts/downloads.py" install-starship
    fi
    if ! pipx runpip tldr show tldr >/dev/null 2>&1 && ! command -v tldr >/dev/null; then
        dt_event tldr_install_started INFO 0
        pipx install tldr
        pipx ensurepath
    fi
fi
if [[ ${1:-} == --packages ]]; then
    dt_event provisioning_completed INFO 0
    dt_check_tools "$root" || { dt_event preflight_failed ERROR 3; exit 3; }
fi
python3 -B "$root/scripts/configure.py" --home "$HOME" --platform linux
printf 'Done. Open a new Bash session. Run tldr --update manually if needed.\n'
