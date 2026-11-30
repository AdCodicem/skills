# Roadmap

An index of milestones. It places a piece of work in the whole; the detailed
specification of each milestone lives in `docs/milestones/`.

> **An intention, not a promise.** This roadmap says what the project means to
> build and in what order. A milestone may be delayed, reshaped, split,
> reordered or dropped; the only features that exist are those a release has
> shipped.

GitHub mirrors this table: the Tracking workflow (`.github/workflows/tracking.yml`)
keeps one milestone per row, titled `M00 — Name`, described by the goal of its
specification, and closed when the row says `done`. Change this file, never the
milestones. A milestone is a scope, not a version: semantic-release numbers the
releases from the commits, whatever milestone they belong to.

A milestone closes when its exit criteria are verified by tests and its last
slice, the adversarial review (`docs/milestone-review.md`), is done.

Indicative size: **S** ≈ one session, **M** ≈ two or three, **L** ≈ a handful,
**XL** ≈ a program of work to split into smaller milestones.

| # | Milestone | Size | Depends on | State |
|---|-----------|------|------------|-------|
| M00 | Repository foundations | S | — | in progress |

A row's *Depends on* names the milestones whose deliverables it builds on. The
state is `to do`, `in progress` or `done`.

---

## M00 — Repository foundations

**Goal**: any contributor can build, test and release without discovering anything.
**Specification**: [M00](milestones/M00.md).

## Open questions

Neither planned nor excluded. Each has a discussion in the Ideas category,
opened by a manual run of the Tracking workflow; real use is what moves one
into a milestone.

| Subject | What would trigger it |
|---------|-----------------------|
| {{An idea the project may take up}} | {{The need that would make it a milestone}} |
