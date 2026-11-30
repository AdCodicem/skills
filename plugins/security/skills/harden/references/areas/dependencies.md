# Dependencies and licenses (verify only)

Requirements: ASVS 5.0 V15 (Secure Coding and Architecture); Top 10:2025 A03
Software Supply Chain Failures, A08 Software or Data Integrity Failures.

**`/repo:init` owns this area**: dependency updates (Renovate), vulnerability
audit settings, package source mapping, lock files, CI code scanning, action
pinning, SBOM and attestations. This skill reads their state, reports gaps in
the plan under **Verify with /repo:init**, and never edits those files.

## What to verify

| Check | Evidence | When it fails |
| --- | --- | --- |
| Dependency updates are automated | `repo_init.dependency_updates` | Run `/repo:init` (dependencies) |
| Known-vulnerable dependencies fail the build (NuGet audit, `npm audit`, `pip-audit` or `uv` audit in CI) | Ecosystem signals (`nuget-audit-disabled` is a gap) | Run `/repo:init` (the ecosystem module) |
| Packages come from the intended feeds only (package source mapping, scoped registries) | Signal `package-source-mapping` | Run `/repo:init` (the ecosystem module) |
| Code scanning runs on pull requests | `repo_init.code_scanning` | Run `/repo:init` (security) |
| Actions are pinned by full SHA | `repo_init.actions_not_pinned_by_sha` is 0 | Run `/repo:init` (ci) |
| A security policy exists | `repo_init.security_policy` | Run `/repo:init` (governance) |
| Images and packages are attested, with an SBOM | Release and container workflows | Run `/repo:init` (release, deployment) |

## Licenses

The license policy follows the project's own license: permissive licenses are
fine; weak copyleft (LGPL, MPL, EPL) is flagged with how it is linked; strong
copyleft (GPL, AGPL) is refused unless compatible with the project's license;
commercial or source-available licenses (BSL, SSPL, Elastic, "free for
non-commercial use", per-revenue fees) need the user's explicit approval.
Development-time tools are tolerated when they do not ship.

List the dependencies whose license needs a decision in the plan; never
change a dependency for license reasons without the user's decision.

## What this skill does itself

- Runtime dependencies chosen as part of a fix (a security headers package,
  a rate limiter) are checked for maintenance, license and known
  vulnerabilities before they are proposed, at their latest stable version
  resolved at run time.
- Unused dependencies that widen the attack surface (an XML parser, a
  serializer with type handling) are reported for removal.

## Sources

[OWASP Vulnerable Dependency Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html),
[SLSA 1.2](https://slsa.dev/spec/v1.2/),
[OpenSSF Scorecard checks](https://github.com/ossf/scorecard/blob/main/docs/checks.md).
