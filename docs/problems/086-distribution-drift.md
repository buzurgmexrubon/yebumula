# Problem 086 — Distribution drift: the rules that update themselves

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — the version-scoped distribution cache is durable install state, not disposable cache; a removed entry is reinstalled from its pinned release (§1, with [009](009-local-storage.md) §5, [103](103-memory-map.md) §3 D6)
Amended: 2026-12-15 — this contract (§6) covers rule-file copies, not runtime environments; deploy and environment parity is [104](104-deploy-and-environment-parity.md)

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
runs — and the record of the install is itself an unprotected file, so a
modified rule can be relabelled "project-owned" and pass.

The existing rules name the pieces: [085](085-guarded-config.md) makes the
guard files a protected path and re-checks them after every change, but does not
say that every project runs the same version; [031](031-audit-trail.md) records
configuration changes; [033](033-merge-gate.md) §2 ties approval to exact
content; [036](036-agent-as-attack-surface.md) treats the CLI as an attack
surface; [060](060-capability-envelope.md) bounds what an install may touch;
[013](013-permissions-and-approvals.md) classifies the effects of writing them;
[041](041-backup-restore.md) §2 sets a configuration RPO of "on every change"
and §4 requires a restore drill. What is missing is the **distribution
contract**: one versioned source, an install that is provable and reversible,
and a check that covers every distributed file.

## Solution

### 1. One versioned source, pinned at install

- The rules have one source repository. Each release is a version tag on a
  commit, signed, and its artifacts are immutable. This is the only source;
  a marketplace listing or a copied cache is not.
- The installer accepts only a **pinned version** (version plus source commit)
  and verifies the signature against a release key pinned out of band at
  bootstrap — a key shipped with the release proves nothing. A signed rotation
  or revocation note replaces the pin; a signature from an unknown key is
  refused. "Latest" is resolved to a pin by the user, never by the installer
  silently ([021](021-slopsquatting.md) §1).
- Two placement modes, declared per project: **copies with an ownership
  marker** where the project must be self-contained (CI, branches, a clone on
  another machine), and **symlinks** into a per-machine cache where the rules
  must be identical across projects.
- The cache is **version-scoped**: `cache/<version>/…`, one immutable,
  read-only entry per version, and each project's links point at its own
  pinned version. Two projects may run different versions; updating one does
  not change the other. It is durable install state, not the disposable cache
  of [009](009-local-storage.md) §5: cache cleaning leaves it alone, and a
  removed entry is reinstalled from its pinned release
  ([103](103-memory-map.md) §3 D6).
- A local change is never made in place. It goes to the source as a new version,
  or to a project-owned file next to the distributed one. A project that wants
  to fork a symlinked rule switches to copy mode.

### 2. The manifest, the markers, and their own protection

- The install writes one manifest per project: version, source commit, install
  time, placement mode, and per file: path, kind (hook, hook library, skill,
  agent, rule, output style, settings block, memory block), sha256, ownership
  (distribution-owned or project-owned), and backup path.
- Each distribution-owned file carries an ownership marker: version, source
  commit, file hash. The marker and the hash together answer "is this file
  still what the release shipped?" — the marker alone can be copied, the hash
  alone cannot tell a distributed file from a project file.
- **The manifest is a guard file.** It joins the protected list in
  [085](085-guarded-config.md) §1; its changes are recorded in the audit log as
  configuration changes that alter the guards ([031](031-audit-trail.md) §1)
  and go through the ask/block path of 085 §3.
  Its hash is chained into the audit record, and `--check` verifies that chain
  before trusting any entry. A manifest that cannot be verified fails closed —
  otherwise a writable manifest could relabel a modified guard as
  "project-owned" or rewrite the expected hash.
- Hashes are taken over canonical form: raw bytes with line endings normalized
  to LF for scripts and rules, JSON with sorted keys and no insignificant
  whitespace for settings, the exact lines of the managed `CLAUDE.md` block.
  Reformatting is not a modification.
- The manifest is written last, after every file is in place, and its hash is
  appended to the audit log ([031](031-audit-trail.md) §3).

### 3. `--check` covers every distributed file, not only hooks

- Hash and compare every distribution-owned file: hooks and hook libraries,
  skills, agents, standards, output styles, the managed settings entries and
  the single managed `CLAUDE.md` block.
- The state of a file comes from the manifest, not from guessing:
  - `ok` — distribution-owned, hash matches;
  - `missing` — distribution-owned, absent: drift;
  - `modified` — distribution-owned, hash differs: drift;
  - `project-owned` — recorded as project-owned: not drift, but listed;
  - `unknown` — no manifest entry, or a malformed/unknown marker: drift, and
    the user decides keep-as-project-owned (a manifest change) or replace.
- Two different hash failures are never conflated: a **release artifact** that
  does not match its manifest aborts the install (fail closed, §5); an
  **installed file** that does not match is drift and is reported, never
  silently repaired.
- Report the machine-wide inventory: every project and the version it runs, so
  "who is on the old rules" is one command. The inventory is a user-level
  registry updated on install and on session-start `--check`, with automatic
  pruning or a staleness marker for moved/deleted paths — never a full-disk
  scan.
- `--check` is read-only, exits non-zero on drift, and runs at session start
  next to the guard-integrity check ([085](085-guarded-config.md) §4). A check
  that fixes what it finds cannot be used as evidence.

### 4. Update: idempotent, backup-first, atomic, ownership-scoped

- Resolve the pinned target, verify signature and release hashes, take a lock,
  then write. A second installer waits or fails cleanly; it never interleaves.
