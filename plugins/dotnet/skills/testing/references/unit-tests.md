# Unit tests

xUnit v3 on Microsoft.Testing.Platform, AwesomeAssertions, NSubstitute, Bogus
and `FakeTimeProvider`. Running tests and the MTP command line are in the
`tooling` skill ([../../tooling/references/testing.md](../../tooling/references/testing.md)).

## Project setup

Shared settings for every test project go in `tests/Directory.Build.props`.
It must import the parent file, which MSBuild otherwise stops looking for:

```xml
<Project>
  <Import Project="$([MSBuild]::GetPathOfFileAbove('Directory.Build.props', '$(MSBuildThisFileDirectory)../'))" />

  <PropertyGroup>
    <!-- xUnit v3 test projects are stand-alone executables. -->
    <OutputType>Exe</OutputType>
    <IsPackable>false</IsPackable>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="xunit.v3" />
    <PackageReference Include="AwesomeAssertions" />
    <PackageReference Include="NSubstitute" />
    <PackageReference Include="Bogus" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" />
    <PackageReference Include="Microsoft.Testing.Extensions.CodeCoverage" />
  </ItemGroup>
</Project>
```

Versions live in `Directory.Packages.props` (Central Package Management); see
[packages.md](packages.md). `xunit.v3` 4.x runs on MTP v2 by default; the
repository opts `dotnet test` into MTP in `global.json` (the `tooling` skill
owns that switch, ask before changing it).

A unit test project then only references the project under test:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="..\..\src\Shop.Ordering\Shop.Ordering.csproj" />
  </ItemGroup>
