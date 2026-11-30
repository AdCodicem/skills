# Testing with Aspire.Hosting.Testing, and deployment

Verified on aspire.dev and the `v17.0.0` templates on 2026-11-30.

## Closed-box tests with Aspire.Hosting.Testing

These tests start the real AppHost (containers included) and call services over
HTTP. Use them for a few end-to-end scenarios per service; unit tests,
`WebApplicationFactory` tests with substituted services, Testcontainers and the
naming convention belong to `dotnet:testing`.

```csharp
public class ApiTests
{
    private static readonly TimeSpan Timeout = TimeSpan.FromSeconds(60);

    [Fact]
    public async Task GetProducts_should_return_ok_when_the_app_is_running()
    {
        var ct = TestContext.Current.CancellationToken;
        var appHost = await DistributedApplicationTestingBuilder
            .CreateAsync<Projects.Shop_AppHost>(["UseVolumes=false"], ct);
        appHost.Services.ConfigureHttpClientDefaults(http => http.AddStandardResilienceHandler());

        await using var app = await appHost.BuildAsync(ct).WaitAsync(Timeout, ct);
        await app.StartAsync(ct).WaitAsync(Timeout, ct);
        await app.ResourceNotifications.WaitForResourceHealthyAsync("api", ct).WaitAsync(Timeout, ct);

        using var http = app.CreateHttpClient("api");
        var response = await http.GetAsync("/products", ct);

        response.StatusCode.Should().Be(HttpStatusCode.OK);
    }
}
```

Assertions use AwesomeAssertions (the Apache-2.0 fork of FluentAssertions,
whose version 8+ is commercial), as everywhere in `dotnet:testing`.

- The test project references the AppHost project with a plain
  `ProjectReference`; `Projects.<AppHost>` is still generated for it in 17.0
  (only `AddProject<T>` in the AppHost is obsolete). File-based `apphost.cs`
  AppHosts cannot be tested this way.
- Templates: `dotnet new aspire-xunit --xunit-version v3mtp` (xUnit v3 on
  Microsoft.Testing.Platform; the template default is still v2),
  `aspire-mstest`, `aspire-nunit`.
- **Always pass a timeout** (`WaitAsync`); allow more in CI (several minutes on
  the first image pull).
- **Make the AppHost testable through configuration**: read flags such as
  `UseVolumes` (`builder.Configuration.GetValue("UseVolumes", true)`) so tests
  get fresh, disposable data; pass parameter values as arguments
  (`"Parameters:payment-api-key=test-key"`), never real secrets.
- Random ports are on by default; the dashboard is off in tests.
- `app.GetConnectionStringAsync("shopdb")` gives a test direct database access
  for arrange and assert steps.
- Services run out of process: no dependency injection substitution. Use
  `WebApplicationFactory` for that.
- CI needs a Linux container runtime (Ubuntu runners on GitHub Actions).

## Aspire is not a production runtime

The AppHost and the dashboard are development tools. Production runs what
`aspire publish` generates (Compose file, Helm chart, Bicep) or what
`aspire deploy` applies. The services must keep working without the AppHost:
they read connection strings, `OTEL_*` variables and service endpoints from
standard configuration that the target platform provides.

## Publish and deploy

Add one compute environment to the AppHost; every compute resource is published
to it.

| Target | Package (`aspire add`) | AppHost | Output |
| --- | --- | --- | --- |
| Docker Compose | `Aspire.Hosting.Docker` (`docker`) | `builder.AddDockerComposeEnvironment("compose")` | `aspire-output/docker-compose.yaml`, `.env` with the expected parameters, unfilled |
| Kubernetes | `Aspire.Hosting.Kubernetes` (`kubernetes`, stable in 17) | `builder.AddKubernetesEnvironment("k8s").WithHelm(...)` | Helm chart: `Chart.yaml`, `values.yaml`, templates per resource |
| Azure Container Apps | `Aspire.Hosting.Azure.AppContainers` | `builder.AddAzureContainerAppEnvironment("aca")` | Bicep, deployed by `aspire deploy` |
| Azure App Service | `Aspire.Hosting.Azure.AppService` | `builder.AddAzureAppServiceEnvironment("web")` | Bicep, deployed by `aspire deploy` |

- `aspire publish -o <dir>` writes artifacts (environment `Production` by
  default); `aspire deploy` publishes and applies them (Compose up,
  `helm upgrade --install` on the current kubectl context with Helm 4+, Azure
  provisioning); `aspire do <step> --list-steps` shows the pipeline steps
  (`aspire do prepare-compose -e staging` writes a filled `.env.staging` and
  builds the images).
- Generate the Compose file instead of hand-writing one; commit it only if the
  team deploys from it, and regenerate it after every AppHost change.
- **Secrets**: Compose leaves them out of the YAML and lists them unfilled in
  `.env`; filled `.env.<environment>` files must never be committed. Helm puts
  secret parameters under `secrets.*` in `values.yaml` and in Kubernetes
  Secrets: supply them at install time from the cluster's secret store
  (External Secrets, Sealed Secrets, CSI driver), not from Git.
- The dashboard is included in generated Compose files, Helm charts and Azure
  environments. Disable it in Compose with `.WithDashboard(enabled: false)` when
  production telemetry goes to another backend; never expose it publicly
  without authentication.
- Run-once resources (migrations, seeding) need a job or `restart: "no"` in the
  target (see [resources.md](resources.md)).
- Per-cloud secret stores (Key Vault, AWS Secrets Manager, GCP Secret Manager,
  Vault) are wired as configuration providers in the services, selected by
  environment; the AppHost only models development and deployment parameters.

## Container images

.NET resources are built with SDK container publishing
(`dotnet publish /t:PublishContainer`); `AddDotnetProject` resources are
configured for it automatically, with no Dockerfile. Set image properties in the
service's project file:

```xml
<PropertyGroup>
  <ContainerFamily>noble-chiseled</ContainerFamily>   <!-- distroless, no shell -->
  <ContainerRepository>shop/api</ContainerRepository>
</PropertyGroup>
```

- .NET 8+ images run as the non-root `app` user (UID 1654) and listen on port
  8080: do not switch back to root or port 80.
- Chiseled images have no shell or package manager: use `-extra` variants for
  ICU or time zone data (or `InvariantGlobalization`), and add no `curl`-based
  health checks; probes call the HTTP health endpoints.
- `PublishAsDockerFile()` switches a resource to an explicit Dockerfile when
  the SDK build cannot produce the image.
- `WithContainerBuildOptions` sets the registry, format and target platform;
  `aspire do push` pushes to a registry added with `AddContainerRegistry`
  (experimental).
- Building, signing and publishing images in CI is owned by `/repo:init`.
