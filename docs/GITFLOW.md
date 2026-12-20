# Gitflow

`develop` is the default integration branch; `main` holds release history after the initial bootstrap commit. Both are protected. The initial commit is not a release.

| Branch | Starts from | Merges into |
| --- | --- | --- |
| feature/* | develop | develop |
| release/* | develop | main, develop |
| hotfix/* | main | main, develop |

## Feature

```bash
git switch develop
git pull --ff-only origin develop
git switch -c feature/descriptive-name
# Implement and test changes.
git add .
git commit -m "feat(scope): describe change"
git push -u origin feature/descriptive-name
```

Open a pull request to develop. Use a merge commit, not squash or rebase. Delete the feature branch only after merging.

## Release

Create release/X.Y.Z from current develop. Stabilize the release, update VERSION and CHANGELOG.md, run the full validation suite, and open a PR to main. After merging, tag the actual main merge commit with annotated tag vX.Y.Z and publish the GitHub release. Open a PR from the same release branch to develop to integrate release changes. Resolve conflicts without discarding unrelated development. Delete the branch after both merges. Do not move published tags; issue a new version instead.

## Hotfix

Create hotfix/X.Y.Z from main. Apply and test a focused fix, update version and changelog, open a PR to main, tag the merged commit and publish a patch release. Integrate the hotfix into develop and any active release branch before deleting it.

## Enforcement

Both permanent branches require pull requests and merge commits; deletion and force pushes are blocked. No required approval is configured for the solo-maintainer workflow. A branch-origin validation workflow is provided; required CI checks are not yet enforced by the documented rulesets. Never bypass these rules for routine development.

Use Conventional Commits and Semantic Versioning. Keep automatic head branch deletion disabled to allow release and hotfix back-merges.

Dependabot may open same-repository `dependabot/*` pull requests to `develop` only. The branch-policy workflow checks the bot author and source repository; external contributors should use `feature/*`. Release/hotfix PRs to `main` must originate in this repository. Required status checks are enabled only after a successful observed run. The branch-policy workflow uses the regular pull_request event with no token permissions and no checkout. Review workflow changes explicitly: PR-authored workflow definitions can be changed by contributors, so this check is a process guard rather than an independent security boundary. Require the check only after observing successful runs on PRs to the corresponding target branch.
