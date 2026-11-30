# Resources: PostgreSQL, Redis, Keycloak, brokers, EF Core migrations

Verified on aspire.dev and nuget.org on 2026-11-30 (Aspire 17.0). Each resource
has a **hosting** package in the AppHost (`Aspire.Hosting.*`, added with
`aspire add <name>`) and a **client** package in the consuming service
(`Aspire.*`), which registers the client with health checks, telemetry and
configuration from the connection string the AppHost injects.

## Package status (nuget.org, 2026-11-30)

| Package | Status |
| --- | --- |
| `Aspire.Hosting.PostgreSQL`, `Aspire.Npgsql` | 17.0.0 stable |
| `Aspire.Npgsql.EntityFrameworkCore.PostgreSQL` | 17.0.0 **preview** only (built against a prerelease of Npgsql EF Core 11); last stable 13.6.5 |
| `Aspire.Hosting.Redis`, `Aspire.StackExchange.Redis` (+ `.DistributedCaching`, `.OutputCaching`) | 17.0.0 stable |
| `Aspire.Hosting.Keycloak`, `Aspire.Keycloak.Authentication` | 17.0.0 **preview** only |
| `Aspire.Hosting.EntityFrameworkCore` | 17.0.0 **preview** only |
| `Aspire.Hosting.RabbitMQ` / `Kafka` / `Nats`, `Aspire.RabbitMQ.Client`, `Aspire.Confluent.Kafka`, `Aspire.NATS.Net` | 17.0.0 stable |

Re-check before writing versions: a stable release of a preview package changes
the recommendation.

## PostgreSQL

```csharp
// AppHost
var postgres = builder.AddPostgres("postgres")
    .WithDataVolume()
    .WithPgAdmin();                 // or .WithPgWeb()
var db = postgres.AddDatabase("shopdb");

builder.AddDotnetProject("api", "../Shop.Api/Shop.Api.csproj")
    .WithReference(db).WaitFor(db);
```

- The password is a generated secret parameter; pass
  `AddPostgres("postgres", password: pwd)` with
  `AddParameter("postgres-password", secret: true)` to control it.
- Default image PostgreSQL 18.6. PostgreSQL 18 changed the data directory: a
  volume created with 17 does not open. Pin `WithImageTag("17.x")` before
  `WithDataVolume()` until the data is dumped and restored.
- Plain Npgsql: `builder.AddNpgsqlDataSource("shopdb")` (`Aspire.Npgsql`).

### EF Core on PostgreSQL

Because `Aspire.Npgsql.EntityFrameworkCore.PostgreSQL` 17 is preview, offer:

1. **Stable (default)**: `Aspire.Npgsql` for the data source (health check,
   tracing, metrics) and the regular Npgsql provider
   (`Npgsql.EntityFrameworkCore.PostgreSQL` 10.x for EF Core 10, 11.x for
   EF Core 11):

   ```csharp
   builder.AddNpgsqlDataSource("shopdb");
   builder.Services.AddDbContextPool<ShopDbContext>((services, options) =>
       options.UseNpgsql(services.GetRequiredService<NpgsqlDataSource>()));
   ```

2. **Preview**: `builder.AddNpgsqlDbContext<ShopDbContext>("shopdb")`, or
   `EnrichNpgsqlDbContext<ShopDbContext>()` after your own `AddDbContext`, from
   the 17.0 preview package (only if the user accepts a preview dependency).

PostgreSQL first: model document-like data as `jsonb` columns (EF Core complex
types mapped to JSON) before adding a document database. Query details belong
to `dotnet:efcore`.

## Redis and HybridCache

```csharp
// AppHost
var cache = builder.AddRedis("cache").WithRedisInsight();
api.WithReference(cache).WaitFor(cache);

// Service
builder.AddRedisDistributedCache("cache");   // Aspire.StackExchange.Redis.DistributedCaching
builder.Services.AddHybridCache();           // Microsoft.Extensions.Caching.Hybrid, Redis as L2
builder.AddRedisOutputCache("cache");        // optional, Aspire.StackExchange.Redis.OutputCaching
```

- `HybridCache` uses the registered `IDistributedCache` as its second level,
  adds stampede protection and in-process L1. Inject `HybridCache` in code
  rather than `IDistributedCache` or `IConnectionMultiplexer`, unless the code
  needs Redis data structures (`AddRedisClient("cache")`).
- In 17.0, `AddRedisOutputCache` also registers the core output caching
  services; `app.UseOutputCache()` is still needed.

## Keycloak (development OIDC provider; preview packages)

Say that both packages are preview and ask before adding them. The stable
alternative is a plain container resource with the standard JWT bearer handler:

```csharp
// AppHost, preview package Aspire.Hosting.Keycloak
var keycloak = builder.AddKeycloak("keycloak", port: 8080)
    .WithDataVolume()
    .WithRealmImport("./Realms");          // development only, not published

builder.AddDotnetProject("api", "../Shop.Api/Shop.Api.csproj")
    .WithReference(keycloak).WaitFor(keycloak);
```

