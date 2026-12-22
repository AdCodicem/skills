# azure

Write, deploy and troubleshoot Azure infrastructure in Bicep without trial and
error: a pre-deployment checklist (region admission, resource providers, what
the deploy identity may and may not do, DNS state), known-good patterns per
service, and a catalog of traps mapped from error message to fix.

Built from a real platform (one subscription, a resource group per site,
GitHub Actions OIDC with group-scoped identities, GitHub Free) and checked
against Microsoft Learn on 2026-12-12.

## Install

```text
/plugin marketplace add AdCodicem/skills
/plugin install azure@adcodicem
```

## Components

| Type | Name | Surfaces | Description |
| --- | --- | --- | --- |
| Skill | `/azure:bicep` | Claude Code, claude.ai | Write, review, deploy and troubleshoot Bicep: checklist, service references (Static Web Apps, DNS, Azure SQL, Container Apps, App Service, Key Vault, budgets, Log Analytics), identities and RBAC, deployment stacks, traps |

On claude.ai the skill is named `azure-bicep`: download `azure-bicep.zip` from
the latest
[`azure-v*` release](https://github.com/AdCodicem/skills/releases?q=azure-v&expanded=true)
and upload it under Customize > Skills.

## Usage

- "Add an Azure SQL database to the infra": runs the checklist for the new
  type (region, provider, permissions), writes the free-offer database with
  Entra-only authentication, and lists the one-time steps the owner must do
  (database user for the app's identity, lock).
- "Le déploiement échoue avec AADSTS700213": finds the trap (immutable OIDC
  subject), explains it and gives the fix, including the manual redeployment
  the broken identity cannot do itself.
- "Bind `www.example.com` to my static web app": checks the delegation and the
  CNAME first, then binds, and warns about the operation status polled at
  subscription scope.

`/repo:init` scaffolds a repository's Bicep module (files, CI, deployment);
this plugin holds the Azure knowledge used while writing and deploying it.

## Requirements

- Azure CLI with Bicep (`az bicep install`) to validate and deploy.
- `dig` (or `nslookup`) for the DNS checks.
- Optional: the Microsoft Learn MCP server, to re-check volatile facts.
