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

**Progressive decomposition is allowed.** For exploratory, debugging or
research-heavy work, the tree may start with high-level nodes and discover the
sub-tree as information arrives: a spike or discovery leaf runs first, and its
result expands the parent into verifiable leaves. The expansion is a planner
edit of the task tree recorded as a decision, subject to the same contract
rules; it never skips a leaf's contract or verification. A node whose
children are not yet known is not executed directly — it is expanded.

### 2. A leaf is a small step

- A leaf is a step that can be completed and verified in one pass.
- If a step cannot be verified in one pass, it is not a leaf: split it.
- A step that cannot be split is reported as a problem instead of being executed
  blindly.

### 3. Completion is bottom-up

- A parent is `done` only when every child has accepted evidence
  ([002](002-proof-of-work.md)) **and** the parent's own success criteria have
  their own accepted evidence: when child evidence does not establish the
  parent criterion, a verification step checks the combined outputs (the
  integration check, [005](005-parallel-correctness.md) §3). Children each
  passing is not the parent passing.
- A failing leaf stops its branch, not the whole tree; the report points at the
  failing step. The planner decides whether the failure is a local retry, a
  re-plan that rewrites the affected sub-tree, or a stop: a failure that
  invalidates the parent's premise halts the sibling branches before they spend
  budget on a doomed goal, and the halt is recorded.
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
