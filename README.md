# AdCodicem skills

[![CI](https://github.com/AdCodicem/skills/actions/workflows/ci.yml/badge.svg)](https://github.com/AdCodicem/skills/actions/workflows/ci.yml)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17320/badge)](https://www.bestpractices.dev/projects/17320)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/AdCodicem/skills/badge)](https://scorecard.dev/viewer/?uri=github.com/AdCodicem/skills)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

My personal [Claude Code](https://code.claude.com) plugin marketplace: skills,
subagents, hooks and MCP servers, grouped into thematic plugins. Skills marked
as portable also work on claude.ai and through the Claude API.

## Install in Claude Code

```text
/plugin marketplace add AdCodicem/skills
/plugin install dotnet@adcodicem
```

On Claude Code 2.1.275 or later, one line does both:
`/plugin install dotnet --marketplace AdCodicem/skills`.

Third-party marketplaces do not auto-update by default. Turn it on under
`/plugin` > Marketplaces, or run `/plugin marketplace update adcodicem`.

## Plugins

| Plugin | Skills | Surfaces | Description |
| --- | --- | --- | --- |
| [repo](plugins/repo) | `/repo:init`, `/repo:docs`, `/repo:compliance` | Claude Code, claude.ai (except `/repo:compliance`) | Scaffold or audit a GitHub repository in any language: CI, releases, dependency updates, security, infrastructure; write and organize its documentation with Diátaxis; check its OpenSSF claims |
| [dotnet](plugins/dotnet) | `/dotnet:solution`, `/dotnet:csharp`, `/dotnet:runtime-libraries`, `/dotnet:aspnetcore`, `/dotnet:fastendpoints`, `/dotnet:efcore`, `/dotnet:tooling`, `/dotnet:testing`, `/dotnet:value-objects`, `/dotnet:aspire`, `/dotnet:migrate` | Claude Code | Write, review, modernize and upgrade code with C# 14/15 and .NET 10/11 |
| [azure](plugins/azure) | `/azure:bicep` | Claude Code, claude.ai | Write, deploy and troubleshoot Azure infrastructure in Bicep: pre-deployment checklist, per-service patterns, catalog of deployment traps |
| [security](plugins/security) | `/security:harden` | Claude Code, claude.ai | Audit and harden an application and its runtime against OWASP ASVS 5.0, the Top 10:2025, the API Security Top 10 and CIS benchmarks, with a .NET module |

Versions and changelogs: see each plugin's `CHANGELOG.md` and the
[releases](https://github.com/AdCodicem/skills/releases) (tags `<plugin>-v<version>`).

## Use on claude.ai or the Claude API

Outside Claude Code, skills are not namespaced, so a skill is named
`<plugin>-<skill>` (for example `repo-init`).

- **claude.ai**: download `<plugin>-<skill>.zip` from the plugin's latest
  release and upload it under Customize > Skills.
- **Claude API**: skills that target the API are uploaded to the workspace
  automatically on release. They also come as zips in the release, for
  `POST /v1/skills`.

## Contribute

[CONTRIBUTING](CONTRIBUTING.md) says how to set up the repository, add a plugin
or a skill, and open a pull request.

- [Conventions](docs/conventions.md): repository layout, naming, portability, scripts, hooks, MCP servers
- [Testing](docs/testing.md): the four test layers, none of them billed
- [Releasing](docs/releasing.md): release-please, packaging, publishing; [GitHub setup](docs/release-setup.md), once
- [Architecture](docs/architecture.md): what ships, actors, interfaces, related repositories, dependencies
- [Decision records](docs/adr): why the repository is shaped this way
- [Governance](GOVERNANCE.md), [security policy](SECURITY.md), [security assessment](docs/security-assessment.md)

## License

[MIT](LICENSE)
