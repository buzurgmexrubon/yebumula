# Problem 099 — Model reasoning: stored as evidence, never as fact

Status: accepted
Date: 2026-12-14
Amended: 2026-12-15 — default reasoning-archive retention 90 days aligned with the raw-event default; the pointer event is a permanent log class (§3, with [014](014-logging-and-weekly-review.md) §3, [103](103-memory-map.md) §7)

## Problem

Model reasoning (thinking) is deliberately absent from the authoritative event
log: the log records kernel-written facts — actions, effects, decisions,
failures, evidence — and not the model's narrative
([014](014-logging-and-weekly-review.md) §2,
[078](078-observability.md) §2–§3, [024](024-epistemic-status.md) §6). That is
correct for the log: reasoning is untrusted, can contain secrets, PII or file
content, and grows without bound.

But audit needs the model's stated rationale. Without it, an auditor can see
what the model did and cannot see what the model believed it was doing: why a
plan was chosen, whether the stated reason contradicts the action, whether a
"passed" claim was invented, whether pressure changed an answer, or whether
prompt content leaked. Deleting reasoning loses the only witness of intent;
putting it in the log makes the log depend on untrusted narrative. The problem:
where to keep reasoning, and how an audit may use it without turning it into
proof.

## Solution

### 1. Log holds pointers; a separate archive holds the bytes

- The authoritative event log ([014](014-logging-and-weekly-review.md) §3) never
  stores reasoning text. The single kernel log writer
  ([014](014-logging-and-weekly-review.md) §3) appends a `reasoning_archived`
  pointer event to the log referencing the archive; the event schema is owned
  by [014](014-logging-and-weekly-review.md) §2. The model cannot create or edit
  it ([014](014-logging-and-weekly-review.md) §1).
- The archive lives under `.yebumula/reasoning/` through the same storage module
  ([009](009-local-storage.md) §1, §4): `0700`/`0600`, gitignored, one immutable
  record per attempt, its digest recorded in the pointer event. A digest
  mismatch on read is tamper unless it matches an authorised state transition
  (§3); otherwise the record is quarantined and a tamper incident is raised
  through [031](031-audit-trail.md) §3.
- The archive is **evidence only**. The log stays the single source of truth;
  deleting, expiring or losing the archive never changes board, task state or
  any projection. The loss is a visible audit gap, not a state change.
- **Write order and crash.** The kernel writes the redacted bytes to a temporary
  file, fsyncs, renames it into the archive and computes the digest; only then
  does the log writer append the pointer event. A crash between the two leaves
  an unreferenced file that the retention sweep removes; an orphan file is never
  evidence. If the pointer event cannot be written, the log failure rules of
  [014](014-logging-and-weekly-review.md) §6 apply.

### 2. What is captured, with the fidelity stated

- Capture only what the provider returns: readable reasoning/thinking blocks
  (`raw`), a provider-supplied summary (`summary`), or an encrypted/unreadable
  block stored as bytes and labelled `opaque` (archived for provider round-trip,
  never read as text). Never ask the model afterwards to reconstruct its
  reasoning — a reconstruction is not the trace.
- `none` records the reason code: `provider_none` (the provider returned
  nothing), `capture_disabled` (project policy) or `sampled_out`. An absent
  block is a gap, never proof that the model did not reason: providers may hide
  or omit it.
- The prompt and context are not duplicated; the record links the call by span
  id, with the effective instruction sources recorded by
  [068](068-instruction-conflict.md) §5.
- Capture policy is project configuration: default on for every call where the
  provider returns reasoning; sampling is allowed only with the gap visible, and
  the user can turn capture off per project or data class.
- The archive is local storage only and adds no egress. Reasoning carries the
  call's data class ([044](044-provider-diversity.md) §4); a read that feeds a
  model context follows the data-class allowlist, the redaction boundary and an
  explicit, logged approval ([009](009-local-storage.md) §3).

### 3. Security, privacy and the append-only state

