# Problem 026 — Subscription limits: planning and resuming around quota windows

Status: accepted
Date: 2026-12-10

## Problem

Subscription plans impose usage windows — hourly, daily or weekly — with hard
limits and fixed reset times. Unlike a money budget, the limit often cannot be
bought past; it simply stops. Work that runs into it dies mid-step: a partially
applied change, a half-written file, a plan that promised a completion time it
cannot keep. Retrying until the window resets burns wall-clock and looks like
progress while nothing advances, and a retry loop may never succeed before the
next reset.

yebumula already measures cost ([020](020-cost-control.md)), checkpoints before a
context reset ([012](012-context-budget-and-clearing.md)), resumes from durable
memory ([019](019-cross-session-memory.md)), and restarts workers under a
supervisor ([008](008-isolation-supervision.md)). What is missing is the quota
itself: it is not a tracked resource, feasibility is not checked before start,
and exhaustion is treated as an error rather than a scheduled event.

## Solution

### 1. Quota is a resource with a schedule

- The kernel keeps a quota ledger per provider and plan window: limit, used,
  remaining, window type (hourly, daily, weekly), reset time, the source of the
  number (provider header, API, documented config) and whether it was measured
  or configured.
- Provider responses — usage headers and `429` — update the ledger. Without
  provider data, a configured estimate is used and marked as an estimate, not a
  fact ([024](024-epistemic-status.md)).
- Reset times are stored as absolute timestamps in UTC, never as "in three
  days"; a window boundary is a point in time, not a duration.
- Quota sits beside money, tokens, steps and wall-clock in the task contract
  ([001](001-evidence-and-stopping.md) §1, [020](020-cost-control.md) §2), but is
  the only one that resets on its own schedule.

### 2. Feasibility before start

- Before a task starts, the planner estimates usage from comparable history
  ([022](022-measuring-real-benefit.md) §4; task class:
  [070](070-tool-selection.md) §2) and compares it with the remaining
  quota and the time until reset.
- If the task fits, it proceeds.
- If it does not fit, there are three honest options: split into slices that fit,
  defer to after the reset with a recorded resume point, or ask the user to
  change scope or plan. A silent start that is known to die halfway is forbidden.
- A long task declares a resume point at every slice boundary, in the same
  durable form as a context checkpoint ([012](012-context-budget-and-clearing.md)
  §2).

### 3. Pacing and a safe pause

- **Burst rate limiting and boundary alignment are separate.** A token-bucket
  limiter controls short-term request rate (RPM/TPM) so bursts do not trip
  provider rate limits; it does not place quota exhaustion at a boundary. To
  exhaust quota at a task boundary, before starting an atomic action or write
  the kernel checks its estimated cost against the remaining reserved quota for
  the window; if it does not fit, the task pauses before the action starts.
- On a projected exhaustion (a configured threshold, for example 90%) or an
  actual `429`, the kernel stops **before the next action**, not inside one;
  writes the checkpoint; reports the partial result, spend and the reset time;
  and pauses.
- A paused task is resumable, holds no lock and occupies no worker slot
  ([008](008-isolation-supervision.md)).
- `429` handling is bounded: a short exponential backoff only for transient rate
  limits, and the wait is bounded by the reset time. Retrying until the window
  resets — a busy loop that spends wall-clock without progress — is not a
  strategy.

### 4. Resume after reset

- The scheduler resumes paused tasks after the reset, with a visible notice to
  the user.
- Resume re-loads the checkpoint and verifies preconditions — workspace
  unchanged, input statuses still valid ([024](024-epistemic-status.md)), quota
  actually available — and continues at the recorded step. Each failed
  precondition has a defined outcome: workspace changed → rebase onto the new
  state or re-plan from the last valid checkpoint, or ask the user if the
  change conflicts (partial work is kept, never discarded silently); input no
  longer valid → re-verify or re-fetch it; quota not available → stay paused
  to the next reset or re-plan the slice.
- If the remaining slice still does not fit the new window, the task is re-planned
  instead of started and killed.
- The user can cancel, defer or expire a paused task; an expired pause reports
  what was completed and what was not.

### 5. No silent provider or model switching

- Falling back to another provider or model changes cost, quality, latency and
  privacy; it is a separate decision ([020](020-cost-control.md) §6), never an
  automatic reaction to a quota wall.
- Within the same plan the system may degrade by deferring heavy work, doing
  cheap verified work (tests, docs, analysis, review) that fits the remaining
  window, or waiting for the reset. A configured fallback is allowed only when
  the user has approved it explicitly.
- The report always says why the task paused: quota, money, context or risk.

### 6. Shared quota, shared scheduling

- Concurrent workers draw from one quota ledger; the scheduler reserves a share
  per task and prevents two workers from racing the last tokens
  ([005](005-parallel-correctness.md), [008](008-isolation-supervision.md)).
  Reservation and debit are atomic and tied to a specific window and operation
  id ([075](075-tool-failures.md) §3); actual usage is reconciled against the
  reservation. An unused or uncertain reservation is held until its operation
  is reconciled, then reclaimed — never silently reused while it may still be
  in flight; at a window rollover, old reservations expire with their window.
- Priority is explicit: a task that is nearly done or holds an irreversible
  approval gets the remaining window before a new task starts.
- A quota pause is another trigger for the existing checkpoint flow, not a
  separate state format ([012](012-context-budget-and-clearing.md) §3).

### 7. Observability and failure behaviour

- Quota events — limit, used, reset, pause, resume, `429` — are logged
  ([014](014-logging-and-weekly-review.md)); the weekly review reports wasted
  quota (retries, mid-step stops) and planning accuracy.
- If provider data and the ledger disagree, the provider wins; the ledger is
  corrected and the discrepancy logged.
- Unknown limit or unknown reset time: use the conservative configured estimate,
  reduce concurrency, and ask the user rather than guessing.
- Missing quota data is never treated as unlimited.

### 8. Boundary

v1: a quota ledger for configured providers, the feasibility check, pacing, safe
pause and resume, and notification. No automatic subscription purchase or upgrade,
no automatic provider or model switching, and no learned usage prediction beyond
history-based estimates.

## Rationale

- A quota window is the one budget that resets on its own schedule; planning that
  ignores the reset time promises something the system cannot deliver.
- Pausing before the next action and checkpointing makes the interruption cheap
  and the resume safe, instead of losing an attempt mid-write.
- Retry-until-reset is the same "retry without new evidence" trap as
  [001](001-evidence-and-stopping.md) §3, expressed in wall-clock: it looks busy
  and produces nothing.
- Keeping provider switching out preserves attribution: a quota pause has one
  cause, and a silent fallback would hide cost, quality and privacy changes.
- Shared quota needs explicit allocation, or parallel workers turn a predictable
  limit into a race that fails nondeterministically.
