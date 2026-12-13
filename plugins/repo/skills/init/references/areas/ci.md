# CI

One workflow, `ci.yml`, runs every job on every pull request and on every push
to `main` (on a private repository, pull requests only: see
[Private repositories](#private-repositories-the-minutes-pool)), and ends with
a **`gate`** job that fails unless every other job succeeded. The ruleset on `main` requires `gate` and nothing else, so adding a
job never means editing the ruleset, and renaming one never leaves pull
requests waiting for a check that no longer reports.

Templates: `templates/core/dot-github/workflows/ci.yml` (skeleton and gate),
`templates/core/dot-github/workflows/lint.yml` (the workflow lockfile and the
pre-commit hooks; `templates/core/lint-private.yml` in its place on a private
repository with a minutes pool), `templates/core/dot-github/workflows/pr-title.yml`
(the pull request title), one `ci-jobs.yml` fragment per module.

## Composing `ci.yml`

1. Copy the skeleton. It triggers on `pull_request` and `push` to `main`, on
   `workflow_dispatch`, and on `workflow_call`, so `release.yml` and
   `preview.yml` run the very same jobs before publishing anything.
2. For each module present, paste the jobs of its `ci-jobs.yml` fragment under
   `jobs:`, above `gate`. Job ids are prefixed with the module (`dotnet-build`,
   `node-test`, `python-lint`, `bicep-validate`), so fragments never collide.
3. List every job id in `gate.needs`. A job that must block a merge goes into
   `needs`, never into the ruleset.
4. Run every job on every pull request: no `paths` filters. Skipping saves
   little, and a skipped job that should have run is a silent hole (the gate
   accepts only `success`).

A fragment's jobs follow these rules, which the skeleton's own jobs show:

- `permissions: contents: read` at job level (the workflow sets
  `permissions: {}`), plus exactly what the job needs (`id-token: write` for a
  tokenless Codecov upload, for example).
- `timeout-minutes` on every job, sized to twice its usual duration.
- `actions/checkout` with `persist-credentials: false`.
- The toolchain comes from the repository's pin (`global-json-file`,
  `node-version-file`, `python-version-file`), never a version written in the
  workflow.
- Caches keyed on the lock file (`cache: pnpm`, `cache: true` with uv,
  `cache: nuget` with `packages.lock.json` when it exists), in CI jobs only:
  the `pack` and `publish` jobs of `release.yml` and `preview.yml` never
  restore a cache, so a poisoned cache cannot reach a release.
- No secret: pull requests from forks run the same jobs with a read-only token.
- Coverage, when the profile and tier ask for it, goes to Codecov with
  `use_oidc: true` (no stored token) and to the job summary.

## Private repositories: the minutes pool

A private repository draws its jobs from the account's monthly pool (GitHub
Free: 12 USD, about 2,000 minutes on `ubuntu-latest`,
[github-plans](../github-plans.md)), and each job is billed by the started
minute: a check of ten seconds costs a whole minute. On one Free account in
December 2026, half the billed minutes were that rounding, the pool ran out in
under two weeks, and from then on every job of every private repository was
refused, deployments included, until the user set a budget. Public
repositories run for free and keep the rules above.

On a private repository of a plan with a pool (Free, Pro, Team), unless the
user decides otherwise:

- `ci.yml` and `lint.yml` run on `pull_request` (`ci.yml` also on
  `workflow_dispatch` and `workflow_call`), never on a push to `main`: the
  squash of a green pull request would be checked again for nothing, and
  `release.yml` or `deploy.yml` run `ci.yml` before publishing. Say what it
  costs: nothing checks `main` after a merge, so a pull request that was green
  against an older `main` can break it, which the next pull request shows.
- A cache saved by a pull request serves only that pull request; every pull
  request can restore `main`'s. So what is slow to build and changes rarely
  is built on `main`: `lint.yml` also runs on a push to `main` that changes
  `.pre-commit-config.yaml` or `lint.yml`, and saves the hooks under a key
  that names the runner image (`pre-commit-ubuntu-slim-<hash>`): hooks built
  on another image would be restored, found broken and rebuilt on every run,
  without ever being saved again. pre-commit runs from the runner's Python
  (`pipx run`), not `actions/setup-python`, which downloads one on
  `ubuntu-slim`.
- Few jobs: the checks of one toolchain share a job after one install step,
  each check `if: ${{ !cancelled() && steps.install.outcome == 'success' }}`
  so that every check still reports; `gate` needs every job. `lint.yml` is
  `templates/core/lint-private.yml`: `workflows` and `pre-commit` become one
  `lint` job, each step `if: ${{ !cancelled() }}`; `pr-title.yml` stays as it
  is. A ruleset, where the plan has one, requires `lint` instead of the two
  (`scripts/github_settings.py --check gate --check pr-title --check lint`).
