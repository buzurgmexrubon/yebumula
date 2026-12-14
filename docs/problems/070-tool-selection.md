# Problem 070 — Wrong tool for the job: heavy mechanisms for simple tasks

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — task tiers 0–3 fix the process floor and the routing (§2, §8)
Amended: 2026-12-14 — task class taxonomy and kernel assignment rule (§2)

## Problem

An agent asked to change one line writes a shell script to rewrite the file. It
scrapes a page where a documented API exists, adds a dependency where the
project already has a helper, and runs `sed` where a structured edit is
available. The task may even succeed, but the chosen mechanism adds effects,
failure modes and review burden that the task never required — and sometimes
the wrong mechanism is the reason it fails.

[029](029-tool-context.md) bounds the tool catalog and improves selection among
similar tools; [060](060-capability-envelope.md) constrains effects;
[040](040-surgical-scope.md) limits the diff;
[058](058-destructive-shortcuts.md) gates destructive operations;
[061](061-grounding-generated-code.md) makes the repository the API authority.
What is missing is the **method-selection policy**: which mechanism is right for
the task, and how a heavier choice is justified.

## Solution

### 1. The selection principle

- Choose the simplest correct mechanism with the least effect and the least
  risk that satisfies the acceptance check.
- Prefer, in order: a structured tool over a shell command; a targeted edit over
  a script; a documented API over scraping; existing project tooling over a new
  dependency.
- "Fastest to write" is not a criterion; the cost of review, failure modes and
  effects counts.

### 2. Task tiers fix the process floor

- Every task that changes files or runs commands is classified before the work
  starts, by its size and risk:
  - **Tier 0** — a typo, a rename, a one-line fix. No plan; one quick check; a
    one-line report ([003](003-progress-board.md) §5).
  - **Tier 1** — one bug or one small change, at most three files: reproduce,
    fix, run the relevant test; a three-part report ([003](003-progress-board.md)
    §5).
  - **Tier 2** — a multi-file change: the short chat plan with a verify step
    per task ([047](047-planning-gate.md) §4), then the change, the tests and
    one reviewer pass.
  - **Tier 3** — a new module, an architecture change, or a change on the
    Protected Path: the full plan artifact and one approval
    ([047](047-planning-gate.md) §4), a build in parts and a reviewer pass.
- **The tier fixes the floor, not the ceiling.** A task may run more checks
  than its floor; it never runs fewer. The tier is what the small-step rule
  ([004](004-small-steps.md) §2) looks like in the process.
- **The tier is computed from observable signals first.** The kernel computes
  it from what it can observe or read from declarations: the files and paths
  in the approved plan and in the diff, the Protected Path, the tool effect
  classes and capability manifest
  ([013](013-permissions-and-approvals.md) §3), and dependency or schema
  changes. When signals disagree or one is missing, the higher plausible tier
  applies.
- **A semantic property is a proposal plus independent confirmation.** A
  property that signals cannot read — "an architecture change", "an
  unfamiliar codebase" — is proposed by the planner in the plan and confirmed
  by the independent verifier or reviewer. A model opinion alone never lowers
  the tier; an unconfirmed property keeps the higher tier.
- **A task that touches more files than its tier allows, or becomes a module,
  architecture or Protected Path change, is misclassified.** It stops and
  continues under the higher tier; when the size is unknown, the higher
  plausible tier applies. The raise is announced by the report rule
  ([003](003-progress-board.md) §5).
- **Model and tool routing follow the tier** ([006](006-agent-organization.md)
  §4: model choice follows risk; [029](029-tool-context.md) §2: the minimal
  tool set): cheap and fast for 0–1, the strongest model for 3. Routing never
  lowers verification — a cheaper model or tool does not skip a required
  check, and a speed request never removes the success criteria or the
  evidence checks ([004](004-small-steps.md) §4).
- **The tier is a claim checked against the diff.** The reviewer records a
  misclassification as a correction ([011](011-learning-from-failures.md),
  [053](053-misalignment-taxonomy.md)); repeated misclassification in the same
  task class is a lesson ([065](065-feedback-learning.md)).
- **Task class is the shared workload key.** This document is the source of
  truth for the task class taxonomy and its assignment rule. A task class is a
  kernel-computed key used to join baselines, estimates, routing pins, eval
  sets, autonomy levels, budgets and metrics across the corpus — see, for
  example, [022](022-measuring-real-benefit.md) §4,
  [026](026-quota-windows.md), [037](037-multi-agent-coordination.md),
  [043](043-time-estimates.md), [044](044-provider-diversity.md),
  [046](046-agent-limits.md), [051](051-coordination-overhead.md),
  [054](054-outcome-metrics.md), [055](055-delegation-cost.md),
  [057](057-decision-authority.md), [059](059-cost-runaway.md),
  [076](076-model-upgrades.md), [082](082-local-models.md). It is not a
  free-form label.
