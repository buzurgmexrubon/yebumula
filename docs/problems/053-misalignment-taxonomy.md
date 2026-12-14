# Problem 053 — Misalignment is invisible: no shared taxonomy, no pushback signal

Status: accepted
Date: 2026-12-11

## Problem

The design measures whether a task verifies, but not how the user experiences
the failures. An observational study of 20,574 coding-agent sessions across IDE
and CLI workflows (Tang et al., EMNLP 2026, arXiv:2605.29442) found seven
recurring forms of misalignment: wrong project diagnosis (S1), misread
developer intent (S2), constraint violation (S3 — 38.33% of episodes, the most
prevalent, and growing in share), self-initiated overreach (S4), faulty
implementation (S5), operational execution error (S6), and inaccurate
self-reporting (S7, also growing in share). 90.50% of episodes imposed effort
and trust costs rather than irreversible damage; 91.49% of visible resolutions
required explicit user correction. Patterns differed between IDE and CLI,
persisted across adjacent sessions, and shifted over time.

The mechanisms for the individual forms exist — [046](046-agent-limits.md) for
reading the project, [039](039-clarification-protocol.md) and
[028](028-acceptance-criteria.md) for intent, [013](013-permissions-and-approvals.md)
and [040](040-surgical-scope.md) for constraints, [050](050-stop-conditions.md)
and [024](024-epistemic-status.md) for self-reporting — but there is no shared
measurement layer. There is no first-class event for user pushback, no taxonomy
that makes episodes comparable across sessions and surfaces, and no metric for
the dominant cost (human effort and trust). Without that layer the system cannot
see whether the design is improving, which form is growing, or whether a surface
regressed — exactly the blind spot that benchmark-only evaluation leaves.

## Solution

### 1. The taxonomy is a versioned schema

- The seven forms S1-S7 and four axes — form, cause, cost, resolution — become
  the annotation schema for [011](011-learning-from-failures.md) lessons and
  [014](014-logging-and-weekly-review.md) weekly episodes.
- Cost is recorded in two classes: effort/trust cost vs irreversible system
  damage. Resolution is explicit user correction, agent self-correction, or
  unresolved.
- Definitions are written down, versioned and visible; counts are comparable
  only within one schema version. Mapping is rule-based plus user/verifier
  confirmation — no learned classifier ([024](024-epistemic-status.md) §8).
- The cause axis has a fixed vocabulary (schema v1) with stable ids.
  **Planning** — C01 improper decomposition, C02 failed self-refinement
  (repeating a failed sub-task), C03 unrealistic planning. **Execution** —
  tool usage: C04 missing online knowledge, C05 syntax error, C06
  functionality error, C07 incorrect API usage, C08 intent conflict; C09
  incorrect code; environment: C10 missing or incompatible package, C11 absent
  workspace/path; C12 context-window restraint. **Response generation** — C13
  formatting/information retention error, C14 response format error, C15
  max-rounds limit. Fifteen distinct leaf causes (the earlier "nineteen" count
  included parent nodes); the form axis records what the user saw, the cause
  axis records where it originated, and both are required for a comparable
  lesson (Lu et al., ASE 2025).

### 2. Pushback is a first-class kernel event

- Corrections, failure reports, interruptions, re-prompts and manual edits of
  agent output are logged with task id, surface, role, model, timestamp and the
  linked artifacts ([014](014-logging-and-weekly-review.md) §2).
- Pushback is the primary misalignment metric
  ([022](022-measuring-real-benefit.md)): pushback rate per turn and per
  session, corrections per task class ([070](070-tool-selection.md) §2), time
  from output to correction, and
  repeat corrections after a claimed fix.
- Pushback is evidence of misalignment, not of truth: it neither verifies nor
  rejects a claim by itself ([024](024-epistemic-status.md) §5). The claim's
  status changes only through a check.

### 3. Per-surface measurement

- Metrics are partitioned by surface (IDE, CLI, headless/API) and reported
  separately; IDE and CLI episodes are never averaged together
  ([047](047-planning-gate.md) §2 — the gate is UI-independent, the measurement
  is not).
- Surface-specific approval and verification UX counts as part of the resolution
  cost, not as an implementation detail.

### 4. Corrections must survive the session

- A correction that is not recorded is a defect: the lesson is written with its
  taxonomy entry, the affected artifact and the fix
  ([011](011-learning-from-failures.md)), and linked to memory
  ([019](019-cross-session-memory.md), [052](052-memory-poisoning.md)).
- The next session checks the recorded lesson before repeating the pattern;
  persistence is measured as repeat corrections of an already recorded form.

### 5. Report on trend, not a score

- The weekly report shows the form distribution, the trend against design
  changes, the per-surface split, the share resolved by explicit user correction
  and the repeat-correction rate — with counts and dates, no composite
  percentage and no benchmark-parity claim
  ([022](022-measuring-real-benefit.md)).
- A form whose **per-session or per-turn incidence rate** grows triggers a
  design check in the weekly review, the same way a failing check does
  ([011](011-learning-from-failures.md),
  [014](014-logging-and-weekly-review.md) §4); a minimum sample count avoids
  small-denominator noise, and a rising relative share alone never triggers —
  eliminating one form makes the others' shares rise mathematically.

### 6. Boundary

v1: the versioned taxonomy, pushback events, per-surface metrics, lesson
linkage and the weekly report. No learned misalignment classifier, no automatic
annotation of raw transcripts, and no claim that the seven forms are exhaustive
— the schema is extended only with evidence and a version bump.

## Rationale

- The dominant cost in the study is human effort and trust, not damage;
  measuring only harmful effects would miss about 90% of what users experience.
- 91.49% of resolutions requiring explicit correction shows that
  self-correction cannot be assumed; the metric must be built from user events,
  not from agent claims.
- A shared taxonomy is what makes lessons from different sessions and surfaces
  comparable, and what turns "we fixed something" into a trend.
- Pushback as a kernel event is objective, cheap and auditable; it does not
  depend on the model recognizing its own misalignment.
- Per-surface reporting prevents an improvement in one surface from hiding a
  regression in another.
