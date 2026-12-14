# Problem 012 — Context budget and when to start fresh

Status: accepted
Date: 2026-12-10
Amended: 2026-12-12 — a transcript token-sum nudge under the fraction trigger, default 150k, checkpoint instruction, info-level and never clearing (§3, §7)

## Problem

A conversation window is finite, and its quality degrades before it is full: the
agent starts repeating itself, forgets constraints, re-reads the same files, and
every extra turn costs more. A human can press clear, but cannot watch the
budget; waiting for the model's limit is already too late. Clearing without a
checkpoint loses decisions that were never written down. When should context be
reset, what must be saved first, and who owns the budget?

## Solution

### 1. Context is a budget, not a buffer

- Each model has its own window; the budget is relative to that window, never an
  absolute token number.
- Output space is reserved: the checkpoint starts at ~60% of the window and the
  hard stop is ~70%, configurable per model.
- Usage is measured from real token counts, not from turn count or elapsed time.

### 2. Checkpoint, then clear

- A clear is safe only after the durable state is written: goal, done, in
  progress, next step, open questions with options, decisions.
- The checkpoint lives in the project memory — `STATUS.md`, `DECISIONS.md`,
  `QNA.md` — not in the chat; the next session resumes from it.
- Clearing without a checkpoint is forbidden by policy, not merely discouraged.

### 3. Triggers

1. The fraction of the window (primary).
2. A task or milestone boundary — the cheapest and safest point.
3. Quality signals: repeated questions, a forgotten constraint, the same file or
   error revisited, a decision re-litigated.

On top of these, one measured guard for interactive sessions:

- **The nudge is capped by the fraction trigger, never over it.** The fraction
  of the window (§1) stays the authoritative budget and the primary trigger.
  In an interactive session, where no worker kernel is measuring the budget,
  the session also measures its own transcript and notifies at
  `min(150,000, 60% of the window)` — the configured threshold, default
  150,000, capped at the §1 checkpoint fraction so it can never fire after the
  fraction trigger. On a large window it warns early; where the cap binds, the
  two coincide and only the stronger warning is shown. The threshold is
  configurable per model or project, and changing it never relaxes §1.
- **The measurement counts each token once.** The transcript's current size is
  the latest provider-reported prompt size plus what was appended since — the
  last output and any tool results — and the system prompt and tool definitions
  are included because the provider's prompt count already contains them. When
  only text is available, the missing parts are estimated from it, the estimate
  is labelled, and the displayed number says so ("~154k of a 1M window"). The
  fraction budget keeps §1's real counts; the estimate is never the input to
  it, so the two measurements cannot disagree.
- **The nudge instructs a checkpoint and never clears.** Crossing the threshold
  emits one info-level line ([032](032-severity-ui.md) §1–§2: the `INFO`
  marker, no acknowledgement) — the count, the effective threshold, and the
  instruction to write the checkpoint of §2 now, into the project memory, then
  clear at the next task boundary (§4, [072](072-task-lifecycle.md) §5). The
  clear stays the user's command (§5): the nudge does not clear, does not block
  a turn and does not start a compaction. It is a notification, not a forced
  transition: the kernel's forced checkpoint and restart remain the worker
  behaviour.
- **It re-arms on growth, not on a checkpoint.** One nudge per crossing; a
  further one only after the count grows by another half-threshold (default
  75,000), whether or not a checkpoint was written — an ignored nudge is not a
  reason to stay silent while the context keeps growing. When the fraction
  trigger fires in the same turn, the stronger warning is emitted and recorded
  once in the event log ([014](014-logging-and-weekly-review.md) §3), so the
  dedupe has a durable record.
- **A missing measurement is visible.** If neither provider usage nor the
  transcript can be read, the size is shown as unknown in one info-level line,
  once per task and without the checkpoint instruction — there is nothing to
  compare — and the skipped measurement is recorded in the event log, so
  silence never looks like a small context. Each emitted nudge is an info-level
  event (count, effective threshold, window) in the same log — not a failure
  and not a second log.

### 4. A fresh context per task, not one long thread

- A new task starts with a fresh context and only the memory files it needs.
- Work larger than one budget is split into tasks ([004](004-small-steps.md)) and
  run by workers that each get a fresh, narrow context
  ([008](008-isolation-supervision.md)).

### 5. Who clears

- The model cannot clear its own session; in a CLI the clear is a user command
  and a hook can only warn or block.
- The kernel owns the budget: it measures usage, forces the checkpoint, and
  restarts the worker with a fresh context. The human gate remains only where an
  irreversible action needs approval ([010](010-recommendation-and-decision.md)).
- A long single task continues by compaction with an explicit written summary, or
  by handing the next slice to a fresh worker — never by silently letting the
  window fill.

### 6. What must not enter the checkpoint

- Secrets, tokens and credentials: redacted before writing
  ([009](009-local-storage.md) §3).
- Raw transcripts and large tool output: reference the artifact, do not copy it.

### 7. Boundary

v1: token accounting, thresholds per model, the transcript token-sum nudge
(info-level, interactive sessions), a checkpoint on trigger, and a worker
restart. No learned summarizer; compaction is a written summary with the same
fields as the checkpoint.

## Rationale

- Quality falls before the limit and cost rises with every stale token; a
  threshold measured against the model's own window is the only stable rule,
  and the absolute early default is capped by that fraction so it cannot
  outlive the rule it supplements.
- Checkpoint-first makes the reset safe: the state is durable, so a fresh context
  costs nothing but re-reading.
- Kernel ownership makes the reset automatic without a human watching a meter,
  and keeps the human gate only for decisions that cannot be undone.
