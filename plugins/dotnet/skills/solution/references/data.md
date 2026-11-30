# Data

EF Core APIs, queries and migrations in detail: `/dotnet:efcore`. Local
databases and migration workers under Aspire: `/dotnet:aspire`. This file holds
the solution-level choices.

## Choosing the store

1. **PostgreSQL first.** Relational data in tables; documents, sparse or
   evolving attributes in `jsonb` columns (indexed with GIN, mapped with EF
   Core JSON columns or complex types). A document database comes only when
   PostgreSQL measurably cannot serve the need (scale-out writes, global
   distribution), and the user agrees.
2. **EF Core when the provider is mature** for the database and the EF version
   (Npgsql, SQL Server, SQLite, Cosmos DB): check it supports the EF Core major
   the solution targets, and whether it supports migrations; check the
   provider's current release at run time. Otherwise use the database's
   **native driver** (MongoDB.Driver rather than an EF provider that trails the
   EF Core major), with hand-written repositories.
3. Dapper only for a few hot read paths where EF Core projections are measured
   too slow.

Never SQLite as a test stand-in for PostgreSQL: integration tests use
Testcontainers with the real engine (`/dotnet:testing`).

## EF Core: code first

- The model is code: entity configuration in `IEntityTypeConfiguration<T>`
  classes next to the module, applied with `ApplyConfigurationsFromAssembly`.
- One `DbContext` per module (complete tier), each with its own schema.
- **Migrations are generated, read and committed**:
  `dotnet ef migrations add <Name>`, then review the generated code and SQL
  (`dotnet ef migrations script --idempotent`) before committing. Never edit an
  applied migration.
- **Migrations are applied once, never at every replica's startup**: a
  migration worker under Aspire, or an EF Core bundle
  (`dotnet ef migrations bundle`) run as a one-shot job before the deployment
  (`/dotnet:aspire`, `references/resources.md` there). Building the migrations
  bundle in CI and the `dotnet ef migrations has-pending-model-changes` check
  belong to `/repo:init`: hand both to it.
- Concurrency tokens on aggregates that are edited concurrently (`xmin` on
  PostgreSQL, `rowversion` on SQL Server).
- Value objects map through the AdCodicem.ValueObjects EF Core conventions
  (`/dotnet:value-objects`).

## Read-only queries

- Queries never track: `AsNoTracking()`, or a read-only context registered
  with `QueryTrackingBehavior.NoTracking`.
- Project to the response type with `Select`; never load an entity graph to
  map it afterwards.
- `AsSplitQuery()` when including several collections; pagination on an
  indexed key; compiled queries for hot paths; `AddDbContextPool` where the
  context holds no per-request state (see the audit caveat below).
- Commands load the aggregate tracked, call its methods, save once.

## Audit fields

Every entity carries `CreatedAt`, `CreatedBy`, `ModifiedAt`, `ModifiedBy`
through an `IAuditable` interface:

- `CreatedBy` and `ModifiedBy` are a **`UserId` value object**: the OIDC `sub`
  of the signed-in user, plus a known `UserId.System` for jobs, seeding and
  migrations. Never a bare `string` or `Guid`.
- `CreatedAt` and `ModifiedAt` are **`DateTimeOffset`** from the injected
  `TimeProvider`.
- A **`SaveChangesInterceptor`** sets them for added and modified entries, so
  no handler stamps them by hand and entities keep private setters.

The `UserId` type, the `ICurrentActor` service, the interceptor and their EF
Core mapping are in `/dotnet:value-objects` ("Audit actor: `UserId`"): follow
it. With `AddDbContextPool`, the interceptor must resolve `ICurrentActor` from
the request's scope, not capture it at pool creation; register a scoped
interceptor with `AddDbContext` unless pooling is measured necessary.

Tests fix the clock with `FakeTimeProvider` and the actor with a substituted
`ICurrentActor`, then assert the four fields after `SaveChanges`.
