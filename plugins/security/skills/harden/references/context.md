# Context: exposure, sensitivity, level and tier

Four answers decide how high the bar is and how much is delivered. Ask only
what detection did not settle, and give the recommendation with its reason.

## Exposure

| Answer | Means | Detection hints |
| --- | --- | --- |
| Internet-facing | Anyone on the internet can send requests | `kubernetes-ingress`, `kubernetes-load-balancer`, `azure-front-door-or-app-gateway`, `container-apps-external-ingress`, `public-ip` in `exposure_hints`; a public DNS name in configuration |
| Partner-facing | Reachable from the internet, but callers are known (B2B API, mTLS, IP allow list) | Same hints, plus client certificates or an allow list |
| Internal | Only reachable inside a private network | No exposure hint; private endpoints, an internal load balancer |

"Internal" does not lower authentication or authorization requirements:
lateral movement starts from inside. It lowers the abuse and headers bar.

## Data sensitivity

| Answer | Examples |
| --- | --- |
| Public | Published content, open data |
| Internal | Business data without personal data |
| Personal | Names, emails, addresses, identifiers of people (GDPR personal data) |
| Regulated or high-value | Health, payment card, bank, credentials, government identifiers, safety-critical control |

## ASVS level

ASVS 5.0 defines three levels, each a superset of the one below: L1 is the
minimum (about 20% of the requirements), L2 is what "most applications should
be striving to achieve" (it adds about 50% of the requirements, about 70% in
total), L3 adds the remaining 30% for applications
that must demonstrate the highest level
([What is the ASVS](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x03-What-is-the-ASVS.md)).

Recommendation (the user decides):

| Exposure \ data | Public or internal | Personal | Regulated or high-value |
| --- | --- | --- | --- |
| Internal | L1 | L2 | L3 |
| Partner-facing | L2 | L2 | L3 |
| Internet-facing | L2 | L2 | L3 |

Recommend L1 only for internal tools without personal data, or as the first
step of a staged plan (L1 now, L2 next quarter): say which.

## Tier

The tier is how much the skill delivers; the level is the bar each check is
held to. Default the tier from the level and let the user override it.

| Tier | Default for | Delivers |
| --- | --- | --- |
| Minimal | L1 | The STRIDE pass in the plan only (no document), the critical and high gaps of each area, the fixes with their tests |
| Standard | L2 | Minimal, plus `docs/security/threat-model.md`, every gap of the level, security event logging, a short runbook for secret rotation; the security analyzers as errors and the CI image scan are verified and, when missing, listed for `/repo:init` |
| Complete | L3 | Standard, plus abuse cases and attack trees for the top risks, a dynamic scan baseline (OWASP ZAP run against a local or staging instance; a recurring CI job goes through `/repo:init`), security regression tests per abuse case, data retention and key rotation schedules, a review date for the threat model |

## Runtime

Ask, when detection did not show it:

- **Platform**: Kubernetes (which distribution or managed service), a
  container platform (Azure Container Apps, AWS ECS, Google Cloud Run), a PaaS
  (App Service), a VM.
- **Ingress**: which reverse proxy, gateway or CDN terminates TLS and adds
  forwarding headers, and its private address range (forwarded headers trust
  that range only).
- **Secrets**: the cloud's secret store through a workload identity (Azure Key
  Vault with a managed identity, AWS Secrets Manager with an IAM role, Google
  Secret Manager with workload identity), or environment injection by the
  platform. The application reads secrets through one abstraction so the
  store can change per cloud.
- **Identity provider**: an external OpenID Connect provider (Entra ID,
  Auth0, Okta, Keycloak...), Keycloak in local development; or ASP.NET Core
  Identity (or the framework's own) when the application owns its accounts.
- **Instances**: one or several. Several instances (the default for stateless
  web applications) need a shared key ring, a distributed rate limiter or
  per-instance limits that account for it, and no in-memory session state.
