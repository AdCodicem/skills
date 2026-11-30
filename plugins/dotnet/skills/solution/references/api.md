# Web APIs

Details of each API live in `/dotnet:aspnetcore` (Minimal APIs, OpenAPI, auth)
and `/dotnet:fastendpoints`. This file holds the solution-level choices.

## Endpoints

- **Minimal APIs by default.** One static class per feature that maps its
  routes with `MapGroup`, `TypedResults` for typed responses and OpenAPI
  metadata, and `AddValidation()` (.NET 10+) for request validation.
- **FastEndpoints only on request**, or when the project already uses it:
  delegate to `/dotnet:fastendpoints`. Never propose the switch on your own.
- Controllers only in an existing controller-based project; do not mix styles
  in new code.

## REST and contracts

- Resources are nouns, plural, kebab-case (`/orders/{orderId}/lines`); HTTP
  methods carry the verb. `201 Created` with `Location` on creation, `204` for
  an empty success, `404` for a missing resource, `409` for a conflict.
- Errors are RFC 9457 problem details everywhere: `AddProblemDetails()`,
  `UseExceptionHandler()`, `UseStatusCodePages()`; no stack traces outside
  development.
- Request and response types are records per endpoint, never entities.
- Value objects cross the boundary as their primitive (the value-objects
  ASP.NET Core and OpenAPI integrations).
- Idempotent creation for retried clients: an `Idempotency-Key` header
  (an IETF draft, not an RFC) on POST endpoints that clients retry.
- Pagination with a limit and a cursor for large collections.

## OpenAPI

- `Microsoft.AspNetCore.OpenApi`: `builder.Services.AddOpenApi()` and
  `app.MapOpenApi()`. .NET 11 emits OpenAPI 3.2 by default; switch to 3.1
  (`options.OpenApiVersion = OpenApiSpecVersion.OpenApi3_1`) when a consumer or
  client generator does not read 3.2 yet.
- A UI only in development: Scalar (`Scalar.AspNetCore`, MIT) with
  `app.MapScalarApiReference()`.
- Swashbuckle only where the project already depends on it.
- Versioning: check at run time whether the latest `Asp.Versioning` release
  supports the target framework and its OpenAPI generator; if it does not,
  version with route groups (`/v1`, `/v2`) until it does.

## HTTP QUERY (RFC 10008)

QUERY is a safe, idempotent method that carries the query in the request body:
use it for searches too large or too structured for a query string, instead of
`POST /search`. On .NET 11 (`HttpMethods.Query`, `HttpMethod.Query`):

```csharp
orders.MapMethods("/search", [HttpMethods.Query],
    async (OrderSearch search, OrderQueries queries, CancellationToken ct) =>
        TypedResults.Ok(await queries.SearchAsync(search, ct)));
```

There is no `MapQuery`. Responses can be cached: vary on the body. On .NET 10,
keep `POST /orders/search` and plan the move. Check that proxies, gateways and
client generators in the path accept the method.

## Rate limiting

Built in: `builder.Services.AddRateLimiter(...)`, `app.UseRateLimiter()` after
authentication, and `RequireRateLimiting("policy")` per group. Partition by
authenticated user (`sub`) and fall back to the client IP for anonymous
endpoints (behind a proxy, only after forwarded headers are configured, see
`/security:harden`). Answer `429` with a `Retry-After` header. In a scaled-out
deployment the built-in limiter is per instance: say so, and use the gateway's
limiter for global quotas.

## Resilience

`Microsoft.Extensions.Http.Resilience` on every outgoing `HttpClient`:
`builder.Services.ConfigureHttpClientDefaults(http => http.AddStandardResilienceHandler())`
(ServiceDefaults already does it with Aspire). Disable retries for unsafe
methods unless the call is idempotent:
`AddStandardResilienceHandler(o => o.Retry.DisableForUnsafeHttpMethods())`.
Hedging (`AddStandardHedgingHandler`) only for idempotent reads with several
endpoints. Database retries come from the provider's execution strategy.

## Authentication and authorization

- **External OIDC provider**: the API validates JWT access tokens
  (`AddAuthentication().AddJwtBearer(...)` with `Authority` and `Audience` from
  configuration). It never issues tokens or stores passwords. Set
  `MapInboundClaims = false` to keep `sub` as is (the `UserId` audit actor).
- **Keycloak in development**, run by Aspire (`/dotnet:aspire`, the Keycloak
  hosting package is preview: say so). The API only knows a standard authority
  URL, so any OIDC provider works in production (Entra ID, Auth0, Okta,
  Keycloak, Zitadel).
- **Deny by default**: a fallback policy requiring an authenticated user
  (`AddAuthorizationBuilder().SetFallbackPolicy(...)`), `AllowAnonymous()` only
  where intended (health, OpenAPI in development).
- **Policies, not role checks in code**: one named policy per permission
  (`orders.write`), built from scopes or roles; resource-based checks through
  `IAuthorizationService` and authorization handlers.
- **BFF for SPAs**: a browser app never holds tokens. A BFF host (an ASP.NET
  Core project in this solution) signs the user in with OpenID Connect
  (authorization code + PKCE), keeps tokens server side, gives the browser a
  `__Host-` cookie (`HttpOnly`, `Secure`, `SameSite=Strict`), checks
  antiforgery on state-changing calls, and forwards API calls with the access
  token (YARP, MIT). Duende BFF is commercial: flag it, use it only on the
  user's explicit OK. The SPA itself is out of scope.
- Service-to-service calls use the client credentials flow, with tokens cached
  until shortly before expiry.
