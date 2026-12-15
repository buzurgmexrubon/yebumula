# Problem 046 — The real limits of code agents: autonomy, collaboration and honest expectations

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — the standing grant may auto-approve autonomous classes only; the plan artifact and verification stay (§1; [102](102-full-permission.md) §4)

## Problem

Measured developer experience does not match the benchmark story. On complex,
ambiguous real-world tasks, software agents do not work autonomously the way
benchmarks suggest; they still need interactive human cooperation. Surveys
report dissatisfaction with functionality (77%), code quality (42%) and
communication (25%). Package hallucination ranges from about 5% for commercial
models to about 22% for open-source models across 16 models studied. Agents lose
the context of custom frameworks and legacy structures, and correcting the
result needs repeated prompting, which erases the promised time saving.

The policy cannot fix the models. It can stop pretending the limits do not
exist: choose an autonomy level per task, refuse unsuitable work instead of
attempting it silently, design the human collaboration deliberately, and report
the measured limits instead of benchmark claims
([022](022-measuring-real-benefit.md)).

Existing controls cover pieces: [021](021-slopsquatting.md) gates package names,
[039](039-clarification-protocol.md) handles unclear requests,
[023](023-error-compounding.md) makes verification independent,
[040](040-surgical-scope.md) contains scope, and
[028](028-acceptance-criteria.md) defines done. What is missing is an explicit
**capability boundary**: which task runs at which autonomy level, when to switch
to collaboration, and what the user is told before work starts.

## Solution

### 1. Autonomy levels per task class

- **assisted** — the agent analyses and proposes a plan or a diff; the user
  applies or executes. Default for ambiguous, high-risk, or poorly verifiable
  work.
- **supervised** — the agent executes in the sandbox, the user verifies and
  approves at defined checkpoints. The default level.
- **autonomous** — only for bounded, reversible, mechanically verifiable tasks
  whose success check already exists; the kernel still owns "done"
  ([023](023-error-compounding.md) §6). A standing grant can auto-approve a plan
  only for a task class it declares autonomous-eligible and only when every
  manifest item is inside it ([102](102-full-permission.md) §3–§4); the plan
  artifact, acceptance criteria and mechanical check are still required
  ([047](047-planning-gate.md) §2, [028](028-acceptance-criteria.md)). An
  unverifiable, subjective or ambiguous task is not autonomous, and with no
  human present it parks.

The level is chosen from the task class ([070](070-tool-selection.md) §2), risk
and verification feasibility, not from the model's confidence. The user can lower a level; raising it above the
policy maximum requires an explicit decision
([010](010-recommendation-and-decision.md) §1).

### 2. A suitability check before work

Before starting, the agent checks:

- ambiguity: is the goal and the acceptance check defined
  ([028](028-acceptance-criteria.md))?
- context: is this a legacy or custom framework whose conventions are not in the
  project map? ([019](019-cross-session-memory.md),
  [040](040-surgical-scope.md) §4)
- risk: is the effect irreversible, security-relevant or expensive?
- verification: can the result be checked by a test, measurement or independent
  verifier?
- context size: does the task fit one context, or must it be split
  ([012](012-context-budget-and-clearing.md), [004](004-small-steps.md))?

If the task is unsuitable at the requested level, the agent says so and offers
the alternatives: collaboration mode, a discovery step, a smaller scope, or a
decline. It does not attempt silently and discover the mismatch later.

### 3. Deliberate collaboration

- The interaction points are planned: plan approval, checkpoints, and one
  consolidated question round ([039](039-clarification-protocol.md)).
- The agent exposes uncertainty and assumptions instead of hiding them behind
  fluent output ([024](024-epistemic-status.md)).
- A correction loop is bounded: K attempts without new evidence stop the task
  ([001](001-evidence-and-stopping.md) §5); the approach changes, not the
  prompt wording.
- Repeated prompting is measured as a failure signal — rework, not "the user is
  unclear".

### 4. Legacy and custom-framework context

- Before editing an unfamiliar codebase, the agent builds a small project map:
  SOT modules, conventions, test commands, ownership
  ([019](019-cross-session-memory.md), [040](040-surgical-scope.md) §4).
- It follows existing patterns; a new pattern is a decision with a reason
  ([028](028-acceptance-criteria.md) §Anti-patterns).
- When the framework's behaviour is undocumented, the source and tests are the
  primary source ([045](045-source-trust.md)), or the agent runs the cheapest
  experiment.

### 5. Honest limits and expectations

- Per task class the system reports its own measured numbers: completion,
  rework, re-prompts, hallucinated packages/APIs caught
  ([021](021-slopsquatting.md)), review findings, and time saved or lost
  ([022](022-measuring-real-benefit.md) §1).
- Before work, the expectation is set: "this class needs review", "this kind of
  task is assisted, not autonomous".
- Benchmark scores from other studies are context, not a promise
  ([022](022-measuring-real-benefit.md) §4). The product does not claim
  autonomy the workspace has not measured.
- Package/API hallucination is handled by the install gate
  ([021](021-slopsquatting.md)) and the source policy ([045](045-source-trust.md));
  a caught hallucination is a recorded failure, not a silent correction.

### 6. Failure behaviour

- Suitability check fails: stop with options; no silent attempt.
- The correction loop exceeds its bound: stop, report the missed assumption and
  the options ([001](001-evidence-and-stopping.md) §5).
- Verification is not possible at the chosen level: drop to assisted, or stop.
- The user's expectation and the measured class differ: the report says so; the
  class or the claim is corrected, not the number.

### 7. Boundary

v1: autonomy levels, the suitability checklist, the collaboration protocol,
legacy mapping, and honest per-class metrics. No learned capability predictor
and no claim of general autonomy; the levels and the metrics are the evidence.

## Rationale

- A benchmark measures a task distribution, not this user's codebase; the
  suitability check is how the difference is handled before work.
- Autonomy is a property of a task plus a verification method, not of a model;
  assigning a level per class makes the promise honest.
- Collaboration is cheaper when designed: planned checkpoints and one question
  round beat a stream of corrections that destroys the time saving.
- Repeated prompting is a symptom; measuring it turns "the user is unclear" into
  a fixable process failure.
- Reporting measured limits is the only way to keep trust after the benchmark
  story meets a real legacy repository.
