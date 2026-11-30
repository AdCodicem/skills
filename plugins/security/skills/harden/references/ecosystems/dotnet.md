# .NET module

ASP.NET Core APIs and web applications, workers, EF Core. Written against
.NET 10 (LTS) and .NET 11; check the target framework (`target_frameworks`)
before using an API marked with a version. When `dotnet:aspnetcore` is
installed, use it to write the endpoint and middleware code of a fix.

Resolve every package version at run time (`dotnet package search <id>
--exact-match` or nuget.org); never write one from memory.

## Detection

`detect.py` reports under `ecosystems.dotnet`: the projects and solutions,
the web projects (`Microsoft.NET.Sdk.Web`), the target frameworks, the
packages (`PackageReference` and central `PackageVersion`), and `signals`:

| Signal | Meaning |
| --- | --- |
| `jwt-bearer`, `openid-connect`, `cookie-auth`, `identity`, `passkeys` | Authentication schemes in use |
| `fallback-policy`, `authorization-policies`, `allow-anonymous` | Authorization setup |
| `forwarded-headers`, `hsts`, `https-redirection` | Proxy and transport |
| `cors`, `antiforgery`, `security-headers` | Browser protections |
| `rate-limiting`, `kestrel-limits`, `request-timeouts` | Resource limits |
| `data-protection`, `data-protection-persisted`, `data-protection-key-encryption` | Key ring |
| `redaction`, `exception-handler`, `health-checks`, `json-strict` | Logging, errors, input |
| `analysis-mode-security`, `warnings-as-errors`, `nuget-audit-*`, `package-source-mapping`, `container-*` | Build settings |

## Controls by area

### Authentication and session

**JWT bearer** for APIs. `AddJwtBearer` binds the configuration section
`Authentication:Schemes:Bearer`; keep the values there so they differ per
environment, and never turn a validation off:

```csharp
builder.Services.AddAuthentication().AddJwtBearer(options =>
{
    options.MapInboundClaims = false;                   // keep "sub", "scope", "roles" as issued
    options.TokenValidationParameters.ClockSkew = TimeSpan.FromMinutes(1);
});
```

```json
{
  "Authentication": {
    "Schemes": {
      "Bearer": {
        "Authority": "https://idp.example.com/realms/orders",
        "ValidAudiences": [ "orders-api" ]
      }
    }
  }
}
```

