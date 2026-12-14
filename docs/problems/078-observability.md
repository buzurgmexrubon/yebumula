# Problem 078 — "Why did it do that?": logs without traces and no explanation path

Status: accepted
Date: 2026-12-11
Amended: 2026-12-14 — the explanation query may consult the reasoning archive as a labelled hypothesis source, never as a record (§3, with [099](099-model-reasoning-archive.md) §4)

## Problem

When an agent produces a wrong result, the first question is causal: which step,
tool or subagent produced it, on which evidence, under which rule, and why was
it accepted? The design has the records but no path from an outcome back to its
cause. [014](014-logging-and-weekly-review.md) defines one append-only event log
and weekly aggregates; [031](031-audit-trail.md) §2 adds a correlation id and an
actor chain; [024](024-epistemic-status.md) records claim status and provenance;
[057](057-decision-authority.md) records who owned a decision. None of them
defines a **trace**: the span tree of one request across steps, tools and
subagents, with duration, status, attempts and retries. And none defines an
**explanation query** that walks outcome → action → decision → rule → evidence
and returns records instead of a story.

The vacuum is filled by the model's own narrative — a plausible reconstruction
of what it thinks it did, which is exactly what
[024](024-epistemic-status.md) §6 says cannot be presented as fact. The other
substitute is worse for the opposite reason: ad-hoc prints and per-step prose
reports, which flood the context ([012](012-context-budget-and-clearing.md)) and
still do not answer "why".

## Solution

### 1. A trace over the existing correlation id

- The correlation id ([031](031-audit-trail.md) §2) is the trace id: one user
  request or task, however many steps, tools and subagents it causes.
- Spans: the task (root), plan step, tool call, check/verification, approval,
  subagent. Each span carries: span and parent id, start and end, status,
  attempt, retry count, error class ([075](075-tool-failures.md)), model id and
  version ([031](031-audit-trail.md) §2), tokens and cost
  ([020](020-cost-control.md)), effect class and target, and evidence references.
- The span model follows OpenTelemetry field semantics, so export is a transport
  question later, not a redesign.

### 2. The log is authoritative; the trace is a projection

- Span start and end are events in the one log
  ([014](014-logging-and-weekly-review.md) §3): for an effectful call the span
  start is its intent record and the span end its outcome record
  ([075](075-tool-failures.md) §3). The trace tree and its index are rebuilt
  from the log, never a second source of truth.
- Reads stay aggregated ([014](014-logging-and-weekly-review.md) §2); effectful
  calls and their spans are always recorded
  ([031](031-audit-trail.md) §1). Sampling may drop read spans, never effectful
  ones.
- A projection that cannot be rebuilt is a defect; it does not change the
  underlying record.

### 3. The explanation query walks records, not narrative

- Input: an outcome — a failed check, a rejected review, a user's "why did you
  do that?", an incident id.
- Walk: outcome → action/effect → decision
  ([057](057-decision-authority.md) §3) → rule or policy in force
  ([068](068-instruction-conflict.md), [010](010-recommendation-and-decision.md)
  §5) → evidence and its status ([024](024-epistemic-status.md)) → inputs and
  their provenance.
- Output: the chain of records with ids and hashes, plus a generated summary
  that is explicitly labeled as a summary of those records.
- Model reasoning, when archived, is attached to the walk only as an explicitly
  separated, quoted hypothesis styled as a model-supplied block
  ([032](032-severity-ui.md) §2), never as a chain node or record
  ([099](099-model-reasoning-archive.md) §4).
- A missing record is itself an answer: the decision was not recorded — a defect
  under [014](014-logging-and-weekly-review.md) §6 and
  [057](057-decision-authority.md), not an "unknown cause".

### 4. Observability is machine-written and bounded

- The agent does not narrate its steps in the conversation or write a report per
  step; the records are structured events
  ([012](012-context-budget-and-clearing.md) §2, [019](019-cross-session-memory.md)
  §5).
- Human-facing summaries and the board are projections of the trace
  ([003](003-progress-board.md), [014](014-logging-and-weekly-review.md) §3).
- Retention and size caps apply to traces as to the log
  ([014](014-logging-and-weekly-review.md) §3); traces do not become a second
  archive.
- Secrets never enter a span ([009](009-local-storage.md) §3); access to traces
  is audited as access to the log ([031](031-audit-trail.md) §4).

### 5. Signals that make the question answerable

- Per step, tool and task class ([070](070-tool-selection.md) §2): latency,
  retry rate, error class, ambiguous
  outcomes ([075](075-tool-failures.md)), gate blocks
  ([072](072-task-lifecycle.md) §6) and review rejections
  ([033](033-merge-gate.md)).
- Time-to-diagnose for an incident is measured; a rising time means the records
  are insufficient, not that the incident was complex
  ([014](014-logging-and-weekly-review.md) §4).

### 6. Failure behaviour

- Missing trace id: create one at task start; a record that still has none is
  reported as unattributable, never guessed into a trace.
- Clock skew: ordering follows the monotonic sequence
  ([031](031-audit-trail.md) §3), not wall-clock alone.
- The trace index is unavailable: the event log remains authoritative and the
  explain query degrades to log queries; it does not return an empty "no cause".
- A summary contradicts its records: the records win and the discrepancy is
  reported ([024](024-epistemic-status.md) §2).

### 7. Boundary

v1: an OpenTelemetry-compatible span schema stored locally (JSONL plus a SQLite
index), spans for task, step, tool, subagent, check and approval, and the
explain query over records. No hosted APM, no collector requirement, no learned
anomaly detection; export to an external backend is a later, separately justified
step.

## Rationale

- "Why" is a causal question; an event list and a weekly aggregate cannot answer
  it, and the model's narrative is a guess with a confident tone
  ([024](024-epistemic-status.md) §6).
- A correlation id already exists; turning it into a span tree is the cheapest
  step from records to explanation.
- Keeping the log authoritative preserves the one-truth rule and makes the trace
  disposable and rebuildable.
- Answering with records keeps the explanation auditable: every link in the
  chain has an id, a status and a hash.
- Machine-written, bounded observability is the fix for both failure modes in
  the theme: no records, and too much prose that fills the context.
