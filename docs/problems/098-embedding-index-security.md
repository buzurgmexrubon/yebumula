# Problem 098 — Embeddings are deferred; their security contract is missing

Status: accepted
Date: 2026-12-14
Amended: 2026-12-15 — the embedding index home `.yebumula/index/embeddings/` and its derived class are fixed by the memory map (§2, with [103](103-memory-map.md) §3 D2)

## Problem

Embeddings are disabled in v1 and are enabled only if a measured gap demands
it ([019](019-cross-session-memory.md) §8), while
[063](063-git-and-log.md) §6 states that a vector store is derived, rebuildable
and never authoritative. That leaves the security rules for the day embeddings
are enabled unwritten: a poisoned document can be embedded and retrieved with
high similarity, a query can cross workspace or permission boundaries, an
embedding is a derivative of confidential text that can leak through storage
or inversion, a stale index can return a superseded design, and a cloud
embedding provider can receive content the task's data class forbids.

The existing controls give the pieces: [052](052-memory-poisoning.md) owns the
memory write path and quarantine, [009](009-local-storage.md) §3 the redaction
boundary, [044](044-provider-diversity.md) §4 and
[082](082-local-models.md) §5 the data class and locality, and
[022](022-measuring-real-benefit.md) §5 the eval protocol. What is missing is
the **embedding index contract** (OWASP LLM08).

## Solution

### 1. Embeddings stay off until a measured gap passes the gate

- Embeddings are disabled by default. Enabling them is a feature change with a
  proposal: the measured retrieval gap against the FTS baseline of
  [019](019-cross-session-memory.md) §8, the corpus and eval set
  ([022](022-measuring-real-benefit.md) §5), the embedding provider (local or
  cloud), the data classes involved and the cost. The user approves it
  ([015](015-plan-approval.md), [010](010-recommendation-and-decision.md));
  the model does not enable a provider or download a model on its own
  ([082](082-local-models.md) §2).
- The index serves search, recall and memory only — never state, undo or
  proof ([063](063-git-and-log.md) §6). Failure to retrieve never changes a
  task's state.
- Enabling embeddings is a new index **generation** with a recorded id,
  model and version, chunker version and parameters
  ([031](031-audit-trail.md) §3). A different embedding model or chunker is a
  new generation, never mixed into the old index.

### 2. Data and access boundary

- Embedding input passes the [009](009-local-storage.md) §3 redaction
  boundary first: secrets never become embeddings. PII and confidential data
  follow [044](044-provider-diversity.md) §4 and
  [082](082-local-models.md) §5 — a non-egress class is embedded locally or
  the task is blocked, never sent to an unapproved cloud provider.
- The index is partitioned by workspace and project. A query is filtered by
  the partition at write and read time; cross-workspace and cross-user
  retrieval is denied and raises a security finding. A project delete deletes
  its partition; retention follows [009](009-local-storage.md) §4 and
  [041](041-backup-restore.md) §4.
- Every chunk carries the source's identity, content hash, time, source class
  and permission/classification; retrieval filters by the caller's task
  scope. Embedding a document does not make it readable to a caller who
  could not read the source — an access-control bypass through embedding is a
  finding, not a search result.
- Embeddings are treated as **sensitive derivative data**: they can expose
  content through similarity, storage or inversion. They live in their own
  derived index directory `.yebumula/index/embeddings/`
  ([103](103-memory-map.md) §3 D2) in project state with the same 0700/0600
  and access rules ([009](009-local-storage.md) §4) — not in the curated
  memory files — are never logged in full, are not exported to an untrusted
  host and follow the backup rules of [041](041-backup-restore.md). No claim is
  made that an embedding cannot be inverted; the data boundary, not
  non-invertibility, is the control.

### 3. Poisoning and provenance

- The memory/index write path is the single module of
  [052](052-memory-poisoning.md) §1; the model cannot write directly to the
  index. Untrusted content — fetched pages, repository text, tool output, a
  third-party agent — is embedded only as untrusted, never promoted by
  similarity or repetition ([052](052-memory-poisoning.md) §2–§3).
- Every retrieval result shows its source, time, source class and status.
  Curated memory overrides an archive or index hit
  ([019](019-cross-session-memory.md) §1); a superseded record is marked and
  excluded from default retrieval, so staleness keeps its provenance failure
  ([019](019-cross-session-memory.md) Evidence).
