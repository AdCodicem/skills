---
name: harden
description: 'Audit and harden an application and its runtime against OWASP ASVS 5.0 (level L1, L2 or L3), the OWASP Top 10:2025, the OWASP API Security Top 10 2023 and the CIS Docker and Kubernetes benchmarks, in any language, with a .NET module first. Detects the stack, containers, infrastructure, authentication setup and secrets in configuration; settles exposure, data sensitivity, ASVS level and tier; produces a gap plan per area (threat model, authentication, authorization, input and output, secrets, cryptography, HTTP headers and CORS, logging, dependencies, containers, deployment, data protection, rate limiting, file upload, SSRF), then applies only the fixes the user approves, one commit per area. Use whenever asked to harden, secure, security-audit or security-review an application, API or service, or one part of it (JWT validation, security headers, Dockerfile, secrets, threat model). Examples: "harden this API", "audit the security of this service", "sécurise cette application", "durcis ce Dockerfile".'
metadata:
  surfaces: claude-code, claude-ai
---

# Application security hardening

Brings an application and its runtime to a stated security bar, whatever its
language: a **common core** of areas checked against OWASP ASVS 5.0, the OWASP
Top 10:2025, the OWASP API Security Top 10 2023 and the CIS benchmarks, plus
**ecosystem modules** that say how each control is done in that stack (.NET
first). It audits, writes a gap plan tied to the requirement each gap comes
from, and changes nothing before the user approves an area.

Read the reference file of an area before judging or changing what it covers.
Never write a package version, an image tag or an action reference from
memory: resolve it at run time (registry, release page) or say it was not
verified.

## Boundary with other skills

| Concern | Owner | This skill |
| --- | --- | --- |
| Application code and configuration, authentication and authorization, secrets handling, HTTP headers and CORS, logging and redaction, containers at runtime, deployment hardening, threat model | **this skill** | Audits and fixes |
| Repository settings (rulesets, secret scanning, push protection, private vulnerability reporting), CI code scanning (CodeQL, Semgrep), container image scanning in CI, Scorecard, SLSA attestations, image build and SBOM, Renovate, NuGet/npm/PyPI publishing, action pinning, build settings such as the .NET security analyzers (`AnalysisModeSecurity`) and NuGet audit | **`/repo:init`** | **Verifies only**; reports gaps as "run `/repo:init` (area)", never edits those files or settings itself |
| Writing new ASP.NET Core endpoints and middleware | `dotnet:aspnetcore` | Uses it for .NET fixes when it is installed |
| Finding exploitable vulnerabilities in code paths | a vulnerability scanner (CodeQL, Semgrep, a security review) | Out of scope; recommend one when the user asks for "find vulnerabilities" |

Never call `gh api` to change repository settings, and never edit
`.github/workflows/`, `Directory.Build.props` build settings or other files
`/repo:init` owns: list the gap under **Verify with /repo:init** with the area
to run.

## Workflow

### 1. Detect

Run, from this skill's folder:

```bash
python3 scripts/detect.py --root <application>
```

It prints JSON: ecosystems and frameworks, the security controls already in
code or configuration (`signals`), Dockerfiles, compose files and Kubernetes
workloads with what they set or miss, infrastructure-as-code files, exposure
hints, likely secrets (kind, file, line, key: **never the value**), heuristic
`findings` tagged with their area, and the `/repo:init` items to verify. Every
finding is a lead: open the file and confirm it before it enters the plan.
Without a shell (claude.ai), ask for `Program.cs` or the entry point, the
project files, the configuration files with secrets replaced, the Dockerfile
and the deployment manifests, and inspect them the same way.

Never print, copy or commit a secret value found on the way, not even in the
plan: name the file, the line and the key.

### 2. Settle the context

Ask only what detection did not settle, recommended option first with its
reason, batched (an `AskUserQuestion` call where it exists, four questions at
most per call). The rules are in
[references/context.md](references/context.md).

1. **Exposure**: internet-facing, partner-facing (internet, known callers), or
   internal only. Exposure hints and ingress manifests suggest one.
