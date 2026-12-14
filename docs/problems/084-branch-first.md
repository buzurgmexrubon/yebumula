# Problem 084 — Working on the default branch: protection too late

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — opening a merge request belongs to 033 §7; only unattended creation and automatic merging are out of v1 (§9)
Amended: 2026-12-12 — deleting a branch requires merged-state proof against the default, `-d` first as a second guard, a per-deletion confirmation and a pinned recorded head for `-D`, and never happens with an open request or unpushed work (§7, with 013 §3, 031 §3, 058 §1, 075 §1–§3)

## Problem

An agent edits files and commits on the default branch. The merge gate in
[033](033-merge-gate.md) protects the branch at push and merge time, but the
damage can happen earlier: the agent writes directly to the working tree,
creates a local commit on `main`, or edits a file before any branch exists. By
the time the gate sees the change, the default branch's working state has
already been changed, CI has not run on the intermediate commit, and the
review has nothing clean to look at.

The failure is common because the default branch is where the repository
already is. Nothing in the agent's start-up routine asks it to branch first,
and a small "one-line fix" looks like it does not deserve one. The result is a
history where the change that bypassed review is the one nobody can identify
afterwards, and parallel tasks on the same branch collide
([005](005-parallel-correctness.md)).

[033](033-merge-gate.md) §1 forbids pushing directly to a protected branch,
[013](013-permissions-and-approvals.md) gates repository changes and
[063](063-git-and-log.md) defines the git/log boundary. What is missing is the
**branch-first invariant**: the default branch is read-only from the first
edit, not from the first push.

## Solution

### 1. The default branch is read-only for the agent

- The kernel refuses writes to the repository working tree and commits when
  `HEAD` is the repository's default branch. Reads are allowed, and the
  kernel's own state/log/checkpoint store (`.yebumula/`,
  [009](009-local-storage.md) §4) is exempt so the interruption rules of
  [072](072-task-lifecycle.md) §5 and [083](083-lossless-interruption.md) keep
  working.
- The check runs before the first write, not at commit or push time; a write
  that would land on the default branch fails closed.
- The control is a read-only mount of the repository working tree (except
  `.yebumula/`) for the whole process tree while `HEAD` is the default branch
  ([060](060-capability-envelope.md) §1); a shell, build script or test runner
  is blocked at the OS level, not by a command-string check. Build caches,
  `TMPDIR` and language cache paths are redirected to scratch outside the
  repository ([060](060-capability-envelope.md) §8), so read/inspect commands
  do not crash on a read-only tree; the agent switches to a task branch or
  worktree before running any mutating or non-read-only shell subprocess.
- The refusal names the branch and the one action that resolves it: create a
  task branch (§2). It is not a dead end.
- A configured repository, including a docs repository, has no per-task or
  per-command exemption; the only exceptions are the per-incident emergency
  approval and the audited repository-level declaration of §5.

### 2. Branch before the first edit

- On task start the kernel creates `type/short-name` from the current `HEAD`
  (`feat/`, `fix/`, `chore/`, `docs/`), records the base commit and the task
  id, and only then permits writes. In an empty repository with an unborn
  `HEAD`, it records `base_commit: null` and asks the user whether to create an
  empty initial root commit on the declared default branch before creating the
  task branch (§6).
- **Dirty working tree fails closed.** If the tree or index on the default
  branch is dirty at task start, the kernel asks the user: carry the changes
  into the task branch, leave them behind by creating a separate clean
  worktree, or abort. It never silently carries unrelated human edits into the
  task branch.
- The agent never commits to the default branch "to save" work and never uses
  a stash as a hiding place for changes that should be on a task branch.
- A branch created by the user is reused only when it is clearly the task's
  branch; the agent does not adopt an unrelated branch silently
  ([069](069-wrong-working-directory.md)).

### 3. One task, one branch

- The default is one task, one branch. Two tasks share a branch only when the
  task graph declares them as one unit, and the plan says so
  ([004](004-small-steps.md) §1).
- Parallel tasks run in separate worktrees
  ([005](005-parallel-correctness.md), [008](008-isolation-supervision.md)),
  so their working trees cannot collide; a shared checkout with two active
  writers is refused.
- The branch records its owner, task id and base commit, so a merge can be
  tied back to the work that produced it ([031](031-audit-trail.md)).

