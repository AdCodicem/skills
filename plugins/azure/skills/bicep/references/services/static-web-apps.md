# Static Web Apps

Checked on 2026-12-12.

## Region and plan

- Static Web Apps exists in five regions only: `westus2`, `centralus`,
  `eastus2`, `westeurope`, `eastasia`. West Europe refuses tenants that have
  no resources there yet, so a new tenant has **no European region**: use
  `eastus2`. The content is served from the global edge anyway; the region only
  holds metadata, managed Functions and staging environments
  ([FAQ](https://learn.microsoft.com/azure/static-web-apps/faq)). Check:
  `az provider show -n Microsoft.Web --query "resourceTypes[?resourceType=='staticSites'].locations"`.
- Give it its own `staticWebAppLocation` parameter; the rest of the group stays
  in Europe. Changing the region recreates the app (new hostname, domains
  re-validated).

| | Free | Standard (about 9 USD/month) |
| --- | --- | --- |
| Custom domains | 2 | 5 (plans page) or 6 (quotas page) |
| Staging/preview environments | 3 | 10 |
| Size | 250 MB per environment, 500 MB total | 500 MB per environment, 2 GB total |
| Bandwidth | 100 GB/month, hard limit | 100 GB, then 0.20 USD/GB |
| Linked backend, private endpoint, `forwardingGateway`, custom auth providers | no | yes |
| SLA | no | yes |

Free includes managed TLS for every custom domain, apex included
([quotas](https://learn.microsoft.com/azure/static-web-apps/quotas),
[plans](https://learn.microsoft.com/azure/static-web-apps/plans)). An API on
its own subdomain (`api.<domain>`, CORS) needs no linked backend, so Free
suffices. Retired: the Dedicated plan (2025-10-31), database connections
(2025-11-30); managed Functions support Node 20/22, .NET 10 isolated, Python
3.9-3.11.

## Bicep

- AVM `avm/res/web/static-site` (0.9.6 on 2026-12-12) or a raw
  `Microsoft.Web/staticSites`. Create it **without** a repository link
  (`repositoryUrl`, `branch` empty): otherwise Azure writes its own workflow
  and a deployment-token secret into the repository.
- Output its name and `defaultHostname`.

## Deploying the content

- Do not use `Azure/static-web-apps-deploy`: its `v1` exists as both a branch
  and a tag on different commits, which action lockfiles refuse. Use the SWA
  CLI, pinned (`@azure/static-web-apps-cli` 2.1.0, 2026-10-20; 2.0.2+
  required since 2025-01-15) and followed by Renovate:

  ```bash
  token=$(az staticwebapp secrets list -n "$APP" -g "$RG" --query properties.apiKey -o tsv)
  echo "::add-mask::$token"
  npx --yes @azure/static-web-apps-cli@2.1.0 deploy ./build/client \
    --deployment-token "$token" --env production
  ```

- `--env` defaults to **`preview`**: always pass `--env production` for
  production ([CLI deploy](https://learn.microsoft.com/azure/static-web-apps/static-web-apps-cli-deploy)).
- Reading the token needs `Microsoft.Web/staticSites/listSecrets/action`
  (Contributor has it); nothing is stored in GitHub.
- `staticwebapp.config.json` must end up at the root of the deployed folder
  (at most 20 KB): `navigationFallback` for a single-page app, `globalHeaders`
  for security headers (not applied to API responses), `routes` for redirects
  ([configuration](https://learn.microsoft.com/azure/static-web-apps/configuration)).

## Pull request previews

- `swa deploy --env pr<number>`: a named environment at
  `<host>-pr<number>.<location>.azurestaticapps.net`; name `0-9a-zA-Z`, at most
  16 characters; no custom domain; counts against the 3 (Free) environments.
- Named environments are **not deleted automatically** (only the SWA action
  cleans its own): delete on `pull_request: closed` with
  `az staticwebapp environment delete -n <app> -g <rg> --environment-name pr<number> --yes`.
  Always pass `--environment-name`: its default, `default`, is production.
  Needs `Microsoft.Web/staticSites/builds/delete`.
- The plan identity needs a custom role (`staticSites/read`,
  `listSecrets/action`, `builds/read`, `builds/delete`) on the site's group.

## Custom domains

Order: zone delegated and answering → record created → binding.

1. Delegate the zone and confirm `dig NS <domain> @8.8.8.8` returns the
   Azure name servers ([DNS](dns.md#delegation)).
2. `www`: a CNAME `www` → `<defaultHostname>` in the zone, then
   `Microsoft.Web/staticSites/customDomains` named `www.<domain>` with
   `validationMethod: 'cname-delegation'`. Before the CNAME resolves publicly
   the binding fails ("CNAME Record is invalid"), so gate it behind a
   `bindCustomDomain` parameter left false until delegation.
3. Apex: `validationMethod: 'dns-txt-token'`, the token
   (`properties.validationToken`) published as a TXT at the apex, then an
   Azure DNS **alias** A record whose `targetResource.id` is the static web
   app. An A record to `stableInboundIP` pins one region and loses the edge.
   Apex validation can take hours (up to 72)
   ([apex on Azure DNS](https://learn.microsoft.com/azure/static-web-apps/apex-domain-azure-dns)).
   Binding the apex once in the portal ("Custom domain on Azure DNS") writes
   the TXT itself.
4. No Punycode domains; one Azure resource per domain.

**Trap: the binding's long-running operation is polled at subscription
scope.** The PUT returns `Azure-AsyncOperation:
/subscriptions/<id>/providers/Microsoft.Web/locations/<region>/operationResults/<id>`
([REST](https://learn.microsoft.com/rest/api/appservice/static-sites/create-or-update-static-site-custom-domain)).
A deploy identity scoped to its resource group can create the binding (it
completes, `www` serves HTTPS) but cannot read that status, so the deployment
fails or waits. `Microsoft.Web/locations/staticSitesOperationStatuses/read`
is refused in a custom role (not a published operation). Choose with the user:

- bind each domain **once with the owner's account**
  (`az staticwebapp hostname set -n <app> -g <rg> --hostname www.<domain>`, or
  a manual run of the site's deployment) and keep the `customDomains`
  resource out of the CI stack, or in it only once the binding exists
  (re-test: a PUT on an unchanged, ready domain may not start a new
  operation);
- or a custom role with `Microsoft.Web/locations/operationResults/read`
  (published) assigned at subscription scope to the site identities: untested
  on 2026-12-12, record it in an ADR if adopted.
