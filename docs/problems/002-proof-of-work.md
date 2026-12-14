# Problem 002 — Proof of work

Status: accepted
Date: 2026-12-10

## Problem

When the agent says "done", the claim proves nothing. Two questions follow:

1. What proves the work was done at all?
2. What proves it was done correctly?

## Solution

### 1. The kernel decides, not the model

- The model is an untrusted proposer; the core is the kernel.
- A task can enter `done` only when the kernel has accepted evidence for every
  success criterion.
- The model cannot write evidence records or change task state directly; only the
  trusted tool runner and the core do that.

### 2. Three evidence questions

1. **Did it happen?** An artifact exists: a git diff, a file, command output —
   recorded with a content hash.
2. **Is it correct?** An independent check against the pre-registered success
   criterion: a test, an exit code, a measurement. What makes a check
   independent is defined in [023](023-error-compounding.md) §5 and
   [044](044-provider-diversity.md) §3.
3. **Does the claim match the evidence?** Evidence is written by the tool runner
   at execution time, with the command, timestamp and hash; commands are
   reproducible.

### 3. Evidence bundle

Per success criterion:

- criterion id and text;
- check type (command / test / measurement / artifact);
- the exact command;
- exit code and output digest;
- timestamp;
- artifact hashes.

Evidence goes into the append-only session log. `done` requires accepted evidence
for every criterion; missing evidence means `failed` or `blocked`, never `done`.

### 4. Task state machine

Superseded by [072](072-task-lifecycle.md) §1: the lifecycle, its states and its
transition gates now live there. The states below are kept only for the
evidence rules in §3.

`todo → in_progress → blocked → verifying → done | failed`

- `blocked`: waiting for approval or an external dependency.
- `verifying`: evidence has been collected and the kernel is checking it.
- Only the core performs transitions.

### 5. Boundaries

- A one-step task gets one success criterion with the full §3 evidence fields
  for that criterion; it does not get a bundle of several criteria.
- A hard task or a retry gets the full evidence per criterion.
- The kernel stays small and trusted; checkers are code, not model judgments.

### 6. Security

- Verifier commands run through the policy gate and sandbox with timeouts
  (see [001](001-evidence-and-stopping.md)).
- The dashboard only reads logs; it never executes actions.

## Rationale

- Lean analogy: a proof is accepted by the kernel, not by the prover's claim;
  the result is checked, the steps do not matter.
- Reliability: state transitions and evidence are mechanical, so a model error
  or a dishonest claim cannot mark work as done.
- A progress view can then show the checked result without duplicating the work
  (see [003](003-progress-board.md)).
