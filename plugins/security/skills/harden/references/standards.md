# Standards

Every gap in the plan cites where its requirement comes from. Cite the ASVS
chapter (and the requirement number when you read it from the ASVS itself),
the Top 10 category, the API Top 10 risk or the CIS benchmark. Versions below
were verified on 2026-11-30; before citing one in a plan, check the source
still shows it (one web request each), and say so when you could not.

## OWASP ASVS 5.0.0 (May 2025)

The requirement catalog, with three levels (see [context](context.md)).
Chapters ([source](https://github.com/OWASP/ASVS/tree/master/5.0/en)):

| Chapter | Title | Areas of this skill |
| --- | --- | --- |
| V1 | Encoding and Sanitization | input, ssrf |
| V2 | Validation and Business Logic | input, abuse |
| V3 | Web Frontend Security | headers |
| V4 | API and Web Service | input, headers |
| V5 | File Handling | file-upload |
| V6 | Authentication | authentication |
| V7 | Session Management | authentication |
| V8 | Authorization | authorization |
| V9 | Self-contained Tokens | authentication |
| V10 | OAuth and OIDC | authentication |
| V11 | Cryptography | cryptography |
| V12 | Secure Communication | deployment |
| V13 | Configuration | secrets, deployment, containers |
| V14 | Data Protection | data-protection, logging |
| V15 | Secure Coding and Architecture | threat-modeling, dependencies |
| V16 | Security Logging and Error Handling | logging |
| V17 | WebRTC | out of scope unless the application uses WebRTC |

The level column of each area file is this skill's mapping, so the plan can
be built without the whole catalog at hand. At L2 and L3, read the chapter
itself for the exact requirements and their numbers (the release ships the
catalog as CSV and JSON:
[releases](https://github.com/OWASP/ASVS/releases)), and cite those numbers.
ASVS 4.0.3 numbers are not valid in 5.0: never mix them.

## OWASP Top 10:2025

The awareness list ([source](https://top10.owasp.org/2025)):

| Category | Title |
| --- | --- |
| A01:2025 | Broken Access Control (includes SSRF) |
| A02:2025 | Security Misconfiguration |
| A03:2025 | Software Supply Chain Failures |
| A04:2025 | Cryptographic Failures |
| A05:2025 | Injection |
| A06:2025 | Insecure Design |
| A07:2025 | Authentication Failures |
| A08:2025 | Software or Data Integrity Failures |
| A09:2025 | Security Logging and Alerting Failures |
| A10:2025 | Mishandling of Exceptional Conditions |

The Top 10 is not a standard to comply with: use it to explain risk, and the
ASVS for the requirement.

## OWASP API Security Top 10 2023

For any HTTP API ([source](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)):

| Risk | Title |
| --- | --- |
| API1:2023 | Broken Object Level Authorization |
| API2:2023 | Broken Authentication |
| API3:2023 | Broken Object Property Level Authorization |
| API4:2023 | Unrestricted Resource Consumption |
| API5:2023 | Broken Function Level Authorization |
| API6:2023 | Unrestricted Access to Sensitive Business Flows |
| API7:2023 | Server Side Request Forgery |
| API8:2023 | Security Misconfiguration |
| API9:2023 | Improper Inventory Management |
| API10:2023 | Unsafe Consumption of APIs |

## CIS benchmarks

- **CIS Docker Benchmark 1.9.0** (November 2026, Docker 29): images and
  container runtime configuration
  ([announcement](https://www.cisecurity.org/insights/blog/cis-benchmarks-november-2026-update)).
- **CIS Kubernetes Benchmark 2.1.0**: workloads and cluster; managed services
  have their own (EKS, AKS 2.1.0, GKE 2.0.0)
  ([benchmark](https://www.cisecurity.org/benchmark/kubernetes)).

The benchmark documents are free to download after registration but not
redistributable: cite the section title, never copy the text. The open
[Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
(`restricted` profile) cover the workload part and can be quoted.

## Supply chain (verify only)

SLSA 1.2 build levels, OpenSSF Scorecard and the OSPS Baseline belong to
`/repo:init` (`references/areas/security.md`, `release.md` and
`dependencies.md` of that skill). This skill reports their state and points
there.

## How to tag a gap

```text
[change] Authentication: validate the token audience
  Requirement: ASVS 5.0 V9 (self-contained tokens), V10; Top 10:2025 A07; API2:2023
  Evidence: src/Api/Program.cs:42 sets ValidateAudience = false
  Severity: high (any token issued by the provider for another API is accepted)
  Fix: set the audience from configuration; remove the override
```

Severity: **critical** (exploitable now, high impact), **high**, **medium**,
**low**, **info**. Base it on exposure and data sensitivity, not on the
standard alone.
