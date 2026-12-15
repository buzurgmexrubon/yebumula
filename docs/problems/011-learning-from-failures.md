# Problem 011 — Learning from failures of every kind

Status: accepted
Date: 2026-12-10
Amended: 2026-12-15 — one lesson ledger: `LESSONS.md` in the curated memory root; the personal lessons file has a defined user-level home; the record is written through the memory module and archived per the memory map (§5, §8, with [103](103-memory-map.md) §3 A1–A2, §7)

## Problem

An "error" is usually read as a crash, a failing test or a bad command. The
expensive failures are rarely of that kind: a wrong decision, a wrong direction,
a solution that works but should never have been chosen. If only execution
errors are recorded, the same decision and direction mistakes are repeated — and
that is where time, money and attention are lost. What should be recorded, in
what form, and how is it used without turning into an unverified pile of notes?

## Solution

### 1. The unit of record is a failed expectation

A failure is any expectation that proved false: a test expected to pass failed, a
decision expected to work did not, a direction expected to reach the goal did
not. The record starts with the expectation, not with the error message.

### 2. Kinds of failure

| Kind | What was wrong | First visible as | Evidence |
| --- | --- | --- | --- |
| execution | code, command, tool, test | immediately | error text, failing test |
| decision | the chosen option: library, model, storage | when it is used | assumption and outcome |
| direction | the goal, diagnosis or plan itself | late, at a cost | falsified hypothesis ([001](001-evidence-and-stopping.md)) |
| solution | works, but the wrong solution: costly, unsafe, unmaintainable | review or audit | assessment, not a test |
| environment | the code is right, the environment differs | only elsewhere | version matrix |
| process | wrong order: "done" without verification, skipped evidence | next stage | audit trail |

### 3. Record fields

- `id`, `domain`, `status` (`open`/`confirmed`/`stale`/`superseded`),
  `supersedes` (id or none), `scope` and `expiry`.
- `kind`.
- **expectation** — what we believed would happen.
- **event** — what happened, the first signal and when it appeared.
- **cause** — which assumption was false, not only what fixed it; when the cause
  is not yet established, it is recorded `pending`/`unknown` with the
  observation and evidence, and updated by an appended record later.
- **fix** — the exact decision, command or diff.
- **dead ends** — what was tried and must not be retried.
- **verification** — how we knew it was fixed.
- **scope** — project, machine, tool and version range.
- **cost** — time and money spent, for later comparison.

### 4. Detection points

Each kind needs a place where it is caught; otherwise a lesson is written only by
accident.

- **execution:** tests and the attempt ledger ([001](001-evidence-and-stopping.md)).
- **decision:** the decision record carries the assumption and the falsifying
  evidence ([010](010-recommendation-and-decision.md)); when the signal appears,
  the decision is struck through and superseded.
- **direction:** the no-new-evidence rule and the repeated-failure detector
  ([001](001-evidence-and-stopping.md)); at every milestone, ask which
  assumption proved wrong.
- **solution:** review and audit, not tests.
- **environment:** a version matrix; failures are recorded with versions.
- **process:** the board and the audit trail.

### 5. Where it lives

- Project lessons: `LESSONS.md` in the curated memory root
  ([019](019-cross-session-memory.md) §1, [103](103-memory-map.md) §3 A1) —
  `.claude/LESSONS.md` when the host injects memory — append-only and written
  through the memory module. Each lesson carries a unique id (`L<n>`); a status
  change is a new appended record referencing the id — `stale L12 — <reason>`
  or `superseded L12 → L19` — and readers resolve the latest state per id on
  load. Earlier entries are never edited; settled entries archive per
  [103](103-memory-map.md) §7. This file is the one lesson ledger: the
  "failure ledger" of [065](065-feedback-learning.md) §1 and the "local
  ledger" of [091](091-experience-packs.md) §2 are this file, not separate
  stores. The attempt ledger ([001](001-evidence-and-stopping.md) §2) is a
  different record — a projection of the event log.
- Environment and tool lessons that cross projects: the personal lessons file
  `~/.local/share/yebumula/memory/LESSONS.md`
  (`%LOCALAPPDATA%\yebumula\memory\LESSONS.md` on Windows), same schema,
  user-level scope, selected by scope at task start
  ([065](065-feedback-learning.md) §2) and never injected wholesale
  ([103](103-memory-map.md) §3 A2).
- The rule "do not do this again" goes to `REMOVED.md`; the story and the
  evidence go to `LESSONS.md`. They are linked, never duplicated.
- In yebumula itself: the attempt ledger records the false assumption and its
  result; relevant lessons are pulled into the knowledge pack
  ([006](006-agent-organization.md)) on demand.

### 6. Correct use

- Before a decision: read decision and direction lessons in the same domain.
- Before a retry: read execution lessons; retrying a failed approach without new
  evidence is forbidden ([001](001-evidence-and-stopping.md)).
- Before planning: read `REMOVED.md` and direction lessons.
- Scope must match. A lesson outside its version or environment is a hypothesis,
  not a fact; verify it before use.
- A changed lesson is superseded, never deleted; a stale lesson is marked stale
  by an appended status record (§5), never by an in-place edit.

### 7. What must not happen

- "Known issue" as an excuse to skip a fix or a verification.
- Secrets in an error record: redact before writing ([009](009-local-storage.md) §3).
- Recording every trivial error: record only costly, recurring or non-obvious
  failures; a cheap one-off decision is already covered by the decision record.

### 8. Boundary

v1 is an append-only lesson ledger with these fields, written through the
memory module by the kernel at the detection points and editable by the user,
with the detection points wired into the ledger, the review and the board. No
automatic classification model.

## Rationale

- Most of the cost sits in decisions, directions and solutions, which produce no
  stack trace; recording only execution errors leaves the expensive part
  unlearned.
- Tying each record to its expectation and its detection point makes lessons
  usable: it is clear when to look, and when a lesson has expired.
- One place for the rule and one for the story prevents contradictory advice.
