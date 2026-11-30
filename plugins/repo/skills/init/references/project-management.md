# Project management (optional module)

A way to plan and track the work in the repository itself: a roadmap of
milestones in `docs/roadmap.md`, one specification per milestone, issues filed
under those milestones with a small set of labels, and dependencies between
issues written in their bodies. A workflow mirrors all of it to GitHub's
milestones, labels and "blocked by" relationships, so the roadmap is reviewed in
pull requests, agents can read it from the files, and GitHub never drifts from it.

## When

Asked in step 2 at the **standard** and **complete** tiers, recommended **no**
by default. Recommend **yes** for a project whose work spans several
milestones (a library with a roadmap, a product built in stages); never asked
at the minimal tier. It needs Issues enabled. The discussions part needs
Discussions, which the profile turns on (open-source profiles, standard tier
and up).

## The model

- **The roadmap is the source of truth.** `docs/roadmap.md` holds an index table,
  `| M02 | Document validation | M | M01 | in progress |` (identifier, name,
  size S/M/L/XL, dependencies, state `to do`, `in progress` or `done`). Each
  row becomes a GitHub milestone titled `M02 — Document validation`, numbered
  in the order the work happens, two digits.
- **A milestone is a scope, not a version.** semantic-release numbers releases
  from the commits, so no milestone names a version, carries a due date, or
  closes on a release; `@semantic-release/github` keeps
  `successCommentCondition: false` and adds no "released" label. A milestone
  closes when its row says `done`, which is a reviewed change to the roadmap.
- **A specification per milestone**, `docs/milestones/M02.md`: goal (its first
  paragraph becomes the milestone's description), context, design, slices,
  exit criteria, out of scope. A milestone with no specification yet takes the
  `**Goal**:` line of its roadmap section.
- **Slices are issues.** Each slice the specification lists is an issue labeled
  `slice`, filed under the milestone, titled `M02 slice 3: ...`, closed by the
  pull request that completes it (`Closes #n`).
- **The last slice is an adversarial review** (`docs/milestone-review.md`),
  labeled `slice` and `review`, blocked by every other issue of the milestone.
- **Dependencies are body lines**: `Blocked by: #55, #56` and `Blocks: #60`,
  one line each, outside code blocks. Only bodies of issues opened by the
  owner, a member or a collaborator count. The workflow adds the relationships
  they declare and removes the ones no body declares any more.
- **Open questions** of the roadmap (a `## Open questions` table: subject, what
  would trigger it) get one discussion each in the Ideas category, opened by a
  manual run of the workflow; an existing discussion is never edited or closed.

## Labels

`.github/labels.json` lists the labels the workflow manages; any other label is
reported and left alone. GitHub's defaults (`bug`, `enhancement`,
`documentation`, `question`, ...) stay as GitHub created them: the issue forms
use them, and Conventional Commit types live in pull request titles, not labels.

| Label | Meaning |
| --- | --- |
| `slice` | A slice of the milestone the issue is filed under |
| `debt` | A defect or missing piece recorded rather than fixed on the way |
| `review` | A milestone's review, or a finding it kept |
| `maintainer` | Needs the maintainer: a setting or an account, not a pull request |
| `help wanted` | A contribution the maintainers would welcome |
| `dependencies`, `security` | Applied by Renovate (`templates/renovate/preset/default.json`); listed so their color and description are the same everywhere |
| `area: <name>` | One per component of the code, light blue (`c5def5`) |

Add the `area:` labels to `labels.json` when generating it: three to ten,
from the top-level components the code shows (`area: api`, `area: ci`,
`area: docs`, ...), each with a one-line description. Ask the user to confirm
the list.

## Files

From `templates/project/` (strip the `dot-` prefix), plus the script:

