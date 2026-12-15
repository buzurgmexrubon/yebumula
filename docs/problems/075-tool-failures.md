# Problem 075 — A tool that fails silently: timeouts, retries and effects that may have happened

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — a local file write commits atomically before a post-edit check reads it (§3, with 001 §4, 067 §5)

## Problem

An agent calls a tool and the call fails. Two very different situations look
identical in the response: the action did not happen, or the action happened and
only the answer was lost. A timeout, a dropped connection, a gateway 5xx after
the request was delivered, or an empty reply does not prove the effect was
absent. An agent that treats every error as "nothing happened" retries a payment,
opens a second pull request, sends the email twice, or redeploys; one that treats
"no response" as success builds the next step on an effect that never landed.

The same confusion exists inside a successful response: an error printed in the
text while the exit code is 0, an empty list that means "nothing" or "the query
failed", truncated output treated as complete, a partial result reported as done.
A blocked host ([060](060-capability-envelope.md) egress deny), a quota wall
([026](026-quota-windows.md)) and a network outage all present as "the tool did
not answer", and each calls for a different response.

Existing rules cover parts: [001](001-evidence-and-stopping.md) §3 diagnoses
before a retry, [020](020-cost-control.md) §4 normalizes failure signatures,
[026](026-quota-windows.md) handles quota and bounded 429 backoff,
[050](050-stop-conditions.md) requires fresh evidence,
[071](071-test-environment-mismatch.md) covers environment fidelity, and
[024](024-epistemic-status.md) gives every claim a status. What is missing is the
**outcome taxonomy and retry safety of a single tool call**: which failures are
safe to retry, what "no answer" means, and how an effect is verified before it is
repeated.

## Solution

### 1. Every tool call has an outcome state

Assigned by the kernel from the raw result; the model's interpretation is only a
proposal ([002](002-proof-of-work.md) §1).

- **success** — the effect or read is confirmed, with evidence.
- **failed** — a definite error and no effect: connection refused before the
  request was sent, 4xx validation, authentication rejection from the remote
  server (401/403), not-found.
- **ambiguous** — the request may or may not have been applied: timeout,
  connection reset after send, gateway 5xx, partial response, no response.
  Unknown is not failed.
- **unavailable** — the tool cannot be reached or is not configured: egress deny
  ([060](060-capability-envelope.md)), missing local credential or config before
  send, exhausted billing/quota wall ([026](026-quota-windows.md)). A short
  `429` with a `Retry-After` within the configured threshold is `failed +
  transient`; an exhausted window or billing block longer than the threshold is
  `unavailable`.

### 2. Retry rules follow the outcome class

- **failed + transient** (`429` on a non-mutating call, DNS/connection errors
  before send, protocol errors guaranteed pre-transmission): bounded retry,
  default K = 3, exponential backoff with jitter; the wait is bounded by the
  reset time ([026](026-quota-windows.md)). A `5xx` after the request was sent
  is never in this class for a mutating or non-idempotent call: it is
  `ambiguous` and follows the verify-first rule below; automatic `5xx` retry is
  allowed only for pure idempotent reads.
- **failed + permanent** (4xx validation, auth, not-found, contract violation):
  no retry; fix the input or escalate
  ([039](039-clarification-protocol.md)).
- **ambiguous**: no retry until the effect is verified — read the resource back,
  query the provider by the idempotency key, or check the effect ledger. An
  immediate read-back is not proof of absence while the request may still be in
  flight or replicas are eventually consistent: `verified absent` requires
  provider-confirmed receipt by idempotency key, or a bounded grace window after
  a cool-down observation, and any retry reuses the same idempotency key.
  Verified present: treat as success. Unverifiable: stop and ask
  ([057](057-decision-authority.md)).
- **unavailable**: pause or degrade; the task is `blocked`, never green
  ([050](050-stop-conditions.md) §4).
- A repeated identical failure signature after K attempts escalates on the
  [001](001-evidence-and-stopping.md) §3 ladder; the retry cap is also a cost cap
  ([020](020-cost-control.md), [059](059-cost-runaway.md)).

### 3. Durable operation protocol

One protocol for every effectful operation, external or local; the kernel owns
it and the model cannot skip or reorder it. It is the single source of truth
for intent, outcome and recovery.

- **Intent before dispatch.** Before an effect is dispatched the kernel writes
  and synchronously fsyncs an `intent` record in the event log
  ([014](014-logging-and-weekly-review.md) §1–2,
  [031](031-audit-trail.md) §3). It carries a stable logical operation id
  (independent of the model), task and attempt, the grant or approval id it
  runs under, effect class, target, and reconciliation information: the
  provider idempotency key where one exists, the resource identifiers a
  read-back needs, the before-image hash for a file effect
  ([063](063-git-and-log.md) §2), and the compensation action for an
  irreversible effect ([058](058-destructive-shortcuts.md) §5). If the intent
  cannot be written, the effect is denied — fail closed
  ([014](014-logging-and-weekly-review.md) §6).
