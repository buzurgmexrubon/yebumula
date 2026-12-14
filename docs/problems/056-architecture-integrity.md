# Problem 056 — Patch on patch: architectural integrity across iterations

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — a temporary patch also states what it breaks or postpones and the proper solution beside it (§2)

## Problem

An agent fixes a bug in one file by adding a workaround somewhere else. The
change passes its check, so it lands. The next fix adds another workaround at
the next convenient seam. After five or ten iterations the code is tangled
enough that the agent no longer understands its own code, and every new change
breaks three previously working functions. Each step was locally justified; the
sum is a regression machine.

The mechanisms exist around this failure but not against it across iterations.
[040](040-surgical-scope.md) keeps a change inside its contract,
[004](004-small-steps.md) splits large work, [046](046-agent-limits.md) asks for
a project map on legacy code, [048](048-docs-sync.md) keeps docs current,
[011](011-learning-from-failures.md) records failures,
[033](033-merge-gate.md) gates merge, [030](030-test-gaming.md) forbids passing
by weakening tests, and [050](050-stop-conditions.md) requires fresh evidence.
What is missing is the loop-level guarantee: a maintained architecture model, a
bounded workaround policy, a regression guard at every iteration, a complexity
and diff budget, and refactors as their own task instead of patches inside bug
fixes.

## Solution

### 1. A maintained project map

- Every module has a 3-5 line header: why it exists, what it connects to, and
  which file is the source of truth for its data or rules
  ([046](046-agent-limits.md) §4).
- A dependency map records the edges; a structural change updates the map in the
  same change ([048](048-docs-sync.md)).
- A changed file that is absent from the map is a flag; a structural change
  without a map is blocked until the map exists. The map is what the agent reads
  before editing and what the verifier checks the change against.

### 2. Workarounds are bounded

- The default is a fix in the owning module, at the root cause
  ([040](040-surgical-scope.md)).
- A temporary patch is allowed only with all four: a `temporary` label, a removal
  task, an owner, and an expiry. A patch missing any of them is rejected.
- The patch is reported with what it breaks or postpones and the proper
  solution beside it — a label alone is not the record.
- Workaround budget per task and per module; exceeding it stops the work and
  turns it into a refactor (section 5). An expired workaround is a mandatory
  removal task and shows in the weekly report
  ([014](014-logging-and-weekly-review.md) §4).

### 3. Regression guard at every iteration

- Before the change, find the dependents (call graph/search) and add regression
  tests for the affected functions; the tests are part of the acceptance check
  ([028](028-acceptance-criteria.md)).
- During local edit iterations, run the affected and dependent tests found via
  the call graph; the **full suite** runs at the pre-merge gate. Results are
  subject to the freshness rule ([050](050-stop-conditions.md) §2).
- A previously passing test that now fails is a failed task: revert the change,
  never patch on top. Regression is a stop signal, not new scope. The one
  exception is a **defective or outdated test** whose assertion contradicts the
  specification: fixing it is a separately approved step with human or
  independent-verifier sign-off proving the contradiction, flagged in the diff
  ([030](030-test-gaming.md) §1).

### 4. Complexity and diff budget

- Track a small, meaningful set of structural metrics per module — file and
  function length, cyclomatic complexity, duplication, dependency cycles — plus
  the task's diff budget ([040](040-surgical-scope.md)).
- Crossing a threshold means the work is a refactor, not a bug fix; the metrics
  are few and explained, not a tool zoo.
- The regression guard and the diff budget are required checks in the gate
  manifest ([033](033-merge-gate.md) §1); a failed or unknown result blocks the
  merge.

### 5. Refactor is a separate task

- A refactor has its own contract, tests and approval; it is never smuggled into
  a bug fix ([040](040-surgical-scope.md), [004](004-small-steps.md)).
- When the fix would otherwise be a patch on top of a structural problem, the
  fix waits for the refactor; the queue shows both, and the user chooses the
  order.

### 6. Comprehension check

- The agent explains the changed area: what it does, why the change is there,
  what the risk is and how to revert ([040](040-surgical-scope.md)).
- A changed file the agent cannot explain, or one outside the map, has unknown
  ownership and blocks merge; the unknown-surface metric must not grow
  ([046](046-agent-limits.md)).

### 7. Detection over iterations

- After each change, compare the map with the code and count workarounds,
  regressions and complexity growth.
- An upward trend triggers a refactor or design check in the weekly review
  ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md)) — before the code becomes the failure.

### 8. Failure behaviour

- Map missing: build it first; do not proceed on a guessed structure.
- Tests missing: write the regression test before the fix, not after.
- Budget exceeded: stop and refactor; never "one more patch".
- Expired workaround: mandatory removal task; the report shows the age.
- Regression after a change: revert; a second attempt starts from the reverted
  state ([001](001-evidence-and-stopping.md) §3).
- Unknown ownership: merge blocked.

### 9. Boundary

v1: the project map, the workaround policy, the per-iteration regression guard,
the complexity and diff budget, refactors as separate tasks, and the
comprehension check. No automatic architecture inference, no large metric suite,
and no claim that a single metric measures quality.

## Rationale

- Each patch is locally reasonable; only a loop-level artifact (the map, the
  budgets, the trend) can see the accumulation.
- A workaround with an owner and an expiry is a debt with a due date; one
  without them is permanent by accident.
- Re-running the suite after every change is what makes "three functions broke"
  visible at the iteration that caused it, not ten iterations later.
- Refactors as separate tasks keep the bug fix small and the structural change
  reviewable, which is the same contract the rest of the design already uses.
- Comprehension is the cheapest test of whether the agent still owns the code it
  wrote; an explanation failure predicts the next regression.
