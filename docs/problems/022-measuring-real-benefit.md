# Problem 022 — Measuring real benefit: feeling fast is not being fast

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — real-use proof state machine per feature version, automatic evidence, recomputation and coverage (§8, with 014 §2 and 089 §4)
Amended: 2026-12-12 — eval protocol: two arms on the same fixed cases, three blind judges with majority, disagreement reported not averaged, feature version/model/date recorded (§5, with 014 §2, 030 §1, 076 §2, 089 §4)
Amended: 2026-12-15 — the feature registry lives at `~/.local/share/yebumula/registry/features.json` (cross-project); the state table is a derived view under `.yebumula/index/views/` (§8, with [103](103-memory-map.md) §3 D4)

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
([020](020-cost-control.md)). Four holes remain:

1. **"Benefit" is undefined.** Without a definition, the obvious metrics — tokens,
   lines of code, commits, messages — are used instead, and each can rise while
   the work gets worse.
2. **There is no baseline.** An absolute number ("this task took 40 minutes")
   says nothing; a comparison needs a base rate from comparable work and a stated
   uncertainty.
3. **Any speed claim is allowed.** A report, a README or the agent itself can say
   "faster" with no scope, sample or conditions, and a perceived-speed survey
   would count as proof.
4. **Feature-level proof is an opinion.** A skill, gate or knowledge pack is
   called "proven" because it exists and passed a demo; nothing separates an
   untested feature from a proven one, a failed real use does not demote it,
   and a hand-maintained table drifts from the registry it describes.

## Solution

### 1. Value is a vector, not a score

Report four things together, never as one weighted number:

- **Verified outcome** — the task met its success criteria
  ([001](001-evidence-and-stopping.md) §1) and was accepted. "Generated" is not
  an outcome.
- **Human active time** — time the person actually spent: approvals and
  decisions, manual edits, corrections and interventions, prompt writing. Time
  the agent runs unattended is reported separately as wall-clock, never mixed
  in. It is measured at observable boundaries — terminal/UI focus, keystroke
  activity windows with an idle timeout, and bounded phases (decision prompt
  shown to answer; edit session) — never imputed from wall-clock. Gaps beyond
  the idle timeout are excluded; when activity cannot be observed, the value
  degrades to `unknown`, not an estimate.
- **Agent cost** — from the cost ledger ([020](020-cost-control.md) §1), per
  accepted outcome, including failed/abandoned/retried attempts allocated to
  it — excluding failed attempts biases the number; reliability metrics record
  every attempt's disposition.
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

- Tasks are grouped into classes by size, area and risk; the taxonomy and the
  kernel assignment rule are defined in
  [070](070-tool-selection.md) §2. The baseline is the
  historical median and spread of comparable tasks from the same ledger.
- A comparison is reported only with a sample size and spread; below a configured
  minimum N across a stated rolling window the answer is "insufficient
  evidence" (or `inconclusive`), not an estimate
  ([010](010-recommendation-and-decision.md) §2), and every metric-driven
  decision (multi-agent, provider, estimation, personalization) cites that N,
  window and inconclusive outcome. Cold start below the minimum uses
  conservative configured defaults and never blocks the task.
- An optional small A/B — the same task class with and without the agent, or
  against the previous workflow — is allowed only for reversible, comparable
  tasks, with the metric and stop rule declared before the run. This prevents
  picking the metric after seeing the result.
- Every comparison states its confounders: task difficulty, familiarity with the
  codebase, tool and model version, machine, repository size.
- External studies, including METR, are context, not a baseline for this
  workspace. They are neither used to claim benefit nor to deny it.

### 5. Claim rules and the eval protocol

Allowed: "on N comparable tasks of class X, under conditions Y, measured value
was Z (range), confidence W".

Forbidden: "faster", "10x", "saves hours" without scope, sample and conditions;
extrapolation from a benchmark or from another study; citing a vanity metric; the
model's own opinion. A documentation or marketing claim must cite the report or
ledger artifact that supports it; an unsupported claim is a process failure
([011](011-learning-from-failures.md)) and is corrected, not defended.

An eval is the evidence behind a feature claim **where cases can measure the
feature**; real use remains a separate proof (§8, [089](089-domain-knowledge-packs.md)
§4). A model-upgrade comparison ([076](076-model-upgrades.md) §2) is this
protocol with the model as the varying axis, and the record below is the one
eval record for both.

