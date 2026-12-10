# Problem 004 — Large work must be split into small, verifiable steps

Status: accepted
Date: 2026-12-10

## Problem

Handing over a large task in one go — "build the whole project" — without
splitting it into small steps means errors surface only at the end, after most of
the work is done. Even when the user gives a big task, and even when the user asks
for speed, the agent must split it into small steps first.

## Solution

### 1. Task tree before execution

A big task is never executed directly. The planner produces a tree or DAG before
any work starts. Each node has a contract (see
[001](001-evidence-and-stopping.md)):

- goal;
- inputs and outputs;
- success criteria — observable and independently checkable;
- budget: steps, time, tokens, money;
- dependencies;
- owner role.

### 2. A leaf is a small step

- A leaf is a step that can be completed and verified in one pass.
- If a step cannot be verified in one pass, it is not a leaf: split it.
- A step that cannot be split is reported as a problem instead of being executed
  blindly.

### 3. Completion is bottom-up

- A parent is `done` only when every child has accepted evidence
  ([002](002-proof-of-work.md)).
- A failing leaf stops its branch, not the whole tree; the report points at the
  failing step.
- The user sees the first failure early, not at the end of the project.

### 4. Speed does not bypass decomposition

- A speed request changes budgets, concurrency and model choice.
- It never removes the task tree, the success criteria or the evidence checks
  ([005](005-parallel-correctness.md)).

### 5. Boundary

A trivial one-step task does not need a tree; its task contract is enough. The
tree appears when the work has more than one verifiable step.

## Rationale

- Errors are cheapest at the first small step; decomposition moves detection to
  the left.
- Small steps make evidence per step possible; without them "done" is a single
  unverifiable claim.
- The task tree is also the input for parallelism and supervision: independent
  branches can run in parallel, failed branches can be restarted.
