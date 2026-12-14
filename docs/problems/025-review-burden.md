# Problem 025 — Review and fix time: small diffs, automation first, bounded loops

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — review in two passes (spec first, code quality second) plus an architecture/readiness pass for structural changes (§4)

## Problem

Reviewing and repairing a change often costs more time than writing it, and the
cost grows faster than the diff: a large change hides defects, invites
rubber-stamping, and turns every review into a negotiation. An agent that
produces a lot of code quickly can therefore make the human slower overall — the
same inversion [022](022-measuring-real-benefit.md) warns about.

yebumula already splits work into verifiable leaves
([004](004-small-steps.md)), keeps verification independent
([023](023-error-compounding.md)), and records human active time
([014](014-logging-and-weekly-review.md), [022](022-measuring-real-benefit.md)).
But none of that bounds the **review** itself. Three holes remain:

1. **No reviewable unit.** A leaf can still produce a diff too large to review,
   and a task can mix a refactor with a behavior change, so the reviewer cannot
   separate what must be checked from what is noise.
2. **Human time is spent on what automation already knows.** Tests, types, lint,
   security and secret scans exist ([016](016-secret-safe-commits.md),
   [021](021-slopsquatting.md)) but are not enforced as a gate before a human
   looks; failures reach the reviewer instead of returning to the worker.
3. **The fix loop is unbounded.** Review round after round, nits blocking
   progress, and the same defect returning — review ping-pong with no stop rule
   and no measurement.

## Solution

### 1. The reviewable unit is one logical change

- One change has one purpose and one risk class. A refactor and a behavior change
  are separate changes; a rename and a bug fix are separate changes.
- A configurable size budget (lines and files) applies to a reviewable diff.
  Above it, the change is split; an exception is allowed only for mechanical
  changes (generated code, mass rename) with automated proof that behavior did
  not change.
- Every change carries an **evidence packet**: what changed, why, the success
  criteria ([001](001-evidence-and-stopping.md) §1), the evidence (test output,
  logs, diffs), the risk, the rollback, and the status labels of the inputs and
  outputs ([024](024-epistemic-status.md)). Each evidence item is identified by
  its envelope ([002](002-proof-of-work.md) §3); a packet whose envelope is
  inapplicable is not evidence ([050](050-stop-conditions.md) §2). The packet
  is an entry in the gate manifest ([033](033-merge-gate.md) §1). Its objective
  fields — diff stats, test results, status labels, links to raw logs — are
  assembled deterministically by the tooling, not summarised free-form by the
  worker; the worker's prose is commentary beside them.
- The packet is written for a non-expert: one screen, no raw transcript.

### 2. Automation before the human gate

- The order is fixed: build, tests, type check, lint, security scan, dependency
  gate, secret scan ([016](016-secret-safe-commits.md),
  [021](021-slopsquatting.md)). A red gate returns the change to the worker; it
  does not consume human review time.
- A human reviews what automation cannot judge: the design and approach, the
  interpretation of the requirement, risk and irreversibility, security
  judgment, and user-facing behavior. Mechanical parts are spot-checked against
  their evidence, not read line by line.
- Automated checks never replace the human gate for irreversible changes
  ([013](013-permissions-and-approvals.md)); they only make the human's part
  smaller.

### 3. Findings have severity, and the loop is bounded

- Every finding is classified: **blocking** (correctness, security, requirement),
  **important**, or **nit**. Only blocking findings stop the change; nits are
  batched or deferred and never reopen a verified change. **Important**
  findings do not stop the change on their own: an important finding is fixed
  in the same round if a blocking finding already returns the change; otherwise
  it becomes a tracked follow-up task before merge, with an owner — never
  silently dropped.
- At most two review rounds per change (configurable): round one returns
  findings, round two verifies the fix. Unresolved findings then go to a
  replan or an escalation with options — never to a third round.
- If measured review plus fix time exceeds a budget tied to the change's diff
  size or risk class (or the expected human baseline), the approach or the
  diff size is wrong: the task returns to the planner
  ([001](001-evidence-and-stopping.md) §5, [004](004-small-steps.md)), instead of
  pushing the same change harder. Review time is compared with the expected
  human baseline, not with agent writing time.
