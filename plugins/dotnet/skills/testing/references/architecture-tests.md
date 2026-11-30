# Architecture tests with ArchUnitNET

Architecture tests turn the solution's structure into failing tests: which
layer may depend on which, what a handler or endpoint looks like, what must
stay internal. They are the guardrail that keeps an AI agent (or a hurried
human) from wiring the domain to the database or calling a repository from an
endpoint "just this once".

Standard and complete tiers. Use ArchUnitNET (`TngTech.ArchUnitNET` with the
xUnit v3 integration `TngTech.ArchUnitNET.xUnitV3`, Apache-2.0). NetArchTest
is no longer maintained: migrate its rules when touching them.

## Project

`tests/<Solution>.ArchitectureTests`, referencing every production project it
checks. Load the architecture once per run: loading reads the binaries and is
the slow part.

```csharp
using ArchUnitNET.Domain;
using ArchUnitNET.Loader;
using ArchUnitNET.xUnitV3;
using Xunit;
using static ArchUnitNET.Fluent.ArchRuleDefinition;

namespace Shop.ArchitectureTests;

public sealed class LayerTests
{
    private static readonly Architecture Architecture = new ArchLoader()
        .LoadAssemblies(
            typeof(Shop.Domain.Order).Assembly,
            typeof(Shop.Application.PlaceOrderHandler).Assembly,
            typeof(Shop.Infrastructure.ShopDbContext).Assembly,
            typeof(Program).Assembly)
        .Build();

    private static readonly IObjectProvider<IType> Domain =
        Types().That().ResideInNamespaceMatching(@"^Shop\.Domain(\..*)?$").As("Domain");

    private static readonly IObjectProvider<IType> Infrastructure =
        Types().That().ResideInNamespaceMatching(@"^Shop\.Infrastructure(\..*)?$").As("Infrastructure");

    [Fact]
    public void Domain_should_not_depend_on_infrastructure() =>
        Types().That().Are(Domain).Should().NotDependOnAny(Infrastructure)
            .Because("the domain holds the business rules and knows no persistence")
            .Check(Architecture);
}
```

ArchUnitNET is still 0.x and its fluent API moves between releases: check the
integration namespace and the namespace-matching members (`ResideInNamespace`
and its regex variant) against the installed version, and build to confirm.

## Rules worth having

Start with dependency direction; add the others once the code complies.

### Standard tier

- Domain depends on nothing but the BCL and the value-object library: not on
  Application, Infrastructure, ASP.NET Core or EF Core.
- Application does not depend on Infrastructure or the web project.
- Endpoints (Minimal API handlers, FastEndpoints endpoints) do not reference
  `DbContext` or repositories directly when the solution routes through
  handlers.
- No type outside Infrastructure uses `Microsoft.EntityFrameworkCore`.

### Complete tier, in addition

- Handlers and endpoints are `sealed` and named `*Handler` / `*Endpoint`.
- Domain entities have no public setters.
- Nothing outside the composition root calls `DateTime.Now`,
  `DateTime.UtcNow` or `DateTimeOffset.UtcNow` (use `TimeProvider`).
- Public API surface of library projects stays intentional: implementation
  types are `internal`.

## Practices

- Every rule has a `.Because(...)`: the failure message is what the agent or
  developer reads.
- Name tests like the rest: `Domain_should_not_depend_on_infrastructure`.
- When an existing violation cannot be fixed now, exclude that one type
  explicitly in the rule with a comment and a ticket, never disable the rule.
- Run them in the normal unit suite: they are fast once loaded and need no
  Docker. Build in Debug when they misbehave in Release (ArchUnitNET reads the
  compiled binaries).
