# Problem 059 — Cost runaway: spending without convergence

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — unattended runs include the full-permission profile and park instead of spending (§2; [102](102-full-permission.md) §5)

## Problem

An agent can spend a large amount of money and time on a task it cannot finish,
and the spend grows with every attempt, turn and parallel lane. A reported
Cursor case: one bounded Go feature consumed roughly 13 million tokens, two
independent audits found blocking defects, and errors remained. The failure is
not a slow model but **no convergence**: each attempt produces a new diff, a new
audit and new defects, so the "same error" detector never fires. Activity looks
like progress. In one user's measurement about 42% of the spent tokens were
avoidable.

At organization level the same structure is larger. Uber reportedly spent its
whole 2026 AI budget in four months; Salesforce was reported looking at a
$300 million Anthropic bill; one startup's agent bill grew sixfold in two
quarters because nobody was watching. Per-task caps do not catch this: many
small tasks and parallel agents each stay under their own limit while the
period budget disappears.

The cost model is multiplicative: **attempts × turns × parallelism**. Context
economy is secondary; the loops are the main sink. Existing controls cover
parts: [020](020-cost-control.md) measures real usage, caps four levels and
stops on the cap; [026](026-quota-windows.md) handles quota; [001](001-evidence-and-stopping.md)
and [050](050-stop-conditions.md) define evidence and stop reasons;
[053](053-misalignment-taxonomy.md) gives a retry ladder; [043](043-time-estimates.md)
produces ranges. What is missing: a definition of verified progress, a
convergence gate, period and organization budgets with a burn-rate watch, a
sunk-cost rule, and attribution of avoidable spend.

## Solution

### 1. Cost is the product of three multipliers

- Every spend event records its attempt, its turn and its parallel lane; the
  task total is the sum over lanes, and the report shows which multiplier drove
  the spend.
- Each multiplier has an owner and a cap: attempts per task, turns per attempt,
  lanes per task. Raising one is a decision, not a side effect of retrying.
- Token counts are converted to money with the versioned price table
  ([020](020-cost-control.md) §1); an unknown price is a configuration error at
  task start.

### 2. The budget hierarchy reaches the period

- `attempt ≤ task ≤ session/day ≤ project ≤ organization/period (week, month,
  quarter)`; each level has a hard cap in config. Organization accounts exist
  above projects: every spend event is charged to its project and the
  applicable organization windows, and admission requires headroom on all
  applicable accounts ([020](020-cost-control.md) §2). A task contract may lower
  a cap, never raise the one above it.
- **Burn rate** — spend per hour or day — is compared with the baseline for the
  task class ([070](070-tool-selection.md) §2). The baseline is the class
  median; with fewer than a minimum sample (default N ≥ 5) the watch uses a
  configured conservative shared baseline or absolute rate threshold, so novel
  classes are never silently unwatched. "Sustained" means over a stated window
  (default trailing 24h, evaluated per day; pause after two consecutive
  windows above the multiple). A configured multiple (default 2× baseline)
  pauses the task and raises one alert; it does not wait for the hard cap.
- **Aggregate burn-rate watch at project and period levels**: cumulative spend
  is compared with a linear or seasonal budget trajectory (projected period-end
  spend from the trailing 24h rate). A project or organization over trajectory
  pauses new task admission and unattended runs, and raises one alert; attended
  work continues within the remaining cap.
- **Admission is one atomic transaction**: parent/organization budgets, provider
  quota windows, worker limits, coordination capacity and task eligibility are
  checked and reserved together; if any fails, none is committed and no partial
  reservation is stranded ([020](020-cost-control.md) §2,
  [026](026-quota-windows.md) §6).
- Unattended runs default to stricter caps than attended ones; a run with no
  human present cannot spend the project's remaining budget in one night. A
  full-permission unattended run is still an unattended run: a parked task
  spends nothing while it waits ([102](102-full-permission.md) §5), and no
  pre-authorization raises a cap.
- Raising any cap requires an explicit approval that shows spent, remaining and
  the projected cost of continuing; there is no silent extension and no
  automatic re-entry with a fresh budget ([020](020-cost-control.md) §3).

### 3. Verified progress is the only progress

- A progress event is a passed acceptance check or a verified step. A new diff,
  a token, an audit run or a new error signature is **not** progress. A
  diagnostic observation that narrows the hypothesis resets the no-new-evidence
  counter of [001](001-evidence-and-stopping.md) §5 as experiment evidence, but
  it is not a verified step and does not count as verified progress here.