- **Two arms on the same eval set.** Every case runs with the feature and
  without it, on the same eval set, model, tools, settings, temperature and
  seed, with the feature as the only difference; the arm order is randomized
  per case and recorded. The eval set, the metric and the stop rule — maximum
  cases, reruns and cost — are declared before the run, as §4 requires of an
  A/B. "Without" per kind: a pack or skill is not loaded; a template is not
  used; a gate or check runs disabled in the sandbox
  ([060](060-capability-envelope.md)); disabling a guard is an approved change
  with a recorded reason ([085](085-guarded-config.md) §3), never a silent
  edit. A case the without-arm cannot run is `unknown`, not a pass. The two
  arms run in equivalent isolated snapshots — contexts, fixtures, caches and
  backend state reset between trials — with starting conditions recorded; if
  isolation cannot be established the comparison is `inconclusive`. Eval and
  shadow requests follow the same egress decision as production calls for the
  full payload and destination ([044](044-provider-diversity.md) §4,
  [076](076-model-upgrades.md) §3). All adoption decisions (extra agents,
  provider diversity, model upgrades, local routes, knowledge packs) use this
  one protocol and record.
- **Judges are used where no deterministic check exists.** An objective
  criterion is decided by its check directly
  ([028](028-acceptance-criteria.md) §1), not by a vote; a subjective or
  high-risk claim keeps its human decision point
  ([028](028-acceptance-criteria.md) §6). Otherwise each case output is scored
  by three judges with fresh contexts and artifacts only
  ([023](023-error-compounding.md) §5); at least two provider families are
  represented, because three runs of one model share its blind spots
  ([044](044-provider-diversity.md) §3), and a same-provider panel is labelled
  as the weaker check. Judges see the normalized output — feature labels,
  paths and metadata stripped — not the arm; a case whose output reveals its
  arm is recorded as unblinded and counts as `unknown`, never as a pass. A
  judge that cannot decide votes `unknown`, not a guess.
- **Disagreement is reported, not averaged.** Each judge votes `pass`, `fail`
  or `unknown` per case, and the majority decides; a 2–1 split is recorded
  with the vote split and the dissenting reason; a majority of `unknown` —
  two or three — makes the case `unknown` and the claim insufficient
  evidence; a 1–1–1 split (one pass, one fail, one unknown) has no majority
  and is `unknown` too, with all three votes and reasons kept, and the
  insufficient-evidence rule applies. Averaging is forbidden: it hides exactly
  the case that was hard to judge.
- **The record names everything that made the result.** It carries the eval
  set id and version; both arm identities (feature id and version, or
  "absent"/the previous version); the metric id and definition; the model id
  and version, settings, seed and temperature per arm; the environment
  fingerprint and the §4 confounders that apply (tool versions, machine,
  repository size); the date; each judge's identity, family and version; the
  per-case votes with the dissent; and the measured cost of arms and judges
  ([020](020-cost-control.md) §1). The kernel writes it as an eval event in the
  one log ([014](014-logging-and-weekly-review.md) §2); it is never edited
  afterwards, and its retention covers the life of the claim it supports.
- **A result is valid only for what it recorded.** A change to the eval set,
  the feature version, the model, the metric, the settings or the environment
  invalidates it, exactly as §8 scopes real-use proof to id and version; the
  changed version is evaluated again. A rerun is a new eval with its own id
  and a recorded reason, kept beside the original — the original `unknown`
  stands for that case and version, and the declared stop rule caps reruns —
  so an eval cannot be repeated until a majority appears. Deleting a failing
  case or editing the eval set after the run is test gaming
  ([030](030-test-gaming.md) §1).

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
- An eval with fewer than three judge votes, a missing recorded field, an
  unblinded case, or a majority of `unknown`: the case is `unknown` (§5), the
  claim is "insufficient evidence", and a rerun is a new eval with its own id
  and recorded reason — the original result is kept.
- Metrics pipeline failure: the weekly report shows a visible gap; no fallback
  to a composite or to self-report.
- A metric that is gamed — closing tasks before verification, or redefining task
  boundaries to shrink durations — shows up as changed task classes and outcomes,
  and is a process failure, reviewed like any other.

### 8. Real-use proof is a computed state

Measuring benefit per task (§1) does not say whether the feature that did the
task survives real work. Every **feature** — a skill, a gate or check, a
knowledge pack ([089](089-domain-knowledge-packs.md) §4), a template — has an
entry in one **feature registry**, keyed by an immutable id and a version.
Membership is defined once: an offerable unit with a version that a task can
use and cite — skills, gates and checks, knowledge packs, templates. Tools,
models and MCP servers keep their own trust and version records
([021](021-slopsquatting.md), [027](027-mcp-trust.md)) and are not counted
twice here. The word is "feature", not "capability": capability names an
OS-enforced grant ([060](060-capability-envelope.md)). A feature has a
**recorded use** when the kernel logged its invocation during the attempt — a
pack element explicitly read or retrieved through a tool call during
execution, a gate that fired or blocked, a template used — and not when it was
passively injected at session start or merely mentioned. A **successful use**
is a recorded use whose task reached a verified, accepted outcome
([001](001-evidence-and-stopping.md) §1) and whose accepted-change evidence
references the invocation; a failed or defect use is a recorded use without
that success evidence. Only successful
uses record the element ids they relied on. A successful task therefore cannot
credit a feature that did not contribute, while a failure still counts against
the feature that was used.

