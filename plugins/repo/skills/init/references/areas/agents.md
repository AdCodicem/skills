# Agent instructions

A `CLAUDE.md` at the root tells Claude Code (and anyone reading it) the rules
of the repository that the code does not say on its own. Template:
`templates/core/CLAUDE.md`. A session hook gives cloud sessions the
pre-commit hooks a clone would have ([Cloud sessions](#cloud-sessions)).

## Content

- What the project is, and what it deliberately is not.
- The commands, exactly as CI runs them.
- The rules that every change needs, one per bullet: the fact or the
  instruction, then why in one clause, with exact names (files, jobs,
  settings). The template starts with the rules this standard implies:
  Conventional Commit titles, semantic-release owns versions and the
  changelog, merging publishes nothing, workflows are locked.
- Where things live, and the known traps.

Keep it short: it is loaded into every session. A rule that only concerns one
package or folder goes into a `CLAUDE.md` next to that code (complete tier),
which Claude Code loads when it reads a file under that folder
([memory docs](https://code.claude.com/docs/en/memory)). Where a document
already explains something, keep a one-line rule and point to the document.

`AGENTS.md`, read by other agents, is not created: Claude Code reads it only
when no `CLAUDE.md` exists. Add it only if the user asks, and then make
`CLAUDE.md` import it (`@AGENTS.md`) so there is one source.

## Cloud sessions

A cloud session of Claude Code (claude.ai/code) clones the repository fresh,
so `pre-commit install` was never run there: its commits would skip every hook
and fail only in CI. Templates: `templates/core/dot-claude/settings.json` (a
`SessionStart` hook) and `templates/core/dot-claude/hooks/session-start.sh`
(executable: `chmod +x`, `git add --chmod=+x` on Windows). When the repository
already has a `.claude/settings.json`, merge the hook into it.

- The script exits at once outside a cloud session
  (`CLAUDE_CODE_REMOTE` is not `true`), so a workstation keeps running
  `pre-commit install` itself.
- It installs the pre-commit version `lint.yml` pins (`PRE_COMMIT_VERSION`)
  in a virtual environment of its own, since the system Python may refuse
  packages installed outside one, reinstalls it only when that version
  changes, and runs `pre-commit install`. The hooks' own environments are
  built by the first commit.
- It exports `ZIZMOR_OFFLINE=true` through `CLAUDE_ENV_FILE`: the session's
  GitHub token reaches only the repositories of the session, so zizmor's
  online audits, which read the actions' repositories, would fail every
  commit. `lint.yml` runs them in CI, with the workflow token.
- A repository's hooks load only when the session opens on that repository.
  A session that opens on a parent folder holding several clones (a project
  with several repositories) loads none of them: there, the cloud
  environment's setup script runs each clone's hook, and the environment sets
  `ZIZMOR_OFFLINE=true` itself:

  ```bash
  for d in */; do
    if [ -x "$d.claude/hooks/session-start.sh" ]; then
      (cd "$d" && CLAUDE_CODE_REMOTE=true CLAUDE_PROJECT_DIR="$PWD" .claude/hooks/session-start.sh) \
        || echo "pre-commit hook not installed in $d"
    fi
  done
  ```

  The environment is a setting of the user's account, not a file: give them
  the lines, or set them with the user's agreement where the session can
  edit its environment.

## Audit checklist

- `CLAUDE.md` exists, its commands work, and it contradicts no other document.
- No rule in it that the tooling already enforces silently and no one needs to
  know.
- `.claude/hooks/session-start.sh` exists, is executable, and reads the
  `PRE_COMMIT_VERSION` of `lint.yml`.
