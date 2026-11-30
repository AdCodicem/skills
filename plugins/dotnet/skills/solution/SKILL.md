---
name: solution
description: 'Initialize a .NET solution, or audit and update an existing one, to the current state of the art for web APIs, workers, NuGet libraries and CLI tools (no UI apps), sized by tier (minimal, standard, complete, as in /repo:init) and suited to AI-agent development: Clean, Modular Monolith or Vertical Slices architecture, CQRS by size (plain handlers, Mediator, Wolverine; never the commercial MediatR, AutoMapper, MassTransit 9 or FluentAssertions 8), value objects, Minimal APIs or FastEndpoints, OpenAPI, HTTP QUERY, rate limiting, resilience, OIDC auth, Serilog and OpenTelemetry, Aspire, containers, secrets, TimeProvider, PostgreSQL and EF Core with audit fields, test projects, license policy. Use when creating a .NET solution or project, choosing its architecture, or bringing a solution up to date. Examples: "create a new .NET web API solution", "audit this .NET solution", "initialise une solution .NET", "mets cette solution à l''état de l''art".'
metadata:
  surfaces: claude-code
---

# .NET solution

Create a .NET solution, or bring an existing one up to date, with the
architecture, application code, test projects and local environment that its
size calls for. A small CLI stays a handful of files; a large API gets modules,
guardrails and a full local stack. Every choice favors code that an AI agent can
change safely: a predictable layout, one place per concern, fast tests and
architecture rules that fail the build.

## Boundary

| Owner | Owns |
| --- | --- |
| **This skill** | Solution and project layout, architecture, application code (`Program.cs`, endpoints, handlers, domain, data access), test projects, Aspire AppHost and ServiceDefaults, local Docker, the `Dockerfile` of a deployable app, `docs/architecture.md` |
| `/repo:init` (repo plugin) | Repository files: `CLAUDE.md`, `global.json`, `Directory.Build.props`, `Directory.Packages.props`, `nuget.config`, analyzers and `.editorconfig` rules, CI, release, container image publishing, NuGet trusted publishing |
| `/security:harden` (security plugin) | Application hardening: headers, Kestrel limits, CORS, data protection, container and deployment hardening, threat model |

Never write a file that `/repo:init` owns, with no exception. Add packages
with `dotnet add package`, which writes the version to `Directory.Packages.props`
when `/repo:init` has set up central package management. When the solution
needs anything else from that list (a CI job, an analyzer, a `CLAUDE.md`
command), say what is needed and hand it to `/repo:init`, or tell the user to
run it when the plugin is missing. For a NuGet library, publishing follows the
repo plugin's guide
`plugins/repo/skills/init/references/guides/nuget-trusted-publishing.md` (in the
`init` skill): point to it, never restate it.

## Before acting

