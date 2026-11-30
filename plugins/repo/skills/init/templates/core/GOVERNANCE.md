# Governance

{{One sentence: who runs the project (a single maintainer, a team, a company)
and that this page says who can change what and how decisions are made.}}

## Members and roles

| Member | Role | Responsibilities |
| --- | --- | --- |
| [@{{codeowner}}](https://github.com/{{codeowner}}) | Maintainer, repository admin | Reviews and merges pull requests, approves releases, triages issues and vulnerability reports, owns the repository settings and the GitHub Apps |
| Contributors | Anyone opening an issue, a discussion or a pull request | Follow [CONTRIBUTING](CONTRIBUTING.md){{, sign off their commits (DCO): keep when the DCO module is on}} |

## Access to sensitive resources

| Resource | Who has access |
| --- | --- |
| Repository administration, rulesets, settings | @{{codeowner}} (multi-factor authentication required) |
| `release` environment (publishing approval, registry trusted publishing) | @{{codeowner}}, the required reviewer |
| Release GitHub App, ID {{release-app-id}} (changelog commit, tags, draft releases) | Installed on this repository, owned by @{{codeowner}} |
| Renovate GitHub App, ID {{renovate-app-id}} (dependency updates) | Installed on this repository; its key lives in the `{{owner}}/renovate` runner |
| Private vulnerability reports and security advisories | @{{codeowner}} |
| {{Other secrets or environments: cloud accounts, Cloudflare token, ...}} | {{Who}} |

No other person has write access. Access is reviewed when this page changes.

## Granting access

Before anyone receives write access, admin rights, a reviewer role on an
environment, or access to a secret, the maintainer reviews them: a history of
accepted contributions, an account with multi-factor authentication, and a
stated need. Access is granted at the lowest role that meets that need,
recorded in the table above in the same pull request, and removed when it is
no longer used. GitHub Apps follow the same rule: only the permissions they
use, installed only on the repositories they serve.

## Secrets and credentials

- **Storage**: secrets live only in GitHub environment secrets limited to
  `main`; never in repository secrets, files, issues or logs. gitleaks and
  push protection refuse a commit that contains one.
- **Access**: only the jobs that need a secret run in its environment, and no
  job that installs or builds third-party code holds one.
- **Preference**: no long-lived secret when an alternative exists (OIDC,
  trusted publishing, short-lived GitHub App tokens minted per run).
- **Rotation**: GitHub App private keys and API tokens are rotated every
  12 months, and at once when a leak is suspected or a person with access
  leaves: create the new key, update the environment secret, run the
  workflow, then delete the old key.

## Decisions

The maintainer decides. Decisions that are hard to reverse are recorded as
[decision records](docs/adr) and superseded by a new record, never edited.
Proposals and questions are welcome in issues and Discussions.

## Continuity

{{How the project survives the maintainer's absence: a second admin, or the
license that lets anyone fork it.}}
