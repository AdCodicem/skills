# Pre-deployment checklist

Run it before writing the template of a new resource type, and again before
its first deployment. Each line says what to check, how, and what a failure
means. Commands need the owner's account (`az login`) unless noted; when they
cannot run (no Azure access in the session), list them for the user instead of
guessing the result.

## 1. Region

- [ ] The resource type exists in the chosen region:
  `az provider show -n <namespace> --query "resourceTypes[?resourceType=='<type>'].locations" -o tsv`.
- [ ] The tenant is admitted to the region: West Europe refuses tenants
  without resources there ("not accepting new customers"); no API lists
  admissions, so for any region the tenant has never used, run
  `az deployment group validate` (or a what-if at `Provider` level) once
  ([region access](https://learn.microsoft.com/azure/azure-resource-manager/troubleshooting/error-region-access-policy)).
- [ ] A type with few regions (Static Web Apps: `westus2`, `centralus`,
  `eastus2`, `westeurope`, `eastasia`) has its own location parameter.
- [ ] Offers tied to a region (the SQL free offer binds the subscription to
  the region of its first free database) are placed deliberately.

## 2. Subscription

- [ ] Every provider namespace the templates use is registered:
  `az provider show -n <ns> --query registrationState`. Register missing ones
  with the owner's account (`az provider register -n <ns> --wait`): a deploy
  identity scoped to a group cannot.
- [ ] Quotas for compute types (`az vm list-usage -l <region>`, Container Apps
  environments per region) when deploying anything sized.
- [ ] A new subscription: Cost Management may need 48 h before budgets work.

## 3. Identity and permissions

- [ ] The federated credential's subject matches the token's: immutable form
  `repo:<owner>@<owner id>/<repo>@<repo id>:...` for a repository created,
  renamed or transferred since 2026-07-15 (`gh api repos/<o>/<r> --jq
  '[.owner.id, .id]'`).
- [ ] List every **write outside the resource group's resources** the
  deployment will do, and who holds it. Contributor on the group cannot:
  create role assignments, locks or deny assignments; register providers; read
  operation statuses polled at subscription scope (Static Web Apps custom
  domains); write at subscription scope. Each one is either done once by the
  owner, or granted narrowly and recorded in an ADR.
- [ ] Every custom role action exists in
  `az provider operation show --namespace <ns>`.
- [ ] The deploy identity is not changing its own credentials or roles in the
  same run (needs a manual run with the owner's account).

## 4. Names and leftovers

- [ ] Globally unique names are free: Key Vault (`az keyvault list-deleted`
  for a soft-deleted vault holding the name), storage accounts, SQL servers,
  static web app hostnames are generated.
- [ ] A rename is intended: it creates a new resource and detaches the old
  one, which keeps costing until deleted by hand.

## 5. DNS and domains

- [ ] Before binding a custom domain: the zone is delegated
  (`dig NS <domain> @8.8.8.8` returns Azure's servers) and the CNAME or TXT
  resolves publicly.
- [ ] Before changing name servers: no DS at the parent (`dig DS <domain>
  @8.8.8.8` empty) for at least its TTL, and every record of the old zone
  (mail, SRV, verification TXT) is in the new one.

## 6. Template and preview

- [ ] `az bicep lint`, `build`, `build-params` and `format` pass.
- [ ] What-if at the deploy scope, read in full: no unexpected Delete or
  Modify, no resource recreated because its name changed.
- [ ] The stack's `actionOnUnmanage` is `detachAll` wherever data lives, and
  `denySettingsMode` is `none` unless the identity is Stack Owner.

## 7. After the deployment

- [ ] The run's outputs are copied where the next step needs them (repository
  variables, the registrar's name servers).
- [ ] Each new resource answers: the site over HTTPS on its custom domain, the
  API's health endpoint, a sign-in to the database with the app's identity.
- [ ] Locks are created by the owner on what must not be deleted (DNS zones,
  database server).
- [ ] Costs: the resources' SKUs are those intended
  (`az resource list -g <rg> --query "[].{n:name,t:type,s:sku.name}" -o table`).