1. **Detect.** Run the detection script on the solution root (use `python` if
   `python3` is missing):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/csharp/scripts/detect_target.py" --json <path>
   ```

   It reports target frameworks, SDK pin, C# version, ASP.NET Core, EF Core,
   Aspire and test stacks. Also read the `.sln`/`.slnx`, the project SDKs
   (`Microsoft.NET.Sdk.Web`, `Microsoft.NET.Sdk.Worker`, `PackAsTool`,
   `IsPackable`), `Directory.*.props`, `LICENSE`, `CLAUDE.md`, `Dockerfile`,
   `docs/architecture.md` and the workflows `/repo:init` wrote (they show
   whether it publishes images or packages).
2. **Pick the mode**: *initialize* (no solution, or an empty one) or *update*
   (an existing solution).
3. **Ask only what detection cannot answer**, in one message, with a proposed
   default for each (details in [references/workflow.md](references/workflow.md)):
   - project type: web API, worker, NuGet library or CLI (UI apps are out of scope);
   - tier: minimal, standard or complete, inferred from the repository (what
     `/repo:init` set up, the size of the solution), else asked (default: standard);
   - the business modules or features, when an architecture is to be proposed;
   - database and identity needs; whether a SPA will call the API (BFF);
   - the project license, when there is no `LICENSE` file.
4. **Resolve versions at run time**: `dotnet package search <id> --exact-match`
   or the nuget.org API, latest stable only. Never copy a version from these
   references into a project file, and check each new package against the
   license policy ([references/libraries.md](references/libraries.md)).

## Tiers

| Concern | minimal | standard | complete |
| --- | --- | --- | --- |
| Typical project | CLI, small library, one-endpoint service | One API or worker with a database | Several modules or services, a team |
| Architecture | Flat project, feature folders | Vertical slices, Clean layering where the domain is rich | Modular monolith: one module per bounded context, slices inside |
| CQRS | None, or plain handler classes | Plain handlers; Mediator when pipeline behaviors pay off | Mediator, or Wolverine when messaging and durable outbox are needed |
| Value objects | Identifiers and obvious primitives | Every domain primitive | Every domain primitive, plus entity ids |
| Local environment | `dotnet run` | Aspire when there is a dependency | Aspire, `aspire publish` for Compose or Kubernetes |
| Observability | `ILogger` + `[LoggerMessage]` | Plus Serilog, OpenTelemetry, health checks | Plus custom metrics and traces per module |
| Tests | Unit tests | Plus integration and architecture tests | Plus stricter architecture rules and mutation thresholds |

A library or CLI never gets Aspire, a database or a web stack it does not need.
Propose the tier; never upgrade one silently.

## Defaults

Load the reference for each concern you touch; they hold the details and the
"use this, not that" tables.

- **Architecture and CQRS** ([references/architecture.md](references/architecture.md)):
  Clean, Modular Monolith and Vertical Slices, combinable; CQRS by size, plain
  handlers, then Mediator (martinothamar), then Wolverine; a dedicated client
  project for a service without an SDK.
- **Domain types**: value objects with AdCodicem.ValueObjects against primitive
  obsession; delegate to `/dotnet:value-objects`.
- **APIs** ([references/api.md](references/api.md)): Minimal APIs by default,
  FastEndpoints on request (`/dotnet:fastendpoints`); OpenAPI, REST, RFC 9457
  problem details, HTTP QUERY on .NET 11, rate limiting, resilience, external
  OIDC with Keycloak in dev, a BFF for SPAs, authorization policies.
- **Observability** ([references/observability.md](references/observability.md)):
  `ILogger` with `[LoggerMessage]` in code, Serilog as host provider exporting
  OTLP, OpenTelemetry traces and metrics.
- **Cloud and local environment** ([references/cloud.md](references/cloud.md)):
  stateless services, Aspire for local dev (`/dotnet:aspire`), Compose files from
  `aspire publish`, a multi-stage `Dockerfile` (digest-pinned bases, chiseled
  non-root runtime) for an app whose image `/repo:init` publishes, the SDK
  container build only for local use or on request, User Secrets in dev,
  secret managers behind per-cloud adapters.
- **Code rules** ([references/code-rules.md](references/code-rules.md)):
  `TimeProvider`, `DateTimeOffset` for every date and time, System.Text.Json
  only, readability first, then maintainability, then measured performance.
- **Data** ([references/data.md](references/data.md)): PostgreSQL with JSONB
  before a NoSQL store; EF Core when the provider is mature, otherwise the native
  driver; code-first migrations generated and applied once; read-only queries
  with `AsNoTracking` and projections (`/dotnet:efcore`); audit fields on every
  entity, stamped by an interceptor.
- **Tests**: delegate to `/dotnet:testing`. xUnit v3, AwesomeAssertions,
  NSubstitute, Bogus; names like
  `CreateOrder_should_return_created_when_payload_is_valid`; no tests of
  private methods; Testcontainers for integration; third-party services
  substituted, never called; Stryker incremental and non-blocking on pull
  requests.
- **Libraries** ([references/libraries.md](references/libraries.md)): latest
  stable versions resolved at run time; a license policy that follows the
  project's license; never MediatR 13+, AutoMapper 15+, MassTransit 9+ or
  FluentAssertions 8+.

## Workflows

### Initialize

1. Confirm the plan in one message: project type, tier, architecture, the
   projects to create, the packages (with versions just resolved and their
   licenses), and what `/repo:init` should add. Wait for the user's OK.
2. Create the solution (`dotnet new sln --format slnx`) and the projects with
   the SDK templates (`webapi`, `worker`, `classlib`, `console`), then reshape
   them to the layout in [references/architecture.md](references/architecture.md).
3. Write the composition root, one working vertical slice end to end (endpoint
   or command, handler, persistence, test), and the cross-cutting setup for the
   tier: value objects, auth, observability, Aspire, and the `Dockerfile` of a
   deployable web API or worker ([references/cloud.md](references/cloud.md#container-images)).
4. Create the test projects through `/dotnet:testing` ("Set up test projects").
5. Write `docs/architecture.md` (layout, dependency rules, where a new feature
   goes) at the standard tier and up. Do not edit `CLAUDE.md`.
6. Report what `/repo:init` must add, and offer to run it:
   - the build, test and run commands, for its `CLAUDE.md`;
   - `Microsoft.CodeAnalysis.PublicApiAnalyzers` for packable libraries;
   - the EF Core `dotnet ef migrations has-pending-model-changes` CI check and
     a migrations bundle (`dotnet ef migrations bundle`), when the solution
     uses EF Core migrations;
   - the image pipeline for the `Dockerfile`, or NuGet publishing, and any
     other CI, release or analyzer change.

### Update

1. **Audit**, read-only: walk the checklist in
   [references/workflow.md](references/workflow.md#audit-checklist) and report
   findings grouped by severity (license or security risk, correctness, outdated
   API, structure, style), each with the file, the evidence and the fix.
2. **Plan**: order the fixes into small steps that each build and pass the tests
   on their own; mark the ones that change behavior, public contracts or the
   database schema, and the ones that belong to `/repo:init` or
   `/security:harden`.
3. **Change only what the user approves**, one step at a time: build and test
   after each, and stop on a failure instead of piling on more changes.

Keep the existing architecture unless the user asks to change it: fix what
breaks the rules, point out the rest.

## Verify

- `dotnet build` with no new warnings, then `dotnet test` (see `/dotnet:tooling`
  for Microsoft.Testing.Platform flags).
- Run the app once: health endpoints answer, the first slice works end to end,
  and, with Aspire, every resource is healthy and shows traces and logs.
- Web APIs: fetch the OpenAPI document; an anonymous call answers 401, an
  invalid payload 400 with `application/problem+json`.
- Re-run the license check on every package added
  ([references/libraries.md](references/libraries.md#license-policy)).

## Related skills

`/dotnet:testing`, `/dotnet:value-objects`, `/dotnet:aspire`,
`/dotnet:fastendpoints`, `/dotnet:aspnetcore`, `/dotnet:efcore`,
`/dotnet:csharp`, `/dotnet:runtime-libraries`, `/dotnet:tooling`,
`/dotnet:migrate` (framework upgrades), `/repo:init`, `/security:harden`.