| Source | Destination | Notes |
| --- | --- | --- |
| `scripts/project_tracking.py` (this skill's) | `.github/scripts/sync_tracking.py` | Copied as is: the workflow and the skill run the same code |
| `dot-github/workflows/tracking.yml` | `.github/workflows/tracking.yml` | Remove the `discussions` job and the dispatch input when Discussions are off |
| `dot-github/labels.json` | `.github/labels.json` | Add the `area:` labels |
| `dot-github/ISSUE_TEMPLATE/slice.yml`, `debt.yml` | `.github/ISSUE_TEMPLATE/` | Next to the core bug and feature forms |
| `docs/roadmap.md` | `docs/roadmap.md` | Fill the first milestones with the user; replace or delete the open-question row |
| `docs/milestones/M00.md` | `docs/milestones/M00.md` | One per milestone that has a design; copy and rename for the next |
| `docs/milestone-review.md` | `docs/milestone-review.md` | |
| `claude-section.md` | a section of `CLAUDE.md` | Fragment, merged after `## Rules` |

The script is copied rather than referenced so the repository needs nothing
from this skill; a later audit compares the copy with `scripts/project_tracking.py`
and proposes the update as a **change** item.

Touchpoints in core files:

- `.github/workflows/stale.yml`: `exempt-issue-labels: "pinned,security,slice,debt,review,help wanted"`
  (they wait for their milestone, not for a comment); `exempt-all-milestones: true`
  is already there.
- `.github/pull_request_template.md`: the Why section asks for `Closes #n` for
  each issue the pull request completes and `Refs #n` for one it only
  advances; commits carry the same `Refs #n` footer.
- `.github/ISSUE_TEMPLATE/config.yml`: the Discussions link mentions the
  roadmap's open questions, when Discussions are on.
- The `workflows` lint job covers `tracking.yml`; it is not a required check
  and does not join `gate` (it runs on `main` and on issues, never on pull
  requests).

## Bootstrapping and auditing

Run the script from this skill's folder against the repository; it plans by
default and changes GitHub only with `--apply`:

```bash
python3 scripts/project_tracking.py --root <repository> --repo <owner>/<name> labels milestones dependencies
```

Show the plan, then run it again with `--apply` once the user agrees, before
the first push of the workflow (the workflow would otherwise apply it on its
first run, unseen). Add `discussions` when Discussions are on and the roadmap
has open questions. Exit code 1 means changes are pending; 0 means GitHub
matches the files.

On an existing repository:

- **Labels**: missing ones are created and those `labels.json` defines get their
  color and description back; every other label is listed as extra and never
  renamed or deleted.
- **Milestones**: a milestone is matched by its `Mxx` identifier, or else by its
  name, which the plan shows as a **rename** to the `Mxx — Name` form: say so
  and get an explicit yes before `--apply`. Milestones the roadmap does not name
  are reported and left alone. To adopt them, run
  `python3 scripts/project_tracking.py --root <repository> --repo <owner>/<name> draft-roadmap`:
  it prints one row per such milestone (state from open/closed and its closed
  issues, size `M` and no dependencies to review), for the user to edit into the
  roadmap.
- **A tracking setup already in place** (a roadmap mirror of its own, like a
  `sync_tracking.py` written for the project): report it **ok**, with a note
  listing what the template does differently; replace it only on request.
- **Dependencies**: the plan lists the relationships the bodies declare and
  the ones it would remove. A repository that set relationships by hand and
  writes no body lines would lose them: report that and ask before `--apply`.

## Left out, and why

- **GitHub Projects board**: a user-owned project cannot be automated with
  `GITHUB_TOKEN`; it needs a PAT or an App with the project scope, a long-lived
  secret for little gain over milestones and labels. A user who wants one can
  create it and use its built-in auto-add workflow, configured in the UI.
- **Issue types**: organization-only; labels carry the same information on
  every account.
- **Milestones per version, due dates, closing on release**: see the model.
- **Sub-issues**: a milestone already groups its slices; dependencies say the
  order.

## Manual steps

- When Discussions are on, check that the **Ideas** category exists
  (Settings → General → Discussions; it does by default): the `discussions`
  job stops without it.
- Nothing else: the workflow uses `GITHUB_TOKEN` with `issues: write` (and
  `discussions: write` for the dispatch), no secret.
