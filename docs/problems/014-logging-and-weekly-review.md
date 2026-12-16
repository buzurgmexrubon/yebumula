# Problem 014 — Systematic logging and weekly learning

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — use events for real-use proof (§2, with [022](022-measuring-real-benefit.md) §8)
Amended: 2026-12-12 — eval events for the eval protocol (§2, with [022](022-measuring-real-benefit.md) §5)
Amended: 2026-12-12 — the weekly report covers open cleanup debts (§4, with [019](019-cross-session-memory.md) §4)
Amended: 2026-12-14 — the weekly report includes framework coverage state, conformance failures and edition review (§4, with [095](095-security-framework-coverage.md) §5–§7)
Amended: 2026-12-14 — model reasoning is not stored in the event log; the log carries only a pointer event to a separate evidence-only archive (§2); the weekly report covers reasoning coverage and gaps (§4, with [099](099-model-reasoning-archive.md) §1, §6)
Amended: 2026-12-15 — the weekly report covers parse-check coverage and skips (§4, with [001](001-evidence-and-stopping.md) §4)
Amended: 2026-12-15 — the weekly report covers control-surface metrics and interface defect classes (§4, with [100](100-control-surface.md) §7, [101](101-interface-quality.md) §8)
Amended: 2026-12-15 — clearing events and resume observations added to the event schema and retention; the weekly report covers clearing quality and proposed clearing-policy revisions (§2–§4, with [012](012-context-budget-and-clearing.md) §7)
Amended: 2026-12-15 — weekly reports live in `.yebumula/reports/`; the permanent event classes name reasoning pointers, questions and answers, and forget records; store paths follow the memory map (§3–§4, with [103](103-memory-map.md) §3, §7)
Amended: 2026-12-16 — the weekly report covers the threat-model and attack-technique catalog state, source triage and red-team case results (§4, with [106](106-threat-model-and-attack-catalog.md) §4, §6)

## Problem

An agent improves only if its behaviour is recorded and reviewed. A failure that
is not written down at the moment it happens is reconstructed later from memory
— and memory is exactly what failed. Raw logs without a review cadence are
noise: nobody reads them, the same mistakes repeat, and cost grows silently.
Conversely, logging everything — every read, every token — drowns the signal,
inflates storage and risks leaking content. The problem: what must be logged,
who writes it, how it is queried, how a weekly review turns it into correct
lessons, and what happens when logging itself fails.

## Solution

### 1. The kernel writes the log; the model cannot omit or edit it

- The kernel appends one structured record per decision, approval or denial,
  and failure, at the tool boundary, and the use event at task close
  ([022](022-measuring-real-benefit.md) §8). An effectful action gets two
  records — an `intent` before dispatch and an `outcome` after it — under the
  durable operation protocol ([075](075-tool-failures.md) §3).
- The model can read the log but not write to it; self-reported results are not
  evidence ([001](001-evidence-and-stopping.md),
  [011](011-learning-from-failures.md)).
- Storage is append-only: no update or delete path; a correction is a new
  record.

### 2. Log what carries learning value

- Full records for effectful actions (write, delete, network, publish, spend,
  secrets), decisions, approvals, denials and grants
  ([013](013-permissions-and-approvals.md)), and failures with their first
  signal.
- Read-only calls are aggregated per attempt — which files, how many, what
  result — not logged one by one by default.
- **One event schema, owned here.** Every record carries a `schema_version`,
  immutable `event id`, monotonic sequence number, timestamp (UTC wall-clock;
  monotonic ordering), workspace/project/task/attempt ids, actor (role and
  model), action, effect class and target, result, duration, tokens and cost,
  error kind, artifact/evidence references, and the grant or approval it ran
  under. A decision event also carries its authority source, policy version and
  evidence refs; an effect intent carries its decision/grant id. For an effect,
  the intent record carries the operation id, grant and reconciliation
  information, and the outcome record carries the result and evidence
  ([075](075-tool-failures.md) §3). Clock and interval definitions are fixed
  here: deadlines and quota windows use absolute UTC timestamps; active
  durations use the monotonic clock; provider backoff waits count toward
  wall-clock deadlines but not tokens.
