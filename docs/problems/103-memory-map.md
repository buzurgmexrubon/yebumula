# Problem 103 — Memory has multiplied: one map, one home, one use

Status: accepted
Date: 2026-12-15

## Problem

The corpus now defines more memory stores than any one document names. A fresh
session is injected with six curated files ([019](019-cross-session-memory.md)
§1); behind them sit the append-only event log
([014](014-logging-and-weekly-review.md) §3), the audit chain
([031](031-audit-trail.md)), the transcript and reasoning archives
([019](019-cross-session-memory.md) §1,
[099](099-model-reasoning-archive.md)), the artifact store
([063](063-git-and-log.md) §5–§6), the quarantine
([052](052-memory-poisoning.md) §2), domain knowledge packs
([089](089-domain-knowledge-packs.md)), experience packs
([091](091-experience-packs.md)), the embedding index
([098](098-embedding-index-security.md)), the symbol index
([061](061-grounding-generated-code.md) §1), drafts
([083](083-lossless-interruption.md) §5), checkpoints
([072](072-task-lifecycle.md) §5) and a dozen kernel projections — the board,
the attempt ledger, the cost and quota ledgers, the provenance DAG, the trace
tree, the question record, coverage ledgers, weekly reports, the deny-list.

Each document describes its own piece correctly. No document is the map, and
the corpus already shows what a missing map costs:

- **One object, several names.** The lesson ledger is `LESSONS.md` in
  [011](011-learning-from-failures.md) §5, the "failure ledger" in
  [065](065-feedback-learning.md) §1 and the "local ledger" in
  [091](091-experience-packs.md) §2; the attempt ledger of
  [001](001-evidence-and-stopping.md) §2 is a different thing with a similar
  name. "Transcript archive" is defined as the event log in
  [019](019-cross-session-memory.md) §1 although the event log stores structured
  records, not chat text ([014](014-logging-and-weekly-review.md) §2), and
  [035](035-personalization.md) §1 calls it the "redacted chat archive".
- **One store, two homes.** The event log is daily files under
  `.yebumula/logs/` ([014](014-logging-and-weekly-review.md) §3) and "one log
  per session" under `.yebumula/sessions/`
  ([007](007-workspace-hierarchy.md) §2, §5). The authoritative log is JSONL in
  [014](014-logging-and-weekly-review.md) §3 and "structured records
  (SQLite/Postgres)" in [063](063-git-and-log.md) §6. Curated memory lives in
  `.claude/` or `.yebumula/memory/` ([019](019-cross-session-memory.md) §1,
  [009](009-local-storage.md) §1), while the backup scope places memory,
  decisions and lessons inside the gitignored `.yebumula/`
  ([041](041-backup-restore.md) §1).
- **One fact, two places.** A checkpoint is both the project memory files
  `STATUS.md`, `DECISIONS.md`, `QNA.md`
  ([012](012-context-budget-and-clearing.md) §2) and "the checkpoint file
  projected from the event" ([072](072-task-lifecycle.md) §5), with no rule for
  which one resumes the task.
- **Stores with no home, format or lifetime.** The quarantine, the kernel
  question record, weekly reports, audit checkpoints, drafts, the personal
  lessons file, the deny-list, clearing-policy versions, context snapshots,
  personalization proposals, the embedding index and the verified-fact cache
  are each defined as a store; none has a path, a format and a retention rule.
- **Two bounds for one injection block.** The lessons block is capped in bytes
  at session start ([019](019-cross-session-memory.md) §5) and capped at K
  lessons or a token budget at task start
  ([065](065-feedback-learning.md) §2); nothing says whether one includes the
  other.
- **Missing lifetimes.** Quarantine TTL, reasoning-archive retention and the
  archive threshold for LESSONS, REMOVED, READINESS and QNA are required by
  their documents and left unspecified ([019](019-cross-session-memory.md) §1,
  [052](052-memory-poisoning.md) §2, [099](099-model-reasoning-archive.md) §3).

Without a map an implementer cannot say which store answers which question,
which may be deleted, who may write it, or whether two stores hold the same
truth. Memory then multiplies on its own, tokens are spent loading overlapping
copies, and a stale or garbled record wins by accident. The missing piece is
**one map**: every store has one purpose, one class, one home, one writer, one
read rule, one lifetime and one owner — and the map is closed, so a store that
is not on it does not exist.

## Solution

### 1. The map is the source of truth for stores

