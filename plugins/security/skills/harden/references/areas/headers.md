# HTTP security headers and CORS

Requirements: ASVS 5.0 V3 (Web Frontend Security), V4 (API and Web Service);
Top 10:2025 A02 Security Misconfiguration; API8:2023.

Headers can be set by the application or by the gateway in front of it.
Either is **ok**; check the response the client actually receives.

## Headers

| Header | Value to aim for | Applies to | From |
| --- | --- | --- | --- |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` (add `preload` only after the user agrees: it is hard to undo) | Every HTTPS response, not in local development | L1 |
| `Content-Security-Policy` | HTML: `default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'`, scripts by nonce or hash, no `unsafe-inline`; APIs: `default-src 'none'; frame-ancestors 'none'` | Every response | L1 for APIs, L2 for HTML |
| `X-Content-Type-Options` | `nosniff` | Every response | L1 |
| `X-Frame-Options` | `DENY` (legacy companion of `frame-ancestors`) | HTML | L1 |
| `Referrer-Policy` | `strict-origin-when-cross-origin` or `no-referrer` | Every response | L2 |
| `Permissions-Policy` | Disable what the application does not use (`camera=(), microphone=(), geolocation=()`) | HTML | L2 |
| `Cross-Origin-Opener-Policy` | `same-origin` | HTML | L2 |
| `Cross-Origin-Resource-Policy` | `same-origin` (or `same-site`) | Every response not meant for other origins | L2 |
| `Cache-Control` | `no-store` on responses with personal or sensitive data | Authenticated responses | L1 |
| `Server`, `X-Powered-By` | Removed | Every response | L1 |

Start a new CSP in `Content-Security-Policy-Report-Only` with a reporting
endpoint on an existing HTML application, then enforce it once the reports are
clean.

## CORS

| Check | From | Evidence |
| --- | --- | --- |
| No CORS policy at all unless a browser on another origin must call the API | L1 | `cors` signal |
| Origins are an explicit list from configuration; no wildcard, no reflected `Origin`, no `SetIsOriginAllowed(_ => true)` | L1 | Detection rule `cors-any-origin` |
| `Access-Control-Allow-Credentials: true` only with explicit origins, only when cookies cross origins | L1 | Policy |
| Methods and headers are listed, not `*`, on credentialed policies | L2 | Policy |
| CORS is not used as an access control: it protects browsers only, the API still authenticates and authorizes | L1 | Threat model |

## Verify

- `curl -sI https://<host>/<path>` on an HTML page, an API endpoint, an error
  response and a static file: every header of the table is present with the
  intended value.
- A preflight from an origin not in the list gets no
  `Access-Control-Allow-Origin` header.
- The deployed site scores without warnings on the
  [Mozilla HTTP Observatory](https://developer.mozilla.org/observatory)
  (internet-facing only).

## Sources

[OWASP HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html),
[OWASP Secure Headers Project](https://owasp.org/www-project-secure-headers/),
[OWASP Content Security Policy Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html),
[MDN CORS](https://developer.mozilla.org/docs/Web/HTTP/Guides/CORS).