The handler validates signature (keys from the authority's discovery
document), issuer, audience and lifetime by default
([JWT bearer](https://learn.microsoft.com/aspnet/core/security/authentication/configure-jwt-bearer-authentication)).
Findings `jwt-audience-not-validated`, `jwt-audience-not-configured` and
`jwt-audience-empty` mean any token the provider issued for another client is
accepted: register the API as an audience in the provider (Keycloak: an
audience mapper on the client scope) and set `ValidAudiences`.
`RequireHttpsMetadata = false` is acceptable only for a local Keycloak in
development, behind an environment check.

**Cookies and OIDC** for server-rendered applications and the BFF:
`AddOpenIdConnect` with the authorization code flow and PKCE (the default),
`SaveTokens` only on the server, cookie options `SecurePolicy = Always`,
`HttpOnly = true`, `SameSite = Lax`, a `__Host-` cookie name, sliding and
absolute expiration. Since ASP.NET Core 10, cookie authentication answers
401 and 403 to API endpoints instead of redirecting.

**Antiforgery**: ASP.NET Core 11 adds automatic CSRF protection based on
`Sec-Fetch-Site` and `Origin` for endpoints that bind forms; token-based
antiforgery (`AddAntiforgery`, `UseAntiforgery`) stays for older browsers and
defense in depth. `DisableAntiforgery()` only for endpoints called by
non-browser clients without cookies (webhooks with their own signature).

**ASP.NET Core Identity**, when the application owns accounts: the default
`PasswordHasher` is PBKDF2 with HMAC-SHA512 and 100,000 iterations
(`PasswordHasherOptions.IterationCount`); raise it when sign-in latency
allows ([Identity configuration](https://learn.microsoft.com/aspnet/core/security/authentication/identity-configuration)).
Turn on lockout (`Lockout.AllowedForNewUsers`, `MaxFailedAccessAttempts`),
`RequireConfirmedAccount`, and prefer a breached-password check over
composition rules. Passkeys (ASP.NET Core 10): `IdentitySchemaVersions.Version3`,
and set `IdentityPasskeyOptions.ServerDomain` explicitly so the relying party
id does not come from the `Host` header
([passkeys](https://learn.microsoft.com/aspnet/core/security/authentication/passkeys/)).

### Authorization

Deny by default with a fallback policy, then mark the intended exceptions:

```csharp
builder.Services.AddAuthorizationBuilder()
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build())
    .AddPolicy("orders:write", p => p.RequireClaim("scope", "orders:write"));

app.MapHealthChecks("/healthz").AllowAnonymous();
```

The fallback applies to endpoints without any authorization metadata; it is
the `no-fallback-policy` finding when missing. Object-level checks go in the
query (`Where(o => o.Id == id && o.CustomerId == userId)`) or in
resource-based authorization (`IAuthorizationService.AuthorizeAsync(user,
resource, requirement)`). Multi-tenant data: an EF Core global query filter
on the tenant id (named query filters since EF Core 10), with a test that a
query from another tenant returns nothing.

### Input validation and output encoding

- Minimal APIs validate request models with data annotations since ASP.NET
  Core 10 (`builder.Services.AddValidation()`); FluentValidation or the
  framework's validation for richer rules.
- **Strict JSON** (.NET 10): `JsonSerializerOptions.Strict` is a read-only
  preset that disallows unmapped members (`JsonUnmappedMemberHandling.Disallow`)
  and duplicate properties (`AllowDuplicateProperties = false`), keeps
  case-sensitive binding, and turns on `RespectNullableAnnotations` and
  `RespectRequiredConstructorParameters` (a `null` for a non-nullable property
  or a missing constructor parameter is rejected)
  ([what's new](https://learn.microsoft.com/dotnet/core/whats-new/dotnet-10/libraries#strict-json-serialization-options)).
  The HTTP options start from the web defaults (case-insensitive): copy the
  settings onto them, after checking clients send no extra properties and no
  `null` for non-nullable members:

  ```csharp
  builder.Services.ConfigureHttpJsonOptions(o =>
  {
      o.SerializerOptions.UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow;
      o.SerializerOptions.AllowDuplicateProperties = false;
      o.SerializerOptions.PropertyNameCaseInsensitive = false;
      o.SerializerOptions.RespectNullableAnnotations = true;
      o.SerializerOptions.RespectRequiredConstructorParameters = true;
  });
  ```

  For direct serializer calls, `new JsonSerializerOptions(JsonSerializerOptions.Strict)`.
- **EF Core raw SQL**: `FromSql`, `SqlQuery` and `ExecuteSql` take an
  interpolated string and parameterize it; `FromSqlRaw`, `SqlQueryRaw` and
  `ExecuteSqlRaw` with interpolation or concatenation are injections
  (`raw-sql-interpolated`). Dynamic identifiers (column names) come from an
  allow list.
- No `BinaryFormatter` (removed from .NET 9), no Newtonsoft.Json
  `TypeNameHandling` other than `None` on untrusted data.
- Razor encodes by default; `Html.Raw` and `MarkupString` only on sanitized
  HTML. Local redirects with `Results.LocalRedirect` or `Url.IsLocalUrl`.

### Secrets

- Development: user secrets (`dotnet user-secrets`), never
  `appsettings.Development.json` for real credentials.
- Production, behind `IConfiguration` so code does not change per cloud:
  Azure Key Vault (`Azure.Extensions.AspNetCore.Configuration.Secrets`,
  `AddAzureKeyVault` with `DefaultAzureCredential` or a managed identity),
  AWS Secrets Manager or Parameter Store (the AWS configuration extensions),
  or environment variables and mounted files injected by the platform
  (`AddKeyPerFile` for Kubernetes secret volumes).
- Prefer no secret: Entra ID authentication for Azure SQL, PostgreSQL and
  Storage through `DefaultAzureCredential`, IAM authentication on AWS.

### HTTP security headers and CORS

- **HSTS**: `app.UseHsts()` outside development, with
  `AddHsts(o => { o.MaxAge = TimeSpan.FromDays(365); o.IncludeSubDomains = true; })`;
  `UseHttpsRedirection()` when Kestrel or the proxy serves HTTP.
- **Headers**: `NetEscapades.AspNetCore.SecurityHeaders` (MIT) sets CSP,
  `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`,
  cross-origin policies and removes `Server`, with nonce support for CSP;
  or a small middleware that sets the table of
  [headers](../areas/headers.md) when only APIs are served. Remove the
  `Server` header with `builder.WebHost.ConfigureKestrel(o => o.AddServerHeader = false)`.
- **CORS**: a named policy with `WithOrigins(configuredOrigins)`, explicit
  methods and headers, `AllowCredentials()` only with explicit origins; never
  `AllowAnyOrigin` or `SetIsOriginAllowed(_ => true)`.

### Cryptography and data protection

- Application-level protection (cookies, antiforgery, `IDataProtector` for
  tokens) uses the **Data Protection** key ring. With more than one instance,
  or containers that restart, the key ring must be **persisted, shared and
  encrypted at rest**, with the same application name everywhere
  ([configuration](https://learn.microsoft.com/aspnet/core/security/data-protection/configuration/overview),
  [key storage providers](https://learn.microsoft.com/aspnet/core/security/data-protection/implementation/key-storage-providers)):

  ```csharp
  builder.Services.AddDataProtection()
      .SetApplicationName("orders")
      .PersistKeysToAzureBlobStorage(blobUri, credential)        // or PersistKeysToStackExchangeRedis, PersistKeysToDbContext
      .ProtectKeysWithAzureKeyVault(keyUri, credential);         // or ProtectKeysWithCertificate
  ```

  Without persistence, each instance has its own keys: users are signed out
  on every restart and requests fail across instances. On AWS, the SSM
  Parameter Store provider; elsewhere Redis or the database, encrypted with a
  certificate.
- Random tokens: `RandomNumberGenerator.GetBytes` or `GetHexString`; never
  `Random`. Constant-time comparison: `CryptographicOperations.FixedTimeEquals`.
- `MD5` and `SHA1` (`weak-hash`) only for non-security purposes; SHA-256 or
  HMAC-SHA-256 otherwise.

### Error handling and logging

- `builder.Services.AddProblemDetails()` and `app.UseExceptionHandler()`;
  `UseDeveloperExceptionPage` only in development (the default templates
  rely on the environment; check custom code).
- **Redaction**: classify data with `DataClassification` attributes from
  `Microsoft.Extensions.Compliance.Classification`, register redactors with
  `builder.Services.AddRedaction(...)` (`Microsoft.Extensions.Compliance.Redaction`:
  `ErasingRedactor`; `HmacRedactor` for correlatable pseudonyms is
  experimental, diagnostic EXTEXP0002, so suppress that warning with a comment
  saying why or use a stable redactor) and enable
  them in logging with `builder.Logging.EnableRedaction()`
  (`Microsoft.Extensions.Telemetry`); HTTP logging uses
  `AddHttpLoggingRedaction`
  ([data redaction](https://learn.microsoft.com/dotnet/core/extensions/data-redaction)).
- Log through `[LoggerMessage]` source-generated methods with classified
  parameters; never log `Authorization` headers, cookies or bodies of
  authentication endpoints.
- Security events with stable `EventId`s in the authentication events
  (`JwtBearerEvents.OnAuthenticationFailed`, `OnForbidden`) and in
  authorization failures.

### Rate limiting and abuse

- `builder.Services.AddRateLimiter(...)` with `RejectionStatusCode = 429`, a
  global limiter partitioned by user id or client IP, and stricter named
  policies on sign-in and expensive endpoints (`RequireRateLimiting`). The
  built-in limiter is per instance: divide the limits by the instance count,
  or limit at the gateway, for distributed applications.
- **Kestrel limits** (defaults: 30,000,000-byte request body, 32 KB of
  request headers, 100 headers, 30-second header timeout): lower
  `MaxRequestBodySize` globally or per endpoint (`[RequestSizeLimit]`,
  `IHttpMaxRequestBodySizeFeature`), never set it to `null`
  (`unlimited-request-body`); form and multipart limits through `FormOptions`
  ([Kestrel limits](https://learn.microsoft.com/aspnet/core/fundamentals/servers/kestrel/options)).
- Request timeouts: `AddRequestTimeouts` and `UseRequestTimeouts`; outgoing
  calls through `IHttpClientFactory` with `Microsoft.Extensions.Http.Resilience`
  (timeouts, circuit breaker).

### File upload

- Stream large files (`MultipartReader`) instead of buffering `IFormFile`;
  set `FormOptions.MultipartBodyLengthLimit` and the endpoint's request size
  limit; generate the stored name (`Path.GetRandomFileName()`), never
  `Path.Combine(root, file.FileName)`
  ([file uploads](https://learn.microsoft.com/aspnet/core/mvc/models/file-uploads)).

### SSRF

- User-influenced fetching through one named `HttpClient` whose
  `SocketsHttpHandler.ConnectCallback` resolves the host and refuses
  loopback, private, link-local and unique-local addresses before connecting,
  with `AllowAutoRedirect = false`, a timeout and a response size cap.

### Containers

- Runtime image: the **chiseled** variant of `mcr.microsoft.com/dotnet/aspnet`
  (or `runtime`, `runtime-deps` for self-contained apps): no shell, no package
  manager, non-root `app` user by default; the `-extra` variant when ICU or
  time zone data is needed. Resolve the tag of the current Ubuntu LTS at run
  time ([container images](https://learn.microsoft.com/dotnet/core/docker/container-images)).
- Non-chiseled .NET images (8 and later) define the non-root `app` user
  (`APP_UID`) but run as root unless the Dockerfile says `USER $APP_UID`.
  They listen on port 8080 by default, so no capability is needed for a low
  port.
- SDK container publishing (`dotnet publish -t:PublishContainer`) builds
  without a Dockerfile: `ContainerFamily` selects the chiseled flavor and
  `ContainerUser` the user.
- `DOTNET_EnableDiagnostics=0` in production images removes the diagnostic
  IPC and debugger endpoints when they are not used.

### Deployment and runtime

- **Forwarded headers**: enable only behind a proxy, with the proxy's
  network in `KnownIPNetworks` (.NET 10 and later, where `KnownNetworks` is
  obsolete, ASPDEPR005; on .NET 8 and 9 `KnownNetworks` is the right
  property) or its addresses in `KnownProxies`, before `UseHsts` and
  authentication:

  ```csharp
  builder.Services.Configure<ForwardedHeadersOptions>(o =>
  {
      o.ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto;
      o.KnownIPNetworks.Add(System.Net.IPNetwork.Parse("10.0.0.0/16"));   // the proxy subnet, from configuration
  });
  app.UseForwardedHeaders();
  ```

  `ASPNETCORE_FORWARDEDHEADERS_ENABLED=true` clears both lists and trusts
  every upstream address (`forwarded-headers-env-trust-all`); so do
  `KnownIPNetworks.Clear()` and `KnownProxies.Clear()` (`forwarded-headers-trust-all`)
  ([Kestrel security considerations](https://learn.microsoft.com/aspnet/core/fundamentals/servers/kestrel/security-considerations),
  [proxies](https://learn.microsoft.com/aspnet/core/host-and-deploy/proxy-load-balancer)).
- **Host filtering**: `AllowedHosts` set to the real host names, not `*`,
  when Kestrel is at the edge or passkeys are used.
- **EF Core least privilege**: the application connects with a user that has
  data rights only on its schema; migrations run as a bundle
  (`dotnet ef migrations bundle`) in a one-shot job with a separate identity
  that has DDL rights. Prefer token authentication to the database over a
  password.

### Dependencies and build (verify only, `/repo:init` owns them)

Never edit these files; report each gap under **Verify with /repo:init**
(.NET module).

- `<AnalysisModeSecurity>All</AnalysisModeSecurity>` with warnings as errors
  in `Directory.Build.props`: the CA5xxx security rules fail the build.
- NuGet audit on (`NuGetAudit` not `false`; `NuGetAuditMode` `all` is the
  default for `net10.0` and later), package source mapping in `nuget.config`,
  central package management. Gaps go to `/repo:init` (.NET module).

## Verify

```bash
dotnet build -warnaserror            # security rules apply when /repo:init turned them on
dotnet test
dotnet list package --vulnerable --include-transitive
```

Then, against a local run (`dotnet run` or the container):

- `curl -sI https://localhost:<port>/` shows the headers of the
  [headers](../areas/headers.md) table, no `Server` header;
- a request without a token to a protected endpoint returns 401, with a
  token for another audience 401, with a valid token lacking the scope 403;
- integration tests with `WebApplicationFactory` cover the same cases, and
  generate tokens with `dotnet user-jwts` or a test signing key registered
  only in the test host.

## Pitfalls

- `UseForwardedHeaders` after `UseHsts`, authentication or the rate limiter:
  those see the proxy's address and scheme.
- `UseCors` must run after routing and before authorization, or preflight
  requests fail or skip the policy.
- `AllowAnonymous` on a route group silently overrides the fallback policy
  for every endpoint in the group.
- A Data Protection key ring in a container's filesystem is lost on restart
  and differs per replica.
- `ValidateAudience = false` copied from a tutorial "to make Keycloak work":
  the fix is the audience mapper in Keycloak.
- `IFormFile.FileName` is attacker-controlled; `Path.Combine` with an
  absolute or `..` file name escapes the folder.