- **Outcome after execution.** After the call returns, the kernel appends an
  `outcome` record that references the intent's operation id: outcome state
  (success / failed / ambiguous, §1), result, duration, tokens and cost
  ([020](020-cost-control.md) §1), evidence and the commit hash or artifact
  references it produced. The outcome is never written without its intent.
- **Local file writes commit atomically.** A file effect writes to a temp file
  in the target directory, fsyncs and renames over the target, preserving mode,
  only after the content is complete; where the backend cannot do atomic
  compare-and-swap the change is staged and applied through the kernel git
  service ([067](067-stale-context.md) §5). The before-image hash is in the
  intent, the outcome records the resulting code-state hash, and the post-edit
  parse check reads only that committed state, never a partial write
  ([001](001-evidence-and-stopping.md) §4).
- **Dispatch carries the id.** Payments, messages, publishes, deploys, pull
  requests and other non-idempotent effects send the operation id as the
  provider idempotency key; the provider's dedupe is used where it exists. The
  effect ledger tracks the key's lifecycle: `in_flight` / `ambiguous` →
  `confirmed_present` or `confirmed_absent`. A second dispatch with the same
  operation id is a duplicate effect and a blocking defect only while the
  ledger state is `in_flight` or `confirmed_present`; a retry after `ambiguous`
  or `confirmed_absent` reuses the **same** operation id (provider idempotency
  key) so provider-side dedupe still works. Without an idempotency mechanism
  the effect is treated as irreversible: verify-first and require approval
  before any retry ([057](057-decision-authority.md) §4,
  [058](058-destructive-shortcuts.md) §1).
- **Recovery treats an unmatched intent as possibly executed.** On restart, a
  worker crash ([008](008-isolation-supervision.md) §3) or an interrupted call
  ([083](083-lossless-interruption.md) §4), every intent without an outcome is
  reconciled before any retry: verify by read-back or check the effect ledger,
  or, for an external effect with an idempotency key, query the same provider
  with the same key. Verified absent → safe to retry with the same operation
  id. Verified present → success. Unverifiable → stop and ask
  ([057](057-decision-authority.md)). An unmatched intent is never assumed
  absent and never replayed blindly.
- **The effect ledger is the event log.** The intent and outcome records are
  the effect ledger: they live in the same append-only event log
  ([014](014-logging-and-weekly-review.md) §3, [031](031-audit-trail.md) §3),
  not in a second store.
- **A failed outcome write is not a retroactive deny.** If the effect ran but
  its outcome record cannot be written, the task stops before the next effect,
  the incident is recorded, and the unmatched intent is reconciled on resume;
  the fail-closed deny applies to the intent write, not after the fact.

### 4. The tool result is typed

- Envelope: status (`ok`/`error`/`partial`), error class
  (transient/permanent/ambiguous), exit code, stdout/stderr references, truncated
  flag, duration, request id.
- An error in the text with exit code 0 is an error, not success; an empty result
  is `empty`, not `success`, unless the contract says empty is valid.
- Truncated or partial output is labeled and cannot satisfy a check that needs
  the full result ([050](050-stop-conditions.md) §1,
  [061](061-grounding-generated-code.md) §3).
- A tool that returns free text is wrapped by an adapter; behavior that cannot
  be typed is `unverified` ([024](024-epistemic-status.md) §1).
- No response at all is ambiguous, never success.

### 5. Misreading is measured

- Metrics: retries by cause, ambiguous outcomes, verified-before-retry rate,
  duplicate effects, misread errors (error text counted as success) and time
  spent in backoff ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md)).
- An escaped duplicate effect or a check passed on a misread result is a process
  failure: the missing check is added ([011](011-learning-from-failures.md)).

### 6. Failure behaviour

- The tool ignores the envelope: wrap it in an adapter or mark the result
  `unverified`; never assume success.
- Read-back is unavailable: the outcome stays ambiguous; an external or
  irreversible effect stops and asks, never retries blindly.
- The kernel cannot record the effect ledger: the effect is denied
  ([014](014-logging-and-weekly-review.md) §6).
- Conflicting observations (read-back says present, response says error):
  presence alone does not prove this operation produced the intended effect — a
  pre-existing resource or another actor's update can be present. Read-back
  evidence must match the intended operation and resulting state to mark
  success; if presence makes replay unsafe but cannot confirm the intended
  effect, replay is suppressed and the outcome stays `unverified`. The
  discrepancy is reported.
- A timeout on an idempotent read is safe to retry; a timeout on a write is
  ambiguous until verified.

### 7. Boundary

v1: outcome states, retry classes, idempotency keys and read-back verification,
the typed tool result and the metrics. No circuit-breaker platform, no automatic
provider failover (provider diversity is
[044](044-provider-diversity.md)) and no learned retry policy.

## Rationale

- "No answer" and "no effect" are different facts; conflating them is how agents
  double-charge, double-send and double-deploy.
- The retry decision must follow the outcome class, not the model's optimism; a
  timeout on a write is the one place where a confident guess is most expensive.
- An idempotency key makes a retry safe where the provider supports it and forces
  verification where it does not.
- A typed result stops the cheapest misread: an error message that looks like
  output, counted as success and cited as evidence.
