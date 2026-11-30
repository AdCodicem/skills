# Threat model: {{application}}

| | |
| --- | --- |
| Version | {{version or commit}} |
| Date | {{date}} |
| Owner | {{owner}} |
| Target | ASVS 5.0 {{level}} |
| Next review | {{date, at least yearly and on each architectural change}} |

## What are we building

{{Two or three sentences: purpose, users, the data it holds.}}

### Data flow

```mermaid
flowchart LR
  user([User]) -->|HTTPS| gw[Gateway / ingress]
  subgraph cluster [Trust boundary: platform]
    gw -->|HTTP, forwarded headers| app[{{application}}]
    app -->|TLS, workload identity| db[(Database)]
    app -->|TLS| secrets[(Secret store)]
  end
  app -->|HTTPS, discovery + JWKS| idp[Identity provider]
```

### Assets

| Asset | Classification | Where |
| --- | --- | --- |
| {{asset}} | {{public / internal / personal / regulated}} | {{store}} |

### Assumptions

- {{for example: the gateway terminates TLS and strips client-supplied forwarded headers}}

## What can go wrong

One table per trust boundary crossing.

### {{Boundary: internet to gateway to application}}

| STRIDE | Threat | Mitigation | Status | Evidence or gap |
| --- | --- | --- | --- | --- |
| S | {{threat}} | {{mitigation}} | mitigated / open / accepted | {{file, setting, test, or plan item}} |
| T | | | | |
| R | | | | |
| I | | | | |
| D | | | | |
| E | | | | |

## Abuse cases (complete tier)

| As an attacker, I want to... | So that... | Control | Test |
| --- | --- | --- | --- |
| {{abuse}} | {{goal}} | {{control}} | {{test name}} |

## Out of scope

- {{item and why}}

## Accepted risks

| Risk | Reason | Owner | Review by |
| --- | --- | --- | --- |
| {{risk}} | {{reason}} | {{owner}} | {{date}} |
