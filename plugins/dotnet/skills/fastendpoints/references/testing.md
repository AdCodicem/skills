# Testing FastEndpoints

`FastEndpoints.Testing` 9.0.0 wraps `WebApplicationFactory` in xUnit v3
fixtures and adds typed "routeless" request helpers. Follow the `testing` skill
for everything else: xUnit v3 on Microsoft.Testing.Platform, AwesomeAssertions
(not the Shouldly of the FastEndpoints docs), NSubstitute (not FakeItEasy),
seeded Bogus, `FakeTimeProvider`, Testcontainers with the real database, test
names like `CreateOrder_should_return_created_when_payload_is_valid`.

## Contents

- [Packages](#packages)
- [AppFixture](#appfixture)
- [TestBase and routeless helpers](#testbase-and-routeless-helpers)
- [Collections, state and ordering](#collections-state-and-ordering)
- [Events and commands](#events-and-commands)
- [Out-of-process and Native AOT](#out-of-process-and-native-aot)
- [Unit tests](#unit-tests)

## Packages

- `FastEndpoints.Testing` 9.0.0 depends on `xunit.v3.extensibility.core` 4.0.3,
  `Microsoft.AspNetCore.Mvc.Testing` and Bogus 35.6.5: the test project uses
  `xunit.v3` 4.x (required since 8.3).
- With `dotnet test` on the .NET 10 SDK, set the runner once in the
  solution-root `global.json`: `{ "test": { "runner": "Microsoft.Testing.Platform" } }`.
- Add `AwesomeAssertions`, `NSubstitute`, `Testcontainers.*` and
  `Microsoft.Extensions.TimeProvider.Testing` as the `testing` skill lists them.
- Endpoints and DTOs can stay `internal`: add
  `<InternalsVisibleTo Include="Orders.Api.Tests" />` to the API project.

## AppFixture

One derived `AppFixture<Program>` per differently configured app. It boots the
app once and caches it for every test class that uses it.

```csharp
public sealed class OrdersApp : AppFixture<Program>
{
    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("postgres:18-alpine").Build();

    public FakeTimeProvider Time { get; } = new(new DateTimeOffset(2026, 3, 15, 9, 30, 0, TimeSpan.Zero));
    public IPaymentGateway Payments { get; } = Substitute.For<IPaymentGateway>();
    public HttpClient Buyer { get; private set; } = null!;

    protected override async ValueTask PreSetupAsync() => await _postgres.StartAsync();   // before the app is built

    protected override void ConfigureApp(IWebHostBuilder a)
    {
        a.UseEnvironment("Testing");
        a.UseSetting("ConnectionStrings:orders", _postgres.GetConnectionString());
    }

    protected override void ConfigureServices(IServiceCollection s)
    {
        s.RemoveAll<TimeProvider>();
        s.AddSingleton<TimeProvider>(Time);
        s.RemoveAll<IPaymentGateway>();
        s.AddSingleton(Payments);
        s.AddAuthentication(TestAuthHandler.Scheme)
         .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>(TestAuthHandler.Scheme, null);
    }

    protected override async ValueTask SetupAsync()
    {
        await MigrateDatabaseAsync(Services);
        Buyer = CreateClient(c => c.DefaultRequestHeaders.Add(TestAuthHandler.UserHeader, "buyer-1"));
    }

    protected override async ValueTask TearDownAsync()
    {
        Buyer.Dispose();
        await _postgres.DisposeAsync();
    }
}
```

- `PreSetupAsync` for work the app needs before it is built (containers),
  `SetupAsync` / `TearDownAsync` once per fixture, `ConfigureApp` for host
  settings, `ConfigureServices` for test services (it runs after the app's
  registrations: remove, then add).
- `appsettings.Testing.json` is picked up automatically.
- `CreateClient(c => ...)` for clients with headers; `Client` is the default.
- Never call the real identity provider: a test `AuthenticationHandler`
  (yours) that builds the principal from a header, with the claims the
  policies need (`sub`, `scope`, `permissions`), is enough, and the endpoint's
  policies still run. Endpoints pinned with `AuthSchemes(...)` need the test
  scheme registered under that name instead.
- `[DisableWafCache]` on the fixture boots one app per test class (slower).
  With the cache (default), `OnCachedWafDisposedAsync()` runs once at the end
  of the assembly (8.3) and needs `[assembly: EnableAdvancedTesting]`.
- `Fake` (and `Cancellation`, `Context`) are available on fixtures and tests;
  `Fake` is an unseeded Bogus `Faker`: prefer seeded `Faker<T>` builders for
  request data.

## TestBase and routeless helpers

```csharp
public sealed class CreateOrderTests(OrdersApp app) : TestBase<OrdersApp>
{
    [Fact]
    public async Task CreateOrder_should_return_created_when_payload_is_valid()
    {
        var request = OrderRequests.Valid().Generate();

        var (response, result) = await app.Buyer.POSTAsync<CreateOrderEndpoint, CreateOrderRequest, CreateOrderResponse>(request);

        response.StatusCode.Should().Be(HttpStatusCode.Created);
        response.Headers.Location.Should().NotBeNull();
        result.CreatedAt.Should().Be(app.Time.GetUtcNow());
    }

    [Fact]
    public async Task CreateOrder_should_return_problem_details_when_lines_are_empty()
    {
        var request = OrderRequests.Valid().Generate() with { Lines = [] };

        var (response, problem) = await app.Buyer.POSTAsync<CreateOrderEndpoint, CreateOrderRequest, ProblemDetails>(request);

        response.StatusCode.Should().Be(HttpStatusCode.BadRequest);
        response.Content.Headers.ContentType!.MediaType.Should().Be("application/problem+json");
        problem.Errors.Should().ContainSingle(e => e.Name == "lines");
    }

    [Fact]
    public async Task CreateOrder_should_return_unauthorized_when_caller_is_anonymous()
    {
        var (response, _) = await app.Client.POSTAsync<CreateOrderEndpoint, CreateOrderRequest, ProblemDetails>(
            OrderRequests.Valid().Generate());

        response.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }
}
```

- `GETAsync`, `POSTAsync`, `PUTAsync`, `PATCHAsync`, `DELETEAsync`,
  `QUERYAsync` (8.2) take the endpoint type, the request and the response type;
  the route comes from the endpoint, `[RouteParam]`, `[QueryParam]` and
  `[FromHeader]` properties go where they belong, values are URL-encoded (9.0).
- The result deconstructs into `(HttpResponseMessage, TResponse)`, plus
  `ErrorContent` (the raw body) as a third element: assert on it when a call
  unexpectedly fails.
- `ProblemDetails` here is `FastEndpoints.ProblemDetails` (the API must use
  `c.Errors.UseProblemDetails()`); its `Errors` hold `Name`, `Reason`, `Code`.
- `client.GetTestUrlFor<TEndpoint>(request)` (8.2) returns the URL a helper
  would call.
- Each test class is a collection (its tests run serially); classes run in
  parallel and share the cached app: use unique data per test (new ids, a
  unique customer), or reset the database (Respawn) inside one collection.

## Collections, state and ordering

- `TestBase<TApp, TState>` with a `StateFixture` shares state between the tests
  of one class without another app instance.
- `public sealed class OrdersCollection : TestCollection<OrdersApp>;` plus
  `[Collection<OrdersCollection>]` on test classes deriving from the non-generic
  `TestBase` makes them one serial collection sharing a fixture.
- `[Priority(n)]` orders tests (and, with `[assembly: EnableAdvancedTesting]`,
  classes and collections). Prefer independent tests; order only scenario
  tests that build on each other.

## Events and commands

```csharp
protected override void ConfigureServices(IServiceCollection s)
{
    s.RegisterTestEventReceivers();
    s.RegisterTestCommandReceivers();
}

// in a test
var placed = await app.Services.GetTestEventReceiver<OrderPlaced>()
    .WaitForMatchAsync(e => e.OrderId == orderId, timeoutSeconds: 5, ct: Cancellation);
placed.Should().ContainSingle();
```

Receivers record without replacing the real handlers. Match on unique values:
the receivers live as long as the cached app.

## Out-of-process and Native AOT

- Aspire tests (`DistributedApplicationTestingBuilder`) run the app in another
  process: the routeless helpers then need
  `.WithEnvironment("FastEndpoints__ExposeTestUrlCache", "true")` on the project
  resource, in the test only (9.0 made it opt-in; never in production).
- The same `AppFixture` tests can run against a Native AOT build:
  `dotnet test -p:NativeAotTestMode=true` (8.1), typically in CI.

## Unit tests

```csharp
[Fact]
public async Task QuoteShipping_should_be_free_when_total_exceeds_threshold()
{
    var rates = Substitute.For<IShippingRates>();
    rates.FreeShippingThreshold.Returns(100m);
    var endpoint = Factory.Create<QuoteShippingEndpoint>(rates, new FakeTimeProvider());

    var quote = await endpoint.ExecuteAsync(new QuoteShippingRequest { Total = 150m }, TestContext.Current.CancellationToken);

    quote.Cost.Should().Be(0m);
    endpoint.ValidationFailed.Should().BeFalse();
}
```

- `Factory.Create<TEndpoint>(constructorArguments)` builds an endpoint without
  the pipeline: no binding, validation, authorization or processors. Prefer
  `AppFixture` tests for endpoints; unit-test the domain and the handlers that
  hold real logic.
- Test a validator directly: `new CreateOrderValidator().TestValidateAsync(request)`
  (FluentValidation `TestHelper`).
- Fake a command handler with `fakeHandler.RegisterForTesting()`; fake event
  handlers with `Factory.RegisterTestServices(s => s.AddSingleton<IEventHandler<T>>(fake))`.
