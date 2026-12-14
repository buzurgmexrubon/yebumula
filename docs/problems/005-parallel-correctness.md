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
- Before marking a node independent, the planner declares its inputs, outputs
  and side effects; nodes that write or read the same configuration, file,
  database or other shared resource have an edge or run serially. The absence
  of a path is not proof of independence; an undeclared or unknown interaction
  serializes.
- If independence is uncertain, the nodes run serially.

### 2. Isolation per worker

- Each parallel worker gets its own workspace or git worktree, its own context
  and its own budget.
- Workers do not share mutable state; communication happens through explicit
  inputs and artifacts.
- Isolation covers the runtime, not only tracked files: parallel runners get
  ephemeral runtime state — allocated ports, isolated database schemas or
  copies, separate scratch/temp directories, and worker-private caches — inside
  the sandbox ([008](008-isolation-supervision.md)). A shared host resource is
  either isolated or declared as an explicit dependency that serializes. A git
  worktree alone is not isolation.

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
- Parallelism is enabled only when **both** hold: the planner marked the nodes
  independent (§1) **and** an explicit concurrency setting above one exists
  (user request or plan configuration). A user request allows parallelism only
  for nodes the planner marked independent; it never bypasses §1.

### 6. Failure containment

- A failing or hung worker is stopped by its supervisor; other branches continue
  unless the failure invalidates a shared premise, in which case the planner
  halts the affected siblings and records why ([004](004-small-steps.md) §3).
- Downstream nodes of a failed branch are cancelled, not left pending. A partial
  set of passing branches is not merged or accepted until every required branch
  recovers ([004](004-small-steps.md) §3); optional branches are marked in the
  plan and excluded explicitly.
- A hang is detected by the task budget's time cap and a worker heartbeat;
  leftover processes and worktrees are stopped and cleaned up by the supervisor.
- The failure becomes a structured report for the supervisor
  ([008](008-isolation-supervision.md)).

## Rationale

- Parallelism multiplies both throughput and the cost of a wrong assumption;
  explicit independence checks make the gain real.
- Isolated workspaces turn merge conflicts into visible events instead of file
  corruption.
- The evidence rule must hold at any concurrency level, otherwise "fast" means
  "unverified".
