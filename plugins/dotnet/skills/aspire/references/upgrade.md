# Upgrade to Aspire 17

Verified on aspire.dev on 2026-11-30. Aspire 17.0 shipped on November 17, 2026.
Read the breaking changes of **every** version between the current one and 17:
the "What's new" page of each release on aspire.dev has its own section.

## Procedure

1. **Inventory**: Aspire package versions (`detect_target.py`), AppHost style
   (`Aspire.AppHost.Sdk` attribute, nested `<Sdk Name="Aspire.AppHost.Sdk"/>`,
   or `Microsoft.NET.Sdk`), `AddProject<...>` / `AddCSharpApp` calls,
   suppressed `ASPIRE*` diagnostics, CLI pins in CI and devcontainers, the
   target framework of the AppHost and ServiceDefaults.
2. **Clean baseline**: the build and tests pass before the upgrade.
3. **.NET 10 SDK**: 13.0 needs the .NET 10 SDK and 17.0 needs .NET 10 for the
   AppHost and the Aspire packages (orchestrated services may target other
   frameworks). Use `dotnet:migrate` if the solution itself must move.
4. **CLI first**: `aspire update --self`. Install-script installs replace the
   binary; npm, .NET tool and Nix installs only print the command to run.
5. **Packages**: `aspire update` (add `--yes --non-interactive` in scripts). It
   updates inline versions, `aspire.config.json` and Central Package
   Management, and the CLI pins in `.config/dotnet-tools.json` and
   `package.json`. `aspire update --migrate` also applies the automatic
   migrations.
6. **Manual migrations** (what `aspire update` does not do), one commit each:
   the AppHost SDK (ASPIRE012), `AddProject`/`AddCSharpApp`, removed packages,
   API renames listed below.
7. **Check what the updater skips**: central pins that no project references,
   other AppHosts in the repository, CLI versions in CI workflows and
   devcontainers, dashboard image references in hand-written Compose or
   Kubernetes files.
8. **Verify**: `dotnet build` (no new `ASPIRE*` or CS0618 warnings), `aspire run`,
   the tests. Remove suppressions of diagnostics that 17.0 retired.

## From Aspire 8

- Uninstall the workload: `dotnet workload uninstall aspire` (or unselect it in
  the Visual Studio Installer). Templates come from `Aspire.ProjectTemplates`
  (`dotnet new install Aspire.ProjectTemplates --force`).
- The docs recommend going to 9.x first, then to 13 and 17.
- 9.0 introduced `WaitFor`, `WaitForCompletion` and resource health checks;
  8.x apps usually have retry loops or `depends_on` scripts these replace.
- Azure resource names changed in 9.0: existing resources can be orphaned. Keep
  the 8.x names with `AspireV8ResourceNamePropertyResolver` when the
  infrastructure already exists.
- `PublishAsAzureSqlDatabase` / `PublishAsAzurePostgresFlexibleServer` are
  obsolete: use `AddAzureSqlServer` / `AddAzurePostgresFlexibleServer` /
  `AddAzureManagedRedis` with `.RunAsContainer()`.

## From Aspire 9

- Renamed from ".NET Aspire" to "Aspire"; versions jump from 9.x to 13.
- `Aspire.Hosting.NodeJs` became `Aspire.Hosting.JavaScript`; `AddNpmApp` is
  obsolete (`AddJavaScriptApp`, `AddViteApp`, no `args` parameter: move
  arguments into `package.json` scripts).
- Publishing callbacks, `IDistributedApplicationPublisher`, `PublishingContext`
  and `WithPublishingCallback` were removed: use the `aspire do` pipeline
  (`WithPipelineStepFactory`, `PipelineStep`). The manifest publisher is legacy.
- `IDistributedApplicationLifecycleHook` / `AddLifecycleHook` are obsolete: use
  `IDistributedApplicationEventingSubscriber` / `AddEventingSubscriber`.
- `aspire run --watch` was removed: enable watch mode with
  `aspire config set features.defaultWatchEnabled true`, then `aspire run`.

## From Aspire 13.x

| Version | Change |
| --- | --- |
| 13.1 | `AddAzureRedisEnterprise` became `AddAzureManagedRedis`; `AddAzureRedis` is obsolete |
| 13.2 | `aspire.config.json` replaces `.aspire/settings.json` and `apphost.run.json` (auto-migrated) |
| 13.2 | Service discovery variables are keyed by scheme: `services__api__https__0` |
| 13.2 | Connection properties get a `Name` suffix: `Database` to `DatabaseName` (`X_DATABASE` to `X_DATABASENAME`) |
| 13.2 | `WithSecretBuildArg` became `WithBuildSecret`; `--apphost` preferred over `--project` |
| 13.3 | `--log-level` became `--pipeline-log-level` on publish and deploy; dashboard MCP server removed (`aspire agent init`) |
| 13.4 | `aspire exec` removed; Helm settings move into `WithHelm(...)`; `PublishAsNpmPackageScript` became `PublishAsPackageScript` |
| 13.4 | PostgreSQL image 18 cannot open a PostgreSQL 17 data volume: pin `WithImageTag("17.x")` before `WithDataVolume()` until the data is migrated |
| 13.4 | Testing `CreateHttpClient` prefers HTTPS endpoints |
| 13.5 | `PublishAsConnectionString` obsolete (`AddConnectionString`); `ServiceProvider` became `Services` on hosting contexts; never mix 13.4 and 13.5 packages |
| 13.6 | MongoDB uses TLS locally; Cosmos `RunAsEmulator` uses the Linux emulator |