2. **Data sensitivity**: public, internal, personal data, or regulated or
   high-value data (health, payment, credentials, safety).
3. **ASVS level**: recommend L1, L2 or L3 from the two answers above; the user
   decides.
4. **Tier**: minimal, standard or complete (how much is delivered: same names
   as `/repo:init`); default from the level.
5. **Runtime**: where it runs (Kubernetes, a container platform, a VM, a PaaS),
   behind which proxy or gateway, which cloud for secrets (Azure Key Vault, AWS
   Secrets Manager, Google Secret Manager, or environment injection), and which
   identity provider (an external OpenID Connect provider by default, Keycloak
   in development).

### 3. Threat model

Before listing gaps, model the threats at the depth of the tier
([references/areas/threat-modeling.md](references/areas/threat-modeling.md)):
a STRIDE pass over the entry points and trust boundaries found in step 1. It
decides which areas matter most and which checks of the level are in scope
(no file upload area for an API without uploads).

### 4. Plan

Produce a gap list grouped by area, in the format of
[templates/gap-plan.md](templates/gap-plan.md). Each item starts with its tag
in brackets, `[add]`, `[change]` or `[ok]` (also when the plan is shown as
plain text in the conversation), carries the requirement it comes from (ASVS 5.0 chapter,
Top 10:2025 category, API Top 10 2023 risk, CIS benchmark), the evidence
(file and line), the severity, and the fix proposed. Items `/repo:init` owns
are listed under **Verify with /repo:init** with the area to run. Show what
would change in each file before changing it. Templates use `{{name}}`
placeholders: fill every one, and drop the rows that do not apply.

Then ask which areas to apply now and which to skip. **Write nothing before
this answer**, not even the threat model document: an unrequested change to
authentication or deployment can lock users out or break production.

### 5. Apply

Apply the approved areas in this order, one commit per area with a
Conventional Commit message (`fix(auth): validate the JWT audience`,
`feat(api): add a rate limiter`, `fix(docker): run the image as a non-root user`,
`docs(security): add the threat model`):

1. threat model document (standard tier and up)
2. secrets
3. authentication and session
4. authorization
5. input validation and output encoding
6. HTTP security headers and CORS
7. cryptography and data protection
8. error handling and logging
9. rate limiting and abuse, file upload, SSRF
10. containers
11. deployment and runtime
12. dependencies and licenses (verification; fixes go through `/repo:init`)

For each area, read the area file and the ecosystem module, make the change,
build and run the tests, then commit. A change that can lock users out
(fallback policy, audience validation, CORS, CSP) is applied with the test or
the manual check that proves the legitimate callers still work; say how to
roll it back.

### 6. Verify

Report each item as passed, failed with its output, or skipped with the
reason:

- `python3 scripts/detect.py --root <application>` again: the findings that
  were fixed are gone, none was added;
- the build (with the security analyzers as errors when `/repo:init` turned
  them on) and the tests;
- the ecosystem's own checks (the module's **Verify** section);
- the area checks that need a running application (headers, CORS, rate limit,
  error responses), against a local run when possible;
- `docker run --read-only` or the equivalent for the read-only filesystem,
  and a local image scan when a pinned scanner is installed.

### 7. Hand over

List in one place what only the user can do (create the Key Vault and grant the
identity, register the API audience in the identity provider, rotate a secret
that was committed, run `/repo:init` for the repository items), the residual
risks accepted, and when to review the threat model again.

## Areas