- `runs-on: ubuntu-slim` for every job that needs neither Docker, nor more
  than one CPU, nor more than 15 minutes: one vCPU and 5 GB in an unprivileged
  container, a third of the price of `ubuntu-latest`, with git, jq, curl,
  Python, Node.js, `gh` and the Azure CLI preinstalled. Builds and tests of an
  application, and anything using Testcontainers, stay on `ubuntu-latest`.
  actionlint knows the label from 1.7.12. Measure before moving a job, and
  measure its run without a cache too: a pull request's first run starts from
  nothing, and so does every run after a lock file change, Renovate's
  included. On one vCPU a Node.js workspace's install, format, lint, type
  check and tests took 188 seconds with its caches (82 on `ubuntu-latest`),
  but 823 without them: fourteen billed minutes, a minute short of the limit
  that kills the job. A job whose run without a cache comes near 15 minutes
  stays on `ubuntu-latest`.
- Scheduled workflows run no more often than their purpose needs (stale issues
  weekly).
- Renovate opens and updates the repository's pull requests once a week, each
  one otherwise running the whole CI again on every rebase: a first package
  rule in its `renovate.json`, `{"description": "<why>", "matchPackageNames":
  ["*"], "schedule": ["before 6am on monday"]}`. Security fixes ignore the
  schedule ([dependencies](dependencies.md)).
- The rule is written in the repository's `CLAUDE.md` (and in an ADR where the
  repository keeps them), so that an agent does not add a job on `push` or on
  `ubuntu-latest` by habit.
- Tell the user to set an Actions budget of a few dollars (Settings, Billing,
  Budgets), so that a busy month does not stop deployments.

