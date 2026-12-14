# Problem 037 — Multi-agent coordination: more agents do not mean fewer problems

Status: accepted
Date: 2026-12-11
Amended: 2026-12-14 — no external agent transport in v1; a future external peer is authenticated, integrity- and replay-protected third-party code (§2, §7)

## Problem

A 2025 study of five popular multi-agent frameworks — more than 150 tasks and
six expert annotators — identified 14 distinct failure modes in three
categories: specification and system-design errors, inter-agent misalignment,
and task verification and termination problems. Multi-agent systems add risks
that a single agent does not have: cascading unreliability when one agent's
instability spreads, miscoordination between incompatible strategies, open
conflict, and even collusion. The conclusion matters: multi-agent systems do
not merely sum one agent's errors — they amplify them and turn them into new
shapes.

yebumula already covers parts of this: [023](023-error-compounding.md) maps the
failure modes to mechanisms, [005](005-parallel-correctness.md) limits
parallelism to independent DAG nodes, [006](006-agent-organization.md) caps the
hierarchy at two levels, [008](008-isolation-supervision.md) isolates workers,
and [024](024-epistemic-status.md) prevents unverified output from becoming
fact. What is missing is four things: a rule for **whether** multi-agent is
justified at all, an explicit **arbitration** path for conflicting agents, a
**circuit breaker** for cascading failure, and a **collusion** defense.

## Solution

### 1. Multi-agent only with a measured reason

- The default is one agent. Adding an agent requires one of:
  - independent parallel work whose subtrees do not share state
    ([005](005-parallel-correctness.md));
  - mandatory independence — the verifier must be a different actor
    ([023](023-error-compounding.md) §5);
  - specialisation with a measured benefit over the single-agent baseline
    ([022](022-measuring-real-benefit.md) §4).
- The plan states the reason, the expected benefit, the coordination cost and
  the risk. "More agents" is not a design; a measured comparison is.
- **Mandatory independence overrides the measured-benefit fallback.** A
  mandatory verifier/red-team requirement ([023](023-error-compounding.md) §5,
  [044](044-provider-diversity.md) §1) is not a discretionary agent; the
  measured-benefit rule applies only to discretionary agents and checks, and
  changing a mandatory requirement is a policy revision, never a runtime
  fallback.
- The hierarchy is capped at planner plus workers ([006](006-agent-organization.md)
  §5, [008](008-isolation-supervision.md) §6), and the number of concurrent
  agents is bounded by the task DAG and the quota
  ([026](026-quota-windows.md) §6).

### 2. One contract, no negotiated scope

- All agents work from the same goal contract and task tree
  ([001](001-evidence-and-stopping.md) §1, [004](004-small-steps.md) §1). Each
  agent's scope, inputs, outputs and acceptance checks are fixed by its task
  node, not agreed ad hoc between agents.
- Agents do not negotiate scope or trade requirements. A conflict is a
  structured event: it names the two claims, their evidence and the contract
  clause they violate.
- Arbitration is by the kernel/planner against the goal contract and external
  evidence — not a majority vote and not a stronger model's opinion
  ([001](001-evidence-and-stopping.md) §4). A vote among agents sharing one
  model is agreement, not evidence ([024](024-epistemic-status.md) §2).
- **No external agent transport in v1.** There is no remote agent-to-agent
  channel and no peer messaging ([051](051-coordination-overhead.md) §1,
  [062](062-artifact-contracts.md) §3); the kernel is the only router. Any
  external agent or remote peer added later is untrusted third-party code
  under [077](077-extensions.md), reaches the kernel only through a
  broker-attested identity, and its messages require integrity protection,
  replay protection and a per-message grant check; introducing one is a new
  problem document, not a configuration flag.

### 3. Cascade containment

- Each agent runs isolated with its own context, budget and workspace
  ([008](008-isolation-supervision.md) §1); there is no shared mutable state,
  only artifacts by hash.
