# Problem 063 — Git and the event log: two jobs, not one

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — commit and PR text carry no agent signature; the kernel scans message files and blocks by name (§2)
Amended: 2026-12-14 — embedding-specific security controls are owned by [098](098-embedding-index-security.md) (§6)
Amended: 2026-12-15 — the authoritative log is the append-only JSONL event log of [014](014-logging-and-weekly-review.md) §3 with the audit chain of [031](031-audit-trail.md) §3; the content-addressed blob store for non-Git artifacts is the artifact store of the memory map (§6, with [103](103-memory-map.md) §3)

## Problem

An agent that changes a repository is also asked to undo its change, audit who
approved it, prove what it touched and restore what it broke. Two systems offer
to do this: git keeps content history, and the event log keeps provenance. The
recurring failure is conflating them — building a version-control system out of
the log, or demanding provenance from git. Git records content states; it does
not record intent, approval, effect class, failed attempts, non-file effects or
why a change exists. A log that stores full file content duplicates git's object
store — content-addressed deduplication, compression, Merkle integrity,
branch/merge, clone/fetch/push — poorly and at a second source of truth that can
disagree with the first. Each system does one job well; the boundary between
them has to be explicit.

[007](007-workspace-hierarchy.md) and [009](009-local-storage.md) place state
and logs on disk; [031](031-audit-trail.md) defines the audit record and its
tamper evidence; [041](041-backup-restore.md) covers recovery beyond the undo
window; [058](058-destructive-shortcuts.md) prevents irreversible actions;
[036](036-agent-as-attack-surface.md) treats every new store as an attack
surface; [019](019-cross-session-memory.md) already separates authoritative
memory from a rebuildable search archive; [062](062-artifact-contracts.md)
governs what crosses agent boundaries. What is missing is the split between git
and the log: which one owns what, how they reference each other, and what each
may honestly promise.

## Solution

### 1. One owner per job

- **git owns content and collaboration**: the object store (blob, tree, commit),
  content-addressed deduplication and compression, Merkle integrity, branches,
  merges, clone/fetch/push, history browsing and the surrounding ecosystem.
- **the event log owns provenance and control**: task intent, plan and approval,
  evidence, effect class, before/after content hashes, non-file effects, stop
  reasons, and the analytics built on them
  ([014](014-logging-and-weekly-review.md)).
- Neither side takes the other's job: the log is not a VCS, and git is not an
  audit trail.
- The user sees one story — a task, its events and its commits — but the story
  is assembled from two stores, not duplicated in one.

### 2. The link is a hash, in both directions

- **Two-phase id, then trailer.** The kernel allocates the event id at the
  intent record written and fsynced before the commit runs
  ([075](075-tool-failures.md) §3); that id is placed in the commit trailer.
  After the commit succeeds the outcome event, referencing the same id, records
  the resulting commit hash and the blob/tree hashes. A crash between intent
  and outcome leaves an unmatched intent, reconciled on resume before any new
  commit ([075](075-tool-failures.md) §3); the log is never given a commit hash
  before git produces it.
- Before a file effect the kernel records its intent with the before-image hash
  ([075](075-tool-failures.md) §3); the outcome event records the repository
  state it produced: the commit hash after the effect, or the base commit plus
  the patch hash, and the blob/tree hashes it touched.
- Every commit produced by the agent carries the log event id in a commit
  trailer, so the commit finds its event and the event finds its commit.
- Content flows one way: git is the content authority and the log references it
  by hash. The log never copies file content; if it did, the two copies could
  disagree.
- On read, both sides are checked: an event whose commit hash is missing from
  git, or a commit whose trailer points at no event, is surfaced as incomplete,
  not silently accepted.
- **Commit and PR text names the change, not the tool.** The message carries no
  agent attribution: no `Co-Authored-By:` agent line, no "Generated with Claude
  Code" footer, no session or conversation link, no analytics or tracking
  parameter. Authorship is recorded in the event log
  ([054](054-outcome-metrics.md) §1, [031](031-audit-trail.md) §2), so the
  message is not its carrier. The check runs in the same kernel commit gate as
  the secret scan of [016](016-secret-safe-commits.md) §1 — one shared check,
  not a second commit hook — and a deny is not liftable by a permission mode or
  an approval ([087](087-enforcement-accuracy.md) §1, §4). It scans the command
  text and any message file passed with `-F`/`--file` (or `--body-file` for a
  PR), resolves `git -C <dir>` and `cd <dir> && git ...` operands to the
  repository actually written, and blocks with the named reason "attribution
  text in commit or PR text". The command-text scan is advisory; the binding
  check reads the created artifact: the commit object's message in the kernel
  git service before the object exists, and the PR body through the API before
  submission ([060](060-capability-envelope.md) §1). A commit created by a child
  process is still gated because git history operations are kernel-mediated.
- **The match is line-anchored and measured.** The rule matches an actual
  trailer or footer line — `Co-Authored-By:` with a known agent identity, the
  generation footer, a session link — not any occurrence of the words: a commit
  that discusses or quotes the phrase (a docs change banning it) passes, and a
  human co-author trailer is allowed. The patterns are a data rule with allowed
  and denied corpus cases ([087](087-enforcement-accuracy.md) §3), and a false
  positive is recorded and budgeted like any other rule
  ([087](087-enforcement-accuracy.md) §5). The `attribution` setting is not
  trusted as the control: a cloud session ignores it, so the check must hold
  with the setting on or off.

