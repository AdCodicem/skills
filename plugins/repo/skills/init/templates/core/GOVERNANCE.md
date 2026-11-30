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
| Release GitHub App (changelog commit, tags, draft releases) | Installed on this repository, owned by @{{codeowner}} |
| Renovate GitHub App (dependency updates) | Installed on this repository; its key lives in the `{{owner}}/renovate` runner |
| Private vulnerability reports and security advisories | @{{codeowner}} |
| {{Other secrets or environments: cloud accounts, Cloudflare token, ...}} | {{Who}} |

No other person has write access. Access is reviewed when this page changes.

## Decisions

The maintainer decides. Decisions that are hard to reverse are recorded as
[decision records](docs/adr) and superseded by a new record, never edited.
Proposals and questions are welcome in issues and Discussions.

## Continuity

{{How the project survives the maintainer's absence: a second admin, or the
license that lets anyone fork it.}}
