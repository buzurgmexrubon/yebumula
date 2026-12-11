# Problem 084 — Working on the default branch: protection too late

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — opening a merge request belongs to 033 §7; only unattended creation and automatic merging are out of v1 (§9)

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
- The refusal names the branch and the one action that resolves it: create a
  task branch (§2). It is not a dead end.
- A configured repository, including a docs repository, has no per-task or
  per-command exemption; the only exception is the audited repository-level
  declaration of §5.

### 2. Branch before the first edit

- On task start the kernel creates `type/short-name` from the current `HEAD`
  (`feat/`, `fix/`, `chore/`, `docs/`), records the base commit and the task
  id, and only then permits writes.
- Uncommitted changes in the working tree are carried to the new branch with a
  branch switch, not discarded and not stashed automatically. If carrying them
  is unsafe, the agent stops and asks.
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
- Direct commits to the default branch and force-push are refused
  ([063](063-git-and-log.md) §3). A branch-protection change is refused
  without the explicit, audited approval required by
  [033](033-merge-gate.md) §1 and [013](013-permissions-and-approvals.md).
- The agent does not merge its own branch; approval comes from a different
  actor, as [033](033-merge-gate.md) §1 requires.

### 5. Exceptions are explicit and rare

- An emergency change on the default branch needs an explicit, per-incident
  user approval with a stated reason, the exact diff and an audit record; a
  re-review happens within the fixed window ([033](033-merge-gate.md) §5).
- There is no standing "allow main" setting, no remembered approval and no
  "small change" exception. A bypass is an event, not a mode.
- A repository whose workflow genuinely requires direct commits (a generated
  mirror, for example) is declared as such at repository level, with an owner;
  the declaration is audited and reviewed like a branch-protection change. It
  is not a per-task or per-command switch.

### 6. Edge cases

- Detached `HEAD`: create a branch from the current commit; do not write in
  detached state.
- Default branch unknown (empty repository, unusual remote): ask once; never
  guess a branch name ([069](069-wrong-working-directory.md)).
- Non-git workspace: the invariant does not apply, but the agent does not claim
  version control or undo; if the user expects git, it asks whether to
  initialise one.
- Branch name collision: suffix the name; never reuse an existing branch
  silently.
- Merge conflict: resolve on the task branch and re-run the checks; never
  resolve on the default branch.

### 7. Measurement

- Commits made directly on the default branch (target zero), branches per task,
  bypasses and their approvals, dirty-state carry-over failures, and the time
  from branch to merge ([014](014-logging-and-weekly-review.md) §4).
- A bypass is reported in the weekly review with its reason, not normalised as
  routine work.

### 8. Failure behaviour

- The branch cannot be created (permissions, disk, a locked repository): stop;
  no writes to the default branch.
- The default branch cannot be determined: stop and ask; do not write.
- Branch protection or the merge gate is unavailable: fail closed, no merge.
- A bypass is refused: the task stays on its branch; it does not fall back to
  committing on the default branch.
- A push is rejected because the branch is behind: rebase or merge on the task
  branch, re-run the checks, then retry; never force-push the default branch.

### 9. Boundary

v1: the branch-first invariant for git repositories, one branch per task,
worktrees for parallel tasks, a read-only default branch for the agent and
audited exceptions. Opening a merge request is in v1 but goes through the
preflight of [033](033-merge-gate.md) §7; no unattended creation and no
automatic merging, no branch-protection management by the agent and no bypass
without explicit approval.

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
