# Installation

Use the commands in the README. On Windows, install PowerShell 7 and Windows Terminal first (WinGet IDs `Microsoft.PowerShell`, `Microsoft.WindowsTerminal`). Install Python 3.12 or newer separately; `python --version` must work. If using WSL, set up Ubuntu yourself (`wsl --install -d Ubuntu` on a supported Windows machine). Reboot if Windows requires it. This repository does not change Windows execution policy, WSL defaults or legacy PowerShell profiles.

## Windows Terminal appearance

Open Settings → Open JSON file. Make a separate backup of that file. Merge the object in `windows/terminal-scheme.json` into the `schemes` array (replace an existing entry with the same name). Merge the keys in `windows/terminal-defaults.json` into `profiles.defaults`; preserve unrelated keys and all profile GUIDs. Individual profiles may override defaults. Set JetBrainsMono Nerd Font Mono, size 12, normal weight. Keep the existing default profile; choose Ubuntu manually if desired. See [Microsoft documentation](https://learn.microsoft.com/windows/terminal/customize-settings/profile-appearance).

## Dependencies and updates

Packages are obtained from apt, WinGet, PowerShell Gallery and pipx; Starship on Linux is obtained from its official installer. The theme is downloaded from upstream at install time, not vendored or pinned. Exact version reproducibility is not claimed. If package installation changes PATH, restart your terminal and run config-only mode. Review upstream scripts and package sources before installation. Ubuntu package names target 24.04. PowerShell 7 is required.

For an already configured desktop, do not reinstall just to create a backup. The repository is a portable template, not an exact export of your local files.

## Preflight checks

Use `bash scripts/install.sh --check` or `pwsh -NoProfile -File ./scripts/install.ps1 -Check` to validate the config-only prerequisites without installing packages or modifying configuration files. These checks require the installed CLI tools and contact the theme endpoint using HTTPS HEAD. Ubuntu 24.04 (Bash 5+, Python 3.12+) and Windows 11 (PowerShell 7+) are the supported targets. Windows requires Python 3.12+ in both configuration and package modes; package mode additionally requires WinGet. At least 100 MiB of free space in HOME is required as a baseline, not a package-size estimate.

Exit code 2 indicates invalid arguments and 3 indicates a failed preflight. Existing destination directories, regular-file constraints and obvious path conflicts are checked. Linux checks basic write/search permissions; Windows read-only and reparse-point checks do not prove ACL write access. Existing symlinked destination files are rejected. Package mode checks installed tools after provisioning, before configuration changes; a package installation itself is not transactional. Network availability can change after the probe. Managed configuration changes use the journaled [backup and restore](CONFIGURATION.md) implementation. Exit code 4 indicates a configuration transaction or restore failure. Secure download verification remains a separate milestone.
