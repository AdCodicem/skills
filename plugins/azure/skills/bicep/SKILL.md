---
name: bicep
description: Writes, reviews, deploys and troubleshoots Azure infrastructure in Bicep with deployment stacks and GitHub Actions OIDC, running a pre-deployment checklist (region admission, resource providers, permissions of the deploy identity, DNS state) and a catalog of known traps with their fixes. Covers Static Web Apps, Azure DNS and custom domains, Azure SQL Database (free offer, Entra-only auth), Container Apps and App Service for an API, Key Vault, managed identities and RBAC, budgets and Log Analytics. Use before writing or changing a .bicep or .bicepparam file, before an az deployment or az stack command, when an Azure deployment fails (AADSTS700213, MissingSubscriptionRegistration, AuthorizationFailed, region not accepting new customers, deny settings), or when moving a domain's DNS to Azure. Examples - "add an Azure SQL database to the infra", "why does my deploy fail with AuthorizationFailed", "bind www.example.com to my static web app", "ajoute Key Vault en Bicep", "le déploiement Azure échoue".
metadata:
  surfaces: claude-code, claude-ai
---

# Azure infrastructure in Bicep

Azure punishes guessing: a region that refuses the tenant, a provider not
registered, an action the deploy identity may not do, a DNS record not yet
visible. Each fails only at deployment, one at a time. This skill front-loads
those checks, writes the template to a known-good pattern, and maps each
failure to its cause.

Facts here were checked on 2026-12-12. Azure changes monthly: when a fact
decides the design (a region list, a price, an API version, a preview
feature), re-check it on Microsoft Learn (the Microsoft Learn MCP tools if
available, otherwise the linked page) and say the date you checked.

## Default architecture

Apply unless the repository already decided otherwise (read its `CLAUDE.md`
and `docs/adr/` first; a recorded decision wins):

- One subscription, one resource group per site, a platform group
  (`rg-platform`) holding identities, Log Analytics and budgets.
- A platform repository deploys a **subscription-scope stack**; each site
  repository deploys its own resources into its group.
- GitHub Actions signs in with OIDC to user-assigned managed identities: a
  deploy identity per repository trusting `main`, a read-only plan identity
  trusting `pull_request`. Site deploy identities hold **Contributor on their
  own group only**.
- Every value in `.bicepparam`; Azure Verified Modules pinned exactly; stacks
  with `detachAll` and no deny settings; what-if into the job summary.
- Deployments run on dispatch from `main`; the first platform deployment, and
  any change to the deploy identity itself, runs by hand with the owner's
  account.

## Workflow

### 1. Understand the change

- Read the existing templates, parameters, workflows and ADRs. Identify the
  scope (platform or site), the resources added or changed, and which identity
  will deploy them.
- For each new resource type, open its service reference below before writing.

### 2. Run the pre-deployment checklist

Go through [references/preflight.md](references/preflight.md) for every new
resource type, region or permission. The questions that cause most failures:

1. Does the type exist in the region, and is the tenant admitted there?
2. Is its provider namespace registered?
3. Does the deployment write anything **beyond the resources of its own
   group** (role assignments, locks, deny settings, provider registration,
   subscription-scope operation polling)? Contributor on the group cannot.
4. Does a globally unique name collide with a soft-deleted resource?
5. Do the DNS records a binding validates already resolve publicly?

When a check needs the owner's account or Azure access the session lacks,
give the user the exact command and what result to expect, then continue with
what does not depend on it.

### 3. Decide with the user, not for them

Ask (one question each, with a recommendation) when a check shows that the
plan needs any of:

- a role beyond Contributor on the site's group, or any subscription-scope
  role: offer the manual one-time step by the owner as the alternative, and
  record an accepted exception in an ADR;
- a paid tier where a free one exists (Static Web Apps Standard, App Service
  B1, SQL `BillOverUsage`), with the monthly cost;
- an irreversible setting: Key Vault purge protection, SQL
  `BillOverUsage`, a budget's `startDate`, a resource rename that recreates it;
- a region outside the default one.

### 4. Write the template

Follow [references/authoring.md](references/authoring.md): layout and scope,
AVM modules pinned, language features, linter rules as errors, idempotence
rules. Identities and roles follow
[references/identity-and-rbac.md](references/identity-and-rbac.md).

Service references:

| Service | Reference |
| --- | --- |
| Static Web Apps, previews, custom domains | [services/static-web-apps.md](references/services/static-web-apps.md) |
| Azure DNS, migration from another host, DNSSEC, locks | [services/dns.md](references/services/dns.md) |
| Azure SQL Database, free offer, Entra-only auth | [services/sql.md](references/services/sql.md) |
| API hosting: Container Apps or App Service | [services/app-hosting.md](references/services/app-hosting.md) |
| Key Vault | [services/key-vault.md](references/services/key-vault.md) |
| Log Analytics, budgets, cost | [references/monitoring-and-cost.md](references/monitoring-and-cost.md) |
| Stacks, what-if, GitHub Actions | [references/stacks-and-pipeline.md](references/stacks-and-pipeline.md) |

### 5. Validate before anything reaches Azure

```bash
az bicep lint --file main.bicep
az bicep build --file main.bicep --stdout > /dev/null
az bicep build-params --file main.bicepparam --stdout > /dev/null
az bicep format --file main.bicep   # per file; CI fails on a diff
```

Then a what-if at the deployment's scope (in CI, the plan job writes it to
the summary). Read every Delete, Modify and Create: a Create of something
that already exists means a rename.

### 6. Deploy and verify

- Through the repository's `deploy.yml` (dispatch from `main`), or by hand
  with the owner's account when the change touches the deploy identity.
- Verify the result, not the green run: the endpoint over HTTPS, the outputs
  copied to repository variables, the stack's resources
  (`az stack group show` or `sub show`), the SKUs billed.
- Finish the checklist's "After the deployment" section (locks, outputs).

### 7. When it fails

Search [references/traps.md](references/traps.md) for the error code or the
message. If the trap is there, apply its fix. If not, read the full error
(`az deployment operation group list` or the run's log), find the cause on
Microsoft Learn, then **add the trap to `traps.md`** in a pull request on the
skill's repository, so the next deployment does not rediscover it.

Never fix a failure by widening the deploy identity or by removing a check
without telling the user what it protected.

## Review checklist

For a review of existing Bicep, check that:

- no literal region, name or amount sits in `main.bicep`; a resource type
  with few regions has its own location parameter;
- AVM references are pinned to exact versions; raw resources only where no
  module fits;
- role assignments use `guid(scope, principalId, roleId)` and
  `principalType: 'ServicePrincipal'`;
- federated credential subjects use the immutable form when the repository
  carries it;
- no secret in parameters or outputs, no `utcNow()` in a property, no
  `newGuid()` outside a parameter default;
- stacks use `detachAll` where data lives, deny settings only with an
  identity allowed to set them;
- locks protect DNS zones and databases, created outside the stack;
- what-if output never goes to a pull request comment.
