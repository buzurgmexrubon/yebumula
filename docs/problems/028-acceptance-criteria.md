# Problem 028 — Vague tasks: "improve", "fix", "optimize" need a definition of done

Status: accepted
Date: 2026-12-11

## Problem

"Improve it", "fix it", "optimize it" do not say what "done" means. Without a
definition, three things go wrong: the agent satisfies an invented or trivial
criterion and calls it success; the user cannot judge whether the work answered
the request; and verification has nothing to check. "Improve" has no direction
without a metric, "fix" has no target without the failing behaviour, and
"optimize" has no proof without a baseline.

[001](001-evidence-and-stopping.md) requires observable success criteria in the
task contract, and [015](015-plan-approval.md) requires a goal contract with
acceptance criteria before a plan is approved. But neither says how to turn a
vague verb into those criteria, what to do when the user cannot name a metric,
or how much of this a one-line task deserves. Four holes remain:

1. **The mapping from verb to criterion is missing.** The agent interprets the
   verb privately; the user finds out what was meant after the work.
2. **No baseline means no proof.** A change cannot be shown as an improvement
   if the starting behaviour was never measured.
3. **No non-goals.** Scope drifts into neighbouring cleanups that the user did
   not ask for.
4. **No proportionality.** Applying a full contract to a typo wastes the user's
   time and invites rubber-stamping.

## Solution

### 1. Done is defined before work starts

For tier 1 and above, the task contract records:

- **goal** in the user's words plus an English restatement
  ([017](017-language-contract.md));
- **baseline** — the current behaviour, measured or reproduced: a failing test,
  the error text, a timing number, a screenshot, the old output;
- **target** — one observable acceptance check per criterion, with the exact
  command or measurement that decides it;
- **guardrails** — what must not regress: existing tests, public behaviour,
  performance envelope, security properties;
- **non-goals** — what is explicitly out of scope;
- **verification owner** — the verifier or the user who checks each item
  ([023](023-error-compounding.md) §5).

The contract is written to the task record and survives `/clear`
([012](012-context-budget-and-clearing.md)). The user approves it when the work
is irreversible, expensive or genuinely ambiguous; a task arriving through a
vague verb of §2's table counts as ambiguous and needs the user to confirm the
translation before work — the agent may propose the contract, but it pauses
for confirmation rather than proceeding, even when the change looks reversible.
For other reversible low-risk work the agent may propose the contract and
proceed, but it is still recorded ([010](010-recommendation-and-decision.md)
§1).

### 2. Vague verbs have required translations

| Request | What must be established before work |
| --- | --- |
| "fix" | the failing behaviour, a reproduction, and the expected behaviour. If the repro is missing, reproducing it is the first task. |
| "improve" / "optimize" | the metric, its baseline, the target, and the guardrails. Without a metric this is not yet a task. |
| "refactor" | behaviour-preserving proof (existing tests pass, API unchanged) and the scope boundary. |
| "make it better/cleaner" | a clarification, or a bounded exploration that returns options — not a silent "done". |
| "review this" | findings and a verdict; no code changes unless asked. |

The translation is shown to the user and recorded. A private interpretation is
not a criterion.

### 3. When the user cannot name a metric

- Run a **bounded discovery**: measure the current state, propose two or three
  candidate metrics with their trade-offs, recommend one, and ask the user to
  choose. The discovery is bounded by steps or budget
  ([001](001-evidence-and-stopping.md), [020](020-cost-control.md)), and its
  output is a decision, not code.
- If the user declines to choose, use the stated conservative default —
  correctness first, then time/cost, then clarity — record it as an explicit
  assumption ([024](024-epistemic-status.md)), and proceed only if the work is
  reversible.
- Never choose the easiest metric because it is easy to pass. A criterion the
  agent picked to make its own work look done is a defect
  ([022](022-measuring-real-benefit.md) §2).

### 4. Contract lifecycle

- The contract is fixed before implementation; criteria and check commands are
  approved at the planning gate and pinned — the producer cannot edit the
  checker or expected result ([030](030-test-gaming.md) §1,
  [050](050-stop-conditions.md) §1). A change to goal, target or
  guardrails is a new approval or a re-plan, never silent drift
  ([015](015-plan-approval.md) §4). A superseded contract stays in the task
  record with its evidence; if a target changes after evidence was collected,
  the original result is reported separately from the outcome under the revised
  contract — the revision never rewrites the earlier evidence.
- Each acceptance check maps to evidence from the verifier
  ([023](023-error-compounding.md) §5). A criterion with no evidence is not
  met.
- After completion the report compares target with observed and names any
  unmet criterion; it is not hidden behind a summary
  ([001](001-evidence-and-stopping.md) §5).
- Criteria are never weakened after seeing the result. If a target turns out to
  be wrong, that is a new decision with a reason, recorded as such.

### 5. Proportionality

- **Tier 0** (typo, rename, one line): no contract form. One sentence naming
  the expected result and the check that will show it.
- **Tier 1**: the fields in §1, short.
- **Tier 2+**: the contract is the input to the plan
  ([015](015-plan-approval.md)); the plan's tasks each carry their own check
  ([004](004-small-steps.md)).
- **The tier follows reversal cost and blast radius, not line count**: a
  one-line config flag, migration or public API rename can be high-risk. The
  tier definition and its kernel computation are
  [070](070-tool-selection.md) §2; the chosen tier is stated and visible to the
  user, and uncertain classification defaults upward.
- The rule is not "a document for every task"; it is "never start with an
  undefined done". The amount of formality scales with reversal cost.

### 6. Anti-patterns

- The agent picks a criterion it can already satisfy and calls it success.
- "Looks better" or "feels faster" as acceptance
  ([022](022-measuring-real-benefit.md) §3).
- Optimizing without a baseline — improvement cannot be shown, only claimed.
- A subjective criterion with no human decision point; if a person must judge,
  that is scheduled as the verification step.
- Moving the target after the result, or reporting only the checks that passed.

### 7. Boundary

v1: deterministic contract fields, the verb-to-criterion table, bounded
discovery, assumption recording and verifier mapping. No learned intent
classifier and no automatic metric chooser.

## Rationale

- "Done" is a contract between the user and the agent, not a mood; writing it
  first is what makes the final report checkable.
- A baseline is the only thing that turns "optimized" into a measurable claim;
  without it the agent can only assert.
- Bounded discovery is cheaper than building the wrong thing, and it keeps the
  metric choice with the user rather than with the agent that benefits from an
  easy pass.
- Proportionality protects the small tasks: the rule exists to prevent
  undefined work, not to add ceremony to a typo.
