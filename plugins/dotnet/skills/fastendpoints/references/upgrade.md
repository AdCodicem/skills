# Upgrading to FastEndpoints 9

Majors: v6 (2025-04), v7 (2025-07), v8 (2026-02), v9 (2026-11-11). Minors
also carry "minor breaking changes": read every release note between the
installed version and the target on GitHub (`FastEndpoints/FastEndpoints`
releases), not only the majors.

## Plan

1. Inventory: FastEndpoints packages and versions (all must match), target
   frameworks, OpenAPI package, custom `ResponseBuilder`, groups, job and event
   storage providers, custom command middleware, test project (xUnit version,
   Aspire tests).
2. **Retarget first**: v9 runs on `net10.0` and `net11.0` only; the generator
   needs the .NET 10+ SDK (Roslyn 5.0, Visual Studio 2026 18.0+). Upgrade the
   framework with the `migrate` skill, build and test, then upgrade
   FastEndpoints. On .NET 8/9, stay on 8.3 until the framework moves.
3. Go one major at a time when coming from v7 or older: fix, build, test, then
   the next.
4. Persistent stores (jobs, remote events, financial idempotency): drain or
   migrate data before deploying a version that changes their contract.
5. Present the list of changes to the user, flagging those visible to clients
   (OpenAPI document, error bodies, enum binding, routes), then apply.

## From v6 to v7

- Response methods moved to the `Send` property: `SendOkAsync(x)` becomes
  `Send.OkAsync(x)`, `SendNotFoundAsync()` becomes `Send.NotFoundAsync()`.
  Regex replace `(?<!\.)\bSend(?=[A-Z][A-Za-z]*Async\b)` with `Send.`, then
  `(?<!\.)\bSendAsync\b` with `Send.OkAsync`; calls that set a status code use
  `Send.ResponseAsync(...)`. Custom senders become extension methods on
  `IResponseSender`.
- Server-sent events: the `id:` field is now followed by a space, like
  `event:` and `data:`; check clients that parse the raw stream.

## From v7 to v8

- Job queues (8.0): providers implement `bool DistributedJobProcessingEnabled`
  (`false` for one instance); `GetNextBatchAsync` returns
  `Task<ICollection<TRecord>>` (materialize with `ToListAsync`); records gain
  `DequeueAfter`: let pending jobs finish before upgrading, or set it to
  `DateTime.MinValue` on existing rows.
- Remote event storage records need `Guid TrackingID`, mapped and persisted (8.1).
- `netstandard2.1` dropped from `FastEndpoints.Core` and the messaging cores
  (8.2): shared libraries target `net8.0`+.
- `EndpointDiscoveryOptions.SourceGeneratorDiscoveredTypes` removed (8.2):
  `AddFastEndpoints(DiscoveredTypes.All)`.
- Non-JSON binding rejects undefined enum values (8.2):
  `c.Binding.AllowUndefinedEnumValues = true` restores the old behavior.
- `FastEndpoints.Swagger`, `FastEndpoints.ClientGen` and
  `FastEndpoints.ClientGen.Kiota` are discontinued (bug fixes only, 8.2):
  plan the move to `FastEndpoints.OpenApi` and `FastEndpoints.OpenApi.Kiota`
  (.NET 10+).
- `FastEndpoints.Testing` needs xUnit v3 4.0 (8.3); on the .NET 10 SDK set
  `"test": { "runner": "Microsoft.Testing.Platform" }` in `global.json`.
- Complex form/query binding throws on nested collections such as
  `List<List<T>>` (8.3); they never bound before.

## From v8 to v9

| Change | Fix |
| --- | --- |
| Targets `net10.0` and `net11.0` only | Retarget before upgrading |
| `FastEndpoints.AspVersioning` is .NET 10 only | On `net11.0`, built-in route versioning (`Version(n)`), or keep that API on .NET 10 |
| `Group.Configure()` is no longer virtual | Call `Configure(prefix, ep => ...)` from the group constructor |
| `ProblemDetails.Errors` is `IReadOnlyCollection<Error>` | Materialize (`ToArray()`) when assigning in a custom `ResponseBuilder` |
| `Void` is a `readonly struct` | Drop `where TResult : class` constraints over `ICommand<TResult>` |
| `_test_url_cache_` route is opt-in | Aspire / out-of-process tests set `FastEndpoints__ExposeTestUrlCache=true` on the tested resource; never in production |
| OpenAPI 3.1 schema examples are `examples` arrays | Regenerate clients, update snapshot tests and custom transformers (`schema.Examples = [node]`) |
| Request examples no longer create endpoint-specific schemas | Regenerate clients; read examples from the operation's request body |
| Role names no longer emitted as OAuth2 scopes in `FastEndpoints.OpenApi` | Declare scopes with `AddAuth(..., globalScopeNames: [...])` |
| Singletons (validators, mappers, processors, event handlers) built from the root provider | Remove scoped constructor dependencies; use `Resolve<T>()` or a scope |
| Comma-separated names rejected for non-`[Flags]` enums | Send one value, or mark the enum `[Flags]` |
| `AddAuthenticationJwtBearer()` enables `SaveToken`; revocation checks query and cookie tokens after routing | Place `UseJwtRevocation<T>()` after `UseRouting()`; set `SaveToken = true` with a direct `AddJwtBearer()` |
| .NET 11 OpenAPI stack (Microsoft.OpenApi 3.x, OpenAPI 3.2, `QUERY` operations) | Check document consumers accept 3.2, or pin 3.1 through `ConfigureOpenApi` |

New in 9.0, worth adopting after the upgrade: `FinancialIdempotency()` for
payment-style endpoints, `DontVersion()`, status codes on
`Send.StreamAsync/BytesAsync/FileAsync`, FluentValidation rules documented on
query, route, header and cookie parameters, Remote Event Hub delivery
acknowledgements.

## Swagger to OpenAPI

When moving from `FastEndpoints.Swagger` to `FastEndpoints.OpenApi`:

| Swagger (NSwag) | OpenApi |
| --- | --- |
| `.SwaggerDocument(o => { o.DocumentSettings = s => { s.DocumentName = "v1"; s.Title = "..."; }; })` | `.OpenApiDocument(o => { o.DocumentName = "v1"; o.Title = "..."; })` |
| `app.UseSwaggerGen()` | `app.MapOpenApi()` (+ `MapScalarApiReference()` for a UI) |
| `/swagger/v1/swagger.json` | `/openapi/v1.json` |
| NSwag operation / schema processors | OpenAPI transformers through `o.ConfigureOpenApi` |
| Newtonsoft converters affecting the schema | `System.Text.Json` options and converters |
| `.SwaggerIgnore()` on a validator rule | Same name, `using FastEndpoints.OpenApi;` |
| `FastEndpoints.ClientGen.Kiota` | `FastEndpoints.OpenApi.Kiota` |

Diff the old and new documents (paths, schemas, security) before switching
clients over, and update URLs in gateways, docs and CI.

## Verify

- Clean build with all FastEndpoints packages on the same version.
- Full test suite, including Aspire and AOT test modes if the project has them.
- Run the app with `ASPNETCORE_ENVIRONMENT=Development` (scope validation on)
  to surface scoped services captured by singletons.
- Compare the OpenAPI document before and after; regenerate clients.
