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

## Backup and restore

Each configuration installation with changed managed file contents creates a private directory `.developer-terminal-backup-*` in HOME with a JSON manifest and verified SHA-256 payloads for existing managed files. The manifest records relative paths, pre-install and planned content hashes, and whether a file was absent. Only changed files are included; all their payloads are staged before the first managed file is changed. An unchanged configuration creates no backup and does not rebuild the bat cache. Writes use same-directory temporary files and atomic replacement where supported. On a configuration or validation error, the installer attempts automatic rollback; the backup is retained.

Restore a specific trusted local backup:

```bash
bash scripts/install.sh --restore "$HOME/.developer-terminal-backup-REPLACE_WITH_ID"
```

```powershell
pwsh -NoProfile -File ./scripts/install.ps1 -Restore "$HOME/.developer-terminal-backup-REPLACE_WITH_ID"
```

Replace the placeholder with the actual backup directory printed by the installer. Restore validates every payload and checks destination content against the recorded before/after hashes before modifying files. Conflicting later content changes abort restoration; resolve them manually rather than force overwriting. Newly created managed files are removed. A restore requires the same managed destination paths and bat installation; it does not contact the theme server.

Backups contain private settings; never commit or share them. Linux backup directories use mode 0700; Windows removes inherited ACLs and grants the current user access before storing payloads. Hashes detect corruption, not malicious tampering. Restore only trusted backups created on this machine. Legacy backups without a manifest require manual restoration. Keep shells and btop closed and avoid concurrent edits during the operation.

The transaction covers managed file contents, not package installations, PATH changes from provisioning, generated caches, empty directories, Windows Terminal manual edits, all filesystem metadata or a full system snapshot. The bat cache is rebuilt after restoration where possible. Git writes target the usual global config selection (including an existing XDG config); GIT_CONFIG_GLOBAL overrides and managed paths outside HOME or containing symlinks/reparse points are rejected. Existing profiles must be UTF-8. A crash or interrupted restore can require manual recovery from a prepared manifest; remove a stale .developer-terminal.lock only after confirming no installer is running. Rollback failures retain the backup. Restart shells afterwards.

For an exact local snapshot, copy your actual Windows Terminal settings, PowerShell profile, Bash rc/aliases, developer config, Starship, bat config and theme, Git settings and btop config to a private location. Inspect for secrets before any commit. This repository contains reconstructed portable defaults, not those machine-local files.