The Renovate runner of the account runs Renovate over every repository and
draws on the same pool when it is private: see
[renovate](../renovate.md#2-the-runner-ownerrenovate) for running it public.

## Workflow security

Applied to every workflow the skill writes, and checked in audit mode:

- **Top-level `permissions: {}`** and per-job grants. The repository's default
  workflow token is read-only (`scripts/github_settings.py` sets it).
- **Actions pinned by full commit SHA** with the version in a comment
  (`uses: actions/checkout@<sha> # v7.0.1`). `scripts/latest_versions.py
  --write` writes these pins; the repository policy "require actions to be
  pinned to a full-length commit SHA" enforces them.
- **No composite action that calls another action by tag**: the pinning
  policy checks the actions a composite action uses too, and refuses the run
  (`pre-commit/action` calls `actions/cache@v4`, so `lint.yml` runs
  pre-commit itself, with its own pinned cache step). Check a new action's
  `action.yml` before adopting it.
- **Workflow lockfile** `.github/workflows/actions.lock`, which also locks the
  actions that composite actions call (generally available since 2026-10-28;
  GitHub's documentation now recommends it over SHA pinning alone). The skill
  keeps both: SHA pins stay readable by Scorecard and by people, the lockfile
  covers what pins cannot. Generate it with the `gh actions-lock` extension
  (see "Lockfile" below). Renovate updates the pin and regenerates the
  lockfile in the same pull request (experimental); `gh actions-lock --verify`
  refuses a stale one.
- **No `pull_request_target`**: GitHub blocks it by default in public
  repositories from 2026-12-02, and it is the root of most workflow takeovers.
  Bot pull requests are handled on `pull_request` with explicit permissions.
- **No untrusted input in `run:`**: pass `${{ github.event.* }}` values through
  `env:` and quote them.
- **`concurrency`**: one run per pull request, cancelled when a new push
  arrives; runs on `main` are never cancelled.
- actionlint and zizmor are pre-commit hooks, so a commit checks the
  workflows as CI does; `lint.yml` runs them, with the lockfile check, on every
  pull request (see below).

## `lint.yml` and `pr-title.yml`

Two more workflows, kept apart from `ci.yml`. `pr-title.yml` alone runs on a
title edit (`types: [opened, edited, synchronize, reopened]`): editing a pull
request's title or description reruns that one job, on `ubuntu-slim`, and no
build or hook.

| Workflow | Job | Checks |
| --- | --- | --- |
| `pr-title.yml` | `pr-title` | The title is a Conventional Commit with an allowed type (it becomes the squash commit) |
| `lint.yml` | `workflows` | `gh actions-lock --verify`, and zizmor's hook with the workflow token, which its online audits need (known-vulnerable actions, impostor commits, a pin whose comment names another version) |
| `lint.yml` | `pre-commit` | Every other hook of `.pre-commit-config.yaml` over every file (`SKIP: zizmor`), actionlint included |

On a private repository with a minutes pool, `lint.yml`'s two jobs are one,
`lint` (`templates/core/lint-private.yml`, see
[Private repositories](#private-repositories-the-minutes-pool)).

actionlint and zizmor are hooks of `.pre-commit-config.yaml`
(`rhysd/actionlint`, `zizmorcore/zizmor-pre-commit`), not steps of their own:
a commit runs the same versions CI runs, Renovate updates them with the other
hooks (`:enablePreCommit`), and `lint.yml` downloads nothing itself. zizmor
runs its online audits when it finds a token (`GH_TOKEN`); where that token
reaches only some repositories, as in a cloud session of Claude Code, they fail
the commit, and `ZIZMOR_OFFLINE=true` turns them off there
([agents](agents.md#cloud-sessions)).

The `main` ruleset requires `gate`, `pr-title`, `workflows`, `pre-commit` and
`CodeQL` where `codeql.yml` runs (not strict); `main-human-gates` requires the
same checks, strict ([branching-and-commits](branching-and-commits.md)).
These names are the contract: renaming a job means updating both rulesets.

`templates/core/dot-github/zizmor.yml` disables one audit, `self-repository`:
zizmor recommends GitHub's `$/` syntax for same-repository workflows and
actions ([changelog](https://github.blog/changelog/2026-07-30-reference-same-repository-actions-with-self-repository-syntax/)),
but actionlint 1.7.12 rejects it. When actionlint accepts it, switch
`uses: ./.github/workflows/ci.yml` to `uses: $/.github/workflows/ci.yml` and
delete the exception. Any other zizmor finding is fixed, never silenced
without a written reason in that file.

## Lockfile

Install the extension once (it needs an authenticated `gh`), then run it from
the repository root after every workflow change and commit the lockfile with
the workflows:

```bash
gh extension install github/gh-actions-lock
gh actions-lock --no-narrow   # onboard every workflow, or refresh after a `uses:` change
gh actions-lock --verify      # what CI runs: fails when the lockfile is stale, writes nothing
```

- Always `--no-narrow`: without it, the extension rewrites the full-SHA pins
  of the workflows into tags, which the pinning policy, zizmor and Semgrep
  refuse.

- Adoption is recorded in the lockfile itself (its `workflows` section), not
  in the workflow files; every action an onboarded workflow uses must have an
  entry. Never edit the file by hand, with one exception: where the
  extension cannot run (a cloud session whose token reaches only this
  repository), moving an existing entry from one workflow to another is done
  by hand, keys sorted, and `--verify` checks it in CI.
- Reusable workflows (`jobs.<id>.uses`) are not covered by the lockfile: pin
  them by full SHA.
- `--relock` advances refs that moved (a branch, a partial tag such as `v3`);
  `--accept-moved` accepts rewritten history and is never used in automation.
- In review, a changed `commit` deserves a look, a changed `owner_id` or
  `repo_id` is a red flag. CODEOWNERS covers `.github/workflows/actions.lock`.
- The "Require lockfile" policy (repository, organization or enterprise
  policies) blocks the runs of workflows that are not onboarded. Turn it on only
  once every workflow is onboarded.

When the extension is not available (no `gh`, claude.ai), say that the
lockfile is still to generate and list it in the manual steps.

Sources: [workflow dependency lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles),
[lock workflow dependencies](https://docs.github.com/en/actions/how-tos/secure-your-work/lock-workflow-dependencies),
[github/gh-actions-lock](https://github.com/github/gh-actions-lock),
[secure use reference](https://docs.github.com/en/actions/reference/security/secure-use).

## Audit checklist

- A single required check aggregates every job; no `paths` filter on required
  jobs.
- `permissions: {}` at the top of every workflow; no `write-all`.
- Every `uses:` is a full SHA with a version comment; the lockfile exists and
  is current.
- No `pull_request_target`, no `workflow_run` running pull request code.
- `persist-credentials: false` on every checkout that does not push.
- No secret used in a job that runs on pull requests from forks.
- Toolchains read from the repository's pin files.
- actionlint and zizmor are pre-commit hooks; `pr-title` is alone in
  `pr-title.yml`, the only workflow with the `edited` type.
- On a private repository with a minutes pool: no `push` trigger on `ci.yml`
  or `lint.yml` (but the one that saves `main`'s pre-commit cache), one job per
  toolchain, `ubuntu-slim` wherever Docker, a second CPU and 15 minutes are not
  needed, Renovate on a weekly schedule.
