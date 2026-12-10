# Problem 009 — Where state, configuration, and secrets live

Status: accepted
Date: 2026-12-10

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
| Project state | `<project>/.yebumula/` | sessions, log, board projection, evidence, artifacts, worktrees | ignored |
| Global | `~/.config/yebumula/` (config), `~/.cache/yebumula/` (cache) | defaults, model routing, budgets; disposable cache | no |
| Secrets | OS keychain | API keys and tokens | never on disk |

The rules are enforced by one storage module; no feature picks its own path.

### 2. Precedence

`global config < project config < task contract`. Defaults live in the global
config; a task may override its own budget ([001](001-evidence-and-stopping.md)),
and the override is recorded in the attempt ledger, not silently applied.

### 3. Secrets

- Secrets are stored in the OS keychain: macOS Keychain, libsecret on Linux,
  Windows Credential Manager.
- Config and state hold only a **handle** (a name such as `anthropic`), never the
  value.
- Secrets are never written to logs, evidence, artifacts, error messages, chat
  transcripts or tool output; the redaction happens at write time.
- If a secret does reach a transcript, the key is rotated first: clearing the
  session does not erase the stored transcript or what the provider already
  received.
- A machine without a keychain (headless CI) reads secrets from environment
  variables; the same rule applies — the value never reaches disk.

### 4. State

- `.yebumula/` sits at the project root and is added to the project's
  `.gitignore` on first use.
- Created with mode `0700`; files with `0600`.
- It is per working copy: two clones of the same repository have separate state.
  The board is a projection of the append-only log
  ([003](003-progress-board.md)), so losing `.yebumula/` loses history but not
  correctness.
- Sharing or moving state is an explicit command, never an implicit sync.

### 5. Cache

- Everything in `~/.cache/yebumula/` can be deleted at any moment and is rebuilt
  on demand: fetched documentation, model and tool catalogues, tokenizers.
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
- The append-only log plus derived board means the fast-changing layer can be
  deleted without losing what the design promises to keep.
