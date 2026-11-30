# Architecture and CQRS

## Three styles, combinable

| Style | What it organizes | Use when |
| --- | --- | --- |
| **Vertical Slices** | Code by feature: one folder per use case with its endpoint, request, handler, validator and tests | Default inside every project or module: a change touches one folder |
| **Clean Architecture** (or hexagonal) | Dependencies point inward: Domain, Application, Infrastructure, host | The domain is rich (invariants, aggregates, domain events) or must outlive its infrastructure |
| **Modular Monolith** | The solution by bounded context: one module per business capability, each with its own data and a public contract | Several business areas or teams; a possible later split into services |

They nest: a modular monolith whose modules use vertical slices, with Clean
layering only in the modules whose domain needs it. Propose the lightest
combination that fits; say what would make you move up a level.

| Tier | Proposal |
| --- | --- |
| minimal | One project, feature folders. No layers. |
| standard | Vertical slices in the host project, plus a `Domain` project when the domain has invariants worth isolating. |
| complete | Modular monolith: `src/Modules/<Module>/` with slices inside; Clean layering per module where justified. |

Microservices are not a default: propose a separate service only for a
different scaling, release or ownership need, and keep it a module until then.

## Layouts

Standard tier, web API with a rich domain:

```text
src/
  Shop.Api/                 # host: Program.cs, composition root, endpoints per feature
    Features/Orders/CreateOrder/   # CreateOrderEndpoint.cs, CreateOrderCommand.cs, handler, validator
  Shop.Domain/              # entities, value objects, domain events; no infrastructure reference
  Shop.Infrastructure/      # DbContext, migrations, external clients, adapters
  Shop.AppHost/             # Aspire (when there is a dependency)
  Shop.ServiceDefaults/
tests/
  Shop.Api.UnitTests/  Shop.Api.IntegrationTests/  Shop.ArchitectureTests/
docs/architecture.md
```

Complete tier, modular monolith:

```text
src/
  Shop.Host/                         # one host composes the modules
  Modules/Orders/Shop.Orders/        # slices, domain, persistence of the module
  Modules/Orders/Shop.Orders.Contracts/   # the only project other modules may reference
  Modules/Billing/...
  Shared/Shop.SharedKernel/          # value objects shared by every module (UserId, Money)
```

Rules for modules:

- A module references other modules' `Contracts` only (commands, queries,
  integration events, DTOs), never their internals or their tables.
- Each module owns its schema (one `DbContext` per module, one PostgreSQL
  schema each); no cross-module joins.
- Modules talk in process through the contracts (a query handler or an
  in-process message); move to a broker only when a module becomes a service.
- Architecture tests enforce these rules (`/dotnet:testing`,
  `references/architecture-tests.md` there).

Worker, library and CLI projects stay flat at the minimal tier; a large worker
follows the same slice layout per message type.

## Agent-friendly rules

- One feature, one folder: an agent finds everything a change needs in one place.
- Names say what things do (`CreateOrder`, not `OrderManager`); no generic
  `Helpers` or `Utils` folders.
- Composition in one place per project (`Program.cs` calling one `AddXxx`
  extension per module or concern).
- `docs/architecture.md` states the layout, the dependency rules and "where to
  put a new feature"; architecture tests make the rules fail the build.
- Fast, deterministic tests: an agent relies on them as its feedback loop.

## CQRS by size

Separate commands (change state, return little) from queries (read, never
change state). Pick the mechanism by size:

| Size | Mechanism | Notes |
| --- | --- | --- |
| Small | **Plain handlers**: one class per use case, injected directly into the endpoint | No library. Cross-cutting concerns in endpoint filters or decorators. |
| Medium | **Mediator** (martinothamar, MIT): source-generated, `ICommand`/`IQuery`, pipeline behaviors | When several pipeline behaviors (validation, transactions, logging) pay off. |
| Large, messaging | **Wolverine** (MIT): in-process and broker messaging, durable inbox and outbox, sagas | When the solution needs asynchronous messages, retries and an outbox. Check its .NET 11 support at the version you resolve. |

Never MediatR 13+, AutoMapper 15+ or MassTransit 9+: they are now commercial.
Keep a pinned free version only when the user decides to; otherwise migrate:
MediatR to plain handlers or Mediator, AutoMapper to hand-written mapping or
Mapperly (Apache-2.0, source-generated), MassTransit to Wolverine, Rebus or
Brighter.

Queries read through a no-tracking context and project straight to the
response ([data.md](data.md)); they never load aggregates.

## Domain

- Entities keep invariants in methods, not public setters; aggregates are the
  unit of consistency.
- Domain primitives are value objects (`/dotnet:value-objects`): identifiers,
  emails, amounts, codes.
- Domain events are raised by entities and dispatched after `SaveChanges`.
- No infrastructure type (DbContext, HttpClient, ILogger providers) in the domain.

## Services without an SDK

When the solution calls an HTTP service that ships no .NET SDK, create a
dedicated client project (`src/Clients/Shop.Clients.Carrier/`):

- generated from the provider's OpenAPI document when there is one (Kiota,
  NSwag, or Refit with Refitter: check the generator accepts the document's
  OpenAPI version), otherwise a typed `HttpClient`;
- exposes an interface and the provider's DTOs mapped to the solution's types;
- registers itself with `AddCarrierClient(configuration)`, with the standard
  resilience handler and options validated at startup;
- is substituted in tests (NSubstitute for the interface, WireMock.Net for the
  HTTP contract); the real service is never called from tests.
