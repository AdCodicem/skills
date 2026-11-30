# Mutation testing with Stryker.NET

Stryker.NET (`dotnet-stryker`, Apache-2.0) changes the production code (flips
a condition, removes a call, changes a constant) and runs the tests: a mutant
that survives is behavior no test checks. The mutation score of the weekly
full run is the gate, not line coverage.

## Install

As a local tool, so the version is pinned in `.config/dotnet-tools.json` and
updated by Renovate:

```bash
dotnet new tool-manifest      # only if .config/dotnet-tools.json does not exist
dotnet tool install dotnet-stryker
dotnet tool restore           # on CI and fresh clones
```

Stryker.NET 5.x runs on the .NET 10 runtime.

## Configuration

`stryker-config.json` in each unit test project folder (where `dotnet stryker`
runs), one per production project under test. The root key must be
`stryker-config`.

```json
{
  "stryker-config": {
    "project": "Shop.Ordering.csproj",
    "test-runner": "mtp",
    "coverage-analysis": "perTest",
    "mutation-level": "Standard",
    "reporters": ["html", "progress", "json"],
    "thresholds": { "high": 80, "low": 60, "break": 60 },
    "since": { "enabled": false, "target": "main" }
  }
}
```

- `project`: the production project's file name (not a path) when the test
  project references several.
- `thresholds.break`: the exit code turns non-zero below it. It must be lower
  than or equal to `low`. It applies to the weekly full run on `main` only;
  pull request runs override it with `--break-at 0`. By tier:

  | Tier | high | low | break |
  | --- | --- | --- | --- |
  | minimal | 80 | 60 | 0 (report only) |
  | standard | 80 | 60 | 60 |
  | complete | 85 | 70 | 70 |

- `mutate`: exclude generated code and composition roots
  (`"!**/Migrations/**"`, `"!**/Program.cs"`) rather than lowering the
  threshold.
- Do not mutate test projects; integration tests are too slow to run per mutant
  (run Stryker from the unit test projects only).

## Test runner: MTP is in preview

xUnit v3 projects run on Microsoft.Testing.Platform, so the config above sets
`"test-runner": "mtp"`. Stryker.NET documents the MTP runner as **preview**
(the default is still `vstest`). If the initial test run fails, reports zero
tests, or times out where `dotnet test` passes:

1. Make the test project VSTest-capable as well: add the
   `Microsoft.NET.Test.Sdk` and `xunit.runner.visualstudio` packages (4.x
   supports xUnit v3). Run `dotnet test` once afterwards to check the normal MTP
   run still works.
2. Set `"test-runner": "vstest"` (or pass `--test-runner vstest`).
3. Note it in the config with the Stryker version, and retry `mtp` on the next
   Stryker release: remove the two packages once it works.

## Running

```bash
dotnet stryker                                # full run, uses stryker-config.json
dotnet stryker --since:main                   # only mutants in files changed since main
dotnet stryker --since:main --break-at 0      # same, never fails the build
dotnet stryker --reporter html --open-report  # local, opens the report
```

`--since` needs the git history of the target branch: on CI, check out with
the full history and compare with the remote branch (`--since:origin/main`).
`--with-baseline` (incremental from a stored previous report) is the
alternative; it cannot be combined with `--since`.

## CI

CI workflow files belong to `/repo:init`: hand it these two jobs rather than
writing workflows from this skill, and follow the repository's workflow rules
(pinned actions, minimal permissions).

### Pull requests: incremental, non-blocking at every tier

- Trigger: `pull_request` touching `src/**` or `tests/**`.
- Steps: checkout with full history (`fetch-depth: 0`), set up the SDK from
  `global.json`, `dotnet tool restore`, then in each unit test project
  `dotnet stryker --since:origin/main --break-at 0 --reporter html --reporter progress`.
- Upload `StrykerOutput/**/reports/*.html` as an artifact.
- Keep `--break-at 0` and keep the job out of the required checks (and out of
  the CI gate), at every tier: an incremental score over a few changed files is
  too noisy to block a merge. Reviewers read the surviving mutants in the
  report.

### Weekly full run on main

- Trigger: `schedule` (for example Monday 03:00 UTC) and `workflow_dispatch`.
- Steps: same setup, `dotnet stryker` without `--since`; the tier's `break`
  threshold applies, so a falling score fails the run and notifies.
- Upload the HTML and JSON reports.

## Reading the report

- **Survived**: a test runs the code but asserts nothing that changes. Add or
  sharpen an assertion; do not add a test that only raises coverage.
- **No coverage**: no test runs the code. Test it, or delete it if it is dead.
- **Timeout**: usually an infinite loop created by the mutant; counts as
  killed.
- **Equivalent mutants** (the change does not alter behavior): ignore them with
  a `// Stryker disable once <mutator> : <reason>` comment, sparingly, with the
  reason.
