# Problem 091 — Experience that cannot be inherited: lessons stay with one user

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — imported packs live in `.yebumula/quarantine/` and adoption writes to the one lesson ledger `LESSONS.md`; there is no separate local ledger (§2, §4, with [103](103-memory-map.md) §3 A1, E2)

## Problem

Every user pays for the same mistakes. One project learns that a retry after a
timeout duplicates a payment, another user learns it a month later; the failure
ledger of [011](011-learning-from-failures.md) and the enforced recall of
[065](065-feedback-learning.md) keep that lesson with the user who learned it —
the personal lessons file crosses projects ([011](011-learning-from-failures.md)
§5), not users. The weekly review
([014](014-logging-and-weekly-review.md) §4-§5) produces measured lessons, and
[089](089-domain-knowledge-packs.md) shares domain facts — but no artifact
carries **what failed, for whom, under which conditions, and what catches it**
from one user to another.

Three shortcuts are wrong:

- **Sharing raw logs** leaks secrets and personal data, and most of a log is
  context that does not transfer.
- **Sharing executable bundles** installs policy: a skill is a procedure with
  effects ([077](077-extensions.md) §1), and installing one is a user action,
  never the agent's ([077](077-extensions.md) §4).
- **Importing lessons as facts** turns another environment's accident into
  local authority — the memory-poisoning path
  ([052](052-memory-poisoning.md) §1-§3). [052](052-memory-poisoning.md) §8
  allows no automatic cross-user memory; this document adds only the
  quarantined, user-initiated import of §8.

What is missing is a portable, non-executable **experience pack**: a versioned
bundle of lesson records that a user may export, publish and import, where every
lesson stays quarantined until it is adopted here and re-verified.

## Solution

### 1. What an experience pack is — and is not

- A versioned bundle of lesson records, each following
  [011](011-learning-from-failures.md) §3 (expectation, event, cause, fix, dead
  ends, verification, scope, cost) plus a guard link, an expiry and provenance.
  It is a typed, versioned artifact
  ([062](062-artifact-contracts.md) §1), not free text, and it carries a
  `schema_version` and a `pack_version`.
- **Data, never instruction or code.** A pack cannot execute, install, grant a
  capability, or change a rule; instruction-shaped content inside it is
  reported as injected ([045](045-source-trust.md) §5,
  [052](052-memory-poisoning.md) §3, [077](077-extensions.md) §4).
- **Not a skill.** A skill is a procedure the model invokes and that carries
  effects ([077](077-extensions.md) §1); a pack carries only a record of what
  failed. **No executable test code travels in a pack**: the record carries the
  verification specification (what to reproduce and what proves the fix); a
  local regression test or guard is authored here from that specification.
- **Not a domain knowledge pack.** A domain pack is domain-scoped, owned,
  eval-backed, and the one source for its domain
  ([089](089-domain-knowledge-packs.md) §1); its failure-mode catalogue says
  what can go wrong in that domain. An experience pack is environment-specific
  history from another user, has no domain owner, and is adopted per lesson.
  When both cover one failure, the domain pack is authoritative for the facts
  and the check; the experience record is evidence that the failure happens in
  practice.

### 2. Three artifacts, one lesson schema

- **Lesson record** — one failure, one record, in the lesson ledger
  `LESSONS.md` ([011](011-learning-from-failures.md) §3, §5,
  [065](065-feedback-learning.md) §1, [103](103-memory-map.md) §3 A1).
- **Weekly report** — an event-log projection, generated locally, private,
  never exported by default ([014](014-logging-and-weekly-review.md) §2-§5).
- **Experience pack** — an export of the records the user marks shareable,
  with evidence references. It uses the ledger's lesson schema, so export and
  import need no translation and cannot drift from the record; the weekly
  report is not part of that schema.
- A pack never contains logs or transcripts. Only the distilled record
  travels; the raw material stays local
  ([014](014-logging-and-weekly-review.md) §3: one event log is the source of
  truth).

### 3. Export: consent, redaction, provenance

- Export is an explicit user action. The agent may propose a record and prepare
  a draft; it never publishes ([077](077-extensions.md) §4,
  [013](013-permissions-and-approvals.md)).
- **The redaction gate runs in the kernel on the exact export bytes**, not on a
  model summary ([009](009-local-storage.md) §3,
  [016](016-secret-safe-commits.md) §1, §2, §4): secrets never leave, and a
  check that cannot complete refuses the export. The block records the path and
  the rule, never the matched value.
- Paths, hostnames, account names and customer data are replaced with
  placeholders in the draft. PII cannot be detected reliably, so the user
  reviews the redacted draft; an uncertain redaction blocks the export.
- Evidence is a content hash or a public reference; a private URL is redacted.
- Each record keeps provenance: a pseudonymous author tied to the signing key,
  the date, the environment and version scope, the evidence reference and the
  verification status at export ([045](045-source-trust.md) §4,
  [024](024-epistemic-status.md) §1).
- Sharing is opt-in per record; the default is private. The export is an
  audited event ([031](031-audit-trail.md) §1).
- A published pack cannot be recalled. A redaction miss after export is a
  rotation event ([016](016-secret-safe-commits.md) §5): local tokens or
  handles are revoked, the user is alerted to rotate the external credential,
  the local pack version is revoked and the finding is audited and counted.

### 4. Import: quarantine and per-lesson adoption

- **Import is a user action.** The agent may audit a pack the user supplied; it
  never fetches, downloads or imports one on its own
  ([077](077-extensions.md) §4, [068](068-instruction-conflict.md) §1).
