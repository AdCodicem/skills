# Authorization

Requirements: ASVS 5.0 V8 (Authorization); Top 10:2025 A01 Broken Access
Control; API1:2023 (object level), API3:2023 (object property level),
API5:2023 (function level).

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| **Deny by default**: every endpoint requires an authenticated user unless explicitly marked anonymous, through a framework-wide fallback, not per-endpoint attributes alone | L1 | Detection rule `no-fallback-policy`; signals `fallback-policy`, `allow-anonymous` |
| Each anonymous endpoint is intended (health, login callback, public content) and listed in the threat model | L1 | `AllowAnonymous` occurrences |
| **Object-level checks**: every access by identifier (`/orders/{id}`) checks the caller may access that object (owner, tenant, role), in the query or a policy, not only in the UI | L1 | Handlers that load by id without a user or tenant filter |
| Tenant isolation is enforced in one place (a global query filter or a repository) and tested | L1 for multi-tenant | Data access layer |
| **Function-level checks**: administrative and bulk functions need a role or scope, checked server-side | L1 | Route groups, policies |
| **Property-level**: requests bind to input models listing the writable properties (no binding to entities: mass assignment); responses project to output models (no over-exposure) | L1 | Endpoints binding entities; responses returning entities |
| Authorization decisions use claims from the validated token or the server-side session, never values sent by the client (a `role` field in the body, a `userId` header) | L1 | Handlers reading identity from the request body or headers |
| A refused access answers 403, or 404 when existence itself is sensitive, and is logged as a security event | L2 | Responses and logs |
| Policies are named and centralized; each is covered by tests that call the endpoint as an allowed and a refused user | L2 | Tests |
| Sensitive operations re-check authorization at the time of the action (no stale cached decision); high-risk ones need step-up authentication | L3 | Handlers |

## Fixes

- Add the fallback policy (authenticated user), then mark the intended
  anonymous endpoints explicitly. Run the integration tests: an endpoint that
  starts returning 401 was anonymous by accident or needs the marker.
- Put the owner or tenant condition in the query
  (`where order.Id == id && order.CustomerId == currentUser.Id`), so a refused
  object is indistinguishable from a missing one, or use resource-based
  authorization when the rule is richer.
- Introduce request and response models where entities are bound or
  returned.

## Verify

- An endpoint list (OpenAPI document or route table) diffed against the
  policies: no endpoint without a policy or an explicit anonymous marker.
- For each object-level endpoint, a test where user A requests user B's
  object and gets 403 or 404.
- A request with an extra property (`"isAdmin": true`) does not change it.

## Sources

[OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html),
[OWASP Mass Assignment Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html),
[API1:2023](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/).
