# Secrets management

Requirements: ASVS 5.0 V13 (Configuration); Top 10:2025 A02 Security
Misconfiguration, A04 Cryptographic Failures.

## Checks

| Check | From | Evidence |
| --- | --- | --- |
| No secret in the repository: configuration files, source, Dockerfiles, compose files, IaC parameters, test fixtures | L1 | `secrets` of detection (kind, file, line, key); rule `container-secret-in-env-or-arg` |
| No secret in the history: the full history was scanned once | L1 | `/repo:init` owns secret scanning and push protection: verify only |
| Production secrets come from a secret store through a workload identity (managed identity, IAM role, workload identity federation), or are injected by the platform at run time; never from a file baked into the image | L2 | Configuration providers; deployment manifests |
| Local development uses a per-developer store (user secrets, an untracked `.env`), and the committed files hold placeholders only | L1 | `appsettings.Development.json`, `.env.example` |
| Each secret has an owner, a rotation period and a rotation procedure that does not need a code change; rotation is tested | L2 | Runbook |
| Secrets are not logged, not returned in errors, not in URLs, not in container image layers or build arguments | L1 | Logging, `ARG` and `ENV` in Dockerfiles |
| Access to the store is least-privilege: one identity per application and environment, read access to its own secrets only | L2 | Role assignments, IAM policies |
| Prefer no secret at all: workload identity to databases and cloud services instead of passwords and connection keys | L2 | Connection strings with passwords or account keys |

## Fixes

Order of preference:

1. **No secret**: workload identity to the database, storage, queues
   (Entra ID authentication to Azure SQL, PostgreSQL and Storage; IAM database
   authentication on AWS; Workload Identity on GKE).
2. **A cloud secret store** read at startup through the platform's identity,
   behind the framework's configuration abstraction so the store is chosen
   per cloud: Azure Key Vault, AWS Secrets Manager or SSM Parameter Store,
   Google Secret Manager, HashiCorp Vault.
3. **Environment injection** by the platform (Kubernetes Secrets mounted as
   files, preferably synced from a store by the External Secrets Operator or
   the Secrets Store CSI driver; Container Apps secrets referencing Key Vault).

For a secret found in the repository:

1. Tell the user it must be **rotated** first: deleting it from the files does
   not remove it from the history or from clones.
2. Replace the value with a placeholder and the read from the store.
3. Rewriting history is the user's decision (it breaks every clone); propose
   it, never do it unasked.

## Verify

- `detect.py` reports no secret, or only placeholders and sample files.
- The application starts in a clean environment with the store as its only
  source (a container run with no mounted configuration file).
- `docker history --no-trunc <image>` shows no secret in a layer or build
  argument.

## Sources

[OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html),
[Kubernetes good practices for Secrets](https://kubernetes.io/docs/concepts/security/secrets-good-practices/),
[Docker build secrets](https://docs.docker.com/build/building/secrets/).
