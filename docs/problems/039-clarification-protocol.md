# Problem 039 — Talking to the agent: unclear requests and repeated commands

Status: accepted
Date: 2026-12-11

## Problem

A common failure is not in the code but in the conversation: the problem is
never clarified, too little information is given, and the same command is issued
again and again. The agent either executes the literal words (building the wrong
thing) or turns into an interrogation (asking everything, teaching the user to
avoid it). Both waste work and trust: the user keeps re-commanding because the
result missed the point, and the agent keeps re-doing because it never learned
what the point was.

[028](028-acceptance-criteria.md) requires a definition of done and
[015](015-plan-approval.md) a goal contract, but both assume the information is
already on the table. [010](010-recommendation-and-decision.md) gives an
ask-or-act threshold, but not a clarification protocol. Three gaps remain:

1. **No sufficiency check.** Nothing distinguishes "enough to act safely" from
   "missing a fact that changes the outcome".
2. **No question discipline.** Questions are open-ended, repeated, or too many;
   the user's answer is not recorded, so it is asked again next session.
3. **No repeat detection.** The same command is executed again instead of
   diagnosing why the first result did not satisfy the user.

## Solution

### 1. Check sufficiency before acting

Before work, the agent checks five things: the goal, the current behaviour, the
expected outcome, the constraints, and how the result will be accepted
([028](028-acceptance-criteria.md) §1).

- If all five are clear enough and the work is reversible, act; state any
  assumption explicitly ([024](024-epistemic-status.md) §2).
- If a missing fact would change the outcome, or the action is irreversible,
  clarify — do not guess ([010](010-recommendation-and-decision.md) §1).
- "Enough" is proportional: a typo needs one sentence; a migration needs the
  contract.

### 2. Ask few, targeted questions

- At most three questions per round, each with: the recommended answer, the
  reason, and what changes depending on the answer
  ([010](010-recommendation-and-decision.md) §2).
- One round, then a proposed contract. If the answers are still thin, propose
  the contract with the assumptions marked and the open questions listed; the
  user can correct a draft faster than answering an open list.
- Never ask what is already recorded: check QNA, STATUS, DECISIONS and project
  memory first ([019](019-cross-session-memory.md)).
- A question the user cannot answer is replaced by the cheapest check (read the
  file, run the test, look up the docs)
  ([001](001-evidence-and-stopping.md) §4).

### 3. Detect repeated commands

- When a request repeats an earlier one — the same goal, the same wording or a
  near-duplicate — the agent does not blindly execute it again. It checks the
  prior attempt and its result, then responds with what is missing: the failed
  assumption, the unverified part, or the contract that was never agreed.
- The repeat is logged as a signal: a repeated command is evidence that the
  first round failed, not that the user is impatient
  ([011](011-learning-from-failures.md)).
- The agent asks one concrete question: "what should be different this time?"
  and records the answer.
- A repeated command after a rejected recommendation is different from a failed
  attempt: when the user explicitly overrides the agent's recommendation, the
  override is recorded and executed (with one stated warning for irreversible
  actions), not refused as a repeat. When the agent's own attempt failed, the
  approach changes — a new solution, diagnosis, environment or order, the layer
  of [001](001-evidence-and-stopping.md) §3.

### 4. The clarification is recorded

- Answers to clarifying questions go into the task contract and, when they are
  durable preferences or decisions, into DECISIONS/QNA
  ([019](019-cross-session-memory.md)).
- A later session does not ask the same question; it reads the record.
- The user can say "stop asking this" and the exception is recorded like any
  other decision.

### 5. A task template for the user

A short template makes the first message sufficient more often:

- goal, in one sentence;
- current behaviour (what happens now, with an example or an error);
- expected behaviour;
- constraints (what must not change, stack, deadline);
- examples and non-goals;
- how completion will be checked.

The template is a suggestion, not a form the user must fill. A rough request is
still accepted; the agent's job is to turn it into a contract with the least
friction ([028](028-acceptance-criteria.md) §3).

### 6. Failure behaviour

- No answer after one round: if the work is reversible, proceed with the stated
  assumptions and a clear "assumed" label; otherwise stop and wait.
- Clarification would exceed the question limit: propose the contract instead of
  asking more.
- The same question is asked twice within a task: that is a defect; the record
  is checked and the gap fixed.
- A repeated command that still lacks the missing fact: the agent reports what
  is missing and does not execute.

### 7. Boundary

v1: the sufficiency checklist, the three-question limit, the one-round contract
proposal, repeat detection, and the template. No learned intent classifier and
no automatic rewriting of the user's request beyond the visible contract
proposal.

## Rationale

- Most wasted work is decided before the first line of code: the agent acted on
  an interpretation nobody confirmed.
- Few targeted questions with a recommendation cost the user less than a long
  open list, and they keep the agent from becoming an interrogation.
- A repeated command is diagnostic data; executing it again hides the failed
  assumption that caused the repetition.
- Recording the answers is what stops the same clarification from being asked in
  every session.
- A template improves the input without requiring the user to learn a new
  process; the agent still meets a rough request with a draft contract.
