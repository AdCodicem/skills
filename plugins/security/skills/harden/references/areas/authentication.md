# Authentication and session

Requirements: ASVS 5.0 V6 (Authentication), V7 (Session Management), V9
(Self-contained Tokens), V10 (OAuth and OIDC); Top 10:2025 A07; API2:2023.

Default architecture: the application does not own passwords. An external
OpenID Connect provider authenticates users (Keycloak in local development);
APIs validate access tokens; browser applications use a backend for frontend
(BFF) that keeps tokens server-side and gives the browser an HTTP-only cookie.

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| Access tokens are fully validated: signature, issuer, **audience**, expiry, with keys from the provider's metadata over HTTPS | L1 | Detection rules `jwt-*-not-validated`, `jwt-audience-not-configured`, `jwt-audience-empty`, `oidc-metadata-over-http`, `jwt-unsigned-tokens-accepted` |
| Only the expected signing algorithms are accepted (no `none`, no symmetric key when the provider signs asymmetrically) | L1 | Token validation parameters |
| Clock skew is small (minutes, not hours) and token lifetime short (access tokens in minutes) | L2 | Validation parameters; provider settings |
| Scopes or roles required by the API are checked, not just "authenticated" | L1 | Authorization policies (see [authorization](authorization.md)) |
| Browser applications keep tokens out of JavaScript-readable storage (BFF, HTTP-only cookie) | L2 | SPA code storing tokens in `localStorage` or `sessionStorage` |
| Cookies: `Secure`, `HttpOnly`, `SameSite=Lax` or `Strict`, `__Host-` prefix where possible, short idle and absolute timeouts | L1 | Cookie options |
| CSRF protection on every cookie-authenticated state-changing request | L1 | Detection rule `antiforgery-disabled`; framework settings |
| Sign-out revokes the session server-side and at the provider (front- or back-channel logout) | L2 | Sign-out handler |
| When the application owns accounts: a modern password hash (Argon2id, scrypt, bcrypt, or PBKDF2 with a high work factor), breached-password check, no composition rules, rate-limited and lockout-protected sign-in, MFA available | L1 (MFA from L2) | Identity configuration |
| Phishing-resistant authentication (passkeys, WebAuthn) offered for privileged users | L3 (L2 for administrators) | Identity or provider settings |
| Service-to-service calls use workload identity or client credentials with short-lived tokens, never a shared static API key | L2 | HTTP client configuration |
| Authentication failures and successes are logged as security events (see [logging](logging.md)) | L2 | Log statements |

## Fixes

- Configure audience and issuer from configuration (one value per
  environment); remove every `Validate* = false`. When the provider issues
  tokens without an audience for this API, register the API as a resource in
  the provider: never turn audience validation off instead.
- Fetch keys from the provider's discovery document over HTTPS; never embed a
  signing key in configuration of a resource server.
- Move tokens out of the browser: a BFF with an HTTP-only, `Secure`,
  `SameSite` cookie.
- Keep sessions stateless across instances: the cookie encryption keys come
  from a shared key ring ([data-protection](data-protection.md)).

## Verify

- A token for another audience, an expired token, a token signed with
  another key and a token with `alg: none` are all rejected with 401 (an
  integration test per case).
- Cookies in a response carry `Secure`, `HttpOnly` and `SameSite`.
- A cross-site form post to a state-changing endpoint is rejected.

## Sources

[OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html),
[OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html),
[OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html),
[RFC 9700, OAuth 2.0 Security Best Current Practice](https://www.rfc-editor.org/rfc/rfc9700),
[RFC 8725, JWT Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725),
[OAuth 2.0 for Browser-Based Applications](https://datatracker.ietf.org/doc/draft-ietf-oauth-browser-based-apps/).
