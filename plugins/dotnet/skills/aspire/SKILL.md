---
name: aspire
description: 'Set up, extend, test, deploy and upgrade Aspire 17 in .NET solutions: an AppHost on Microsoft.NET.Sdk with AddDotnetProject (not Aspire.AppHost.Sdk, AddProject or AddCSharpApp), the aspire CLI, ServiceDefaults (OpenTelemetry, health checks, resilience, service discovery, Serilog exporting OTLP), PostgreSQL, Redis, Keycloak and message brokers, secret parameters, EF Core migrations run once, Aspire.Hosting.Testing, and aspire publish to Docker Compose, Kubernetes or Azure Container Apps; also upgrades from Aspire 8, 9 or 13. Use it before creating or changing an AppHost, ServiceDefaults or any Aspire resource, when a .NET solution needs local databases, caches, identity or brokers, and when deciding whether a project needs Aspire at all. Example requests: "add a Postgres and Redis to my local dev setup", "add Aspire to this solution", "generate a docker-compose from the AppHost", "upgrade Aspire 9 to 17", "ajoute Aspire à cette solution". Not for orchestration of non-.NET stacks without an AppHost.'
metadata:
  surfaces: claude-code
---

# Aspire 17

Aspire orchestrates a solution's services and their dependencies (databases,
caches, identity, brokers) for local development, wires telemetry into a
dashboard, and generates deployment artifacts. Aspire 17.0 (November 17, 2026)
changed the AppHost model; most of what models remember from .NET Aspire 8 and
9 is now deprecated. This skill keeps a solution on the current surface.

Aspire is a **development-time orchestrator and deployment generator**, not a
production runtime: in production, the services run on Docker Compose,
Kubernetes or a cloud container platform from what `aspire publish` produced.

## Before acting

