# Hosting an API: Container Apps or App Service

Checked on 2026-12-12. Prices from the Azure Retail Prices API, `francecentral`.

## Which one

| Option | Custom domain with free TLS | About per month |
| --- | --- | --- |
| **Container Apps, consumption, `minReplicas: 0`** | yes | 0 within the free grant |
| Container Apps, `minReplicas: 1`, small, mostly idle | yes | 4 to 11 EUR |
| App Service B1 Linux | yes (managed certificate from Basic) | about 12 EUR |
| App Service F1 | **no** TLS binding on a custom domain | 0, unusable for `api.<domain>` |
| Functions Flex Consumption | yes | about 0, but a Functions programming model |

Default for a small ASP.NET Core API: Container Apps on consumption, scale to
zero, accepting a cold start on the first request after idle.

## Container Apps

- Free grant per subscription and month: 180,000 vCPU-seconds, 360,000
  GiB-seconds, 2 million requests; a revision scaled to zero costs nothing
  ([billing](https://learn.microsoft.com/azure/container-apps/billing)).
- Environment: workload profiles (v2) with only the built-in consumption
  profile. In AVM `avm/res/app/managed-environment` (0.17.1) set
  `zoneRedundant: false` (its default wants a VNet). Logs:
  `appLogsConfiguration.destination` `log-analytics`, `azure-monitor` or
  `none`; pointing at the shared workspace needs its shared key, so
  `azure-monitor` with a diagnostic setting avoids passing a key
  ([logs](https://learn.microsoft.com/azure/container-apps/log-options)).
- Register `Microsoft.App` with the owner's account first.
- Image: a public GHCR image needs no `registries` entry (not documented
  explicitly; verify on the first deployment). ACR needs AcrPull for the app's
  identity, which a Contributor deploy identity cannot assign.
- **Custom domain with a managed certificate.** Requirements: public ingress,
  a CNAME `api` → the app's FQDN (no intermediate CNAME), a TXT
  `asuid.api` = the environment's `customDomainVerificationId`, a CAA allowing
  `digicert.com` if the zone has any CAA, and the app running during issuance
  ([managed certificates](https://learn.microsoft.com/azure/container-apps/custom-domains-managed-certificates)).
  - Since API `2025-07-01`, `bindingType: 'Auto'` on the app's
    `customDomains` binds and attaches the managed certificate once issued:
    one deployment.
  - On older APIs the binding and the certificate depend on each other:
    deploy with `bindingType: 'Disabled'`, then
    `Microsoft.App/managedEnvironments/managedCertificates`
    (`domainControlValidation: 'CNAME'`), then `SniEnabled` with the
    `certificateId`.
  - The DNS records must exist and resolve before the deployment that binds.
- App identity: user-assigned, created **before** the app (Key Vault
  references at creation need it), granted on SQL and Key Vault first.

## App Service

- F1 and Shared cannot bind TLS to a custom domain; the free managed
  certificate needs Basic B1 or higher
  ([certificates](https://learn.microsoft.com/azure/app-service/configure-ssl-certificate)).
- Validation: TXT `asuid.<sub>` with the app's
  `customDomainVerificationId`, then the CNAME.
- Deployment slots need Standard: a solo budget deploys straight to
  production.
