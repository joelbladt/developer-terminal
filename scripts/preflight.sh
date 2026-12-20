#!/usr/bin/env bash
# Read-only checks; this file is sourced by install.sh.
dt_error() {
    printf '[PREFLIGHT] %s\n' "$*" >&2
    return 1
}

dt_require_commands() {
    local tool missing=0
    for tool in "$@"; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            printf '[PREFLIGHT] Missing command: %s\n' "$tool" >&2
            missing=1
        fi
    done
    (( missing == 0 ))
}

dt_check_destination() {
    local path=$1
    if [[ -e $path || -L $path ]]; then
        [[ -f $path && -r $path && -w $path && ! -L $path ]] ||
            { dt_error "Not a writable regular file (or is a symlink): $path"; return 1; }
    fi
    path=$(dirname -- "$path")
    while [[ ! -e $path && ! -L $path ]]; do
        path=$(dirname -- "$path")
    done
    [[ -d $path && -w $path && -x $path ]] ||
        { dt_error "Destination parent not writable: $path"; return 1; }
}

dt_preflight() {
    local mode=$1 root=$2 file free os_id os_version
    [[ $EUID -ne 0 ]] || { dt_error 'Run as a regular user, not root.'; return 1; }
    [[ $(uname -s) == Linux ]] || { dt_error 'Linux is required.'; return 1; }
    [[ -r /etc/os-release ]] || { dt_error 'Cannot identify OS.'; return 1; }
    os_id=$(sed -n 's/^ID=//p' /etc/os-release | tr -d '"')
    os_version=$(sed -n 's/^VERSION_ID=//p' /etc/os-release | tr -d '"')
    [[ $os_id == ubuntu && $os_version == 24.04 ]] ||
        { dt_error 'Supported distribution: Ubuntu 24.04.'; return 1; }
    (( BASH_VERSINFO[0] >= 5 )) || { dt_error 'Bash 5 or later is required.'; return 1; }
    [[ -d $HOME && -w $HOME && -x $HOME ]] ||
        { dt_error 'HOME must be a writable directory.'; return 1; }
    for file in shared/starship.toml shared/bat.conf shared/delta.gitconfig ubuntu/cli.sh ubuntu/aliases.sh ubuntu/btop-settings.json scripts/configure.py scripts/transaction.py; do
        [[ -f $root/$file && -r $root/$file ]] ||
            { dt_error "Missing repository file: $file"; return 1; }
    done
    for file in .bashrc .gitconfig .config/git/config .config/starship.toml .config/developer/cli.sh .config/developer/aliases.sh .config/btop/btop.conf; do
        dt_check_destination "$HOME/$file" || return 1
    done
    free=$(df -Pk -- "$HOME" | awk 'END {print $4}')
    if [[ ! $free =~ ^[0-9]+$ ]] || (( free < 102400 )); then
        dt_error 'At least 100 MiB free in HOME is required (packages may need more).'
        return 1
    fi
    if [[ $mode == --packages ]]; then
        dt_require_commands sudo apt-get || return 1
    else
        dt_require_commands git curl batcat delta starship fzf zoxide python3 || return 1
    fi
}

dt_check_tools() {
    local root=$1 batdir
    dt_require_commands git curl batcat delta starship fzf zoxide python3 || return 1
    python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' ||
        { dt_error 'Python 3.12 or newer is required.'; return 1; }
    git config --file "$root/shared/delta.gitconfig" --list >/dev/null ||
        { dt_error 'Invalid bundled Git configuration.'; return 1; }
    batdir=$(batcat --config-dir) || return 1
    [[ -n $batdir && $batdir == /* ]] ||
        { dt_error 'Cannot determine absolute bat config directory.'; return 1; }
    dt_check_destination "$batdir/config" || return 1
    dt_check_destination "$batdir/themes/tokyonight_night.tmTheme" || return 1
    curl --fail --silent --show-error --location --head --connect-timeout 10 --max-time 30 \
        https://raw.githubusercontent.com/folke/tokyonight.nvim/main/extras/sublime/tokyonight_night.tmTheme >/dev/null ||
        { dt_error 'Theme endpoint is unreachable.'; return 1; }
}
