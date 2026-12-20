# Validation

Run `python3 tests/check.py` on Linux or `python tests/check.py` on Windows. CI checks the configuration syntax on Ubuntu and PowerShell AST syntax on Windows. The desktop setup in the conversation passed interactive tests of fzf, zoxide, bat, Delta, TLDR, Python virtual environments and shell restart. These results do not prove that the newly authored bootstrap scripts run on clean machines. Before tagging v1.0.0, test config-only and package modes twice on disposable Windows/Ubuntu instances, inspect backups and ensure unrelated settings survive.

Manual smoke tests: `starship --version`, `tldr git`, `zoxide query -l`, `git config --get delta.true-color`, `delta --show-config`, `bat --list-themes` (Windows) / `batcat --list-themes` (Ubuntu). Test `mkvenv`, `deactivate`, `venv` in a new disposable directory; verify interpreter path and prompt. Test Git aliases in an existing test repository and Ctrl+R/Ctrl+T/Tab interactively. Do not run migration/update/down commands as smoke tests.

## CI quality gates

`Validate` runs on pushes, protected-branch PRs and manual dispatch. Linux checks configuration and Python/Bash syntax, ShellCheck, Ruff lint/format, yamllint, actionlint and a minimal Markdown whitespace baseline. Windows checks PowerShell AST syntax and PSScriptAnalyzer errors; warnings are reported but not blocking yet. The `Security baseline` workflow checks full-length action references; it is not a vulnerability scanner or supply-chain audit. Tool versions are pinned where specified, while hosted runner packages can change. `Gitflow` uses pull_request metadata with no token permissions or checkout. Its workflow definition is PR-controlled and must be reviewed. Linux validation runs automated policy cases against the actual inline Bash script.

After successful runs, require `Linux validation`, `Windows validation`, `Workflow safety` and (once a successful PR run is observed for the corresponding target branch) `Gitflow branch policy`. Do not require checks that have never run. Manual dispatch requires the workflow on the default branch. Full installer integration tests and security hardening are separate milestones.

Preflight regression tests run on both hosted platforms: argument conflicts, missing commands, destination path conflicts and non-mutation checks. Linux root rejection is tested only when running as root. These tests do not install packages or prove a complete clean-machine installation.

Configuration transaction tests run on Linux and Windows using isolated temporary homes: commit/restore, automatic rollback, corrupt backup rejection, later user edits, changes since planning, destination allowlist and locking. These tests are not full installer integration tests. Confirm actual profile, Git and bat behavior in disposable machines before release.

Secure download regression tests run on both platforms using in-memory responses and archives. Linux CI additionally fetches and verifies all pinned upstream artifacts without executing them. Network failures block that check; inspect the logs before retrying or updating pins.

Idempotency tests cover repeated shell profile generation, Git configuration convergence, verified local theme reuse, unchanged file timestamps, delta-only backups, no-op transactions and restoration of changed files on both platforms. Full package-mode repeat tests remain part of clean-machine integration testing.

Dry-run regression tests exercise the real configuration planner for both platform layouts using isolated temporary homes and mocked theme retrieval. They compare preview actions to planned bytes, check that managed files and timestamps are preserved, verify that backup/lock/cache operations are not invoked, and check that private file content is not printed. Actual wrapper execution on clean Windows and Ubuntu remains part of integration testing.

Structured logging tests validate JSON schema fields, quiet default behavior, rejection of arbitrary event metadata and best-effort handling of a closed output stream on both platforms. Native wrapper behavior and full end-to-end log correlation remain integration-test targets.

Uninstall regression tests use isolated temporary homes on both platforms. They cover an ordered multi-install backup chain, preview, conflict and corruption rejection, duplicate and malformed selections, incorrect ordering, repeat uninstall, recovery restore and automatic rollback after validation failure. Actual wrapper and package preservation tests remain part of clean-machine integration testing.

See [integration and release acceptance](INTEGRATION.md) for the automated hosted Ubuntu lifecycle and the remaining Windows 11 / WSL2 clean-machine protocol. A green hosted workflow is not a release sign-off.
