# Problem 005 — Parallel and fast execution must stay correct

Status: accepted
Date: 2026-12-10

## Problem

The user may ask for parallel, fast work. Parallelism must not weaken
correctness, verification or the evidence rules.

## Solution

### 1. Parallel only where the graph proves independence

- Parallelism is allowed only between nodes with no dependency path between them.
- Dependencies are explicit in the task tree
  ([004](004-small-steps.md)); the scheduler never guesses.
- If independence is uncertain, the nodes run serially.

### 2. Isolation per worker

- Each parallel worker gets its own workspace or git worktree, its own context
  and its own budget.
- Workers do not share mutable state; communication happens through explicit
  inputs and artifacts.

### 3. Merge is explicit

- Merging follows a declared rule and a deterministic order.
- Conflicts are detected and reported, not silently resolved by one worker
  overwriting another.
- A final integration check runs after the merge; acceptance requires all
  evidence plus the integration check. Branch evidence and the integration
  check are envelopes bound to the merge/integration revision
  ([002](002-proof-of-work.md) §3); if the base or the merge revision changes,
  the kernel invalidates them and the check is re-run
  ([050](050-stop-conditions.md) §2).

### 4. Speed is a budget, not an override

- A speed request changes concurrency, model choice or budgets.
- It never removes success criteria, evidence or the integration gate.
- A branch may retry with a different layer ([001](001-evidence-and-stopping.md))
  without affecting other branches.

### 5. Serial by default

- The default is serial.
- Parallelism is enabled only for nodes the planner marked independent, or when
  the user explicitly asks for it and the graph allows it.

### 6. Failure containment

- A failing or hung worker is stopped by its supervisor; other branches continue.
- The failure becomes a structured report for the supervisor
  ([008](008-isolation-supervision.md)).

## Rationale

- Parallelism multiplies both throughput and the cost of a wrong assumption;
  explicit independence checks make the gain real.
- Isolated workspaces turn merge conflicts into visible events instead of file
  corruption.
- The evidence rule must hold at any concurrency level, otherwise "fast" means
  "unverified".