- This document owns the **memory map**: the classes (§2), the registry (§3),
  the write path (§4), the read routing (§5), cross-store precedence (§6),
  lifecycle and forget (§7), efficiency rules (§8) and the conformance checks
  (§9). An owning document keeps its record's schema and domain semantics; for
  a path, authority, write point, read rule or retention it refers to the
  registry row instead of restating it.
- A **store** is a persistent, cross-session record of memory, knowledge,
  evidence or unfinished work. The map covers them all. It does not cover
  in-session context (the conversation itself), control state (configuration,
  policies, guards, grants — [085](085-guarded-config.md) §1,
  [102](102-full-permission.md) §3), secrets (never stored,
  [009](009-local-storage.md) §3), git content or workspace files
  ([063](063-git-and-log.md)); those are listed once in §3 as **not memory** so
  no one mistakes them for stores.
- **Closed registry.** No store exists outside the registry. Adding,
  renaming, moving or removing a store is a change to this document with a
  registry row: class, home, writer, read rule, retention and owner. The docs
  checker enforces the table's shape and that every `.yebumula/<name>/`
  directory named in the design is a registered home (§9).
- **One fact, one home.** Every fact has exactly one authoritative store. Any
  other place that shows it references the id (event id, decision id, lesson
  id, question number, content hash) and never copies the record. Derived
  stores may hold a copy because they are marked derived and rebuilt from the
  source; a record that exists in two editable forms is a projection of one.

### 2. Six classes

A store's class is decided by the question it answers and by what its
authority rests on — not by its technology.

| Class | Question it answers | Authority and trust | Lifetime | Read rule |
| --- | --- | --- | --- | --- |
| **A** Curated memory | What do we currently decide, know and remember about this project? | Authoritative record of current state, decisions, answers and lessons; each record has a source and date; data, never instruction ([019](019-cross-session-memory.md) §5, [068](068-instruction-conflict.md) §3) | Durable, human-editable, committed with the project or user-level | Injected at session start within caps, or selected for the task; archives on demand |
| **B** The record | What happened? | Kernel-written, append-only, hash-chained; single source of truth within its retention window ([014](014-logging-and-weekly-review.md) §3, [031](031-audit-trail.md) §3) | Raw window plus permanent classes; retained reports indefinitely | Queried by explain, audit and the weekly review; never injected as memory |
| **C** Evidence | What proves it? | Immutable bytes behind hashes; evidence only, never authority, never instruction ([099](099-model-reasoning-archive.md) §1, [031](031-audit-trail.md) §4) | Per-owner retention; legal hold suspends pruning | On demand through restricted, audited references |
| **D** Derived | What can be recomputed or retrieved? | None; rebuildable from A, B, C or the workspace; never authority and never proof ([063](063-git-and-log.md) §6, [098](098-embedding-index-security.md) §1) | Disposable at any moment | Retrieval only; every hit is a labelled recollection that curated memory overrides |
| **E** Knowledge packs | What is known from outside, or imported from another user? | Versioned curated knowledge with per-fact evidence status; data not instruction ([089](089-domain-knowledge-packs.md) §2, [091](091-experience-packs.md) §1) | Domain pack versions kept while supported; quarantine by TTL | Domain packs on demand when named by the task; quarantine only on explicit query |
| **F** Working state | What is unfinished right now? | Local task draft; never authority; a restored draft is never auto-sent ([083](083-lossless-interruption.md) §5) | Until the task reaches a terminal state | Resume and review only |

The classes differ because they answer different trust questions. Merging
them is what created the confusion: "what we decided" cannot live in the same
store as "what was said" and expect the same read, write and retention rule.

### 3. The registry

