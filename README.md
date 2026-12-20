# Developer Terminal

A project-independent terminal setup for **Windows 11 / PowerShell 7** and **Ubuntu 24.04 / Bash (WSL2)**. Tokyo Night colors, JetBrainsMono Nerd Font, Starship, bat, Git Delta, fzf, zoxide, TLDR and developer shortcuts for Git, Docker, PHP/Laravel, Composer, Node.js and Python.

**Status:** 0.1.0 — initial bootstrap, reconstructed from a working desktop configuration. Full clean-machine installation testing is pending. No prescribed workspace, course rules, project scaffolding, credentials or user-specific paths.

## Quick start

Prerequisites: Windows Terminal, PowerShell 7, Python 3.12+ and WinGet on Windows; Ubuntu 24.04 on WSL2 for Bash. Install JetBrainsMono Nerd Font Mono from [Nerd Fonts](https://www.nerdfonts.com/font-downloads) on Windows. Do not copy font files into this repository.

Review scripts before running. Installers modify the current user's shell configuration, bat theme/config and selected global Git settings; they back up existing managed files. Package installation is optional. They reuse the pinned Tokyo Night theme only if its local bytes match the manifest; otherwise they download and verify it. Unchanged configuration files are not rewritten and no-op runs create no backup. Linux Starship provisioning uses a pinned, verified release archive. Close btop before configuring it. Use a standard user, not root. Managed configuration writes use a journaled backup and automatic rollback on failure. Package installation and generated caches are outside the file transaction. See [backup and restore](docs/CONFIGURATION.md).

```powershell
# PowerShell 7, from the repository root
pwsh -NoProfile -File ./scripts/install.ps1 -Packages
```

```bash
# Ubuntu, from the repository root
bash scripts/install.sh --packages
```

To check config-only prerequisites first, use `bash scripts/install.sh --check` or `pwsh -NoProfile -File ./scripts/install.ps1 -Check`. These checks download and verify the pinned theme but do not modify configuration files.

Preview configuration changes using `bash scripts/install.sh --dry-run` or `pwsh -NoProfile -File ./scripts/install.ps1 -DryRun`. Dry-run requires existing CLI dependencies and does not apply changes or install packages.

Omit `-Packages` / `--packages` to configure existing installations. No PHP, Node.js, Docker or Ruff installation is performed. Apply Windows Terminal appearance manually using the two JSON snippets in `windows/` (preserves profiles, default distro, key bindings). Restart Terminal completely.

Set `DT_LOG_FORMAT=json` for optional structured diagnostic events on stderr. See [installation documentation](docs/INSTALLATION.md) for examples and privacy limitations.

To reverse managed configuration changes, use the [uninstall preview and uninstall commands](docs/CONFIGURATION.md#uninstall) with an explicit backup chain. Installed packages are retained.

## Documentation

- [Installation](docs/INSTALLATION.md)
- [Configuration and backup](docs/CONFIGURATION.md)
- [Command reference](docs/COMMANDS.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Validation](docs/VALIDATION.md)
- [Integration and release acceptance](docs/INTEGRATION.md)

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [Gitflow](docs/GITFLOW.md), [CHANGELOG.md](CHANGELOG.md), [Code of Conduct](CODE_OF_CONDUCT.md) and [Security Policy](SECURITY.md).

Developer Terminal is licensed under the [MIT License](LICENSE). Third-party software and themes retain their respective licenses.

## Upstream projects

[Starship](https://starship.rs/), [Tokyo Night](https://github.com/folke/tokyonight.nvim), [bat](https://github.com/sharkdp/bat), [Delta](https://github.com/dandavison/delta), [fzf](https://github.com/junegunn/fzf), [zoxide](https://github.com/ajeetdsouza/zoxide), [PSFzf](https://github.com/kelleyma49/PSFzf), [TLDR](https://github.com/tldr-pages/tldr-python-client), [btop](https://github.com/aristocratos/btop). External software and themes retain their respective licenses. No third-party binaries or font files are distributed here.
