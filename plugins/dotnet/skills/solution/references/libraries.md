# Libraries: versions and licenses

## Versions: resolved at run time, never hard-coded

Package versions in this skill and its siblings are a floor checked on
2026-11-30, not values to copy. Before adding or upgrading a package:

- `dotnet package search <PackageId> --exact-match --format json` and take the
  latest version without a prerelease suffix; or
- the nuget.org flat container:
  `https://api.nuget.org/v3-flatcontainer/<packageid-lowercase>/index.json`
  (every version), then `.../<version>/<packageid-lowercase>.nuspec` for the
  license, the repository URL and the target frameworks.

Check the package supports the solution's target framework, is not deprecated
or vulnerable, and still has releases (a last release years ago is a finding).
Preview packages only on the user's explicit OK. Add packages with
`dotnet add package <PackageId> --version <version>`: with central package
management (set up by `/repo:init`), it writes the version to
`Directory.Packages.props` itself. Never edit that file by hand.

## License policy

The policy follows the **project's** license (`LICENSE`, or
`PackageLicenseExpression`; ask when neither exists).

| Package license | Policy |
| --- | --- |
| Permissive (MIT, Apache-2.0, BSD, ISC, MS-PL, PostgreSQL) | OK |
| Weak copyleft (LGPL, MPL-2.0, EPL) | Flag it: fine as an unmodified dependency, say what modifying or statically linking it would require |
| Strong copyleft (GPL, AGPL) | Refuse, unless the project's license is compatible (a GPL project may use GPL packages) |
| Commercial, source-available, dual-licensed with a revenue threshold (RPL, BUSL, Xceed, "community license") | Flag it and wait for the user's explicit OK, naming the license and the free alternative |
| Dev-time only (analyzers, test tools, code coverage, benchmarks) that never ship with the product | Tolerated, still named in the plan |
| No license, or unclear | Refuse until clarified |

A license can change between majors: check the version being added, not the
package name. Checked on nuget.org on 2026-11-30: MediatR ships under a
commercial dual license from 13.0 (latest 15.x) and AutoMapper from 15.0
(latest 17.x); their 12.x and 14.x lines were the last Apache-2.0 and MIT ones.
Report the licenses of every new package in the plan.

## Known relicensed packages

| Never (now commercial) | Use instead |
| --- | --- |
| MediatR 13+ | Plain handlers, or Mediator (martinothamar, MIT, source-generated) |
| AutoMapper 15+ | Hand-written mapping, or Mapperly (Apache-2.0, source-generated) |
| MassTransit 9+ | Wolverine (MIT), Rebus, Brighter |
| FluentAssertions 8+ | AwesomeAssertions (Apache-2.0), Shouldly |
| Duende IdentityServer, Duende BFF | An external OIDC provider; OpenIddict (Apache-2.0) when the app must issue tokens; an ASP.NET Core BFF with YARP |
| ImageSharp 4+, QuestPDF (community license above a revenue threshold) | Flag; check the license terms with the user |

In update mode, a project pinned to the last free version (MediatR 12,
AutoMapper 14, MassTransit 8, FluentAssertions 7) is a finding with a
migration step, not an emergency: those versions stop receiving fixes.

## When a service has no SDK

Write a dedicated client project rather than scattering `HttpClient` calls
([architecture.md](architecture.md#services-without-an-sdk)).
