# Command reference

| Command | Expansion |
|---|---|
| `gs` | `git status` |
| `gd` | `git diff` |
| `gds` | `git diff --staged` |
| `glog` | `git log --oneline --graph --decorate --all` |
| `gb` | `git branch -vv` |
| `gf` | `git fetch --all --prune` |
| `dps` | `docker ps` |
| `dpa` | `docker ps -a` |
| `di` | `docker images` |
| `dc` | `docker compose` |
| `dcu` | `docker compose up -d` |
| `dcd` | `docker compose down` |
| `dcl` | `docker compose logs -f` |
| `pa` | `php artisan` |
| `pat` | `php artisan test` |
| `par` | `php artisan route:list` |
| `pam` | `php artisan migrate` |
| `pai` | `php artisan inspire` |
| `cinstall` | `composer install` |
| `cpu` | `composer update` |
| `cpa` | `composer dump-autoload` |
| `ninstall` | `npm install` |
| `nrd` | `npm run dev` |
| `nrb` | `npm run build` |
| `nrt` | `npm run test` |
| `piplist` | `python -m pip list` |
| `pipout` | `python -m pip list --outdated` |
| `lint` | `python -m ruff check .` |
| `fmtcheck` | `python -m ruff format --check .` |
| `venv` | Activate local `.venv` |
| `mkvenv` | Create and activate `.venv` |
| `deactivate` | Deactivate current environment |
| `z`, `zi` | Ranked / interactive directory navigation |
| `bat` | Syntax-highlighted file viewer |
| `tldr git` | Practical command documentation |
| `Ctrl+R`, `Ctrl+T` | History / file search |
| `lt` (Bash) | Filtered directory tree |
| `py` (Bash) | python3 |
| `cls` (Bash; native alias on Windows) | Clear screen |

Bash Python wrappers use `python3`, Windows uses `python`. Commands require their corresponding tools and project context. `pam`, `cpu`, `dcd`, `gf`, `ninstall`, `cinstall` and similar commands may modify local or remote state. No project directory is created by the setup. PowerShell's `gl`, `cpi`, `ni` remain untouched.
