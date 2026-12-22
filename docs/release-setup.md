# How to set up GitHub for releases

Do this once, when the repository is created or moved. None of it can be
committed, and the [release flow](releasing.md) does not work without it. You
need admin rights on the repository.

## Repository settings

Under **Settings**:

- **General > Pull Requests**: squash merging only, with the pull request
  title as the commit; auto-merge allowed; head branches deleted after merge.
- **Rules > Rulesets**: `main` (everyone: no deletion, no force push, linear
  history, pull requests only, squash only, required checks `gate`,
  `pr-title`, `workflows`, `pre-commit`) and `main-human-gates` (the same
  checks plus `CodeQL`, with the branch up to date; the Renovate App and the
  release App are exempt).
- **Security**: private vulnerability reporting, secret scanning and push
  protection, Dependabot alerts on (Dependabot updates off: Renovate opens
  update PRs); CodeQL default setup off (`codeql.yml` is the advanced setup).
- **Actions > General**: workflow token read-only by default; actions must be
  pinned to a full-length commit SHA.

## What only the maintainer can create

- **Release GitHub App** (once per account): permissions Contents, Pull
  requests and Issues read and write, no webhook, installed on this
  repository. Put its client ID in the `RELEASE_APP_CLIENT_ID` variable and its
  private key in the `RELEASE_APP_PRIVATE_KEY` secret of the
  `release-please` environment (deployment branch `main`, no reviewer). Its
  token makes GitHub run CI on release PRs, which `GITHUB_TOKEN` cannot.
- **`release` environment**: required reviewer the maintainer, deployment
  branch `main`, secret `ANTHROPIC_API_KEY` (optional: enables the automatic
  upload of `api` skills).
- **Immutable releases** stay enabled; the workflow publishes each release
  only after attaching its files.

## Check the result

`/repo:compliance` compares these settings with what
[GOVERNANCE](../GOVERNANCE.md) and [SECURITY](../SECURITY.md) promise. The
access each App and secret has is listed in GOVERNANCE.
