# Problem 040 — Changing working code for no reason, and the debt of what the user cannot explain

Status: accepted
Date: 2026-12-11

## Problem

A small task should produce a small change. Instead, the agent finishes the
requested fix and also "improves" a neighbouring function, renames a variable,
reformats a file and bumps a dependency. Each of those lines is a change the user
did not ask for and may not understand — and the rule at the top of this problem
is exactly that: **the more the user does not know, the worse the project gets.**
Every unexplained change grows the surface nobody can safely modify, and the
next agent edits it again without understanding it.

The repository already says "surgical changes" in the global rules, and
[025](025-review-burden.md) asks for small diffs, [028](028-acceptance-criteria.md)
for non-goals, and [033](033-merge-gate.md) for an owner who can explain the
change. But there is no document and no mechanism for **scope containment**,
**behaviour preservation** or **comprehension as an acceptance condition**. The
result is a slow drift: working code is changed to look better, the user's
knowledge does not grow with the code, and the project becomes harder to own.

## Solution

### 1. Every changed line traces to the contract

- The task contract ([028](028-acceptance-criteria.md) §1) is the boundary: a
  changed line is either required by an acceptance check or it is out of scope.
- A problem found on the way is **recorded as a separate task**, not fixed
  inline: the found-issue queue carries the location, the evidence and the risk.
  "While I was here" is not a reason to change working code.
- Formatting-only churn, unrelated renames and opportunistic refactors are
  removed from the diff; they make review harder and the change larger
  ([025](025-review-burden.md) §1).
- A file outside the declared scope may change only with a stated reason and a
  review flag; repeated out-of-scope edits are a process failure
  ([011](011-learning-from-failures.md)).

### 2. Behaviour outside the contract must not change

- Tests covering behaviour that the task did not intend to change must stay
  green. A behaviour change outside the contract is a **finding**, not a bonus
  improvement.
- Mechanical changes — rename, format, generated code — are allowed only when
  they are inside the contract (requested, or required by an in-scope change)
  **and** proven behaviour-identical by automated proof (test suite plus an
  AST/API diff where available); they are labelled as mechanical in the
  evidence packet ([025](025-review-burden.md) §2). Unrequested mechanical
  changes go to the found-issue queue like any other drive-by.
- **Test changes are flagged, not assumed.** Modifying or deleting an existing
  test is an in-scope change needing justification and the `test-changed` flag
  ([030](030-test-gaming.md) §1); coverage of the changed hunks is reported with
  the diff, and changed code with no covering test is flagged for explicit
  reviewer attention — the guard cannot rely on tests it does not have.
- Public API, signature, config and schema changes are high-risk: they require
  explicit approval and a migration/rollback plan
  ([013](013-permissions-and-approvals.md)).
- The diff classifier checks: files and hunks outside the declared scope,
  public-interface changes, config edits, generated files, and whitespace-only
  noise.

### 3. Change budget

- Each task class ([070](070-tool-selection.md) §2) has a diff budget (files
  and lines), set in config ([025](025-review-burden.md) §1). Exceeding it
  means the task is split or
  re-planned, not that the reviewer works harder.
- A budget breach with no justification is rejected by the verifier; a justified
  breach is visible in the report. The diff budget is a required check in the
  gate manifest ([033](033-merge-gate.md) §1).

### 4. Comprehension is part of acceptance

- The owner ([033](033-merge-gate.md) §3) must be able to explain what changed,
  why, and what could break. If no owner can, the change is not accepted —
  however green the tests.
- The user receives a plain-language summary of the **behaviour** change — not a
  line-by-line diff: what is different, why, the risk, and how to revert
  ([010](010-recommendation-and-decision.md) §2).
- High-risk or behaviour-changing work requires explicit user understanding and
  approval ([013](013-permissions-and-approvals.md), [032](032-severity-ui.md));
  mechanical work gets a one-line summary and a diff link.
- **Unknown surface** is a tracked quantity: code changed without an owner who
  can explain it. It must not grow; a growing unknown surface is reported in
  the weekly review ([014](014-logging-and-weekly-review.md) §4).

### 5. Measurement

Per period, the review reports: unrelated files/hunks per task, drive-by changes
reverted or rejected, out-of-contract behaviour changes, API changes, diff-budget
breaches, and the unknown-surface count
([022](022-measuring-real-benefit.md) §1-2). The numbers are evidence for the
process, not a scoreboard for people.

### 6. Failure behaviour

- An out-of-scope change detected in review: blocked and reverted; the found
  issue goes to the queue.
- A behaviour change outside the contract: rejected until it has its own
  contract and approval.
- No owner able to explain a high-risk change: no merge
  ([033](033-merge-gate.md) §8).
- The diff classifier is unavailable: the reviewer checks manually and records
  a manual risk classification using the same high-risk criteria before any
  outage bypass is permitted; unclassified changes are blocked, and a
  manually-confirmed high-risk change still needs the human expert approval of
  [013](013-permissions-and-approvals.md) / [033](033-merge-gate.md) §4 rather
  than waiting for the classifier to recover.

### 7. Boundary

v1: contract-bound scope, the behaviour guard, the diff budget, the
comprehension statement and the unknown-surface metric. No learned scope
detector; the classifier is rule-based (paths, hunks, API/config signals).

## Rationale

- A small request that produces a large diff is a different change from the one
  that was approved; scope is part of correctness, not a style preference.
- Drive-by improvements feel productive and are the main source of
  "who changed this and why" — they belong in their own task with their own
  review.
- Behaviour outside the contract is what turns a fix into an incident; the test
  guard is cheaper than discovering it in production.
- The user's understanding is a project asset: code nobody can explain is code
  nobody can safely change, and the agent's speed makes that debt accumulate
  faster than before.
- A plain-language summary grows understanding at low cost; a line-by-line diff
  does not.
