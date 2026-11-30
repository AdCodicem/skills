# security

Audits an application and its runtime, then hardens it, against OWASP ASVS
5.0, the OWASP Top 10:2025, the OWASP API Security Top 10 2023 and the CIS
Docker and Kubernetes benchmarks. One language-agnostic core, plus ecosystem
modules that say how each control is done in a given stack (.NET first). It
always writes a gap plan tied to the requirement each gap comes from, and
changes nothing before you approve an area.

- **Core areas**: threat modeling (STRIDE, at the depth of the tier),
  authentication and session, authorization (deny by default, object-level
  checks), input validation and output encoding, secrets management,
  cryptography, HTTP security headers and CORS, error handling and logging
  (redaction, security events), dependencies and licenses (verified only),
  containers (non-root, chiseled or distroless, read-only filesystem,
  capabilities; the CI image scan is verified), deployment and runtime
  (TLS, forwarded headers, network policy, least-privilege identities), data
  protection, rate limiting and abuse, file upload, SSRF.
- **Adaptive**: detects the stack, containers, infrastructure as code,
  exposure, authentication setup and secrets in configuration; settles
  exposure, data sensitivity, an ASVS level (L1, L2, L3) and a tier (minimal,
  standard, complete); stays cloud-agnostic, with per-cloud secret stores.
- **Boundary with [`/repo:init`](../repo/README.md)**: `/repo:init` owns the
  repository, its GitHub settings, CI code and image scanning, Scorecard, SLSA
  attestations, Renovate, build settings (such as the .NET security analyzers)
  and the build supply chain. This plugin only verifies
  those items and points to `/repo:init`; it never changes repository
  settings.

## Install

```text
/plugin marketplace add AdCodicem/skills
/plugin install security@adcodicem
```

## Components

| Type | Name | Surfaces | Description |
| --- | --- | --- | --- |
| Skill | `/security:harden` | Claude Code, claude.ai | Detect, settle the context, threat model, gap plan per area and standard, approved fixes one commit per area, verification |

On claude.ai the skill is named `security-harden`: download
`security-harden.zip` from the latest
[`security-v*` release](https://github.com/AdCodicem/skills/releases?q=security-v&expanded=true)
and upload it under Customize > Skills. Without a shell, the skill inspects the
files you share (entry point, project and configuration files with secrets
replaced, Dockerfile, manifests).

## Usage

- "Harden this API" / "Sécurise cette application"
- "Audit the security of this service against ASVS level 2"
- "Our API validates JWTs from Keycloak: check the configuration"
- "Durcis ce Dockerfile et le déploiement Kubernetes"

What happens:

1. `scripts/detect.py` describes the application (JSON): ecosystems,
   security controls in place, containers, IaC, exposure hints, likely secrets
   (never their values) and heuristic findings.
2. The skill asks what detection did not settle: exposure, data sensitivity,
   ASVS level, tier, runtime, identity provider.
3. A STRIDE threat model at the depth of the tier.
4. A gap plan by area: each item **add**, **change** or **ok**, with its ASVS
   chapter, Top 10 category, API Top 10 risk or CIS benchmark, its evidence and
   its fix; `/repo:init` items listed separately. Nothing is written before
   you choose the areas.
5. The fixes, area by area, one Conventional Commit each, with tests.
6. Verification: detection again, build and tests,
   header and authentication checks, read-only container run.
7. The manual steps (secret rotation, identity provider settings, cloud
   permissions) and the accepted risks.

## Ecosystem modules

| Module | State |
| --- | --- |
| .NET (ASP.NET Core, EF Core, workers) | Complete: detection signals and findings, controls for every area, verification, pitfalls |
| Node.js (Express, Fastify, NestJS, Next.js) | Partial: framework detection and a control map; no code findings, fix code or tests yet |
| Python (Django, Flask, FastAPI) | Partial: framework detection, Django settings findings and a control map; no Flask or FastAPI findings, fix code or tests yet |
| Go, Java, Rust, PHP, Ruby | Detected only: the core areas apply, with the framework's own documentation |

A module is one file in `skills/harden/references/ecosystems/` with the
sections Detection, Controls by area, Verify and Pitfalls, plus its detector
in `scripts/detect.py` and tests.

## Requirements

- Python 3.11 or later, standard library only, for `scripts/detect.py`
  (reads files, never runs a command or uses the network).
- `git`, and the toolchain of the ecosystem to build and test the fixes
  (.NET SDK for the .NET module).
- Optional, for verification: Docker (or Podman) to run the image read-only,
  `curl`, `kubectl` for Kubernetes checks, a container scanner (Trivy or
  Grype) pinned to a verified release.
- Network access to resolve package versions and re-verify the standards;
  without it the skill says what it could not verify.
