# Problem 007 — Separating workspace, project, and task

Status: accepted
Date: 2026-12-10
Amended: 2026-12-15 — clients of the supervisor: the web UI (browser or thin desktop shell), TUI and CLI (§4; [100](100-control-surface.md))
Amended: 2026-12-15 — one project event log in `.yebumula/logs/` with a session id; the per-session text archive is `.yebumula/transcripts/` (§2, §5, with [014](014-logging-and-weekly-review.md) §3, [103](103-memory-map.md) §3)

## Problem

Tools organize work differently: Claude Code has workflow, agent and subagent;
Final Cut Pro has library → event → project. Which structure should yebumula
use, and where does each thing live?

## Solution

### 1. Two axes, not one

- **Organization axis:** workspace → project → task → attempt → artifact.
- **Execution axis:** supervisor → worker → verifier; a subagent is a scoped
  worker instance.
- The two axes are separate. A workspace/project hierarchy does not replace an
  execution model, and an execution model does not replace organization.

### 2. Organization axis

- **Workspace** — one environment and root (a repository or a machine). It holds
  configuration defaults, never secrets.
- **Project** — a goal with its task tree; it may span several sessions.
- **Task** — a node in the tree with a contract and a state
  ([004](004-small-steps.md)).
- **Attempt** — one execution of a task (the ledger entry,
  [001](001-evidence-and-stopping.md)).
- **Artifact** — outputs: diffs, files, reports.
- **Session** — one bounded runtime invocation of the supervisor attached to a
  project; the project keeps one append-only event log under `.yebumula/logs/`
  in which every record carries its session id ([014](014-logging-and-weekly-review.md)
  §3, [103](103-memory-map.md) §3), and a session's redacted conversation text
  is archived under `.yebumula/transcripts/`. A session may cover several tasks
  ([003](003-progress-board.md) §1); a project spans sessions; a session never
  spans projects.
- **Identity mapping.** A project is identified by workspace + project id +
  repository root + remote (never a path string alone); a clone path, a linked
  worktree path, a branch and a task are attributes of an execution of that
  project ([069](069-wrong-working-directory.md) §1). Two clones of one remote
  are two checkouts of the same project, and a session names which one it is.

### 3. Execution axis

- The core supervises task nodes.
- Workers execute leaves; verifiers check evidence.
- Every leaf execution is a worker instance with its own context and contract
  ([006](006-agent-organization.md) §2). "Subagent" names a leaf spawned by a
  parent agent's role; in the v1 two-level boundary the planner dispatches all
  leaves and a worker does not recursively spawn subagents.

### 4. Storage

- Project state lives in `.yebumula/`, global configuration in
  `~/.config/yebumula/`, secrets in the OS keychain.
- **One supervisor process per project** hosts the kernel, the PTY and the
  local HTTP/socket server; the web UI (in a browser or the thin desktop
  shell), TUI and CLI are clients that talk to it over an authenticated local
  socket (127.0.0.1 / Unix socket) and hold no business logic. A headless run
  uses the same supervisor process, so gates and state are identical across
  surfaces ([100](100-control-surface.md) §1).
- The full model — precedence, permissions, redaction — is in
  [009](009-local-storage.md).

### 5. What the user sees

- One board per project ([003](003-progress-board.md)).
- One append-only project log under `.yebumula/logs/`; a session view is a
  filter over it by session id, and its chat text is archived under
  `.yebumula/transcripts/` ([103](103-memory-map.md) §3).
- Evidence per task; artifacts per attempt; every evidence record is an
  envelope ([002](002-proof-of-work.md) §3). Task acceptance evidence comes
  from the accepted attempt(s) and carries their attempt ids; failed attempts
  stay in the log as history, not as acceptance evidence.

## Rationale

- The FCP analogy (library → event → project) is an organization axis; the Claude
  analogy (workflow/agent/subagent) is an execution axis. Conflating them makes
  both harder to reason about.
- Project-local state is portable and survives a machine change; global config
  keeps defaults in one place.
- Gitignored state keeps the repository clean while the evidence stays auditable
  locally.
