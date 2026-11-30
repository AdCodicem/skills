# Security policy

## Supported versions

Only the latest release receives security fixes. Previews receive none of
their own: the fix ships in the next release and the previews that follow it.

## Reporting a vulnerability

Please **do not** open a public issue for a vulnerability.

Use GitHub's private vulnerability reporting instead: open the **Security** tab
of this repository, then **Report a vulnerability**. The report stays private
between you and the maintainers until a fix is published.

Security contact: [@{{codeowner}}](https://github.com/{{codeowner}}), through
private vulnerability reporting.

## Coordinated disclosure

1. **Within 14 days**: a first answer, confirming the report or explaining why
   it is not a vulnerability.
2. **Within 90 days of the report**: a fix, developed privately in a GitHub
   security advisory, released, then the advisory published with its CVE, the
   affected and fixed versions, and credit to the reporter unless they prefer
   otherwise.
3. If a fix needs longer, a new date is agreed with the reporter. If the
   vulnerability is already public or actively exploited, the advisory is
   published as soon as a fix or a mitigation exists.

Published advisories are listed under the repository's
[Security advisories](https://github.com/{{owner}}/{{repo}}/security/advisories).

## Verifying a release

Every release is built by GitHub Actions and its packages carry a signed build
provenance attestation. To check a downloaded file:

```bash
gh attestation verify <file> --repo {{owner}}/{{repo}}
```
