# Problem 065 — Feedback that does not change behaviour: repeating the same mistake

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — an imported experience-pack lesson is not a constraint until verified here (§2, [091](091-experience-packs.md) §4)
Amended: 2026-12-15 — the lesson ledger is `LESSONS.md` ([103](103-memory-map.md) §3 A1); task-time recall shares the lessons byte cap of [019](019-cross-session-memory.md) §5; the deny-list is a derived view in `.yebumula/index/` (§2, §4, §6, with [103](103-memory-map.md) §3 D4, §5)

## Problem

An agent corrects a mistake in one task and repeats it in the next. The failure
ledger of [011](011-learning-from-failures.md) records expectations, causes and
dead ends; [019](019-cross-session-memory.md) keeps memory across sessions;
[020](020-cost-control.md) detects repeated failure signatures;
[053](053-misalignment-taxonomy.md) counts user pushback. Yet recording is not
learning: a lesson that is written but never recalled, never guarded and never
measured changes nothing. Three gaps remain:

1. **Not every feedback signal becomes a failure record.** A user correction
   ("no, not like that") is not one of [011](011-learning-from-failures.md)'s
   detection points, so the most direct signal is lost.
2. **Recall is advisory.** "Before a retry, read execution lessons" is a rule
   for the model to follow; the kernel does not enforce it, and a recorded dead
   end can be retried.
3. **Nothing measures recurrence.** Without a recurrence count, the system
   cannot tell learning from the appearance of learning.

The result is the observed pattern: the same mistake, the same correction, the
same apology, again.

## Solution

### 1. Three signals, one ledger

- **User correction**: an explicit correction or a pushback event
  ([053](053-misalignment-taxonomy.md)) is a first-class failure record — the
  expectation, the correction, the cause and the scope.
- **Verifier or test failure**: already a detection point
  ([001](001-evidence-and-stopping.md), [050](050-stop-conditions.md)); it
  writes or updates the ledger record with the false assumption, not just the
  error text ([011](011-learning-from-failures.md) §3).
- **Repeated-failure detector**: the same normalized signature appearing again
  ([020](020-cost-control.md) §4) is a process failure, recorded and escalated.
- Every record carries the fields of [011](011-learning-from-failures.md) plus
  task class ([070](070-tool-selection.md) §2), module and environment scope.

### 2. Recall is enforced before the task

- Before planning, the kernel queries the lesson ledger (`LESSONS.md`) by task class,
  repository/module, tool and version, and injects the matching lessons into
  the context pack ([006](006-agent-organization.md)) as constraints, not as
  suggestions.
- **Injection is bounded and ranked.** At most K lessons (or a configured token
  budget) are injected per task, ranked by severity, recurrence frequency, and
  recency; overflow is summarised with counts and available on demand. This
  selection runs inside the lessons byte cap of
  [019](019-cross-session-memory.md) §5 — one budget, not two bounds. An
  imported or expired unverified lesson is never in the constraint block: it is
  placed in a separate visible `hypotheses` section with its status, so it can
  be considered and verified without acting as a constraint.
- **Dead ends are blocked**: retrying a recorded failed approach without new
  evidence is denied by the kernel
  ([001](001-evidence-and-stopping.md) §4), not discouraged by a prompt.
- A lesson with a concrete guard — a regression test, a lint rule, a check — is
  enforced by that guard ([030](030-test-gaming.md),
  [033](033-merge-gate.md)). A lesson without a guard is advisory and labeled
  as such; it is not counted as learned.
- An imported lesson from an experience pack stays out of the injected
  constraints until it is verified in this environment, even after the user
  adopts it ([091](091-experience-packs.md) §4).

### 3. Scope, version and expiry

- Each lesson declares its scope (project, workspace, environment), the version
  or configuration it applies to, and an expiry or re-verification point.
- A lesson outside its scope or past its expiry is a hypothesis, not a fact
  ([024](024-epistemic-status.md)); it must be re-verified before use
  ([019](019-cross-session-memory.md) knowledge states).
- A changed lesson is superseded, never deleted
  ([011](011-learning-from-failures.md) §6); the new record links to the old
  one.
- Promotion of a project lesson to a cross-project one requires evidence and
  follows the quarantine rules of
  [052](052-memory-poisoning.md).

### 4. Where a lesson becomes behaviour

- The lesson ledger is `LESSONS.md` ([011](011-learning-from-failures.md) §5,
  [103](103-memory-map.md) §3 A1); the curated memory is the long-term store
  ([019](019-cross-session-memory.md)).
- **One promotion path**: observed failure or imported lesson → lesson record
  (scope, expiry, evidence) → local verification → scoped approval → guard
  artifact activation → retirement. Each step is a recorded event; an imported
  lesson stays quarantined/assumed until locally verified, and only a verified
  lesson activates a guard. An active guard is bound to the lesson id and
  version it implements; when the lesson is expired, superseded or retired, the
  guard is disabled unless an independent justification is recorded.
- Behaviour changes only through artifacts: a context-pack constraint, a
  regression test, a deny-list entry for a dead end, or a decision rule.
- A lesson that changes no artifact is a note, and the system says so.

### 5. Measurement

- Recurrence rate by signature measured against **eligible exposures** (tasks
  matching the lesson signature and scope after its activation date, not raw
  counts over a changing task mix), time to recurrence, lesson hit rate
  (recalled and applicable), blocked dead-end retries and corrections per task
  class;
  reported in the weekly review
  ([014](014-logging-and-weekly-review.md)).
- A recurrence after a lesson was marked enforced is a process failure
  ([011](011-learning-from-failures.md) §2).

### 6. Failure behaviour

- The lesson ledger is unavailable at task start: known dead ends stay denied
  from a **materialized active deny-list** — a derived view under
  `.yebumula/index/` ([103](103-memory-map.md) §3 D4) rebuilt from
  `LESSONS.md` and synced from it — so the block survives an outage; the task
  is marked "lesson-blind" for the rest and risky effects require approval.
- Lessons conflict: the scope-matching, most recently verified lesson wins; an
  unresolved conflict is surfaced to the user
  ([039](039-clarification-protocol.md)), never silently resolved.
- A lesson cannot be verified in the current environment: it is used as a
  hypothesis with its status visible ([024](024-epistemic-status.md)). A
  negative lesson ("do not run X") is verified safely by checking its trigger
  condition and guard (the forbidden path is blocked, a regression test exists,
  a static check confirms the condition) — never by intentionally reproducing
  the failure.

### 7. Boundary

v1: three signals, enforced pre-task recall, dead-end denial, guard artifacts,
scope/expiry and recurrence metrics. No automatic synthesis of lessons from all
logs, no fine-tuning and no learned classifier.

## Rationale

- The gap is enforcement, not storage: [011](011-learning-from-failures.md)
  already defines the record and [019](019-cross-session-memory.md) the memory.
- Blocking a recorded dead end is cheaper and more reliable than asking a model
  to remember not to attempt it.
- Scope and expiry prevent a lesson from becoming dogma as the environment
  changes.
- Recurrence is the only metric that distinguishes learning from recording.