- A review budget is part of the task contract ([001](001-evidence-and-stopping.md)
  §6); exhausting it stops the task with a checkpoint and a report
  ([020](020-cost-control.md) §3), not with an unfinished review loop.

### 4. Roles and incremental review

- The reviewer is a separate role ([006](006-agent-organization.md),
  [023](023-error-compounding.md) §4): the worker cannot approve its own change,
  and the verifier cannot edit. Findings are structured records with severity and
  evidence, not free-text opinions.
- A re-review covers what changed since the last reviewed revision plus its
  callers and dependents where behaviour can change; an unchanged part that was
  already verified by every required pass is not re-read. Any part that has not
  yet passed a required pass is reviewed under that pass in the next round —
  incremental scope never skips a pass that never ran. Automated gates rerun in
  full on each revision; the worker's evidence packet lists any unchanged
  region the diff is expected to affect.
- A reviewer's approval must map each success criterion to evidence
  ([015](015-plan-approval.md), [023](023-error-compounding.md) §5); a missing
  mapping is a rejection, not a courtesy pass.
- **Review runs in two passes, and pass one can end it.** Pass one checks the
  change against the spec and contract — does it do what was agreed, within the
  scope the plan named, with the criterion mapping above as the check. Pass two
  checks code quality: correctness, edge cases, security, duplication, dead
  code, the rubric of [010](010-recommendation-and-decision.md) §3. A pass-one
  finding returns the change before pass two spends effort on code the contract
  may change. Pass-two findings obey the severity rule of §3 — blocking returns
  the change, nits are batched or deferred — and neither pass reopens the
  approved plan. Both passes sit inside the round cap of §3.
- **A re-review after a fix runs both passes on the changed parts.** A
  spec-only repair does not skip a quality pass that never ran; the incremental
  re-review above bounds the scope, not the set of passes.
- **A structural change adds an architecture and readiness pass.** A new module,
  service, endpoint, table or cross-cutting rule gets a third pass that applies
  the same rubric at structural depth — where the code lives and its boundaries
  ([056](056-architecture-integrity.md)), failure behaviour at the component
  boundary, observability, load and maintenance — plus the readiness questions
  of [090](090-production-readiness-audit.md) §1. The 090 feature mode still
  applies to any change touching an audited area; this pass is the extra check
  for structure.

### 5. Measure review, feed the estimate

- Record per change: review start and end, rounds, findings by severity, fix
  time, reopened defects, and the reviewer.
- The weekly review ([014](014-logging-and-weekly-review.md) §4) reports review
  load alongside value ([022](022-measuring-real-benefit.md)); planner estimates
  are corrected from these actuals instead of optimism.
- A rising review load with flat output is a signal to change decomposition,
  model choice or the approach — not to add reviewers or extend the loop.

### 6. What must not happen

- Rubber-stamping a large diff because the queue is long; volume is an argument
  for splitting, not for approving faster.
- "LGTM" without a criterion-to-evidence mapping.
- Review as the only verification: the worker's tests must already exist and
  pass before review.
- A nit reopening a verified change, or a reviewer rewriting the code instead of
  returning a finding (role violation, [023](023-error-compounding.md) §4).
- An unbounded fix loop or a silent retry of the same failed approach
  ([001](001-evidence-and-stopping.md) §3, [020](020-cost-control.md) §4).

### 7. Boundary

v1: size budget, evidence packet, automated gates before human review, severity
classes, the two-round limit, the two-pass review (spec then code quality), the
conditional architecture/readiness pass, incremental re-review, and review-time
logging. No learned reviewer, no automatic code-review model as the only gate,
and no enterprise review-queue integration.

## Rationale

- Human attention is the scarce resource; the review cost grows faster than the
  diff, so the unit of review is the main lever.
- Automation is cheaper and more consistent per check; a human should spend
  judgment where automation cannot, not repeat what a test already proved.
- A bounded loop with severity classes forces the right conclusion when a change
  keeps failing: the approach is wrong, not the reviewer's patience.
- Measuring review and fix time closes the feedback loop that currently lets
  planning estimates stay optimistic while the human silently pays the
  difference.
