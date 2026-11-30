# Packages, versions and licenses

Versions verified on nuget.org on 2026-11-30. They are a floor: resolve the
latest stable version when adding a package
(`dotnet package search <id> --exact-match`), and let Renovate keep them
current. Licenses decide what may be added (see the license policy in
`SKILL.md`).

## Default stack

| Package | Role | Version | License |
| --- | --- | --- | --- |
| `xunit.v3` | Test framework, MTP v2 by default from 4.0 | 4.0.3 | Apache-2.0 |
| `AwesomeAssertions` | Assertions (FluentAssertions 7 fork) | 9.6.0 | Apache-2.0 |
| `AwesomeAssertions.Analyzers` | Assertion suggestions (optional) | 9.0.8 | MIT |
| `NSubstitute` | Test doubles | 6.2.0 | BSD-3-Clause |
| `NSubstitute.Analyzers.CSharp` | Misuse analyzers (optional, last release 2024) | 1.0.17 | MIT |
| `Bogus` | Test data | 35.6.5 | MIT |
| `AdCodicem.ValueObjects.Bogus` | Bogus rules for value objects | 0.3.0 | MIT |
| `Microsoft.Extensions.TimeProvider.Testing` | `FakeTimeProvider` | 11.0.1 | MIT |
| `Microsoft.Testing.Extensions.CodeCoverage` | Coverage on MTP | 18.12.0 | Proprietary (Microsoft), dev-time only |

## Integration, mutation, architecture

| Package | Role | Version | License |
| --- | --- | --- | --- |
| `Microsoft.AspNetCore.Mvc.Testing` | `WebApplicationFactory` | 11.0.0 | MIT |
| `Testcontainers` / `Testcontainers.PostgreSql` (and other modules) | Containers for real dependencies | 4.17.0 | MIT |
| `Respawn` | Database reset | 7.0.0 | Apache-2.0 |
| `WireMock.Net` | HTTP stubs for third-party APIs | 2.35.0 | Apache-2.0 |
| `WireMock.Net.Testcontainers`, `WireMock.Net.Aspire` | WireMock as a container or Aspire resource | 2.35.0 | Apache-2.0 |
| `Aspire.Hosting.Testing` | Closed-box AppHost tests | 17.0.0 | MIT |
| `dotnet-stryker` (tool) | Mutation testing | 5.2.0 | Apache-2.0 |
| `TngTech.ArchUnitNET`, `TngTech.ArchUnitNET.xUnitV3` | Architecture rules | 0.13.5 | Apache-2.0 |

Use the `Microsoft.AspNetCore.Mvc.Testing` and
`Microsoft.Extensions.TimeProvider.Testing` major that matches the target
framework (10.x on `net10.0`).

## Avoid

| Package | Why | Instead |
| --- | --- | --- |
| `FluentAssertions` 8+ | Commercial Xceed license | `AwesomeAssertions` |
| `FluentAssertions` 7.x | Apache-2.0 but frozen | Migrate to `AwesomeAssertions` |
| `NetArchTest.Rules` | No longer maintained | `TngTech.ArchUnitNET` |
| `coverlet.collector` on MTP | VSTest data collector, not supported on MTP | `Microsoft.Testing.Extensions.CodeCoverage` |
| EF Core in-memory provider, SQLite as a PostgreSQL stand-in | Different semantics | Testcontainers with the real engine |

## Coverage

Keep `Microsoft.Testing.Extensions.CodeCoverage`: it is proprietary, but a
dev-time tool that never ships with the product, which the license policy
tolerates. Every test project references it (the shared
`tests/Directory.Build.props` does), and `dotnet test` runs in MTP mode
(`"test": { "runner": "Microsoft.Testing.Platform" }` in `global.json`):

```bash
dotnet test --coverage --coverage-output-format cobertura
```

Formats are `coverage` (default, binary), `xml` and `cobertura`. Each test
application writes its own report under its results directory; leave
`--coverage-output` unset (or add `--results-directory-layout per-module`
before the options, SDK 11) so reports from several projects do not overwrite
each other. Test projects are excluded from the measurement by default. In the
legacy VSTest mode of `dotnet test`, the options go after `--`
(`dotnet test -- --coverage ...`).

Publish the Cobertura files as a CI artifact or to a coverage service; do not
gate on a percentage (gate on the weekly mutation score).

`coverlet.MTP` (MIT) is the open source alternative on MTP;
`coverlet.collector` remains for projects that stay on VSTest.

## Verify

Verify (snapshot testing, `Verify.XunitV3`, 33.8.0) is MIT-licensed source, but
its official NuGet binaries released after 2026-09-01 are covered by the Open
Source Maintenance Fee: organizations using them in revenue-generating
activities with at least US$10,000 annual gross revenue, and government
agencies, must sponsor the project (from US$60 a year for fewer than 40
employees). From v33 a build-time check fails with `SC021` until the project
declares a sponsorship or an exemption in MSBuild. Individuals, non-revenue open
source projects and small organizations are exempt.

Before adding it:

- Open source or personal project: fine, declare the exemption.
- Commercial codebase: flag the fee and get an explicit OK from the user
  (it is a purchasing decision), or use plain assertions instead.
