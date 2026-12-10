# Problem 022 — Measuring real benefit: feeling fast is not being fast

Status: accepted
Date: 2026-12-10

## Problem

A tool can feel fast while making the work slower, and both the user and the
agent can be convinced otherwise. In July 2025 METR reported a randomized study
in which experienced open-source developers were about 19% slower with AI tools
on their own large repositories, while estimating they had been about 20% faster.
The study is small, ran under specific conditions (own projects, early-2025
tools, a particular task mix), and must not be generalized in either direction.
Its lesson still holds: **self-perceived speed is not evidence**.

yebumula already refuses self-reported progress as evidence
([001](001-evidence-and-stopping.md) §4), logs outcomes and duration
([014](014-logging-and-weekly-review.md)), and measures spend per progress
([020](020-cost-control.md)). Three holes remain:

1. **"Benefit" is undefined.** Without a definition, the obvious metrics — tokens,
   lines of code, commits, messages — are used instead, and each can rise while
   the work gets worse.
2. **There is no baseline.** An absolute number ("this task took 40 minutes")
   says nothing; a comparison needs a base rate from comparable work and a stated
   uncertainty.
3. **Any speed claim is allowed.** A report, a README or the agent itself can say
   "faster" with no scope, sample or conditions, and a perceived-speed survey
   would count as proof.

## Solution

### 1. Value is a vector, not a score

Report four things together, never as one weighted number:

- **Verified outcome** — the task met its success criteria
  ([001](001-evidence-and-stopping.md) §1) and was accepted. "Generated" is not
  an outcome.
- **Human active time** — time the person actually spent: approvals and
  decisions, manual edits, corrections and interventions, prompt writing. Time
  the agent runs unattended is reported separately as wall-clock, never mixed
  in.
- **Agent cost** — from the cost ledger ([020](020-cost-control.md) §1), per
  accepted outcome.
- **Quality** — rework within a fixed window, reverts, defects and review
  findings attributable to the change, and failed verification.

A single composite score is forbidden: weighting one axis hides the others, and
quality collapses are exactly what a speed score conceals.

### 2. Activity metrics are not benefit

Lines of code, commit count, token count, message count, files touched and
generated-test count may be shown as activity. They are never presented as value,
because each can increase while the outcome gets worse. The same applies to
self-estimated "time saved" and to model benchmark scores: neither measures this
user's work.

### 3. Perception is recorded, never trusted

- At task close the user is asked once: "did this feel faster, the same or
  slower?" The answer is stored as `perceived_benefit`, separate from measured
  value.
- It is displayed next to the measurement, not instead of it. A divergence —
  especially the METR inversion, feeling faster while measured slower — raises a
  review item, and may reveal that the measurement or the task class is wrong.
- Perception never feeds the agent's own tuning and never appears in a claim.

### 4. Baseline within the user's own work

- Tasks are grouped into classes by size, area and risk. The baseline is the
  historical median and spread of comparable tasks from the same ledger.
- A comparison is reported only with a sample size and spread; below a configured
  minimum N the answer is "insufficient evidence", not an estimate
  ([010](010-recommendation-and-decision.md) §2).
- An optional small A/B — the same task class with and without the agent, or
  against the previous workflow — is allowed only for reversible, comparable
  tasks, with the metric and stop rule declared before the run. This prevents
  picking the metric after seeing the result.
- Every comparison states its confounders: task difficulty, familiarity with the
  codebase, tool and model version, machine, repository size.
- External studies, including METR, are context, not a baseline for this
  workspace. They are neither used to claim benefit nor to deny it.

### 5. Claim rules

Allowed: "on N comparable tasks of class X, under conditions Y, measured value
was Z (range), confidence W".

Forbidden: "faster", "10x", "saves hours" without scope, sample and conditions;
extrapolation from a benchmark or from another study; citing a vanity metric; the
model's own opinion. A documentation or marketing claim must cite the report or
ledger artifact that supports it; an unsupported claim is a process failure
([011](011-learning-from-failures.md)) and is corrected, not defended.

### 6. Where it surfaces

- The weekly review ([014](014-logging-and-weekly-review.md) §4) gains a value
  section: outcomes, human active time, cost per accepted outcome, rework and
  reverts, perception-versus-measurement divergence, and the sample size.
- The task card shows the same for one task, after verification, never before.
- The status line of the agent never says "faster"; it reports measured facts or
  says that evidence is insufficient.

### 7. Failure behaviour

- Missing timing or approval events: the field is marked unknown; it is never
  imputed from wall-clock.
- Too few comparable tasks: "insufficient evidence", with what would be needed.
- Metrics pipeline failure: the weekly report shows a visible gap; no fallback
  to a composite or to self-report.
- A metric that is gamed — closing tasks before verification, or redefining task
  boundaries to shrink durations — shows up as changed task classes and outcomes,
  and is a process failure, reviewed like any other.

### 8. Boundary

v1: vector metrics derived from the existing event log, task classes, historical
baseline, an optional A/B harness, the perception field, and claim lint in
generated reports and docs. No learned productivity score, no composite index,
no telemetry export by default, and no external productivity benchmark as proof.

## Evidence (METR, July 2025)

The METR randomized study of experienced open-source developers working on their
own repositories reported roughly 19% slower completion with early-2025 AI tools,
while participants estimated roughly 20% faster. Limitations stated by the study
and relevant here: small sample, a specific population (experienced maintainers
of large, familiar codebases), early-2025 tools, and a task mix that may not
transfer. It is evidence that perception can invert the sign of the measured
effect, not evidence that AI tools slow everyone down. The policy above therefore
measures each workspace on its own tasks rather than importing either conclusion.

## Rationale

- A measure the model or the user can talk themselves into is not a measure;
  METR shows the two can point in opposite directions.
- A vector keeps quality visible: an agent can double output and halve
  maintainability, and a single speed number would call that progress.
- Human active time, not wall-clock, is the scarce resource; an agent that runs
  for an hour unattended is cheap, and one that needs an hour of correction is
  not.
- A baseline from the user's own comparable tasks is the only comparison that
  controls for their codebase, tools and skill; another study's baseline is
  context, not proof.
- Declaring the claim format before the data is what stops the metric from being
  chosen after the result — the same reason the study was randomized.
