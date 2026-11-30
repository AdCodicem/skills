# Deployment and runtime

Requirements: ASVS 5.0 V12 (Secure Communication), V13 (Configuration); Top
10:2025 A02 Security Misconfiguration; API8:2023, API9:2023; CIS Kubernetes
Benchmark 2.1.0.

Boundary: infrastructure as code and deployment workflows are scaffolded by
`/repo:init`; this skill reviews their security settings and proposes changes
to the application's configuration and manifests.

## Transport

| Check | From | Evidence |
| --- | --- | --- |
| TLS 1.2 minimum, TLS 1.3 preferred, on every external and internal hop that crosses a network the application does not own; certificates from a managed issuer, renewed automatically | L1 (internal hops from L2) | Ingress and gateway configuration |
| HTTP redirects to HTTPS or is not served; HSTS (see [headers](headers.md)) | L1 | Signals `https-redirection`, `hsts` |
| Outgoing calls validate certificates | L1 | Rule `tls-validation-disabled` |
| Service-to-service traffic authenticated (mTLS by a mesh, or tokens) | L3 (L2 for regulated data) | Mesh or client configuration |

## Behind a proxy

| Check | From | Evidence |
| --- | --- | --- |
| Forwarded headers are accepted only from the proxy's addresses or network, never from anyone | L1 | Signal `forwarded-headers`, rules `forwarded-headers-trust-all`, `forwarded-headers-env-trust-all`, `forwarded-headers-obsolete-known-networks` |
| The host is validated (allowed hosts list) so links, redirects and passkey relying party ids cannot be steered by the `Host` header | L2 | Host filtering configuration |
| The client IP used for rate limiting and logs is the forwarded one, from the trusted proxy only | L2 | Rate limiter partition key |

## Configuration

| Check | From | Evidence |
| --- | --- | --- |
| Production runs in production mode: no debug, no developer pages, no sample endpoints, no Swagger UI unless intended and protected | L1 | Rules `developer-exception-page`, `django-debug-true` |
| Every configuration value that differs per environment comes from the environment or the secret store; the image is the same in every environment | L2 | Configuration files per environment |
| Only intended endpoints are exposed: admin, metrics and health endpoints on an internal port or protected | L1 | Route table, ingress rules |
| An inventory of deployed APIs and versions exists; old versions are retired (API9) | L2 | OpenAPI documents, gateway configuration |

## Identity and network

| Check | From | Evidence |
| --- | --- | --- |
| The workload runs with its own identity (managed identity, IAM role, Kubernetes service account bound to a cloud identity), with only the permissions it uses | L1 | Role assignments, IAM policies |
| The service account token is not mounted unless the application calls the Kubernetes API | L2 | `service-account-token-off` |
| Network policies deny by default and allow only the flows of the threat model (ingress from the gateway, egress to the database, the identity provider, named APIs) | L2 | `network_policy` |
| Databases and caches have no public endpoint; private endpoints or private networking | L1 | IaC |
| The database user of the application has data rights only (no DDL, no owner role); migrations run with a separate identity | L2 | Connection configuration, migration job |

## Verify

- `curl -sI http://<host>` redirects or refuses; `curl -sI https://<host>`
  carries HSTS.
- A request with a spoofed `X-Forwarded-For` from outside the proxy does not
  change the logged client IP.
- `kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa>` shows only
  what the application needs.
- A pod without an allowing network policy cannot reach the database.

## Sources

[OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html),
[Mozilla server side TLS](https://wiki.mozilla.org/Security/Server_Side_TLS),
[OWASP Kubernetes Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Kubernetes_Security_Cheat_Sheet.html),
[CIS Kubernetes Benchmark](https://www.cisecurity.org/benchmark/kubernetes),
[Kubernetes network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/).
