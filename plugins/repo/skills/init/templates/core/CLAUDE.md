# CLAUDE.md

Guidance for Claude Code in this repository. One rule per bullet: the fact or
the instruction, then why in one clause, with exact names.

## What this is

{{One paragraph: what the project does, for whom, and what it deliberately does
not do.}}

## Commands

```bash
{{build, test, format and lint commands, exactly as CI runs them}}
```

## Rules

- Pull request titles are Conventional Commits, because the squash commit
  decides the next version (`feat` a minor, `fix` and `perf` a patch,
  `build(pack)` and `docs(readme)` a patch, the rest nothing).
- Never bump a version or edit `CHANGELOG.md` by hand: semantic-release owns
  both.
- Merging publishes nothing; a release is a dispatch of `release.yml` approved
  in the `release` environment.
- Workflows pin actions by full SHA and are locked in
  `.github/workflows/actions.lock`: after changing a `uses:`, run
  `gh actions-lock --no-narrow`, since without the flag it rewrites the SHA
  pins into tags.
- `pre-commit install` once per clone (a cloud session's
  `.claude/hooks/session-start.sh` does it): a commit then runs the hooks
  `lint.yml` runs, actionlint and zizmor included.
- Everything is written in American English.
- {{Project rules: invariants, conventions, things not to relitigate.}}

## OpenSSF claims: keep them true

{{Keep this section when the project claims the OpenSSF Best Practices badge
(references/bestpractices.md); name the levels and the project ID.}}
Every change that touches what a claim rests on updates its evidence in the
same pull request:

- A GitHub App, collaborator, environment, secret or permission added,
  changed or removed: `GOVERNANCE.md` (access table, rotation).
- A new entry point, network call, workflow trigger or release step:
  `docs/security-assessment.md` (attack surface, threats, review date) and
  `ARCHITECTURE.md` (actors, interfaces).
- A new dependency type, registry or license: `ARCHITECTURE.md`
  (dependencies) and `.github/dependency-review-config.yml`.
- A change to releases, support or verification: `SECURITY.md`.
- Never remove or weaken `gate`, `dco`, `dependency-review`, the code
  scanning check, attestations, the release approval, the rulesets or the
  private reporting channel without the maintainer's decision, recorded in an
  ADR.
- To check for drift, run `/repo:compliance`.

## Layout

{{Where things live, and where the nested CLAUDE.md files are.}}

## Known traps

- {{Traps a newcomer would fall into, each with the reason.}}
