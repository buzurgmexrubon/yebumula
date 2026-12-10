# Problem 015 — Plan approval: the right work, not just correct execution

Status: accepted
Date: 2026-12-10

## Problem

A plan can be executed perfectly and still be the wrong work. The common
failure: the AI writes a plan, the user does not read it, says "execute", and
only at the end discovers that the outcome is not what they wanted. Long plans
are read as consent theatre; a single approve button makes approval cheap.
Asking the user to "read carefully" does not work, and a self-assessed "plan
accuracy 87%" is fake precision: the number has no denominator, and a target of
100% teaches the planner to fill the metric, not to solve the problem
(Goodhart). The problem: how to make approval a real decision about the right
work — short enough to read, specific enough to check, versioned enough to
trust — without turning every plan into an exam or demotivating the user with
unreachable scores.

## Solution

### 1. A goal contract before the plan

- The planner first returns a short contract: the goal in one sentence using the
  user's own words, acceptance criteria, non-goals ("not included"), and
  explicit assumptions.
- The user confirms the goal sentence and the contract; the plan is then written
  against it.
- If the restatement is wrong, the user corrects it in one place, before any
  step exists. This is the cheapest correction point and the one that decides
  whether the work is right.

### 2. The plan is a decision document

- One-screen decision card: outcome; what changes (three bullets); what is out
  of scope; assumptions; effects and permissions
  ([013](013-permissions-and-approvals.md)); two or three risks and the
  alternative; irreversible actions.
- The step-by-step plan is available but collapsed; the reader judges the
  outcome and constraints, not the mechanics.
- Every requirement in the contract is mapped to at least one step; unmapped
  requirements are shown as gaps, not hidden.

### 3. Approval is versioned

- The user approves a specific plan version with a timestamp; the approval
  record — the receipt — states what was shown, what was confirmed, and which
  version.
- Any change to the plan after approval voids the approval; the changed part is
  shown again as a new version.
- There is no partial approval percentage: approval is binary per version plus a
  list of confirmed sections (goal, scope, risks, irreversible items). "60%
  approved" leaves an ambiguous scope that the permission model cannot enforce
  ([013](013-permissions-and-approvals.md)).

### 4. Comprehension is checked in proportion to risk

- Low-risk, reversible plans: the one-screen card and a single approval are
  enough.
- High-risk plans (irreversible, expensive, production): two or three concrete
  questions that cannot be answered without reading — for example "Which item
  is out of scope?", "Which assumption is wrong?", "Does this restatement match
  your goal?".
- The questions are about the plan, never a generic "did you understand?" quiz;
  they are asked once per plan, not per step. A wrong answer opens the relevant
  section instead of scolding.
- The system does not block low-risk work to force reading; it makes the
  high-stakes decision deliberately hard to rubber-stamp.

### 5. An independent verifier reads the plan first

- Before the human sees the plan, a read-only verifier with a separate context
  checks it against the goal contract: every requirement covered, acceptance
  criteria testable, missing steps, scope creep, effects outside the manifest.
- The verifier cannot approve and cannot edit; it returns findings that are
  shown with the plan.
- This catches "correct execution of the wrong plan" at the system level instead
  of relying on a tired reader (D22).

### 6. Readiness is counted, not self-scored

- The plan card shows a readiness checklist computed by the kernel and the
  verifier, not by the planner: checks passed out of total, open questions,
  unmapped requirements, unconfirmed assumptions, steps without a verification.
- There is no "plan accuracy %": accuracy is known only after execution.
  Readiness measures plan completeness, and the card says so explicitly.
- 100% readiness is reachable and means "all checks passed, zero open
  questions"; it never means "the outcome is guaranteed". The indicator is shown
  as gaps ("2 open questions") rather than a grade, so it stays actionable and
  does not demotivate.
- The planner cannot award itself points; only countable facts — fields
  present, mappings found, questions resolved — score.

### 7. After execution, compare with what was approved

- The result is compared with the acceptance criteria, the approved plan
  version, and the user's original words.
- A mismatch is classified: plan error (the plan was wrong), approval gap (the
  plan was right but the user approved without the relevant information), or
  execution error (the plan and approval were right, the work failed).
- Every mismatch is logged as a process lesson
  ([011](011-learning-from-failures.md)) and feeds the weekly review
  ([014](014-logging-and-weekly-review.md)); the plan template and the card
  improve from evidence, not from blame.

### 8. Limits and failure behaviour

- The system cannot force a user to read; it can shorten the decision, make the
  stakes visible, and record what was approved.
- High-risk work does not start with unresolved open questions or unconfirmed
  assumptions unless the user explicitly accepts the gap, and that acceptance is
  logged.
- Low-risk work may proceed on the one-screen card; the receipt still records
  the version and the confirmations.

### 9. Boundary

v1: goal contract, one-screen card, versioned approval and receipt,
risk-proportional comprehension questions, verifier pass, readiness checklist,
post-execution comparison. No reading-time surveillance, no learned "attention"
score, no self-assessed accuracy percentage, no gamified score of the user.

## Rationale

- The most expensive error is solving the wrong problem; it is decided at the
  goal contract, so that is where the cheapest correction belongs.
- Approval fatigue is real: fewer, structured, high-value decisions work better
  than many prompts or one unread wall of text.
- Fake precision is worse than no number: a counted readiness checklist with a
  visible denominator is auditable, while a self-assessed accuracy percentage
  invites gaming and destroys trust when it is wrong.
- 100% on a checklist is honest and motivating; 100% on an unknowable outcome is
  a promise nobody can keep.
- The approval receipt and the post-execution comparison turn "this is not what
  I wanted" into a diagnosis with evidence — plan, approval, execution — instead
  of a blame exchange.
