# Contributing to Developer Terminal

Contributions are welcome. Read the [code of conduct](CODE_OF_CONDUCT.md) and [Gitflow guide](docs/GITFLOW.md) before submitting changes.

## Getting started

Fork or clone the repository, start from an up-to-date `develop`, and create a descriptive `feature/*` branch. Discuss substantial changes in an issue before implementation. Never commit secrets, local paths, private shell history, credentials or third-party binaries.

## Quality requirements

- Preserve existing user configuration; changes must be repeatable and backed up where appropriate.
- Keep Windows and Ubuntu behavior consistent where practical, and document platform differences.
- Do not impose a workspace layout, install unrelated runtimes, or overwrite built-in aliases.
- Use explicit error handling, quoted paths and least privilege. Document network access and system changes.
- Update relevant documentation and tests with behavior changes.

Run `python3 tests/check.py` on Ubuntu and follow [validation](docs/VALIDATION.md) for PowerShell. Syntax checks alone do not prove installation correctness. For installer changes, include clean-machine and repeat-install evidence when available; clearly state what was not tested.

## Commits and pull requests

Use [Conventional Commits](https://www.conventionalcommits.org/), e.g. `fix(installer): preserve existing profile`. Submit a focused pull request to `develop`, describe the motivation, risks and tests, and resolve review conversations. Release and hotfix branches follow the Gitflow guide. Do not push directly to protected branches.

Contributions are submitted under the repository's [MIT license](LICENSE); third-party material must retain applicable notices and licenses.