### 3. Undo is defined per effect class

- **Reversible file effect**: restore the before-image (its blob hash) in a new
  commit. History is never rewritten and force-push is never used; conflicting
  later commits are merged or the user is asked
  ([039](039-clarification-protocol.md)), never overwritten.
- **Irreversible effect** — email, publish, payment, external API call, deletion
  outside the workspace: prevention first ([058](058-destructive-shortcuts.md));
  when prevention fails, a compensation action, and no claim that the effect was
  reverted.
- No before-image means no undo offer.
- Undo horizon: at least the task lifetime, defaulting to 30 days and
  configurable per workspace. Beyond the horizon, recovery is a backup restore
  ([041](041-backup-restore.md)), not an undo.
- Undo is itself an effect: it passes the same Protected Path, approval and
  effect-class gate as the original action.

### 4. Non-file effects are recorded, not undone

- Database, cloud and external effects are logged with target, the observable
  before/after state and, where one exists, a compensation action.
- The log records these effects; it cannot reverse them. Any interface that
  claims otherwise is wrong.
- The compensation action is drafted when the effect is executed, not invented
  during the incident.

### 5. The log and content store are a security boundary

- The log and content store are new attack surfaces
  ([036](036-agent-as-attack-surface.md)): access is authenticated and scoped
  through the same Protected Path, with no ambient access for subagents.
- Secrets and PII are removed before writing; sensitive blobs are referenced by
  hash only, under an explicit retention policy
  ([009](009-local-storage.md) §3, [031](031-audit-trail.md) §4).
- Tamper evidence: the log is hash-chained ([031](031-audit-trail.md) §3) and
  content integrity comes from git's Merkle structure.
- The log is data, never instructions ([052](052-memory-poisoning.md)). An
  actor who can write the log can forge provenance, so the write path is a
  security boundary, not a convenience.

### 6. Vector search is derived, never authoritative

- The vector store is a derived, rebuildable index over the log and memory,
  like the searchable archive in [019](019-cross-session-memory.md): deleting
  and rebuilding it loses nothing.
- The authoritative log is the append-only JSONL event log with its audit
  hash chain ([014](014-logging-and-weekly-review.md) §3,
  [031](031-audit-trail.md) §3) plus the content-addressed artifact store for
  **non-Git artifacts only** — command outputs, API payloads, recorded
  evidence, plan and map artifacts
  ([103](103-memory-map.md) §3 C2, B1). It never stores repository file
  content: git is the sole owner of that (§1–§2). The SQLite index over the
  log is derived and rebuildable, never authoritative.
- Vectors serve search, recall and memory only — never state, undo or proof.
- The derived index inherits the quarantine and promotion rules of
  [052](052-memory-poisoning.md); it cannot promote unverified content into
  authority by embedding it.
- Embedding-specific controls — workspace/access partitioning, derivative-data
  handling, provider data class, pinned generations and poisoning evaluation —
  are [098](098-embedding-index-security.md) §1–§5; this section remains the
  derived-index rule.

### 7. Failure behaviour

- Log or content store unavailable: the effect does not happen — fail closed,
  because provenance cannot be recorded.
- Hash mismatch between the log and git: deny the undo or the claim and report;
  never pick one side silently.
- No before-image: no undo offered, only compensation or backup restore.
- A commit with no event, or an event with no commit: mark the record
  incomplete and surface it; do not repair by guessing.
- A stale or corrupt vector index: rebuild from the authoritative log; never
  read state from it.
- Commit or PR message unreadable, not a regular file, or not statically
  resolvable — stdin not supplied by a heredoc in the same command, or a message
  assembled in a shell variable — is denied as unknown with its own named reason
  "commit message could not be verified"; it never passes by default.

### 8. Boundary

v1: an event log, a content-addressed store for non-Git artifacts (never
repository file content), git linkage through hashes and commit trailers, a
commit/PR message gate for agent attribution, and file undo within the
horizon. No reimplementation of
version control in the log (branches, merges, transport, garbage collection), no
learned reconstruction of history, no authoritative vector store and no
automatic compensation of irreversible effects.

## Rationale

- Git already solves content storage, integrity and collaboration at a quality a
  custom log will not match; duplicating it creates a second source of truth.
- Provenance questions ("why, approved by whom, what effect class, what
  failed") are not content questions; git cannot answer them and should not be
  asked to.
- A hash link is cheap, verifiable and one-directional, so the two stores cannot
  drift into disagreement.
- Undo defined per effect class keeps the honest promise: reversible effects are
  restored, irreversible ones are prevented or compensated, never "reverted".
- Treating the log as a derived-searchable but authoritative-write store keeps
  vector tooling useful without letting it become state.
- Git is not an audit trail: authorship belongs to the event log, and a commit
  message that carries a tool's signature invites reading provenance from the
  wrong store, so the message stays about the change.
