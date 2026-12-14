# Problem 055 — The prompt tax: an hour of specification for a ten-minute task

Status: accepted
Date: 2026-12-11

## Problem

The agent's time is measured; the user's time to delegate is not. Writing and
refining an "ideal prompt", waiting for the run, reviewing the output and
correcting it can cost more than doing the task directly — an hour of
specification for a ten-minute edit is a common, rational-looking loss. The
success metric hides it: the task is "completed", so the effort disappears from
the report while the user's afternoon does not.

The mechanisms exist around the problem but not in it.
[022](022-measuring-real-benefit.md) measures benefit with a baseline and a
vector, [043](043-time-estimates.md) separates agent wall-clock from human
active time, [025](025-review-burden.md) counts the review cost,
[039](039-clarification-protocol.md) bounds questions at one round,
[046](046-agent-limits.md) defines when delegation is suitable, and
[051](051-coordination-overhead.md) budgets agent-to-agent coordination. What is
missing is the human specification cost as a first-class term, a break-even
rule, and an interface that does not require a perfect prompt.

## Solution

### 1. Delegation cost is a measured quantity

- Per task class ([070](070-tool-selection.md) §2), record the actuals:
  specification (turns and time until
  execution), waiting, review and correction
  ([043](043-time-estimates.md), [025](025-review-burden.md)) — and the time the
  same class takes done directly, from the user's own baseline
  ([022](022-measuring-real-benefit.md) §4).
- Estimates are ranges with confidence, never a single number
  ([010](010-recommendation-and-decision.md)); the underlying actuals and
  sample size are shown.

### 2. Break-even is checked before the user invests

- Before work starts, compare the expected delegation cost with the expected
  direct cost. If delegation is not cheaper, recommend doing it directly — or
  assisted: the agent drafts, the user acts
  ([046](046-agent-limits.md)).
- The recommendation states why, its confidence and the alternative; the user
  can override, and the override is logged and compared with the actuals later
  ([022](022-measuring-real-benefit.md) §5).
- When the estimate is uncertain, recommend the cheapest reversible step (run a
  small piece directly or as a draft) instead of a long specification.

### 3. Terse intent is sufficient

- One line of intent plus defaults is a complete input. The agent derives the
  task contract, fills the defaults and asks at most one question when the
  answer changes the outcome ([039](039-clarification-protocol.md)).
- A prompt template is optional, never required. The product removes the need
  for an ideal prompt instead of training the user to write one.
- A missing detail is handled as an openly labelled assumption on reversible
  work, not as a blocking question ([039](039-clarification-protocol.md)).

### 4. Draft-to-correct

- When the user has revised the prompt N times without execution, the agent
  makes a non-intrusive **offer** to produce a concrete draft or diff to correct
  — correcting an artifact is cheaper than specifying it in prose — or to
  proceed with stated assumptions when the change is reversible. It never
  executes automatically while the user is still specifying; the user accepts,
  edits or declines. N is configured, not chosen by the model.
- The prompt iterations before execution are recorded; they are the visible
  part of the specification cost.

### 5. Direct-default task classes

- Trivial, one-off, private and exploratory tasks default to direct or assisted
  work; large, ambiguous or irreversible tasks default to planning
  ([046](046-agent-limits.md), [047](047-planning-gate.md)).
- Tier 0-1 already removes ceremony on the agent side
  ([047](047-planning-gate.md) §4); this removes it on the user side.

### 6. Measurement

- Per period: time-to-first-action, prompt iterations before execution,
  correction rounds after output, waiting time, and the share of tasks where
  delegation cost exceeded direct cost
  ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md)).
- The goal is total cost per useful result, not fewer prompts; there is no
  prompt-quality score.

### 7. Failure behaviour

- No history for the task class: one question or defaults plus a reversible
  first step; never a mandatory long specification.
- The user insists on a long specification: allowed, logged, and measured; the
  system does not override the user's choice.
- Cost data unavailable: say so; do not claim a break-even that is not measured.
- The break-even is uncertain: take the cheapest reversible step, not the
  larger commitment.

### 8. Boundary

v1: the delegation cost estimate from actuals, the break-even recommendation,
terse intent with defaults, draft-to-correct, prompt-iteration tracking and the
weekly report. No prompt-quality score, no learned prompt optimizer, and no
claim that shorter prompts are always better — ambiguous or irreversible work
needs detail.

## Rationale

- A completed task that cost more than doing it is not a benefit; the metric has
  to include the user's side of the exchange.
- The break-even recommendation is checkable against actuals, unlike advice to
  "write better prompts".
- Terse intent plus defaults makes the common case cheap; the elaborate path
  remains available when the task actually needs it.
- Draft-to-correct moves the user's effort from specification to a cheaper
  correction, which is also the mode humans use with each other.
- Splitting by task class keeps the estimate honest: the same delegation is
  cheap for a large refactor and expensive for a rename.