- An imported pack is an untrusted source
  ([052](052-memory-poisoning.md) §1-§2). It enters the quarantine store
  `.yebumula/quarantine/` ([103](103-memory-map.md) §3 E2) with a TTL and a
  visible label; it is never part of the curated layer and never auto-promoted.
- **Adoption is per lesson and requires the user's explicit confirmation** —
  the confirmation path of [052](052-memory-poisoning.md) §2. The record is
  re-authored into the project's lesson ledger `LESSONS.md`
  ([103](103-memory-map.md) §3 A1), not copied as a file; the imported content
  is evidence, not the stored artifact
  ([089](089-domain-knowledge-packs.md) §1 applied to one lesson). The curated
  store itself is never shared or synced ([019](019-cross-session-memory.md)
  §8); adoption writes a new local record.
- An adopted record carries the source class, the pack id, the lesson id and
  the digest ([052](052-memory-poisoning.md) §1). Until it is verified here, it
  is stored as an assumption ([019](019-cross-session-memory.md) §2) and is
  **excluded from the pre-task constraints** of
  [065](065-feedback-learning.md) §2; it becomes behaviour only through a
  local guard or verification ([065](065-feedback-learning.md) §4).
- **Idempotent and atomic**: adoption is keyed by pack id, lesson id and
  digest, re-importing the same pack is a no-op, and each lesson is appended
  atomically — a crash leaves no partial record.
- A guard is never imported as trusted code: a locally authored regression test
  from the imported verification specification enters the normal review and
  merge gate ([030](030-test-gaming.md), [033](033-merge-gate.md)), and a guard
  that cannot run in this environment leaves the lesson advisory
  ([065](065-feedback-learning.md) §2).
- A record past its `expiry` is imported only into quarantine/retired state: it
  is not adopted as an active constraint until re-verified here; the expired
  status is visible and a re-verification is required before use.
- **Behaviour lives in typed fields** (a dead-end id, a guard id); free-text
  `fix` and `dead ends` remain data. The [052](052-memory-poisoning.md) §4 scan
  runs at import and at load, and imperative or override-shaped text never
  becomes a constraint.
- Conflicting lessons: the scope-matching, most recently verified lesson wins;
  an unresolved conflict is shown to the user, never averaged
  ([065](065-feedback-learning.md) §6).

### 5. Integrity and trust

- A pack carries a content hash that the importer verifies; a changed digest on
  re-import is shown as a diff and unreviewed changes are not adopted.
- A signature is optional. When present, it is verified against a publisher key
  pinned out of band at first import, the model of
  [086](086-distribution-drift.md) §1; a signature from an unknown key is
  refused. An unsigned pack carries no author authority: the hash detects
  change, not authenticity, and trust still comes from local verification.
- There is no ranking by popularity: trust comes from provenance, evidence and
  local verification, not from identity or adoption count
  ([052](052-memory-poisoning.md) §2).
- An unsupported `schema_version` is refused (fail closed). v1 imports out of
  band, so a pack is not an installed distribution artifact and needs no kind
  in the [086](086-distribution-drift.md) §2 manifest.

### 6. Measurement

- Lessons exported, adopted and rejected at verification; recurrence after
  adoption; redaction findings before and after export; imports with an
  unresolved conflict. Reported in the weekly review
  ([014](014-logging-and-weekly-review.md) §4), next to the lesson candidates
  and repeating patterns it already covers.
- A lesson that does not reduce recurrence is revised or retired/deactivated
  (kept in the append-only ledger, excluded from active recall) — never deleted
  ([014](014-logging-and-weekly-review.md) §5,
  [065](065-feedback-learning.md) §5).

### 7. Failure behaviour

- A pack whose hash does not match, or whose schema is unsupported: refused
  (fail closed).
- An unsigned pack: accepted only as untrusted, with no author authority.
- The redaction check cannot complete: the export is refused.
- Redaction uncertain, or PII suspected: the record is not exported.
- Quarantine unavailable: imported content is not persisted
  ([052](052-memory-poisoning.md) §7).
- Scope unknown: the lesson is a hypothesis without a guard and cannot block an
  action ([065](065-feedback-learning.md) §3).
- A pack contains an instruction: reported as injected content and refused
  ([045](045-source-trust.md) §5).
- A crash during adoption: the pack stays quarantined; no partial record
  exists.
- A superseded lesson: linked and kept, never deleted
  ([011](011-learning-from-failures.md) §6).
- The ledger is unavailable at import: nothing is adopted; the import is
  recorded when the ledger returns
  ([014](014-logging-and-weekly-review.md) §6).

### 8. Boundary

- v1: one lesson schema for the record and the pack; signed or hashed export of
  shareable records with kernel redaction and provenance; local, user-initiated
  import with quarantine and per-lesson adoption; idempotent adoption,
  integrity checks and metrics.
- No public registry, no automatic publishing, no automatic cross-user or
  cross-workspace memory, no popularity ranking and no recommendation engine.
- This problem amends [052](052-memory-poisoning.md) §8: v1 allows a
  quarantined, user-initiated import; it still has no automatic cross-user
  memory.

## Rationale

- Most mistakes are not new; the cost is paying for them again. A portable
  record lets a lesson be inherited without inheriting trust.
- The artifact that travels must be the distilled record, not the log: a log
  carries secrets and context that cannot be shared.
- Quarantine plus per-lesson adoption keeps the benefit of experience and the
  rules of memory poisoning: data, provenance, verification, no auto-promotion.
- Keeping the experience pack separate from a skill and from a domain pack
  keeps each trust model intact: facts for what is true, experience for what
  failed, skills for what to run.