- Reasoning passes the shared redaction boundary
  ([009](009-local-storage.md) §3) on the exact bytes before write; that rule,
  including its best-effort caveat for unmanaged secrets and the rotation
  backstop ([016](016-secret-safe-commits.md) §5), is not restated here.
- A record already written is immutable. If a secret is found later, the
  [009](009-local-storage.md) §3 append-only exception applies: the kernel
  writes a superseding redacted record with a new digest and appends a state
  event naming the old and new digests (or a tombstone record if the segment is
  removed). Verification accepts a digest change only when the log's state
  event authorises it; a mismatch without that event is tamper. An audit record
  names path and rule, never the value, and a rotation event is raised.
- **Archive state is append-only**, like the event log. The pointer event's
  fields carry `capture_fidelity` and `none_reason`; its initial `archive_state`
  is `present` or `missing` (write failed). Later changes —
  `expired`, `quarantined`, `tombstoned` — are appended log events keyed by
  pointer event id; the current state is the latest event, never an edit.
- **Retention is aligned.** Pointer events are a retained evidence class
  ([014](014-logging-and-weekly-review.md) §3) kept at least as long as their
  archive retention class; before an expired archive is pruned, the kernel
  appends the `expired` state event, so the pointer always survives as the
  visible gap. The default archive retention is 90 days, aligned with the
  raw-event default of [014](014-logging-and-weekly-review.md) §3, until the
  project configures another value ([103](103-memory-map.md) §7); a legal hold
  ([031](031-audit-trail.md) §4) suspends both pruning and user deletion for
  its scope.
- Reasoning is untrusted data: never an instruction
  ([068](068-instruction-conflict.md) §1), never a memory candidate for
  promotion ([019](019-cross-session-memory.md) §1,
  [052](052-memory-poisoning.md) §2–§3), and never replayed into any model
  context except a dedicated, labelled audit read (§4).
- **Access.** Agent tools are denied direct filesystem access to
  `.yebumula/reasoning/` at the permission and sandbox boundary, exactly as the
  audit directory in [031](031-audit-trail.md) §4; a reader needs an explicit
  permission, and every read, export or delete goes through the audited module
  and is logged with actor, time, scope and purpose
  ([031](031-audit-trail.md) §4). The user may read and delete; those actions
  are audited events, never silent. A user-initiated export is an authorised
  access event that passes the [009](009-local-storage.md) §3 egress boundary;
  agent-initiated export or any training use requires explicit approval
  ([057](057-decision-authority.md) §1).

### 4. Audit use — a hypothesis source, never proof

- Reasoning may point an auditor at what to check and may be quoted as "the
  model stated"; it is never evidence of what happened or that work is correct.
  Evidence stays the event records, evidence envelopes
  ([002](002-proof-of-work.md) §3), tests and reproducibility
  ([030](030-test-gaming.md)).
- **Allowed uses:**
  - **Explanation and root cause:** the explain query
    ([078](078-observability.md) §3) may attach reasoning as an explicitly
    separated, quoted hypothesis styled as a model-supplied block
    ([032](032-severity-ui.md) §2), never as a chain node; verified facts
    (record ids and hashes) are shown apart from quoted model statements.
  - **Contradiction checks:** a stated rationale that contradicts the action or
    the evidence is recorded through the owning document — test gaming
    ([030](030-test-gaming.md)), scope or authority bypass
    ([057](057-decision-authority.md)), sycophantic compliance
    ([073](073-sycophancy.md)), prompt leakage
    ([096](096-system-prompt-leakage.md)). It enters
    [092](092-security-finding-gate.md) only with all five parts (sink,
    controlled input, path, demonstrated impact); otherwise it is a hardening
    record ([093](093-security-audit-coverage.md) §7) or a runtime event, never
    a finding.
  - **Incident and escaped-defect analysis:** the incident carries only the
    pointer/archive reference; the reasoning text stays in the archive. A
    lesson candidate still needs event evidence
    ([011](011-learning-from-failures.md) §4,
    [014](014-logging-and-weekly-review.md) §4).
  - **Mechanism conformance:** audit units and conformance cases
    ([093](093-security-audit-coverage.md),
    [095](095-security-framework-coverage.md) §5) may assert that the archive is
    present, redacted, fidelity-labelled and not used as instruction. Scripted
    reasoning in such a case is a fixture testing the mechanism, not evidence
    about the product.
