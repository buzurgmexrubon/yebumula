# Problem 043 — Plans without duration estimates, and estimates that never improve

Status: accepted
Date: 2026-12-11

## Problem

A plan says what will be done and what it may cost in tokens, but not how long
it will take. The user cannot decide whether to start now, defer, or split the
work, and a commitment has no basis. When estimates are given at all, they are a
single confident number that is never compared with what actually happened — so
the next estimate is exactly as wrong as the first.

[001](001-evidence-and-stopping.md) puts time in the task budget,
[015](015-plan-approval.md) requires a plan before execution,
[020](020-cost-control.md) measures spend, [022](022-measuring-real-benefit.md)
measures human active time, and [014](014-logging-and-weekly-review.md) reviews
outcomes weekly. What is missing is the **estimate itself**, the split between
agent time and human time, a range instead of a point, and the calibration loop
that makes later estimates better.

## Solution

### 1. The plan carries an estimate

Every plan (tier 2 and above) shows, per task and in total:

- a **range** — optimistic, likely, pessimistic (or P50/P80), never a single
  number. With little history, the range is wide and labelled low-confidence;
- **agent wall-clock** and **human active time** separately: review, approvals
  and fixes are the user's time, not the agent's
  ([022](022-measuring-real-benefit.md) §1);
- **calendar time** when dependencies, quota windows
  ([026](026-quota-windows.md)) or review slots can make elapsed time longer
  than the sum of work;
- the assumptions the estimate depends on and the confidence level, with the
  number of comparable completed tasks behind it.

A tier 0-1 task gets a one-line estimate or none; the ceremony is proportional
([028](028-acceptance-criteria.md) §5).

### 2. The basis is history, not intuition

- Estimates are derived from actual durations of comparable tasks in the
  ledger, grouped by task class ([022](022-measuring-real-benefit.md) §4;
  taxonomy and assignment: [070](070-tool-selection.md) §2).
- **One representation and one formula.** Use P50/P80 percentiles throughout;
  three-point ranges are converted to the same percentiles. The class base is
  the historical P50/P80 for the task class; complexity factors scale that base
  once (a multiplicative factor per factor, recorded with the estimate); the
  weekly calibration multiplier scales the class base only, not the
  complexity-adjusted figure. A plan total aggregates task variances — the
  root-sum-of-squares of standard deviations (or a log-normal approximation),
  never a linear sum of P80 values, so a multi-task upper bound does not explode.
- Complexity factors adjust the base: files touched, risk class, unfamiliar
  code, number of dependencies, verification depth
  ([025](025-review-burden.md)).
- No history: use a wide range and say so; do not present a guess as a
  measurement ([024](024-epistemic-status.md)).
- The estimate references the data it used (class, N, date range), so it can be
  checked and corrected.

### 3. Close the loop every week

- At task completion, record actual agent wall-clock, human active time, review
  and fix time, and elapsed calendar time.
- The weekly review compares estimate with actual per task class: error, bias
  (over/under), and variance. A calibration multiplier for the next estimates is
  updated only with a minimum sample size per class (configurable, default
  N ≥ 5) or by exponential smoothing over weeks, so one outlier week does not
  skew future estimates; below the minimum, the multiplier stays unchanged and
  the class is marked low-confidence.
- Estimates improve only through this loop; a missing actual is a data gap that
  is reported, not filled by memory.
- The trend is shown over weeks; a class whose estimates stay wrong is either
  mis-decomposed or mis-classified, and the cause is investigated
  ([011](011-learning-from-failures.md)).

### 4. Commitment uses the upper bound

- A commitment or deadline uses the pessimistic/P80 bound, not the likely
  value; internal planning may use the likely value.
- **P80 is a commitment target, not a hard circuit breaker.** Automated
  stop/re-plan triggers fire at P95 or 1.5 × P80 (configurable); P80 crossing
  raises a scheduling alert and review, not an automatic stop, so a healthy
  overrun on one task in five does not become an interrupt. For low-confidence
  or zero-history tasks the fallback budget is the wide range's P80 with an
  explicit early checkpoint review.
- The task budget uses the upper bound
  ([001](001-evidence-and-stopping.md) §6); if actual time exceeds the
  hard-stop threshold, the stop/re-plan rules apply; the estimate is not
  silently stretched ([020](020-cost-control.md) §5).

### 5. Re-estimate when the world changes

- At a checkpoint, a scope change, a blocked task or a new dependency, the
  estimate is revised and the delta plus the reason are logged
  ([038](038-work-in-progress.md) §2).
- The report shows both the original and the current estimate; a silent revision
  hides the learning.

### 6. Anti-patterns

- A single number presented as certainty.
- Padding hidden inside the estimate instead of stated explicitly.
- Using the estimate as performance pressure; a wrong estimate is data, not a
  fault ([022](022-measuring-real-benefit.md) §2).
- Skipping verification to "fit the estimate".
- Comparing durations across unrelated task classes, or using wall-clock as if
  it were human effort.

### 7. Boundary

v1: range estimates from historical actuals, the split between agent and human
time, the weekly calibration and the re-estimate log. No learned estimator in
the first version; a model is added only if the rule-based calibration is shown
to fail.

## Rationale

- A plan without duration cannot be scheduled, deferred or committed to; the
  user is asked to approve an unknown.
- Separating agent time from human time matters because the scarce resource is
  the person, and an hour of unattended runtime is not the same as an hour of
  review.
- A range plus confidence is honest; a single number invites false precision and
  later blame.
- The weekly loop is what turns estimates into a calibrated instrument instead
  of a recurring guess; the more plans completed, the narrower and more accurate
  the range becomes.
- Using the upper bound for commitments keeps promises and budgets aligned with
  the uncertainty the range already expresses.
