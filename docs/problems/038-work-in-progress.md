# Problem 038 — Starting the next step before the previous one is verified

Status: accepted
Date: 2026-12-11

## Problem

Work moves to the next task before the previous result is verified. The agent
does it when it treats "written" as "done"; the user does it for a human reason:
a new idea, an interruption, a more urgent request. Both produce the same
state: several half-finished tasks, none verified, and a report that looks like
progress while nothing is actually accepted. Errors from the unfinished task
propagate into the next one, the context that explained the work is lost, and
the pile of "almost done" grows until it is abandoned.

[001](001-evidence-and-stopping.md) requires evidence, [004](004-small-steps.md)
accepts a parent only from accepted children, [023](023-error-compounding.md)
makes "done" a kernel state, and [028](028-acceptance-criteria.md) defines the
acceptance checks. But there is no **task state machine** and no **WIP limit**:
nothing says a task is still open, nothing records why work was set aside, and
nothing stops a new task from starting on top of an unverified one.

## Solution

### 1. A task has explicit states

The single lifecycle is [072](072-task-lifecycle.md) §1–§3; the board's display
maps onto its states as in [003](003-progress-board.md) §2. The summary below
is not a second state list.

- Only the kernel moves a task between states; the model cannot declare `done`
  ([023](023-error-compounding.md) §6).
- `verifying` is not `done`: the acceptance checks are running and the evidence
  is not yet mapped ([028](028-acceptance-criteria.md) §4).
- `blocked` names the blocker and what would unblock it; `parked` records why
  work stopped and how to resume; `abandoned` records the reason and what
  partial work remains. Exit, resume and repair edges — including from `blocked`
  and `parked` — are defined in [072](072-task-lifecycle.md) §3.

### 2. One active task, by default

- The workspace has one `active` task (`WIP = 1`). Starting another requires the
  current one to be resolved first, with one of three decisions:
  1. **finish and verify** — the normal path;
  2. **park** — write a checkpoint: what is done, what remains, the next step,
     the pending verification and the condition to resume
     ([012](012-context-budget-and-clearing.md) §2);
  3. **abandon** — state the reason and what partial work is left behind.
- The kernel refuses to start a new active task while the previous one is
  `active` or `verifying` without one of these decisions. This is the agent-side
  fix: "almost done" can no longer silently become "next". The WIP slot is held
  by a leaf task; a parent task is a container awaiting its children and does
  not itself occupy the active slot ([004](004-small-steps.md) §3).
- **`blocked` releases the active slot** (WIP applies to `active` and
  `verifying`, not to a task waiting on an external condition); the blocked
  task is listed on the board and keeps its position. Resuming it reacquires
  the slot and passes the entry gates of [072](072-task-lifecycle.md) §3; the
  user may park or abandon a blocked task at any time.

### 3. The user may switch; the switch is recorded

- A user switching tasks is not a failure — it is normal. The agent records the
  current task as `parked` with its checkpoint and starts the new one when the
  user confirms.
- On return to a parked task, **verify first**: pending verification from the
  old work runs before new work on that task. A parked task is never resumed as
  if it were accepted.
- A question, a clarification or a review request is not a task switch; only a
  new goal is.
- The one question asked at a switch is concrete: finish/verify, park, or
  abandon — with the recommended option first
  ([010](010-recommendation-and-decision.md) §4).

### 4. Downstream consumes only verified output

- A new task that depends on a previous result may start only from a `done`
  task, not from an `active` or `verifying` one
  ([024](024-epistemic-status.md) §3).
- If the dependency is genuinely provisional, the new task is marked as working
  on unverified input, and its own output inherits that status
  ([024](024-epistemic-status.md) §2); this is an explicit, plan-declared
  exception for provisional work, never allowed for a high-risk effect or for
  an artifact whose verification is pending.
- This is what prevents the compounding in
  [023](023-error-compounding.md): a wrong result cannot become the foundation
  of the next step merely because the next step started.
- The dependency is an envelope ([002](002-proof-of-work.md) §3): when an
  upstream artifact the downstream task consumed changes or its envelope is
  invalidated ([050](050-stop-conditions.md) §2), the kernel invalidates the
  downstream result and returns it to verification; it does not stay trusted
  because the upstream task was `done` earlier.

### 5. Visibility and limits

- The board shows `active`, `verifying`, `blocked` and `parked` tasks with their
  age; parked tasks are not hidden
  ([002](002-proof-of-work.md), [014](014-logging-and-weekly-review.md)).
- A configurable parked limit (default three) is a prompt to decide, not a hard
  wall: when `parked == limit` and another task is parked, the user is prompted
  to either abandon an existing parked task or explicitly confirm keeping it
  (re-affirming its review/age), and the choice is recorded; a fourth parked
  task is allowed only after that answer.
- The weekly review reports: tasks started before the previous was verified,
  parked age, verification latency, and abandoned work
  ([022](022-measuring-real-benefit.md) §4).

### 6. Failure behaviour

- Missing state or an unknown transition: treat the task as `active` and
  unverified; do not start a dependent task.
- The gate is unavailable: the new task does not start (fail closed).
- A parked task whose checkpoint is missing or stale: it cannot be resumed
  silently; the agent re-reads the task and asks one question.
- An abandoned task keeps its partial artifacts and a note; it is not deleted
  silently.

### 7. Boundary

v1: the state machine, WIP = 1, park/abandon decisions, verify-first on resume
and the board. No automatic prioritisation and no learned scheduler; the user
decides what matters, the kernel enforces the state rules.

## Rationale

- "Started" and "verified" are different states; without a machine that says so,
  the difference disappears from every report.
- A WIP limit is the cheapest defense against the half-finished pile: it forces
  one decision at the moment of switching instead of a cleanup later.
- Recording a park makes a user's normal switching safe: the work is not lost,
  the resume point is explicit, and verification is not skipped on return.
- Restricting downstream work to verified output is the same rule as
  [004](004-small-steps.md) and [023](023-error-compounding.md), applied at the
  task boundary rather than inside one task.
- Visibility is what lets the user see the pile before it becomes a crisis.
