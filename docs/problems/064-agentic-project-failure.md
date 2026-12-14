# Problem 064 — Agentic projects fail in bulk: value, risk, cost and agent-washing

Status: accepted
Date: 2026-12-11

## Problem

Gartner forecasts that more than 40% of agentic AI projects will be canceled by
the end of 2027. The stated reasons are consistent: costs run far above the
expectation, no clear business value appears, and risk control is insufficient.
A fourth problem sits underneath all three: much of what is sold as an "agent"
is a chatbot or a fixed workflow with an agent label — agent-washing.

yebumula already governs the task: evidence and stopping
([001](001-evidence-and-stopping.md)), plan approval
([015](015-plan-approval.md)), benefit as a vector
([022](022-measuring-real-benefit.md)), outcome metrics
([054](054-outcome-metrics.md)), cost control
([020](020-cost-control.md), [059](059-cost-runaway.md)), approvals and
destructive-action gates ([013](013-permissions-and-approvals.md),
[057](057-decision-authority.md), [058](058-destructive-shortcuts.md)) and the
capability envelope ([060](060-capability-envelope.md)). What is missing is the
**project** as a governed unit: a value contract written before the work starts,
a risk gate before production, cost measured per accepted outcome, pre-agreed
cancellation criteria and an honest capability label. Without these, a project
can pass every task check and still be one of the canceled 40%.

## Solution

### 1. A capability test, not a label

- An **agent** plans (decomposes a goal), invokes tools with effects, observes
  the results, adapts when the result differs from the expectation, verifies its
  own output against evidence, and runs under an explicit grant
  ([046](046-agent-limits.md), [060](060-capability-envelope.md)).
- A fixed input-to-output flow, a template or FAQ chat, or a pipeline with no
  observation-and-adaptation step is a **workflow** or a **chatbot**. Neither is
  bad; mislabeling it is.
- The label is part of the product: manifest, UI and documentation show the
  capability class and autonomy level. A label the capability test does not
  support is a defect, not marketing ([024](024-epistemic-status.md)).
- The test is behavioral and observable; it is not a self-assessment and not a
  checklist of features.

### 2. A value contract before the work starts

- Every project declares, before it begins: the business outcome (not an
  activity), the baseline it will be compared against, the metric, the horizon,
  the owner, the cost ceiling and the cancellation criteria.
- A value contract without cancellation criteria is incomplete.
- No baseline means no benefit claim: the project runs as a **pilot** with the
  status "unproven" ([022](022-measuring-real-benefit.md),
  [024](024-epistemic-status.md)). Even a pilot requires the minimum value
  contract — owner, cost ceiling, horizon, cancellation criteria; only the
  baseline field may be omitted.
- The contract is approved by the owner and recorded; changing it is a decision
  with a reason, not a silent edit ([010](010-recommendation-and-decision.md)).

### 3. A risk gate before production

- Production requires a go/no-go gate, enforced by the kernel, not a dashboard:
  the Protected Path, budget caps ([020](020-cost-control.md)), a kill switch,
  the audit trail ([031](031-audit-trail.md)), rollback or compensation for
  every effect class ([058](058-destructive-shortcuts.md),
  [063](063-git-and-log.md)) and the capability envelope
  ([060](060-capability-envelope.md)).
- Any missing item denies production; a pilot may proceed only with the owner's
  explicit, recorded risk acceptance.
- "Risk control is insufficient" is a gate failure found before launch, never
  only a post-mortem finding.

### 4. Cost per accepted outcome

- Report total cost per accepted outcome: model and compute spend, human
  review and approval time, evaluation cost, and integration and maintenance
  effort ([022](022-measuring-real-benefit.md),
  [054](054-outcome-metrics.md)). **Accepted outcome is defined by the value
  contract's criteria and accepted by the named owner**; the attribution links
  outcome to project and task evidence.
- **Enforced runtime budgets and async TCO are separate.** Model, compute and
  metered in-system review spend are enforced in real time by the budget
  system — the cost ceiling stops spending; integration and maintenance effort
  lies outside the runtime and is reported asynchronously as a stated TCO
  estimate with its basis, not as a real-time brake
  ([020](020-cost-control.md) §2).
- Compare against the baseline from the value contract; report measured numbers,
  never projected ones ([059](059-cost-runaway.md) §7).
- With zero accepted outcomes, report total spend and a count of zero with the
  ratio **undefined** — never zero cost and never a missing-spend gap; the
  contract criteria decide whether the project continues.

### 5. Lifecycle and cancellation

- A project moves through `proposed → pilot → production → halted | canceled`;
  the board is a projection of the log ([002](002-proof-of-work.md),
  [003](003-progress-board.md)).
- The weekly review reports value, cost and risk per project
  ([014](014-logging-and-weekly-review.md)).
- Cancellation criteria are checked at the declared horizon; meeting them halts
  the project automatically. Sunk cost is never a reason to continue
  ([059](059-cost-runaway.md) §5).
- Cancellation reasons use a taxonomy — value not met, cost overrun, risk gate
  failed, direction wrong, superseded — so the pattern is measurable.
- Cancelling on its own criteria is a successful governance outcome, not a
  failure of the tool.

### 6. Measurement

- Contracted value versus delivered value, cost per accepted outcome versus
  baseline, risk incidents per project, cancellation rate by reason, and
  relabels: products found to be workflows or chatbots sold as agents.
- A project with no value data at its horizon is reported as "unproven", not as
  a success.

### 7. Failure behaviour

- No value contract: no production; a pilot may run only with the minimum
  value contract (owner, cost ceiling, horizon, cancellation criteria), with no
  benefit claims and no baseline.
- No baseline: no benefit claim.
- A risk gate item missing: production denied.
- The capability test fails: the product is labeled workflow or chatbot.
- Cancellation criteria met: halt; an owner override is a recorded decision
  with a reason, never a silent continuation.
- Value or evaluation data unavailable: no value claim (fail closed).

### 8. Boundary

v1: the project object, the value contract, the risk gate, cost per accepted
outcome, the lifecycle board and the capability label. No portfolio optimizer,
no ROI prediction engine, no market analysis and no automatic business-case
generation.

## Rationale

- The four reported failure causes are governance failures, not model failures;
  each gets a gate before money is spent, not a report after it is lost.
- A capability test with an enforced label removes agent-washing without
  pretending workflows are worthless.
- A value contract with cancellation criteria makes stopping a planned step
  instead of a sunk-cost argument.
- Cost per accepted outcome ties spend to the only result that matters and
  reuses the measurements already defined at the task level.
