---
name: fastendpoints
description: 'Write, review, adopt and upgrade ASP.NET Core APIs built with FastEndpoints 9 (REPR endpoint classes, Configure and HandleAsync, Send.OkAsync): when to choose it over Minimal APIs and its trade-offs, vertical slices, groups, binding with value objects, FluentValidation, RFC 9457 problem details, JWT and policy authorization, FastEndpoints.OpenApi instead of the NSwag-based Swagger package, versioning, HTTP QUERY, Idempotency and FinancialIdempotency, event and command bus, job queues with an EF Core storage provider, rate limiting and output caching, AppFixture tests, and the v7/v8 to v9 breaking changes. Use when a project references FastEndpoints or the user names it; otherwise Minimal APIs stay the default (aspnetcore skill). Example requests: "add a FastEndpoints endpoint to create an order", "upgrade FastEndpoints to v9", "should we use FastEndpoints?", "migre cette API vers FastEndpoints 9".'
metadata:
  surfaces: claude-code
---

# FastEndpoints 9

Write FastEndpoints code with the v9 surface, which differs a lot from what
older examples show. FastEndpoints 9.0.0 (2026-11-11, MIT) targets `net10.0`
and `net11.0` only. **Minimal APIs remain the default of this plugin**: use
FastEndpoints when the project already references it or the user asks for it.
Otherwise write Minimal APIs with the `aspnetcore` skill, and never propose a
switch on your own.

## When to choose it

FastEndpoints is a library on top of ASP.NET Core routing. Pick it, on request,
when the team wants what it adds:

- **REPR enforced by the framework**: one class per endpoint with its request,
  response, validator, mapper and OpenAPI summary next to it, discovered
  automatically. Minimal APIs can follow the same layout, but nothing enforces it.
- **Batteries**: job queues with persistence, an event bus and a command bus,
  request-fingerprint and financial (Stripe-style) idempotency, release-group
  route versioning, typed "routeless" test helpers.

State the trade-offs before adopting it, or when asked to compare:

- **Breaking majors come often**: v6 in 2025-04, v7 in 2025-07, v8 in
  2026-02, v9 in 2026-11, and minors carry small breaking changes too. Each
  major needs a migration ([references/upgrade.md](references/upgrade.md)).
- **One lead maintainer**, and release notes asking for sponsorship (v8 warned
  of a possible bug-fix-only mode). Weigh that for a long-lived codebase.
- **FluentValidation is a hard dependency** (12.2.0, Apache-2.0), next to the
  built-in validation of ASP.NET Core 10/11.
- **Lock-in**: `Configure()`, `Send.*`, groups and processors are its own
  idioms; leaving means rewriting every endpoint.
- **.NET 10+ only**, and some integrations lag: `FastEndpoints.AspVersioning`
  is .NET 10 only, the NSwag-based packages are discontinued.

When asked to migrate a Minimal API project to FastEndpoints, list these costs
and the endpoints affected first, and migrate after agreement.

When the whole solution is being created or brought up to date, `solution`
(`/dotnet:solution`) decides the API style, the architecture and the
cross-cutting setup; this skill then writes the FastEndpoints part.

## Before writing code

1. **Detect the target** (use `python` if `python3` is missing):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/csharp/scripts/detect_target.py" <path>
   ```

2. **Read the FastEndpoints setup**: package versions (`*.csproj` or
   `Directory.Packages.props`), the OpenAPI package (`FastEndpoints.OpenApi` or
   `FastEndpoints.Swagger`), `UseFastEndpoints(...)` options (error format,
   versioning, serializer), authentication, folder layout, test project. Below
   v9 and no upgrade asked: write code for the installed version and mention
   the upgrade.
3. **Load the reference you need**:
   - [references/endpoints.md](references/endpoints.md): endpoint shape, groups, binding and value objects, validation, problem details, OpenAPI, versioning, QUERY, security, caching and rate limiting.
   - [references/messaging.md](references/messaging.md): events, command bus, job queues with an EF Core storage provider, HTTP and financial idempotency.
   - [references/testing.md](references/testing.md): `AppFixture`, `TestBase`, routeless helpers, unit tests, with the `testing` skill conventions.
   - [references/upgrade.md](references/upgrade.md): breaking changes from v7 and v8 to v9.
4. **When an API looks uncertain**, check the documentation
   (fast-endpoints.com, source in the `FastEndpoints/Documentation` repository)
   or the GitHub release notes: the surface changes with every minor.

## Packages (2026-11-30)

| Package | Version | Use |
| --- | --- | --- |
| `FastEndpoints` | 9.0.0 | Core; brings `FastEndpoints.Messaging`, `FastEndpoints.JobQueues`, FluentValidation 12.2.0 |
| `FastEndpoints.OpenApi` | 9.0.0 | OpenAPI on `Microsoft.AspNetCore.OpenApi` (11.0.0 on `net11.0`: OpenAPI 3.2 and `QUERY`) |
| `FastEndpoints.Security` | 9.0.0 | JWT and cookie helpers for tokens the app issues itself |
| `FastEndpoints.Generator` | 9.0.0 | Source-generated discovery and access control lists (needs the .NET 10+ SDK) |
| `FastEndpoints.Testing` | 9.0.0 | `AppFixture`, `TestBase`; requires xUnit v3 4.x |
| `FastEndpoints.AspVersioning` | 9.0.0 | `Asp.Versioning` integration, **`net10.0` only** |
| `FastEndpoints.Swagger` | 9.0.0 | Legacy NSwag/Newtonsoft documents: bug fixes only, never for new code |

Check nuget.org for newer versions before pinning (a 9.1 is in beta).

## Startup

The order matters: exception handler, authentication, authorization, rate
limiter, output cache, then FastEndpoints.

```csharp
var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton(TimeProvider.System);
builder.Services
    .AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(o =>
    {
        o.Authority = builder.Configuration["Auth:Authority"]; // external OIDC provider
        o.Audience = builder.Configuration["Auth:Audience"];
    });
