---
name: compliance
description: 'Audits a repository against the security and OpenSSF claims it makes (Best Practices badge passing, OSPS Baseline levels, its own SECURITY, GOVERNANCE and architecture documents) and fixes the drift. It finds undocumented GitHub Apps, environments, secrets or collaborators, an outdated security assessment, CI jobs or rulesets that no longer enforce what the documents promise, and badge criteria left unanswered. Use when asked to check compliance, audit drift, re-check the OpenSSF badge or Baseline level, verify that the documentation still matches the repository, or after changing workflows, Apps, secrets or releases. Examples: "check our OpenSSF compliance", "audit drift", "is the badge still valid", "vérifie la conformité du repo".'
metadata:
  surfaces: claude-code
---

# Compliance

A repository set up by `/repo:init` makes claims: its SECURITY, GOVERNANCE,
architecture and security assessment documents describe how it is protected,
and the OpenSSF Best Practices badge certifies levels (passing, OSPS Baseline).
Every new App, secret, workflow or interface can make a claim false. This
skill compares the claims with the repository as it is, lists the drift, and
fixes it once the user agrees: the documents, the CI and settings, or the
badge answers.

## Workflow

### 1. Gather the facts

From this skill's folder:

```bash
python3 scripts/audit.py --repo <owner>/<name> --root <repository> \
  [--project <bestpractices ID> --section passing --section baseline-2]
```

The project ID and the claimed levels are in the README badge, in `CLAUDE.md`
("OpenSSF claims") or on the project page. The script prints mechanical
findings (`ok`, `drift`, `missing`, `unknown`) and the facts: collaborators,
environments and their secret names, repository secrets, rulesets with their
checks and bypass actors (GitHub Apps by ID), and the jobs of every workflow.
`unknown` usually means the token lacks admin read: say so, do not guess.

### 2. Compare the documents with the facts

Read the claim documents and check what the script cannot:

- **GOVERNANCE.md**: every person, App (by name and App ID), environment and
  secret in the facts appears in the access table, and nothing listed there
  is gone. The granting-access and secrets policies still describe practice.
- **Architecture** (`ARCHITECTURE.md` or `docs/architecture.md`): the actors
  match the workflows and Apps; every shipped entry point (scripts, hooks,
  CLI, API, packages) and external service is listed; related repositories
  and the dependency policy are current.
- **docs/security-assessment.md**: the attack surface lists every entry point
  found in the code and workflows; a new kind of component added since the
  last review date means a review is due.
- **SECURITY.md**: the support window, verification command (signer workflow
  and branch still exist), vulnerability policy (jobs and thresholds it names
  exist in the CI) and disclosure timeline match the repository.
- **Settings**: run the `init` skill's settings plan
  (`python3 ../init/scripts/github_settings.py --repo <owner>/<name> --profile <profile>`
  with the options the repository uses) and report every `change` line.
- **Badge**: with `--project`, the script lists unanswered criteria of the
  claimed levels; a new Baseline version adds criteria. Check that saved
  answers whose evidence changed are still true.

### 3. Report the drift

One table: the claim (document or criterion), what the repository shows, and
the proposed fix. Group by kind: documents, CI, settings, badge. Mark what
only the maintainer can decide or do (granting access, rotating a key,
submitting badge answers, a self-assessment).

### 4. Fix what the user agrees to

- **Documents**: edit them in a branch, one pull request, with the
  repository's commit rules (Conventional Commit title, `git commit -s` when
  the DCO module is on). Update the security assessment's review date only
  after reviewing every row.
- **CI and templates**: restore a removed `gate` dependency, `dco`,
  `dependency-review` or attestation step from the `init` skill's templates;
  never weaken one without the maintainer's decision recorded in an ADR.
- **Settings**: `github_settings.py ... --apply` only after the user agrees
  to the plan.
- **Badge**: rebuild the answers that changed and give the links
  (`python3 ../init/scripts/bestpractices.py --project <ID> --section <s>
  --answers <file> [--force]`, see the `init` skill's
  `references/bestpractices.md`); the maintainer reviews and submits.

### 5. Verify

Run `scripts/audit.py` again: every finding the user chose to fix reads `ok`.
Report what is left and why (a decision pending, a manual step).

## Rules

- Never claim compliance the facts do not show; when a check cannot run, say
  so.
- Never submit badge answers, change settings, rotate keys or grant access
  for the user.
- Keep the repository's own choices that meet a claim differently (another
  scanner, another document layout) and say so, rather than replacing them.
