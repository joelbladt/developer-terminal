# Integration and release acceptance

The integration suite is destructive. Run only on a disposable VM or a dedicated disposable account on a disposable runner. It intentionally replaces the test account's profile and Git configuration. Never run on a personal workstation.

## Automated coverage

The Integration workflow uses Ubuntu 24.04 with a new non-root test account on an ephemeral hosted runner. It invokes the actual package-mode installer and then config-only, check, dry-run, uninstall preview, uninstall and restore. It checks hashes, user settings, file timestamps, repeat installation, conflicts, mode rejection, program availability and event correlation. Existing unit tests exercise injected transaction validation failures and rollback. This is not a blank operating-system image or WSL2 test.

A separate non-optional integration job on the ephemeral `windows-2025` hosted runner installs a uniquely named Ubuntu 24.04 distribution using the official WSL distribution channel. It selects WSL2, checks the actual Linux kernel and distribution version, creates a fresh non-root account, extracts the exact candidate Git archive into its Linux home, and invokes the real package-mode lifecycle. The Windows host is discarded after the job; no existing distribution is unregistered. The test records the candidate commit, WSL version, kernel, OS and architecture in the workflow log. Failure to start WSL2 or run the lifecycle is a failed job, not a skip or a WSL1 fallback. Hosted nested virtualization availability is not guaranteed. A successful x64 run supplies the automated WSL2 evidence for 4.2, not Windows 11 native installation or ARM64 evidence.

Windows hosted runners use Windows Server, not Windows 11; do not weaken the supported-platform preflight to make a test pass. Execute the same suite on a disposable Windows 11 VM instead. No self-hosted runner is automatically registered.

## Clean-machine protocol

Create fresh Ubuntu 24.04 WSL2 and Windows 11 VM snapshots. Install only documented prerequisites, clone the exact candidate commit, and run in a disposable standard-user account. On Windows use the documented Python and PowerShell prerequisites and ensure CLI commands become visible in a new shell. Record the OS build, architecture, tool versions, commit SHA, output and exit status.

Ubuntu:

```bash
export DT_TEST_PROVISION=1
export PATH="$HOME/.local/bin:$PATH"
python3 tests/integration.py --disposable
```

Windows:

```powershell
$env:DT_TEST_PROVISION = '1'
python tests/integration.py --disposable
```

If PATH changes during provisioning require a new process, repeat from a fresh snapshot with the documented prerequisites and record the failure rather than bypassing preflight. The lifecycle now runs package mode twice automatically whenever `DT_TEST_PROVISION=1`. The second invocation must emit both provisioning boundary events and no package mutation events, preserve managed bytes and timestamps, create no backup, preserve bat cache hashes and timestamps, and retain CLI versions. On Ubuntu it also compares the complete dpkg inventory (architecture, version and status) and pipx JSON inventory. Windows native package inventory and lifecycle evidence remain part of 4.3. These checks cover installer-observable mutations, not every external package-manager side effect. Also verify actual interactive profile initialization, fzf bindings, aliases, prompt, bat theme rendering and manual Windows Terminal JSON merge. Test x86-64 and ARM64 where supported.

## Release acceptance matrix

| ID | Scenario | Evidence required |
| --- | --- | --- |
| 4.1 | Test framework | Integration workflow and disposable-mode guard |
| 4.2 | Ubuntu clean machine | Successful fresh WSL2 distribution lifecycle; Linux-only hosted run is supplementary |
| 4.3 | Windows clean machine | Successful Windows 11 VM run |
| 4.4 | Existing settings | Sentinel preservation and exact restore |
| 4.5 | Repeat install | Successful package-mode repeat, no mutation events, unchanged backups, managed bytes/timestamps, bat cache and CLI versions; unchanged Ubuntu dpkg and pipx inventories |
| 4.6 | Failure and recovery | Injected validation error, conflict rejection, rollback |
| 4.7 | Uninstall lifecycle | Preview, uninstall, repeat, recovery restore |
| 4.8 | Security and release | All CI gates, pinned artifact checks, phase 2 acceptance and manual smoke tests |

Do not mark unexecuted tests as passed. Capture evidence per candidate commit. Phase 2 negative CI acceptance cases (invalid JSON, Bash and PowerShell syntax, invalid branch, pending/stale checks, repair and genuine Dependabot PR) must be exercised separately against protected branches without merging invalid changes. The workflow safety check is not a full supply-chain audit. No release tag until all required evidence is recorded.

## Phase 4.8 evidence and outstanding acceptance

The Ubuntu and WSL2 lifecycle jobs also run the installed interactive Bash profile in the disposable account. Smoke checks cover shell initialization, Starship, fzf binding registration, zoxide, Git aliases, Delta configuration, bat theme rendering, TLDR executable and Python virtual environment creation/reactivation. Binding registration is not a real keyboard interaction test. Native Windows profile and Windows Terminal appearance checks remain part of 4.3.

The validation workflow exercises isolated invalid JSON, Bash and Python fixtures through the actual static validation entry point and verifies successful repair. Windows validation checks PowerShell AST rejection and repair. These are regression tests, not proof that GitHub rejects a merge.

Observed historical GitHub evidence (not evidence for the current candidate):

- [PR #5 baseline](https://github.com/joelbladt/developer-terminal/pull/5): positive validation and Gitflow results; intentionally open, do not merge.
- [PR #6 invalid branch](https://github.com/joelbladt/developer-terminal/pull/6): Gitflow failed, other validation passed; intentionally open, do not merge.
- [PR #3 genuine Dependabot](https://github.com/joelbladt/developer-terminal/pull/3): the previous Gitflow workflow had a startup failure; a new genuine bot PR must demonstrate the corrected policy.

As observed on 2026-12-21, the develop ruleset requires Linux validation, Windows validation, Workflow safety and Gitflow branch policy with strict freshness. The main ruleset requires PRs and merge commits but no status checks yet. Integration jobs are not required status checks in either ruleset. Before release, the maintainer must verify the live settings again, exercise invalid syntax PRs, pending/stale checks and repair against the protected target, observe a genuine Dependabot PR under the corrected policy, and roll out required checks to main once the workflows are available there. Record the candidate SHA and links to the actual checks and blocked merge states. Never merge intentionally invalid fixtures or bypass protection to obtain evidence.

Phase 4.8 automation can be implemented before 4.3, but final release sign-off requires all outstanding evidence. No tag or release is created by these checks.

## Failure reporting

Record failing step, exit code, relevant sanitized log lines, expected and actual behavior, fix commit and successful rerun. Do not publish private configuration files, backups or raw logs containing credentials.
