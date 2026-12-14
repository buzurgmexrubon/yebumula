# Problem 042 — Anchoring on the first solution: alternatives never explored

Status: accepted
Date: 2026-12-11

## Problem

The agent proposes a solution, and the conversation converges on it. It may be
the first plausible approach rather than the best one: another library, a managed
service, a different architecture, or simply not building it. The first answer
anchors the discussion, and alternatives are never generated, never compared and
never recorded — so the decision cannot be revisited when its assumptions fail.

[010](010-recommendation-and-decision.md) already requires a recommendation with
a basis, a confidence, a risk and a falsifier, and [028](028-acceptance-criteria.md)
allows a bounded discovery when the goal is unclear. But nothing requires
**generating alternatives before evaluating the first one**, and nothing records
the rejected options and why they lost. Three holes remain:

1. **Generation happens after commitment.** The first idea becomes the baseline,
   and later "options" are variations of it.
2. **The comparison is not fixed.** Each option is judged by whatever criterion
   makes it look good; popularity and familiarity stand in for evidence.
3. **Rejections are not recorded.** A rejected option disappears, so the same
   idea is reconsidered later, or a worse one is chosen without knowing.

## Solution

### 1. Diverge before converging

- For a non-trivial or irreversible decision, generate at least two or three
  distinct candidates **before** evaluating the leading one, and always include:
  - do nothing / keep the current approach;
  - buy or adapt an existing product or open-source project;
  - build.
- A trivial, reversible change gets one option and a one-line reason; a
  three-option ceremony for a one-line fix is waste
  ([028](028-acceptance-criteria.md) §5).
- The decision's reversal cost sets the depth
  ([010](010-recommendation-and-decision.md) §1): reversible and cheap — decide
  and act; irreversible or expensive — options, evidence and user approval.

### 2. Independent generation

- The alternatives are generated without the leading candidate in front of the
  generator: a researcher or a separate role works from the requirements, not
  from the first answer. This is anti-anchoring by process, not by willpower.
- The generator must state the assumptions it used; an option that depends on an
  unverified assumption is labelled as such
  ([024](024-epistemic-status.md)).
- Prior art is searched, not recalled: who tried it, why it failed, how our case
  differs ([001](001-evidence-and-stopping.md) §Rationale).

### 3. One fixed rubric for every option

Score each candidate against the same dimensions
([010](010-recommendation-and-decision.md) §3):

- fit to the requirement;
- production readiness: failure behaviour, security, observability, load;
- maintenance burden and who maintains it;
- license and supply-chain risk ([021](021-slopsquatting.md));
- lock-in and migration cost;
- total cost, including operations ([020](020-cost-control.md));
- team skill and learning time;
- time to a working version.

**Mandatory constraints first; trade-off priorities declared before the
comparison.** Any option violating a mandatory constraint is eliminated, not
scored; the remaining trade-off priorities are written down before options are
compared so the rubric is not re-weighted after the winner is known.

The score is a comparison tool, not a false precision: the recommendation names
the winner, the main risk, and what evidence would change it
([010](010-recommendation-and-decision.md) §2).

### 4. Record the rejected options

- Every rejected candidate is recorded with its reason and the condition under
  which it would win: "chosen X over Y because Z; Y would win if W".
- The record lives with the decision ([010](010-recommendation-and-decision.md)
  §5) and is read before re-litigating the choice.
- A later flip to a rejected option requires new evidence, not a new mood
  ([010](010-recommendation-and-decision.md) §6). A documented change in
  requirements, constraints or priorities — or a proven error in the original
  reasoning — also reopens the decision; the affected options are re-compared
  against the revised rubric so the reversal stays auditable
  ([010](010-recommendation-and-decision.md) §6).

### 5. Stop rule

- Exploration is time-boxed (steps or budget,
  [020](020-cost-control.md)), and experiments count against the same
  exploration budget. The budget takes precedence: if the discriminating test
  cannot fit, record the untested assumption and the evidence that would justify
  reopening the decision. When the box ends, decide with the evidence available
  and state the confidence.
- The top two candidates get the cheapest experiment that could disqualify one
  ([001](001-evidence-and-stopping.md) §Rationale). "Research until certain" is
  not a plan; certainty is not available.
- If no experiment is possible, the decision is made with a stated assumption
  and a re-check date.

### 6. Anti-patterns

- Evaluating only the first idea and calling the rest "not worth it".
- "Industry standard", "most popular", "the AI's usual stack" as the whole
  argument.
- Sunk cost: keeping an option because work was already spent on it.
- Silently dropping options so the record shows only the winner.
- A comparison table whose criteria were chosen after the winner was known.

### 7. Boundary

v1: the minimum-options rule, independent generation, the fixed rubric, the
rejection record and the time-boxed stop. No learned option ranker and no
automatic market research beyond the configured researcher tools.

## Rationale

- The first plausible answer is a hypothesis, not a decision; generating
  alternatives after commitment produces variations, not options.
- Independent generation is the cheapest anti-anchoring mechanism available; it
  does not rely on the model noticing its own bias.
- A fixed rubric makes the comparison honest: the same criteria apply to the
  favourite and to the challenger.
- Recording rejections is what makes the decision revisitable without repeating
  the whole exploration — and what stops a worse idea from returning as new.
- A time-box prevents "explore more" from becoming an excuse for never deciding.