States are scoped to id and version:

- **untested** — no recorded use.
- **tried** — at least one recorded use, successful or not.
- **proven** — at least three **consecutive** successful uses since the last
  failed or defect use, in two or more distinct projects (or in two or more
  distinct bounded sub-areas/packages of a single repository when the user
  works in one monorepo; a global-portability claim still requires distinct
  projects), with the most recent use successful. Workspace-local features
  need no cross-project proof unless global portability is claimed.

"Successful" means the task reached a verified, accepted outcome
([001](001-evidence-and-stopping.md) §1); "it ran" is not a use, and a demo is
not real use. Transitions are rules, not judgement:

- untested → tried on the first recorded use; tried → proven as soon as the
  counts first meet the definition above.
- A failed use, or a use ending in a defect that needed a fix, breaks the run,
  so the demotion to **tried** is derivable rather than declared; a lesson
  candidate is opened ([011](011-learning-from-failures.md) §5,
  [014](014-logging-and-weekly-review.md) §5) and only a human approves it.
  There is no override.
- Each successful use event records the element ids the accepted change relied
  on — a pack fact, a gate rule, a skill step, a checklist/pattern rule. A new
  version inherits **proven** only when none of the element ids the proof
  rested on changed; the comparison is computed from the events, not declared.
  Otherwise the new version starts at **untested** until its first actual run
  and earns proven from its own uses, while the old proof stays attached to the
  old version.

Evidence is automatic and the state is derived:

- The kernel appends one use event per attempt and feature to the one event log
  ([014](014-logging-and-weekly-review.md) §2); the fields are owned there. The
  element ids a change relied on are the references the accepted evidence
  packet declares and the verifier confirms against the diff — recorded in the
  envelope, not inferred afterwards. A
  post-close defect is a new supersede event referencing the original, and the
  derivation reclassifies the earlier use as failed — no event is edited. Task
  close fails closed if its use event cannot be written
  ([014](014-logging-and-weekly-review.md) §6).
- The state table is a projection of the registry and the event log, generated
  rather than maintained. The registry is one cross-project, kernel-owned file
  at `~/.local/share/yebumula/registry/features.json`
  ([103](103-memory-map.md) §3); the generated state table is a derived view
  under `.yebumula/index/views/` ([103](103-memory-map.md) §3 D4). Set
  equality is enforced: every registry entry has exactly one row, a row without
  a registry entry is a check error, and the registry, not the table, is the
  source of truth. That is how coverage drift is removed rather than reviewed.
- The stored state is a cache: recomputed when read, or checked against a
  digest of the log. A disagreement is reported as a contradiction with both
  values and the offending event, and the recomputed value wins. A hand-edited
  state is a process failure ([011](011-learning-from-failures.md)) and is
  corrected, never defended; no hand-set path remains.
- A missing or corrupt log is detected by the integrity check — sequence and
  hash ([031](031-audit-trail.md) §3) — not inferred by scanning tasks. The
  state is then reported as **unavailable**, which is not a fourth state, and
  no claim of proof is made until the log passes the check again; a repair is a
  recorded correction event, never an edit ([031](031-audit-trail.md) §3). A
  project counted twice under
  a path rename is one project, identified as
  [069](069-wrong-working-directory.md) §1 defines it — root and remote, never
  path; a fork has its own remote and is a distinct project. Registry ids are
  unique and never reused.
- The weekly review reports the distribution — proven, tried and untested
  counts and the unproven list — so a "proven" claim is backed by the counts it
  came from ([014](014-logging-and-weekly-review.md) §4). An untested feature
  cannot be the sole basis of a benefit claim
  ([089](089-domain-knowledge-packs.md) §4). Eval evidence and real-use state
  are separate records: neither substitutes for the other.

### 9. Boundary

v1: vector metrics derived from the existing event log, task classes, historical
baseline, an optional A/B harness, the eval protocol of §5, the perception
field, the real-use state of each feature version, and claim lint in generated
reports and docs. No learned productivity score, no composite index, no
hand-set proof state, no telemetry export by default, and no external
productivity benchmark as proof.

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
- Real-use proof is the cheapest benefit measure that is hard to fake: it counts
  verified outcomes per feature across projects, and no demo, checklist row or
  model opinion can raise it.
- A proof table maintained by hand beside a registry drifts — the plugin's
  checklist covered 19 rows for 22 skills and left 44 of 45 rows untested
  ([089](089-domain-knowledge-packs.md)). Deriving the table from one registry
  removes drift by construction, and recomputation makes a contradiction
  visible instead of letting the nicer number win.
- One failed real use says more than three successful demos: demoting to tried
  and opening a lesson is what keeps a "proven" label worth reading.
- A judge that can see the arm is measuring the label, not the output; three
  blind votes with the split reported is the cheapest design that cannot be
  averaged into a false certainty, and a result without its version, model and
  date cannot be checked when either changes.
