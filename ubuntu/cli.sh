#!/usr/bin/env bash
# Interactive Bash only.
[[ $- == *i* ]] || return 0
export PATH="$HOME/.local/bin:$PATH"
export VIRTUAL_ENV_DISABLE_PROMPT=1
export FZF_DEFAULT_OPTS="--height=40% --layout=reverse --border=rounded --info=inline --color=fg:#c0caf5,bg:#1a1b26,hl:#7aa2f7 --color=fg+:#c0caf5,bg+:#292e42,hl+:#7dcfff --color=info:#e0af68,prompt:#9ece6a,pointer:#bb9af7 --color=marker:#9ece6a,spinner:#7dcfff,header:#9aa5ce"
if command -v fzf >/dev/null; then
    if fzf --bash >/dev/null 2>&1; then
        eval "$(fzf --bash)"
    else
        # shellcheck disable=SC1091
        [[ ! -r /usr/share/doc/fzf/examples/key-bindings.bash ]] || source /usr/share/doc/fzf/examples/key-bindings.bash
        # shellcheck disable=SC1091
        [[ ! -r /usr/share/bash-completion/completions/fzf ]] || source /usr/share/bash-completion/completions/fzf
    fi
fi
if command -v zoxide >/dev/null; then
    eval "$(zoxide init bash)"
fi
# shellcheck source=/dev/null
source "$HOME/.config/developer/aliases.sh"
if command -v starship >/dev/null; then
    export STARSHIP_CONFIG="$HOME/.config/starship.toml"
    eval "$(starship init bash)"
fi
