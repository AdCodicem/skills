# Known traps: symptom, cause, fix

Search this file for the error code or message first. "Seen" marks a trap hit
in a real deployment (AdCodicem's platform, 2026-12); the others come from the
documentation.

## Region and subscription

| Symptom | Cause | Fix |
| --- | --- | --- |
| `The selected region is currently not accepting new customers` (Seen) | West Europe admits only tenants that already have resources there | Another region (`francecentral`, `northeurope`, `swedencentral`); a support request only for a real sovereignty need |
| `LocationNotAvailableForResourceType` | The type does not exist in that region (Static Web Apps: five regions) | A dedicated location parameter for that resource |
| `MissingSubscriptionRegistration`, `NoRegisteredProviderFound` (Seen: `Microsoft.Web`, `Microsoft.Network`) | Provider not registered; the group-scoped identity cannot register it | Owner: `az provider register -n <ns> --wait` |
| `subscription does not exist` when listing a type right after registration (Seen) | Registration still propagating | Wait a few minutes; it cleared on its own |

## Sign-in

| Symptom | Cause | Fix |
| --- | --- | --- |
| `AADSTS700213: No matching federated identity record found` (Seen) | Credential on `repo:<owner>/<repo>:...` while the token carries the immutable `repo:<owner>@<id>/<repo>@<id>:...` | Rewrite subjects from the numeric IDs; redeploy the platform **by hand** (the deploy identity is the broken one) |
| Same error on one workflow only (a pull request, or a job with an environment) | The token's context differs from the credential's: a pull request run carries `:pull_request`, a job that declares `environment:` carries `:environment:<name>` instead of the branch | One credential per context: `:pull_request`, `:ref:refs/heads/main`, `:environment:<name>` |
| 409 Conflict creating federated credentials | Several credentials of one identity written in parallel | `@batchSize(1)` or chained `dependsOn` |

## RBAC and stacks

| Symptom | Cause | Fix |
| --- | --- | --- |
| Stack fails: no `Microsoft.Resources/deploymentStacks/manageDenySetting/action` (Seen) | `denyDelete` with a Contributor identity | `deny-settings-mode: none` and a `CanNotDelete` lock by the owner on what matters; Stack Owner would let the identity lift its own protection |
| Deployments inside a group fail with a deny assignment | Another stack's deny settings cover that group | No deny settings on a group other stacks deploy into |
| `AuthorizationFailed` on `Microsoft.Authorization/roleAssignments/write` | Contributor cannot assign roles | Assign from the platform repository, or RBAC Administrator with a condition limiting roles and principal types |
| `PrincipalNotFound` | Identity created in the same deployment, not yet replicated | `principalType: 'ServicePrincipal'`; `@retryOn(['PrincipalNotFound'])` |
| `RoleAssignmentExists` | Same assignment already exists under another name (naming scheme changed, identity recreated) | Delete the old assignment, keep `guid(scope, principalId, roleId)` |
| `RoleAssignmentUpdateNotPermitted` | Same name, different principal (identity deleted and recreated) | New name, or delete the assignment first |
| Custom role refused for an action (Seen: `Microsoft.Web/locations/staticSitesOperationStatuses/read`) | The action is not a published operation | Check `az provider operation show`; revert the role, choose another approach |
| `DeploymentStackOutOfSync` | The stack changed since the template was read | Re-run what-if; `--bypass-stack-out-of-sync-error` only after reading the list |
| A resource removed from the code still runs and costs | `detachAll` detaches, never deletes | Delete it by hand once checked |

## Static Web Apps

| Symptom | Cause | Fix |
| --- | --- | --- |
| Action lockfile refuses `Azure/static-web-apps-deploy@v1` (Seen) | `v1` is both a branch and a tag on different commits | SWA CLI pinned, `swa deploy --deployment-token ... --env production` |
| Deployment lands in a preview environment | `swa deploy` defaults `--env` to `preview` | `--env production` |
| Custom domain: `CNAME Record is invalid` | Zone not yet delegated or CNAME not propagated | Gate the binding behind a parameter; delegate first, check with `dig` |
| Custom domain bound, HTTPS works, but the deployment fails or hangs on the operation status (Seen) | The binding's async operation is polled at subscription scope, out of the group-scoped identity's reach | Bind once with the owner's account and keep it out of CI, or a subscription-scope custom role with `Microsoft.Web/locations/operationResults/read` (untested, ADR) |
| `az staticwebapp environment delete` removed production | `--environment-name` defaults to `default` | Always pass `--environment-name pr<n>` |
| Free plan: a fourth preview fails | 3 environments on Free | Delete previews on `pull_request: closed` |
| A workflow and a secret appear in the repository after creating the app | App created with a repository link | Create it without `repositoryUrl` |

## DNS

| Symptom | Cause | Fix |
| --- | --- | --- |
| Site and mail unreachable after changing name servers | Old DS still at the parent: validating resolvers reject Azure's unsigned answers | Disable DNSSEC at the old host first, wait for the DS to vanish plus its TTL, then change NS (Seen: avoided by checking) |
| Mail clients stop auto-configuring after the move (Seen: avoided) | SRV/CNAME of the old zone not copied (`_imaps._tcp`, `_submission._tcp`, `autodiscover`) | Inventory the whole old zone, not only MX/SPF |
| Second TXT value at `@` disappears | One record set per name and type; two resources overwrite each other | One `TXTRecords` array |
| Name servers changed after a redeploy | The zone was deleted and recreated | `CanNotDelete` lock; zones never renamed |
| OVH refuses the name server change | DNSSEC still active at OVH | Disable it in the zone's DNSSEC card, wait (up to 24 h) |

## Cost and budgets

| Symptom | Cause | Fix |
| --- | --- | --- |
| Budget update fails on `startDate` | `startDate` not the first of a month, or in the past beyond the grain, or computed with `utcNow()` | A literal first-of-month date in the parameters file, never changed |
| Free SQL database inaccessible mid-month | `AutoPause` after spending the 100,000 vCore-seconds, often a connection pool or probe keeping it awake | No database in health probes; alert on "Free amount remaining" |
| Log Analytics bill despite the free 5 GB | No daily cap, verbose diagnostic categories | `dailyQuotaGb`, only needed categories |

## Key Vault and Container Apps

| Symptom | Cause | Fix |
| --- | --- | --- |
| `VaultAlreadyExists` / name in use after deleting a vault | Soft-deleted vault keeps its global name | `az keyvault purge` (Owner or Purge Operator) unless purge protection is on: then another name |
| Contributor cannot read a secret | RBAC model: data plane needs Key Vault Secrets User/Officer | Assign the data role |
| Managed certificate for a container app never issues | CNAME not resolvable, missing `asuid` TXT, a CAA without `digicert.com`, or the app scaled to zero during issuance | Records first, `bindingType: 'Auto'` (API 2025-07-01+) |
| Container Apps environment requires a subnet | AVM default `zoneRedundant: true` | `zoneRedundant: false` |
