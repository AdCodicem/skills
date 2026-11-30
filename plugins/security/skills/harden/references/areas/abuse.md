# Rate limiting and abuse

Requirements: ASVS 5.0 V2 (Validation and Business Logic: anti-automation);
API4:2023 Unrestricted Resource Consumption, API6:2023 Unrestricted Access to
Sensitive Business Flows; Top 10:2025 A06.

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| Request size limits: body, headers, form fields, multipart sections, JSON depth | L1 | Server limits; rule `unlimited-request-body` |
| Timeouts: request headers, request processing, outgoing calls, database commands | L1 | Server and client configuration |
| Rate limits per client (user id when authenticated, client IP from the trusted proxy otherwise), stricter on expensive or sensitive endpoints (sign-in, password reset, search, exports) | L1 for sign-in, L2 elsewhere | Signal `rate-limiting` |
| Limits hold across instances: a distributed limiter, or the gateway, or per-instance limits divided by the instance count | L2 | Limiter store |
| Pagination is enforced with a maximum page size; no unbounded queries or exports | L1 | List endpoints |
| Sensitive business flows (sign-up, checkout, voucher redemption, messaging) have abuse controls beyond rate limits: quotas, device or account reputation, CAPTCHA or proof of work as a last resort | L2 | Threat model abuse cases |
| Costly third-party calls (SMS, email, AI APIs, payment) are capped per user and globally, with alerts | L2 | Client wrappers |
| Rejections answer 429 with `Retry-After`, and are logged as security events above a threshold | L2 | Limiter options |

## Fixes

- Set explicit server limits rather than relying on defaults; lower them for
  endpoints that take small payloads.
- Add a rate limiter with named policies (a global one plus stricter ones
  for authentication and expensive endpoints), partitioned by user or client
  IP.
- Cap page sizes in the request model's validation.

## Verify

- A load test or a loop of requests above the limit gets 429 with
  `Retry-After`.
- A body over the limit gets 413 before the handler runs.
- A request for a page size above the maximum gets 400 or the maximum.

## Sources

[API4:2023](https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/),
[API6:2023](https://owasp.org/API-Security/editions/2023/en/0xa6-unrestricted-access-to-sensitive-business-flows/),
[OWASP Denial of Service Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html).