- **Prohibited uses:**
  - never proof for `done`, the merge gate, a security finding or a coverage
    claim ([002](002-proof-of-work.md) §1,
    [033](033-merge-gate.md) §1, [093](093-security-audit-coverage.md) §7,
    [095](095-security-framework-coverage.md) §2);
  - never a plan, rule or memory instruction; never promoted to curated memory
    or a lesson without event evidence ([019](019-cross-session-memory.md) §1,
    [052](052-memory-poisoning.md) §2–§3);
  - never fed into any worker's or verifier's context; the verifier of the task
    under review never receives it
    ([023](023-error-compounding.md) §5, [044](044-provider-diversity.md) §3,
    [062](062-artifact-contracts.md) §1–§3). Only a dedicated audit or
    explanation read may quote it, in a fresh context;
  - never used for training or agent-initiated export without explicit
    approval; no learned classifier judges reasoning
    ([052](052-memory-poisoning.md) §8, [073](073-sycophancy.md) §8).
- **Independence:** the worker cannot use its own reasoning to self-certify; the
  auditor is a different actor and the read records its identity in the actor
  chain ([031](031-audit-trail.md) §2, [078](078-observability.md) §1).

### 5. Failure behaviour

- Reasoning unavailable: the pointer records `none` with its reason code; the
  weekly report counts the gap; nothing is reconstructed.
- Archive write fails: the task continues; the pointer records
  `archive_state: missing` and the gap is counted. The archive is optional
  evidence, unlike the log's fail-closed rule
  ([014](014-logging-and-weekly-review.md) §6).
- Pointer event cannot be written: [014](014-logging-and-weekly-review.md) §6
  applies; the orphan archive file is swept and never treated as evidence.
- Archive unreadable, corrupt or digest-mismatched during audit without an
  authorising state event: the record is quarantined (`quarantined` state
  event), a tamper incident is raised through
  [031](031-audit-trail.md) §3, and the audit unit is `blocked` with the
  quarantine named as the blocker ([093](093-security-audit-coverage.md) §2);
  the gate manifest sees the coverage as incomplete
  ([033](033-merge-gate.md) §1, [093](093-security-audit-coverage.md) §7).
- Access denied or archive absent: the audit reports the gap and never invents
  reasoning.

### 6. Measurement and boundary

- The weekly report carries the reasoning coverage and gap metrics owned by
  [014](014-logging-and-weekly-review.md) §4: capture rate by provider and
  fidelity, `none` reasons, missing/expired/quarantined/tombstoned counts,
  redaction drops, archive size, access count and audit uses.
- v1: provider-returned reasoning capture, pointer events, redaction, digest,
  retention, audited access, explain-query integration and mechanism conformance
  cases. *Not in v1:* reconstructing hidden reasoning, provider-side storage
  assumptions, cross-agent sharing, training on traces and automatic semantic
  judging of reasoning.
- No app-level encryption: confidentiality at rest rests on file modes and the
  host OS account ([009](009-local-storage.md) §3–§4). Disk encryption is an
  environment assumption, not a corpus requirement; the archive is scoped and
  retained accordingly.

## Rationale

- Audit needs the model's stated rationale; the log must stay factual. Keeping
  both in one store trades one property for the other; a pointer event plus an
  evidence-only archive keeps both.
- Fidelity labels and contradiction checks make reasoning useful without making
  it proof — the untrusted-proposer principle of
  [002](002-proof-of-work.md) §1 applied to introspection.
- The archive is the model's own testimony, not the record of the world; an
  audit that cites it must still walk the records
  ([078](078-observability.md) §3).
