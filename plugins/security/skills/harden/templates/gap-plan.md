# Security gap plan: {{application}}

Context: {{exposure}}, {{data-sensitivity}} data, target **ASVS 5.0 {{level}}**,
tier **{{tier}}**. Runtime: {{platform}} behind {{ingress}}; secrets in
{{secret-store}}; identity provider {{identity-provider}}.
Detection: `scripts/detect.py` on {{date}}; ecosystems {{ecosystems}}.

## Threat summary

| STRIDE | Top threat | Answered by |
| --- | --- | --- |
| Spoofing | {{threat}} | {{area}} |
| Tampering | {{threat}} | {{area}} |
| Repudiation | {{threat}} | {{area}} |
| Information disclosure | {{threat}} | {{area}} |
| Denial of service | {{threat}} | {{area}} |
| Elevation of privilege | {{threat}} | {{area}} |

## Gaps by area

Severity: critical, high, medium, low, info. Status, always in brackets:
`[add]`, `[change]`, `[ok]`.

### {{Area}}

| Status | Severity | Gap | Requirement | Evidence | Fix |
| --- | --- | --- | --- | --- | --- |
| [change] | high | {{what is wrong}} | ASVS 5.0 {{Vx}}; {{A0x:2025}}; {{APIx:2023}} | `{{file}}:{{line}}` | {{what will change, and how to roll it back}} |
| [add] | medium | {{missing control}} | {{requirement}} | {{where it should be}} | {{fix}} |
| [ok] | — | {{control in place}} | {{requirement}} | `{{file}}` | — |

Commit: `{{type}}({{scope}}): {{subject}}`

## Verify with /repo:init

Items this skill does not change; run `/repo:init` for the named area.

| Item | State | `/repo:init` area |
| --- | --- | --- |
| {{for example: actions pinned by SHA}} | {{3 unpinned references}} | ci |

## Out of scope and accepted risks

| Item | Reason | Owner | Review by |
| --- | --- | --- | --- |
| {{item}} | {{reason}} | {{owner}} | {{date}} |

## Questions

Which areas should be applied now? (Nothing is changed before the answer.)
