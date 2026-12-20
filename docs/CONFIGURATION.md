# Configuration and backup

| File | Destination |
|---|---|
| shared/starship.toml | ~/.config/starship.toml |
| ubuntu/cli.sh, aliases.sh | ~/.config/developer/ |
| windows/profile.ps1, aliases.ps1 | ~/.config/developer/ |
| shared/bat.conf | bat/batcat --config-dir → config |
| shared/delta.gitconfig | Selected keys merged into global Git config |
| ubuntu/btop-settings.json | Selected keys in ~/.config/btop/btop.conf |
| windows/terminal-*.json | Manual merge into Windows Terminal settings |

Installers replace known marked blocks from the previous desktop setup (Starship Prompt, Pager Configuration, Developer CLI, Developer Aliases, Developer Terminal as applicable), leaving unrelated profile text intact. Existing unmarked custom initialization may need manual reconciliation. The original Ubuntu `.bash_aliases` is left untouched; new managed aliases load afterwards. Custom aliases/functions with identical names may be shadowed; review before applying. Native PowerShell aliases gl, cpi and ni are not replaced. No ws shortcut is provided.

Local backups are created in the home directory (`.developer-terminal-backup*`) before each managed file is changed. Keep these out of Git: they may contain identity settings, credentials or internal paths. Backups cover the usual Git paths, not arbitrary GIT_CONFIG_GLOBAL/XDG overrides or symlink targets; review these before installation. No automatic rollback or full system backup is provided. Restore individual files from the backup, or remove newly created managed files and their marked profile block if no previous file existed. Restore Git settings selectively or from the backed-up Git config after checking intervening changes. Restart shells afterwards.

For an exact local snapshot, copy your actual Windows Terminal settings, PowerShell profile, Bash rc/aliases, developer config, Starship, bat config and theme, Git settings and btop config to a private location. Inspect for secrets before any commit. This repository contains reconstructed portable defaults, not those machine-local files.
