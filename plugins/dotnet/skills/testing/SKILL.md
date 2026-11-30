---
name: testing
description: 'Write and set up .NET tests: xUnit v3 on Microsoft.Testing.Platform, AwesomeAssertions (never FluentAssertions 8, commercial), NSubstitute, Bogus, FakeTimeProvider; integration tests with WebApplicationFactory, Testcontainers, Respawn, WireMock.Net and Aspire.Hosting.Testing, third-party services substituted, never called; Stryker.NET mutation testing; ArchUnitNET architecture tests; coverage; the MethodName_should_do_something_when_triggered naming; what a minimal, standard or complete project gets. Use when writing, reviewing or fixing C# tests, creating test projects, mocking a dependency or external API, testing time-dependent code, testing against a real database, adding mutation or architecture tests, or replacing FluentAssertions. Examples: "write unit tests for OrderService", "add integration tests for this API", "set up Stryker", "écris les tests de ce handler", "mets en place les tests d''intégration".'
metadata:
  surfaces: claude-code
---

# .NET testing

Write tests that pin behavior through the public surface, run fast and
deterministically, and never touch a third-party service. Set up the test
projects, mutation testing and architecture guardrails that the project's tier
calls for.

## Before acting

1. **Detect the target and test stack** (use `python` if `python3` is missing):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/csharp/scripts/detect_target.py" <path>
   ```

   It reports target frameworks, the `global.json` test runner and the test
   frameworks in use. Write C# the target supports (the `csharp` skill).
2. **Read two or three existing tests** before writing new ones: follow the
   project's framework, folder layout and fixture style. Apply the naming and
   library rules below to new tests; point out, do not rewrite, old tests that
   break them, unless asked.
3. **Find the tier** (`minimal`, `standard`, `complete`, the same tiers as
   `/repo:init`): look for a tier recorded by `/repo:init` in the
   repository docs, otherwise ask once. Default to `standard`.
4. **Load the reference you need**:
   - [references/unit-tests.md](references/unit-tests.md): project setup, naming, AwesomeAssertions, NSubstitute, Bogus, FakeTimeProvider.
   - [references/integration-tests.md](references/integration-tests.md): WebApplicationFactory, Testcontainers, Respawn, WireMock.Net, Aspire.Hosting.Testing, skipping without Docker.
   - [references/mutation-testing.md](references/mutation-testing.md): Stryker.NET configuration, PR and weekly runs, thresholds, runner fallback.
   - [references/architecture-tests.md](references/architecture-tests.md): ArchUnitNET rules.
   - [references/packages.md](references/packages.md): package list, verified versions, licenses, coverage, Verify's fee.
   - Running tests, `dotnet test` on Microsoft.Testing.Platform (MTP), CLI flags
     and per-framework setup: the `tooling` skill,
     [../tooling/references/testing.md](../tooling/references/testing.md). Do not
     repeat those details here.
5. **Resolve versions at write time**: `dotnet package search <id> --exact-match`
   (or the nuget.org API). The versions in `references/packages.md` are a floor
   verified on 2026-11-30, not a pin to copy blindly. Put them in
   `Directory.Packages.props` when the solution uses Central Package Management.

## Rules

### Every test

- **Name**: `[MethodName]_should_[do_something]_when_[triggered]`. The method
  under test in PascalCase, the rest lowercase snake_case; the `when` part is
  optional. `CreateOrder_should_return_created_when_payload_is_valid`,
  `Total_should_include_taxes`. For an endpoint, the method is the handler or
  operation name. Test classes are `<TypeUnderTest>Tests`.
- **Scope the analyzer suppression to tests**: the underscores trip CA1707 and
  IDE1006. Silence them for test code only, in `.editorconfig` under
  `[tests/**.cs]` or in `tests/Directory.Build.props`, never solution-wide
  (snippets in [references/unit-tests.md](references/unit-tests.md#naming)).
- **Test through the public surface. Never test private methods**: no
  reflection, no `InternalsVisibleTo` added just to reach a private helper, no
  making a member public for a test. If a private method is worth testing on
  its own, it is a type waiting to be extracted: say so.
- **One behavior per test**, Arrange / Act / Assert, no logic (`if`, loops) in
  the test body. Use `[Theory]` with `[InlineData]` or `TheoryData<...>` for
  variations of one behavior.
- **Deterministic**: no `DateTime.Now`, `DateTimeOffset.UtcNow`, `Thread.Sleep`
  or `Task.Delay` to wait for something. Inject `TimeProvider` in production
  code and drive it with `FakeTimeProvider` in tests. Seed Bogus.
- **Assertions with AwesomeAssertions** (`using AwesomeAssertions;`). Never add
  FluentAssertions 8 or later: it is under a commercial Xceed license. When a
  project already uses FluentAssertions, say so and offer the migration (same
  API, change the package and the namespace).
- **Substitute only what you own or what crosses a boundary**: NSubstitute for
  interfaces of collaborators and SDK clients. Never mock the type under test,
  `DbContext`, `HttpClient` or value objects.
- **Pass `TestContext.Current.CancellationToken`** to async calls (xUnit v3,
  analyzer xUnit1051).

### Integration tests (all of the above, plus)

- **Real infrastructure in containers**: Testcontainers for the database and the
  broker (PostgreSQL first), the same engine and major version as production.
  Never swap PostgreSQL for SQLite or the EF in-memory provider.
- **Reset state between tests with Respawn**, not by recreating containers.
- **Host the app with `WebApplicationFactory<Program>`**; `UseKestrel()` when a
  real socket is needed (.NET 10+), `ConfigureWebApplicationBuilder` to change
  configuration before the app builds (.NET 11).
- **Third-party services are never called**, not even their sandboxes: WireMock.Net
  for HTTP APIs (point the typed `HttpClient` base address at the stub),
  NSubstitute for SDK clients (replace the registration in
  `ConfigureTestServices`). Tests must pass offline.
- **Closed-box tests of the whole distributed app** with Aspire.Hosting.Testing
  when the solution has an AppHost.
- **Skip, do not fail, when Docker is absent on a developer machine**; fail on CI
  so a broken runner never passes silently.

### What not to do

- No FluentAssertions 8+, no NetArchTest (unmaintained; ArchUnitNET instead).
  NSubstitute is the substitution library: do not add a second one.
- No coverage percentage gate: coverage shows what is not run, the mutation
  score shows what is not checked. The gate is Stryker's weekly full run;
  pull request runs only report.
- No snapshot testing by default. Verify is fine technically, but its NuGet
  binaries carry the Open Source Maintenance Fee for revenue-generating
  organizations: flag it and get an explicit OK before adding it to a commercial
  codebase ([references/packages.md](references/packages.md#verify)).

## Licenses

Follow the project's license policy: permissive packages are fine, weak copyleft
is flagged, strong copyleft is refused unless compatible, and commercial or
source-available packages are flagged and need an explicit OK. Dev-time-only
tools are tolerated: `Microsoft.Testing.Extensions.CodeCoverage` is proprietary
but never ships with the product, so keep it.

## Tiers

| Concern | minimal | standard | complete |
| --- | --- | --- | --- |
| Unit tests (xUnit v3, AwesomeAssertions, NSubstitute, Bogus, FakeTimeProvider) | Yes | Yes | Yes |
| Coverage collected (Microsoft CodeCoverage, Cobertura) | Yes | Yes | Yes |
| Integration tests (WebApplicationFactory, Testcontainers, Respawn, WireMock.Net) | When the app has a database or calls an API | Yes | Yes |
| Aspire closed-box tests (Aspire.Hosting.Testing) | No | When there is an AppHost | When there is an AppHost |
| Architecture tests (ArchUnitNET) | No | Layer and dependency rules | Plus naming, sealing and API-surface rules |
| Stryker on pull requests (incremental, `--since`) | Optional, non-blocking | Non-blocking | Non-blocking |
| Stryker weekly full run on `main` | No | Yes | Yes |
| Stryker.NET `break` threshold (weekly full run only) | 0 (report only) | 60 | 70 |

Projects are `tests/<Project>.UnitTests`, `tests/<Project>.IntegrationTests`
and, from standard, `tests/<Solution>.ArchitectureTests`. Keep unit and
integration tests in separate projects so the fast suite runs without Docker.

## Modes

- **Write tests for existing code**: read the type and its callers, list the
  behaviors (happy path, each validation failure, each branch the public surface
  can reach, edge values, time boundaries), then write one test per behavior.
  Unit tests first; integration tests for persistence, HTTP contracts,
  serialization and middleware.
- **Set up test projects**: create the projects for the tier, the shared
  `tests/Directory.Build.props`, the editorconfig section and
  `stryker-config.json`; run them once. Ask before switching the repository's
  test runner or adding CI jobs: they affect every developer. CI workflow files
  belong to `/repo:init`; give it the job definitions from
  [references/mutation-testing.md](references/mutation-testing.md). When a
  whole solution is being created or updated, `solution`
  (`/dotnet:solution`) runs this mode for the tier it chose.
- **Review tests**: report, in order, tests that call real third-party services
  or depend on the clock or ordering, tests of private methods, weak assertions
  (only `NotBeNull`, no assertion), commercial or stale packages, then naming.
- **Migrate from FluentAssertions**: swap the package for AwesomeAssertions,
  replace `using FluentAssertions` with `using AwesomeAssertions` (and
  `FluentAssertions.*` sub-namespaces), build, fix the few renamed members the
  compiler reports.

## Verify

- `dotnet build` with no new warnings, then run the suites (see the `tooling`
  skill for the MTP command line). New tests must fail when the behavior they
  pin is broken: break it once, run, restore.
- Integration tests: run once with Docker running; they must not reach the
  internet (unplug or block egress if in doubt).
- After a Stryker setup, run `dotnet stryker` once and read the HTML report:
  surviving mutants point to missing assertions.
