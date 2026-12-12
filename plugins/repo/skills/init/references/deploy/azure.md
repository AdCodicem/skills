# Deployment: Azure

Three services, one way in: `azure/login` with **OpenID Connect**, a
user-assigned managed identity (or an Entra application) that trusts the
repository's GitHub environments, and no stored credential. No publish profile,
no client secret.

Troubleshooting a failed deployment, or a service not covered here (DNS,
Azure SQL, Key Vault, custom domains): `/azure:bicep`, when the `azure` plugin
is installed.

The shared model (staging on merge, production on approval, the hand-over from
`release.yml`) is in [model.md](model.md).
The Azure resources themselves come from the infrastructure module
([Bicep or Pulumi](../iac/choosing.md)), which also creates the identity and
its federated credentials.

## Sign-in

- One identity per environment (`id-{{project}}-staging`,
  `id-{{project}}-production`), each with a **federated credential** whose
  subject is the GitHub environment:
  `repo:{{owner}}/{{repo}}:environment:staging` and
  `repo:{{owner}}/{{repo}}:environment:production`, issuer
  `https://token.actions.githubusercontent.com`, audience
  `api://AzureADTokenExchange`. A job outside that environment, or a pull
  request from a fork, cannot obtain a token.
- **Write the subject the token actually carries.** GitHub issues the
  immutable subject `repo:{{owner}}@<owner id>/{{repo}}@<repo id>:environment:<name>`
  for every repository created, renamed or transferred since 2026-07-15, and
  for an older one that opted in; older repositories keep the name-only form
  above. A federated credential on the name-only form never matches an
  immutable token (`AADSTS700213: No matching federated identity record`).
  Read the two numeric IDs with `gh api repos/{{owner}}/{{repo}} --jq
  '[.owner.id, .id]'`, keep them in the parameters file, and prefer the
  immutable form even for an old repository (opt it in from the repository's
  OIDC settings): a recycled owner or repository name cannot match it
  ([GitHub changelog](https://github.blog/changelog/2026-04-23-immutable-subject-claims-for-github-actions-oidc-tokens/),
  [OIDC reference](https://docs.github.com/en/actions/reference/security/oidc),
  [Entra migration](https://learn.microsoft.com/entra/workload-id/workload-identities-github-immutable-subjects)).
- Each identity gets the narrowest role on its own resources: `Website
  Contributor` on the web app, `Contributor` on the static web app (to read its
  deployment token), `Container Apps Contributor` on the container app. Never a
  subscription-wide role.
- Each GitHub environment holds `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`,
  `AZURE_SUBSCRIPTION_ID` and the resource names as **variables**: they
  identify, they do not authenticate.
- The deploy job declares `id-token: write` and runs in the environment.

## Regions and capacity

Checked on 2026-12-12; re-check before choosing a region.

- **West Europe refuses new tenants.** Azure restricts `westeurope` to tenants
  that already have resources there: any other tenant gets `The selected region
  is currently not accepting new customers`, for every service. The way out is another
  region; a support request ("Unable to access West Europe region") is meant
  only for a tenant already there or with a data-sovereignty need
  ([location ineligible](https://learn.microsoft.com/azure/azure-resource-manager/troubleshooting/error-region-access-policy)).
  Prefer `francecentral` (or `northeurope`, `swedencentral`) for everything
  regional.
- **Static Web Apps exists in five regions only**: `westus2`, `centralus`,
  `eastus2`, `westeurope` and `eastasia`. With West Europe closed, a new tenant
  has **no European region** for a static web app. That matters little: the
  static content is served from Microsoft's global edge whatever the region;
  the region only holds the resource's metadata and the managed Functions API.
  Pick `eastus2` (or `centralus`) and keep an API that must stay in Europe in
  its own App Service, Container Apps or Functions app (linked backend on
  Standard, or called directly with CORS)
  ([FAQ: region](https://learn.microsoft.com/azure/static-web-apps/faq#how-do-i-ensure-my-app-is-deployed-to-a-specific-azure-region)).
- Give the static web app **its own location parameter** (`staticWebAppLocation`)
  instead of the resource group's: the group, Log Analytics and the rest stay
  in a European region, and a region change touches one value. Moving an
  existing static web app means recreating it (new default hostname, custom
  domains re-validated).
- Check before deploying, with the user's account:
  `az provider show -n Microsoft.Web --query "resourceTypes[?resourceType=='staticSites'].locations"`.
  The list says where the type exists, not where the tenant is admitted: only a
  deployment (or `az deployment group validate`) shows the West Europe refusal.

## Resource providers

- A deployment registers the providers of the resources it declares, but only
  when its identity may: registering needs
  `Microsoft.Resources/subscriptions/providers/register/action` at
  **subscription** scope, which a deploy identity limited to its resource group
  does not have. It then fails with `MissingSubscriptionRegistration`.
- So the subscription owner registers, once, every provider the deployments use
  (`Microsoft.Web` for Static Web Apps and App Service, `Microsoft.Network` for
  DNS zones, `Microsoft.App` for Container Apps, `Microsoft.OperationalInsights`,
  `Microsoft.Insights`, `Microsoft.ManagedIdentity`, `Microsoft.Sql`...):
  `az provider register --namespace <namespace> --wait`. Never widen the deploy
  identity to a subscription role for it
  ([provider registration](https://learn.microsoft.com/azure/azure-resource-manager/troubleshooting/error-register-resource-provider)).

## Static Web Apps (static front ends)

Template: `templates/deploy/azure-static-web-apps/deploy.yml`.

- **Plan**: Free for a personal site (2 custom domains, 3 staging
  environments, 250 MB, managed Functions only, preconfigured authentication,
  no SLA); Standard (about 9 USD a month per app) for production with an SLA,
  5 custom domains, 10 staging environments, 500 MB, a linked backend (bring
  your own Functions, App Service, Container Apps or API Management), custom
  authentication providers and private endpoints. The Dedicated plan was
  retired on 2025-10-31. Switching between Free and Standard is a property
  change, not a redeployment
  ([plans](https://learn.microsoft.com/azure/static-web-apps/plans)).
- `staging` deploys to the **named environment** `staging` of the same static
  web app (`deployment_environment: staging`), at a stable
  `<host>-staging.<region>.azurestaticapps.net` URL; `production` deploys to
  its production environment (empty `deployment_environment`). Custom domains
  apply to production only.
- The action needs the app's deployment token. The job reads it at run time
  with `az staticwebapp secrets list ... --query properties.apiKey`, masks it,
  and passes it on: nothing is stored in GitHub. Do not let Static Web Apps
  write its own workflow and secret when creating the resource; create it
  without a GitHub link (from Bicep or Pulumi).
- Prebuilt: `skip_app_build: true`, `app_location: dist`,
  `output_location: ""`; `staticwebapp.config.json` must be in `dist/`
  (navigation fallback for the single-page application, headers).
- Pull request previews of Static Web Apps are not used: they would need the
  token in pull request workflows.
- Rollback: dispatch `deploy.yml` with the previous tag.

## App Service (server applications)

Template: `templates/deploy/azure-app-service/deploy.yml`.

- With **deployment slots** (Standard tier and up): `staging` deploys to the
  `staging` slot; `production` deploys to a `release` slot, smoke-checks it,
  then swaps it into production (`az webapp deployment slot swap`). The swap
  warms the new version up before it takes traffic, and the previous version
  stays in `release`: **rollback is the same swap again**.
- Without slots (Free and Basic tiers): `AZURE_WEBAPP_SLOT` empty, the job
  deploys straight to production; rollback is a dispatch with the previous tag.
- Code: `azure/webapps-deploy` with the published folder. Containers (Web App
  for Containers): the same action with `images:` pointing at the `sha-<commit>`
  image from [ghcr.md](ghcr.md), and no build job.
- Mark slot-specific settings (connection strings that differ per slot) as
  deployment slot settings, so a swap does not carry them.

## Container Apps (containers)

Template: `templates/deploy/azure-container-apps/deploy.yml`.

- One container app per environment (`{{project}}-staging`, `{{project}}`),
  in one Container Apps environment or two.
- The job runs `az containerapp update --image ghcr.io/<owner>/<repo>:sha-<commit>
  --revision-suffix <version>-r<run>`: a new revision of the image
  [`container.yml`](ghcr.md) built for the commit. In single revision mode
  (the default) traffic moves to the new revision only once its replicas are
  running, and stays on the old one if it fails.
- For blue-green or canary, switch the production app to multiple revision
  mode and move traffic with `az containerapp ingress traffic set`; rollback
  is sending 100 % back to the previous revision.
- A private image needs registry credentials on the container app (a GHCR
  token held by the app as a secret, or Azure Container Registry with a managed
  identity); an open-source image is public and needs none.

## Rollback summary

| Service | Fastest rollback |
| --- | --- |
| Static Web Apps | Dispatch `deploy.yml` with the previous tag |
| App Service with slots | Swap `release` and production again |
| App Service without slots | Dispatch `deploy.yml` with the previous tag |
| Container Apps | Traffic back to the previous revision, or dispatch with the previous release's commit |

Sources: [use the Azure Login action with OpenID Connect](https://learn.microsoft.com/azure/developer/github/connect-from-azure-openid-connect),
[deploy to App Service with GitHub Actions](https://learn.microsoft.com/azure/app-service/deploy-github-actions),
[App Service deployment slots](https://learn.microsoft.com/azure/app-service/deploy-staging-slots),
[Static Web Apps build configuration](https://learn.microsoft.com/azure/static-web-apps/build-configuration),
[Static Web Apps named environments](https://learn.microsoft.com/azure/static-web-apps/named-environments),
[`az staticwebapp secrets list`](https://learn.microsoft.com/cli/azure/staticwebapp/secrets),
[Container Apps revisions](https://learn.microsoft.com/azure/container-apps/revisions),
[traffic splitting](https://learn.microsoft.com/azure/container-apps/traffic-splitting).
Action majors checked on 2026-11-25: `azure/login` v3, `azure/webapps-deploy`
v3, `Azure/static-web-apps-deploy` v1.

## Manual steps

- If the infrastructure module did not: create the identities, their
  federated credentials (one per GitHub environment, in the subject format the
  repository's tokens carry) and their role assignments.
- Register the subscription's resource providers with the owner's account
  (see "Resource providers").
- New tenant: choose regions other than West Europe; a static web app goes to
  `eastus2` or another of its five regions.
- Put the variables on each GitHub environment.
- App Service: create the `staging` and `release` slots (Standard tier), or
  leave `AZURE_WEBAPP_SLOT` empty.
- Container Apps with a private image: registry credentials on each app.

## Audit checklist

- `azure/login` with `client-id`, `tenant-id`, `subscription-id` only: no
  `creds`, no client secret, no publish profile, no stored Static Web Apps
  token.
- Federated credentials scoped to environments, not to branches or
  `pull_request`, and written in the subject format the repository's tokens
  carry (immutable for a repository created after 2026-07-15).
- Every location is one the resource type offers and the tenant is admitted
  to: no `westeurope` for a tenant without resources there, a static web app
  in one of its five regions.
- The deploy identities hold no subscription role; providers are registered by
  the owner.
- Roles scoped to the resource, one identity per environment.
- Production changes only after the approval; rollback documented and tried
  once.
