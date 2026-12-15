# Problem 041 — No backup, no restore: losing data that cannot be rebuilt

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — the backup scope follows the memory-map classes: curated memory at its resolved root (not inside `.yebumula/`), project state directories, and the forget records that a restore re-applies (§1, §4, with [103](103-memory-map.md) §1, §3, §7)

## Problem

Data loss does not announce itself. A wrong delete, a migration that runs
twice, a corrupted SQLite index, a disk that dies, a user who edits the wrong
file — any of these can remove state that took weeks to build: project memory,
decisions, the audit log, databases, artifacts. Without a backup the loss is
permanent; with an untested backup it is merely delayed, because the one time a
restore is attempted it fails.

[009](009-local-storage.md) defines where state lives, [031](031-audit-trail.md)
defines retention and legal hold, [013](013-permissions-and-approvals.md) makes
deletion reversible with checkpoints and trash, and
[034](034-update-policy.md) requires a rollback plan for updates. None of these
is a backup policy. Three holes remain:

1. **No scope.** Nobody has listed what must survive a disk loss, and code in
   git is not a backup of state, memory, databases or artifacts.
2. **No targets.** There is no RPO (how much may be lost) or RTO (how long
   restore may take) per data class, so "backup" means whatever happened.
3. **No proof.** A backup that has never been restored is a hope; an integrity
   check that has never failed has never been tested.

## Solution

### 1. What is backed up

- Project state `.yebumula/`: the event log and transcripts, artifacts and
  evidence, reasoning archive, weekly reports, quarantine, drafts, and local
  operational state ([103](103-memory-map.md) §3).
- Curated memory at its resolved root — `.claude/` when the host injects
  memory, otherwise `.yebumula/memory/` — plus the user-level personal lessons
  file when the user enables it ([019](019-cross-session-memory.md) §1,
  [103](103-memory-map.md) §3). Curated memory is not backed up through
  `.yebumula/` when it lives in `.claude/`.
- The audit log and its checkpoints ([031](031-audit-trail.md)). A restore
  re-applies the permanent forget records from [103](103-memory-map.md) §7, so
  an older backup cannot resurrect forgotten data.
- Databases and their migrations.
- Artifacts that cannot be regenerated cheaply (build outputs only if
  reproducible is false).
- Code is already in git; git is not a substitute for the state above.
- **Secrets are not backed up as values.** A backup stores references and an
  encrypted secret bundle only if the user explicitly configures it; otherwise
  secrets are re-provisioned from the keychain/manager on restore
  ([009](009-local-storage.md)).

### 2. RPO and RTO per data class

| Data class | RPO (max loss) | RTO (max restore time) |
| --- | --- | --- |
| project state / memory | 24 hours | 1 hour |
| audit log | 24 hours | 4 hours |
| database | depends on writes; default 24 hours | 1 hour |
| configuration | on every change | minutes |
| artifacts | per policy | per policy |

The targets live in config, are shown with the last successful backup and
restore, and are reviewed in the weekly report
([014](014-logging-and-weekly-review.md) §4).

### 3. 3-2-1 and encryption

- Three copies, on two media or locations, and **at least one copy in an
  independent offsite failure domain**; an immutable copy on the same machine
  does not survive disk death or theft. Immutability is a separate property
  (write-once/object-lock where available): it protects against modification or
  deletion, not against loss of the site.
- Backups are versioned with concrete retention tiers, configurable per data
  class: default 7 daily, 4 weekly and 6 monthly snapshots, kept long enough to
  recover from a slow corruption, not only from the latest mistake. Pruning
  starts before the storage quota is reached; a legal hold from
  [031](031-audit-trail.md) suspends pruning for the held scope.
- Encryption at rest and in transit; access is restricted and audited like any
  other sensitive read ([031](031-audit-trail.md) §4).
- Retention follows [031](031-audit-trail.md): the audit archive is kept; a
  legal hold suspends deletion.

### 4. Restore is the test

- Every backup produces a manifest with sizes and checksums.
- A scheduled **restore drill** restores the latest backup to a temporary
  location, verifies checksums, opens the database/index and runs a small
  read-only check against it.
- A backup is counted as successful only after a restore drill passes; the
  report shows the last successful restore, not the last upload.
- **Recovery evidence is defined by effect class**: which resources the restore
  covers, whether they existed before with their metadata, the freshness of the
  recovery point, reachable retention, and a verified restore drill for that
  class. A hash or a snapshot reference alone is not recovery evidence; a
  production operation obtains a verified attestation for its exact resources,
  recovery point and acceptable loss window ([058](058-destructive-shortcuts.md)
  §5).
- A failed drill is an incident: it is investigated, the backup is not trusted,
  and the next run is not marked green until the cause is fixed.

### 5. Failure behaviour

- A missed backup window or a failed upload is a visible alert, never a silent
  skip; the next report shows the gap.
- Offsite unavailable: local backups continue, the gap is reported, and the
  RPO is marked at risk.
- Restore failure: stop relying on that backup set; preserve the evidence;
  escalate; do not overwrite the only remaining copy with a "fixed" one.
- **Project transfer to a clean host** is a restore: export the compiled state
  archive (`.yebumula/` log/evidence/artifacts, curated memory, config, signed
  checkpoints), import it, verify hashes and audit chain, reconcile quarantine
  and supersession from the log, and locate git objects by clone/remote; a
  partial transfer is reported missing, never silently reassembled.
- Backup access failure (credentials/keys): fail closed for the backup job and
  report; never fall back to an unencrypted copy.

### 6. Boundary

v1: scheduled local plus offsite versioned backups, manifests/checksums,
automated restore drills, RPO/RTO config, alerts and reporting. No
vendor-specific disaster-recovery orchestration, no backup of secret values by
default, and no claim that a backup is valid without a restore.

## Rationale

- State, memory and the audit log are the parts that cannot be regenerated from
  code; a git remote does not protect them.
- RPO/RTO turn "we have backups" into a measurable promise the user can check.
- 3-2-1 plus versioning covers the two different failures: a lost location and
  a corrupted history.
- An untested restore is the most common false sense of safety; the drill is
  cheap and it is the only real proof.
- Keeping secrets out of the default backup removes a second copy of the most
  dangerous data.
