# Problem 067 — Stale context: working from files that changed

Status: accepted
Date: 2026-12-11
Amended: 2026-12-14 — unattributed and out-of-band changes: never guess the author, label and confirm (§3, with [019](019-cross-session-memory.md), [031](031-audit-trail.md), [063](063-git-and-log.md), [085](085-guarded-config.md))

## Problem

An agent reads files at the start of a session and keeps working from that
picture. Meanwhile the user edits a file, another agent commits, a formatter
rewrites a module, a dependency is bumped or the configuration changes. The
agent then plans against a removed API, edits an old version of a file or
overwrites work that landed after it read. The context is not wrong when it is
read; it becomes wrong while it is used, and nothing notices.

[045](045-source-trust.md) checks freshness of external sources,
[050](050-stop-conditions.md) §2 invalidates evidence when the code or
environment changes, [048](048-docs-sync.md) keeps docs aligned with code,
[061](061-grounding-generated-code.md) grounds code against the repository and
[063](063-git-and-log.md) makes git the content authority. What is missing is
the **context itself**: a snapshot with a hash, re-validated at the effect
boundary, and invalidated when it changed.

## Solution

### 1. Every read is a snapshot, not a memory

- Reading a file records its content hash (the git blob id when tracked), the
  commit or working-tree state it came from, and when it was read.
- The context pack stores the snapshot reference next to the text, so a plan
  can be checked against the state it was built on.
- A summary or a remembered excerpt is not a snapshot; it carries no hash and
  cannot be the basis of an edit.

### 2. Re-validate at the effect boundary

- Before any write, command or apply, the kernel re-checks the hash of the
  target and of the dependencies the plan relies on.
- The check happens at the moment of the effect, not once at session start;
  a hash match ten steps ago proves nothing now.
- A mismatch invalidates the affected context before the effect, not after the
  damage.
- For an opaque shell or runner effect the target is not statically known: the
  kernel pre-checks the plan's declared dependencies and tool-mediated write
  targets, records before/after workspace hashes around the effect, and reports
  any overwritten stale read as a conflict (§5). The OS sandbox bounds which
  paths the effect can reach ([060](060-capability-envelope.md) §1).

### 3. Invalidate, re-read, then decide

- On a mismatch: invalidate the affected part of the context, re-read the file
  or diff, and update the plan.
- If the change contradicts the task premise — the goal, the API, the
  acceptance check — stop and ask ([039](039-clarification-protocol.md)); a
  re-planned task records the reason
  ([015](015-plan-approval.md)).
- Never write the stale view over the newer content; that is data loss, not a
  merge.
- **Unattributed and out-of-band changes.** A hash and before/after state show
  what changed, not who changed it. An actor is known only from a record: a git
  commit author or trailer ([063](063-git-and-log.md) §2–§3), the log actor
  chain ([031](031-audit-trail.md) §2), or the user's confirmation
  ([019](019-cross-session-memory.md) §4). A same-user process writing directly
  to the filesystem is outside the audit's control ([031](031-audit-trail.md)
  §4). The kernel therefore records the conflict as an `unattributed`
  out-of-band change — path, old and new hash, time and detection point — and
  never guesses whether it was the user, another agent or a third party
  ([024](024-epistemic-status.md) §6). The decision below depends on the
  content, not the identity, and is the same for the user's own edits: a change
  that does not contradict the contract is re-read and the snapshot updated; a
  change that contradicts the premise, acceptance check or API is shown as a
  diff and asked; an unapproved change to a Protected Path or guard stops
  effectful work and is confirmed or restored by the user
  ([085](085-guarded-config.md) §5–§6). A user-confirmed out-of-band edit is
  recorded as an approved change with its approval id; added lines pass the
  injection scan ([052](052-memory-poisoning.md) §4) before the baseline is
  updated. An unattributed change is never recorded as approved and is never
  attributed to the user or the agent without evidence. To keep collisions
  rare, the agent works on its task branch or worktree while the user edits
  elsewhere ([084](084-branch-first.md) §3).

### 4. Track every plan dependency

- Watch all inputs the plan depends on: files to read and edit, configuration,
  lockfiles, schemas and architecture decisions
  ([031](031-audit-trail.md), [056](056-architecture-integrity.md)).
- Checking only the file being edited misses the dependency that changed
  underneath it.
- **Dependency scope is defined.** Three classes are tracked: the files
  explicitly bound as plan inputs (by hash, resolved from the reads the plan
  relies on), the files currently in the active context pack that the task
  actually used, and global workspace config/lockfile/schema files. An
  unrelated session read is not a dependency; a write to a file outside the
  bound set that turns out to be an undeclared input is caught by the
  before/after hash comparison of §2 and reported as a conflict.

### 5. Concurrent writers are expected

- The user, another agent or a background process may write at any time
  ([037](037-multi-agent-coordination.md), [051](051-coordination-overhead.md)).
- A separate hash check followed by a write is not optimistic concurrency: an
  intervening writer can update the target between the check and the replace.
  Writes require a storage backend that atomically commits only if the expected
  version (content hash) still matches — compare-and-swap — or every writer
  participating in one shared commit protocol. Conflict on mismatch, then merge
  or ask — never last-write-wins.
- Where the backend cannot provide atomic compare-and-swap, the change is staged
  separately (a patch or new file) and applied through the kernel git service
  ([063](063-git-and-log.md) §2, [060](060-capability-envelope.md) §1); the
  system does not claim safe in-place direct writes to a shared worktree.
- Locks are used only for genuinely exclusive resources (a migration, a port);
  locking the whole workspace defeats parallel work.

### 6. Measurement and boundary

- Record stale detections, invalidations, conflicts and re-plans; show "read at
  X, now Y" next to the result ([014](014-logging-and-weekly-review.md)).
- Content hashes are the authority; a file watcher is an optimization and may
  miss events, so it cannot replace the check.
- v1: hash-based snapshots, effect-boundary validation and optimistic
  concurrency. No watcher daemon as the source of truth and no automatic merge
  of conflicting intent.

## Rationale

- The failure is temporal: correct context becomes stale, and a check at the
  point of use is the only place that sees it.
- Hashes are cheap, exact and already available from git, which the system
  already trusts as the content authority.
- Optimistic concurrency fits multi-writer reality better than a workspace-wide
  lock, which blocks the collaboration it is meant to protect.
- Failing before the effect keeps the failure visible and harmless instead of
  discovering it in the diff.
