# Problem 002 — Proof of work and progress visibility

Status: accepted
Date: 2026-12-10

## Problem

When the agent says "done", the claim proves nothing. Two questions follow:

1. What proves the work was done at all?
2. What proves it was done correctly?

The user should not have to read every action in chat: that duplicates work and
disappears into the scroll. The user needs to see the current stage at a glance,
open the relevant part when needed, and get details only in logs. Lean-style: if
the work is proven, the individual steps do not matter.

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
   criterion: a test, an exit code, a measurement.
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

`todo → in_progress → blocked → verifying → done | failed`

- `blocked`: waiting for approval or an external dependency.
- `verifying`: evidence has been collected and the kernel is checking it.
- Only the core performs transitions.

### 5. Board

- The board is a projection of the append-only log, not separately maintained
  state. Restart and resume rebuild it from the log.
- Columns: **To do / In progress / Blocked / Verify / Done**.
- A card shows the title, the state, and one line of evidence (for example
  "3/3 checks passed"). Expanding it shows the evidence records and log links.
- The board carries no detail; detail lives in the log.

### 6. UI

- A local web dashboard bound to `127.0.0.1`, read-only, refreshed automatically
  when the log changes.
- CLI fallback: `yebumula board` prints the same board as text.
- Chat is not a progress channel: chat carries questions, decisions and a short
  final summary; progress lives on the board.
- The dashboard is never exposed beyond localhost by default.

### 7. Boundaries

- A one-step task gets only the success check; no full evidence bundle.
- A hard task or a retry gets the full evidence per criterion.
- The kernel stays small and trusted; checkers are code, not model judgments.

### 8. Security

- Verifier commands run through the policy gate and sandbox with timeouts
  (see [001](001-evidence-and-stopping.md)).
- The dashboard only reads logs; it never executes actions.

## Rationale

- Lean analogy: a proof is accepted by the kernel, not by the prover's claim;
  the steps do not matter, the checked result does.
- Reliability: state transitions and evidence are mechanical, so a model error
  or a dishonest claim cannot mark work as done.
- Usability: the user sees the stage and the evidence on demand; chat stays for
  dialogue.
