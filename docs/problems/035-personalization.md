# Problem 035 — Weekly learning about the user: systematic, approved adaptation

Status: accepted
Date: 2026-12-11

## Problem

Every user works differently: the same agent, on the same task, needs a
different level of detail, a different risk appetite, a different default model,
a different report shape. Today the weekly review
([014](014-logging-and-weekly-review.md)) reports outcomes, failures and cost,
and [019](019-cross-session-memory.md) keeps durable memory — but nothing turns
the accumulated logs, chats, approvals and corrections into **user-specific
improvements**. The agent either stays generic or adapts silently, which is
worse: an unapproved change to how it behaves is impossible to audit or undo.

The goal is not "learn the user's personality". It is: observe how this user
works, propose a small number of concrete configuration changes supported by
evidence, let the user approve them, and measure whether they helped. The
adaptation must be systematic (fixed inputs, schema and thresholds) and precise
(every proposal has evidence), never generic advice.

## Solution

### 1. Inputs, scope and consent

- The weekly job reads: the event log ([014](014-logging-and-weekly-review.md)),
  the redacted chat archive ([019](019-cross-session-memory.md)), QNA, approval
  and denial records, review/fix times, cost and quota ledgers
  ([020](020-cost-control.md), [026](026-quota-windows.md)), and tool-usage
  patterns ([029](029-tool-context.md)).
- Analysis is local, per workspace, and opt-in. No cross-user profile is built;
  raw logs, chat archives and QNA do not leave the machine
  ([009](009-local-storage.md)). Semantic pattern extraction runs on a local
  model; if a cloud model is used, only redacted derived features approved for
  the provider's data class leave, never the raw archive
  ([044](044-provider-diversity.md) §4).
- The user can mark any task, file or category as "do not learn from this"; it
  is excluded from the analysis and recorded.

### 2. Patterns with evidence, not impressions

The job looks for measurable signals, for example:

- the same correction repeated on different tasks (a format, tone, scope or
  workflow preference);
- questions asked again after an answer (a memory or explanation gap);
- recommendations rejected repeatedly in one domain (risk appetite or
  preference);
- review/fix time growing with report verbosity (a format cost);
- cost or quota patterns by task class
  ([022](022-measuring-real-benefit.md); task class:
  [070](070-tool-selection.md) §2).

Every pattern carries `N` events, the date range, a confidence statement and
redacted examples. Below a configured minimum N, the result is "insufficient
evidence" and no proposal is made. A single annoyance is not a pattern.

### 3. A fixed proposal schema

Each weekly proposal is one record with:

- id, date, workspace;
- observed pattern and evidence (N, dates, examples);
- the exact config diff proposed (old value -> new value);
- scope (this workspace only), expected benefit, risk, and what would change
  the recommendation ([010](010-recommendation-and-decision.md));
- an expiry date and a revert plan;
- the metric that will judge it after application
  ([022](022-measuring-real-benefit.md) §4).

Proposals are ordered by expected benefit and risk, and limited to a small
number per week; a wall of suggestions is not learning.

### 4. What may and may not be personalized

Allowed dimensions:

- report length, format and verbosity;
- tone and language within the language contract
  ([017](017-language-contract.md));
- default tier and explanation depth ([010](010-recommendation-and-decision.md)
  §4);
- default tool and model choices within the approved set
  ([029](029-tool-context.md));
- the ask-or-act threshold for **reversible** work
  ([010](010-recommendation-and-decision.md) §4).

Never personalized, whatever the evidence:

- the permission model and Protected Path
  ([013](013-permissions-and-approvals.md));
- secret handling and redaction ([009](009-local-storage.md));
- audit, retention and export rules ([031](031-audit-trail.md));
- review, merge and test gates ([025](025-review-burden.md),
  [030](030-test-gaming.md), [033](033-merge-gate.md));
- severity levels and danger confirmations
  ([032](032-severity-ui.md));
- approval requirements for irreversible actions.

The kernel rejects a proposal that would weaken any of these before the user
sees it; the rejection is logged.

### 5. Approval, application, evaluation

- The user approves, rejects or defers each proposal. Approval is per proposal,
  not a blanket "adapt to me".
- An approved change is written as versioned configuration with a DECISIONS
  entry, a scope and an expiry; it is visible and editable, and the previous
  value is restored by one command.
- After application the metric is measured for the expiry window. If it does
  not improve, or makes another metric worse, the change is reverted and the
  proposal is recorded as failed ([011](011-learning-from-failures.md)).
- A rejected proposal is recorded with its reason so it is not re-proposed; a
  changed answer is a new proposal, never a silent retry.

### 6. What must not happen

- Silent self-modification of prompts, config or preferences.
- Generic advice ("be more concise") without measured evidence.
- Learning from secrets, credentials, PII or a single dramatic event.
- A proposal that trades a safety gate for convenience.
- Re-proposing a rejected change without new evidence.

### 7. Failure behaviour

- Insufficient data: "insufficient evidence", no proposal
  ([022](022-measuring-real-benefit.md) §4).
- Analysis pipeline failure: the weekly report shows a visible gap; no
  proposals are produced from partial data.
- A proposal whose evidence was deleted or expired: withdrawn, not applied.
- The user disables personalization: no analysis runs, existing changes remain
  until reverted.

### 8. Boundary

v1: a fixed proposal schema, an allowlist of safe dimensions, minimum evidence,
user approval, versioned application with expiry and revert, and outcome
measurement. No learned user model, no cross-user learning, no silent
adaptation, and no automatic application of changes.

## Rationale

- The value is in a small number of evidence-backed changes the user can judge,
  not in a profile that claims to know them.
- A fixed schema and an allowlist keep the system from drifting into
  personality inference or into weakening safety for convenience.
- Approval plus expiry plus measurement makes each change an experiment with a
  way back, which is the only honest form of adaptation
  ([022](022-measuring-real-benefit.md)).
- Local, opt-in, per-workspace analysis respects the fact that the logs contain
  the user's work, not public data.
