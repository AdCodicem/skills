# OpenSSF Best Practices badge

The [OpenSSF Best Practices badge](https://www.bestpractices.dev/) is a
self-certification questionnaire: "passing" (67 criteria), then OSPS Baseline
levels 1, 2 and 3 (24, 19 and 21 criteria, cumulative), silver and gold. The
skill proposes it for open-source profiles at the standard tier and up, and
fills the answers for the maintainer to review.

## Which Baseline level

Aim at the highest level the project can truly meet, never at a claim:

1. **Level 3** when every criterion can be met: it needs a non-author
   approval on every merge (OSPS-QA-07.01), so at least two maintainers who
   review each other (the `main-human-gates` approval of team profiles), plus
   the dependency review and the level 3 policies.
2. **Level 2** otherwise, which a repository built to this standard meets
   with the DCO module and the governance, architecture and security
   assessment documents. A solo maintainer stops here: answer the level 3
   criteria anyway (all but OSPS-QA-07.01 can be met), so the gap is one
   criterion.
3. **Level 1** when level 2 cannot be met, for example when the maintainer
   refuses the DCO (OSPS-LE-01.01) or keeps no governance document.

Tell the user which level is reachable and which criterion stops the next
one, before writing any file.

## Steps

1. **Manual**: the maintainer signs in on bestpractices.dev with GitHub and
   adds the project (**Get Your Badge Now!**, the repository URL). Ask for
   the project ID (the number in `https://www.bestpractices.dev/en/projects/<ID>`).
2. List what is left, per section:

   ```bash
   python3 scripts/bestpractices.py --project <ID> --section passing --unanswered
   ```

   Sections: `passing`, `baseline-1`, `baseline-2`, `silver`, `gold`. The
   criteria texts are at `https://www.bestpractices.dev/en/criteria/0`
   (passing) and `.../criteria/baseline-1`.
3. Write the answers to a JSON file outside the repository
   (`{"criterion": {"status": "Met", "justification": "..."}}`), from the map
   below, checked against the repository as it is: never claim what is not
   true, and leave the self-assessments to the maintainer. A `Met` that needs
   a URL (marked `(URL)`) cites the file or setting that proves it.
4. Build the links and give them to the maintainer:

   ```bash
   python3 scripts/bestpractices.py --project <ID> --section passing --answers answers.json
   ```

   They open each link signed in, review the highlighted proposals and click
   **Submit**. Saving releases the data under the CDLA Permissive 2.0 license:
   never submit for them.
5. The site's own automation answers some criteria when the project is added
   (for example `release_notes` set to `Unmet` when the changelogs are not at
   the repository root). A proposal never replaces a saved answer: rebuild the
   links with `--force` for those, after the maintainer agrees.
6. Add the badge to the README:
   `[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/<ID>/badge)](https://www.bestpractices.dev/projects/<ID>)`.
   Scorecard's CII-Best-Practices check reads it.

## Left to the maintainer

- `know_secure_design`, `know_common_errors` (passing): whether they know
  secure design principles and the common errors of their software.
- `osps_ac_01_01` (baseline 1): multi-factor authentication on every account
  with write access; ask, a token cannot read it.
- `report_responses`, `enhancement_responses` for a new project with no
  issue yet: `Met` with "no report received so far" is common practice; let
  them choose.

## Evidence in a repository built to this standard

| Criteria | Evidence |
| --- | --- |
| `description_good`, `interact`, `documentation_basics`, `osps_do_01_01` | README (what, install, quick start) |
| `contribution`, `contribution_requirements`, `osps_gv_03_01`, `osps_gv_03_02` | CONTRIBUTING (process, Conventional Commit titles, tests) |
| `report_process`, `report_tracker`, `report_archive`, `osps_do_02_01` | Issue forms, CONTRIBUTING's "Report a bug" section |
| `discussion`, `osps_gv_02_01` | Issues and Discussions |
| `floss_license`, `floss_license_osi`, `license_location`, `osps_le_02_01`, `osps_le_02_02`, `osps_le_03_01` | LICENSE |
| `osps_le_03_02` | The license inside the released archives, or a LICENSE asset on each release |
| `repo_public`, `repo_track`, `repo_interim`, `repo_distributed`, `osps_qa_01_01`, `osps_qa_01_02` | The public Git repository |
| `version_unique`, `version_semver`, `version_tags`, `osps_br_02_01` | semantic-release (or release-please) tags |
| `release_notes`, `osps_br_04_01` | Release notes and CHANGELOG written from Conventional Commits |
| `vulnerability_report_process`, `vulnerability_report_private`, `vulnerability_report_response`, `osps_vm_01_01`, `osps_vm_02_01`, `osps_vm_03_01`, `osps_vm_04_01` | SECURITY.md (contact, private reporting, 14-day answer, 90-day disclosure, advisories) |
| `build`, `build_common_tools`, `build_floss_tools`, `osps_do_07_01` | The ecosystem's build, documented in CONTRIBUTING |
| `test`, `test_invocation`, `test_continuous_integration`, `test_policy`, `tests_are_added`, `tests_documented_added`, `osps_qa_06_01` | Tests in `ci.yml` behind `gate`, CONTRIBUTING's test rule |
| `test_most` | Coverage measured (the job summary or Codecov) |
| `warnings`, `warnings_fixed`, `warnings_strict` | Warnings as errors, linters in CI (quality.md) |
| `static_analysis`, `static_analysis_common_vulnerabilities`, `static_analysis_fixed`, `static_analysis_often` | CodeQL (or Semgrep) on every pull request |
| `delivery_mitm`, `delivery_unsigned`, `osps_br_03_01`, `osps_br_03_02`, `osps_br_06_01` | HTTPS distribution, attested releases (`gh attestation verify`) |
| `no_leaked_credentials`, `osps_br_07_01` | gitleaks in pre-commit, secret scanning with push protection |
| `vulnerabilities_fixed_60_days`, `vulnerabilities_critical_fixed` | No open Dependabot, code scanning or secret scanning alert (check them) |
| `crypto_*` | `N/A` unless the project implements cryptography; say what it uses instead |
| `dynamic_analysis*` | `Unmet` (SUGGESTED) or `N/A` without a fuzzer; `dynamic_analysis_unsafe` is `N/A` for memory-safe languages |
| `osps_ac_02_01`, `osps_ac_03_01`, `osps_ac_03_02` | GitHub's collaborator permissions; the `main` ruleset (pull requests only, no deletion) |
| `osps_ac_04_01` | Workflow token read-only by default, `permissions: {}` in every workflow |
| `osps_br_01_01`, `osps_br_01_03` | No `pull_request_target`, untrusted values through `env:`, no secret in pull request jobs (ci.md) |
| `osps_br_05_01`, `osps_qa_02_01`, `osps_do_06_01` | The ecosystem's package manager and lock file; Renovate; the dependency policy in `docs/architecture.md` (or ARCHITECTURE.md) |
| `osps_qa_03_01` | Required checks in the rulesets |
| `osps_qa_04_01` | The list of related repositories (ARCHITECTURE.md), or `N/A` with a single repository |
| `osps_qa_05_01`, `osps_qa_05_02` | No binary tracked (`git ls-files`); check it |
| `osps_gv_01_01`, `osps_gv_01_02` | GOVERNANCE.md (members, roles, access to sensitive resources) |
| `osps_le_01_01` | The DCO module (`dco` job, sign-off required on web commits) |
| `osps_sa_01_01`, `osps_sa_02_01` | ARCHITECTURE.md (actors and actions, external interfaces) |
| `osps_sa_03_01` | `docs/security-assessment.md` (threats and controls) |

### OSPS Baseline level 3

| Criteria | Evidence |
| --- | --- |
| `osps_ac_04_02` | Per-job `permissions`, no more than each job uses |
| `osps_br_01_04` | `workflow_dispatch` inputs are typed (`choice`, `boolean`) and reach `run:` through `env:` |
| `osps_br_02_02` | Release assets attached to the tagged release, named after it or covered by its attestation bundle |
| `osps_br_07_02` | `GOVERNANCE.md`, secrets and credentials (storage, access, rotation) |
| `osps_do_03_01`, `osps_do_03_02` | `SECURITY.md`, verifying a release (`gh attestation verify --signer-workflow ... --source-ref refs/heads/main`) |
| `osps_do_04_01`, `osps_do_05_01` | `SECURITY.md`, supported versions (scope, end of security updates) |
| `osps_gv_04_01` | `GOVERNANCE.md`, granting access |
| `osps_qa_02_02` | An SBOM with each compiled release asset (`actions/attest` with `sbom-path`, or the registry's own), or `N/A` when nothing compiled ships |
| `osps_qa_04_02` | `N/A` for a single repository; otherwise the same standard on every subproject |
| `osps_qa_06_02`, `osps_qa_06_03` | CONTRIBUTING (when and how tests run, tests for every behavior change) |
| `osps_qa_07_01` | A non-author approval on every merge: the `main-human-gates` approval for team profiles. A solo maintainer cannot meet it: answer `Unmet`, and Baseline level 3 stays out of reach until a second maintainer reviews |
| `osps_sa_03_02` | `docs/security-assessment.md`, attack surface and critical paths |
| `osps_vm_04_02`, `osps_vm_05_01`, `osps_vm_05_02` | `SECURITY.md`, vulnerability management policy (thresholds, no release with open critical or high alerts, VEX) |
| `osps_vm_05_03` | The `dependency-review` job (`templates/core/ci-jobs-dependency-review.yml`) behind `gate` |
| `osps_vm_06_01`, `osps_vm_06_02` | `SECURITY.md`, code; the `CodeQL` check required by the `main` ruleset (or Semgrep in `gate`) |

OSPS Baseline level 2 therefore needs, beyond the fixed core: the DCO module,
`GOVERNANCE.md` (`templates/core/GOVERNANCE.md`), `ARCHITECTURE.md`
(`templates/core/ARCHITECTURE.md`, whatever the tier) with the actors,
external interfaces, related repositories and dependency policy, and
`docs/security-assessment.md` (`templates/core/docs/security-assessment.md`).
Level 3 adds the `dependency-review` job and the policies of the SECURITY and
GOVERNANCE templates; it needs a second maintainer for `osps_qa_07_01`.

Once a level is claimed, the `CLAUDE.md` template's "OpenSSF claims" section
says which evidence each kind of change must update, and the `repo:compliance`
skill audits the repository against its claims and fixes the drift.

## Manual steps

- Add the project on bestpractices.dev and give its ID.
- Review and submit each link; answer the self-assessments.
