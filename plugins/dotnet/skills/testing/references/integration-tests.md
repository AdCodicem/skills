# Integration tests

Every unit-test rule applies (naming, public surface, AwesomeAssertions,
`FakeTimeProvider`, seeded Bogus). On top of that: real infrastructure in
containers, state reset between tests, and no call ever leaves the machine.

Integration tests live in their own project (`tests/<Project>.IntegrationTests`)
so the unit suite runs without Docker.

## Packages

`Microsoft.AspNetCore.Mvc.Testing`, `Testcontainers.PostgreSql` (or the module
for your engine or broker: `Testcontainers.RabbitMq`, `Testcontainers.Redis`...),
`Respawn`, `Npgsql`, `WireMock.Net`, plus `Aspire.Hosting.Testing` for AppHost
tests. Versions in [packages.md](packages.md).

## Database container, shared per assembly

Start one container for the whole test assembly, reset its data between tests.

```csharp
using Testcontainers.PostgreSql;
using Xunit;

[assembly: AssemblyFixture(typeof(Shop.Api.IntegrationTests.PostgresFixture))]

namespace Shop.Api.IntegrationTests;

public sealed class PostgresFixture : IAsyncLifetime
{
    // Same engine and major version as production.
    private readonly PostgreSqlContainer _container = new PostgreSqlBuilder("postgres:18-alpine").Build();

    public string ConnectionString => _container.GetConnectionString();
    public bool IsAvailable { get; private set; }

    public async ValueTask InitializeAsync()
    {
        try
        {
            await _container.StartAsync();
            IsAvailable = true;
        }
        catch (Exception) when (!IsCi)
        {
            // No Docker on this developer machine: tests skip themselves (see below).
        }
    }

    public ValueTask DisposeAsync() => _container.DisposeAsync();

    private static bool IsCi => Environment.GetEnvironmentVariable("CI") is "true" or "1";
}
```

- Pick the image tag the production database runs; check the current tag
  rather than copying the one above.
- Apply the schema the way production does: run the EF Core migrations
  (`Database.MigrateAsync()`) or the migration bundle once, after the container
  starts. Never `EnsureCreated`.
- Never replace PostgreSQL with SQLite or the EF in-memory provider: they
  differ on `DateTimeOffset`, JSON, collations, transactions and constraints.

## Skip when Docker is absent

On a developer machine without Docker, skip instead of failing; on CI (where
`CI` is set), the fixture rethrows so a broken runner fails the build.

```csharp
public abstract class IntegrationTest(PostgresFixture postgres)
{
    protected PostgresFixture Postgres { get; } = postgres;

    // First line of every integration test.
    protected void RequireDocker() =>
        Assert.SkipUnless(Postgres.IsAvailable, "Docker is not available or the container did not start.");
}
```

`Assert.SkipUnless`, `Assert.SkipWhen` and `Assert.Skip` are xUnit v3 and mark
the test as skipped, not failed. The attribute form
(`[Fact(Skip = "...", SkipUnless = nameof(DockerAvailable))]` with a public
static `bool` property) works too when availability is known statically.

## Reset with Respawn

Create the `Respawner` once (it computes the delete order from the foreign keys)
and reset before each test. It deletes rows, keeps the schema and the
migrations history.

```csharp
private Respawner _respawner = default!;

// once, after migrations
await using var connection = new NpgsqlConnection(ConnectionString);
await connection.OpenAsync();
_respawner = await Respawner.CreateAsync(connection, new RespawnerOptions
{
    DbAdapter = DbAdapter.Postgres,
    SchemasToInclude = ["public"],
    TablesToIgnore = ["__EFMigrationsHistory"],
});

// before each test
public async Task ResetAsync()
{
    await using var connection = new NpgsqlConnection(ConnectionString);
    await connection.OpenAsync();
    await _respawner.ResetAsync(connection);
}
```

Tests sharing one database must not run in parallel: put them in one xUnit
collection, or give each collection its own database in the container.

## Host the app: WebApplicationFactory

```csharp
public sealed class ShopApiFactory(PostgresFixture postgres, WireMockServer paymentsApi)
    : WebApplicationFactory<Program>
{
    public FakeTimeProvider Time { get; } = new(new DateTimeOffset(2026, 3, 15, 9, 30, 0, TimeSpan.Zero));
    public IEmailSender Email { get; } = Substitute.For<IEmailSender>();

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");
        builder.UseSetting("ConnectionStrings:shop", postgres.ConnectionString);
        builder.UseSetting("Payments:BaseAddress", paymentsApi.Urls[0]);

        builder.ConfigureTestServices(services =>
        {
            services.RemoveAll<TimeProvider>();
            services.AddSingleton<TimeProvider>(Time);
            services.RemoveAll<IEmailSender>();
            services.AddSingleton(Email);
        });
    }
}
```

- `Program` is public from .NET 10 (a source generator declares it; ASP0027
  flags a manual `public partial class Program`). On .NET 8/9, add
  `public partial class Program;` to `Program.cs`.
