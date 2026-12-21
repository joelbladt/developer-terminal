#!/usr/bin/env bash
# Called in the disposable integration account after the real installer.
set -euo pipefail
if [[ $EUID == 0 || ${DT_TEST_PROVISION:-} != 1 || ${1:-} != --disposable ]]; then
    echo 'Disposable non-root integration account required.' >&2
    exit 2
fi
# Use a fresh interactive shell and the actual installed profile.
bash --noprofile --rcfile "$HOME/.bashrc" -ic '
    set -eo pipefail
    test "$STARSHIP_CONFIG" = "$HOME/.config/starship.toml"
    test "$VIRTUAL_ENV_DISABLE_PROMPT" = 1
    test -n "$FZF_DEFAULT_OPTS"
    type z >/dev/null
    alias gs >/dev/null
    alias bat >/dev/null
    declare -F mkvenv venv >/dev/null
    bind -P >/dev/null
    bindings=$(bind -X; bind -S; bind -P)
    grep -Fq "\\C-r" <<< "$bindings"
    grep -Fq "\\C-t" <<< "$bindings"
    starship --version
    starship prompt >/dev/null
    zoxide query -l >/dev/null
    test "$(git config --get delta.true-color)" = always
    delta --show-config >/dev/null
    themes=$(batcat --list-themes)
    grep -qi tokyonight_night <<< "$themes"
    printf "smoke test\n" | batcat --color=always --paging=never --language=python >/dev/null
    tldr --version
    temp=$(mktemp -d)
    trap '\''rm -rf -- "$temp"'\'' EXIT
    cd "$temp"
    git init -q
    gs --short
    mkvenv
    test "$VIRTUAL_ENV" = "$temp/.venv"
    python -c "import sys; assert sys.prefix != sys.base_prefix"
    deactivate
    venv
    test "$VIRTUAL_ENV" = "$temp/.venv"
    deactivate
    test -z "${VIRTUAL_ENV:-}"
'
printf 'PASS: Linux interactive profile and CLI smoke tests\n'
