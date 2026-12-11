# Problem 033 — Merging AI code without review: who understands it?

Status: accepted
Date: 2026-12-11

## Problem

When AI-written code reaches the default branch without an independent review,
the repository accumulates code nobody understands and nobody owns. Green tests
are not comprehension: a test can pass while the design, the failure behaviour
or the operational cost is wrong. The same agent that wrote the change can also
be the one that approves it, which makes the review a formality. Over time the
team cannot safely change, debug or delete what it does not understand — the
code becomes a liability that looks like an asset.

[025](025-review-burden.md) defines how a reviewable change is built (small
diffs, automation first, bounded rounds), [023](023-error-compounding.md) makes
the verifier independent, and [030](030-test-gaming.md) protects the tests. But
none of them is a **merge gate**: a rule that a change cannot enter the protected
branch without an independent approval, an owner and recorded evidence.

## Solution

### 1. Merge is a gate, not a push

- A protected branch accepts a change only through a merge request with:
  required checks passing, an independent approval, an owner and an evidence
  packet.
- The author cannot approve their own change. An agent can author; approval comes
  from a different actor — a human reviewer, or a verifier for mechanical work,
  with a human required for high-risk work (§4).
- The agent cannot push directly to a protected branch and cannot change branch
  protection, CI configuration or CODEOWNERS without an explicit approval
  ([013](013-permissions-and-approvals.md), [027](027-mcp-trust.md) §2).

### 2. Approval is tied to exact evidence

- The merge request records: author (user or agent role, model, task id),
  plan/approval id, the exact diff hash, the evidence packet
  ([025](025-review-burden.md) §1), and the checks that ran.
- The approval records the reviewer, the time and the diff hash it approved.
  Any new commit after approval invalidates it: the reviewer re-approves the new
  hash, not the memory of the old one.
- The whole record goes to the audit log ([031](031-audit-trail.md)): who
  authored, who approved, when, and under which grant.

### 3. Comprehension and ownership

- The change has a named owner — the person or role responsible for maintaining
  it after merge. If no one can own it, it does not merge.
- The reviewer must be able to explain, in the review record, what the change
  does, why it is safe, and how to roll it back. "LGTM" alone is not a review.
- The evidence packet and the PR description answer: what, why, risk, rollback,
  how it was verified ([025](025-review-burden.md) §1).
- Small diffs are what make comprehension possible; a change too large to
  explain is split ([025](025-review-burden.md) §1), not approved faster.

### 4. Risk-based review depth

- **Low-risk, mechanical** changes (formatting, generated code, a dependency
  bump with green checks) may use automated checks plus sampled human review,
  with the sampling rule declared in advance
  ([025](025-review-burden.md) §2).
- **High-risk** changes — auth, payments, data/migrations, infrastructure,
  security, secrets, public API — require a human expert approval. No agent-only
  approval, whatever the tests say.
- Dependency and tool changes follow [021](021-slopsquatting.md) and
  [027](027-mcp-trust.md); the merge gate does not replace those gates.

### 5. Bypass is explicit and audited

- An emergency bypass needs an explicit user approval, a stated reason and an
  audit record; a re-review happens within a fixed window (default 24 hours)
  and the bypass is visible in the report.
- A branch-protection or CI-config change is itself a high-risk change and is
  audited.
- Repeated bypass usage is a policy defect, reviewed like any other process
  failure ([011](011-learning-from-failures.md)), not a normal workflow.

### 6. After merge

- The change is monitored during a revert window; an incident ties back to the
  merge record and triggers a review of the gate, not only of the code.
- Metrics per period: unreviewed merges (target zero), stale approvals, review
  coverage, bypass count, changes without an owner, reverts and incidents
  linked to merges ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md)).

### 7. Failure behaviour

- Missing reviewer, owner, evidence or a required check: no merge.
- Approval for a different diff hash: rejected as stale.
- The gate or its evidence store is unavailable: fail closed — no merge.
- A reviewer cannot be found for a high-risk change: the change waits or is
  re-scoped; it is never merged on the author's word.

### 8. Boundary

v1: protected-branch enforcement, required checks, approval tied to a diff hash,
the ownership map, audit records and the bypass workflow. No learned reviewer
and no automatic approval of high-risk changes.

## Rationale

- Tests prove behaviour on the cases they cover; they do not prove that someone
  understands the design, the failure modes or the operational cost. The merge
  gate is where comprehension is required.
- Author and approver must differ, or the agent's own confidence becomes the
  only check — the exact failure the independent verifier exists to prevent
  ([023](023-error-compounding.md)).
- Approval tied to a diff hash prevents the classic drift: approve a small
  change, merge a larger one.
- Named ownership is what keeps the codebase maintainable after the author —
  human or agent — is gone.
- An audited, rare bypass keeps the gate meaningful without pretending that
  emergencies never happen.