- Ranking never changes status: a high-similarity untrusted chunk stays
  untrusted; promotion requires the verification of
  [052](052-memory-poisoning.md) §2 or user confirmation. A poisoned chunk
  cannot carry an instruction ([052](052-memory-poisoning.md) §3).
- The index is derived from the authoritative log and curated memory
  ([063](063-git-and-log.md) §6): stale or corrupt entries are rebuilt, and a
  rebuild never reads state from the index. A deletion in the source is
  propagated to its chunks; a failed propagation is reported, not hidden.

### 4. Provider, freshness and fallback

- The embedding model and runtime are pinned and inventoried
  ([034](034-update-policy.md), [082](082-local-models.md) §2); a model
  artifact is downloaded only by explicit action with size, hash and licence
  shown. An embedding from a different model version is a new generation,
  never compared with the old one ([082](082-local-models.md) §3).
- The index records the generation, source snapshot and build time. When the
  source changes, affected entries are invalidated and re-embedded; a stale
  index is rebuilt and cannot be used as authority
  ([063](063-git-and-log.md) §7).
- If the embedding provider or index is unavailable, retrieval falls back to
  the FTS path of [019](019-cross-session-memory.md) §8 and reports the
  degradation; it never silently embeds with a different model or serves a
  mixed generation. Writes fail closed when provenance cannot be recorded.

### 5. Evaluation and conformance

- Before enabling, the eval protocol of
  [022](022-measuring-real-benefit.md) §5 and
  [019](019-cross-session-memory.md) §8 compares the embedding path with the
  FTS baseline and includes adversarial cases: an untrusted poisoned chunk
  ranked high; a cross-partition query; a superseded design returned;
  a deletion that must disappear; a secret that must never be embedded; a
  data-class block on a cloud provider. A failing or missing eval blocks
  enablement ([019](019-cross-session-memory.md) §8).
- Conformance cases in the shipped corpus
  ([087](087-enforcement-accuracy.md) §3,
  [095](095-security-framework-coverage.md) §5) use allowed/denied/bypass/
  unknown classes and name the `LLM08` items they cover. Weekly metrics:
  retrieval quality, poisoning findings, access-control denials, stale hits
  and deletion completeness ([014](014-logging-and-weekly-review.md) §4).

### 6. Failure behaviour

- Embedding provider, model or runtime missing or corrupt: fall back to FTS
  or block; never serve a mixed or unknown generation.
- Access filter or partition metadata unavailable: deny retrieval (fail
  closed); do not return an unfiltered result.
- A chunk has no source, hash or source class: treat it as untrusted and
  exclude it from curated influence; report the defect.
- A cross-partition query or write: deny, record, and open a security finding
  under [092](092-security-finding-gate.md).
- A secret is found in embedding input: stop, redact and apply the rotation
  event of [016](016-secret-safe-commits.md) §5 if a real value was exposed.
- Index corrupt or stale: rebuild from the authoritative source; never read
  state from it ([063](063-git-and-log.md) §7).

### 7. Boundary

v1: embeddings disabled; this document is the contract for enabling them —
activation gate, generation record, workspace/permission partition, redaction
and data-class routing, sensitive-derivative handling, provenance and
promotion rules, pinned provider/model, FTS fallback, eval and conformance
cases. No learned poisoning detector, no promise that embeddings cannot be
inverted, no cross-workspace or cross-user sharing
([019](019-cross-session-memory.md) §8), no cloud embedding without an
approved data class, and no vector store as authority. This closes LLM08 in
[095](095-security-framework-coverage.md) §3 for the deferred state and for
the day the gate is passed.

## Rationale

- An embedding is a lossy copy of text, not a safe digest: it can leak, go
  stale and be poisoned, so it inherits the memory write path and data-class
  rules instead of inventing a second trust model.
- Keeping the index derived means a poisoned or corrupt index is recoverable
  by rebuild; the authoritative log and curated memory remain the source of
  truth.
- Partitioning and permission filtering close the easy leak: semantically
  similar is not authorized to read.
- An activation gate with an eval is cheaper than a vector store nobody
  measured; it is also the only way to show that enabling embeddings earned
  the new risk.
