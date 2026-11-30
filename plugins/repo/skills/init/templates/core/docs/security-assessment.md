# Security assessment

The most likely and most damaging security problems for this project, and
what addresses each. Reviewed at each minor release and whenever a new kind of
component or external interface is added. Last review: {{date}}.

## What is at stake

{{What the software does with users' data, machines or accounts, and what an
attacker would gain by compromising it.}}

## Threats

| # | Threat | Likelihood, impact | Controls |
| --- | --- | --- | --- |
| 1 | A malicious change reaches `main` (compromised account) | Low, high | Rulesets (pull requests only, required checks, no force push or deletion); multi-factor authentication; CODEOWNERS on `.github/`{{; DCO sign-off}} |
| 2 | Supply chain: a compromised action, tool or dependency | Medium, high | Actions pinned by full SHA (enforced by policy), lock files, Renovate's three-day release age, least-privilege tokens, no secret where third-party code runs; zizmor and CodeQL on workflows |
| 3 | A tampered release | Low, high | Builds without credentials, digests checked before publishing, artifact attestations, approval in the `release` environment, immutable releases, trusted publishing |
| 4 | Leaked credentials | Low, high | Secrets only in environments limited to `main`; gitleaks; secret scanning with push protection |
| 5 | Workflow injection through pull request metadata | Low, high | No `pull_request_target`; untrusted values through `env:` only; zizmor |
| 6 | A vulnerability reported but left unfixed | Low, medium | Private vulnerability reporting, 14-day first answer, 90-day coordinated disclosure (SECURITY.md) |
| 7 | {{Threats specific to the software: input parsing, authentication, injection, deserialization, ...}} | {{...}} | {{Validation, tests, analyzers, design choices}} |

## Attack surface and critical paths

Every way untrusted input reaches code that runs with someone's privileges.

| Entry point | Input | Runs with | Critical path and protection |
| --- | --- | --- | --- |
| {{The software's own entry points: public API, CLI arguments, files it parses, network requests it serves or makes}} | {{What an attacker controls}} | {{Whose privileges}} | {{Validation, tests, analyzers that cover it}} |
| Pull requests (`ci.yml`, `lint.yml`, `codeql.yml`) | Untrusted code, titles, branch names | A read-only token, no secret | No `pull_request_target`; untrusted values through `env:` only; zizmor, CodeQL and dependency review; `gate` required before merge |
| Release (`release.yml`) | A dispatch on `main` | The release App and registries' OIDC, after approval | Builds in a credential-free job; digests checked; approval in `release`; attestations; immutable releases |
| Renovate | Package registries' metadata | The Renovate App | Three-day release age, required checks before its merges, dependency review |

## Residual risks

- {{What remains, for example: a solo maintainer reviews their own changes.}}
