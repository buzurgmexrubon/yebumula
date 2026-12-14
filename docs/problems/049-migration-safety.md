# Problem 049 — Database migrations: the agent changes a live database it cannot see

Status: accepted
Date: 2026-12-11

## Problem

The agent writes migrations as if the database were a blank schema derived from
the models in the code. In practice the database has history: rows written by an
older application version, columns added by hand, constraints that differ from
the repository, and a migration ledger whose last applied entry differs between
development and production. An agent-generated migration therefore fails in four
characteristic ways:

1. **It ignores existing data.** A column becomes `NOT NULL`, a type narrows, a
   column is renamed or dropped — harmless on an empty development database,
   data loss or a failed backfill in production.
2. **There is no rollback.** A forward migration is written; the `down` script is
   missing, untested, or wrong, so a failed deploy cannot be backed out.
3. **It does not match the real database state.** The migration is written
   against the assumed schema (the ORM models or another environment's dump),
   not against an introspection of the database it will run on; drift is
   discovered after apply.
4. **Ordering breaks.** Migrations generated in parallel branches share numbers
   or timestamps, depend on each other implicitly, or someone edits an
   already-applied migration; the ledger and the files disagree.

[013](013-permissions-and-approvals.md) already classifies migrations as an
irreversible effect and [047](047-planning-gate.md) puts them behind the
planning gate, but neither defines what a migration must contain or how it is
verified. [041](041-backup-restore.md) provides the restore point but not the
procedure. The database is the one artifact where "it worked in tests" is
cheapest to fake and most expensive to be wrong about.

## Solution

### 1. Real state is evidence, not assumption

- Before a migration is written or applied, the kernel collects the real state:
  a schema-only introspection dump and the applied-migration ledger from the
  target database. Where production access is unavailable, a dated dump supplied
  by the user is accepted and labelled as such; it authorizes drafting and
  rehearsal, never live apply.
- **Apply re-reads live state inside the lock.** After acquiring the target
  lock and before executing any SQL, the controlled runner re-reads the live
  schema and migration ledger and compares them with the reviewed snapshot; a
  difference aborts the apply. The lock serializes only participating runners,
  so this live re-read is also what detects out-of-band DDL during the window.
- The migration is checked against that snapshot: the ledger head must match the
  repository's expected head, and the introspected schema must match what the
  repository implies (drift check).
- Drift, an unknown ledger head, or no reachable state: the migration is
  `unverified` — it may be written as a draft, but it cannot be marked done or
  merged ([028](028-acceptance-criteria.md), [038](038-work-in-progress.md)).
- A schema diff produced by a tool is a **draft**, not the authority: it is
  reviewed and corrected, never applied blindly.

### 2. Every migration is reversible or explicitly irreversible

- Each migration ships with `up` and `down`. `down` is not a comment — it is
  executed against a disposable copy of real (or production-like) data and must
  restore the previous schema while preserving the data the `up` migrated.
- A genuinely irreversible operation (dropping a populated column, destructive
  type change) is allowed only when: it is declared irreversible in the
  migration record, a verified backup/restore point exists
  ([041](041-backup-restore.md) §4), and the user approves it explicitly
  ([013](013-permissions-and-approvals.md)).
- Forward-only engines are handled by the same rule: no `down` means the restore
  point and approval are mandatory.
- Testing `down` on a copy of real data is part of the acceptance check, not an
  optional extra ([028](028-acceptance-criteria.md)).

### 3. Data-safe change patterns

- **Expand/contract** is the default for renames, type changes and
  replacements: add the new column/table, backfill in batches, dual-write from
  the application, verify, and only then drop the old one in a later migration
  after a deprecation window.
- Backfills are batched, idempotent, resumable and rate-limited; a single
  unbounded `UPDATE` over a large table is rejected.
- Constraints (`NOT NULL`, foreign keys, unique) are added after the data
  satisfies them, and validated separately where the engine allows it.
- Destructive statements (`DROP`, `TRUNCATE`, narrowing casts, dropping indexes
  used in production) are high-risk: they need a pre-migration snapshot, row
  estimates, an explicit approval and a stated rollback path
  ([040](040-surgical-scope.md)).
- The migration is applied by the controlled runner with a scoped credential;
  the agent does not receive production DDL rights
  ([036](036-agent-as-attack-surface.md)).

### 4. Ordering and ledger integrity

- The applied-migration ledger is the source of truth for what has run; the
  files are the source of truth for what should run next.
- Every migration file carries a checksum recorded in the ledger. Editing an
  already-applied migration, duplicate identifiers, gaps, or a file the ledger
  says ran but the database does not contain: the runner stops and reports; it
  never renumbers or silently re-applies.
- Parallel branches that create migrations at the same position are a merge
  conflict, detected in CI: the later branch renumbers before merge, and
  renumbering an applied migration is forbidden.
- Apply is serialized per database (one runner at a time); a lock prevents two
  deploys from interleaving.

### 5. Apply is verified, not declared

- The acceptance check for a migration task: apply on a copy of real data, run
  the full test suite and a small data-integrity check (row counts, constraints,
  spot queries), then apply `down` and check the schema and data returned to the
  previous state. A copy of real data is sanitized or synthetic — PII/secret
  values replaced while schema, cardinality and distributions are preserved
  ([041](041-backup-restore.md) §1); a production fingerprint export contains
  schema/secret-shape parity without values.
- The exact SQL that will run is shown to the user before apply; a migration
  task with no verification step is rejected ([047](047-planning-gate.md) §3).
- After apply, the schema is introspected again and compared with the expected
  result; a mismatch is a failed task, not a warning.
- A partially applied migration (non-transactional DDL) is detected, reported
  with the exact statement, and never retried blindly
  ([001](001-evidence-and-stopping.md)).

### 6. Failure behaviour

- No state access, drift or unknown ledger: fail closed — writing a draft is
  allowed, apply is blocked. A dated user dump allows drafting and rehearsal
  only; apply requires live state re-read inside the lock, and a mismatch aborts
  it.
- Apply fails midway: stop, report the exact statement, keep the evidence, do
  not auto-retry; the next attempt starts from the diagnosed state.
- `down` fails: an incident — the restore point ([041](041-backup-restore.md))
  is the recovery path, the failure is recorded, and the migration is not
  marked done.
- Two migrations conflict: merge is blocked until renumbered and both verified.
- The migration runner is unavailable: no apply; never a direct connection as a
  fallback.

### 7. Measurement

Per period: migrations applied without a real-state check (target zero),
untested `down` scripts found in review, drift incidents, out-of-order or
checksum conflicts, data-loss incidents, failed rollbacks
([014](014-logging-and-weekly-review.md) §4,
[022](022-measuring-real-benefit.md)). These measure the guarantee, not the
agent's confidence.

### 8. Boundary

v1: real-state snapshot and drift check, checksum ledger, the expand/contract
rule, tested `down` or a declared irreversible change with a restore point,
approval for destructive changes, a controlled runner with a scoped credential,
and verification on a copy of real data. No automatic application of tool-
generated schema diffs, no auto-apply to production, no vendor-specific
online-DDL orchestration.

## Rationale

- A migration is the change where the agent's model of the world (the ORM
  models) and the world itself (the live database) diverge most often;
  introspection is the cheapest way to close that gap.
- "There is a `down` script" and "the `down` script works" are different
  claims; only execution on a copy of real data proves the second.
- Expand/contract turns the riskiest single step (alter in place) into several
  small, reversible ones, which fits the small-step model
  ([004](004-small-steps.md)).
- Ledger and checksum rules make ordering a mechanical check rather than a
  reviewer's memory.
- Fail-closed apply respects the irreversibility of the effect while still
  allowing the agent to prepare the draft.