1. **Detect the target.** Run the detection script on the solution root (use
   `python` if `python3` is missing):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/csharp/scripts/detect_target.py" <path>
   ```

   Note target frameworks and the `aspire` stack (version of the `Aspire.*`
   packages, or the `Aspire.AppHost.Sdk` SDK attribute).
2. **Find the AppHost**: a project referencing `Aspire.Hosting.AppHost` or with
   `Sdk="Aspire.AppHost.Sdk..."`, a file-based `apphost.cs`, a TypeScript
   `apphost.mts`/`apphost.ts`, and `aspire.config.json` (or the older
   `.aspire/settings.json`). Also find the ServiceDefaults project.
3. **Check the CLI** with `aspire --version`. C# AppHosts in Aspire 17 need the
   Aspire CLI bundle (ASPIRE013). If it is missing, tell the user how to install
   it (see [references/cli-and-apphost.md](references/cli-and-apphost.md)); do
   not install it yourself.
4. **Pick the mode**: new setup, add a resource, observability, migrations,
   testing, deployment, or upgrade. Load only the matching reference:
   - [references/cli-and-apphost.md](references/cli-and-apphost.md): CLI, AppHost project, parameters and secrets.
   - [references/service-defaults.md](references/service-defaults.md): OpenTelemetry, health checks, resilience, service discovery, Serilog.
   - [references/resources.md](references/resources.md): PostgreSQL, Redis, Keycloak, brokers, EF Core migrations.
   - [references/testing-and-deployment.md](references/testing-and-deployment.md): Aspire.Hosting.Testing, `aspire publish`, container images.
   - [references/upgrade.md](references/upgrade.md): Aspire 8, 9 and 13 to 17.
5. **When a detail is not covered or looks uncertain**, check aspire.dev (the
   `aspire docs search` CLI command, or the site) or Microsoft Learn with the
   `microsoft_docs_search` / `microsoft_docs_fetch` tools before writing code
   that depends on it. Verify package versions on nuget.org; never guess them.

## Should this solution use Aspire?

Decide with the user before adding it. Reuse the tiers of `/repo:init`:

| Situation | Recommendation |
| --- | --- |
| Library, CLI tool, or a single service with no database, cache or broker (minimal tier) | No Aspire. `dotnet run` and the test suite are enough. |
| One service with at least one dependency (database, cache, identity provider) | Aspire for local development: one command starts everything with telemetry. |
| Several services, workers, or a frontend (standard and complete tiers) | Aspire, plus `aspire publish` for Compose or Kubernetes artifacts. |

Without Aspire, do not hand-write a `docker-compose.yml` for local dependencies
if the user later adopts Aspire: `aspire publish` generates it. Services must
not depend on Aspire to run: they read standard configuration (connection
strings, `OTEL_*` variables), so they also run without the AppHost.

## Current surface (use this, not that)

| Instead of | Use | Since |
| --- | --- | --- |
| `<Project Sdk="Aspire.AppHost.Sdk/...">` (warning ASPIRE012) | `<Project Sdk="Microsoft.NET.Sdk">` + `PackageReference` to `Aspire.Hosting.AppHost` and `Aspire.Hosting.Dotnet` | 17.0 |
| `builder.AddProject<Projects.Api>("api")` + `ProjectReference` from the AppHost | `builder.AddDotnetProject("api", "../Api/Api.csproj")` (a `.csproj`, a folder with one project, or a file-based `.cs`) | 17.0 |
| `AddCSharpApp(...)` (obsolete, CS0618) | `AddDotnetProject(...)` | 17.0 |
| `dotnet workload install aspire` | The `aspire` CLI (`aspire new`, `aspire init`, `aspire run`) | 9.0 |
| Manifest publisher, `azd` reading `manifest.json` | `aspire publish`, `aspire deploy`, `aspire do <step>` with a compute environment in the AppHost | 13.0 |
| Hand-written `docker-compose.yml` mirroring the AppHost | `AddDockerComposeEnvironment` + `aspire publish` | 9.2 |
| Hard-coded passwords or `AddParameter("x")` for a credential | `AddParameter("x", secret: true)`, values from user secrets or `aspire secret set` | 8.0 |
| Optional settings passed as empty strings | `AddParameter(...).AsOptional()`: required parameters reject empty values | 17.0 |
| `.NET Aspire` naming and `9.x` package versions | `Aspire` 17.x packages; AppHost and integrations need .NET 10+ | 13.0 / 17.0 |
| `Aspire.Hosting.NodeJs` / `AddNpmApp` | `Aspire.Hosting.JavaScript` (`AddJavaScriptApp`, `AddViteApp`, `AddNextJsApp`) | 13.0 |
| `Aspire.RabbitMQ.Client.v6`, `Aspire.MongoDB.Driver.v2` | `Aspire.RabbitMQ.Client` (client 7.x), `Aspire.MongoDB.Driver` (driver 3.x) | 17.0 |
| `Aspire.Azure.AI.OpenAI`, `Aspire.Azure.AI.Inference` (discontinued) | `Aspire.Azure.AI.Extensions.OpenAI`, `Aspire.Azure.AI.Projects` (both **preview** in 17.0) | 17.0 |

TypeScript AppHosts (`apphost.mts`) are supported, and Go AppHosts are in
preview. Keep the language the repository already uses; for a .NET solution,
default to a C# AppHost.

## Rules

- **Services stay stateless and cloud-ready.** State goes to PostgreSQL, Redis
  or a broker modeled as a resource; no local files, in-memory sessions or
  sticky sessions. Every service gets ServiceDefaults (telemetry, health,
  resilience, service discovery).
- **Defaults of this plugin**: PostgreSQL first (JSONB before adding a document
  database), Redis behind `HybridCache`, Keycloak as the development OIDC
  provider (the app only knows a standard authority URL, so any OIDC provider
  works in production), `ILogger` with `[LoggerMessage]` in code and Serilog as
  the host logging provider exporting OTLP.
- **Every credential is a secret parameter.** `AddParameter(name, secret: true)`
  or the generated password of a resource; values come from user secrets or
  `aspire secret set`, never from `appsettings.json` or the repository.
- **Order startup explicitly.** `WaitFor(db)` for services that need a healthy
  dependency; `WaitForCompletion(migrator)` for one-shot jobs such as database
  migrations.
- **Migrations run once, never at every replica's startup.** Use a migration
  worker or an EF Core bundle as a one-shot resource (see
  [references/resources.md](references/resources.md)); do not call
  `Database.Migrate()` in the API's `Program.cs`.
- **Preview packages are opt-in.** `Aspire.Hosting.Keycloak`,
  `Aspire.Keycloak.Authentication`, `Aspire.Hosting.EntityFrameworkCore`,
  `Aspire.Azure.AI.Extensions.OpenAI`, `Aspire.Azure.AI.Projects` and the 17.0
  `Aspire.Npgsql.EntityFrameworkCore.PostgreSQL` are preview-only.
  Say so, offer the stable alternative, and let the user choose.
- **Cloud-agnostic by default.** Model infrastructure with the generic
  integrations (`AddPostgres`, `AddRedis`); use Azure-specific resources
  (`AddAzurePostgresFlexibleServer`, `RunAsContainer`) only when the user
  targets Azure. Secrets in production come from the platform's store through a
  per-cloud configuration adapter, not from the AppHost.
- **Change only what the task needs.** In an existing AppHost, mention
  deprecated APIs you see; migrate them only when asked or when upgrading.

## Workflows

### Add Aspire to a solution

1. Confirm with the user that the solution needs it (table above).
2. From the solution root, run `aspire init` (with a `.slnx` it creates a
   project-based C# AppHost and `aspire.config.json`), or
   `dotnet new aspire-apphost` and `dotnet new aspire-servicedefaults` when the
   user prefers explicit steps. `aspire init` does not wire every service: add
   them yourself. Check the generated AppHost uses `Microsoft.NET.Sdk` and
   `AddDotnetProject`; fix it if a tool generated the legacy form.
3. Reference the ServiceDefaults project from each service and call
   `builder.AddServiceDefaults()` and `app.MapDefaultEndpoints()`.
4. Add the resources (`aspire add postgres`, `aspire add redis`) and the
   matching client integrations in the services, then wire them with
   `WithReference` and `WaitFor`.
5. Move connection strings and credentials out of `appsettings*.json`: the
   AppHost injects them; secrets become secret parameters.
6. Add the AppHost and ServiceDefaults to the `.slnx`.

### Add a resource

Use the hosting integration in the AppHost and the client integration in the
consuming service (patterns in [references/resources.md](references/resources.md)).
Give containers a data volume when data must survive restarts, and
`WithLifetime(ContainerLifetime.Persistent)` for slow-starting containers
(Keycloak, Kafka) when the user wants fast restarts.

### Deploy

Add a compute environment (`AddDockerComposeEnvironment`,
`AddKubernetesEnvironment` or `AddAzureContainerAppEnvironment`) and run
`aspire publish` to generate artifacts or `aspire deploy` to apply them (see
[references/testing-and-deployment.md](references/testing-and-deployment.md)).
Image building and pushing in CI belong to `/repo:init`; this skill only
describes what the AppHost generates.

### Upgrade

Follow [references/upgrade.md](references/upgrade.md): CLI first
(`aspire update --self`), then packages (`aspire update`), then the manual
migrations (`Aspire.AppHost.Sdk`, `AddProject`, removed packages), one commit
each.

## Related skills

- `dotnet:solution`: the whole solution (architecture, project types, tiers);
  it calls this skill for the AppHost and ServiceDefaults.
- `dotnet:testing`: test strategy, Testcontainers, test naming; this skill
  covers only closed-box tests through `Aspire.Hosting.Testing`.
- `dotnet:efcore` for the model and queries, `dotnet:aspnetcore` for endpoints,
  auth and OpenAPI, `dotnet:migrate` for the .NET upgrade itself.
- `/repo:init` (repo plugin) for CI, container image publishing and releases.

## Verify

- `dotnet build` the AppHost with warnings visible: no ASPIRE012 or CS0618 on
  `AddProject`/`AddCSharpApp` in new code.
- `aspire run`: every resource reaches **Running** and **Healthy** in the
  dashboard, services show traces, metrics and structured logs.
- Run the tests, including the `Aspire.Hosting.Testing` ones, when a container
  runtime is available.
- After `aspire publish`, read the generated files (Compose file, `.env`, Helm
  chart) and check that no secret value was written into them.