### 4. Merge only through the gate

- A task branch reaches the default branch only through the merge gate of
  [033](033-merge-gate.md): required checks, independent approval tied to the
  diff hash, an owner and evidence.
- Direct commits to the default branch and force-push on the default or a
  protected branch are refused ([063](063-git-and-log.md) §3). On a task branch
  a rebase after an earlier push is allowed only via `--force-with-lease` with
  explicit approval and only when the branch is not shared; otherwise use merge.
  A branch-protection change is refused without the explicit, audited approval
  required by [033](033-merge-gate.md) §1 and
  [013](013-permissions-and-approvals.md).
- The agent does not merge its own branch; approval comes from a different
  actor, as [033](033-merge-gate.md) §1 requires.

### 5. Exceptions are explicit and rare

- An emergency change on the default branch needs an explicit, per-incident
  user approval with a stated reason, the exact diff and an audit record; a
  re-review happens within the fixed window ([033](033-merge-gate.md) §5). The
  diff is authored on a temporary branch or worktree first; the emergency
  applies that exact approved diff. Working-tree writes on the default branch
  stay blocked — the approval never turns the default branch writable.
- There is no standing "allow main" setting, no remembered approval and no
  "small change" exception. A bypass is an event, not a mode.
- A repository whose workflow genuinely requires direct commits (a generated
  mirror, for example) is declared as such at repository level, with an owner;
  the declaration is audited and reviewed like a branch-protection change. It
  is not a per-task or per-command switch.

### 6. Edge cases

- Detached `HEAD`: create a branch from the current commit; do not write in
  detached state.
- **Unborn `HEAD` (zero-commit repository):** there is no base SHA; record
  `base_commit: null` (unborn) and ask whether to create an empty initial root
  commit on the declared default branch before the task branch, rather than
  calling `git branch` against a nonexistent commit.
- Default branch unknown (empty repository, unusual remote): ask once; never
  guess a branch name ([069](069-wrong-working-directory.md)).
- Non-git workspace: the invariant does not apply, but the agent does not claim
  version control or undo; if the user expects git, it asks whether to
  initialise one.
- Branch name collision: suffix the name; never reuse an existing branch
  silently.
- Merge conflict: resolve on the task branch and re-run the checks; never
  resolve on the default branch.

### 7. Deleting a branch: prove it, then delete it

- **Merged state is proven against the default branch.** A task branch is
  deleted only when `git merge-base --is-ancestor <branch> <default>` exits 0
  — equivalently, `git branch --merged <default> --list <branch>` names it —
  and the default-branch SHA it was proven against is recorded. A squash or
  rebase merge has no ancestry in the default branch: there the proof is the
  provider's merged state for that merge request, together with the approved
  diff hash ([033](033-merge-gate.md) §2) and the commit
  ([033](033-merge-gate.md) §7, [050](050-stop-conditions.md) §2). "I merged it
  earlier" is not proof in either case.
- **`-d` is the second guard, not the proof.** `git branch -d` refuses a branch
  not merged into its upstream or `HEAD`; but a pushed branch has an upstream,
  and git then compares against that upstream, so `-d` can succeed on a branch
  never merged into the default. For a squash/rebase merge where the provider
  proof and approved diff hash succeed and the remote upstream is gone or
  non-ancestral, or when `HEAD` is another branch, the kernel detaches/checks
  out the default branch for the ancestral `-d` or permits an automated `-D`
  strictly gated on that completed provider-merge proof. The first bullet's
  check is the gate; a `-d` refusal is shown to the user, never silently worked
  around by `-D`.
- **`-D` is never pre-approved.** The unmerged commits are listed first
  (`git log <default>..<branch>`), and that one deletion needs a confirmation
  at that moment — a `-D` cannot be an item in the plan manifest, like backup
  deletion ([058](058-destructive-shortcuts.md) §1,
  [013](013-permissions-and-approvals.md) §3). Before the delete, the head is
  pinned (`git update-ref refs/keep/<task-id>/<branch> <sha>` or
  `refs/keep/<branch>-<short-sha>`, unique per task so a reused name never
  overwrites an earlier pin) and the branch name, the head SHA and the
  default-branch SHA are written to the audit log
  ([031](031-audit-trail.md) §3); without the pin, garbage collection makes the
  recorded SHA unrestorable after the reflog expires. The restore is
  `git branch <name> <sha>`, and the keep ref is removed only when the user
  discards the work.
