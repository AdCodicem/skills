# Security policy

Plugins from this repository run on your machine with Claude Code's permissions:
hooks execute commands and MCP servers run as local processes. Review a plugin
before installing it.

## Supported versions

Only the latest release of each plugin receives security fixes.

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
carry a signed build provenance attestation. To check a downloaded file:

```bash
gh attestation verify <plugin>-<skill>.zip --repo AdCodicem/skills
```
