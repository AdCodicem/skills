# Deployment stacks, what-if and the pipeline

Checked on 2026-12-12.

## Stacks

A deployment stack records what it manages, so a resource removed from the
code is detached or deleted instead of left behind
([stacks](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deployment-stacks)).

- **Shape for a small platform**: one subscription-scope stack for the
  platform (resource groups, identities, budgets, Log Analytics), and one
  stack per site deploying into its own group (`az stack group create`, or
  `az stack sub create --deployment-resource-group rg-<site>`).
- `--action-on-unmanage` (`--aou`) is required: `detachAll` in production (a
  removed resource stays, delete it by hand once checked), `deleteResources`
  only where losing data is acceptable. `deleteAll` also deletes managed
  resource groups and everything in them.
- **Deny settings need more than Contributor.** Any mode other than `none`
  needs `Microsoft.Resources/deploymentStacks/manageDenySetting/action`
  (built-in *Azure Deployment Stack Owner*); *Azure Deployment Stack
  Contributor* and Contributor manage stacks only with `none`. A site identity
  that is Contributor on its group fails on `denyDelete`
  ([deployment gates](https://learn.microsoft.com/azure/azure-resource-manager/bicep/validation-deployment-gates)).
  Granting Stack Owner lets that identity lift its own deny assignment, so it
  protects nothing against that identity. Prefer `deny-settings-mode: none`
  plus a `CanNotDelete` **management lock** created with the owner's account
  on what must survive (a DNS zone, a database): Contributor cannot remove
  locks.
- A deny assignment on a resource group also blocks deployments of other
  stacks inside it: never put deny settings on a group a site deploys into.
- Deny settings limits: 5 excluded principals (silently ignored beyond, use a
  group), 200 excluded actions, `applyToChildScopes` false by default.
- Known limits: 800 stacks per scope; implicitly created resources are not
  managed; Key Vault secrets cannot be deleted by a stack (detach them);
  moving a managed resource drops its protection; Microsoft Graph resources are
  unsupported; `--bypass-stack-out-of-sync-error` only after reading the
  resource list
  ([known issues](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deployment-stacks-known-issues)).
- A resource renamed in the code is a **new** resource: the stack creates it
  and detaches the old one, which keeps running (and costing) until deleted by
  hand.

## What-if

- `az deployment sub|group what-if` before every deployment, into the job
  summary (`$GITHUB_STEP_SUMMARY`), never into a pull request comment.
- `--validation-level`: `Provider` (default) checks write permission on every
  resource; `ProviderNoRbac` does the full provider preflight with read access
  only, which lets a Reader plan identity run it (plus a custom role with
  `Microsoft.Resources/deployments/*`); `Template` is static. A green
  `ProviderNoRbac` does not prove the deploy identity may deploy
  ([what-if](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if)).
- What-if does not see region admission, quota, name availability (a Key
  Vault name still reserved by a soft-deleted vault) or a custom domain's DNS
  validation: these fail only at deployment. Run
  `az deployment group validate` with the deploy identity when in doubt.
- **Stack what-if** (`az stack-whatif sub|group create --stack-id ...`) shows
  Create/Modify/Delete/Detach against a stack and its drift, once the stack was
  created or updated on or after 2026-08-13. It needs the deploy identity's
  permissions: the released `azure/bicep-deploy` ignores the validation level
  for stacks, so a read-only plan identity cannot run it yet
  ([stack what-if](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deployment-stacks-what-if)).

## GitHub Actions

- `azure/login` v3 (latest v3.1.0) with `client-id`, `tenant-id`,
  `subscription-id`; `azure/bicep-deploy` v2 (v2.5.0 in use) for stacks:

  ```yaml
  - uses: azure/bicep-deploy@<sha> # v2.5.0
    with:
      type: deploymentStack
      operation: create
      scope: subscription            # or resourceGroup
      name: platform
      location: ${{ vars.AZURE_LOCATION }}
      subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
      template-file: main.bicep
      parameters-file: main.bicepparam
      action-on-unmanage-resources: detach
      deny-settings-mode: none
  ```

  ([bicep-deploy](https://github.com/Azure/bicep-deploy)).
- Pin every action by full SHA with a version comment. Before adopting an
  action, check that its tag is not ambiguous: `Azure/static-web-apps-deploy`
  has a branch and a tag both named `v1` on different commits, so action
  lockfiles refuse it. Deploy a static web app with the SWA CLI instead
  ([static web apps](services/static-web-apps.md#deploying-the-content)).
- GitHub Free, private repository: no environments, so `deploy.yml` runs only
  on `workflow_dispatch` from `main` (`if: github.ref == 'refs/heads/main'`),
  with `concurrency` and no cancel-in-progress. A merge deploys nothing.
- First deployment of a platform runs by hand with the owner's account: the
  deploy identity it uses is created by that very deployment. Same for any
  change to the deploy identity's own credentials or roles.
- Outputs the next step needs (a static web app name, a zone's name servers)
  are printed to the summary and copied to repository variables by hand or
  with `gh variable set`.
