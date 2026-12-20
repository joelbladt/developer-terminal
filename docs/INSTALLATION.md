# Installation

Use the commands in the README. On Windows, install PowerShell 7 and Windows Terminal first (WinGet IDs `Microsoft.PowerShell`, `Microsoft.WindowsTerminal`). Install Python 3.12 or newer separately; `python --version` must work. If using WSL, set up Ubuntu yourself (`wsl --install -d Ubuntu` on a supported Windows machine). Reboot if Windows requires it. This repository does not change Windows execution policy, WSL defaults or legacy PowerShell profiles.

## Windows Terminal appearance

Open Settings → Open JSON file. Make a separate backup of that file. Merge the object in `windows/terminal-scheme.json` into the `schemes` array (replace an existing entry with the same name). Merge the keys in `windows/terminal-defaults.json` into `profiles.defaults`; preserve unrelated keys and all profile GUIDs. Individual profiles may override defaults. Set JetBrainsMono Nerd Font Mono, size 12, normal weight. Keep the existing default profile; choose Ubuntu manually if desired. See [Microsoft documentation](https://learn.microsoft.com/windows/terminal/customize-settings/profile-appearance).

## Dependencies and updates

Packages are obtained from apt, WinGet, PowerShell Gallery and pipx; Starship on Linux is obtained from pinned upstream release archives (v1.28.1, x86-64 or ARM64). The theme is pinned to an upstream commit. Both are verified against the SHA-256 and exact sizes in shared/downloads.json. Exact version reproducibility of package-manager dependencies is not claimed. If package installation changes PATH, restart your terminal and run config-only mode. Review upstream scripts and package sources before installation. Ubuntu package names target 24.04. PowerShell 7 is required.

For an already configured desktop, do not reinstall just to create a backup. The repository is a portable template, not an exact export of your local files.

## Preflight checks

Use `bash scripts/install.sh --check` or `pwsh -NoProfile -File ./scripts/install.ps1 -Check` to validate the config-only prerequisites without installing packages or modifying configuration files. These checks require the installed CLI tools and download and verify the pinned theme over HTTPS. Ubuntu 24.04 (Bash 5+, Python 3.12+) and Windows 11 (PowerShell 7+) are the supported targets. Windows requires Python 3.12+ in both configuration and package modes; package mode additionally requires WinGet. At least 100 MiB of free space in HOME is required as a baseline, not a package-size estimate.

Exit code 2 indicates invalid arguments and 3 indicates a failed preflight. Existing destination directories, regular-file constraints and obvious path conflicts are checked. Linux checks basic write/search permissions; Windows read-only and reparse-point checks do not prove ACL write access. Existing symlinked destination files are rejected. Package mode checks installed tools after provisioning, before configuration changes; a package installation itself is not transactional. Network availability can change after the probe. Managed configuration changes use the journaled [backup and restore](CONFIGURATION.md) implementation. Exit code 4 indicates a configuration transaction or restore failure. Direct downloads use the pinned manifest and reject unapproved HTTPS hosts, redirects, unexpected lengths and SHA-256 mismatches.

## Updating pinned downloads

Review the upstream commit or release and record the exact artifact size and SHA-256 in `shared/downloads.json`. Review manifest changes as security-sensitive code changes. Run `python3 -B scripts/downloads.py check-artifacts` to verify all pinned upstream artifacts. Linux Starship provisioning reads only the verified regular ELF member, without extracting arbitrary archive paths or executing a downloaded installer. The manifest is trusted repository data, not an independently signed upstream attestation. APT, WinGet, PowerShell Gallery and pipx still use their own package trust mechanisms; their transitive versions are not locked. The download socket timeout is 15 seconds and the cooperative transfer deadline is 120 seconds; a blocking read may overrun that deadline. Exit 5 indicates a direct download/provisioning command failure (preflight wraps it as 3, configuration as 4).

## Repeated installations

Configuration installs compare planned bytes against existing managed files. Matching files are not rewritten; if nothing changes, no backup or bat cache rebuild occurs. A locally present theme is reused only when its exact size and pinned SHA-256 match. The explicit check mode still verifies the upstream theme over HTTPS. Package mode skips already installed APT packages and CLI executables; package managers may still make changes when missing dependencies are provisioned. TLDR cache refresh is manual (`tldr --update`). If the bat cache needs repair despite unchanged configuration, run `bat cache --build` or `batcat cache --build` manually.

## Dry-run mode

Run `bash scripts/install.sh --dry-run` on Ubuntu or `pwsh -NoProfile -File ./scripts/install.ps1 -DryRun` on Windows. The mode uses the actual configuration planner and reports CREATE, UPDATE and UNCHANGED destinations, without displaying file contents. It does not create backups, acquire the installation lock, apply configuration, rebuild caches or install packages. It requires the normal config-only prerequisites and cannot be combined with package, check or restore modes. The planner may download the verified theme into memory and uses temporary staging files for Git configuration, which are cleaned up. A preview is a point-in-time estimate, not a reservation or guarantee that a later installation succeeds. Exit 0 means planning succeeded, 2 means invalid arguments, 3 means failed preflight and 4 means failed configuration planning.

## Structured diagnostics

Set `DT_LOG_FORMAT=json` to emit versioned JSON Lines diagnostic events to stderr in addition to the normal console output. Bash: `DT_LOG_FORMAT=json bash scripts/install.sh --dry-run`. PowerShell: `$env:DT_LOG_FORMAT = 'json'; pwsh -NoProfile -File ./scripts/install.ps1 -DryRun`. Unset the variable after use. Events contain UTC timestamps, a per-invocation run ID, level, component, event name and optional numeric count or exit code. No log files are created automatically. Ordinary diagnostics and native tool output can also appear on stderr; consumers must select JSON objects with schema 1 and a run ID. Structured events do not include paths, raw exceptions, URLs, credentials or file contents. Ordinary console messages may contain private paths or external tool diagnostics; review any captured output before sharing. Logging is best effort, not an audit trail. The dry-run remains free of persistent logging side effects.

## Uninstall

Uninstall reverses an explicitly selected chain of committed installation backups, newest first. It does not remove packages. See [configuration and backup](CONFIGURATION.md#uninstall) for selection, preview, recovery and limitations. Use `--uninstall-preview` / `-UninstallPreview` before `--uninstall` / `-Uninstall`. These modes require Python and the original managed destination layout, including bat; they do not contact the theme server. Do not combine them with other modes.