| Area | Reference | Main requirements |
| --- | --- | --- |
| Threat modeling | [threat-modeling](references/areas/threat-modeling.md) | ASVS V15; A06 Insecure Design |
| Authentication and session | [authentication](references/areas/authentication.md) | ASVS V6, V7, V9, V10; A07; API2 |
| Authorization | [authorization](references/areas/authorization.md) | ASVS V8; A01; API1, API3, API5 |
| Input validation and output encoding | [input](references/areas/input.md) | ASVS V1, V2, V4; A05; API3 |
| Secrets management | [secrets](references/areas/secrets.md) | ASVS V13; A02, A04 |
| Cryptography | [cryptography](references/areas/cryptography.md) | ASVS V11; A04 |
| HTTP security headers and CORS | [headers](references/areas/headers.md) | ASVS V3, V4; A02; API8 |
| Error handling and logging | [logging](references/areas/logging.md) | ASVS V16; A09, A10 |
| Dependencies and licenses | [dependencies](references/areas/dependencies.md) | ASVS V15; A03 (verify, `/repo:init` owns) |
| Containers | [containers](references/areas/containers.md) | CIS Docker 1.9.0; A02 |
| Deployment and runtime | [deployment](references/areas/deployment.md) | ASVS V12, V13; A02; API8, API9; CIS Kubernetes 2.1.0 |
| Data protection | [data-protection](references/areas/data-protection.md) | ASVS V14; A04 |
| Rate limiting and abuse | [abuse](references/areas/abuse.md) | ASVS V2; API4, API6 |
| File upload | [file-upload](references/areas/file-upload.md) | ASVS V5; A01, A05 |
| SSRF | [ssrf](references/areas/ssrf.md) | ASVS V1; A01; API7 |

What each standard covers, how to cite it and how to re-verify its version:
[references/standards.md](references/standards.md).

## Ecosystem modules

| Module | When | Reference | State |
| --- | --- | --- | --- |
| .NET (ASP.NET Core, EF Core, workers) | `*.csproj`, `*.sln`, `*.slnx` | [dotnet](references/ecosystems/dotnet.md) | Complete |
| Node.js (Express, Fastify, NestJS, Next.js) | `package.json` | [node](references/ecosystems/node.md) | Partial: detection and a control map |
| Python (Django, Flask, FastAPI) | `pyproject.toml`, `requirements*.txt` | [python](references/ecosystems/python.md) | Partial: detection and a control map |

For an ecosystem without a module (Go, Java, Rust, PHP, Ruby: detection lists
them with `"module": "none"`), apply the core areas with the framework's own
documentation, say so in the plan, and cite every control from its official
source.

A module is one file in `references/ecosystems/` with these sections, in this
order, so that the workflow can use any of them the same way: **Detection**
(markers and what `detect.py` reports), **Controls by area** (one subsection
per core area: the API, package or setting, with its source), **Verify**
(commands), **Pitfalls**. Adding an ecosystem means writing that file, adding
its detector to `scripts/detect.py` with tests, and adding a row above.

## Rules

- Inspect before proposing, propose before writing, one commit per area, and
  keep every change revertible.
- Cite the requirement and the source of every gap. A gap without a source is
  an opinion: label it as such or drop it.
- Never print, log or commit a secret value. A secret found in the repository
  is rotated, not just deleted: the history keeps it.
- Never weaken a control to make something work (no `AllowAnyOrigin`, no
  `ValidateAudience = false`, no disabled certificate validation); fix the
  caller or the configuration instead.
- Keep what works: an existing control that meets the requirement differently
  (a gateway that sets the headers, a service mesh that terminates TLS) is
  **ok** with a note, not replaced.
- Never pin a scanner or an action by tag: the March 2026 Trivy compromise
  rewrote the tags of `aquasecurity/trivy-action` and `setup-trivy`
  ([GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)).
- Fixes for a level are proposed together with the tests that keep them: a
  control without a test regresses silently.

## Files in this skill

```text
scripts/
  detect.py                 Ecosystems, controls in place, containers, IaC, exposure, secrets (no values), findings (JSON)
references/
  context.md                Exposure, data sensitivity, ASVS level and tier
  standards.md              ASVS 5.0, Top 10:2025, API Top 10 2023, CIS: what to cite, sources
  areas/                    The core, one file per area
  ecosystems/               dotnet.md (complete), node.md and python.md (partial)
templates/
  gap-plan.md               The plan format of step 4
  threat-model.md           The threat model document (standard tier and up)
```
