# Problem 012 — Context budget and when to start fresh

Status: accepted
Date: 2026-12-10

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
  ([009](009-local-storage.md)).
- Raw transcripts and large tool output: reference the artifact, do not copy it.

### 7. Boundary

v1: token accounting, thresholds per model, a checkpoint on trigger, and a worker
restart. No learned summarizer; compaction is a written summary with the same
fields as the checkpoint.

## Rationale

- Quality falls before the limit and cost rises with every stale token; a
  threshold measured against the model's own window is the only stable rule.
- Checkpoint-first makes the reset safe: the state is durable, so a fresh context
  costs nothing but re-reading.
- Kernel ownership makes the reset automatic without a human watching a meter,
  and keeps the human gate only for decisions that cannot be undone.