- `ConfigureTestServices` runs after the app's registrations: replace, do not
  add, so a single implementation remains.
- **.NET 11**: override `ConfigureWebApplicationBuilder(IHostApplicationBuilder)`
  to add configuration that the app reads before `Build()` (it is available as
  soon as `WebApplication.CreateBuilder` returns), instead of `UseSetting`.
- **.NET 10 and 11**: call `UseKestrel()` (or `UseKestrel(0)` for a dynamic
  port) before the first `CreateClient`/`StartServer` when the test needs a real
  socket (a browser, gRPC over HTTP/2, an external process calling back). The
  default in-memory `TestServer` is faster otherwise.
- Authentication: register a test authentication handler or issue tokens from
  a fake issuer; never call the real identity provider. Keycloak in a container
  is acceptable for a few end-to-end auth tests at the complete tier.

```csharp
[Fact]
public async Task CreateOrder_should_return_created_when_payload_is_valid()
{
    RequireDocker();
    var client = _factory.CreateClient();

    var response = await client.PostAsJsonAsync("/orders", OrderRequests.Valid().Generate(),
        TestContext.Current.CancellationToken);

    response.StatusCode.Should().Be(HttpStatusCode.Created);
    response.Headers.Location.Should().NotBeNull();
}
```

## Third-party services: substitute, never call

Tests never reach a third-party service, not even its sandbox: sandboxes are
slow, rate limited, flaky, need secrets in CI and can change under you.

| Dependency | Substitute with |
| --- | --- |
| HTTP API called through `HttpClient` (typed or named client, Refit...) | WireMock.Net; point the client's base address at the stub |
| SDK client behind an interface (`IAmazonS3`, a payment SDK, `BlobServiceClient` wrapper) | NSubstitute, registered in `ConfigureTestServices` |
| SDK with only concrete types | Wrap it behind your own interface first, then substitute the interface |
| Email, SMS, push | NSubstitute on your sender abstraction |
| Your own database or broker | Testcontainers (real engine) |

WireMock.Net stub, started once per test class and reset between tests:

```csharp
using WireMock.RequestBuilders;
using WireMock.ResponseBuilders;
using WireMock.Server;

var paymentsApi = WireMockServer.Start();          // dynamic port

paymentsApi
    .Given(Request.Create().WithPath("/v1/charges").UsingPost())
    .RespondWith(Response.Create()
        .WithStatusCode(201)
        .WithHeader("Content-Type", "application/json")
        .WithBody("""{ "id": "ch_1", "status": "succeeded" }"""));

// ... act ...

paymentsApi.LogEntries.Should().ContainSingle();   // the call happened once
paymentsApi.Reset();                               // between tests
paymentsApi.Stop();                                // in DisposeAsync
```

Also stub the failures the code must survive: 4xx, 5xx, timeouts
(`WithDelay`), malformed bodies. That is where resilience handlers and error
mapping get tested.

`WireMock.Net.Testcontainers` runs WireMock as a container, and
`WireMock.Net.Aspire` adds it as an Aspire resource for AppHost tests.

## Closed-box tests with Aspire.Hosting.Testing

When the solution has an Aspire AppHost, a few tests start the whole
distributed app the way it runs locally and talk to it over HTTP only.

```csharp
[Fact]
public async Task GetHealth_should_return_ok_when_all_resources_are_up()
{
    var ct = TestContext.Current.CancellationToken;
    var appHost = await DistributedApplicationTestingBuilder.CreateAsync<Projects.Shop_AppHost>(ct);
    await using var app = await appHost.BuildAsync(ct);
    await app.StartAsync(ct);

    await app.ResourceNotifications.WaitForResourceHealthyAsync("api", ct);
    var client = app.CreateHttpClient("api");

    var response = await client.GetAsync("/health", ct);

    response.StatusCode.Should().Be(HttpStatusCode.OK);
}
```

- They are slow (containers for every resource): keep them few, for wiring,
  health, and one or two critical journeys. Detailed behavior stays in
  `WebApplicationFactory` tests.
- External services in the AppHost must be replaced for tests (WireMock.Net
  resource, or a parameter pointing at a stub), never the real endpoint.
- Same Docker rule: skip locally without Docker, fail on CI. See the `aspire`
  skill for the AppHost itself.

## Messaging

With a broker (RabbitMQ, Kafka...), run it in a container, publish through the
app's public entry point (an HTTP call or a published message) and assert on
the observable outcome (database row, outgoing message, stubbed HTTP call).
Poll with a deadline instead of sleeping:

```csharp
using var cts = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
cts.CancelAfter(TimeSpan.FromSeconds(10));
while (!await OrderIsShippedAsync(orderId, cts.Token))
    await Task.Delay(100, cts.Token);
```

A real-time wait with a deadline is acceptable here, at the edge with an
external process; it never replaces `FakeTimeProvider` for business time.
