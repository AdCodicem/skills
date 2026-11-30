# Server-side request forgery (SSRF)

Requirements: ASVS 5.0 V1 (Encoding and Sanitization); Top 10:2025 A01
Broken Access Control (SSRF is part of it since 2025); API7:2023, API10:2023.

Applies when the application fetches a URL that a user, a partner or stored
data can influence: webhooks, link previews, image or document import by URL,
OpenID Connect discovery of a user-supplied issuer, PDF rendering of HTML.

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| Outgoing destinations are an allow list (hosts, schemes, ports) wherever the feature allows it | L1 | HTTP clients built from user input |
| When any public URL must be allowed: the resolved IP address is checked against private, loopback, link-local (cloud metadata `169.254.169.254`), and IPv6 equivalents, **after** DNS resolution and on every redirect | L1 | URL fetching code |
| Redirects are not followed automatically, or each hop is re-validated | L1 | Client options |
| Only `https` (and `http` if needed) schemes; no `file`, `gopher`, `ftp` | L1 | URL parsing |
| Responses from fetched URLs are size- and time-limited and never returned raw to the caller | L2 | Handlers |
| Egress network policy blocks the metadata service and internal ranges for workloads that fetch user URLs | L2 | Network policies, firewall rules |
| Data received from third-party APIs is validated like user input (API10) | L1 | Clients of partner APIs |

## Fixes

- Wrap user-influenced fetching in one client that validates the resolved
  address at connection time (a custom connect callback or resolver), refuses
  redirects or re-validates them, and caps size and time.
- Add an egress policy for the workload.

## Verify

- Tests with `http://127.0.0.1`, `http://169.254.169.254/`, `http://[::1]`,
  a public name resolving to a private address, and a redirect to a private
  address are all refused.

## Sources

[OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html),
[API7:2023](https://owasp.org/API-Security/editions/2023/en/0xa7-server-side-request-forgery/).
