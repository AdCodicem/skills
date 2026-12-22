# Repository files

Diátaxis does not mention these files. They keep their **name, place and
format**, because GitHub, OpenSSF badges, scripts and other skills look for
them. This standard applies the thinking inside them: **each section serves one
need**, and what grows beyond its section moves to a documentation page.

| File | Purpose of its sections | Typical drift, and the fix |
| --- | --- | --- |
| `README.md` | *Why*: a short explanation. *Install*: a how-to. *Quick start*: a tiny tutorial, one path to a visible result, no options. *Documentation*: links by need | Every option listed after the quick start: move to reference. Several quick starts: keep one, the others become guides |
| `CONTRIBUTING.md` | How-to: one heading per task (set up, test, open a pull request) | Reasons between the steps: move to a decision record, link |
| `ARCHITECTURE.md`, `docs/architecture.md` | Reference: the map as it is (layout, actors, interfaces) | "Why" paragraphs: decision records. "How to add a feature": its own section or a guide |
| `docs/adr/` | Explanation: context, decision, consequences, rejected alternatives | Procedures: a guide. Never rewrite an accepted record; supersede it |
| `SECURITY.md` | *Reporting*: a how-to. *Supported versions*, *policy*: reference | Steps to verify a release that run long: a guide, linked |
| `GOVERNANCE.md`, `docs/security-assessment.md`, threat model | Reference: who, what, which control | Leave the content to `/repo:compliance` and `/security:harden` |
| `CHANGELOG.md` | Reference, usually generated | Never edit a generated one |
| `docs/roadmap.md`, `docs/milestones/` | Planning, may be read by a script | Do not change the format |
| `CLAUDE.md`, `AGENTS.md` | Instructions to agents | Out of scope |

Before renaming or removing a **heading** in one of them, search for links to
its anchor: badge answers and other repositories may cite it. When the project
claims an OpenSSF level, keep the statements its evidence rests on, and say
which ones a change touches.

A concept page and a decision record do not repeat each other: the record says
why a choice was made on that day; the concept explains the subject as it is
now, and links to the record.
