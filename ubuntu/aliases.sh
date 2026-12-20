#!/usr/bin/env bash
alias cls='clear'
alias bat='batcat'
alias py='python3'
alias lt='tree -a -L 2 -I ".venv|.git|__pycache__|.ruff_cache|.pytest_cache|node_modules|vendor"'
alias gs='git status'
alias gd='git diff'
alias gds='git diff --staged'
alias glog='git log --oneline --graph --decorate --all'
alias gb='git branch -vv'
alias gf='git fetch --all --prune'
alias dps='docker ps'
alias dpa='docker ps -a'
alias di='docker images'
alias dc='docker compose'
alias dcu='docker compose up -d'
alias dcd='docker compose down'
alias dcl='docker compose logs -f'
alias pa='php artisan'
alias pat='php artisan test'
alias par='php artisan route:list'
alias pam='php artisan migrate'
alias pai='php artisan inspire'
alias cinstall='composer install'
alias cpu='composer update'
alias cpa='composer dump-autoload'
alias ninstall='npm install'
alias nrd='npm run dev'
alias nrb='npm run build'
alias nrt='npm run test'
alias piplist='python3 -m pip list'
alias pipout='python3 -m pip list --outdated'
alias lint='python3 -m ruff check .'
alias fmtcheck='python3 -m ruff format --check .'

venv() {
    if [[ ! -f .venv/bin/activate ]]; then
        printf '[ERROR] No virtual environment in %s. Run mkvenv.\n' "$PWD" >&2
        return 1
    fi
    # shellcheck disable=SC1091
    source .venv/bin/activate
}
mkvenv() {
    if [[ -n ${VIRTUAL_ENV:-} ]]; then
        printf '[ERROR] Deactivate the current environment first.\n' >&2
        return 1
    fi
    if [[ -e .venv || -L .venv ]]; then
        printf '[ERROR] .venv already exists. Run venv.\n' >&2
        return 1
    fi
    python3 -m venv .venv || return 1
    venv || return 1
    printf '[PASS] Virtual environment created and activated.\n'
}
