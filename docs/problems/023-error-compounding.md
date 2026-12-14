# Problem 023 — Error compounding and multi-agent failure modes

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — role violations also blocked by the capability envelope (§4, with [060](060-capability-envelope.md) §8); a subagent task contract carries the rules a fresh context lacks, and a workaround follows [056](056-architecture-integrity.md) §2 (§3)

## Problem

Per-step accuracy multiplies. A step that is right 95% of the time, repeated 20
times without an independent check, leaves about 36% chance that the whole chain
is right (0.95²⁰). Long tasks fail not at one dramatic point but through the
product of small unnoticed errors.

yebumula already splits work into verifiable leaves
([004](004-small-steps.md)), separates roles ([006](006-agent-organization.md)),
isolates workers ([008](008-isolation-supervision.md)), and lets only the kernel
accept "done" ([001](001-evidence-and-stopping.md),
[002](002-proof-of-work.md)). The 2025 study *Why Do Multi-Agent LLM Systems
Fail?* names the remaining openings: role violation, corrupted information passed
between agents, premature completion, and insufficient verification. Three gaps
follow:

1. **Verification strength and independence are undefined.** A verifier that
   reads the worker's report and trusts it does not change the product; it only
   adds cost.
2. **Handoffs are free text.** When one agent summarizes for another, facts are
   lost or altered — the telephone game — and downstream steps build on the
   summary.
3. **Roles are instructions, not capabilities.** A prompt-level role boundary is
   advisory; the model can act outside it and rationalize the action. Local checks
   can all pass while the composition fails.

## Solution

### 1. Treat correctness as a product, not a hope

- The chain's success is `(1 − e)^N` when steps are unchecked. Splitting work
  ([004](004-small-steps.md)) localizes a failure but does not lower the
  exponent by itself.
- The only way to change the product is an independent check at each boundary,
  so an error is caught before it becomes the input of the next step.
- The plan declares where checks sit. A plan with more than a configured number
  of steps and no checkpoints is rejected by the verifier
  ([015](015-plan-approval.md)), not approved with a note.
- Errors are not independent in practice: one wrong assumption can make many
  steps fail together. This is why boundary checks alone are insufficient and
  milestone integration checks (§2) are mandatory.

### 2. Checks at boundaries, proportional to risk

- Every leaf ends with its success criteria checked externally — a test, exit
  code, diff or measurement — and the result is recorded with the identity of
  the checker. The worker's own statement is not a check
  ([001](001-evidence-and-stopping.md) §4).
- Cheap deterministic checks run always. High-risk leaves — irreversible
  effects, security, data, public state — get an independent verifier with fresh
  context (§5).
- Every merge or milestone runs an integration check before the parent is
  accepted: end-to-end test, build, contract check, migration on a copy. Local
  greens are not proof of composition.
- **Every leaf gets its required external check and criterion-to-evidence
  mapping**; what may be sampled is only the *additional* independent-verifier
  pass on low-risk repetitive leaves, with the sampling rule and rate declared
  in the plan before execution. A sampled (unverified-by-verifier) leaf is
  recorded as `sampled`, never as individually verified; irreversible changes
  are never sampled.

### 3. Structured handoff: artifacts, not summaries

- The kernel validates a handoff record with fixed fields: task id, goal, success
  criteria, inputs by path and hash, produced artifacts by path and hash with
  their artifact id/revision, the consumer's contract version, epistemic status
  ([024](024-epistemic-status.md)), verification dependencies
  ([002](002-proof-of-work.md) §3), evidence links, open questions, next step,
  role and capabilities. The input and artifact manifests are the same fields as
  the evidence envelope ([002](002-proof-of-work.md) §3). Artifact content from
  another agent is untrusted data, framed as data only; prose beside it is
  non-contractual ([062](062-artifact-contracts.md) §1).
- Free-text notes are allowed but never authoritative. The receiver reads the
  referenced artifacts, not a retelling of them.
- The receiver verifies hashes and preconditions before starting; a mismatch is a
  structured failure ([008](008-isolation-supervision.md) §5) that stops the
  branch. It never continues on a corrupted input.
- Handoffs are logged ([014](014-logging-and-weekly-review.md)); a handoff that
  drops a required field is rejected at the tool boundary.
- **A fresh-context agent inherits no session rules.** A subagent or verifier
  starts without the session-start memory
  ([019](019-cross-session-memory.md) §5), so its task contract carries the rules
  it must follow: the solution-quality rubric
  ([010](010-recommendation-and-decision.md) §3), the report shape
  ([003](003-progress-board.md) §5), not its question protocol — only the
  planner asks (§4) — and the Protected Path
  ([013](013-permissions-and-approvals.md) §1). The field is part
  of the contract ([006](006-agent-organization.md) §2); the supervisor rejects
  a spawn whose contract omits it as a structured failure
  ([008](008-isolation-supervision.md) §5).
