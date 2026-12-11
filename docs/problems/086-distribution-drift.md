# Problem 086 — Distribution drift: the rules that update themselves

Status: accepted
Date: 2026-12-11

## Problem

The rules that govern the agent — standards, output styles, agent definitions,
skills, hooks, shared hook libraries, settings and the memory block — do not
live in one place. The source repository holds them; the installed plugin cache
holds a copy; every project holds a copy under `.claude/`; the user level holds
another under `~/.claude/`; each machine merges settings its own way. They
diverge. A fix lands in the source and reaches none of the ten projects that
use it. A project "fixes" a blocked hook by editing the copied script. An old
hook from last year keeps running next to a new skill. The source says one
thing, the project runs another, and nothing fails.

The installer makes it worse in the ways that matter. The plugin's `--check`
hashes only the hooks, so skills, agents, rules and the `CLAUDE.md` block drift
invisibly. The `CLAUDE.md` write is not atomic: an interrupted run leaves half a
block. Project settings are not backed up before a merge. Every run creates a
new backup directory instead of reusing one. The plugin source is not pinned, so
"update" means whatever the marketplace serves that day. A hand-edited skill
looks exactly like a distributed one. Nothing records which version a project
runs.

The existing rules name the pieces: [085](085-guarded-config.md) makes the
guard files a protected path and re-checks them after every change, but does not
say that every project runs the same version; [031](031-audit-trail.md) records
configuration changes; [033](033-merge-gate.md) §2 ties approval to exact
content; [036](036-agent-as-attack-surface.md) treats the config as an attack
surface; [060](060-capability-envelope.md) bounds what an install may touch;
[013](013-permissions-and-approvals.md) classifies the effects of writing them.
What is missing is the **distribution contract**: one versioned source, an
install that is provable and reversible, and a check that covers every
distributed file.

## Solution

### 1. One versioned source, pinned at install

- The rules have one source repository. Each release is a version tag on a
  commit, signed, and its artifacts are immutable. This is the only source;
  a marketplace listing or a copied cache is not.
- The installer accepts only a **pinned version** (version plus source commit),
  verifies the signature and the release manifest before writing anything, and
  refuses an unpinned or unverifiable source. "Latest" is resolved to a pin by
  the user, never by the installer silently
  ([021](021-slopsquatting.md), [027](027-mcp-trust.md)).
- Two placement modes, declared per project: **copies with an ownership marker**
  where the project must be self-contained (CI, branches, a clone on another
  machine), and **symlinks** into a shared per-machine cache where the rules
  must be identical across projects. A symlink is not a copy: there is one file,
  and a hand edit changes every project — so symlinked rules are read-only to
  the agent.
- A local change is never made in place. It goes to the source as a new version,
  or to a project-owned file next to the distributed one
  ([085](085-guarded-config.md) §1).

### 2. The install manifest: what was installed, from where, as what

- The install writes one manifest per project: version, source commit, install
  time, placement mode, and per file: path, kind (hook, hook library, skill,
  agent, rule, output style, settings block, memory block), sha256, ownership
  (distribution-owned or project-owned), and backup path.
- Each distribution-owned file also carries an ownership marker in its header:
  version, source commit, file hash. The marker and the hash together answer
  "is this file still what the release shipped?" — the marker alone can be
  copied, the hash alone cannot tell a distributed file from a project file.
- The manifest is the commit record of an install: it is written last, after
  every file is in place ([031](031-audit-trail.md) §3).

### 3. `--check` covers every distributed file, not only hooks

- Hash and compare every distribution-owned file: hooks and hook libraries,
  skills, agents, standards, output styles, the managed settings entries and
  the single managed `CLAUDE.md` block.
- Report per file: `ok`, `missing`, `modified` (hash differs, marker present),
  `foreign` (no marker — project-owned or unknown). Report the machine-wide
  inventory: every project and the version it runs, so "who is on the old
  rules" is one command.
- `--check` is read-only, exits non-zero on drift, and runs at session start
  next to the guard-integrity check ([085](085-guarded-config.md) §4). Drift is
  reported, never silently repaired: a check that fixes what it finds cannot be
  used as evidence.

### 4. Update: idempotent, backup-first, atomic, ownership-scoped

