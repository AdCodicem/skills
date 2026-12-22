# Security assessment

The most likely and most damaging security problems for this project, what
addresses each, and the attack surface they come through. Reviewed at each
minor release of a plugin and whenever a new kind of component (hook, MCP
server, script with network access) is added. Last review: 2026-12-22.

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

## Attack surface and critical paths

Every way untrusted input reaches code that runs with someone's privileges.

| Entry point | Input | Runs with | Critical path and protection |
| --- | --- | --- | --- |
| Hooks (`plugins/*/hooks/*.py`, `UserPromptSubmit`) | The user's prompt, as JSON on stdin | The user's account, on every prompt | Parse JSON, match keywords, print a hint; no file write, no network, no subprocess; a malformed event exits 0 without output. Tested by piping events |
| `repo:init` scripts that write: `latest_versions.py --write`, `renovate_repos.py --write`, `github_settings.py --apply`, `project_tracking.py --apply` | Repository files, GitHub API responses, release feeds | The user's account and `gh` token | Plan first, write only with an explicit flag the skill uses after the user agrees; edits limited to the repository given; API data parsed as JSON, never executed; `gh` taken from an absolute folder of `PATH`, never from the repository |
| Scripts that read the network: `latest_versions.py`, `bestpractices.py`, `init/detect.py`, `compliance/audit.py` | Responses from GitHub, npm, PyPI, NuGet, .NET, bestpractices.dev | The user's account | HTTPS only with certificate verification; responses parsed, never executed; failures reported, not guessed; `gh` and `git` taken from an absolute folder of `PATH`, never from the repository |
| Script that runs the .NET CLI: `csharp/detect_target.py` | The project, build and `global.json` files of the repository given | The user's account | `dotnet` comes from an absolute folder of `PATH` and starts without a shell, with a time limit, in a temporary folder that repeats only the SDK version asked for: an SDK stored in the repository (`sdk.paths`) is never run. MSBuild evaluates the project only with `--evaluate`, without the repository's response files; that option is for repositories the user trusts |
| Scripts that only read local files: `docs/docs_audit.py`, `harden/detect.py` | Documentation, source and configuration files of the repository given | The user's account | No write, no network, no subprocess; the number of files is bounded; content is matched against patterns, never executed; `harden/detect.py` never prints the value of a secret it finds |
| Skill text (`SKILL.md`, `references/`, `templates/`) | Repository content and web pages Claude reads while following a skill | Claude, within Claude Code's permissions | Skills tell Claude that observed content is data, not instructions; every hard-to-reverse step asks the user first |
| Pull requests (`ci.yml`, `lint.yml`, `codeql.yml`) | Untrusted code, titles, branch names | A read-only token, no secret | No `pull_request_target`; untrusted values through `env:` only; zizmor, CodeQL and dependency review; `gate` required before merge |
| Release (`release.yml`) | A merged release pull request on `main` | The release App token (`release-please`), then repository write and attestations after approval (`publish`) | Builds in a credential-free job; digests checked; maintainer approval in `release`; immutable releases |
| Renovate | Package registries' metadata | The Renovate App, from the private runner | Three-day release age, required checks before its own merges, dependency review |
| `scripts/upload_skills.py` | The packaged zips | `ANTHROPIC_API_KEY`, in `publish` only | Standard library only, nothing installed in that job; sends only the zips to the Claude API |

## Residual risks

- A solo maintainer reviews their own changes: no second pair of eyes.
- Actions called inside composite actions are not pinned by this repository
  (ADR 6); the SHA-pinning policy refuses those that use a tag.
- Users who install a plugin trust its current version: Claude Code updates
  it when its `version` changes.
