# Problem 031 — Compliance and audit: who did what, when, and can it be proven

Status: accepted
Date: 2026-12-11
Amended: 2026-12-12 — the audit scope includes a missing-capability occurrence (§1, with [077](077-extensions.md) §1)
Amended: 2026-12-15 — the audit head checkpoint lives under `.yebumula/audit/` and the artifact store is the memory map's C2 (§3–§4, with [103](103-memory-map.md) §3 B1, C2)

## Problem

Without an audit trail, three questions cannot be answered after the fact: who
did it, when, and what exactly was done. That is not only a compliance problem —
it is also how incidents become guesswork, how a bad approval is denied later,
and how "the agent did it" replaces an explanation. A log that exists but can be
edited, has no actor identity, or cannot be exported is not evidence.

[014](014-logging-and-weekly-review.md) already establishes the append-only
event log as the single source of truth, written by the kernel, with effects,
decisions, approvals and failures. But it does not make the record
**attributable, tamper-evident, access-controlled or exportable**. Four holes
remain:

1. **No actor chain.** A record says a tool ran; it does not tie the call to a
   user, a session, a role, a model version, a subagent and the parent task.
2. **No tamper evidence.** Append-only is a file convention; anyone with write
   access can alter or delete a line.
3. **No control over the log itself.** Who may read, query or export the log is
   unspecified, and reading the log is not audited.
4. **No retention and export story.** Hot data, archive, legal hold and an
   export an auditor can verify are missing.

## Solution

### 1. Audit scope

The audit log is the [014](014-logging-and-weekly-review.md) event log, extended
with these records:

- every effectful action: write, delete, network, publish, spend, secret access;
- every decision, approval, denial and grant, including the plan manifest it
  belongs to;
- configuration changes that alter the guards: settings, hooks, agent
  definitions, tool approvals, MCP inventory changes
  ([027](027-mcp-trust.md));
- test changes ([030](030-test-gaming.md));
- a missing-capability occurrence — task id, the missing capability, what was
  done instead — the input to [077](077-extensions.md) §1's repeated-need rule;
- access to the log itself: read, query and export;
- data leaving the workspace: exports, publishes, external messages.

Read-only calls stay aggregated per attempt ([014](014-logging-and-weekly-review.md)
§2); reads of secrets, logs or sensitive data are logged individually.

### 2. Actor chain and correlation

Every record carries an actor chain, not a single label:

- user (local account identity), session id;
- agent role and instance id ([006](006-agent-organization.md));
- model id and version;
- subagent id and parent task/attempt when delegated
  ([008](008-isolation-supervision.md));
- a correlation id that ties one user request to every call it caused,
  including subagents and tools.

Human and agent actions are explicitly distinguished. There is no anonymous
effectful action: a missing actor is a denial, not an "unknown" record
([013](013-permissions-and-approvals.md) §8).

### 3. Record shape and tamper evidence

Each record contains: event id, UTC timestamp plus a monotonic sequence number,
previous-record hash, canonical JSON payload, actor chain, task/workspace, action
and effect class, target, result, approval id and evidence references. An
effectful action has an `intent` record written and fsynced before dispatch and
an `outcome` record after it that references the intent's operation id; the
order is what the hash chain proves ([075](075-tool-failures.md) §3).

- Records are chained: `hash = H(previous_hash || canonical_record)`. A
  periodic checkpoint stores the current head hash, sequence number and hash
  under `.yebumula/audit/` ([103](103-memory-map.md) §3 B1), and the last head
  is compared on verify; deletion of the
  tail after the last checkpoint is detected by the separately stored expected
  head. The checkpoint interval is recorded, and the maximum undetectable
  truncation window is one checkpoint interval — an export anchored outside
  sheds even that window.
- **Threat model, stated honestly.** Local hash chaining with a local key
  detects accidental corruption and casual manual edits. It does not stop an
  attacker running as the same OS user, who can rewrite the log, recompute the
  chain and re-sign local checkpoints; real tamper evidence needs an external
  anchor (a witness, remote append-only store or hardware key) which is out of
  v1 scope. The export and checkpoint let an outside reviewer verify against an
  anchor they hold, not against the machine alone.
- The canonical JSON encoding and signed/digest bytes are defined (sorted keys,
  no insignificant whitespace, self-referential hash/signature fields excluded
  from the digest); checkpoints and manifests use a detached digest over the
  defined bytes, never over a structure that includes its own digest.