- **A workaround is bounded, not merely labelled.** An agent that proposes one
  follows the bounded-workaround rule ([056](056-architecture-integrity.md) §2:
  temporary label, removal task, owner, expiry) and states what it breaks or
  postpones and the proper solution beside it. A workaround missing any
  condition is a rejection at the verifier, never a pass with a note.

### 4. Roles are kernel-issued capabilities

- Each role receives a capability set, not a paragraph:

  | Role | May | May not |
  | --- | --- | --- |
  | planner | read, plan, propose, ask | effectful execution, self-approve |
  | worker | read/write in workspace, run tests/builds | approve, verify own work, change role |
  | verifier | read artifacts and logs, run checks, issue verdict | edit code or artifacts |
  | researcher | read, network within policy | write outside its scratch area |

- A role change is a new assignment from the supervisor, never a self-declaration
  by the agent. A subagent inherits at most its parent's capabilities
  ([013](013-permissions-and-approvals.md) §7).
- Violations are blocked at the tool boundary, and by the capability envelope
  where a shell runner or child process is involved
  ([060](060-capability-envelope.md) §8), and fail closed; they are recorded as
  a role failure ([011](011-learning-from-failures.md)).

### 5. Verification independence

- The verifier gets a fresh context and only: the task contract, success
  criteria, artifacts by hash, the relevant log slice, and the check commands. It
  does not receive the worker's narrative or reasoning — otherwise it anchors on
  the story instead of the evidence.
- A different model is allowed and is preferred for high-risk work
  ([006](006-agent-organization.md) §4); the verdict carries the verifier's
  identity.
- The verifier maps each success criterion to a specific evidence item. A
  criterion with no mapped evidence is a rejection, not a partial pass.
  ([015](015-plan-approval.md)) The verdict carries the envelope id of the
  evidence it accepted ([002](002-proof-of-work.md) §3); a verdict whose
  envelope is not applicable is not a pass ([050](050-stop-conditions.md) §2).
- The verifier cannot fix what it finds. A defect returns as a structured failure,
  and the worker's next attempt must change a layer
  ([001](001-evidence-and-stopping.md) §3).

### 6. Premature completion is a state the model cannot set

- "Done" is a kernel state transition: all children accepted, every parent
  criterion mapped to evidence, integration check passed
  ([002](002-proof-of-work.md)).
- A worker that stops without evidence is reported as blocked or failed by the
  supervisor ([008](008-isolation-supervision.md)), never as complete. The
  board's Verify column holds the claim until verification passes.
- Budget and no-progress stops ([001](001-evidence-and-stopping.md) §5,
  [020](020-cost-control.md) §5) remove "declare done to escape" as an option:
  stopping early is already allowed and honestly reported, so there is nothing to
  gain by lying about it.

### 7. Failure taxonomy, mapped to mechanisms

| Failure mode (2025 study) | Mechanism here |
| --- | --- |
| role violation | capability sets, kernel deny (§4) |
| information corruption between agents | structured handoff, hashes, precondition checks (§3) |
| premature completion | kernel-owned done, no-evidence stop (§6) |
| verification gap | boundary checks, independent verifier, milestone integration (§2, §5) |
| context loss / drift | fresh context per task, checkpoint and memory ([012](012-context-budget-and-clearing.md), [019](019-cross-session-memory.md)) |

### 8. Boundary

v1: capability tokens, a validated handoff schema, verifier independence rules,
milestone integration checks and kernel-owned completion. No learned error
predictor, no probabilistic correctness score shown to the user, and no automatic
model choice beyond the configured risk mapping.

## Evidence (external study, 2025)

*Why Do Multi-Agent LLM Systems Fail?* (2025) analyzes failures of multi-agent
systems across several frameworks and derives a taxonomy spanning specification,
inter-agent misalignment, and task verification and termination. It is a
qualitative, case-study taxonomy, not a benchmark of this design, and its
systems differ from yebumula. The arithmetic above (`0.95²⁰ ≈ 36%`) is an
illustration of the product rule under an independence assumption, not a measured
error rate of this system; real errors are correlated, which is why the design
adds milestone integration checks rather than relying only on per-step checks.

## Rationale

- A product decays with every unchecked step; independent checks at boundaries
  are the only factor that can be pushed close to one.
- Summaries lose facts; artifacts with hashes preserve them. Making the artifact
  authoritative turns a communication problem into a verifiable one.
- A role stated in a prompt is advice; a capability enforced at the tool boundary
  is a boundary. The model can rationalize text, but it cannot call a tool it was
  not issued.
- Premature completion is rational for an agent under budget pressure unless
  honest stopping is safe and lying gains nothing; kernel-owned done plus
  no-evidence stop creates that incentive structure.
- Correlated errors mean per-step verification can pass every local check and
  still compose into a broken whole; the milestone end-to-end check is the
  cheapest place to catch a shared wrong assumption.
