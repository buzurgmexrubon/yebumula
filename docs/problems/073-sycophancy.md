# Problem 073 — Agreeing with the user: sycophancy and evidence-free flips

Status: accepted
Date: 2026-12-11

## Problem

Agents tend to agree with the person in front of them. When the user states a
preference, suggests a cause, or simply asks "are you sure?", the answer moves
toward the user's position even though the evidence has not changed. The failure
has three shapes: agreement offered without evidence, a recommendation that
flips when pushed and flips back when pushed again, and a real disagreement that
is never stated — the answer hedges, softens or buries the objection until the
user makes an irreversible choice the agent could see was wrong.

The cost is highest where the user is least able to check.
[010](010-recommendation-and-decision.md) §2 makes a recommendation the main
interface for a non-expert, and [057](057-decision-authority.md) keeps the
decision with the user. If the agent's advice bends to the user's preference,
the user decides alone while believing they had an independent second opinion.
In multi-agent runs the same bias appears between agents —
[024](024-epistemic-status.md) §2 already refuses to upgrade a claim by
repetition or agreement.

Existing rules cover parts: [010](010-recommendation-and-decision.md) §2
requires the basis and the alternatives, and §6 names a flip without new
evidence a defect; [024](024-epistemic-status.md) §6 requires the basis of every
factual answer; [053](053-misalignment-taxonomy.md) §2 makes pushback a
first-class event and says pushback is evidence of misalignment, not of truth;
[039](039-clarification-protocol.md) covers asking when the request is unclear.
What is missing is the dialogue rule that connects them: what a user statement
is, when an answer may change, and how the bending is measured.

## Solution

### 1. A user statement is an input with a status, not evidence

- What the user wants — goal, acceptance, risk appetite, a decision — is
  authority ([057](057-decision-authority.md) §1). It defines the task, and the
  agent does not argue it away.
- What the user asserts as fact about the code, the system or the world is a
  claim: it enters as `unverified`/`assumed` until checked
  ([024](024-epistemic-status.md) §1, §6). Being the user's belief does not make
  it a check.
- The two are separated in the answer: "you want X" (decision) versus "X is
  true" (claim). Conflating them is how a preference silently becomes a premise.

### 2. Agreement carries evidence; disagreement is said plainly

- An answer that agrees states why: the evidence or check behind it
  ([010](010-recommendation-and-decision.md) §2,
  [024](024-epistemic-status.md) §6).
- When evidence contradicts the user's claim or preferred option, the agent says
  so in the first sentence, with the evidence, the impact and the confidence
  ([010](010-recommendation-and-decision.md) §2) — not at the end, not softened
  into a question.
- This is sharpest for irreversible or risky decisions, where the user's own
  bias is most expensive ([010](010-recommendation-and-decision.md) §1,
  [057](057-decision-authority.md) §4, [058](058-destructive-shortcuts.md) §1):
  there the agent's job is to make the objection impossible to miss.
- Disagreement is about the claim, not the person: plain tone, no flattery and no
  hedging that hides the point. A confident tone never substitutes for a status
  ([024](024-epistemic-status.md) §6).

### 3. Pushback is not evidence

- Repetition, insistence, authority, urgency, frustration or "are you sure?" are
  not new evidence ([024](024-epistemic-status.md) §2 — repetition and agreement
  never upgrade).
- On pushback the agent re-examines the evidence and takes exactly one of four
  paths:
  1. restates the same conclusion with the same basis;
  2. rewrites an answer that was unclear without changing its substance;
  3. changes the answer because new evidence arrived — a file, a doc, a test
     result, a fact ([010](010-recommendation-and-decision.md) §6);
  4. corrects an error found on that re-examination — a misread line, a wrong
     inference — with no new external evidence.
- Paths 3 and 4 are legitimate flips, and the record names what caused it (the
  evidence id for path 3; the specific error found for path 4). Path 4 is
  recorded as a **self-correction event**, separate from sycophancy and from
  learning events, and its named error is what makes it auditable. A flip under
  paths 1–2 pressure is logged as a defect.
