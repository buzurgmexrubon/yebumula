# Problem 076 — A model upgrade is a silent quality change: no evaluation, no pin

Status: accepted
Date: 2026-12-11
Amended: 2026-12-12 — the upgrade comparison uses the eval protocol of [022](022-measuring-real-benefit.md) §5 with the model as the varying axis (§2)

## Problem

A model upgrade is deployed as a routine change: a version number moves, the
prompts and the kernel stay the same, and nothing tests whether the agent still
does each task class as well as before. New versions improve on average and
regress on specific work — a refactor that used to pass now fails a security
check, a migration plan that was correct now skips a backfill, a summarizer that
was careful now drops constraints. The team sees the regression weeks later as a
run of odd results; the event records carry the model id, but nobody compares the
classes.

The reverse failure is a frozen agent: a pinned old model stays forever because
no one can show that a newer one is safe. [034](034-update-policy.md) treats
updates as ordinary changes with checks, changelog, staged/canary rollout and
revert to the previous pin, but it has no **model evaluation protocol**:
[054](054-outcome-metrics.md) measures outcomes after the fact,
[053](053-misalignment-taxonomy.md) gives the correction signal,
[074](074-performance.md) gives performance evidence, and
[031](031-audit-trail.md) §2 records the model version per event. What is missing
is the before/after comparison by task class that turns those records into an
adoption decision.

## Solution

### 1. A model version is a pinned dependency per task class

- Routing configuration names the model and version for each task class
  ([070](070-tool-selection.md) §2), not a
  global "latest" ([034](034-update-policy.md), [010](010-recommendation-and-decision.md)
  §4 — routing is configuration).
- Every event already carries the model id and version
  ([031](031-audit-trail.md) §2), so quality can be attributed per class; an
  unknown version is an attribution gap, never "clean"
  ([034](034-update-policy.md)).
- There is no silent auto-update and no global "always newest"; a version moves
  only through the evaluation below. The **serving/runtime revision actually
  served** (build id or digest, not a mutable alias) is recorded per call and
  verified at adoption; a route whose approved build identity or rollback
  target cannot be established is withdrawn.

### 2. Evaluate on the task class, not on an average

- Each task class has a small **eval set** built from real work: accepted tasks,
  past failures and corrections, edge cases and the checks that define done
  ([028](028-acceptance-criteria.md), [011](011-learning-from-failures.md),
  [061](061-grounding-generated-code.md) §3). It is versioned with the class.
- Old and new models run the same eval; the comparison is **per class**, never
  as one average that hides a regression in one class behind a gain in another
  ([053](053-misalignment-taxonomy.md) §3 — partition by surface and class).
  A candidate arm may pair the new model with model-specific prompt/setting
  adaptations as a single versioned bundle: the comparison is (old model + old
  config) against (new model + adapted config) on the same task-class eval,
  with both bundles recorded. The comparison and its record follow the eval
  protocol of [022](022-measuring-real-benefit.md) §5, with the model as the
  varying axis and the old and new models as its two arms.
- Metrics: acceptance pass rate, correction/pushback rate, cost per accepted
  outcome, latency, and correctness of the specific checks
  ([054](054-outcome-metrics.md), [053](053-misalignment-taxonomy.md) §2,
  [059](059-cost-runaway.md) §3, [074](074-performance.md)).

### 3. Shadow and canary before adoption

- **Shadow**: the new model runs on real tasks whose result is discarded and
  compared with the accepted result; no user sees it and no effect is taken.
  A shadow run uses read-only snapshots, replayed tool responses or isolated
  substitutes that cannot commit an effect; a task that cannot be shadowed
  faithfully is marked unavailable for shadow evaluation, never run against
  production state.
- **Canary**: a small, reversible slice of the class runs on the new model with
  the normal gates and an automatic stop on a quality signal.
- **Data egress is checked first.** Before real tasks go to the candidate,
  verify its endpoint, account, region and retention terms are approved for the
  task's data class; if not, use approved redacted or replay fixtures and
  record that limitation in the evaluation.
- Shadow requires no egress beyond what the task already uses
  ([060](060-capability-envelope.md)); a model provider is a declared dependency,
  not a silent one.
- **Canary halts on a statistical rate threshold** against the old model's
  historical baseline (for example check-failure or correction rate exceeding
  the baseline by a configured margin), not on paired per-task divergence —
  paired comparison exists in shadow/offline evals, where the old model does not
  run the live canary task. A threshold breach stops the rollout and keeps the
  pin ([034](034-update-policy.md)).

### 4. Adoption and rollback are decisions with evidence

- Adopt per class only when the eval and the shadow/canary evidence show no
  regression; a class with missing evidence keeps the old pin
  ([024](024-epistemic-status.md) — unverified). Correctness and security
  checks are **non-waivable gates**: no human may approve a regression on
  them. A regression on a non-gate metric (latency, cost) may be accepted only
  by an authorized human decision that names the regression and justifies the
  trade-off in the decision record; otherwise a human can only retain the pin.
- A quality-risking or breaking upgrade needs a human decision
  ([057](057-decision-authority.md); [034](034-update-policy.md) — major changes
  are human).
- Rollback is the previous pin for that class, recorded as a decision
  ([010](010-recommendation-and-decision.md) §5); rollback is exercised before it
  is needed.
- The evaluation result is recorded with the class, versions, eval-set version,
  metrics and the decision, so the next upgrade starts from evidence.

### 5. Failure behaviour

- Eval set missing or too small for the class: no adoption claim; the class
  stays pinned ([024](024-epistemic-status.md)).
- Eval environment differs from the task's real environment (model provider,
  tool versions, runtime): the comparison is invalid
  ([071](071-test-environment-mismatch.md) §3).
- Metrics conflict (better pass rate, worse cost or latency): the stricter
  reading wins; the trade-off is a human decision, not an average
  ([059](059-cost-runaway.md) §8).
- Provider deprecates the pinned version: a forced upgrade is handled as an
  emergency change with the same evidence, or the class stops and asks
  ([039](039-clarification-protocol.md)); no silent swap.

### 6. Boundary

v1: per-class eval sets, old-versus-new comparison, shadow/canary, per-class pin,
recorded adoption and rollback. Static per-class routing configuration (§1) is
in scope; learned/automatic routing, automatic model selection and continuous
online learning from traffic stay out of v1
([020](020-cost-control.md) §6).

## Rationale

- Model quality is class-specific; an average hides exactly the regression that
  hurts, and "newer is better" is an assumption, not evidence
  ([024](024-epistemic-status.md)).
- The event log already records the model version; a small eval set turns that
  record into a decision instead of an anecdote.
- Shadow evaluation is the cheapest honest test: real tasks, no risk, direct
  comparison with the accepted result.
- Per-class pins make rollback surgical: one class returns to the old model
  without freezing the rest.
- A recorded decision closes the loop: the next upgrade can be compared with the
  last one instead of being re-litigated.
