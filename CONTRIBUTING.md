# Contributing

Thank you for considering a contribution. This repository follows GitHub Flow:
`main` is always releasable, work happens on short-lived branches, and every
change lands through a pull request that is squash-merged.

Who maintains the project and how decisions are made: [GOVERNANCE](GOVERNANCE.md).
How the pieces fit together: [architecture](docs/architecture.md).

## Report a bug or ask for a feature

1. Search the [open issues](https://github.com/AdCodicem/skills/issues) first.
2. Open an issue with the **Bug report** or **Feature request** form:
   <https://github.com/AdCodicem/skills/issues/new/choose>. For a bug, give
   the plugin and its version (`/plugin`, or the plugin's `CHANGELOG.md`),
   where it happened (Claude Code, claude.ai, Claude API), what you asked,
   what you expected and what happened, and the smallest reproduction.
3. Questions go to [Discussions](https://github.com/AdCodicem/skills/discussions).

A security problem never goes in a public issue: follow [SECURITY](SECURITY.md).

## Set up

Python 3.11 (the version of the Claude API code execution container, pinned in
`.python-version`) and, to validate plugins, Claude Code.

```bash
git clone https://github.com/AdCodicem/skills.git
cd skills
python -m venv .venv               # then activate it
pip install -r requirements-dev.txt
pre-commit install                 # or: prek install
```

## Build and test

```bash
python scripts/check.py            # the main CI checks
pre-commit run --all-files         # the hooks CI also runs
python scripts/lint_skills.py      # repository conventions only
python -m pytest -q                # tests
claude --plugin-dir plugins/<plugin>   # try a plugin without installing it
```

With Claude Code, `/validate` runs the checks and fixes what fails, and
`/run-evals` runs the evals.

## Add a plugin or a skill

With Claude Code, `/new-plugin` and `/new-skill` follow these steps for you.
The rules are in [docs/conventions.md](docs/conventions.md).

1. Choose the plugin. Plugins are thematic: add a skill to an existing one
   when it fits, and create a plugin only for a new domain:

   ```bash
   python scripts/new_plugin.py <plugin> --description "<sentence>" --category development --tag <tag>
   ```

   It creates `plugins/<plugin>/` and registers it in `marketplace.json` and
   `release-please-config.json`.
2. Create the skill. The description says what the skill does and when to use
   it, with the words users type:

   ```bash
   python scripts/new_skill.py <plugin> <skill> --description "<description>" --surfaces claude-code,claude-ai
   ```

3. Replace every `TODO` in the generated `SKILL.md` and `README.md`. Scripts go
   in the skill's `scripts/`, with the Python standard library only, and their
   tests in the plugin's `tests/`. For agents, hooks and MCP servers, copy from
   `examples/hello-world/`.
4. Add one eval case that must trigger the skill and one that must not
   ([testing](docs/testing.md#evals)).
5. Add the skill to the components table of the plugin's README, and to the
   plugins table of the [main README](README.md).
6. Run the checks above, then try it: `claude --plugin-dir plugins/<plugin>`.

## Pull request titles: Conventional Commits

Pull requests are squash-merged, and the title becomes the commit on `main`.
release-please computes each plugin's version and changelog from those
commits, so the title must follow
[Conventional Commits](https://www.conventionalcommits.org/), scoped with the
plugin name when the change touches one plugin:

```text
<type>(<plugin>): <description>
```

| Type | Use for | Releases the plugin |
| --- | --- | --- |
| `feat` | a new skill, agent, hook or capability | a minor version |
| `fix` | a bug fix | a patch |
| `perf` | a performance improvement | a patch |
| `docs` | documentation | a patch when it changes the plugin's files |
| `refactor`, `test`, `build`, `ci`, `chore` | everything else | nothing |

A breaking change adds `!` after the type (`feat(dotnet)!: rename the skill`)
or a `BREAKING CHANGE:` footer: a minor version while the plugin is 0.x, a
major one afterwards. CI checks every pull request title. Never edit a
`version` by hand: release-please owns it ([docs/releasing.md](docs/releasing.md)).

## Sign off your commits (DCO)

Every commit must certify the [Developer Certificate of Origin](https://developercertificate.org):
that you wrote it, or otherwise have the right to submit it under the
project's license. Sign off with `-s`, which adds a `Signed-off-by` line with
your name and email:

```bash
git commit -s -m "fix(dotnet): handle an empty solution"
```

The `DCO` check fails a pull request with an unsigned commit. To sign off
the commits of a branch already pushed:

```bash
git rebase --signoff origin/main
git push --force-with-lease
```

Commits made by the project's GitHub Apps (Renovate, release-please) are
exempt; merges made in GitHub's interface are signed off by GitHub.

## Pull requests

1. Branch from `main`.
2. Keep each pull request to one logical change.
3. Add or update tests and eval cases for every behavior change.
4. Run `python scripts/check.py` and `pre-commit run --all-files` before
   pushing. CI runs the same checks, and adds actionlint, zizmor, CodeQL, the
   dependency review and the sign-off check.
5. Fill in the pull request template.

## Code style

`.editorconfig`, ruff (configured in `pyproject.toml`) and markdownlint
(`.markdownlint-cli2.jsonc`) define the style. Everything is written in
American English.