</Project>
```

Optional: `NSubstitute.Analyzers.CSharp` catches substitutes set up on
non-virtual members. Its last release (1.0.17) dates from 2024: keep it if it
helps, do not expect fixes. `AwesomeAssertions.Analyzers` suggests better
assertions.

## Naming

`[MethodName]_should_[do_something]_when_[triggered]`: the method under test in
PascalCase, the rest lowercase snake_case, `when` optional.

```text
CreateOrder_should_return_created_when_payload_is_valid
CreateOrder_should_return_validation_problem_when_quantity_is_zero
Total_should_include_taxes
Renew_should_extend_expiry_by_one_year_when_subscription_is_active
```

The underscores trip CA1707 (identifiers should not contain underscores, raised
with `AnalysisMode` `All` or `latest-all`) and IDE1006 (naming rules). Suppress
them **for test code only**. Preferred, in the root `.editorconfig` (the path is
relative to the file, so this matches every `.cs` file under `tests/`):

```ini
[tests/**.cs]
dotnet_diagnostic.CA1707.severity = none
dotnet_diagnostic.IDE1006.severity = none
```

Or in `tests/Directory.Build.props`, which covers the build but not every IDE
view:

```xml
<PropertyGroup>
  <NoWarn>$(NoWarn);CA1707;IDE1006</NoWarn>
</PropertyGroup>
```

Never put either in the solution-wide section or the root
`Directory.Build.props`: production code keeps the .NET naming rules.

## Public surface only

- Test a type through its public (or `internal`, when the project already
  exposes internals to tests) members. A private method is covered by the tests
  of the public member that calls it.
- Hard to reach a branch through the public surface? Either it is dead code, or
  the logic deserves its own type with its own public API. Say which, do not
  reach in with reflection.
- Do not add `InternalsVisibleTo`, make members `public` or `protected virtual`,
  or add test-only constructors just to write a test.

## Structure

```csharp
using AwesomeAssertions;
using Microsoft.Extensions.Time.Testing;
using NSubstitute;
using Xunit;

namespace Shop.Ordering.UnitTests;

public sealed class OrderServiceTests
{
    private static readonly DateTimeOffset Now = new(2026, 3, 15, 9, 30, 0, TimeSpan.Zero);

    private readonly FakeTimeProvider _time = new(Now);
    private readonly IOrderRepository _orders = Substitute.For<IOrderRepository>();
    private readonly IPaymentGateway _payments = Substitute.For<IPaymentGateway>();
    private readonly OrderService _sut;

    public OrderServiceTests() => _sut = new OrderService(_orders, _payments, _time);

    [Fact]
    public async Task PlaceOrder_should_stamp_the_order_with_the_current_time()
    {
        var request = OrderRequests.Valid().Generate();

        var order = await _sut.PlaceOrder(request, TestContext.Current.CancellationToken);

        order.PlacedAt.Should().Be(Now);
    }

    [Fact]
    public async Task PlaceOrder_should_not_save_when_payment_is_declined()
    {
        _payments.ChargeAsync(Arg.Any<Money>(), Arg.Any<CancellationToken>())
            .Returns(PaymentResult.Declined("insufficient funds"));

        var act = () => _sut.PlaceOrder(OrderRequests.Valid().Generate(), TestContext.Current.CancellationToken);

        await act.Should().ThrowAsync<PaymentDeclinedException>()
            .WithMessage("*insufficient funds*");
        await _orders.DidNotReceive().AddAsync(Arg.Any<Order>(), Arg.Any<CancellationToken>());
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-1)]
    public async Task PlaceOrder_should_reject_the_request_when_quantity_is_not_positive(int quantity)
    {
        var request = OrderRequests.Valid().RuleFor(r => r.Quantity, quantity).Generate();

        var act = () => _sut.PlaceOrder(request, TestContext.Current.CancellationToken);

        await act.Should().ThrowAsync<ArgumentOutOfRangeException>();
    }
}
```

- xUnit creates one class instance per test: fields are fresh for each test, so
  no shared mutable state.
- `TestContext.Current.CancellationToken` is cancelled on timeout or when the
  run is stopped; pass it on.
- `async void` tests are not supported in v3: return `Task` or `ValueTask`.
- Fixtures implementing `IAsyncLifetime` return `ValueTask` from
  `InitializeAsync` and `DisposeAsync` in v3.

## AwesomeAssertions

Fork of FluentAssertions 7 under Apache-2.0, maintained by the community, same
API under the `AwesomeAssertions` namespace. FluentAssertions 8 and later is
licensed commercially by Xceed: never add it. FluentAssertions 7.x is still
Apache-2.0 but frozen; migrate it when convenient.

| Check | Assertion |
| --- | --- |
| Value | `result.Should().Be(42);` |
| Object graph | `order.Should().BeEquivalentTo(expected, o => o.Excluding(x => x.Id));` |
| Collection | `lines.Should().HaveCount(2).And.OnlyContain(l => l.Quantity > 0);` |
| Exception | `await act.Should().ThrowAsync<InvalidOperationException>().WithMessage("*closed*");` |
| No exception | `await act.Should().NotThrowAsync();` |
| Date | `expiry.Should().Be(Now.AddYears(1));` (exact with `FakeTimeProvider`, no `BeCloseTo`) |
| HTTP | `response.StatusCode.Should().Be(HttpStatusCode.Created);` |
| Several at once | `using (new AssertionScope()) { ... }` reports every failure |

Migration: replace the package, replace `using FluentAssertions` (and
`FluentAssertions.Execution`, `FluentAssertions.Extensions`...) with the
`AwesomeAssertions` equivalents, build, and fix what the compiler reports.

## NSubstitute

```csharp
var gateway = Substitute.For<IPaymentGateway>();
gateway.ChargeAsync(Arg.Is<Money>(m => m.Amount > 0), Arg.Any<CancellationToken>())
    .Returns(PaymentResult.Approved("tx-1"));

await gateway.Received(1).ChargeAsync(Arg.Any<Money>(), Arg.Any<CancellationToken>());
gateway.DidNotReceiveWithAnyArgs().Refund(default!, default);
```

- Substitute interfaces (or abstract classes) you own, and SDK client
  interfaces at the boundary. A substitute on a non-virtual member silently does
  nothing: that is what the analyzers catch.
- Prefer asserting on outcomes (return values, state) over `Received` calls;
  verify calls only when the call is the behavior (sending an email, charging a
  card).
- Do not substitute value objects, DTOs, `DbContext` (integration test
  instead), `HttpClient` (WireMock.Net instead) or the type under test.

## Bogus

```csharp
internal static class OrderRequests
{
    public static Faker<CreateOrderRequest> Valid() =>
        new Faker<CreateOrderRequest>()
            .UseSeed(1234)
            .StrictMode(true)
            .RuleFor(r => r.CustomerId, f => f.Random.Guid())
            .RuleFor(r => r.Sku, f => f.Commerce.Ean13())
            .RuleFor(r => r.Quantity, f => f.Random.Int(1, 10));
}
```

- Seed every faker (`UseSeed`) so failures reproduce; `StrictMode(true)` fails
  when a new property has no rule.
- One builder per aggregate or request in the test project, overridden per test
  with `RuleFor` for the value the test is about. Spell out in the test any
  value the assertion depends on.

### Value objects (AdCodicem.ValueObjects)

When the solution uses AdCodicem.ValueObjects, add
`AdCodicem.ValueObjects.Bogus`: it draws values that respect the rules each
value object declares, deterministic under `UseSeed`.

```csharp
using AdCodicem.ValueObjects.Bogus;

var orders = new Faker<Order>()
    .UseSeed(1234)
    .StrictMode(true)
    .RuleForValueObjects()                         // every value-object member
    .RuleFor(o => o.Note, f => f.Lorem.Sentence());

var faker = new Faker();
Quantity quantity = faker.ValueObject<Quantity>(); // a single valid value
```

`ValueObject<TSelf>()` and `RuleForValueObjects()` draw from the rules the type
declares in its schema (length, range, pattern...). A rule written in code, a
checksum for instance (IBAN, card number), is not in the schema: drawing such a
type without a generator throws `ValueObjectSamplingException`. Give it a
generator of candidate values, kept once the type's rules accept them, and put
that rule after `RuleForValueObjects()` so it wins:

```csharp
var payments = new Faker<Payment>()
    .UseSeed(1234)
    .StrictMode(true)
    .RuleForValueObjects()
    .RuleFor(p => p.Iban, f => f.ValueObject<Iban, string>(g => g.Finance.Iban()));
```

`ValueObjectSamplerOptions` (namespace `AdCodicem.ValueObjects.Testing.Data`,
`Use<TSelf, TValue>(...)`) registers such generators once for every draw.

See the `value-objects` skill ([../../value-objects/SKILL.md](../../value-objects/SKILL.md#test-data-with-bogus)) for the value objects themselves and their test-data packages.

## Time: FakeTimeProvider

Production code takes a `TimeProvider` (registered as `TimeProvider.System`)
and uses `DateTimeOffset`. Tests use `FakeTimeProvider` from
`Microsoft.Extensions.TimeProvider.Testing` (namespace
`Microsoft.Extensions.Time.Testing`).

```csharp
[Fact]
public void IsExpired_should_be_true_when_the_term_has_elapsed()
{
    var time = new FakeTimeProvider(new DateTimeOffset(2026, 1, 31, 23, 59, 0, TimeSpan.Zero));
    var subscription = Subscription.Start(time, TimeSpan.FromDays(30));

    time.Advance(TimeSpan.FromDays(30));

    subscription.IsExpired(time).Should().BeTrue();
}
```

- Start from an explicit instant; the default is 2000-01-01 UTC, which hides
  leap-year and month-end bugs. Test boundaries on purpose: midnight, month end,
  February 29, daylight saving transitions (`SetLocalTimeZone`).
- `Advance` and `SetUtcNow` fire due timers, so `Task.Delay(..., time)`,
  `PeriodicTimer` and `CreateTimer` driven by the provider complete without
  waiting. Time never goes backwards (`SetUtcNow` to the past throws).
- `AutoAdvanceAmount` moves time on each read, for code that polls the clock.
- Code that calls `DateTime.Now` or `DateTimeOffset.UtcNow` directly cannot be
  tested deterministically: inject `TimeProvider` first and say so.
