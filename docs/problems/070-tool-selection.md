# Problem 070 — Wrong tool for the job: heavy mechanisms for simple tasks

Status: accepted
Date: 2026-12-11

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

### 2. Capability match is checked, not assumed

- The task intent maps to the required effect class and permissions; the tool's
  manifest declares the effects it can produce.
- A tool whose declared effects do not match the task is rejected, not used
  with extra care ([060](060-capability-envelope.md)).
- An undeclared or unclear effect is denied (fail closed).

### 3. Escalation is justified

- If the simpler mechanism genuinely cannot do the job, the agent states why,
  shows the effect delta and uses a dry run where one exists.
- A heavier mechanism that increases the effect class or permission scope
  requires approval ([057](057-decision-authority.md),
  [058](058-destructive-shortcuts.md)).
- Escalation is never silent: the plan names the tool and the reason.

### 4. Wrong choices are detected

- Post-hoc checks flag: a shell script where an edit was possible, scraping
  where a documented API exists, a new dependency duplicating an existing
  helper, a script longer than the change it makes, and duplicate tool paths.
- A flagged choice is recorded as a correction
  ([011](011-learning-from-failures.md),
  [053](053-misalignment-taxonomy.md)) and updates the selection rules.

### 5. Measurement

- Wrong-tool rate by task class, escalations and their reasons, avoidable shell
  or script use, duplicate-tool use and selection cost; reported in the weekly
  review ([014](014-logging-and-weekly-review.md)).
- A repeated wrong choice in the same task class is a lesson, not a one-off
  ([065](065-feedback-learning.md)).

### 6. Failure behaviour

- No suitable tool exists: stop and ask
  ([039](039-clarification-protocol.md)); do not improvise a riskier mechanism.
- Tool manifest missing or unreadable: deny the effect.
- The simpler tool's failure is not verified: no escalation until the failure is
  shown with evidence.
- Two tools have the same effect class: the one already in the project's
  toolchain wins; a new one needs a reason.

### 7. Boundary

v1: the selection policy, capability matching, justified escalation, post-hoc
detection and metrics. No learned router — the catalog is already bounded by
[029](029-tool-context.md), and selection stays explainable.

## Rationale

- The cheapest mechanism is also the easiest to verify and review; the heavy
  mechanism turns a small task into a large surface.
- Capability matching turns a judgment call into a check the kernel can enforce.
- Justified escalation keeps the powerful tools available without making them
  the default.
- Post-hoc detection feeds the same learning loop as other corrections instead
  of relying on the model to notice its own habit.
