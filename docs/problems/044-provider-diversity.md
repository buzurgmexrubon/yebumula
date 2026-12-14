# Problem 044 — One provider for everything: shared blind spots and independent review

Status: accepted
Date: 2026-12-11

## Problem

Using a single provider for every role is a real dependency, not a neutral
convenience. Models from one family share training data, alignment choices and
failure patterns: they repeat the same mistake, share the same blind spot, and
when the same model reviews its own work it tends to confirm it. A second
provider can catch what the first one systematically misses — "use a cheap model
for routine work, a different family for review and tests" is a sound instinct.

But diversity is not automatically better. Each provider adds cost, quality
variance, data-egress questions and another credential to protect. "Use more
providers" is as wrong as "one provider for everything". The policy must say
when diversity buys independence, which role gets which provider, what makes a
review genuinely independent, and what may be sent where.

[006](006-agent-organization.md) already chooses models by risk and requires an
independent verifier; [023](023-error-compounding.md) §5 defines verifier
independence by fresh context; [037](037-multi-agent-coordination.md) limits
multi-agent to measured reasons; and [020](020-cost-control.md) §6 explicitly
left routing out of scope. This document is that missing routing policy.

## Solution

### 1. Diversity where it buys independence

- Cross-provider is required for **independent verification** of high-risk or
  ambiguous work: the verifier, the test author and the red-team pass use a
  different provider family from the implementer.
- Routine, reversible execution runs on one provider; a second provider there
  adds cost and variance without an independence benefit.
- Diversity is measured, not assumed: compare outcomes per task class against a
  single-provider baseline ([022](022-measuring-real-benefit.md) §4; task
  class: [070](070-tool-selection.md) §2). If the
  second provider shows no quality gain for a class, it is not used there.
- The default is a small number of families, not one provider per role.

### 2. Role map

| Role | Choice |
| --- | --- |
| planner | the strongest model that fits the task risk and budget |
| implementer | cost-efficient model that meets the quality bar for the class |
| verifier / test author | a different provider family from the implementer **and** planner for high-risk work, fresh context; test author and code verifier run in separate contexts |
| researcher | web-capable model with source rigor |
| red-team / adversarial check | a third family where available, or the verifier with an adversarial brief — labelled non-independent from the verifier pass and weaker |

The map is configuration, not code: the user can override a role for a task, and
the override is recorded as a decision
([010](010-recommendation-and-decision.md) §4). A role never chooses its own
model. The role map and the tier routing of [070](070-tool-selection.md) §2 are
one policy: the tier sets the process floor and default model cost class, the
role map sets provider diversity, and a mandatory independence requirement
overrides the cost default ([037](037-multi-agent-coordination.md) §1).

### 3. What makes a review independent

- Different provider family **and** fresh context **and** artifacts only — no
  worker narrative, no shared conversation
  ([023](023-error-compounding.md) §5).
- A different temperature, a different prompt prefix or a "be critical"
  instruction is not independence; it is the same model with a costume.
- A same-provider verifier is still better than self-review, but it is labelled
  as a weaker check and is never sufficient for high-risk work. Red-team checking
  the implementer is distinct from red-team checking the verifier; a verifier
  with an adversarial brief is not independent of the verifier/test-author pass
  and its output is marked non-independent.
- Disagreement is resolved by evidence — tests, specs, primary sources, an
  experiment — not by "the stronger model said so"
  ([024](024-epistemic-status.md) §2). A majority of models is not evidence
  either.

### 4. Data, privacy and egress

- A provider allowlist is defined by data class: public code, internal code,
  confidential code, secrets. Secrets never leave; confidential code requires an
  explicit approval per provider, with its retention and training terms checked
  ([027](027-mcp-trust.md) uses the same approval pattern for tools).
- Every cross-provider call is an egress event and is logged
  ([031](031-audit-trail.md)); the report says which provider saw which data.
- No silent fallback to a provider that was not approved for the data class.
- **Per-provider credentials** are separately scoped, stored and rotated (a
  credential per provider, least privilege, short-lived); the broker's
  per-provider scope is defined in [009](009-local-storage.md) §3 and
  [036](036-agent-as-attack-surface.md) §2, so one provider's key never opens
  another.

### 5. Cost, versions and failure

- Each role has a budget and quota share
  ([020](020-cost-control.md), [026](026-quota-windows.md)); a provider is
  chosen within it.
- Model and provider versions are pinned and recorded
  ([034](034-update-policy.md)); an upgrade is a change with its own review.
- A provider outage: defer or stop, or use a configured and approved fallback
  ([020](020-cost-control.md) §6) only when every eligibility condition holds:
  quota available, user-approved provider change, data class allowed, offline
  mode respected, model qualified for the class, and mandatory independence
  satisfied ([026](026-quota-windows.md) §5, [082](082-local-models.md) §3); if
  any fails, stop and ask. Silent switching changes cost, quality and privacy,
  and hides the cause of a failure.
- The audit record carries the model identity for every author and verifier,
  so a decision can be attributed to a version, not to "the AI".

### 6. Failure behaviour

- The cross-provider verifier is unavailable: for high-risk or ambiguous work
  where cross-provider verification is required, halt or defer execution unless
  a human explicitly approves the weaker same-provider check; for other work,
  use the same-provider verifier labelled weaker, or stop. Never claim an
  independent pass.
- Providers disagree on a critical fact: escalate with the evidence from both;
  do not average or vote.
- A provider is not approved for the data class: the call is denied, not
  downgraded to a "summary".
- A role map is missing or ambiguous: use the safe default (single provider for
  execution, same-provider verifier labelled weaker) and report the gap.

### 7. Boundary

v1: a configured role map, a cross-provider verifier for high-risk work, the
data-class allowlist, pinned versions, budgets and audited model identity. No
learned router and no automatic provider switching; routing changes are
decisions, not runtime guesses.

## Rationale

- A shared model family shares its blind spots; a verifier from the same family
  is a second opinion from the same brain.
- Independence has three parts — family, context and artifact-only input — and
  any one missing turns the check into a formality.
- Diversity has a cost: without a measured quality gain it is just more spend,
  more variance and more data leaving the machine.
- Decisions resolved by evidence keep the second provider from becoming an
  authority; it is a checker, not an oracle.
- Attribution to a pinned model version is what makes a quality regression
  diagnosable after a provider update.
