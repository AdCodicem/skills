# Workflow: detection, questions, audit

## Detect before asking

| Question | Where the answer usually is |
| --- | --- |
| Project type | `Microsoft.NET.Sdk.Web` (web API), `Microsoft.NET.Sdk.Worker` or a `BackgroundService` host (worker), `<PackAsTool>true</PackAsTool>` or `OutputType Exe` with `System.CommandLine` (CLI), `<IsPackable>true</IsPackable>` or `PackageId` on a class library (NuGet library) |
| Target framework, SDK | `detect_target.py`, `global.json` |
| Tier | Inferred from the repository: what `/repo:init` set up (CodeQL, Scorecard, `docs/adr/` mean standard or complete) and the size of the solution (one project and no database is minimal, several modules or services is complete); ask when unsure |
| License | `LICENSE`, `PackageLicenseExpression` in `Directory.Build.props` |
| Architecture in use | Folder names (`Domain`, `Application`, `Infrastructure`, `Features`, `Modules`), project references, `docs/architecture.md`, `docs/adr/` |
| Database | EF Core provider packages, connection strings, Aspire resources, Testcontainers modules |
| Identity | `AddJwtBearer`, `AddOpenIdConnect`, `Authority` settings, a Keycloak resource |
| SPA client | A frontend folder, CORS settings, a `yarp` or BFF host |
| Existing conventions | Two or three existing endpoints, handlers and tests: follow them where they do not break a rule |

Ask the rest in **one** message, each question with the default you would
pick and why. Do not ask about anything this skill already decides (logging
stack, JSON library, test naming): state it in the plan instead.

## Project types

| Type | Template | Gets | Never gets |
| --- | --- | --- | --- |
| Web API | `dotnet new webapi` | Endpoints, OpenAPI, auth, problem details, health checks, rate limiting | Controllers by default, Razor, static files |
| Worker | `dotnet new worker` | `BackgroundService` hosts, `TimeProvider`, health checks, graceful shutdown, idempotent message handling | An HTTP stack beyond health endpoints |
| NuGet library | `dotnet new classlib` | A small public API, XML docs, `Microsoft.CodeAnalysis.PublicApiAnalyzers` added by `/repo:init`, multi-targeting only when consumers need it, no host dependencies | Logging providers, DI containers or configuration binding forced on consumers (offer an optional `AddXxx` extension in a separate package) |
| CLI | `dotnet new console` | `System.CommandLine`, exit codes, `--help`, `PackAsTool` when distributed as a .NET tool, Native AOT when startup matters | Aspire, a database unless the tool needs one |

A file-based app (`dotnet run app.cs`) is enough for a one-file script; say so
instead of creating a solution.

## Initialize: the plan message

One message, then wait for the user's OK:

1. Detected facts and the answers still needed.
2. Tier and architecture, with one sentence on why.
3. The tree of projects and folders to create.
4. Packages with the version resolved just now and their license.
5. What `/repo:init` must add, and what `/security:harden` should review later.

## Audit checklist

Run it read-only and report each finding with file, evidence and fix.

### License and supply chain

- Commercial or relicensed packages: MediatR 13+, AutoMapper 15+, MassTransit 9+,
  FluentAssertions 8+, Duende IdentityServer, other source-available packages
  ([libraries.md](libraries.md)).
- Packages with copyleft licenses incompatible with the project license.
- Pinned old versions, preview packages in production code, deprecated or
  vulnerable packages (`dotnet list package --outdated --vulnerable --deprecated`).

### Correctness

- `DateTime.Now`, `DateTime.UtcNow`, `DateTime` properties for instants,
  `Task.Delay` and timers not driven by `TimeProvider`.
- Newtonsoft.Json, or several `JsonSerializerOptions` instances created per call.
- Secrets in `appsettings*.json` or committed files; connection strings with passwords.
- State in memory or on the local disk in a service meant to scale out.
- `Database.Migrate()` at startup of a service with several replicas.
- `HttpClient` created per call, no resilience handler, retries on unsafe methods.
- Missing authorization: endpoints without a policy and no fallback policy.

### Outdated APIs

Swashbuckle-only OpenAPI on .NET 9+, `Startup.cs`,
`Aspire.AppHost.Sdk` and `AddProject` (Aspire 17), string-interpolated log calls,
`ILogger` extension calls in hot paths without `[LoggerMessage]`,
`IOptions` read in constructors of singletons that need reload.

### Structure

Dependency direction between layers or modules, features spread
across technical folders, domain logic in endpoints, primitive obsession on
identifiers and domain values, entities without audit fields, read queries that
track entities or load whole graphs.

### Tests

Missing projects for the tier, tests of private methods, real
third-party calls, clock-dependent tests, naming (`/dotnet:testing` review mode).

### Agent readiness

No `docs/architecture.md`, no architecture tests guarding the
layout (standard tier and up), missing or wrong build and test commands in
`CLAUDE.md` (a finding to hand to `/repo:init`, which owns that file), slow or flaky tests that make an agent's feedback loop unreliable.

## Update: the plan

- Small steps, each one building and passing the tests on its own; one commit
  per step when the user works with Git.
- Order: license and security risks, correctness, outdated APIs, structure, then style.
- Mark steps that change behavior, a public contract (routes, JSON shape,
  status codes, public API of a library) or the database schema, and say how
  each is migrated.
- Steps for repository files go to `/repo:init`, hardening to `/security:harden`.
- Change only what the user approves; report anything new found on the way
  instead of fixing it silently.
