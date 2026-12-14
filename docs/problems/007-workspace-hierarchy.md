# Problem 007 — Separating workspace, project, and task

Status: accepted
Date: 2026-12-10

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

### 3. Execution axis

- The core supervises task nodes.
- Workers execute leaves; verifiers check evidence.
- A subagent is a worker instance with a narrow contract and fresh context; it is
  not an organization unit.

### 4. Storage

- Project state lives in `.yebumula/`, global configuration in
  `~/.config/yebumula/`, secrets in the OS keychain.
- The full model — precedence, permissions, redaction — is in
  [009](009-local-storage.md).

### 5. What the user sees

- One board per project ([003](003-progress-board.md)).
- One log per session, append-only.
- Evidence per task; artifacts per attempt; every evidence record is an
  envelope ([002](002-proof-of-work.md) §3).

## Rationale

- The FCP analogy (library → event → project) is an organization axis; the Claude
  analogy (workflow/agent/subagent) is an execution axis. Conflating them makes
  both harder to reason about.
- Project-local state is portable and survives a machine change; global config
  keeps defaults in one place.
- Gitignored state keeps the repository clean while the evidence stays auditable
  locally.