- File contents are not logged; artifact references or hashes are. Secrets are
  redacted at write time ([009](009-local-storage.md) §3).
- Model reasoning is not stored in the event log; the kernel log writer appends
  a `reasoning_archived` pointer event referencing the separate evidence-only
  archive ([099](099-model-reasoning-archive.md) §1) with: trace/span id, task
  and attempt ids, model id and version, provider, `capture_fidelity`
  (`raw`/`summary`/`opaque`/`none`), `none_reason` when `none`, initial
  `archive_state` (`present`/`missing`), redacted-byte digest, token count,
  archive reference, redaction result and retention class. Later archive state
  changes are appended events keyed by pointer event id
  ([099](099-model-reasoning-archive.md) §3).
- Use events for real-use proof ([022](022-measuring-real-benefit.md) §8): one
  per attempt and feature, with feature id and version, project identity,
  outcome (`success`/`failed`/`defect`), the element ids the accepted change
  relied on, defect link and evidence reference. A post-close defect is a new
  supersede event referencing the original; no event is edited.
- Eval events for the eval protocol ([022](022-measuring-real-benefit.md) §5):
  one per eval and case, carrying the eval set id and version, both arm
  identities, model and settings, judge votes with the dissent, and the
  metric; the field list is owned there.
- Clearing events for [012](012-context-budget-and-clearing.md) §7: one per
  checkpoint and one per clear, carrying the trigger kind (task boundary,
  fraction, quality signal, emergency reserve, or a user-commanded clear after
  a nudge with that provenance), the tokens and window fraction at the
  trigger, the effective threshold, and the model id and version; the project
  and task class come from the schema above. One resume-observation event per
  resumed session is derived by the kernel from that session's log —
  checkpoint fields loaded and used, re-reads, re-asked questions, repeated
  edits, lost-work incidents and their evidence references. `012` §7 defines
  their meaning; the fields are owned here.

### 3. One event log is the source of truth

- The event log is the single append-only source **within its retention
  window**, backed by signed snapshots. The board ([002](002-proof-of-work.md),
  D18), the attempt ledger (D16), weekly reports and lessons are projections
  rebuilt from it and from the snapshots.
- Format: append-only JSONL — one event per line — in daily files under
  `.yebumula/logs/`. A SQLite index is derived from the log and rebuildable; it
  is never authoritative. **One writer protocol**: a single kernel log writer
  (file lock for any other process) appends with `O_APPEND` + fsync; each
  record is framed with a checksum; a torn/truncated tail record is quarantined
  and reported on replay, never parsed as valid; the committed replay cut is
  the last complete checksummed record.
- Retention: raw events for a bounded window (default 90 days, configurable);
  weekly reports are kept indefinitely under `.yebumula/reports/`
  ([103](103-memory-map.md) §3). Expiry is a separate, audited **compaction**,
  not a delete path: before raw events leave the window the kernel writes a
  compacted signed snapshot of the projections (board, attempt ledger,
  metrics) and keeps permanently the event classes that lessons,
  clearing-policy revisions ([012](012-context-budget-and-clearing.md) §7),
  use events, eval events, question and answer records
  ([088](088-question-interface.md) §3), reasoning pointer events
  ([099](099-model-reasoning-archive.md) §3), guard, approval and configuration
  changes, and forget records ([103](103-memory-map.md) §7) reference
  ([022](022-measuring-real-benefit.md) §5, §8), so evidence links do not
  dangle. Rotation and a size cap are part of the log module.

### 4. Weekly review is a scheduled job with an owner

- The kernel schedules a weekly run (ISO week, local time); the same job is
  available manually as `yebumula weekly`. A missed week is folded into the next
  run, not lost.