- **Free-scope actions carry an authorization-basis reference** (policy version
  and free-scope clause, [013](013-permissions-and-approvals.md) §2) instead of
  an approval id; effectful actions outside the free scope carry their grant or
  approval id.
- **Reads of linked evidence inherit the record's access rules**: a query
  service checks authorization for the record, its evidence, derived summaries,
  indexes and archives, not only the initial record.
- `yebumula audit verify` recomputes the chain and the checkpoints. A broken
  link, a missing sequence number, a truncated tail or a checkpoint mismatch is
  reported as tampering or corruption — never repaired silently, because repair
  would erase evidence.
- Clock handling: UTC from the system clock, monotonic sequence for ordering,
  skew and clock changes recorded as their own events.
- The log stays append-only: a correction is a new record referencing the old
  one. The SQLite index remains derived and rebuildable
  ([014](014-logging-and-weekly-review.md) §3).

### 4. Access, privacy and retention

- Log files are owner-only (0600) inside a 0700 directory; the audit module is
  the only writer. **Agent tools are denied access to the audit directory** at
  the permission and sandbox boundary ([013](013-permissions-and-approvals.md),
  [060](060-capability-envelope.md) §1), so a shell or file tool cannot read or
  rewrite the log directly. A reader needs an explicit permission, and every
  read, query or export **through the audit API** is itself logged with actor,
  time range, filter and purpose; direct filesystem access by a same-user
  process is outside this control and is stated as such in the threat model (§3).
- Secrets and PII are redacted at write time; file contents are not stored, only
  hashes and artifact references ([009](009-local-storage.md) §3,
  [014](014-logging-and-weekly-review.md) §2). **Capture is minimized**: only
  approved fields are recorded, and raw evidence that must be kept lives in the
  separately access-controlled artifact store behind restricted references
  with the source's access rules, not in ordinary audit records. A secret found
  in an append-only record is removed through the audited exception in
  [009](009-local-storage.md) §3, with an audit record of the path and rule.
- Retention: hot records for a bounded window (default 90 days), then archive;
  weekly reports and checkpoints are kept indefinitely
  ([014](014-logging-and-weekly-review.md) §3). A legal hold suspends deletion
  for a named scope and is itself an audited event.
- Deletion of audit records is not a normal operation; any policy-driven
  deletion requires an explicit decision, a stated retention rule and an audit
  record of the deletion (hash and range, not content).

### 5. Export and queries

- Canonical JSONL is the storage format; an export produces JSONL or CSV plus
  the checkpoint proof for the exported range, so an auditor can verify that
  the export matches the chain.
- Queries filter by actor, time, task, effect class and approval; a query that
  returns sensitive records is itself an audited access.
- The weekly review ([014](014-logging-and-weekly-review.md) §4) reads the same
  records; no second accounting path exists.

### 6. Failure behaviour

- If the intent record of an effectful action cannot be written, the effect is
  denied — the audit trail is part of the grant
  ([014](014-logging-and-weekly-review.md) §6). If the outcome record cannot be
  written after the effect ran, the task stops before the next effect and the
  unmatched intent is reconciled on resume; no blind retry
  ([075](075-tool-failures.md) §3).
- If chain verification fails at startup, effectful work stops and the user is
  told which range is affected; read-only inspection and export remain
  available so evidence can be preserved.
- Missing actor, approval id or correlation id on an effectful record: the
  action is denied and the gap is logged as a process failure
  ([011](011-learning-from-failures.md)).

### 7. Boundary

v1: a local append-only hash-chained log with actor chains, access auditing,
retention and legal hold, verified export and a `verify` command. No external
SIEM, no blockchain, no certification claim. The design supports an audit; it
does not by itself make a user compliant with a specific regulation.

## Rationale

- An unattributable log answers "a tool ran", not "who caused it"; the actor
  chain is what makes the record usable in an incident or an audit.
- Append-only is a convention until the chain proves it; a hash chain plus
  checkpoints turns corruption or editing into a detectable event.
- Auditing access to the audit log closes the obvious gap: the person who can
  read everything without a trace is the one who can leak it.
- Export with proof lets an outside reviewer verify the record against a
  checkpoint or anchor they hold; trusting the machine alone is not claimed —
  a same-user attacker defeats local hashing, which the threat model says
  plainly.
- Fail-closed on write and no silent repair keep the guarantee meaningful.