```csharp
// Service, preview package Aspire.Keycloak.Authentication
builder.Services.AddAuthentication()
    .AddKeycloakJwtBearer(serviceName: "keycloak", realm: "shop", options =>
    {
        options.Audience = "shop.api";
        if (builder.Environment.IsDevelopment())
        {
            options.RequireHttpsMetadata = false;
        }
    });
```

```csharp
// Stable alternative: AppHost
var keycloak = builder.AddContainer("keycloak", "quay.io/keycloak/keycloak", "26.8")
    .WithArgs("start-dev", "--import-realm")
    .WithBindMount("./Realms", "/opt/keycloak/data/import", isReadOnly: true)
    .WithEnvironment("KC_BOOTSTRAP_ADMIN_USERNAME", "admin")
    .WithEnvironment("KC_BOOTSTRAP_ADMIN_PASSWORD", adminPassword)  // secret parameter
    .WithHttpEndpoint(port: 8080, targetPort: 8080);
api.WithEnvironment("Auth__Authority",
    ReferenceExpression.Create($"{keycloak.GetEndpoint("http")}/realms/shop"));
// Service: AddAuthentication().AddJwtBearer() bound to the Auth section.
```

- Keep the port fixed: browser cookies and redirect URIs depend on it.
- Commit the realm export (clients, roles, test users with fake passwords) so
  every developer gets the same realm.
- The service only knows an OIDC authority: production uses any provider
  (Entra ID, Auth0, a managed Keycloak). Set `Authority` explicitly there; the
  `https+http://` service discovery scheme does not satisfy
  `RequireHttpsMetadata`.
- Keycloak starts slowly: `WithLifetime(ContainerLifetime.Persistent)` keeps it
  across AppHost restarts when the user wants that.

## Message brokers

| Broker | AppHost | Service |
| --- | --- | --- |
| RabbitMQ | `builder.AddRabbitMQ("messaging").WithManagementPlugin()` | `builder.AddRabbitMQClient("messaging")` (RabbitMQ.Client 7.x) |
| Kafka | `builder.AddKafka("kafka").WithKafkaUI()` | `builder.AddKafkaProducer<string, Order>("kafka")`, `AddKafkaConsumer<,>` |
| NATS | `builder.AddNats("nats").WithJetStream()` | `builder.AddNatsClient("nats")` |

Pick the broker the architecture needs; for a modular monolith, in-process
messaging or the PostgreSQL outbox may be enough. Messaging frameworks
(Wolverine, Rebus, Brighter) take the connection string the AppHost injects.

## EF Core migrations, run once

Never call `Database.Migrate()` from a service's startup: replicas race, and the
service account would need DDL rights. Two patterns:

### Migration worker (stable, default)

A `dotnet new worker` project referencing the data project and ServiceDefaults.
Its `BackgroundService` applies the migrations inside the execution strategy,
optionally seeds idempotent reference data, then calls
`IHostApplicationLifetime.StopApplication()`.

```csharp
// Worker
var strategy = db.Database.CreateExecutionStrategy();
await strategy.ExecuteAsync(() => db.Database.MigrateAsync(stoppingToken));
lifetime.StopApplication();
```

```csharp
// AppHost
var migrations = builder.AddDotnetProject("migrations", "../Shop.MigrationService/Shop.MigrationService.csproj")
    .WithReference(db).WaitFor(db);

builder.AddDotnetProject("api", "../Shop.Api/Shop.Api.csproj")
    .WithReference(db)
    .WaitForCompletion(migrations);
```

- Use `WaitForCompletion`, not `WaitFor`: the worker exits when done.
- Add `Microsoft.EntityFrameworkCore.Design` (or `.Tools`) to the project that
  holds the migrations for non-SQL Server providers.
- In deployment it must run once per release, not restart:
  Compose `PublishAsDockerComposeService((_, service) => service.Restart = "no")`,
  Container Apps `PublishAsAzureContainerAppJob()`, Kubernetes a Job (customize
  the generated chart). Alternatively, run an EF Core bundle
  (`dotnet ef migrations bundle`) as a pipeline step with a migration-only
  database account.

### Aspire.Hosting.EntityFrameworkCore (preview)

Offer it only with the preview caveat:

```csharp
var migrations = api.AddEFMigrations("api-migrations")
    .WithMigrationsProject("../Shop.Data/Shop.Data.csproj")
    .RunDatabaseUpdateOnStart()                 // local run only
    .PublishAsMigrationBundle();                // efmigrations/ on aspire publish
```

It adds dashboard commands (update, drop, reset database, add or remove a
migration) and can publish a migration script or bundle (optionally as a
container resource to run once). The target project needs EF Core design-time
services; file-based apps are not supported.