## To Aspire 17.0

### AppHost SDK (ASPIRE012)

`Aspire.AppHost.Sdk` still works but warns. Replace it:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <!-- keep UserSecretsId and the other existing properties -->
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Aspire.Hosting.AppHost" Version="17.0.0" />
    <PackageReference Include="Aspire.Hosting.Dotnet" Version="17.0.0" />
  </ItemGroup>
</Project>
```

- A nested `<Sdk Name="Aspire.AppHost.Sdk" ... />` element is simply removed.
- With Central Package Management, drop `Version` and add `PackageVersion`
  entries (otherwise NU1008).
- File-based AppHost: replace `#:sdk Aspire.AppHost.Sdk@...` with
  `#:package Aspire.Hosting.AppHost@17.0.0` and
  `#:package Aspire.Hosting.Dotnet@17.0.0`.
- `SuppressAspireAppHostSdkObsoleteWarning` silences the warning temporarily;
  it does not silence CS0618.
- **ASPIRE013** (error): a C# AppHost needs the Aspire CLI bundle (dashboard and
  DCP come from it). Remove `AspireUseCliBundle=false` and install the CLI.

### Project resources (CS0618)

`AddProject<T>`, `AddProject(name, path)` and `AddCSharpApp` are obsolete, not
removed. Replace them with `AddDotnetProject`, which returns
`IResourceBuilder<DotnetProjectResource>`:

```csharp
// Before
var api = builder.AddProject<Projects.Shop_Api>("api", launchProfileName: "https");
// After
var api = builder.AddDotnetProject("api", "../Shop.Api/Shop.Api.csproj",
    options => options.LaunchProfileName = "https");
```

- **Keep the resource name**, so service discovery keys and connection
  references stay the same.
- Paths are relative to the AppHost directory: a `.csproj`, `.fsproj`,
  `.vbproj`, a file-based `.cs` app, or a folder with exactly one project.
- Launch profiles: no argument, no callback; `launchProfileName: null` becomes
  `options => options.ExcludeLaunchProfile = true`.
- Helpers typed on `IResourceBuilder<ProjectResource>` must be updated.
- **ProjectReference items**: `Microsoft.NET.Sdk` no longer turns them into
  `Projects.*` types. Remove the reference of each migrated project. For a
  project still on `AddProject<T>`, add `IsAspireProjectResource="true"
  ReferenceOutputAssembly="false"` (otherwise CS0234). Keep references needed
  by EF Core migration metadata, Blazor WebAssembly, specialized integrations or
  `DistributedApplicationTestingBuilder.CreateAsync<Projects.AppHost>()`.
- Do **not** replace `AddAzureFunctionsProject`, `AddMauiProject` or
  `AddSqlProject`.
- Keep `AddProject` for a resource whose workflow relies on Aspire watch mode
  (`features.defaultWatchEnabled`): the new resource does not support it yet.
- Visual Studio's "Enlist in Aspire orchestration" still generates
  `AddProject<T>`: fix the generated code.
- Microsoft publishes an agent skill for this step
  (`microsoft/aspire-skills`, `aspire-project-v2-migration`).

### Other 17.0 breaking changes

- `Aspire.RabbitMQ.Client.v6` and `Aspire.MongoDB.Driver.v2` removed: use
  `Aspire.RabbitMQ.Client` (RabbitMQ.Client 7.x) and `Aspire.MongoDB.Driver`
  (driver 3.x), and migrate the client code.
- `Aspire.Azure.AI.OpenAI` / `Aspire.Azure.AI.Inference` discontinued: use
  `Aspire.Azure.AI.Extensions.OpenAI` or `Aspire.Azure.AI.Projects`, which are
  **preview-only** in 17.0: say so, and keep the discontinued package (last
  stable release) until the user accepts a preview dependency.
- Required parameters reject empty values: supply one, or call `AsOptional()`
  when empty is valid. Never make a credential optional to pass the check.
- OpenTelemetry 1.18 halves the OTLP maximum request size to 64 MiB; existing
  ServiceDefaults keep their old OTel versions until updated.
- Cosmos DB `configureClientOptions` receives `(IServiceProvider, options)`.
- `ResourceUrlAnnotation.DisplayOrder` is a property (rebuild integrations).
- `WithLetsEncryptProduction` / `WithLetsEncryptStaging` removed: call
  `WithAcmeServer` with the directory URL.
- AKS clusters use user-assigned identities and the Standard tier by default.
- `dotnet run --operation publish` fails: use `aspire publish`.
- Default images move (PostgreSQL 18.6, Redis 8.10, MongoDB 9.0, Keycloak 26.8):
  pin `WithImageTag` before upgrading a persistent data volume across a major.
- Dashboard image is `mcr.microsoft.com/aspire/dashboard`.
- Many experimental diagnostics are retired (ASPIREPIPELINES001, ASPIREAZURE001,
  ASPIREPROBES001, ASPIREUSERSECRETS001...): remove their suppressions.