- A **circuit breaker** stops a branch when: its error rate crosses a threshold,
  K attempts produce no new evidence, or its unverified output fans out beyond
  the configured limit ([001](001-evidence-and-stopping.md) §5,
  [020](020-cost-control.md) §5, [024](024-epistemic-status.md) §4).
- An unstable agent is quarantined: it is not restarted into the same role
  without a changed hypothesis, and its siblings continue unless they share the
  inconsistent resource ([008](008-isolation-supervision.md) §4).
- Downstream nodes consume only outputs whose epistemic status allows it; a
  parent is accepted only from verified children
  ([004](004-small-steps.md) §3, [024](024-epistemic-status.md) §3).

### 4. Separation of duties: no self-approval, no collusion

- An agent cannot approve its own work, and two agents cannot approve each
  other in a cycle. Approval requires an independent actor and, for high-risk
  changes, a human ([033](033-merge-gate.md) §1-2).
- Agreement is not evidence: repeated identical outputs are one claim with
  several authors ([024](024-epistemic-status.md) §2).
- A verifier is independent in context and cannot be the worker
  ([023](023-error-compounding.md) §5). Its approval rests on external,
  executable evidence — the approved checks and criterion-to-evidence mapping of
  [028](028-acceptance-criteria.md), not on its own judgment alone. A
  same-model verifier is a weaker check ([044](044-provider-diversity.md) §3)
  and is not sufficient for high-risk work, where a different model or prompt
  family is required. A pair of agents that consistently approve each other's
  work without evidence is a collusion signal.
- Collusion and approval anomalies are logged and reviewed from the audit trail
  ([031](031-audit-trail.md)): cyclic approvals, verifier bypass, coordinated
  scope changes, or a sudden drop in independent checks.

### 5. Coordination is measured

- Per period: coordination overhead (messages and tokens spent on handoffs),
  duplicated work, conflict rate, cascade incidents, unverified fan-out, and
  multi-agent versus single-agent outcomes for comparable tasks
  ([022](022-measuring-real-benefit.md) §4, [014](014-logging-and-weekly-review.md)
  §4).
- If multi-agent shows no measured benefit over the single-agent baseline for a
  task class ([070](070-tool-selection.md) §2), that class runs with one
  agent. The comparison is the reason the
  rule in §1 exists.

### 6. Failure taxonomy mapped to mechanisms

| Category (2025 study) | Failure examples | Mechanism here |
| --- | --- | --- |
| specification / design | wrong decomposition, missing acceptance, role overlap | goal contract, task tree, acceptance criteria ([028](028-acceptance-criteria.md)), capability sets ([023](023-error-compounding.md) §4) |
| inter-agent misalignment | corrupted handoff, conflicting strategies, silent divergence | structured handoff ([023](023-error-compounding.md) §3), epistemic status ([024](024-epistemic-status.md)), arbitration (§2) |
| verification / termination | premature done, missed check, endless loop | independent verifier, kernel-owned done, circuit breaker (§3), stop rules ([001](001-evidence-and-stopping.md) §5) |

### 7. Boundary

v1: single/two-level agents, a measured justification for each added agent,
contract-based arbitration, the circuit breaker, separation of duties and
coordination metrics. No learned coordination policy, no agent marketplace or
free negotiation, no hierarchy deeper than two levels, and no external agent
transport or peer authentication (any future one is a new problem document).

## Rationale

- The study's core finding is that multi-agent systems amplify and transform
  errors; the only defensible default is therefore one agent, with additions
  justified by measurement.
- Negotiation between agents is a drift mechanism: scope agreed pairwise can
  contradict the goal. Arbitration against a fixed contract is stable and
  auditable.
- Cascading failure is contained by isolation and a breaker, not by asking the
  agents to be careful.
- Collusion is prevented structurally by separation of duties; detecting it
  afterwards is a fallback, not the control.
- Measuring coordination cost against outcome is what stops "more agents" from
  becoming a default that looks productive while producing less.