- **Backup once per epoch.** The first update of a project to a target version
  backs up the replaced files and the current project settings into one
  per-project directory keyed by `(from-version, target-version, epoch)` with an
  active pointer for in-progress recovery. Recovery runs and re-runs of the
  same target in the same epoch reuse it; a new epoch (an upgrade–rollback–with
  project edits–upgrade cycle) gets a new directory. A completed rollback that
  passes `--check` archives the consumed backup directory, so stale backups are
  never reused. This is the configuration backup of
  [041](041-backup-restore.md) §1-2 at "on every change", with a manifest of
  sizes and checksums; the rollback target is verified by `--check` after a
  restore attempt, which is the drill of [041](041-backup-restore.md) §4.
- **Copy mode.** Write a temp file in the target directory, fsync, parse the
  result (settings as JSON, hook scripts with `bash -n`, rules with the docs
  checker), then rename over the target. The managed `CLAUDE.md` block is one
  fenced block replaced the same way; the rest of the file is untouched.
  Settings are merged key by key into a managed section, not replaced wholesale.
  Only distribution-owned files (marker present and hash matching the manifest)
  are replaced; a project-owned file, or a distribution file whose hash
  differs, is reported and skipped with a diff ([085](085-guarded-config.md)
  §3), and the user decides keep (it becomes project-owned) or replace.
- **Symlink mode.** The version directory is installed into the cache once,
  verified, and made read-only to the agent ([060](060-capability-envelope.md)
  §2). Updating a project re-points each managed symlink with a temp symlink
  plus rename, so each link switches atomically; rollback re-points the links
  to the previous version directory. No per-project "keep" applies: a shared
  file has one owner, and a fork is copy mode.
- **Copy mode is detectable-partial, not all-or-nothing.** A multi-file tree
  cannot be renamed atomically, so an interrupted copy-mode update can leave
  some files new. This is the chosen failure behaviour: the manifest still
  names the old version, so the state is never reported as installed, and
  effectful work refuses it (§5). Recovery is re-running the same target
  (idempotent — matching files are not rewritten) or rolling back.
- **Idempotent.** Re-running the same pinned version is a no-op. `--dry-run`
  prints the exact file and settings-key diff; writes outside a TTY require
  `--yes`.

### 5. Failure behaviour

- Invalid or missing manifest, failed manifest verification, unsigned or
  unpinned release, release-artifact hash mismatch: fail closed. Nothing is
  installed, and effectful work does not start on a ruleset that is not the
  pinned one ([013](013-permissions-and-approvals.md) §8,
  [060](060-capability-envelope.md) §6).
- Interrupted update: manifest names the old version; `--check` reports the
  mixed state and effectful work refuses; the run is completed or rolled back,
  not patched by hand.
- Installed file modified, unknown marker, or file absent from the manifest:
  drift; reported and skipped, never overwritten. The escape hatch is a
  manifest ownership change approved through 085 §3, not a quiet overwrite.
- Two installers at once: lock; the second reports the holder and exits non-zero.
- A rollback that fails mid-way: same recovery as an interrupted update — re-run
  the target version or roll back again; the backup is never deleted until
  `--check` passes on the restored version.

### 6. Measurement and boundary

- Metrics: projects per version, cache entries per version, drift detections by
  kind, skipped files that became project-owned, manifest verification
  failures, mixed-state detections, update failures and rollbacks, time from
  release to update, `--check` false positives
  ([014](014-logging-and-weekly-review.md) §4, [031](031-audit-trail.md) §5).
- Target: every project reports its version; zero `modified` files that nobody
  chose; no project runs a version it cannot name.
- v1: one source repository, signed pinned releases with an out-of-band key,
  manifest and markers that are themselves guarded files, full `--check` with a
  project × version inventory, copy and version-scoped symlink placement,
  idempotent backup-first atomic-per-file update with ownership-scoped
  replacement and rollback, fail-closed behaviour. No hot-reload of a running
  session (restart on a new ruleset), no automatic merge of local edits, no
  public marketplace, no distribution to machines the user does not control.
  Runtime environments the product runs in — deploy, parity, rollback — are
  [104](104-deploy-and-environment-parity.md), not this document.

## Rationale

- This is [085](085-guarded-config.md) one layer out. There the guard files must
  be provably the ones that were audited; here every project must be provably
  running the release that was reviewed. A hash, a marker and a pinned version
  make "which rules is this project running" answerable instead of assumed.
- The manifest decides what is drift, so the manifest cannot be an ordinary
  file: a writable record of hashes is a way to bless a modified guard. Guarding
  it and chaining it into the audit log moves the trust root out of the tree it
  describes.
- Hooking `--check` on hooks only is exactly the failure it should catch: the
  one file class that is checked cannot drift, and everything that can drift is
  not checked.
- Version-scoping the symlink cache is what makes two placement modes one
  design: a shared file is only safe when every project points at its own
  immutable version, and an atomically swapped link is the symlink-mode
  equivalent of an atomic rename.
- Manifest-last plus idempotent writes turn an interrupted update into a
  detectable state rather than a silent mixture; the recovery is re-running the
  same version, which needs no special repair path.
- Ownership scoping lets a project fork a rule deliberately: the fork is
  recorded as project-owned, visible in `--check`, and never overwritten — the
  alternative, overwriting, loses the user's change and teaches them to
  distrust updates.
- Pinning and signing before writing is what keeps the distribution channel from
  becoming the attack surface described in
  [036](036-agent-as-attack-surface.md); an update is a change with a rollback
  plan ([034](034-update-policy.md) §4, [033](033-merge-gate.md) §2).
