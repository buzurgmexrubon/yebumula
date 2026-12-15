# Problem 009 — Where state, configuration, and secrets live

Status: accepted
Date: 2026-12-10
Amended: 2026-12-14 — the evidence-only reasoning archive is part of project state (§1, §4, with [099](099-model-reasoning-archive.md) §1)
Amended: 2026-12-15 — the project-state directory map, the user-level memory root and the rebuildable `index/` are defined by the memory map [103](103-memory-map.md); the distribution cache is not disposable cache (§1, §4, §5, with [103](103-memory-map.md) §3, [086](086-distribution-drift.md) §1)

## Problem

The agent produces three kinds of data with different lifetimes and risks:

1. **State** — sessions, the append-only log, board projection, evidence,
   artifacts, worktrees. Large, frequently written, specific to one working copy.
2. **Configuration** — defaults, model routing, budgets. Small, hand-edited, and
   shared across projects.
3. **Secrets** — API keys and tokens.

Putting all three in one place breaks one thing or another: project state inside
the repository pollutes git and leaks into commits; configuration inside each
project is copied and drifts; secrets in any plain file are a leak waiting to
happen. Where does each layer live?

## Solution

### 1. Three layers

| Layer | Location | Content | In git |
| --- | --- | --- | --- |
| Project state | `<project>/.yebumula/` | `logs/`, `transcripts/`, `artifacts/`, `reasoning/`, `quarantine/`, `reports/`, `index/`, `drafts/`, `audit/`, `state/` — the store map is [103](103-memory-map.md) §3 | ignored |
| Project config | `<project>/yebumula.toml` | per-project policy and overrides | committed (Protected Path) |
| Curated team memory | `.claude/` (when the host injects it; else `.yebumula/memory/`) | STATUS, DECISIONS, REMOVED, QNA, LESSONS, READINESS | committed when in `.claude/` (Protected Path); local and gitignored when in `.yebumula/memory/` |
| User memory | `~/.local/share/yebumula/` (`%LOCALAPPDATA%\yebumula\` on Windows) | personal lessons that cross projects ([011](011-learning-from-failures.md) §5) | no |
| Global | `~/.config/yebumula/` (config), `~/.cache/yebumula/` (cache) | defaults, model routing, budgets; disposable cache | no |
| Secrets | OS keychain | API keys and tokens | never on disk |

The rules are enforced by one storage module; no feature picks its own path.
The subdirectories of `.yebumula/` and their owners are the memory map's
registry ([103](103-memory-map.md) §3); a new subdirectory is added there
first.
Curated memory lives in one place per project ([019](019-cross-session-memory.md)
§1): `.claude/` when the host injects memory (git-tracked, protected), otherwise
`.yebumula/memory/`; runtime logs, evidence and worktrees are always gitignored
under `.yebumula/`.

### 2. Precedence

`global config < project config < task contract`. Defaults live in the global
config; a task may override its own budget ([001](001-evidence-and-stopping.md)),
and the override is recorded in the attempt ledger, not silently applied.

- **Project config is `<project>/yebumula.toml`**, committed to git and
  versioned with the project; it holds project policy (including the network
  and package policy of [013](013-permissions-and-approvals.md) §2) and is a
  Protected Path ([013](013-permissions-and-approvals.md) §2). Machine-local
  overrides that must not be committed live in `~/.config/yebumula/`; a local
  override file in `.yebumula/` is ignored by git.
- The Problem's warning is about copying the whole global configuration into
  every project; a small committed project file that overrides named keys is
  the explicit exception, and the effective config is shown with the layer each
  value came from.

### 3. Secrets

- Secrets are stored in the OS keychain: macOS Keychain, libsecret on Linux,
  Windows Credential Manager.
- Config and state hold only a **handle** (a name such as `anthropic`), never the
  value.
- A machine without a keychain (headless CI) reads secrets from environment
  variables; the same rule applies — the value never reaches disk.
- **Managed secrets stay out of model context.** The secrets broker injects
  the value at the egress boundary through an opaque handle
  ([013](013-permissions-and-approvals.md) §6,
  [036](036-agent-as-attack-surface.md) §2,
  [060](060-capability-envelope.md) §5). A managed value never appears in the
  model context, tool output, a child process environment or argv.
- **Redaction boundary.** One shared redaction module in the kernel is the
  source of truth for every store and every egress: logs, evidence, artifacts,
  transcripts, drafts, QNA and memory, tool output, audit metadata (paths,
  URLs, command lines, query filters, evidence references), exported packs and
  speech output. No feature implements its own redaction.
- **Rule set.** The redactor is deterministic: secret patterns (provider and
  key formats, connection strings — the shared rule list of
  [016](016-secret-safe-commits.md) §2 and §6), high-entropy strings, and exact
  matching of known secret values (keychain values and values seen in the
  session). A match is replaced with `[redacted]`. No model judges whether a
  value is a secret.
- **Where it runs.** Before any disk write, log append, evidence write, upload,
  export or speech output — at the persistence and egress boundary, on the
  exact bytes being written, not on a model summary.
- **Fail closed.** If the redactor cannot run, cannot complete, or cannot
  classify a value, the write, upload or speech is refused with the path and
  rule (never the matched value), or the segment is dropped and reported
  ([016](016-secret-safe-commits.md) §4,
  [080](080-input-modality.md) §7, [091](091-experience-packs.md) §3).
- **What the redactor can and cannot promise.** Exact match covers known
  values (keychain values and values seen); patterns cover common token
  formats and high-entropy strings. Transformed, truncated or split values and
  values never seen before can evade it, so for unmanaged secrets the guarantee
  is best-effort — not "never" — and the rotation procedure
  ([016](016-secret-safe-commits.md) §5) is the backstop. Redaction also runs
  before content leaves for a model provider or any other egress, not only
  before disk writes.
- **A leak is a rotation event.** If a secret does reach a store, upload or
  transcript, the kernel revokes the local token or handle, stops the affected
  task, and raises an urgent rotation alert to the user (the credential owner);
  the kernel cannot rotate a third-party credential and does not claim to. The
  procedure is [016](016-secret-safe-commits.md) §5; clearing the session does
  not erase a stored transcript or what a provider already received.
- **Append-only stores.** When a secret is found in an append-only store (log,
  evidence, lessons, memory, QNA), the kernel removes it through one audited
  exception: the affected record is rewritten or tombstoned, an audit record
  names the path and rule (never the value), and derived indexes are rebuilt.
  The append-only guarantee otherwise stands; the leak triggers a rotation
  event ([016](016-secret-safe-commits.md) §5).

### 4. State

- `.yebumula/` sits at the project root and is excluded from git without
  editing a tracked `.gitignore`: the kernel adds the path to
  `.git/info/exclude` and keeps a `.yebumula/.gitignore` containing `*` (or
  equivalent) inside the directory.
- Worktrees live outside the project working tree — default under
  `~/.cache/yebumula/worktrees/<project>/` — so grep, linters, build tools and
  file watchers do not scan them; they are rebuildable, unlike the log and
  evidence.
- Created with mode `0700`; files with `0600`.
- It is per working copy: two clones of the same repository have separate state.
  The board is a projection of the append-only log
  ([003](003-progress-board.md)).
- **`.yebumula/` is the source of truth, not disposable.** The append-only log,
  evidence and artifacts are durable data: losing them loses the history and the
  proof. Only the rebuildable parts — `index/` (derived indexes and projection
  materializations, [103](103-memory-map.md) §2–§3), expired quarantine
  entries and worktrees — may be deleted and rebuilt from the log, the curated
  memory and the workspace. The evidence-only reasoning archive
  ([099](099-model-reasoning-archive.md) §1) is durable per its own retention;
  its expiry or loss is a visible audit gap, never a state change. A
  whole-directory delete is data loss, not a cache clear.
- **Backup and export.** The log and evidence have an export path to a
  user-chosen archive with a manifest and checksums, and a restore verified by
  hash ([041](041-backup-restore.md)); the policy for backup targets, restore
  drills and retention is [041](041-backup-restore.md).
- Sharing or moving state is an explicit command, never an implicit sync.

### 5. Cache

- Everything in `~/.cache/yebumula/` can be deleted at any moment and is rebuilt
  on demand: fetched documentation, model and tool catalogues, tokenizers.
- The version-scoped distribution cache ([086](086-distribution-drift.md) §1)
  is the one exception: an entry is immutable and tied to a pinned release, so
  cache cleaning leaves it alone and a removed entry is reinstalled from that
  release, not recomputed.
- If losing a file would lose evidence, it does not belong in the cache.

### 6. Boundary

v1 is local only: no remote state, no team-shared workspace, no sync backend. A
remote backend is added only when a concrete requirement appears.

## Rationale

- The split follows the Python venv analogy: project-local state like `.venv`,
  global defaults like `~/.config/pip`, secrets like the keychain — each layer
  with its own lifetime and risk.
- Gitignored state keeps the repository clean and portable; global config keeps
  defaults in one place instead of copied per project; the keychain keeps keys
  out of files entirely.
- The append-only log plus derived board means the derived projections and
  worktrees can be rebuilt; the log and evidence are the source of truth, so
  they are backed up ([041](041-backup-restore.md)) and never treated as a
  disposable cache.
