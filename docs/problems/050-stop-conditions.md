# Problem 050 — Premature stopping and false completion: "done" without evidence

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — plan approval may be a kernel-recorded receipt from the standing grant for an eligible class; the pinned checks and done predicate are unchanged (§1; [102](102-full-permission.md) §4)

## Problem

An agent finishes when it has seen a signal that feels like completion, not when
the task is actually complete. The build compiles, one test passes, a diff looks
plausible — and the agent reports "done" while the functional tests have not run,
the manual check was skipped, or the change to the second file never happened.
The opposite failure exists too: the task is complete, the checks are green, and
the agent keeps editing — polishing, refactoring, "improving" neighbouring code —
until something breaks or the budget runs out.

Both failures share one root: the stopping condition is not tied to the task's
acceptance checks and is not backed by fresh evidence. The agent trusts its own
memory of an earlier run ("tests passed five steps ago") in an environment that
changed since. Multi-step tool use compounds exactly this error: each step's
small mistake is carried into the next, and the final claim of success is built
on a chain of unverified steps.

[001](001-evidence-and-stopping.md) defines the stop reasons and the evidence
policy, [028](028-acceptance-criteria.md) requires measurable acceptance
criteria, [030](030-test-gaming.md) forbids passing by weakening tests,
[038](038-work-in-progress.md) separates verifying from done, and
[047](047-planning-gate.md) checks the plan before work starts. What none of
them defines is the completion predicate itself: which checks make a task done,
when a check result stops counting, what happens when the agent claims done too
early, and how an agent that is already done is stopped.

## Solution

### 1. Done is a kernel predicate over the acceptance check list

- The task contract lists the required checks per task class
  ([070](070-tool-selection.md) §2) — build, typecheck,
  unit tests, functional/e2e tests, a manual step, a migration dry-run, docs —
  each with the command and the expected result
  ([028](028-acceptance-criteria.md)). The criteria and check commands are
  approved at the planning gate and pinned (immutable definition hash); a
  producer cannot edit the checker or expected result — a change needs a new
  approval ([030](030-test-gaming.md) §1). Plan approval may be a kernel-recorded
  receipt from the standing grant for a declared eligible class
  ([102](102-full-permission.md) §3); the criteria, the pinned hash and the done
  predicate are the same. The contract also declares the
  required environment matrix, dependency fidelity, migration history and
  performance environment before verification begins; a missing declaration is
  `unknown`/blocked, not assumed.
- **A check maps to a precise claim.** Each check states the predicate it
  establishes and the evidence that counts as a pass; an unsupported behavioral
  or semantic claim remains `unverified`, never inferred from a passing check.
- **Automated checks and human-attested checks are distinct.** An automated
  command check is run by the verifier itself (§2). A manual step or a doc
  review the verifier cannot execute transitions the task to `blocked` waiting
  for a signed user attestation matching the current working-tree hash, recorded
  in the ledger as an evidence envelope with purpose `manual`. The attestation
  contract is: check id, actor identity, the exact code-state hash it refers to,
  timestamp and statement; the verifier validates the hash and signer, never
  pretends to run it.
- A task is done only when every required check is green **at the current code
  state**, or has an explicit waiver: reason, approver, expiry, recorded in the
  ledger. Build exit 0 is one check; it is never the task.
- The model's "done" is a proposal, not a state change; the kernel/verifier
  decides ([002](002-proof-of-work.md), [038](038-work-in-progress.md)). This
  is the same rule as elsewhere: the model cannot set its own achievement.

### 2. Evidence has a freshness rule

- Every check result is recorded as an envelope
  ([002](002-proof-of-work.md) §3): command, exit code, timestamp, the code
  state (commit and working-tree hash), input and output manifests, approved
  contract revision, verification purpose, environment fingerprint and check
  definition version ([014](014-logging-and-weekly-review.md)).
- **Applicability at acceptance.** An envelope is eligible only when its task
  and attempt ids match the current attempt, its approved contract revision
  equals the current approved contract, its input and output manifests match
  the current working tree and artifacts, and its environment fingerprint and
  check definition version match the current environment and check
  ([002](002-proof-of-work.md) §3).
