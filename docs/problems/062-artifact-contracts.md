# Problem 062 — Agent handoffs without a contract: silent data silos

Status: accepted
Date: 2026-12-11

## Problem

When several agents work in parallel, each produces artifacts — patches,
reports, extracted data, task results — that another agent consumes. If the
producer's output shape drifts from what the consumer expects, the mismatch is
silent: a field renamed, a type changed, an optional value missing, a schema
version difference. The consumer coerces, skips or misreads, and the error
surfaces at the end — or never. Microservice teams met this a decade ago and
answered it with schema validation and consumer-driven contract testing; agent
handoffs need the same patterns.

[037](037-multi-agent-coordination.md) fixes one goal contract and one scope per
task node, and makes conflicts structured events;
[051](051-coordination-overhead.md) makes the kernel the only router, with one
integration point and verify-once; [005](005-parallel-correctness.md) limits
parallelism to independent DAG nodes; [024](024-epistemic-status.md) gates what
downstream may consume; [031](031-audit-trail.md) records artifact authorship.
What is missing is the **artifact contract** itself: a typed, versioned,
validated, tested description of what crosses the boundary.

## Solution

### 1. Every handoff is a typed, versioned artifact

- An artifact type declares a schema: fields, types, required and optional
  members, units and identifiers, with a **schema version** (semantic version
  of the contract itself).
- Artifacts are immutable; a change to the payload produces a new **artifact
  revision** under its artifact id. "Schema version" and "artifact revision"
  are distinct terms throughout.
- Free-form prose can accompany an artifact but cannot replace it; an agent
  report without the typed artifact is not a handoff
  ([051](051-coordination-overhead.md) §1). Artifact content from another agent
  is **untrusted data** ([024](024-epistemic-status.md)), framed as data only;
  prose beside it is non-contractual, and authorship is recorded
  ([031](031-audit-trail.md) §2).
- The kernel validates the artifact when it is written against the producer's
  declared output schema and again before a consumer reads it against the
  consumer's declared input contract (including version upcasting) — the two
  checks validate different contracts, not the same one twice. The producer
  cannot bypass validation and the consumer cannot skip it.

### 2. Consumer-driven contracts

- Each role declares the input contract it requires and the output contract it
  promises.
- The consumer's contract is the test: the producer runs contract tests against
  it, and a mismatch fails at the integration boundary instead of appearing in
  the final result.
- Compatibility is checked: additive changes are backward compatible; a
  breaking change requires a new major version and a migration path.
- Contract tests are versioned with the task class
  ([070](070-tool-selection.md) §2) and run in CI.

### 3. One integration point, fail closed

- The kernel is the only router ([051](051-coordination-overhead.md) §1); there
  is no direct agent-to-agent channel.
- An invalid, missing or wrong-version artifact is rejected and the downstream
  task is blocked; there is no best-effort coercion.
- The producer re-runs under the contract or raises a conflict naming the
  contract clause and the evidence ([037](037-multi-agent-coordination.md) §2).
- An unknown schema or version is denied, never assumed.

### 4. No shared state, no last-write-wins

- Agents share no mutable state; artifacts are the only channel
  ([037](037-multi-agent-coordination.md) §3).
- Duplicate or conflicting artifacts are detected by identity and content hash.
  The integrator resolves them against the contract and external evidence, not
  by last-write-wins or a vote.
- A verified artifact is not re-verified ([051](051-coordination-overhead.md)
  §3), but its contract is still validated: verification and schema validation
  are different layers.

### 5. Failure behaviour

- Schema invalid or version unknown: reject, block downstream, report.
- Contract test fails: integration is blocked; the producer fixes the artifact
  or a new contract version is approved.
- A breaking change without a migration: rejected.
- The contract registry is unavailable: deny (fail closed).
- A consumer needs a field the contract does not promise: a new contract
  version is required, not a private assumption.

### 6. Measurement

Contract test pass rate, rejected artifacts by reason, breaking changes with and
without a migration, integration failures caused by shape mismatch, and time to
detect — a mismatch found at the end is a process failure
([014](014-logging-and-weekly-review.md) §4,
[011](011-learning-from-failures.md)).

### 7. Boundary

v1: typed versioned artifacts, a schema language, consumer-driven contract
tests, kernel validation at the boundary, fail-closed routing and a contract
registry. No learned schema inference and no free-form agent-to-agent
negotiation.

## Rationale

- Parallel agents fail silently at the seams; a schema is the cheapest seam
  check.
- Consumer-driven contracts put the requirement with the consumer and make the
  producer prove it, instead of both assuming.
- Fail-closed at the handoff localizes the error to one boundary instead of the
  final result.
- Microservice contract testing is proven; agents add non-determinism, which
  makes the contract more necessary, not less.
