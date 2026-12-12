# Identities, OIDC and RBAC

Checked on 2026-12-12.

## The model

- **One user-assigned managed identity per repository and purpose**: a
  *deploy* identity (trusts `main`) and a read-only *plan* identity (trusts
  `pull_request`), never a client secret, never a publish profile.
- Identities live in a **platform resource group** (`rg-platform`), never in
  the group they deploy to: an identity that sits in its own target group can
  edit its own federated credentials and roles.
- A site's deploy identity gets **Contributor on its own resource group only**.
  Anything wider (a subscription role, Owner, User Access Administrator) is a
  decision recorded in an ADR, with the exact actions it needs.
- GitHub Free has no environments on private repositories: the subject is the
  branch (`:ref:refs/heads/main`) and the workflow runs only on a dispatch from
  `main`. With environments (Pro, Team or public), use
  `:environment:<name>` instead.

## Federated credentials

| Field | Value |
| --- | --- |
| `issuer` | `https://token.actions.githubusercontent.com` |
| `audiences` | `['api://AzureADTokenExchange']`, exactly one |
| `subject` | the subject the token carries, see below |

- **Immutable subjects.** A repository created, renamed or transferred since
  2026-07-15 (or opted in) signs `repo:<owner>@<owner id>/<repo>@<repo id>:<context>`,
  for example `repo:AdCodicem@15627943/infra@1492919419:ref:refs/heads/main`.
  A credential on the name-only form `repo:<owner>/<repo>:...` never matches:
  `AADSTS700213: No matching federated identity record found`. Read the IDs
  with `gh api repos/<owner>/<repo> --jq '[.owner.id, .id]'` and keep them in
  the parameters file. Prefer the immutable form for old repositories too
  (opt in, add the new credential, verify a sign-in, delete the old one)
  ([Entra guide](https://learn.microsoft.com/entra/workload-id/workload-identities-github-immutable-subjects),
  [GitHub changelog](https://github.blog/changelog/2026-04-23-immutable-subject-claims-for-github-actions-oidc-tokens/)).
- **A wrong subject fails silently**: the credential is created, only the
  token exchange fails. Verify with the first workflow run, not with the
  deployment.
- **Serialize credentials of one identity**: concurrent writes under the same
  identity return 409 Conflict. Chain them with `dependsOn` or a loop with
  `@batchSize(1)`; different identities may run in parallel. Passing the list
  to the AVM `user-assigned-identity` module is fine
  ([considerations](https://learn.microsoft.com/entra/workload-id/workload-identity-federation-considerations)).
- Limits: 20 credentials per identity; name 3 to 120 characters, immutable;
  issuer + subject unique; no wildcards. Flexible credentials
  (`claimsMatchingExpression`) are in preview, ARM or `az rest` only.
- A new credential takes a few seconds to propagate: a deployment that creates
  it cannot use it in the same run.
- Changing the deploy identity's own credentials needs a **manual deployment**
  with the owner's account: the broken identity cannot deploy its own fix.

## GitHub side

- Workflow: `permissions: id-token: write, contents: read` on the job;
  `azure/login` (v3) with `client-id`, `tenant-id`, `subscription-id` only.
- `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` and resource
  names are **variables**, not secrets: they identify, they do not
  authenticate.
- Plan jobs on pull requests skip their Azure steps when the variable is empty
  (forks, first run), so the CI gate stays green.

## Role assignments

- Name: `guid(scope, principalId, roleDefinitionId)`. A name cannot change its
  principal, role or scope (`RoleAssignmentUpdateNotPermitted`); an assignment
  recreated under another name fails with `RoleAssignmentExists`: delete the
  old one first ([troubleshooting](https://learn.microsoft.com/azure/role-based-access-control/troubleshooting)).
- Always `principalType: 'ServicePrincipal'` for a managed identity: without
  it, a freshly created identity fails with `PrincipalNotFound` (replication
  delay). `@retryOn(['PrincipalNotFound'], 3)` is the extra belt.
- Contributor **cannot create role assignments, locks or deny assignments**.
  If a site's code must assign roles (its app's identity on its own Key Vault
  or database), give the deploy identity *Role Based Access Control
  Administrator* on its group **with a condition** constraining the roles it
  may assign (for example Key Vault Secrets User only) and the principal type
  ([conditions](https://learn.microsoft.com/azure/role-based-access-control/delegate-role-assignments-examples)).
- Built-in role IDs are stable GUIDs: keep them in one `var roles = {...}`
  with the role name in a comment, or use `subscriptionResourceId(
  'Microsoft.Authorization/roleDefinitions', '<guid>')`.

| Role | ID |
| --- | --- |
| Reader | `acdd72a7-3385-48ef-bd42-f606fba81ae7` |
| Contributor | `b24988ac-6180-42a0-ab88-20f7382dd24c` |
| Owner | `8e3af657-a8ff-443c-a75c-2fe8c4bcb635` |
| Role Based Access Control Administrator | `f58310d9-a9f6-439a-9e8d-f62e7b41a168` |
| Key Vault Secrets User | `4633458b-17de-408a-b874-0445c86b69e6` |
| Key Vault Secrets Officer | `b86a8fe4-44ce-4948-aee5-eccb2c155cd7` |
| AcrPull | `7f951dda-4ed3-4680-a7ca-43fe172d538d` |

Check an ID before use: `az role definition list --name "<role>" --query "[].name" -o tsv`.

## Custom roles

- Only actions that the provider **publishes** can go in a custom role:
  `az provider operation show --namespace Microsoft.Web --query
  "resourceTypes[].operations[].name"` lists them. An action that only shows
  up in an error message or an `Azure-AsyncOperation` URL may not be one.
  Observed: `Microsoft.Web/locations/staticSitesOperationStatuses/read` is
  refused in a custom role (AdCodicem/infra #5, reverted by #6).
- `assignableScopes` cannot be `/` or wildcards; one wildcard per action
  string; 5,000 custom roles per tenant
  ([custom roles](https://learn.microsoft.com/azure/role-based-access-control/custom-roles)).
- Useful custom roles for a solo platform:
  - *Deployment What-If Reader*: `Microsoft.Resources/deployments/*`, with
    Reader, for `what-if --validation-level ProviderNoRbac` from a plan
    identity.
  - *Static Web App Preview Deployer*: `Microsoft.Web/staticSites/read`,
    `listSecrets/action`, `builds/read`, `builds/delete`, for pull request
    previews from the plan identity.

## Resource providers

- A deployment registers the providers its template names, but only if the
  identity holds `<namespace>/register/action` at **subscription** scope.
  An identity limited to its group fails with `MissingSubscriptionRegistration`.
- So the owner registers every namespace once, before the first site
  deployment: `Microsoft.Web`, `Microsoft.Network`, `Microsoft.App`,
  `Microsoft.Sql`, `Microsoft.KeyVault`, `Microsoft.OperationalInsights`,
  `Microsoft.Insights`, `Microsoft.ManagedIdentity`, `Microsoft.Consumption`:
  `az provider register --namespace <ns> --wait`
  ([providers](https://learn.microsoft.com/azure/azure-resource-manager/troubleshooting/error-register-resource-provider)).
- Supporting providers a template does not name (monitoring, security) are
  never auto-registered.
