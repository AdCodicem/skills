# Architecture

What the repository ships, who acts on it, and through which interfaces.
The reasons behind the shape are in the [decision records](adr).

## What ships

| Asset | Where users get it | Contains |
| --- | --- | --- |
| The `adcodicem` marketplace | `/plugin marketplace add AdCodicem/skills` (Claude Code reads the Git repository over HTTPS) | `.claude-plugin/marketplace.json` and each plugin folder under `plugins/` |
| Plugins (`azure`, `dotnet`, `repo`, `security`) | `/plugin install <plugin>@adcodicem` | Skills (`SKILL.md`, `references/`, `scripts/`, `templates/`), subagents (`agents/`), hooks (`hooks/hooks.json` and their Python scripts) |
| Skill zips | GitHub releases (`<plugin>-v<version>`), uploaded by hand to claude.ai | One portable skill each, with its license and a Sigstore build provenance attestation |
| API skills | Uploaded to the Claude API (`/v1/skills`) by the release workflow, when `ANTHROPIC_API_KEY` is set | The same files as the zips |

## Actors and actions

| Actor | Actions |
| --- | --- |
| User of a plugin | Installs it in Claude Code; Claude Code then loads its skills on demand, runs its hooks on events (both current hooks run a standard-library Python script on `UserPromptSubmit` that only prints a hint) and runs its skill scripts when a skill tells Claude to |
| User on claude.ai or the API | Uploads or calls a packaged skill; its scripts run in Anthropic's sandbox |
| Contributor | Opens issues, discussions and pull requests with signed-off commits |
| Maintainer ([GOVERNANCE](../GOVERNANCE.md)) | Merges pull requests, approves releases in the `release` environment, manages settings and the GitHub Apps |
| GitHub Actions: `ci.yml`, `lint.yml`, `codeql.yml` | Validate, lint, test, package and scan every pull request with a read-only token and no secret; `gate` aggregates the result |
| GitHub Actions: `release.yml` | On `main`: release-please opens release pull requests and, once one is merged, tags and drafts the release (release App token); `pack` builds the zips without any credential; `publish`, after the maintainer's approval, checks digests, attests, publishes and uploads API skills |
| GitHub Actions: `scorecards.yml`, `stale.yml` | Publish the OpenSSF Scorecard; close inactive issues |
| Renovate App, run from the private [`AdCodicem/renovate`](https://github.com/AdCodicem/renovate) runner | Opens dependency updates, merges non-major ones once the checks pass |
| Release App | Opens release pull requests, creates tags and draft releases |

## External interfaces of the released assets

- **Claude Code plugin interface**: `plugin.json`, `SKILL.md` frontmatter,
  `agents/*.md`, `hooks/hooks.json`, as documented by Claude Code and
  checked by `claude plugin validate --strict`; each plugin's README lists
  its skills, agents and hooks and how to invoke them.
- **Skill scripts**: command-line programs (`python3 scripts/<name>.py
  --help`), documented in their skill. Some call `gh` (GitHub's CLI, with the
  user's own authentication) or public HTTPS endpoints to read release data,
  `detect_target.py` runs the .NET CLI, others only read the repository's files;
  none sends user data elsewhere.
- **Claude API skills endpoint** (`/v1/skills`): written to only by
  `scripts/upload_skills.py` in the release workflow.

## Related repositories

| Repository | Role |
| --- | --- |
| [`AdCodicem/renovate-config`](https://github.com/AdCodicem/renovate-config) | Shared Renovate preset this repository's `renovate.json` extends |
| [`AdCodicem/renovate`](https://github.com/AdCodicem/renovate) (private) | Runs Renovate for the account's repositories |

## Dependencies

- **Shipped code** (skill and hook scripts) uses the Python 3.11 standard
  library only ([ADR 4](adr/0004-portable-skills.md)), so plugins pull no
  third-party package onto users' machines.
- **Repository tooling** pins its packages in `requirements-dev.txt`;
  pre-commit hooks pin their revisions in `.pre-commit-config.yaml`; GitHub
  Actions are pinned by full commit SHA.
- **Selection**: a new dependency must be maintained, widely used and
  license-compatible, and is added in a pull request like any change.
- **Tracking**: Renovate (preset `AdCodicem/renovate-config`) proposes every
  update after a three-day release age, grouped by ecosystem, and merges
  non-major ones once the checks pass; Dependabot alerts report known
  vulnerabilities ([ADR 6](adr/0006-renovate-and-approved-publishing.md)).
