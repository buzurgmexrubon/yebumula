# Problem 008 — Isolation and supervision of workers

Status: accepted
Date: 2026-12-10

## Problem

Go has goroutines; Erlang and Elixir on the BEAM have isolated processes that are
restarted when they crash. Which model keeps a failing part from corrupting the
rest of the work, and how is a failure recovered?

## Solution

### 1. Isolation

- Each worker runs isolated: its own sandbox, process or git worktree, its own
  context and budget ([005](005-parallel-correctness.md) §2).
- Workers share no mutable in-process state or workspace; they exchange explicit
  inputs and artifacts. External resources — a database, an external API, a
  host port or network namespace — are not worker memory: when siblings share
  one, it is declared as an explicit dependency and coordinated, or isolated
  per worker. A crash or hang affects only that worker's sandbox; a shared
  external resource that is left inconsistent by a failure is the case §4
  `one_for_all` handles.

### 2. Supervisor tree

- The core is the supervisor: it spawns, monitors, restarts and stops task nodes.
- Each task node has a supervisor that owns its children.
- Supervisors are code, not models; they do not need a model to decide that a
  child failed.

### 3. Let it crash, then decide

A worker failure is a structured event, not an exception that propagates. The
supervisor chooses one of:

1. retry — with a different layer, following
   [001](001-evidence-and-stopping.md);
2. re-plan — the task tree is wrong and must be rebuilt;
3. escalate — report to the parent or the user with evidence and options.

Before any restart or retry, the crashed worker's unmatched operation intents
are reconciled as possibly executed ([075](075-tool-failures.md) §3); no effect
is re-executed blindly. The parent's state is never corrupted by a child
failure.

### 4. Restart strategies

- `one_for_one` (default): restart only the failed child.
- `one_for_all`: restart all siblings when they share a resource that is now
  inconsistent.
- Restarts are bounded by the budget and by the no-new-evidence rule; after the
  limit, escalate.
- **Every child runs in its own process group / Job Object**; stopping or
  cancelling kills the whole tree, and stale children are reaped at startup
  ([018](018-implementation-language.md) §6). Before a replacement is dispatched,
  the old assignment's publication authority is invalidated: a late result
  from an interrupted attempt is rejected and recorded as interrupted
  ([075](075-tool-failures.md) §3). Run and attempt generations are recorded so
  a resumed task cannot accept a result from a previous generation.

### 5. Failure report

Every failure carries: what failed, where, the evidence, the remaining budget, and
the options. This is the input to the next decision, not a log line to ignore.

### 6. Boundary

v1 uses two levels (planner → workers) with the core as supervisor. Deeper
supervision trees are added only when a real need is shown.

## Rationale

- The BEAM model fits: isolation plus supervision plus "let it crash" keeps one
  failure local and recoverable.
- Goroutines are a concurrency tool, not an isolation or supervision model;
  shared memory would let one worker corrupt another.
- Bounded restarts prevent an infinite retry loop, which is the failure mode of
  unsupervised agents.