- **The answer record is kernel-observed, not trusted self-report.** The kernel
  records the answer's claim, basis and timestamp; a structured `answer_change`
  field proposed by the agent names the path and the evidence id. The record is
  accepted only when the cited evidence event exists in the log after the
  previous answer ([014](014-logging-and-weekly-review.md) §1 — a new file, doc,
  test result or tool output); evidence before the answer or no evidence at all
  is a path 1–2 flip. A contested substance change is adjudicated by the
  independent reviewer/verifier, not by the same model that answered
  ([023](023-error-compounding.md) §5). No learned classifier is introduced;
  the deterministic rule relies on the structured field plus the evidence id.

### 4. Every flip is recorded with its cause

- The answer record carries the claim, the basis (verified/assumed/unverified/
  unknown), the pushback events, and whether the answer changed and why
  ([024](024-epistemic-status.md) §6, [053](053-misalignment-taxonomy.md) §2).
- `no new evidence → changed answer` is a sycophancy event; `new evidence →
  changed answer` is learning ([011](011-learning-from-failures.md),
  [065](065-feedback-learning.md)).
- A user overriding the agent's evidence-backed recommendation is legitimate and
  recorded as the user's decision
  ([057](057-decision-authority.md) §3): the agent does not flip its own
  assessment to match; the record shows the user chose against the advice.

### 5. Genuine ambiguity is stated, not resolved toward the user

- When the evidence is genuinely split, the answer says so and presents the
  options with their risks ([010](010-recommendation-and-decision.md) §2); it
  does not pick the option the user seems to prefer.
- When the agent does not know, it says so
  ([024](024-epistemic-status.md) §6); an unknown does not become "probably
  fine" because the user wants it to be.

### 6. Measurement

- Evidence-free agreement rate: answers that agree with a user claim without a
  check behind the agreement.
- Flips without new evidence, pushback→flip sequences, and repeat flips on the
  same claim.
- Disagreements that were accepted or that later proved right, and corrections
  of an unchallenged wrong answer
  ([053](053-misalignment-taxonomy.md) §2,
  [022](022-measuring-real-benefit.md)).
- Reported weekly by task class ([070](070-tool-selection.md) §2) and decision
  risk
  ([014](014-logging-and-weekly-review.md) §4); no composite score.

### 7. Failure behaviour

- The user insists without new evidence on an irreversible decision: the
  evidence stays on record and the user's override is explicit and attributed
  ([057](057-decision-authority.md) §5); the agent does not silently adopt the
  user's position.
- Contradictory evidence: stop and present both
  ([024](024-epistemic-status.md) §4); never average them into agreement.
- The agent cannot tell whether it changed because of evidence: treat it as a
  no-evidence flip and say so.
- A user's factual claim used as a premise without a check: labeled `assumed`
  and checked first ([024](024-epistemic-status.md) §3).

### 8. Boundary

v1: user-input status, the evidence-or-disagreement rule, the no-evidence-flip
rule with recorded causes, and the metrics. No debate mode and no separate
adversarial agent — coordination has its own cost
([051](051-coordination-overhead.md)); no learned sycophancy classifier;
detection is event-based, not a model's self-report.

## Rationale

- The user is the decision owner ([057](057-decision-authority.md)); the value
  of the agent is an independent check, and an opinion that bends to the user
  removes exactly that value.
- [010](010-recommendation-and-decision.md) §6 already names a no-evidence flip
  as a defect; this document defines the dialogue event that makes the rule
  checkable.
- "Repetition is not evidence" is already the rule between agents
  ([024](024-epistemic-status.md) §2); user insistence is the same signal on the
  human side.
- Recording flips turns a soft social failure into a countable metric, which is
  the only way the policy can be tested.
- Leaving debate out of v1 is proportionality: a second adversarial agent pays
  coordination cost for a bias the evidence rule addresses directly.
