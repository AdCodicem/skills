# Threat modeling

Requirements: ASVS 5.0 V15 (Secure Coding and Architecture); Top 10:2025
A06 Insecure Design.

A threat model answers four questions: what are we building, what can go
wrong, what are we going to do about it, did we do a good job
([Threat Modeling Manifesto](https://www.threatmodelingmanifesto.org/)). This
skill uses STRIDE per element, at the depth of the tier.

## Inputs

From `detect.py` and the context answers:

- **Entry points**: HTTP endpoints (web projects, frameworks), message
  consumers, scheduled jobs, admin interfaces, health and metrics endpoints.
- **Trust boundaries**: internet to ingress, ingress to application,
  application to database, to message broker, to third-party APIs, to the
  identity provider, to the secret store; the container boundary.
- **Assets**: the data classified in step 2, credentials, signing keys, the
  Data Protection key ring, audit logs.
- **Actors**: anonymous users, authenticated users, tenants, administrators,
  other services, operators.

## STRIDE

| Threat | Property | Typical question | Areas |
| --- | --- | --- | --- |
| **S**poofing | Authentication | Can a caller pretend to be another user or service? | authentication |
| **T**ampering | Integrity | Can data be changed in transit, at rest or through mass assignment? | input, cryptography, deployment |
| **R**epudiation | Non-repudiation | Can a user deny an action because nothing recorded it? | logging |
| **I**nformation disclosure | Confidentiality | Can data leak through errors, logs, over-broad responses, another tenant? | authorization, logging, data-protection |
| **D**enial of service | Availability | Can one caller exhaust CPU, memory, connections or money? | abuse, file-upload |
| **E**levation of privilege | Authorization | Can a user reach a function or object they should not? | authorization, containers, ssrf |

## Depth per tier

| Tier | Output |
| --- | --- |
| Minimal | In the plan only: the entry points and boundaries in a list, one line per STRIDE letter with the top threat and the area that answers it |
| Standard | `docs/security/threat-model.md` from [the template](../../templates/threat-model.md): a Mermaid data-flow diagram with trust boundaries, a STRIDE table per boundary crossing (threat, mitigation, status, owner), assumptions, out of scope |
| Complete | Standard, plus abuse cases (as a user story an attacker would write) for the three to five top risks, each linked to a security test, and an attack tree for the highest-impact asset; a review date (at least yearly and on each architectural change) |

## Rules

- Model the system as deployed, not as coded: the proxy, the identity
  provider and the secret store are in the diagram.
- Each threat ends in a mitigation that exists (with the file or setting),
  a gap in the plan, or an accepted risk with an owner.
- Keep it short enough to be reviewed in a pull request; a model nobody reads
  is not a control.

## Verify

- Every external entry point found by detection appears in the model.
- Every threat marked mitigated points to a file, a setting or a test.
- The plan contains a gap for every threat marked open.

## Sources

[OWASP Threat Modeling Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html),
[Threat Modeling Manifesto](https://www.threatmodelingmanifesto.org/),
[Microsoft STRIDE](https://learn.microsoft.com/azure/security/develop/threat-modeling-tool-threats).
