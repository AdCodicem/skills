# Endpoints, binding, errors, OpenAPI, security

FastEndpoints 9 on .NET 10 and 11. Code uses `TimeProvider`, `DateTimeOffset`
and value objects as the plugin requires.

## Contents

- [Endpoint classes](#endpoint-classes)
- [Responses](#responses)
- [Groups and global configuration](#groups-and-global-configuration)
- [Request binding](#request-binding)
- [Value objects](#value-objects)
- [Validation](#validation)
- [Problem details and errors](#problem-details-and-errors)
- [HTTP QUERY](#http-query)
- [OpenAPI](#openapi)
- [Versioning](#versioning)
- [Security](#security)
- [Rate limiting and caching](#rate-limiting-and-caching)
- [Performance and AOT](#performance-and-aot)

## Endpoint classes

| Base class | When |
| --- | --- |
| `Endpoint<TRequest, TResponse>` | Request and response DTOs (the usual case; typed test helpers) |
| `Endpoint<TRequest>` | Request only (204, or any body) |
| `EndpointWithoutRequest<TResponse>` | No request DTO |
| `EndpointWithoutRequest` | Neither |
| `Ep.Req<TRequest>.Res<TResponse>` | Fluent equivalent of the above (`Ep.NoReq.NoRes`...) |

- `Configure()` declares verb and route (`Get`, `Post`, `Put`, `Patch`,
  `Delete`, `Query`, `Verbs(...)` + `Routes(...)`), group, security, summary,
  options. Attributes (`[HttpPost("/x")]`, `[Authorize]`, `[Group<T>]`) are the
  alternative: never both on one endpoint.
- `HandleAsync(req, ct)` sends with `Send.*`; `ExecuteAsync(req, ct)` returns
  the response DTO or a union of `TypedResults` instead.
- Endpoints are created per request: constructor injection of scoped services
  (`DbContext`) is fine there. Make them `sealed`.
- Folder per feature (vertical slice): endpoint, request, response, validator,
  mapper, summary side by side. Keep domain logic out of the endpoint when the
  domain is rich; the endpoint maps, calls and sends.

```csharp
public sealed class GetOrderEndpoint(OrdersDbContext db)
    : Endpoint<GetOrderRequest, Results<Ok<OrderResponse>, NotFound>>
{
    public override void Configure()
    {
        Get("/orders/{id}");
        Group<SalesGroup>();
        Policies("orders:read");
    }

    public override async Task<Results<Ok<OrderResponse>, NotFound>> ExecuteAsync(GetOrderRequest req, CancellationToken ct)
    {
        var order = await db.Orders.AsNoTracking().FirstOrDefaultAsync(o => o.Id == req.Id, ct);
        return order is null ? TypedResults.NotFound() : TypedResults.Ok(OrderResponse.From(order));
    }
}

public sealed class GetOrderRequest
{
    public OrderId Id { get; init; }                // value object bound from the route
}
```

## Responses

`Send.OkAsync`, `CreatedAtAsync<TEndpoint>(routeValues, body)`,
`AcceptedAtAsync<TEndpoint>`, `NoContentAsync`, `NotFoundAsync`,
`UnauthorizedAsync`, `ForbiddenAsync`, `ErrorsAsync` (current validation
failures, 400 by default), `ResultAsync(TypedResults.X())`, `StringAsync`,
`BytesAsync` / `FileAsync` / `StreamAsync` (status code overloads in 9.0),
`EventStreamAsync` (server-sent events, `StreamItem`), `RedirectAsync`,
`NotModifiedAsync` (8.0).

- Make the handler return `Task<Void>` and `return await Send.NotFoundAsync();`
  to stop after a conditional response.
- Assigning `Response` (or its properties) sends 200 automatically.
- `Send.*` methods take an optional `cancellation` argument: pass the handler
  token (`Send.OkAsync(response, cancellation: ct)`).

## Groups and global configuration

```csharp
public sealed class SalesGroup : Group
{
    public SalesGroup()
    {
        Configure("sales", ep =>                         // route prefix; v9: call it in the constructor
        {
            ep.Description(x => x.WithTags("Sales"));
            ep.Options(x => x.RequireRateLimiting("per-client"));
        });
    }
}

public sealed class Invoicing : SubGroup<SalesGroup>    // /sales/invoicing/...
{
    public Invoicing() => Configure("invoicing", ep => ep.Policies("invoices:read"));
}
```

- `Group.Configure()` is no longer overridable in v9: call it in the constructor.
- Cross-cutting rules for all endpoints: `c.Endpoints.Configurator = ep => ...`
  in `UseFastEndpoints`. `Roles`, `Policies`, `Permissions`, `Claims`, `Scopes`,
  `Tags`, `AuthSchemes`, processors **add up** with the endpoint's own calls.
- `c.Endpoints.RoutePrefix = "api"` prefixes every route; `RoutePrefixOverride`
  per endpoint.
- `Metadata(new MyMarker())` attaches objects the configurator can read.

## Request binding

Order (a later source overwrites an earlier one): JSON body, form fields, route
values, query string, claims (`[FromClaim]`), headers (`[FromHeader]`),
permissions (`[HasPermission]`).

- Pin a source with `[RouteParam]`, `[QueryParam]`, `[FormField]`,
  `[FromHeader]`, `[FromClaim]`, or exclude with `[DontBind(Source.QueryParam)]`.
- A `required` property bound from the route, query or a header needs its
  attribute (`[RouteParam] public required OrderId Id { get; init; }`), or the
  JSON deserializer reports it missing.
- `[FromClaim("sub")]` binds the caller's identity: never trust an id sent in
  the body for "the current user".
- `[FromBody]` on a property binds the whole JSON body to it (body plus route
  values in one DTO).
- Non-JSON sources bind types with a static `TryParse` or `IParsable<T>`;
  `c.Binding.ValueParserFor<T>(...)` registers a parser for a type you do not own.
- Enums from route, query, form, header or claim reject undefined values and
  (9.0) comma lists on non-`[Flags]` enums. `c.Binding.AllowUndefinedEnumValues = true`
  restores the old behavior; keep the strict default.
- Complex `[FromQuery]` / `[FromForm]` objects bind nested properties; nested
  collections of collections throw `NotSupportedException` (8.3).
- `AllowFileUploads()` for multipart; `MaxRequestBodySize(bytes)` per endpoint.

## Value objects

AdCodicem.ValueObjects types (see the `value-objects` skill) need no
FastEndpoints package:

- Route, query, header, form and claim values bind through the generated
  `IParsable<T>`: a value its rules reject fails binding with a 400 problem
  details naming the property.
- JSON bodies use the generated `System.Text.Json` converter: an invalid value
  is a 400 too.
- Validators keep cross-field and business rules; for a raw text member that
  must parse, `AdCodicem.ValueObjects.FluentValidation` gives
  `RuleFor(x => x.Iban).MustParseAs(typeof(Iban))` instead of restating length
  or pattern rules.
- OpenAPI: add the schema transformer of `AdCodicem.ValueObjects.OpenApi`
  through the FastEndpoints document options, so the value object appears as
  its underlying type with its rules:

  ```csharp
  builder.Services.AddFastEndpoints()
      .OpenApiDocument(o => o.ConfigureOpenApi = api => api.AddValueObjects());
  ```

- Responses expose value objects as their underlying value (the converter).

## Validation

```csharp
public sealed class CreateOrderValidator : Validator<CreateOrderRequest>
{
    public CreateOrderValidator()
    {
        RuleFor(x => x.Lines).NotEmpty();
        RuleForEach(x => x.Lines).ChildRules(line => line.RuleFor(l => l.Quantity).InclusiveBetween(1, 1000));
        RuleFor(x => x.DeliverAfter)
            .Must(value => value is null || value > Resolve<TimeProvider>().GetUtcNow())
            .WithMessage("The delivery date must be in the future.");
    }
}
```

- Discovered and registered automatically; one validator per request type
  (several: pick with `Validator<TValidator>()` in `Configure()`).
- Validators are singletons: no state, no scoped constructor parameters; call
  `Resolve<T>()` inside a rule for request-scoped services (same scope as the
  request).
- `AbstractValidator<T>` classes are only registered with
  `AddFastEndpoints(o => o.IncludeAbstractValidators = true)`.
- DataAnnotations work only with `c.Validation.EnableDataAnnotationsSupport = true`,
  and a FluentValidation validator wins when both exist. Pick one per endpoint.
- In the handler: `AddError(r => r.Email, "...")` then `ThrowIfAnyErrors()`,
  or `ThrowError("...", statusCode: 409)`. Deep in the domain:
  `ValidationContext<TRequest>.Instance.ThrowError(...)`.
- `DontThrowIfValidationFails()` runs the handler anyway and exposes
  `ValidationFailed` / `ValidationFailures`.
- The OpenAPI document reflects the rules (required, lengths, patterns, ranges)
  on bodies and, since 9.0, on query, route, header and cookie parameters.

## Problem details and errors

```csharp
app.UseDefaultExceptionHandler(useProblemDetails: true)
   .UseFastEndpoints(c => c.Errors.UseProblemDetails(o =>
   {
       o.IndicateErrorCode = true;          // FluentValidation error codes in each error
       o.TitleTransformer = pd => pd.Status switch
       {
           400 => "Validation failed",
           404 => "Not found",
           409 => "Conflict",
           _ => "One or more errors occurred",
       };
   }));
```

- Without `UseProblemDetails()`, validation failures answer the FastEndpoints
  shape `{ "StatusCode": 400, "Message": ..., "Errors": { ... } }`, which is not
  RFC 9457. With it: `application/problem+json`, `type`, `title`, `status`,
  `instance`, `traceId` and an `errors` array of `{ name, reason, code? }`.
- `UseDefaultExceptionHandler(useProblemDetails: true)` (8.2) logs unhandled
  exceptions and answers a 500 problem details. Silence
  `Microsoft.AspNetCore.Diagnostics.ExceptionHandlerMiddleware` logging to avoid
  duplicates. The ASP.NET Core `AddProblemDetails()` + `IExceptionHandler`
  pipeline also works and covers non-FastEndpoints routes.
- A custom `c.Errors.ResponseBuilder` must set
  `c.Errors.ProducesMetadataType` so OpenAPI documents the right 400 type, and
  materialize `ProblemDetails.Errors` (`IReadOnlyCollection<Error>` since 9.0).
- `ProblemDetails` in an `ExecuteAsync` union is `FastEndpoints.ProblemDetails`:
  `return new ProblemDetails(ValidationFailures);`.

## HTTP QUERY

RFC 10008 `QUERY` is safe and idempotent like `GET` but carries a body: use it
for reads whose criteria do not fit a query string.

```csharp
public sealed class SearchOrdersEndpoint(OrdersDbContext db)
    : Endpoint<SearchOrdersRequest, PagedResponse<OrderSummary>>
{
    public override void Configure()
    {
        Query("/orders");                      // or [HttpQuery("/orders")] or Verbs(Http.QUERY)
        Group<SalesGroup>();
        Policies("orders:read");
    }

    public override async Task HandleAsync(SearchOrdersRequest req, CancellationToken ct) { /* ... */ }
}
```

- Supported since FastEndpoints 8.2 on .NET 10 and 11; the body binds like
  `POST` and must be `application/json` (415 otherwise).
- OpenAPI: with `FastEndpoints.OpenApi` on `net11.0` (OpenAPI 3.2), `QUERY`
  operations appear in the document; on `net10.0` (OpenAPI 3.1) they are
  omitted. Check the client generator accepts 3.2.
- Clients, proxies and CDNs may not know the method yet: keep a `GET` with
  query parameters for simple criteria, and check intermediaries forward
  `QUERY`.
- Output caching does not apply as is: the default policy caches only
  `GET`/`HEAD`, and its cache key ignores the body. Caching `QUERY` responses
  needs a custom `IOutputCachePolicy` that varies by a hash of the body (and by
  the caller when authenticated).
- Tests: `QUERYAsync<TEndpoint, TRequest, TResponse>(...)`.

## OpenAPI

```csharp
builder.Services.AddFastEndpoints()
    .OpenApiDocument(o =>
    {
        o.DocumentName = "v1";
        o.Title = "Orders API";
        o.Version = "v1";
        o.ShortSchemaNames = true;
        o.AddAuth("oauth2", oauth2Scheme, globalScopeNames: ["orders:read"]);
    });
...
app.UseFastEndpoints(c => c.Endpoints.ShortNames = true);
app.MapOpenApi();                                       // /openapi/{documentName}.json
app.MapScalarApiReference(o => o.AddDocuments("v1"));  // Scalar.AspNetCore, if a UI is wanted
```

- `FastEndpoints.OpenApi` (8.2) is built on `Microsoft.AspNetCore.OpenApi`:
  OpenAPI 3.1 on .NET 10, 3.2 on .NET 11 (9.0). It has no UI.
- `FastEndpoints.Swagger` (NSwag + Newtonsoft) only gets bug fixes and will be
  deprecated: never add it to a new project; migrate on request (APIs are
  close: `SwaggerDocument` becomes `OpenApiDocument`, `UseSwaggerGen` becomes
  `MapOpenApi`, NSwag processors become OpenAPI transformers through
  `ConfigureOpenApi`).
- Never call `services.AddOpenApi()` for FastEndpoints documents.
- Inferred responses: 200 with a response type, 204 without, 400 with a
  validator, 401 when not anonymous, 403 when roles, claims, permissions or
  policies apply. Add others with `Description(b => b.ProducesProblemDetails(404))`,
  replace them with `clearDefaults: true`.
- Text: `Summary(s => { s.Summary = ...; s.Description = ...; s.ExampleRequest = ...; s.Responses[404] = ...; })`,
  a `Summary<TEndpoint>` class next to the endpoint, or XML comments
  (`<GenerateDocumentationFile>true</GenerateDocumentationFile>`).
- 9.0 changes: schema examples are `examples` arrays in 3.1, endpoint request
  examples stay on the operation, role names are no longer emitted as OAuth2
  scopes (declare them with `globalScopeNames`).
- Export at build time: `await app.ExportOpenApiDocsAndExitAsync("v1");` after
  `UseFastEndpoints()`, run with `--export-openapi-docs true` (and
  `--export-http-files true` for `.http` files). Kiota clients:
  `FastEndpoints.OpenApi.Kiota`.

## Versioning

Built-in route versioning works on .NET 10 and 11:

```csharp
app.UseFastEndpoints(c =>
{
    c.Versioning.Prefix = "v";
    c.Versioning.DefaultVersion = 1;
    c.Versioning.PrependToRoute = true;   // /api/v1/sales/orders instead of /api/sales/orders/v1
});

// endpoint
Version(2);                               // new class for the new contract; the old one stays
Version(1, deprecateAt: 3);
DontVersion();                            // 9.0: /health stays unversioned
```

- One OpenAPI document per release: `.OpenApiDocument(o => { o.DocumentName = "v2"; o.MaxEndpointVersion = 2; })`,
  or the release-version strategy (`o.ReleaseVersion = 2` and
  `Version(1).StartingRelease(2)`).
- `FastEndpoints.AspVersioning` (header or media-type versioning with
  `Asp.Versioning`) is **.NET 10 only** in v9: `Asp.Versioning.OpenApi` needs
  Microsoft.OpenApi 2.x, .NET 11 ships 3.x. On `net11.0` use route versioning,
  or stay on .NET 10 for that API until the integration catches up. Do not
  promise a date.

## Security

```csharp
// external OIDC provider: standard JwtBearer, policies in the authorization builder
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(o =>
    {
        o.Authority = builder.Configuration["Auth:Authority"];
        o.Audience = builder.Configuration["Auth:Audience"];
        o.MapInboundClaims = false;
    });
builder.Services.AddAuthorizationBuilder()
    .AddPolicy("orders:write", p => p.RequireAuthenticatedUser().RequireClaim("scope", "orders:write"));

// endpoint
Policies("orders:write");     // registered policy
Scopes("orders:write");       // any of the scopes ("scope" claim, space separated); ScopesAll for all
Permissions(Allow.Orders_Create);  // "permissions" claim; PermissionsAll for all
Roles("admin");               // "role" claim
AuthSchemes(JwtBearerDefaults.AuthenticationScheme);
```

- Endpoints require an authenticated user unless `AllowAnonymous()` (or
  `AllowAnonymous(Http.GET)` for one verb). The ASP.NET Core fallback policy
  still applies to non-FastEndpoints routes.
- Claim types: `c.Security.RoleClaimType`, `PermissionsClaimType`,
  `ScopeClaimType` (`"scp"` for Entra ID), `ScopeParser`.
- `FastEndpoints.Security` (`AddAuthenticationJwtBearer`, `JwtBearer.CreateToken`,
  refresh token service, `UseJwtRevocation<T>()`) is for tokens the API issues
  itself. With an external provider, do not issue tokens in the API. If you use
  revocation, place `UseJwtRevocation<T>()` after `UseRouting()` and set
  `SaveToken = true` on a direct `AddJwtBearer`.
- Permissions as constants: `FastEndpoints.Generator` generates an `Allow`
  class from `AccessControl("Orders_Create", Apply.ToThisEndpoint)`; the
  generated codes are hashes, stable while the names do not change.
- Form posts with cookies: `EnableAntiforgery()` per endpoint; on .NET 11 the
  framework CSRF protection applies too (`aspnetcore` skill).
- `FastEndpoints:ExposeTestUrlCache` maps a route listing every endpoint to
  anonymous callers: only for out-of-process test runs, never in production.

## Rate limiting and caching

```csharp
builder.Services.AddRateLimiter(o =>
{
    o.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    o.AddPolicy("per-client", ctx => RateLimitPartition.GetTokenBucketLimiter(
        ctx.User.FindFirst("sub")?.Value ?? ctx.Connection.RemoteIpAddress?.ToString() ?? "anonymous",
        _ => new TokenBucketRateLimiterOptions { TokenLimit = 100, TokensPerPeriod = 100, ReplenishmentPeriod = TimeSpan.FromMinutes(1) }));
});

// endpoint or group
Options(x => x.RequireRateLimiting("per-client"));
```

- `Throttle(hitLimit, durationSeconds, headerName)` counts per header value the
  client controls (or `X-Forwarded-For`): a client bypasses it by changing the
  header. Use it for fairness between well-behaved clients only.
- Output caching (server side): `Options(x => x.CacheOutput(p => p.Expire(...)))`
  with `AddOutputCache()` and `UseOutputCache()` before `UseFastEndpoints()`.
  The default policy only caches `GET`/`HEAD` 200 responses to
  unauthenticated requests without cookies: adding `VaryByValue` to it does
  not make an authenticated endpoint cacheable. For per-user caching, write a
  custom `IOutputCachePolicy` that enables caching for those requests and
  varies by the caller (`sub` claim), register it with
  `AddOutputCache(o => o.AddPolicy("per-user", new PerUserCachePolicy()))`, and
  use `CacheOutput("per-user")`. Never cache a response that depends on the
  caller without varying by it.
- `ResponseCache(seconds)` only writes `Cache-Control` headers for browsers and
  proxies (needs `UseResponseCaching()`).
- `Idempotency()` is an output cache policy: `AddFastEndpoints().AddIdempotency()`
  registers the output cache and the policy, it shares the store (use the
  Redis output cache store with several instances), and it needs
  `UseOutputCache()` before `UseFastEndpoints()`. Order: rate limiter, then
  output cache, so a replayed request still counts against the limit.

## Performance and AOT

- `c.Endpoints.Warmup()` (8.2) initializes validators, binders and mappers at
  startup; `app.Services.UseMessaging(o => o.Warmup())` and
  `app.UseJobQueues(o => o.Warmup())` for the buses.
- `FastEndpoints.Generator` replaces reflection discovery:
  `AddFastEndpoints(DiscoveredTypes.All)` (the `SourceGeneratorDiscoveredTypes`
  option was removed in 8.2), and `c.Binding.ReflectionCache.AddFromMyApp()`
  for source-generated reflection. It can also generate serializer contexts.
- Native AOT is supported since 8.0 (`dotnet new feaot` template); test the AOT
  build with `-p:NativeAotTestMode=true` (see [testing.md](testing.md)).
