# Cloud readiness and local environment

## Stateless services

- No state in memory or on local disk between requests: sessions, caches that
  must be shared, uploads and job state go to PostgreSQL, Redis (behind
  `HybridCache`), blob storage or a broker.
- Configuration from the environment (12-factor): `appsettings.json` holds
  non-secret defaults, environment variables and the platform override them.
- Options are bound and validated at startup
  (`AddOptions<T>().BindConfiguration(...).ValidateDataAnnotations().ValidateOnStart()`,
  or the options validation source generator).
- Graceful shutdown: honor the `CancellationToken`, finish in-flight work
  within the host's shutdown timeout.
- Data Protection keys shared between instances when the app uses cookies or
  antiforgery (see `/security:harden`).

## Local development: Aspire

When the service has at least one dependency (database, cache, identity
provider, broker), Aspire runs the whole stack with one command and shows
telemetry in its dashboard. Delegate to `/dotnet:aspire`, which decides whether
a solution needs it and holds the Aspire 17 surface (`Microsoft.NET.Sdk`
AppHost, `AddDotnetProject`, not `Aspire.AppHost.Sdk` or `AddProject`).
Services never depend on Aspire to run: they read standard connection strings
and `OTEL_*` variables.

## Docker Compose

Do not hand-write a `docker-compose.yml` that mirrors the AppHost: add a
Docker Compose environment to the AppHost and generate it with
`aspire publish` (`/dotnet:aspire`). Without Aspire (a minimal service with one
dependency the team prefers to run by hand), a short `compose.yaml` for local
dependencies only is acceptable; replace it when Aspire arrives.

## Container images

- Default: SDK container build, `dotnet publish -t:PublishContainer`, no
  Dockerfile. Set `ContainerRepository`, `ContainerFamily` (chiseled images
  when the app needs no shell) and the non-root `app` user (the default) in the
  project file.
- A Dockerfile only when the image needs what the SDK build cannot do (native
  dependencies installed with a package manager, several processes): multi-stage,
  pinned base image digests, non-root user.
- Building, scanning, signing and pushing images in CI belong to `/repo:init`;
  image hardening to `/security:harden`.

## Secrets

- **Development**: User Secrets (`dotnet user-secrets init` and `set`), or
  Aspire secret parameters filled from user secrets. Never in
  `appsettings.Development.json` or the repository.
- **Production**: a secrets manager read through configuration, so code only
  reads `IConfiguration`/options.
- **Rotation**: read secrets through `IOptionsMonitor` where the provider
  reloads, or restart on rotation.

Cloud-agnostic by default: the host calls one extension written in the
solution (for example `builder.Configuration.AddSecretStore(builder.Environment)`)
that selects an adapter from configuration. Put each adapter in its own small
project (`Shop.Hosting.Azure`, `Shop.Hosting.Aws`) so the app references only
the one it deploys with. Prefer workload identity over stored credentials, and
check each adapter's last release: some Vault clients are stale.

| Platform | Adapter package |
| --- | --- |
| Azure Key Vault | `Azure.Extensions.AspNetCore.Configuration.Secrets` with `DefaultAzureCredential` (managed identity) |
| AWS Secrets Manager or Parameter Store | `Amazon.Extensions.Configuration.SystemsManager` |
| Google Secret Manager | its configuration provider, or secrets mounted as files |
| Kubernetes, HashiCorp Vault, any platform | Secrets mounted as files (`AddKeyPerFile`) or injected as environment variables by the platform or the Vault agent |
