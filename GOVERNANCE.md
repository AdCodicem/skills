# Governance

This repository is a personal project with a single maintainer. This page
says who can change what, and how decisions are made.

## Members and roles

| Member | Role | Responsibilities |
| --- | --- | --- |
| [@AdCodicem](https://github.com/AdCodicem) | Maintainer, repository admin | Reviews and merges pull requests, approves releases, triages issues and vulnerability reports, owns the repository settings and the GitHub Apps |
| Contributors | Anyone opening an issue, a discussion or a pull request | Follow [CONTRIBUTING](CONTRIBUTING.md), sign off their commits (DCO) |

## Access to sensitive resources

| Resource | Who has access |
| --- | --- |
| Repository administration, rulesets, settings | @AdCodicem (2FA enabled) |
| `release` environment (publishing approval, `ANTHROPIC_API_KEY` when set) | @AdCodicem, the only required reviewer |
| `release-please` environment (`RELEASE_APP_PRIVATE_KEY`) | GitHub Actions jobs on `main`; the key is managed by @AdCodicem |
| Release GitHub App, ID 5993342, shared by the account's releasing repositories (opens release pull requests, creates tags and draft releases) | Installed on this repository, owned by @AdCodicem |
| Renovate GitHub App, ID 5953776 (opens and merges dependency updates) | Installed on this repository, owned by @AdCodicem; its key lives in the private [`AdCodicem/renovate`](https://github.com/AdCodicem/renovate) runner |
| Private vulnerability reports and security advisories | @AdCodicem |

No other person has write access. Access is reviewed when this page changes.

## Granting access

Before anyone receives write access, admin rights, a reviewer role on an
environment, or access to a secret, the maintainer reviews them: a history
of accepted contributions to this project, an account with two-factor
authentication, and a stated need. Access is granted at the lowest role that
meets that need, recorded in the table above in the same pull request, and
removed when it is no longer used. GitHub Apps follow the same rule: only the
permissions they use, installed only on the repositories they serve.

## Secrets and credentials

- **Storage**: secrets live only in GitHub environment secrets, limited to
  `main` (`release-please`, `release`) or, for Renovate, in the private
  runner's `renovate` environment; never in repository secrets, files,
  issues or logs. gitleaks and GitHub push protection refuse a commit that
  contains one.
- **Access**: only the jobs that need a secret run in its environment, and no
  job that installs or builds third-party code holds one. People: the
  maintainer alone.
- **Preference**: no long-lived secret when an alternative exists (OIDC,
  short-lived GitHub App tokens minted per run).
- **Rotation**: GitHub App private keys and API keys are rotated every
  12 months, and at once when a leak is suspected, a person with access
  leaves, or GitHub reports a compromise: generate the new key, update the
  environment secret, run the workflow, then delete the old key. The release
  App is shared by the account's releasing repositories: its new key goes into
  each one's environment before the old key is deleted.

## Decisions

The maintainer decides. Decisions that are hard to reverse (structure,
versioning, portability, testing, supply chain) are recorded as
[decision records](docs/adr) and superseded by a new record, never edited.
Proposals and questions are welcome in issues and
[Discussions](https://github.com/AdCodicem/skills/discussions).

## Continuity

If the maintainer becomes unavailable, the repository stays public and
MIT-licensed: anyone can fork it and keep it going.