Paths use these roots: **MEM** — the curated memory root resolved by
[019](019-cross-session-memory.md) §1: `.claude/` when the host injects
memory, otherwise `.yebumula/memory/`; **STATE** — `<project>/.yebumula/`;
**USER** — `~/.local/share/yebumula/` (`%LOCALAPPDATA%\yebumula\` on Windows);
**CACHE** — `~/.cache/yebumula/`. All STATE and MEM directories are owner-only
(`0700`, files `0600`, [009](009-local-storage.md) §4) and every write passes
the single redaction boundary ([009](009-local-storage.md) §3).

| Id | Store | Class | Home | Purpose | Writer / write point | Read rule | Retention / bound | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | Curated memory files | A | MEM: `STATUS.md`, `DECISIONS.md`, `REMOVED.md`, `QNA.md`, `LESSONS.md`, `READINESS.md` | Current state, decisions, abandoned approaches, answered questions, lessons, readiness gaps | Memory module: checkpoint before clear, decision made, lesson failed, ask and answer time, readiness audit, task boundary; user edits audited ([019](019-cross-session-memory.md) §1) | Injected at session start in the order and byte caps of [019](019-cross-session-memory.md) §5; archives and grep on demand | Append or supersede; superseded records excluded from injection; settled entries archived at the cap (§7) | [019](019-cross-session-memory.md) §1 (layout), [011](011-learning-from-failures.md) §5, [088](088-question-interface.md) §3, [090](090-production-readiness-audit.md) §2 |
| A2 | Personal lessons | A | USER: `memory/LESSONS.md` | Environment and tool lessons that cross projects ([011](011-learning-from-failures.md) §5) | Memory module on user confirmation; user edit | Selected by scope match at task start ([065](065-feedback-learning.md) §2); never injected wholesale | Append or supersede; user-owned; not part of project backup unless configured | [011](011-learning-from-failures.md) §5 |
| B1 | Event log and audit chain | B | STATE: `logs/YYYY-MM-DD.jsonl`; audit head `audit/` | Every kernel fact: decisions, effect intents and outcomes, approvals, failures, transitions, checkpoints, questions and answers, use, eval and clearing events, guard and config changes, reasoning pointers, forget records | Single kernel log writer; intent before an effect, outcome after; append-only with checksum framing ([014](014-logging-and-weekly-review.md) §1, §3) | Explain query, audit, weekly review and every projection; never injected as memory | Raw default 90 days then audited compaction to signed snapshots; permanent classes kept; legal hold suspends; backed up ([014](014-logging-and-weekly-review.md) §3, [031](031-audit-trail.md) §4, [041](041-backup-restore.md) §1) | [014](014-logging-and-weekly-review.md) §3, [031](031-audit-trail.md) §3 |
| B2 | Weekly reports | B | STATE: `reports/YYYY-Www.md` | The report of record for its coverage window; evidence-linked projections of B1 | Weekly kernel job ([014](014-logging-and-weekly-review.md) §4) | The weekly decision point; on demand | Indefinite; backed up | [014](014-logging-and-weekly-review.md) §4 |
| C1 | Transcript archive | C | STATE: `transcripts/<session>.jsonl` | Redacted conversation text as evidence-only recollection across sessions | Kernel transport; redaction before write ([009](009-local-storage.md) §3) | Retrieval and explain only, with session and time labelled; never injected wholesale; never authority | Default 90 days aligned with B1; configurable; deleted by retention or forget; backed up within retention | [019](019-cross-session-memory.md) §1 |
| C2 | Artifact store | C | STATE: `artifacts/<sha256>` | Content-addressed bytes behind records: evidence content, repro bundles, plan and project-map artifacts, eval sets, SBOM, raw command output | Kernel module; immutable add; referenced by hash from B1 | Through evidence, explain and audit APIs with access rules inherited from the referring record ([031](031-audit-trail.md) §3) | Per referring record's retention; deletion leaves a visible gap; backed up ([041](041-backup-restore.md) §1) | [002](002-proof-of-work.md) §3, [031](031-audit-trail.md) §4, [063](063-git-and-log.md) §5–§6 |
| C3 | Reasoning archive | C | STATE: `reasoning/` | Provider-returned model reasoning as evidence-only audit material | Kernel; one immutable record per attempt; digest recorded in a B1 pointer event ([099](099-model-reasoning-archive.md) §1) | Dedicated audited audit read only; never a worker or verifier context; never proof ([099](099-model-reasoning-archive.md) §4) | Default 90 days aligned with B1; configurable per project; the pointer event outlives it; legal hold suspends ([099](099-model-reasoning-archive.md) §3) | [099](099-model-reasoning-archive.md) §3 |
| D1 | Full-text index | D | STATE: `index/fts/` | Searchable index over B1, C1 and the curated archive files | Rebuild job from the sources | Retrieval on demand, bounded and labelled; never authority | Disposable; rebuilt on demand or on source change ([014](014-logging-and-weekly-review.md) §3, [019](019-cross-session-memory.md) §8) | [014](014-logging-and-weekly-review.md) §3, [019](019-cross-session-memory.md) §8 |
| D2 | Embedding index | D | STATE: `index/embeddings/` | Vector search when the measured-gap gate opens it; generations never mixed | Index job through the memory module; redaction first ([098](098-embedding-index-security.md) §1–§3) | Retrieval only, partitioned by workspace and permission, filtered by task scope; fallback to D1 | Disposable and rebuildable; invalidated on source change; project delete removes the partition ([098](098-embedding-index-security.md) §4) | [098](098-embedding-index-security.md) |
| D3 | Symbol and convention index | D | STATE: `index/symbols/` | Symbol, call-site and convention lookup bound to workspace content hashes | Indexer; invalidated when a file changes or another writer touches it ([061](061-grounding-generated-code.md) §2) | Context pack for an edit and search-before-write; stale or absent index is not evidence — read the file | Disposable; rebuilt from the workspace | [061](061-grounding-generated-code.md) §1–§3 |
| D4 | Projections and materialized views | D | STATE: `index/views/` or in memory | Board, attempt and effect ledgers, cost ledger, provenance DAG, trace tree and its index, question record, coverage and crosswalk state, feature real-use state, deny-list, config version history, personalization proposals | Rebuilt from B1 (deny-list from A1 LESSONS) by the owning module; never edited directly ([003](003-progress-board.md) §1, [075](075-tool-failures.md) §3, [078](078-observability.md) §2) | UI, explain, gate and task start; a projection that disagrees with its source is repaired from the source | Disposable; rebuild incremental then full ([003](003-progress-board.md) §1) | [003](003-progress-board.md), [001](001-evidence-and-stopping.md) §2, [020](020-cost-control.md) §1, [024](024-epistemic-status.md) §4, [078](078-observability.md) §2, [088](088-question-interface.md) §3, [093](093-security-audit-coverage.md) §2, [095](095-security-framework-coverage.md), [022](022-measuring-real-benefit.md) §8, [065](065-feedback-learning.md) §6, [012](012-context-budget-and-clearing.md) §7, [035](035-personalization.md) §3 |
| D5 | Verification and verified-fact cache | D | STATE: `index/cache/` | Verification results keyed by claim hash and evidence hash; cached external facts with a category TTL | Kernel verifier writes; fact cache after a verified lookup ([024](024-epistemic-status.md) §5, [045](045-source-trust.md) §4) | Checked before a repeat check or a re-search; a miss re-checks the source | Disposable; TTL 7–30 days by category, version-pinned facts until the installed version changes; past TTL the fact is an assumption | [024](024-epistemic-status.md) §5, [045](045-source-trust.md) §4 |
| D6 | Global disposable cache | D | CACHE | Fetched documentation, catalogues, tokenizers, worktrees ([009](009-local-storage.md) §5) | Any module, on demand | On demand | Deletable at any moment; the version-scoped distribution cache is the one exception: it is reinstalled from its pinned release, not recomputed ([086](086-distribution-drift.md) §1) | [009](009-local-storage.md) §5, [086](086-distribution-drift.md) §1 |
| E1 | Domain knowledge packs | E | Project source tree, declared in the [086](086-distribution-drift.md) §2 manifest | Versioned references, failure modes, checklist, data-only pattern rules, evals and provenance for one domain, with per-fact status | Pack owner as a new version; weekly freshness check; load recorded in B1 | Loaded on demand when the task contract names the domain; verifier checks cited facts ([089](089-domain-knowledge-packs.md) §1–§2) | Superseded versions kept while supported; retired packs listed in REMOVED; provenance and freshness per [089](089-domain-knowledge-packs.md) §5 | [089](089-domain-knowledge-packs.md) |
| E2 | Quarantine store | E | STATE: `quarantine/` | Untrusted or model-inferred memory candidates and imported experience packs, labelled and never always-loaded | Memory module assigns the source class from session taint; import is a user action ([052](052-memory-poisoning.md) §1, [091](091-experience-packs.md) §4) | Session injection lists id, source and TTL only; content only on explicit query; promotion only by verification or user confirmation ([052](052-memory-poisoning.md) §2) | TTL default 14 days, configurable; expired entries purged; append-atomic adoption | [052](052-memory-poisoning.md) §2, §4, [091](091-experience-packs.md) §4 |
| F1 | Drafts and stream buffers | F | STATE: `drafts/<task>/` | Unfinished drafts, streamed output and partial artifacts for crash recovery | Kernel; persisted debounced (default 500 ms) and flushed at boundaries ([083](083-lossless-interruption.md) §5) | Restore view on restart; never auto-sent; secrets redacted | Deleted when the task reaches a terminal state and its checkpoint is recorded | [083](083-lossless-interruption.md) §5 |

**Not memory.** These persistent things look like stores but are control,
trust or operational state; they are never injected as memory and are read only
by their owning subsystem:

| State | Home | Owner | Why it is not memory |
| --- | --- | --- | --- |
| Configuration, policy, guards, role grants, standing grant, capability ceiling, context budget and clearing policy | `yebumula.toml`, host settings, hook and policy files, kernel-owned policy | [009](009-local-storage.md) §2, [013](013-permissions-and-approvals.md) §2, [085](085-guarded-config.md) §1, [102](102-full-permission.md) §3, [012](012-context-budget-and-clearing.md) §7 | Control state enforced by gates and user-only protected changes, not belief; injected memory can never change it ([052](052-memory-poisoning.md) §1) |
| Secrets | OS keychain; handles in config and state | [009](009-local-storage.md) §3 | Never stored in any store or context as a value |
| Distribution and trust records: install manifest, version-scoped distribution cache, lockfiles, SBOM, dependency ledger, MCP and extension inventories | Project files, USER, project lockfiles | [086](086-distribution-drift.md) §2, [021](021-slopsquatting.md), [034](034-update-policy.md) §1, [027](027-mcp-trust.md), [077](077-extensions.md) | Installer and trust state; read against installed versions, not recalled as knowledge |
| Operational state: quota ledger, feature registry, branch records and keep refs, trash snapshots, migration ledger | STATE: `state/`; feature registry `USER/registry/features.json` (cross-project); git refs for branches and keep refs; the database for its own migration ledger | [026](026-quota-windows.md) §1, [022](022-measuring-real-benefit.md) §8, [084](084-branch-first.md) §2, [049](049-migration-safety.md) §1 | Mechanics of running a task; owned, rebuilt or verified by its subsystem |
| Git content and workspace files | Repository, worktrees | [063](063-git-and-log.md) §1–§2 | The content authority for files; never agent memory |

Note on waivers: a waiver is an A1 decision record whose decision id is the
waiver id ([090](090-production-readiness-audit.md) §2); a gate, READINESS
entry, checklist or coverage record holds only the id and expiry. There is no
separate waiver store.

### 4. One write path

- **The kernel and the memory module are the only writers.** The memory module
  is the one write path into A1, A2 and E2 ([052](052-memory-poisoning.md) §1);
  the kernel log writer is the only writer of B1; archive writers are the only
  writers of C1–C3; rebuild jobs are the only writers of D. The agent writes
  none of them directly — a tool call cannot write a memory file; it calls the
  memory API, which validates, assigns the source class and logs the write in
  B1 ([052](052-memory-poisoning.md) §1). The user may edit A1 directly; the
  edit is hashed and audited ([019](019-cross-session-memory.md) §1,
  [013](013-permissions-and-approvals.md) §2).
- **Kernel-assigned source class.** Every record in A, C and E carries the
  common envelope: id, date or timestamp, source class (`user statement`,
  `verified check`, `model inference`, `untrusted content`) assigned by the
  kernel from the session's taint state, source reference and provenance
  edges, content hash, epistemic status ([024](024-epistemic-status.md) §1),
  scope and expiry where applicable, and retention class. B1 uses the event
  schema of [014](014-logging-and-weekly-review.md) §2 plus the actor chain of
  [031](031-audit-trail.md) §2; D inherits the source's fields; F is
  ephemeral. An owning document adds the record's own fields; it never
  redefines the envelope.
- **Atomic and crash-safe.** Records are written temp-file, fsync, rename;
  B1 appends with `O_APPEND` and fsync under the single-writer protocol
  ([014](014-logging-and-weekly-review.md) §3); artifacts are added by content
  hash (same hash, same bytes, idempotent); a crash leaves no half-written
  record. An append-only record is corrected by a superseding record, never
  edited ([009](009-local-storage.md) §3 is the one audited exception).
- **Write points, not checkpoints only.** A decision is written when made, a
  lesson when an expectation fails, an answer when given, a question when
  asked, an event when it happens, weekly reports by the weekly job, and
  drafts by the kernel transport. The checkpoint writes A1 and a B1
  `checkpoint` event at the same point (§6).
- **Dedupe before write.** Before appending a decision, lesson or fact the
  module checks for an existing record with the same id or claim; a match is
  superseded with a link, not duplicated.

### 5. One read policy: route by question

- **Session start injects class A only.** The fixed order and byte caps of
  [019](019-cross-session-memory.md) §5 are the single injection budget: A1
  blocks, the QNA index, the READINESS count and the git snapshot. No store of
  class B–F is injected at session start. The task-time lesson constraint block
  of [065](065-feedback-learning.md) §2 is the same LESSONS block and counts
  against the same byte cap; K and the token budget select inside that cap,
  they never add a second bound on top.
- **Nothing is loaded just in case.** A read outside the session-start blocks
  follows one route: the first store that answers the question class.

| Question | Read in order | Stop when |
| --- | --- | --- |
| What is the current decision, rule or preference? | A1 active records (`DECISIONS.md`, `STATUS.md`) → B1 decision events | Found an unsuperseded record with a source; otherwise ask |
| What did the user answer before? | A1 `QNA.md`; open questions from the question record D4 | Found; an unmatched question goes to the ask path ([088](088-question-interface.md) §2) |
| What happened, and why did it do that? | B1 explain query ([078](078-observability.md) §3) → C2, C3 by pointer | The event chain is found; evidence gaps are shown, not invented |
| Did this fail before, and what must I not retry? | A1 `LESSONS.md`, `REMOVED.md` → A2 personal lessons → B1 failure events | A matching scoped lesson or dead end; a stale lesson is a hypothesis ([065](065-feedback-learning.md) §3) |
| What are the domain facts and checks? | E1 pack named by the task contract ([089](089-domain-knowledge-packs.md) §1) | A fact with status and source; unverified or stale fails the verifier for high-risk use |
| What is in the code or the installed API? | D3 symbol index → direct file read or `--help` | Grounded in the file or installed version; a stale index is not evidence |
| Find a similar past text or session | D1 full-text search; D2 embeddings only if enabled | A hit labelled with source, time and class; a recollection never overrides A1 ([019](019-cross-session-memory.md) §1) |
| Is there a quarantined or imported candidate? | E2 quarantine | Only on explicit request; never part of a default context |
| What was unfinished after an interruption? | F1 drafts → B1 checkpoint event | The resume view names what ran, what was preserved and the safe next action ([083](083-lossless-interruption.md) §5) |

- **Bounded retrieval.** A retrieval returns bounded chunks within a
  configured token budget; overflow is a count with on-demand access, never a
  silent tail cut ([019](019-cross-session-memory.md) §5). Two misses in the
  routed stores mean the route is wrong or the answer is not stored: ask or
  run the cheapest check — never a broad search over every store.
- **Every hit is labelled** with its store, source, time, source class and
  status; class D and C hits are recollections; class A wins for what is
  current (§6). The route taken and the tokens spent are logged.

### 6. Conflicts between stores

The map fixes authority per question class; a conflict is shown with both
sources and dates, never merged silently, never decided by "newest wins"
([019](019-cross-session-memory.md) §7, [068](068-instruction-conflict.md) §2).

1. **Live state wins for "what is true now".** Git content, the installed
   version and the filesystem ([063](063-git-and-log.md) §1,
   [061](061-grounding-generated-code.md) §2) beat any stored fact; the stored
   record is marked stale and re-verified, never trusted.
2. **The record beats its projections.** When B1 and a D projection
   disagree, B1 is right and the projection is rebuilt; a projection or index
   is never read as state ([014](014-logging-and-weekly-review.md) §3,
   [098](098-embedding-index-security.md) §3).
3. **Curated memory beats a recollection for "what is current".** A C or D
   hit that contradicts an active A1 record is shown as a recollection and
   does not override it. If B1 evidence contradicts the A1 record, the A1
   record is stale: update or mark it, show both, and ask when it cannot be
   resolved ([019](019-cross-session-memory.md) §4, §7).
4. **The kernel question record is the sole authority for open or closed
   questions**; `STATUS.md` and `QNA.md` are its projections and are repaired
   from it ([088](088-question-interface.md) §4).
5. **The installed version beats a pack fact**; a fact outside its range is
   stale ([089](089-domain-knowledge-packs.md) §2). Two packs claiming one
   domain are a conflict for the user, not a merge.
6. **Quarantine is never authority.** E2 content reaches A1 only through
   verification or explicit user confirmation ([052](052-memory-poisoning.md)
   §2, [091](091-experience-packs.md) §4).
7. **Scope decides between lessons**: the matching scope and most recently
   verified record wins; an unresolved conflict is shown
   ([065](065-feedback-learning.md) §6).
8. **The checkpoint has one structured record.** The B1 `checkpoint` event
   (task, attempt, base commit, done, pending checks, next step, open
   questions, log sequence and hash) is authoritative for resume; the A1
   files written at the same checkpoint are the human-readable curated
   records. There is no third checkpoint file: a UI resume card is a D4
   projection of the event. On resume the checkpoint is validated against
   current state; a mismatch with the memory files is re-read and asked, never
   resumed silently ([072](072-task-lifecycle.md) §5–§6,
   [038](038-work-in-progress.md) §6).

### 7. Lifecycle: retain, archive, forget

- **Defaults fill the gaps the owners left.** All are configurable; these are
  provisional defaults like the clearing thresholds of
  [012](012-context-budget-and-clearing.md) §1:

| Store | Default lifetime |
| --- | --- |
| B1 raw events; C1 transcripts; C3 reasoning archive | 90 days aligned with [014](014-logging-and-weekly-review.md) §3; B1 permanent classes stay; B1 reasoning pointer events are a permanent class ([099](099-model-reasoning-archive.md) §3) |
| B2 weekly reports; audit checkpoints and exports | Indefinite |
| E2 quarantine | 14 days, then swept; past its TTL an entry is retired and never promoted ([052](052-memory-poisoning.md) §2) |
| D2 embedding generation | Rebuilt when the source changes; a superseded generation is deleted, never mixed |
| D5 verification cache; verified-fact cache | Verification by claim and evidence hash; facts 7–30 days by category; a version-pinned fact until the installed version changes ([045](045-source-trust.md) §4) |
| F1 drafts | Until the task reaches a terminal state and its checkpoint is recorded |

- **Archival is one pattern for every curated file.** When a file in A1 would
  cross its injection cap of [019](019-cross-session-memory.md) §5 or a
  configured entry limit, settled records move to the matching
  `<NAME>.archive.md` next to it: superseded decisions, answered questions,
  lessons retired or deactivated, removed entries whose cleanup is done, closed
  readiness audits. The active file stays within its cap; the archive is read
  on demand and never injected; history is kept, not deleted
  ([019](019-cross-session-memory.md) §1).
- **Forget is one audited operation across every class.** The user may remove
  any memory record:
  1. an A1 record is superseded or tombstoned, append-only history kept; a
     personal-data erasure uses the audited rewrite exception of
     [009](009-local-storage.md) §3 and records the path and range, never the
     content;
  2. D indexes, views and caches that embed it are purged and rebuilt; a
     failed propagation is reported, not hidden
     ([098](098-embedding-index-security.md) §3);
  3. an E2 quarantine entry is purged;
  4. C evidence, transcripts and reasoning are deleted only under their
     owner's retention and legal-hold rules; a B1 reference becomes a visible
     gap and is never re-created ([099](099-model-reasoning-archive.md) §3,
     [031](031-audit-trail.md) §4);
  5. B1 events are not deleted outside its retention and legal rules; a B1
     `forget` event, a permanent class, records what was forgotten by id,
     hash or range — never the content;
  6. a restore from a backup older than the forget re-applies the permanent
     forget records, so a backup cannot resurrect forgotten data
     ([041](041-backup-restore.md) §4).
- **Restore and rebuild follow the class.** A from backup, or the empty
  project skeleton with the one goal question
  ([019](019-cross-session-memory.md) §7); B from backup and hash verification
  ([041](041-backup-restore.md)); C from backup or a visible gap; D never
  restored — rebuilt from its source; E1 from its versioned source; E2 not
  restored; F recreated or acknowledged as lost.

### 8. Efficient use: memory earns its keep

- **What is measured.** Every read logs its store, route and tokens; the
  weekly review ([014](014-logging-and-weekly-review.md) §4) reports a memory
  section: injection bytes per block, retrieval calls and tokens per store,
  hit and miss rates per question class, stale records found, duplicate-fact
  findings, quarantine entries expired or promoted, index rebuild times, and
  archive moves. A question answered from the wrong store, or after two
  misses, is a route defect.
- **Rules that keep it small and useful.** One fact, one home (§1). Route by
  question (§5), never grep-all. Load a domain pack only when the task
  contract names it ([089](089-domain-knowledge-packs.md) §1). Reference by
  id; copy only into a declared projection. Rebuild a projection rather than
  store its state. Subject packs and lessons to expiry and re-verification
  ([089](089-domain-knowledge-packs.md) §5, [065](065-feedback-learning.md)
  §3).
- **Retirement review.** A store, pack or field with no read over the review
  window (default four weeks) is reported and proposed for retirement — kept
  out of default injection and marked, then removed by the same change as
  [092](092-security-finding-gate.md) §5's removal review. Memory that no
  task reads is cost, not safety.

### 9. Enforcement, failure and conformance

- **Kernel enforces the map.** Only A1 is injected at session start; every
  write goes through the module of its store and carries the kernel-assigned
  envelope (§4); redaction runs on exact bytes for every store
  ([009](009-local-storage.md) §3); retention sweeps, hash-chain verification
  and rebuild triggers are kernel jobs.
- **Conformance checks.** The docs checker parses the registry table: every
  row has all columns, ids are unique, every owner link resolves, and every
  `.yebumula/<dir>/` directory named anywhere in the design is a registered
  home or the control directory `state/`. `yebumula doctor` checks the runtime
  side: store directories exist with the right modes, every D store rebuilds
  from its source, the audit chain verifies, quarantine TTL sweep runs, and no
  orphan artifact or unregistered directory exists.
- **Failure behaviour by class.**

| Failure | Behaviour |
| --- | --- |
| A1 missing, corrupt or unreadable | Do not reconstruct from priors; restore from backup or create the skeleton and ask the goal ([019](019-cross-session-memory.md) §7). A memory write that cannot be recorded is denied ([052](052-memory-poisoning.md) §7). |
| B1 write fails | An effectual action without its intent record is denied; the task stops before the next effect and reconciles on resume ([014](014-logging-and-weekly-review.md) §6). Chain verification failure stops effectful work ([031](031-audit-trail.md) §6). |
| B1 unavailable | Effectful work stops; projections and explain say so; nothing is guessed into the log ([063](063-git-and-log.md) §7). |
| C missing, expired or corrupt | A visible gap; an audit unit is blocked; task state never changes from a loss ([099](099-model-reasoning-archive.md) §5). A digest mismatch without an authorising event is tamper. |
| D unavailable, stale or mismatched | Rebuild from the source; an unavailable index falls back to its source or to D1; a cross-partition or unapproved-generation result is denied ([098](098-embedding-index-security.md) §6). |
| E1 missing, stale or ownerless | Fact treated as unverified; the installed version wins; the pack is marked stale or orphaned ([089](089-domain-knowledge-packs.md) §6). |
| E2 unavailable | Untrusted content is not persisted and is treated as unverified ([052](052-memory-poisoning.md) §7). |
| F1 unavailable | Visible non-durable fallback; the loss window is stated ([083](083-lossless-interruption.md) §6). |
| Unknown or corrupt store metadata | Fail closed: the store is not read; the gap is reported. |

### 10. Boundary

- v1: the map and its six classes, the closed registry, one write path with a
  common envelope, the read-routing table and single injection budget, the
  cross-store precedence rules, the lifetime defaults, archival, the forget
  operation, the efficiency review and the conformance checks.
- No new memory store is created by this document; no store beyond the log's
  derived SQLite index is added. No cloud memory, no cross-user or
  cross-workspace sync ([019](019-cross-session-memory.md) §8), no learned
  router or classifier choosing stores, no automatic summarisation into
  memory, and no second copy of curated memory.

## Rationale

- The corpus already answers each memory question well; what fails is the
  space between the answers. A closed registry turns "several documents each
  describe a store" into one testable list: one purpose, one home, one writer,
  one read rule, one lifetime, one owner.
- Classifying by the question a store answers — now, what happened, what
  proves it, what is recomputed, what is known from outside, what is
  unfinished — gives each class its trust, write and retention rule instead of
  inventing one per store.
- One fact, one home is what makes memory efficient: no token is spent on a
  second copy, no conflict has to be resolved between copies that should not
  exist, and derived data is rebuilt instead of stored.
- Routing by question makes reads cheap and predictable; a miss is a defect
  in the map, which the weekly review can see and fix.
- Naming the default lifetimes, archive rule and forget operation closes the
  gaps that made each store a private decision — and makes deletion survive a
  restore.
