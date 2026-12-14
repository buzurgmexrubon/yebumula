# Problem 020 — Cost control and repeated-failure detection

Status: accepted
Date: 2026-12-10

## Problem

The agent can wander, spend a large amount of tokens and money, and repeat the
same error until a human notices. Budgets already exist in principle
([001](001-evidence-and-stopping.md) §6), failures are recorded
([011](011-learning-from-failures.md)), and context is measured against the
model window ([012](012-context-budget-and-clearing.md)). Three holes remain:

1. **Money is a budget line that nothing measures.** Token counts are not money,
   and a task, session or day can exceed the user's real spend while every
   individual task stays under its own cap.
2. **"The same error" has no mechanical definition.** The retry rule of 001 §3
   cannot fire reliably; the only detector left is the model's own judgment —
   which is exactly what loops.
3. **A hard stop in the middle of a step loses work** and invites a silent retry
   after resume.

## Solution

The kernel owns cost, as it owns the context budget
([012](012-context-budget-and-clearing.md) §5). The model cannot raise, estimate
away or ignore a cap.

### 1. Measured cost, not estimated

- The unit is the provider's **real usage report**: input, output and cached
  tokens, multiplied by the current price for the model in use. Cached input has
  its own price; it is never counted at the full rate.
- Tool calls are recorded separately with their declared cost. A tool that can
  spend money or quota must declare a cost class; a tool with no declaration is
  treated as unmetered only if it is on the kernel-maintained allowlist of
  local, read-only tools — never because the tool declares itself so. Any
  undeclared tool not on that list is rejected at registration (or requires a
  declaration before use).
- The price table is versioned config, updated when a provider changes prices. A
  price is never guessed at runtime. An unknown model price is a configuration
  error surfaced at task start, not a zero.
- Each attempt appends a cost record to the attempt ledger
  ([001](001-evidence-and-stopping.md) §2): tokens by class, money, tool calls,
  and the progress signal the attempt produced. An operation's cost and tokens
  are carried in its outcome record ([075](075-tool-failures.md) §3); an
  unmatched intent means an unrecorded cost that is reconciled on resume. The
  ledger is the source for the board, resume and the weekly review
  ([014](014-logging-and-weekly-review.md)).

### 2. Caps at every level, hierarchy explicit

- `attempt ≤ task ≤ session/day ≤ project ≤ organization/period` (the
  organization and period levels are [059](059-cost-runaway.md) §2's). Each
  level has its own cap in config. A task contract may lower a cap, never raise
  the global one ([001](001-evidence-and-stopping.md) §6).
- The task cap is the one from the task contract. The session/day cap catches the
  case of many small tasks that each stay under their own limit — the way a
  per-task-only budget is bypassed.
- Soft threshold (default 80%): the kernel warns once with spend, rate and
  projected overrun. Hard cap (100%): the task stops at a safe point. There is no
  silent extension.
- **Admission reserves atomically.** Before an attempt starts, the kernel
  reserves the maximum enforceable charge against every applicable ancestor
  and the shared session/day/project account in one atomic operation; actual
  usage settles against the reservation afterward, and unresolved commitments
  stay held until reconciled ([075](075-tool-failures.md) §3). Concurrent
  attempts cannot each see the same remaining budget and overspend; when the
  authoritative accounting is unavailable, new spending is refused.

### 3. Stop is a checkpoint, not a crash

On a hard cap the kernel:

1. stops before the next action, not inside one;
2. writes the checkpoint — goal, done, in progress, next step, open questions
   with options — the same durable state as
   [012](012-context-budget-and-clearing.md) §2. A pre-cap checkpoint trigger
   (default 95%, configurable) starts the checkpoint while budget remains, and
   at the hard cap the kernel constructs the checkpoint **deterministically
   from existing structured state without a model call**, so checkpointing can
   never breach the cap;
3. reports the partial result, spend by level, and what remains;
4. asks the user once whether to raise the cap and continue. No answer means
   stop; the task stays resumable.

A cap breach is never swallowed by a retry. The model cannot re-enter the task
with the same budget, and a new attempt does not reset the counters of the
levels above it.

### 4. Normalized failure signature

A failure signature is what makes "the same error" checkable:

- **error class** when the tool or test emits structured output; otherwise the
  first error line;
- **normalized message** — timestamps, absolute paths, ids, hex addresses and
  whitespace removed;
- **exit code**;
- **location** — file and line, relative to the project root.

The signature is stored with the attempt; line numbers are metadata, not part
of the identity (error class + file + symbol + normalized message), and only
fix attempts on the same signature with no new external evidence are counted —
diagnostic re-runs are not. If the next attempt produces the same signature, the
kernel requires a declared layer change — solution, diagnosis, environment, or
order ([001](001-evidence-and-stopping.md) §3) — and rejects an attempt that
repeats the same action or parameters; the counter composes with the exact K
rule of [001](001-evidence-and-stopping.md) §3/§5. Automatic bounded retries of
`failed + transient` calls follow [075](075-tool-failures.md) §2 and are not
attempts under this counter. Retries are matched by structured action identity
(tool plus normalized arguments), input state and prior outcome — not by
wording. The model's opinion that "this time is different" is not evidence
([001](001-evidence-and-stopping.md) §4).

The same signature is matched against recorded dead ends
([011](011-learning-from-failures.md) §3) and against memory from earlier
sessions ([019](019-cross-session-memory.md)) before a retry, so a failure
already paid for is not rediscovered at full price.

### 5. No progress means no spend

- K consecutive attempts with no new external evidence stop the task
  ([001](001-evidence-and-stopping.md) §5).
- The cost governor adds the rate view: spend per unit of progress (a passing
  test, a verified step). Rising spend with flat progress stops earlier than the
  hard cap.
- Repetition of the same action is detected by the **action signature** — tool
  plus normalized arguments — independently of the error text.

### 6. Out of scope

Model routing — sending mechanical steps to a cheaper model — is a separate
decision. It changes quality, not accounting, and mixing it into this policy
would hide which change caused an outcome.

### 7. Boundary

v1: real usage accounting, a versioned price table, four cap levels,
checkpoint-on-cap, normalized failure and action signatures, dead-end matching.
No learned spend prediction, no automatic budget negotiation, no routing.

## Rationale

- A budget that is not measured is advice. Real usage and a versioned price
  table are the only numbers the user can check against an invoice.
- Per-task caps alone are trivially bypassed by splitting work into many small
  tasks; the session cap is what actually protects the user's wallet.
- Stop-with-checkpoint makes the limit safe: the work is durable and resumable,
  so hitting the cap does not cost the attempt.
- A mechanical signature is the difference between "retry with a new assumption"
  and "repeat the same assumption at full price"; exact hashes are too brittle
  and model judgment is the failure mode itself.
- Keeping routing out preserves the experiment: one lever at a time.
