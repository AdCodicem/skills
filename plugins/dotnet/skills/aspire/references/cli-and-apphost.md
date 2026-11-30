# Aspire CLI, AppHost, parameters and secrets

Verified on aspire.dev on 2026-11-30 (Aspire 17.0). Check package versions on
nuget.org before writing them.

## Install the CLI

Tell the user which command to run; do not install it yourself.

| Method | Command |
| --- | --- |
| Install script (Linux, macOS) | `curl -sSL https://aspire.dev/install.sh \| bash` |
| Install script (Windows) | `irm https://aspire.dev/install.ps1 \| iex` |
| .NET global tool | `dotnet tool install -g Aspire.Cli` |
| Other | `winget install Microsoft.Aspire`, `brew install --cask microsoft/aspire/aspire`, `npm install -g @microsoft/aspire-cli` |

The install script supports `--version 17.0` and `--quality release|staging|dev`.
C# AppHosts need the CLI bundle (dashboard and DCP ship with it): ASPIRE013 is
an error when `AspireUseCliBundle` is set to `false`. `aspire doctor` checks the
CLI, the .NET SDK and the container runtime (Docker, or Podman 5+).

## Commands

| Command | Purpose |
| --- | --- |
| `aspire new [template] -n <name> -o <dir>` | New app. Templates: `aspire-starter` (ASP.NET Core + Blazor), `aspire-empty` (file-based `apphost.cs`), `aspire-ts-cs-starter`, `aspire-ts-empty`, `aspire-ts-starter`, `aspire-py-starter`, `aspire-go-*` (preview) |
| `aspire init [--language csharp\|typescript] [--file-based]` | Add an AppHost and `aspire.config.json` to an existing repository; with a `.sln`/`.slnx` the C# option creates a project-based AppHost |
| `aspire add <integration>` | Add a hosting integration package (`aspire add postgres`, `redis`, `docker`, `kubernetes`) |
| `aspire run` | Build and start every resource and the dashboard (development) |
| `aspire start` / `aspire stop` / `aspire ps` | Run detached, stop, list running AppHosts |
| `aspire wait <resource>` | Wait until a resource is healthy (scripts, CI) |
| `aspire describe [--format mermaid]` | Resource states; Mermaid graph of the app |
| `aspire logs`, `aspire otel`, `aspire resource <name> restart` | Logs, telemetry, resource commands from the terminal |
| `aspire publish [-o dir] [-e env]` | Generate deployment artifacts (`./aspire-output`, environment `Production` by default) |
| `aspire deploy [-e env]` / `aspire destroy` | Publish and apply to the target / tear it down |
| `aspire do <step> [--list-steps]` | Run one pipeline step (`build`, `push`, `publish`, `deploy`, `prepare-<env>`) |
| `aspire secret set\|get\|list\|delete [-e env]` | Manage parameter values per environment |
| `aspire update [--self] [--migrate]` | Update the CLI, then the Aspire packages |
| `aspire docs search <query>` | Search aspire.dev from the terminal |
| `aspire agent init` | Configure Microsoft's Aspire agent plugin for Claude Code, Copilot or OpenCode |

The `dotnet new` templates still exist for explicit project creation:
`aspire-apphost`, `aspire-servicedefaults`, `aspire-xunit`, `aspire-mstest`,
`aspire-nunit` (package `Aspire.ProjectTemplates`). Check that what they
generate matches the AppHost below.

## AppHost project (C#)

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <UserSecretsId>generate-a-guid</UserSecretsId>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Aspire.Hosting.AppHost" Version="17.0.0" />
    <PackageReference Include="Aspire.Hosting.Dotnet" Version="17.0.0" />
    <PackageReference Include="Aspire.Hosting.PostgreSQL" Version="17.0.0" />
    <PackageReference Include="Aspire.Hosting.Redis" Version="17.0.0" />
  </ItemGroup>
</Project>
```

- No `Sdk="Aspire.AppHost.Sdk"` (ASPIRE012) and no `ProjectReference` to the
  services: `AddDotnetProject` takes a path.
- With Central Package Management, put the versions in
  `Directory.Packages.props`. All `Aspire.*` packages share one version.
- The AppHost needs .NET 10+; the services it runs may target other versions.

```csharp
var builder = DistributedApplication.CreateBuilder(args);

var postgres = builder.AddPostgres("postgres")
    .WithDataVolume()
    .WithPgAdmin();
var db = postgres.AddDatabase("shopdb");

var cache = builder.AddRedis("cache");

