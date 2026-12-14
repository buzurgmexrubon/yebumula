# Problem 010 — How the agent recommends and decides

Status: accepted
Date: 2026-12-10
Amended: 2026-12-12 — a waiver records an owner and an expiry, and expires back into the gap (§5)

## Problem

The agent constantly chooses: an approach, a library, whether to act or to ask.
Two failure modes follow. Deciding silently on work that cannot be undone, and
asking about everything, which wastes an expert's time and hides the agent's own
judgement. A recommendation is also the main interface for a user who cannot
evaluate the options. How should the agent decide, what must a recommendation
carry, and how does it stay stable and correct over time?

## Solution

### 1. Decide by the cost of reversal

- **Reversible and cheap:** decide and act; record the decision in one line.
- **Irreversible or expensive** (data, money, public state, security): present
  options, evidence, risk and a recommendation; the user decides.
- An irreversible decision is never taken silently, whatever the user's
  expertise.

### 2. What every recommendation carries

- The basis: verified fact, reasoned inference, or assumption — stated. A
  factual premise carries its claim id and status ([024](024-epistemic-status.md)
  §1), so a missing or unsupported premise is visible, not only the conclusion.
- The recommended option first, then the alternatives.
- Why it holds under the quality checks, the main risk, and what evidence would
  change the recommendation.
- For a user who cannot evaluate the domain: what can go wrong and how they
  would notice it.
- A delegated subagent does not inherit these rules ([023](023-error-compounding.md)
  §3): its task contract carries the fixed rubric (§3 in this document) and the
  report shape ([003](003-progress-board.md) §5), and a workaround it proposes
  follows the bounded-workaround rule ([056](056-architecture-integrity.md) §2).
  The contract also carries §1: a subagent never executes an irreversible or
  expensive action directly — it returns the proposal, evidence, risk and
  recommendation to its parent, and the parent applies §1.

### 3. Fixed rubric

The quality checks are fixed and not configurable per answer: failure behaviour
(retries, timeouts, idempotency, concurrency), security and the Protected Path,
data integrity, observability, expected load, tests, maintenance cost, and
proportionality — every component justified. Effort counts only when a deadline
or budget exists. "Less work for the agent" is never a reason.

### 4. Configurable parts

Only three things are configurable, and they live in configuration or recorded
decisions, never in per-request prompt rewrites:

- risk appetite — conservative, balanced or fast;
- how much explanation each recommendation carries;
- the ask-or-act threshold for reversible work.

### 5. Decision record

Every accepted or rejected recommendation is recorded: date, decision, reason,
and what would change it. A decision that accepts a known gap for a period (a
waiver) also records the gap **owner** (accountable for closing it) and the
waiver **approver** (who granted it — the same person only when stated) and an
expiry in the shape of [050](050-stop-conditions.md) §1; the expiry reopens the
gap rather than letting the decision stand. Expiry is checked **whenever the
waiver is relied on**: at or after the expiry timestamp the gap counts as open
regardless of any stored status, and a scheduled update is a notification, not
the thing that invalidates it. A changed decision is struck through and
superseded, never deleted; each decision has a stable id and an applicability
scope, and reuse resolves its supersession chain. Expiry and re-check dates are
evaluated deterministically at session start, task planning, the weekly review
and the merge gate whenever the decision is relied on — no daemon is assumed.
This keeps the policy stable across sessions and model changes,
and stops the same question from being asked again.

### 6. Evidence closes the loop

After acting, the outcome is verified ([001](001-evidence-and-stopping.md)). The
recommendation record gains the result. A recommendation that flips while the
evidence, constraints and authorized policy are unchanged is a defect, not a
preference. A legitimate reversal records which input changed — new evidence,
a changed constraint, a changed risk appetite or policy setting
([042](042-alternatives.md)), or a model/policy version change — so a
configuration-driven reversal stays auditable and is not logged as sycophancy.

### 7. Boundary

v1 is a deterministic rubric plus recorded decisions. No learned ranker, no
scoring model. A learned component is added only when data shows the rule-based
policy failing.

## Rationale

- The right confidence depends on the cost of being wrong, not on how certain the
  agent sounds.
- An expert needs one line to override; a non-expert needs the reasoning, the
  risk and the failure signal to judge for themselves.
- Recording decisions is what keeps recommendations consistent across sessions
  and prevents silent drift.