- **The taxonomy is closed and versioned.** A class is a composite of fixed
  dimensions — size, area and risk class ([022](022-measuring-real-benefit.md)
  §4) — whose value sets are closed and defined in config under a taxonomy
  version. Changing a value set is a new taxonomy version in config, not an
  in-place edit.
- **The kernel assigns the class before work starts.** It assigns the class at
  task creation from observable signals — the same signals as the tier: the
  declared scope, files and paths, the Protected Path, the effect class
  ([013](013-permissions-and-approvals.md) §3), and dependency or schema
  changes. A planner or model may propose declared inputs; it cannot assign or
  lower a class, and there is no learned classifier
  ([047](047-planning-gate.md) §1).
- **Unknown is explicit.** When a dimension's signal is missing or signals
  disagree, the class carries the explicit `unknown` value for that dimension;
  it is never silently the smallest class. The higher plausible tier still
  applies.
- **Recorded, re-evaluated, never rewritten.** The class and the taxonomy
  version are stored in the task record. A scope change at plan approval or in
  the diff produces an append-only reclassification event
  ([014](014-logging-and-weekly-review.md), [031](031-audit-trail.md)); earlier
  records keep the class they were written with. The final class is confirmed
  against the diff at acceptance.
- **Task class is one axis, not four.** It is distinct from the risk tier
  above, the tool effect class
  ([013](013-permissions-and-approvals.md) §1) and the data class
  ([082](082-local-models.md)); the risk class is one input to the task class,
  and each axis has its own governing document. The unified mapping: the tier
  sets the process floor, the effect class scales the gates
  ([072](072-task-lifecycle.md) §4), the autonomy level comes from task class +
  risk + verification feasibility ([046](046-agent-limits.md) §1), and the DAG
  leaf is the small-step unit ([004](004-small-steps.md) §2).

### 3. Capability match is checked, not assumed

- The task intent maps to the required effect class and permissions; the tool's
  manifest declares the effects it can produce.
- A tool whose declared effects do not match the task is rejected, not used
  with extra care ([060](060-capability-envelope.md)).
- An undeclared or unclear effect is denied (fail closed).

### 4. Escalation is justified

- If the simpler mechanism genuinely cannot do the job, the agent states why,
  shows the effect delta and uses a dry run where one exists.
- A heavier mechanism that increases the effect class or permission scope
  requires approval ([057](057-decision-authority.md),
  [058](058-destructive-shortcuts.md)).
- Escalation is never silent: the plan names the tool and the reason.

### 5. Wrong choices are detected

- **Deterministic flags and review criteria are separate.** Deterministic
  post-hoc flags are mechanical: a new dependency added, a shell invocation
  where a structured edit tool was available, the script-vs-diff line ratio,
  duplicate tool paths. Judgment-based criteria — whether a documented API
  exists, whether a helper is truly equivalent — are reviewer findings, not
  automatic flags.
- A flagged choice is recorded as a correction
  ([011](011-learning-from-failures.md),
  [053](053-misalignment-taxonomy.md)); a heuristic flag updates the selection
  rules only after human or reviewer confirmation, never automatically.

### 6. Measurement

- Wrong-tool rate by task class, escalations and their reasons, avoidable shell
  or script use, duplicate-tool use and selection cost; reported in the weekly
  review ([014](014-logging-and-weekly-review.md)). The rate is over reviewed
  calls with review coverage recorded; permission failures and heuristic flags
  are counted separately and a flagged call is confirmed by a reviewer before
  it counts as a semantic selection mistake.
- A repeated wrong choice in the same task class is a lesson, not a one-off
  ([065](065-feedback-learning.md)).

### 7. Failure behaviour

- No suitable tool exists: stop and ask
  ([039](039-clarification-protocol.md)); do not improvise a riskier mechanism.
- Tool manifest missing or unreadable: deny the effect.
- The simpler tool's failure is not verified: no escalation until the failure is
  shown with evidence.
- Two tools have the same effect class: the one already in the project's
  toolchain wins; a new one needs a reason.

### 8. Boundary

v1: the selection policy, task tiers, the task-class taxonomy, capability
matching, justified
escalation, post-hoc detection and metrics. No learned router and no
benchmark-based auto-routing — the tier definitions and limits are deterministic
config rules, while the initial classification is a predicted claim from the
declared scope and target paths, verified against the plan and diff; the
semantic parts are planner-proposed and verifier-confirmed (§2), and the
catalog is already bounded by [029](029-tool-context.md), so selection stays
explainable.

## Rationale

- The cheapest mechanism is also the easiest to verify and review; the heavy
  mechanism turns a small task into a large surface.
- Capability matching turns a judgment call into a check the kernel can enforce.
- Justified escalation keeps the powerful tools available without making them
  the default.
- Post-hoc detection feeds the same learning loop as other corrections instead
  of relying on the model to notice its own habit.
- A tier sets the process cost from the task's real size, so a small change
  does not carry an architecture review and a large one is not waved through.
- Deterministic tiers are checkable by the user and the reviewer; a learned
  router could lower verification silently, which is the failure mode this
  rule exists to prevent.