var api = builder.AddDotnetProject("api", "../Shop.Api/Shop.Api.csproj")
    .WithReference(db).WaitFor(db)
    .WithReference(cache).WaitFor(cache)
    .WithHttpHealthCheck("/health")
    .WithExternalHttpEndpoints();

builder.Build().Run();
```

- Resource names become connection string names (`ConnectionStrings:shopdb`)
  and service discovery names (`https+http://api`): keep them stable.
- `AddDotnetProject` accepts a `.csproj`, a folder with one project, or a
  file-based `.cs` app. Launch profile:
  `options => options.LaunchProfileName = "https"`, or
  `options => options.ExcludeLaunchProfile = true`.
- Watch mode (restart on file changes) is the opt-in
  `aspire config set features.defaultWatchEnabled true` setting, then
  `aspire run`; the old `aspire run --watch` flag was removed in 13.0. The
  Aspire watcher does not support `DotnetProjectResource` yet: if the team
  relies on watch mode, say so before migrating a resource to
  `AddDotnetProject`.
- File-based AppHost (`apphost.cs`): `#:package Aspire.Hosting.AppHost@17.0.0`
  and `#:package Aspire.Hosting.Dotnet@17.0.0`, no `#:sdk` directive.

## TypeScript AppHost

Generally available since 13.5. The entry file is `apphost.mts` (older projects:
`apphost.ts`), with generated modules in `.aspire/modules/` (never edit them)
and `aspire.config.json` (`language: "typescript/nodejs"`). Create one with
`aspire init --language typescript` or `aspire new aspire-ts-empty`.

```typescript
import { createBuilder } from './.aspire/modules/aspire.mjs';

const builder = await createBuilder();
const apiKey = await builder.addParameter('payment-api-key', { secret: true });
await builder.addDotnetProject('api', '../Api/Api.csproj');
await builder.build().run();
```

Use it when the repository's tooling is JavaScript-first; for a .NET solution,
prefer the C# AppHost.

## Parameters and secrets

```csharp
var paymentKey = builder.AddParameter("payment-api-key", secret: true);
var region = builder.AddParameter("region", "eu-west", publishValueAsDefault: true);
var banner = builder.AddParameter("banner").AsOptional();

builder.AddDotnetProject("api", "../Api/Api.csproj")
    .WithEnvironment("Payment__ApiKey", paymentKey)
    .WithEnvironment("Region", region);
```

- **Every credential is `secret: true`**: the dashboard masks it, Kubernetes
  publishing puts it in a Secret, Compose leaves it out of the generated file.
- **Value sources**, by key `Parameters:<name>`: environment variable
  `Parameters__<name>` (dashes become `_`), command line, `appsettings*.json`
  of the AppHost (never for secrets), the Aspire secret store, or a dashboard
  prompt during `aspire run`.
- **Set a secret locally**: `aspire secret set Parameters:payment-api-key` (masked
  prompt), or `dotnet user-secrets set "Parameters:payment-api-key" "<value>"`
  in the AppHost folder. The Aspire store (`~/.aspire/secrets/`) imports
  existing user secrets the first time it is used.
- **Per environment**: `aspire secret set Parameters:db-password -e production
  --envvar DB_PASSWORD` reads the value from an environment variable instead of
  the command line. `publish`, `deploy` and `do` use the `Production`
  environment by default.
- **Generated passwords**: `AddPostgres`, `AddRedis`, `AddKeycloak` and others
  generate one and save it, so persistent containers keep working. To control
  it, pass your own `AddParameter(..., secret: true)` or use
  `ParameterResourceBuilderExtensions.CreateDefaultPasswordParameter`.
- **Required by default**: since 17.0 an empty string does not satisfy a
  required parameter (`MissingParameterValueException`). `AsOptional()` only for
  values that may legitimately be absent, never for credentials.
- `AddParameterFromConfiguration(name, "Section:Key", secret: true)` reads a
  differently named configuration key.

## Waiting and references

| API | Meaning |
| --- | --- |
| `WithReference(resource)` | Inject the connection string or service discovery endpoints |
| `WaitFor(resource)` | Start after the resource is running **and** healthy |
| `WaitForStart(resource)` | Start after the resource is running (no health check) |
| `WaitForCompletion(resource)` | Start after a one-shot resource exited with code 0 (migrations, seeding) |
| `WithHttpHealthCheck("/health")` | Health check the AppHost uses for `WaitFor` and the dashboard |
| `WithLifetime(ContainerLifetime.Persistent)` | Keep a container across AppHost restarts |
| `WithExternalHttpEndpoints()` | Expose the endpoint outside the deployment network |

`WaitFor` does not pass connection information: pair it with `WithReference`.
