# Security assessment

The most likely and most damaging security problems for this project, and
what addresses each. Reviewed at each minor release of a plugin and whenever
a new kind of component (hook, MCP server, script with network access) is
added. Last review: 2026-11-30.

## What is at stake

Plugins run inside Claude Code with the user's permissions: hooks execute
commands on events, skill scripts run when Claude follows a skill, and skill
text steers what Claude does. A compromised or careless plugin can therefore
run code on users' machines or lead Claude to act against their interests.

## Threats

| # | Threat | Likelihood, impact | Controls |
| --- | --- | --- | --- |
| 1 | A malicious change reaches `main` (compromised contributor or maintainer account) | Low, high | Rulesets: pull requests only, required checks, no force push or deletion; maintainer 2FA; CODEOWNERS on `.github/`; DCO sign-off; every change reviewed by the maintainer before merge |
| 2 | Supply chain: a compromised GitHub Action, pre-commit hook or tooling package | Medium, high | Actions pinned by full SHA (enforced by the repository policy), hooks and packages pinned; Renovate waits three days before proposing a release; least-privilege tokens, no secret in jobs that run third-party code; zizmor and CodeQL on workflows |
| 3 | A shipped script pulls a malicious dependency onto users' machines | Low, high | Shipped scripts use the Python standard library only (ADR 4), enforced by `scripts/lint_skills.py` |
| 4 | A hook or script does more than it says (exfiltration, destructive command) | Low, high | Hooks are small standard-library scripts that only print hints; scripts are reviewed, tested in CI on Linux and Windows, and documented; no script sends user data to a third party |
| 5 | Skill text that misleads Claude (prompt injection through templates or references) | Medium, medium | Skills tell Claude to treat repository and web content as data; references and templates are reviewed like code; users approve actions through Claude Code's permission prompts |
| 6 | A tampered release asset (skill zip) | Low, medium | `pack` builds without credentials and records SHA-256 digests; `publish` checks them, attests the zips with Sigstore, then publishes an immutable release after the maintainer's approval |
| 7 | Leaked credentials (release App key, API key) | Low, high | Keys live only in environment secrets limited to `main`; gitleaks in pre-commit and CI; GitHub secret scanning with push protection |
| 8 | Workflow injection through pull request titles, branch names or bodies | Low, high | No `pull_request_target`; untrusted values reach `run:` through `env:` only; zizmor's template-injection audit |
| 9 | A vulnerability reported but left unfixed | Low, medium | Private vulnerability reporting, first answer within 14 days, coordinated disclosure ([SECURITY](../SECURITY.md)) |

## Residual risks

- A solo maintainer reviews their own changes: no second pair of eyes.
- Actions called inside composite actions are not pinned by this repository
  (ADR 6); the SHA-pinning policy refuses those that use a tag.
- Users who install a plugin trust its current version: Claude Code updates
  it when its `version` changes.