- The verified-progress ledger records, per attempt, its cost and the progress it
  produced; the ratio is the cost per verified step.
- **Convergence gate**: track blocking findings by count and severity, and the
  coverage of acceptance criteria across attempts. If blocking findings do not
  fall, or the marginal cost per verified step rises over N attempts (default
  3), the task stops for re-plan or refusal regardless of remaining budget.
- A new defect found by an audit is not progress; it is evidence that the
  previous attempt did not converge.

### 4. Impossible or unsuitable tasks stop early

- Before start: the suitability and prerequisite check
  ([046](046-agent-limits.md) §2) — is the acceptance check writable, the
  required access present, the environment available?
- During execution: K attempts without convergence, a missing prerequisite or
  contradictory requirements stop the task with options: re-scope, assisted
  mode, or decline.
- Spending the whole budget to discover that the task cannot be done is
  forbidden; the early stop is the cheaper answer.

### 5. Sunk cost is never a reason

- Past spend does not enter the continue-or-stop decision; only future expected
  cost against expected benefit does.
- Crossing a multiple of the estimate (default 2–3× the P80,
  [043](043-time-estimates.md) §4) or needing a new budget tranche triggers a
  fresh approval showing the remaining projected cost and the evidence of
  progress.
- A new attempt does not reset the counters of the levels above it
  ([020](020-cost-control.md) §3).

### 6. Parallelism pays for itself

- Each lane has a sub-ceiling; the parent task holds the total. Two lanes cannot
  race the last of the budget ([026](026-quota-windows.md) §6).
- Fan-out happens only when the measured benefit exceeds its cost
  ([051](051-coordination-overhead.md)); before history exists, the prior is
  the task-class estimate ([043](043-time-estimates.md)). A lane gets a
  minimum evaluation window (default M turns or a sub-budget share, configured)
  to produce verified progress before it is killed — no premature reaping and
  no indefinite lane.
- Model routing stays out of v1 ([020](020-cost-control.md) §6); it is a
  separate decision with its own quality evidence, not a cost trick.

### 7. Avoidable spend is attributed

- Every spend event starts as `unclassified`/`productive` and is tagged
  retrospectively at attempt and audit boundaries through immutable attribution
  links (primary and secondary tags allowed): no-evidence retry, repeated
  failure signature, abandoned attempt, failed audit or rework, redundant lane,
  oversized context, idle wait, redo after a context clear. "Oversized model"
  is not an automated v1 tag (routing is out of scope, §6) unless a static
  policy violation was recorded.
- The weekly report shows the avoidable share and the top causes by task class,
  surface and autonomy mode ([054](054-outcome-metrics.md)); a rising share
  reopens the policy.
- There is no composite score; the number is a vector with causes, so it leads
  to a fix ([014](014-logging-and-weekly-review.md) §4).

### 8. Failure behaviour

- Cost ledger unavailable or price unknown: do not start; fail closed.
- Cap reached: checkpoint and stop at a safe point, not inside a step
  ([020](020-cost-control.md) §3).
- Burn-rate anomaly: pause and ask; no auto-resume.
- Conflicting budgets (task versus project): the stricter one wins.
- The user overrides a cap: recorded with actor, reason and amount; the next
  task in the class is not silently exempt ([047](047-planning-gate.md) §5).

### 9. Boundary

v1: three-multiplier accounting, the period budget and burn-rate watch, the
verified-progress ledger and convergence gate, the early impossibility stop, the
sunk-cost rule, avoidable-spend tagging and per-lane budgets. No learned spend
predictor, no automatic model routing and no budget negotiation.

## Rationale

- The main sink is loops, not context: accounting only tokens hides the
  multiplier that matters and makes the invoice the first warning.
- Activity is not progress; without a verified-progress definition every
  iteration looks like work, and the budget is spent discovering that.
- Per-task caps do not protect an organization; period budgets and a burn-rate
  watch are the levels where unattended spend runs away.
- Sunk cost is the human half of the loop; the rule must be explicit or both
  the agent and the user keep paying for a dead end.
- Avoidable spend that is not attributed cannot be reduced; the taxonomy turns
  "42% avoidable" from a slogan into a target with a cause.