- **Never with an open merge request, unpushed work or a live worktree.** The
  kernel checks three things by name: an open merge request for that head
  branch (provider query, [033](033-merge-gate.md) §7); commits reachable from
  no remote ref (`git branch -r --contains <sha>`, or
  `git rev-list --count @{u}..` for the upstream); and a checked-out worktree
  (`git worktree list --porcelain`, [005](005-parallel-correctness.md)) — a
  merged task's worktree is removed before its branch
  ([008](008-isolation-supervision.md)). In a local-only repository the remote
  checks are vacuously satisfied and the local proof is the whole proof; an
  unknown or unreadable state still means no deletion.
- **Remote deletion is an external effect.** The remote default is fetched and
  containment proven (`git merge-base --is-ancestor <remote-branch-sha>
  <remote-default-sha>`), or for a squash/rebase merge the same provider
  merged-state proof plus diff hash from the first bullet — verifying the
  remote branch SHA is the exact head SHA the provider merged — under a grant
  ([013](013-permissions-and-approvals.md) §3,
  [057](057-decision-authority.md) §2); a timed-out delete is ambiguous and is
  verified with `git ls-remote` and the effect ledger before any retry
  ([075](075-tool-failures.md) §1–§3). The agent does not delete remote
  branches unattended.
- **Stale branches are reported, not swept.** Branches that look stale are
  listed with their evidence — head SHA, merged state, age — for the user to
  decide; a bulk delete is the destructive shortcut
  ([058](058-destructive-shortcuts.md) §1) this rule exists to prevent.

### 8. Measurement

- Commits made directly on the default branch (target zero), branches per task,
  bypasses and their approvals, dirty-state carry-over failures, the time from
  branch to merge, and deletions without the §7 proof (target zero)
  ([014](014-logging-and-weekly-review.md) §4).
- A bypass is reported in the weekly review with its reason, not normalised as
  routine work.

### 9. Failure behaviour

- The branch cannot be created (permissions, disk, a locked repository): stop;
  no writes to the default branch.
- The default branch cannot be determined: stop and ask; do not write.
- Branch protection or the merge gate is unavailable: fail closed, no merge.
- A bypass is refused: the task stays on its branch; it does not fall back to
  committing on the default branch.
- A push is rejected because the branch is behind: rebase or merge on the task
  branch, re-run the checks, then retry; a pushed task branch that must rebase
  uses `--force-with-lease` only with explicit approval and only on the task
  branch; never force-push the default or a protected branch.
- A branch deletion whose safety cannot be verified — merged state unknown, a
  request or tracking state unreadable: no deletion; the branch is reported
  with what could not be checked.
- A forced rewrite or squash merge after review: the provenance chain records
  the reviewed diff hash, the provider's merged head SHA and the final default
  branch commit, linked in the audit log, so a rewritten commit cannot stand
  in for an unreviewed one ([033](033-merge-gate.md) §2,
  [063](063-git-and-log.md) §2).

### 10. Boundary

v1: the branch-first invariant for git repositories, one branch per task,
worktrees for parallel tasks, a read-only default branch for the agent,
proven-safe branch deletion and audited exceptions. Opening a merge request is
in v1 but goes through the preflight of [033](033-merge-gate.md) §7; no
unattended creation and no automatic merging, no branch-protection management
by the agent and no bypass without explicit approval. No bulk or unattended
branch deletion.

## Rationale

- Protection at push time is too late: the local edit is the first effect, and
  it is the one that must be isolated.
- Branch-first makes review, rollback and parallel work possible by
  construction; retrofitting them after a change already sits on the default
  branch is the expensive path.
- Carrying dirty changes to a new branch is safe and reversible; discarding or
  stashing them silently is how an agent loses a user's work.
- One task per branch gives every merge an owner and a base commit, which is
  what [033](033-merge-gate.md) needs to approve an exact diff.
- A rare, explicit, audited exception keeps the invariant credible without
  pretending emergencies never happen.
- A merged branch costs nothing to keep, while one wrong delete costs work that
  may not be recoverable; the merged-state proof, the `-d` refusal and the
  recorded head turn deletion from a cleanup habit into a decision with
  evidence.
