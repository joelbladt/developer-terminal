# Changelog

Notable changes are recorded here. The project follows [Semantic Versioning](https://semver.org/) and uses a changelog inspired by [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Initial repository foundation, MIT license, contribution guidelines, community and security policies, and Gitflow documentation.
- Pull request and issue templates.
- Initial cross-platform terminal bootstrap for Windows PowerShell 7 and Ubuntu Bash, with Tokyo Night, Starship, modern CLI tools and developer shortcuts.
- Basic static validation workflow.

- Cross-platform CI, static lint checks, Gitflow branch policy, action pinning baseline and Dependabot configuration.

- Read-only installer preflight mode, platform/dependency checks, destination checks and regression tests on Linux and Windows.

- Shared configuration transaction engine with verified backup manifests, conflict-aware restore, automatic rollback and cross-platform regression tests.

- Pinned direct download manifest, SHA-256 and size verification, restricted HTTPS redirects, verified Linux Starship archive provisioning and security regression tests.

- Idempotent configuration planning, changed-file-only backups, verified local theme reuse and repeat-install regression tests.

- Read-only configuration dry-run mode with create/update/unchanged summaries and cross-platform regression tests.

- Optional structured diagnostic events with per-run correlation, UTC timestamps, safe numeric metadata and cross-platform tests.

- Conflict-aware uninstall and preview using an explicitly selected installation backup chain, with transactional recovery and regression tests.

- Disposable-account integration lifecycle suite, Ubuntu hosted integration workflow and clean-machine release acceptance protocol.

- Fresh Ubuntu 24.04 WSL2 lifecycle integration job on a disposable hosted Windows runner; actual WSL2 kernel and distribution guards.

- Real package-mode repeat acceptance with package mutation events, Ubuntu dpkg inventory, CLI versions, backup and configuration invariants, and bat cache integrity checks.

- Linux interactive profile smoke checks, negative static validation and repair regressions, and documented release acceptance evidence.

### Fixed

- Use the regular pull_request event for Gitflow validation; add branch-policy regression tests.

### Notes

- The current bootstrap version is 0.1.0, not a published release. Clean-machine installation and restoration testing remain outstanding.
