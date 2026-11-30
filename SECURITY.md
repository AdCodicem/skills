# Security policy

Plugins from this repository run on your machine with Claude Code's permissions:
hooks execute commands and MCP servers run as local processes. Review a plugin
before installing it.

## Supported versions

Each plugin is versioned and released on its own. The latest release of each
plugin is supported, for bug and security fixes alike, until the next release
of that plugin; from that moment the earlier release receives no security
update. Fixes are never backported: update to the latest release
(`/plugin marketplace update adcodicem`).

## Reporting a vulnerability

Please **do not** open a public issue for a vulnerability.

Use GitHub's private vulnerability reporting instead: open the **Security** tab
of this repository, then **Report a vulnerability**. The report stays private
between you and the maintainer until a fix is published.

Security contact: the maintainer, [@AdCodicem](https://github.com/AdCodicem),
through private vulnerability reporting.

## Coordinated disclosure

1. **Within 14 days**: a first answer, confirming the report or explaining why
   it is not a vulnerability.
2. **Within 90 days of the report**: a fix, developed privately in a GitHub
   security advisory, released, then the advisory published with its CVE, the
   affected and fixed versions, and credit to the reporter unless they prefer
   otherwise.
3. If a fix needs longer, the maintainer agrees on a new date with the
   reporter. If the vulnerability is already public or actively exploited, the
   advisory is published as soon as a fix or a mitigation exists.

Published advisories are listed in the repository's
[Security advisories](https://github.com/AdCodicem/skills/security/advisories).
The risks the project guards against are in the
[security assessment](docs/security-assessment.md).

## Verifying a release

Every release is built by GitHub Actions, and the skill zips attached to it
carry a signed build provenance attestation (Sigstore). Each release also
carries the attestation bundle, `<plugin>-v<version>.sigstore.json`.

To check that a downloaded zip is intact and was built by this repository's
release workflow from `main`, and not by a person or another workflow:

```bash
gh attestation verify <plugin>-<skill>.zip \
  --repo AdCodicem/skills \
  --signer-workflow AdCodicem/skills/.github/workflows/release.yml \
  --source-ref refs/heads/main
```

The command fails if the file changed after the build, if the attestation was
not issued by GitHub's Sigstore instance, or if the signer is not that
workflow on `main`. Offline, pass the release's bundle with
`--bundle <plugin>-v<version>.sigstore.json`.

Plugins installed with `/plugin install` come from the Git repository itself:
its tags (`<plugin>-v<version>`) point at commits on `main`, merged through
pull requests with signed-off commits, and the squash commits are signed by
GitHub (shown as Verified).

## Vulnerability management policy

**Dependencies (software composition analysis).** Shipped scripts use the
Python standard library only; repository tooling and GitHub Actions are
pinned.

- Every pull request runs GitHub's dependency review (the `dependency-review`
  job behind `gate`). It blocks a change that adds a dependency with a known
  vulnerability of moderate severity or higher, a malware advisory, or a
  license outside the allow list in `.github/dependency-review-config.yml`.
- A finding that does not affect the project is suppressed only with a
  written reason in that file (`allow-ghsas`), and is published as a VEX
  statement (OpenVEX, in the release notes and the security advisory) saying
  why it is not exploitable.
- Dependabot alerts on what is already in the repository are fixed within
  7 days for critical, 30 days for high, 90 days for moderate and low, in
  practice through Renovate's update pull requests.
- No release is published while an open critical or high alert applies to
  what that release ships.

**Code (static analysis).** CodeQL (`python`, `actions`) runs on every pull
request, every push to `main` and weekly; its `CodeQL` check is required by
the rulesets for every change. A new alert of error or high severity blocks
the merge; medium and lower are fixed within 90 days. An alert is dismissed
only with a written reason (false positive, used in tests, won't fix and
why), visible in the code scanning history. zizmor and ruff findings block
the merge, and are silenced only with a written reason next to the code.