- Resolve the pinned target, verify signature and manifest hashes, take a lock,
  then write. A second installer waits or fails cleanly; it never interleaves.
- **Backup once.** Existing files and the current project settings are backed
  up into one per-project, per-version directory that is reused, not recreated
  on every run. The backup is what rollback restores.
- **Atomic per file.** Write a temp file in the target directory, fsync, parse
  the result (settings as JSON, hook scripts with `bash -n`, rules with the docs
  checker), then rename over the target. The managed `CLAUDE.md` block is one
  fenced block replaced in the same way; the rest of the file is untouched.
  Settings are merged key by key into a managed section, not replaced wholesale.
- **Ownership-scoped replacement.** Only files that are distribution-owned
  (marker present and hash matches the manifest) are replaced. A project-owned
  file, or a distribution file whose hash differs, is reported and skipped with
  a diff; the user decides keep (it becomes project-owned and leaves the
  distribution) or replace (the edit is lost, and the diff was shown first).
- **Idempotent.** Re-running the same pinned version is a no-op — hashes match,
  nothing is written. An interrupted run leaves the old manifest in place, so
  the project reads as a mixed state; recovery is re-running the same version
  (safe, idempotent) or rollback to the previous one from its backup and
  manifest.
- `--dry-run` prints the exact file diff and the settings-key diff; writes
  outside a TTY require `--yes`.

### 5. Failure behaviour

- Invalid or missing manifest, hash mismatch, unsigned or unpinned release,
  unknown marker: fail closed. Nothing is installed, and effectful work does not
  start on a ruleset that is not the pinned one
  ([013](013-permissions-and-approvals.md) §8, [060](060-capability-envelope.md)
  §6).
- Interrupted write: the manifest still names the old version; `--check`
  reports the mixed state and refuses; the run is completed or rolled back, not
  patched by hand.
- Hand-edited or foreign file: skipped and reported, never overwritten
  ([085](085-guarded-config.md) §3). The escape hatch is the manifest entry
  changing ownership, not a quiet overwrite.
- Two installers at once: lock; the second reports the holder and exits non-zero.
- A rollback that itself fails mid-way: same recovery as an interrupted update —
  re-run the target version or roll back again; the backup is never deleted
  until a `--check` passes on the new version.

### 6. Measurement and boundary

- Metrics: projects per version, drift detections by kind, skipped files,
  update failures and rollbacks, time from release to update, `--check`
  false positives, hand edits that became project-owned files
  ([014](014-logging-and-weekly-review.md) §4,
  [031](031-audit-trail.md) §5).
- Target: every project reports its version; zero `modified` files that nobody
  chose; no project runs a version it cannot name.
- v1: one source repository, signed pinned releases, manifest and markers,
  full `--check` with a project × version inventory, copy-or-symlink placement,
  idempotent backup-first atomic update with ownership-scoped replacement and
  rollback, fail-closed behaviour. No hot-reload of a running session (restart
  on a new ruleset), no automatic merge of local edits, no public marketplace,
  no distribution to machines the user does not control.

## Rationale

- This is [085](085-guarded-config.md) one layer out. There the guard files must
  be provably the ones that were audited; here every project must be provably
  running the release that was reviewed. A hash, a marker and a pinned version
  make "which rules is this project running" answerable instead of assumed.
- Hooking `--check` on hooks only is exactly the failure it should catch: the
  one file class that is checked cannot drift, and everything that can drift is
  not checked.
- Manifest-last turns an interrupted update into a detectable state rather than
  a silent mixture; with idempotent writes the recovery is re-running the same
  version, which needs no special repair path.
- Ownership scoping lets a project fork a rule deliberately: the fork is
  recorded as project-owned, visible in `--check`, and never overwritten — the
  alternative, overwriting, loses the user's change and teaches them to distrust
  updates.
- Pinning and signing before writing is what keeps the distribution channel from
  becoming the attack surface described in
  [036](036-agent-as-attack-surface.md); a marketplace that serves "whatever is
  latest" is an unpinned dependency ([021](021-slopsquatting.md)).
- Backup reuse and rollback from a passing manifest make an update reversible,
  which is what lets it be routine ([033](033-merge-gate.md) §2 applies the same
  rule to merges: approval and recovery are tied to exact content).