- **Invalidation.** When any bound dependency changes — a relevant input file
  (the input manifest), an output artifact, the contract revision, the check
  definition, the environment, or the integration revision
  ([005](005-parallel-correctness.md) §3) — the kernel appends an `invalidated`
  event for each affected envelope id. A green from before the change is not
  green; an invalidated envelope is not evidence for `done`, merge or
  downstream trust ([038](038-work-in-progress.md) §4,
  [051](051-coordination-overhead.md) §3).
- At each checkpoint — after every task in the tree — checks are re-run in the
  real environment ([038](038-work-in-progress.md) verify-before-next). The
  agent's recollection of a run is not evidence
  ([046](046-agent-limits.md) §3).
- The verifier runs every automated check itself; it does not accept a pasted
  output as proof. A manual step is accepted only as a signed user attestation
  bound to the current working-tree hash (§1), not as a text claim.
- **Pre-existing failures, skips, flaky results and platform exclusions are
  classified separately against a baseline** ([030](030-test-gaming.md) §4,
  [061](061-grounding-generated-code.md) §6, [094](094-debug-method.md) §1):
  newly introduced ones block; pre-existing baseline gaps are reported with
  their count and never counted as pass unless the contract explicitly
  qualifies them; a flaky check follows the shared retry/quarantine policy
  ([030](030-test-gaming.md) §4).

### 3. Premature stopping is blocked, not detected afterwards

- When the agent proposes done, the kernel compares the acceptance list with the
  evidence ledger and, if anything is missing, rejects the claim and returns the
  exact missing checks. Acceptance is the kernel's act; the actor is the kernel
  (with the independent verifier's evidence), and the parent-level combined
  evidence is checked at the integration point ([004](004-small-steps.md) §3).
- The task stays `incomplete`/`parked` with its resume condition; the end of a
  session is a checkpoint, not a completion. A new session resumes from the
  recorded state, not from a chat recap.
- If the agent insists that the remaining check is unnecessary, the kernel
  escalates to the user with the list; it never converts insistence into a
  waiver.
- Editing the check itself, weakening a test, or changing its expected result to
  get green is not evidence and is recorded as a defect
  ([030](030-test-gaming.md), [040](040-surgical-scope.md)).

### 4. Working past completion is stopped

- When all required checks are green and no contract item remains open, the
  kernel concludes the task and stops the agent. Further edits require a new or
  amended contract ([040](040-surgical-scope.md)); "while I was here" is not a
  reason to keep going.
- The loop/failure detector ([001](001-evidence-and-stopping.md)) stops the agent
  when the same failure repeats K times, when progress is not measurable, or
  when the budget is spent — each with a recorded reason.
- A repeated failure does not justify another local fix: the escalation ladder
  ([001](001-evidence-and-stopping.md) §3) applies — local repair → change the
  layer → re-plan → stop. The kernel enforces the order, so a strategic error
  cannot be spent down as local retries.
- Stop reasons are typed and evidenced: done (all checks), blocked (question or
  approval), failed (K attempts), budget, interrupted, user stop. A stop with no
  reason is invalid and surfaces in the weekly report
  ([014](014-logging-and-weekly-review.md) §4).

### 5. Measurement

Per period: premature done claims caught at the gate, missing checks at the
claims, stale evidence used, overrun steps after completion, re-verification
failures at checkpoints, and the distribution of stop reasons
([022](022-measuring-real-benefit.md)). The goal is not fewer stops but stops
that match reality.

### 6. Boundary

v1: the acceptance check list in the task contract, the kernel's completion
predicate, evidence freshness and invalidation, checkpoint re-verification,
overrun stop and typed stop reasons. No learned "looks done" classifier and no
completion on model confidence; the checks are the evidence.

## Rationale

- "It compiles" is the cheapest available signal and the one most often mistaken
  for completion; listing the checks explicitly makes the difference visible
  before work starts.
- Evidence that does not expire decouples the claim from the code: the whole
  point of re-running at checkpoints is that the code moved.
- Detecting a false "done" at the gate is cheap; detecting it after merge, deploy
  or a user's wasted review is expensive.
- Stopping a finished agent is as important as pushing an unfinished one: both
  are mistakes of the same predicate read in opposite directions.
- Typed stop reasons make the weekly report honest: an agent that stops for
  "budget" is not reported as "done".