- The report covers: outcomes; failures by the six kinds
  ([011](011-learning-from-failures.md)); repeating patterns; cost and duration;
  plan defects (effects outside the manifest, [013](013-permissions-and-approvals.md));
  approval and denial events; open cleanup debts
  ([019](019-cross-session-memory.md) §4); framework coverage state,
  conformance failures and framework edition review
  ([095](095-security-framework-coverage.md) §5–§7); threat-model and
  attack-technique catalog state — pinned source review, new sources triaged,
  techniques by state and without a case, failing red-team cases
  ([106](106-threat-model-and-attack-catalog.md) §4–§6) — threat-model and
  catalog versions, in-scope counts, examined/`not_applicable`/`deferred`/
  `blocked`, techniques without a case, owners, overdue reviews and expired
  waivers; reasoning archive coverage
  and gaps — capture rate by provider and fidelity, `none` reasons,
  missing/expired/quarantined/tombstoned counts, redaction drops, archive size,
  access count and audit uses ([099](099-model-reasoning-archive.md) §6);
  parse-check coverage and skips — checker-unavailable blocks, skips by file
  type (`missing` versus `not_applicable`) and the late syntax failures they
  caused at build/test ([001](001-evidence-and-stopping.md) §4); control-surface
  metrics — commands by surface and outcome, user edits and undo,
  stop/pause/cancel/stop-all and reconciliation results, stale periods and
  reconnects, idempotency hits, unauthorized attempts, and log-to-display and
  click-to-record latency ([100](100-control-surface.md) §7); interface defect
  classes — dead end, misleading state, silent failure, lost input, latency
  breach, accessibility failure, missing localisation
  ([101](101-interface-quality.md) §8); clearing quality — clears by trigger
  kind and context fraction, the first quality signal before the clear and
  tokens spent after it, post-clear rework and lost-work incidents, checkpoint
  completeness and missing measurements, split by project, model version and
  task class, with any proposed clearing-policy revision and its evidence
  ([012](012-context-budget-and-clearing.md) §7); and lesson candidates.
- Every lesson candidate links to the events that justify it — no evidence, no
  lesson.

### 5. Lessons are hypotheses with a measured effect

- A lesson states its kind, expectation, first signal, cause, scope and version,
  and cost ([011](011-learning-from-failures.md)); it is applied to rules or
  config, or recorded in REMOVED when it describes an abandoned approach.
- Its effect is measured: recurrence of the same failure before and after. A
  lesson that does not reduce recurrence is revised or removed. Lessons are not
  accumulated as decoration.
- The weekly review deduplicates by event id/episode and records the coverage
  window (which events were included, exclusions, published window), so a
  duplicated correction is not counted twice. It ends with one human decision
  point: approve, revise or reject the proposed lessons and clearing-policy
  revisions ([012](012-context-budget-and-clearing.md) §7).

### 6. Failure behaviour

- If the intent record of an effectful action cannot be written, the action is
  denied — fail closed. The audit trail is part of the grant
  ([013](013-permissions-and-approvals.md)). If the outcome record cannot be
  written after the effect ran, the task stops before the next effect and the
  unmatched intent is reconciled on resume; this is not a retroactive deny
  ([075](075-tool-failures.md) §3).
- If a read-only aggregation cannot be written, the task continues with a
  visible warning and a gap record.
- **Degraded mode when the authoritative ledger fails during a run**: new
  effectful work stops immediately (no unlogged effect), read-only work may
  continue, transitions attempted during the outage are refused and reconciled
  from the last committed cut when the log returns; nothing unrecorded is
  assumed applied.
- A log write error is itself recorded once the log is available again.

### 7. Boundary

v1: kernel-written JSONL event log, a derivable SQLite index, a scheduled and
manual weekly report, evidence-linked lesson proposals, retention and rotation,
and redaction. No external observability backend, no telemetry export by
default, and no learned anomaly detector.

## Rationale

- Failures must be recorded when they happen; self-reporting and later
  reconstruction are unreliable.
- Aggregating reads keeps the log small enough to review while preserving every
  effect and decision that carries learning value.
- One source of truth prevents the board, reports and lessons from drifting
  apart.
- A scheduled review with a single weekly human decision point is what turns
  logs into applied lessons instead of an archive nobody reads.
- Measuring recurrence is the only way to know a lesson is correct; otherwise
  the agent learns wrong rules with confidence.
