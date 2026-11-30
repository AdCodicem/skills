# Error handling and logging

Requirements: ASVS 5.0 V16 (Security Logging and Error Handling), V14 (Data
Protection); Top 10:2025 A09 Security Logging and Alerting Failures, A10
Mishandling of Exceptional Conditions.

## Errors

| Check | From | Evidence |
| --- | --- | --- |
| One global exception handler returns a generic error (RFC 9457 problem details) with a correlation id; no stack trace, exception message, SQL or path reaches the client outside development | L1 | Signal `exception-handler`; rule `developer-exception-page` (fine when limited to Development: check) |
| Exceptions fail closed: an error during an authorization or validation check denies, never allows | L1 | `catch` blocks around checks that continue |
| No empty `catch`; errors that are swallowed on purpose are logged with the reason | L2 | Code review |
| Resource exhaustion and timeouts are handled (cancellation, timeouts on outgoing calls), so one slow dependency does not take the service down | L2 | HTTP client and database timeouts |

## Logging

| Check | From | Evidence |
| --- | --- | --- |
| Structured logs with a correlation id (trace id) on every entry | L1 | Logging configuration |
| **No secrets, tokens, passwords, session ids or full payment data in logs**, including request and response logging and exception details | L1 | HTTP logging of headers and bodies; log statements with credentials |
| Personal data is classified and **redacted** or pseudonymized (HMAC with a key) at the logging layer, not by each call site | L2 | Signal `redaction` |
| Security events are logged: sign-in success and failure, lockout, MFA changes, access denied, privilege changes, input validation failures above a threshold, rate-limit hits, secret or key access errors | L2 | Log statements |
| User-controlled values are logged as structured properties, never concatenated into the message (log injection) | L1 | String interpolation in log messages |
| Logs go to a central store with access control, integrity and a retention period; the application cannot delete them | L2 | Exporter configuration (OTLP, platform logs) |
| Alerts exist for the security events that matter (bursts of failed sign-ins, 403s, 5xx) | L3 | Monitoring configuration |

## Fixes

- Add the global exception handler and problem details; keep the developer
  page behind the development environment check.
- Classify personal data and enable redaction in the logging pipeline;
  remove header and body logging of authentication data.
- Add security event log statements in the authentication and authorization
  handlers, with stable event ids so alerts can match them.

## Verify

- An unhandled exception in a test returns a generic problem details body
  with a trace id and no exception text.
- A test log sink shows a classified value redacted.
- Sign-in failure and access denied produce one security event each.

## Sources

[OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html),
[OWASP Logging Vocabulary Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Vocabulary_Cheat_Sheet.html),
[OWASP Error Handling Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html),
[RFC 9457, Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457).