builder.Services.AddAuthorizationBuilder()
    .AddPolicy("orders:write", p => p.RequireAuthenticatedUser().RequireClaim("scope", "orders:write"));
builder.Services.AddRateLimiter(o => o.AddTokenBucketLimiter("per-client", l => { /* ... */ }));
builder.Services.AddOutputCache();
builder.Services.AddFastEndpoints()
    .AddIdempotency()                          // only if endpoints call Idempotency(): registers its output cache policy
    .OpenApiDocument(o => { o.DocumentName = "v1"; o.Title = "Orders API"; o.ShortSchemaNames = true; });

var app = builder.Build();
app.UseDefaultExceptionHandler(useProblemDetails: true)
   .UseAuthentication()
   .UseAuthorization()
   .UseRateLimiter()
   .UseOutputCache()
   .UseFastEndpoints(c =>
   {
       c.Errors.UseProblemDetails();          // RFC 9457 instead of the FastEndpoints error shape
       c.Endpoints.RoutePrefix = "api";
   });
app.MapOpenApi();                              // /openapi/v1.json
app.Run();
```

## Endpoint shape

One folder per feature (vertical slice), one class per endpoint, request and
response DTOs, validator and summary next to it:

```text
Features/Sales/
├── SalesGroup.cs
├── CreateOrder/   Endpoint.cs  Request.cs  Response.cs  Validator.cs  Summary.cs
└── GetOrder/      Endpoint.cs  Request.cs  Response.cs
```

```csharp
public sealed class CreateOrderEndpoint(OrdersDbContext db, TimeProvider time)
    : Endpoint<CreateOrderRequest, CreateOrderResponse>
{
    public override void Configure()
    {
        Post("/orders");
        Group<SalesGroup>();                  // route prefix "sales", tags, shared settings
        Policies("orders:write");
    }

    public override async Task HandleAsync(CreateOrderRequest req, CancellationToken ct)
    {
        var order = Order.Create(req.CustomerId, req.Lines, time.GetUtcNow());
        db.Orders.Add(order);
        await db.SaveChangesAsync(ct);
        await Send.CreatedAtAsync<GetOrderEndpoint>(
            new { id = order.Id }, new CreateOrderResponse(order.Id, order.CreatedAt), cancellation: ct);
    }
}
```

Details, union-type handlers and every send method:
[references/endpoints.md](references/endpoints.md).

## Rules

- **Change only what the task needs**, in the style of the surrounding
  endpoints. Mention outdated patterns, rewrite them only when asked.
- **REST**: plural nouns, `GET` reads, `POST` creates (201 with `Location`
  through `Send.CreatedAtAsync<TEndpoint>`), `PUT`/`PATCH` update, `DELETE`
  removes (204), 404 for a missing resource, 409 for a conflict. A read whose
  criteria need a body is a `QUERY` endpoint (RFC 10008), not a `POST /search`.
- **Problem details everywhere**: `c.Errors.UseProblemDetails()` and
  `UseDefaultExceptionHandler(useProblemDetails: true)`. The default
  FastEndpoints error body (`StatusCode`, `Message`, `Errors`) is **not**
  RFC 9457; switching an existing API changes its contract, so ask first there.
- **Validation** with a `Validator<TRequest>` (FluentValidation), discovered
  automatically; business errors with `AddError` + `ThrowIfAnyErrors()` or
  `ThrowError(...)`. Do not restate rules a value object already enforces.
- **Value objects against primitive obsession**: request DTOs, route values and
  responses may use AdCodicem.ValueObjects types; route, query, header and
  claim values bind through their `IParsable<T>`, the JSON body through their
  generated converter. See the `value-objects` skill.
- **Time**: inject `TimeProvider`, use `DateTimeOffset` in DTOs and the domain.
  Job queue records are the exception (`DateTime` UTC is the library contract):
  convert at that edge.
- **Singletons**: validators, mappers, processors and event handlers are built
  once from the root provider. Never inject a scoped service (a `DbContext`)
  in their constructor: v9 throws when scope validation is on, production
  silently shares it. Use `Resolve<T>()` inside the rule or handler, or a scope.
- **Security**: endpoints are secure by default; call `AllowAnonymous()` only
  on purpose. External OIDC/JWT through the standard `AddJwtBearer`
  (`FastEndpoints.Security` is for tokens the app signs). Authorize with
  `Policies()`, `Scopes()`, `Permissions()`, `Roles()`. Never set
  `FastEndpoints:ExposeTestUrlCache` outside a test run.
- **Rate limiting**: the ASP.NET Core rate limiter via
  `Options(x => x.RequireRateLimiting("policy"))`. `Throttle()` keys on a
  header the client chooses: fairness only, never protection.
- **Idempotency**: `Idempotency()` replays cached responses through the output
  cache middleware (register it with `AddIdempotency()`); `FinancialIdempotency()` reserves keys for payment-style
  endpoints. Never both on one endpoint ([references/messaging.md](references/messaging.md)).
- **OpenAPI**: `FastEndpoints.OpenApi` + `OpenApiDocument()` + `MapOpenApi()`,
  never `services.AddOpenApi()` for FastEndpoints documents. A UI (Scalar) is a
  separate package.
- **Observability**: FastEndpoints endpoints are ASP.NET Core endpoints; set up
  OpenTelemetry as the `aspnetcore` skill says.

## Use this, not that

| Instead of | Prefer | Since |
| --- | --- | --- |
| `SendOkAsync(...)`, `SendNotFoundAsync()` on the endpoint | `Send.OkAsync(...)`, `Send.NotFoundAsync()` | 7.0 |
| `FastEndpoints.Swagger`, `SwaggerDocument()`, `UseSwaggerGen()` | `FastEndpoints.OpenApi`, `OpenApiDocument()`, `MapOpenApi()`, Scalar | 8.2 (3.2 on .NET 11 in 9.0) |
| `services.AddOpenApi()` for FastEndpoints routes | `.OpenApiDocument(...)`, which wires the FastEndpoints transformers | 8.2 |
| Default `ErrorResponse` body | `c.Errors.UseProblemDetails()` | long-standing |
| `Throttle()` as protection | `RequireRateLimiting("policy")` with `AddRateLimiter` | long-standing |
| Overriding `Group.Configure()` | Calling `Configure(prefix, ep => ...)` in the group constructor | 9.0 |
| `FastEndpoints.AspVersioning` on `net11.0` | Built-in `Version(n)` route versioning | 9.0 |
| `POST /orders/search` for a read with a body | `Query("/orders")` (QUERY method) | 8.2 (documented on .NET 11) |
| Hand-made `Idempotency-Key` cache | `Idempotency()`, or `FinancialIdempotency()` for payments | long-standing / 9.0 |
| A `BackgroundService` polling a jobs table | `QueueJobAsync()` with a storage provider | long-standing |
| `DateTime.UtcNow` in handlers | `TimeProvider.GetUtcNow()` | .NET 8 |
| Shouldly and FakeItEasy from the FastEndpoints docs | AwesomeAssertions and NSubstitute (`testing` skill) | n/a |
| `Route<int>("id")` in the handler | A request DTO property bound from the route | long-standing |

## Modes

- **Writing code**: follow the rules above and the reference for the feature.
- **Review**: security first (anonymous endpoints, missing policies, test URL
  cache exposure, `Throttle()` used as protection, scoped services captured by
  singletons), then error contract and REST semantics, then outdated APIs.
- **Choosing or migrating**: compare with Minimal APIs using the trade-offs
  above; migrate endpoint by endpoint after agreement, keeping routes, status
  codes and the error contract unless the user agrees to change them.
- **Upgrade**: follow [references/upgrade.md](references/upgrade.md), and the
  `migrate` skill for the framework itself.

## Verify

- `dotnet build` without new warnings, then the tests (`AppFixture` tests from
  [references/testing.md](references/testing.md)).
- Run the app and call new endpoints: an invalid payload must answer 400 with
  `application/problem+json`, an anonymous call 401, a missing resource 404.
- Fetch `/openapi/v1.json`: the operations, their 400/401/403 responses and the
  validator constraints are there; on `net11.0` the document is 3.2 and lists
  `QUERY` operations.
