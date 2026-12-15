# Problem 100 — The control surface: see everything, edit it, stop it

Status: accepted
Date: 2026-12-15

## Problem

The agent can do the work; the user must also be able to see it, change it and
stop it. The corpus already has the pieces: the board is a projection of the
log ([003](003-progress-board.md) §1), the workspace surfaces are chosen
([081](081-self-contained-workspace.md)), interruption is lossless
([083](083-lossless-interruption.md)), questions have a grammar
([088](088-question-interface.md)), grants and approvals are kernel-owned
([013](013-permissions-and-approvals.md)), and the supervisor with
authenticated local clients is fixed ([007](007-workspace-hierarchy.md) §4).

What is missing is the contract of the **control surface** itself. Today the
local dashboard is read-only and "never executes actions"
([003](003-progress-board.md) §3, §6; [081](081-self-contained-workspace.md)
§7), there is no single list of what the user must be able to see, no uniform
path for a user edit made in the interface, no interface-level stop-all, and no
statement of how an edit made while the agent is running interacts with it. A
user who is the principal ([057](057-decision-authority.md)) cannot be one if
the interface is a window instead of a console.

## Solution

### 1. One control API; every surface is a client

- The process model is owned by [007](007-workspace-hierarchy.md) §4: one
  supervisor per project hosts the kernel, the PTY and the local HTTP/socket
  server; clients hold no business logic. This document owns the **control API
  contract** between them: a versioned, typed set of queries and commands. A
  query reads the log and its projections; a command is a kernel operation that
  produces an audited record.
- **Web-first.** The supervisor serves one web UI on `127.0.0.1`
  ([003](003-progress-board.md) §3). A desktop app is the same UI in a thin
  shell (a native window and one installer); there is no second native UI
  codebase. CLI, TUI and headless mode are first-class clients of the same API
  with the same state and the same gates: every action available in the web UI
  has a CLI/TUI form and the reverse. A capability one surface cannot render
  (for example an image in a TUI) is declared as such; its state and actions
  remain reachable.
- **No second permission system.** Every command from a surface passes the
  same shared gate layer in the kernel — authentication, permission,
  ownership/scope, input validation and rate/usage limit — and then the domain
  rules of the owning document: plan grants
  ([013](013-permissions-and-approvals.md) §3), danger confirmation
  ([032](032-severity-ui.md) §3), answer parsing
  ([088](088-question-interface.md) §4), lifecycle transitions
  ([072](072-task-lifecycle.md) §1). A surface is a client of the kernel, never
  a bypass. [057](057-decision-authority.md) §3 owns what makes an action
  authoritative: a UI click is evidence of the user's decision only when it
  produces the matching kernel record (approval id, answer record, command).
- A user command carries the human actor chain
  ([031](031-audit-trail.md) §2: user identity and session id) and is recorded
  with the action, the target, the before/after hash where content changed, the
  result and the command id.

### 2. See everything

- **The inventory.** The interface can show every state the kernel knows for a
  project. At minimum:
  - tasks, lifecycle state, blockers and the condition that unblocks them
    ([072](072-task-lifecycle.md) §2), priorities and queue order
    ([038](038-work-in-progress.md));
  - the plan and its capability manifest, plan revisions and approvals
    ([015](015-plan-approval.md), [013](013-permissions-and-approvals.md) §3);
  - open questions and the answer record ([088](088-question-interface.md) §3);
  - grants, pending approvals and danger confirmations
    ([013](013-permissions-and-approvals.md) §3–4,
    [032](032-severity-ui.md) §3);
  - attempts, checks and results, evidence envelopes and acceptance status
    ([001](001-evidence-and-stopping.md), [002](002-proof-of-work.md) §3,
    [050](050-stop-conditions.md));
  - changed files and diffs, artifacts and their provenance
    ([062](062-artifact-contracts.md));
  - the log, traces and the explanation walk
    ([014](014-logging-and-weekly-review.md) §3,
    [078](078-observability.md) §1, §3);
  - budgets, spend and usage ([020](020-cost-control.md),
    [059](059-cost-runaway.md));
  - in-flight workers and tool calls, including `ambiguous` outcomes
    ([075](075-tool-failures.md) §3);
  - curated memory, candidates and the knowledge state
    ([019](019-cross-session-memory.md) §1–§2);
  - configuration and the guards in force ([085](085-guarded-config.md));
  - findings, incidents and audit records
    ([092](092-security-finding-gate.md), [031](031-audit-trail.md));
  - archived model reasoning, only through the dedicated audit read
    ([099](099-model-reasoning-archive.md) §4).
- **Nothing hidden by omission.** If the kernel holds an item, the interface
  exposes a route to it. Unrecoverable redacted content
  ([009](009-local-storage.md) §3) is shown as redacted with no access route.
  An access-controlled item — audit-gated reasoning
  ([099](099-model-reasoning-archive.md) §3–§4), the audit log
  ([031](031-audit-trail.md) §4), data-class-limited content
  ([044](044-provider-diversity.md) §4) — is shown as present and restricted:
  the rule, who may open it and how to request access. A blank or missing row
  is a defect.
- **Truthful projection.** Every displayed state derives from the log and its
  projections, never from model prose; kernel facts and model-supplied blocks
  are separated ([032](032-severity-ui.md) §2). Verified, unverified and
  claimed states are visually distinct ([024](024-epistemic-status.md) §1,
  [050](050-stop-conditions.md) §1); `approved`, `prepared`, `applied` and
  `verified` are separate states ([013](013-permissions-and-approvals.md) §3);
  a UI state that disagrees with the log is a defect
  ([003](003-progress-board.md) §1, §5).
- **Progressive disclosure.** Overview → detail → raw record; every card,
  check and badge links to the records behind it; search and filter over the
  log. Detail lives in the log, not copied into the interface
  ([003](003-progress-board.md) §2–§3).
- **Staleness is visible.** When the stream is disconnected or behind, the
  interface shows the last confirmed sequence number and that it is stale, and
  disables commands that need current state; it never presents old data as
  current (§5).

### 3. Edit: every user-permitted change goes through the kernel

- **Uniform action model.** An edit from the interface is a kernel command with
  the human actor chain, subject to the same gates as §1. The kernel validates
  it against current state, applies it atomically — compare-and-swap on the
  expected content hash for files and on the expected record revision or hash
  for structured state ([067](067-stale-context.md) §5) — records the event
  (action, target, before/after hash, result) and returns the record id. A
  failed command leaves state unchanged and returns the reason and the next
  action.
- **What can be edited in v1** — everything the kernel permits the user to
  change:
  - task text, acceptance criteria, priority and queue order: editing a pinned
    contract or a pinned check definition is a new contract revision, with the
    re-approval and evidence invalidation of
    [028](028-acceptance-criteria.md) §4, [015](015-plan-approval.md) §3–§4 and
    [050](050-stop-conditions.md) §1–§2; priority and queue order are set by
    the user and recorded in the task record ([038](038-work-in-progress.md) §3
    records a user switch);
  - the plan and manifest before approval; after approval, a change is a new
    approval of the delta ([013](013-permissions-and-approvals.md) §4,
    [015](015-plan-approval.md) §3);
  - answers to questions, recorded verbatim and bound to the question number
    ([088](088-question-interface.md) §2–§4);
  - approvals, grants, budgets and danger confirmations through their gates
    ([013](013-permissions-and-approvals.md) §3–§6,
    [032](032-severity-ui.md) §3);
  - configuration and guard files: a protected change requires the explicit
    approval that shows the exact change. A user's own edit submitted through
    the control API is the out-of-band user edit of
    [085](085-guarded-config.md) §3 (actor=user) and records the approval id;
    an agent-requested removal or disabling of a control, or a change to role
    grants, runner allowlists or role tool catalogues, stays hard-blocked and
    is never approved through this gate ([085](085-guarded-config.md) §3);
  - curated memory and candidates: written with source and date; a stale
    record is updated or marked stale; secrets never enter
    ([019](019-cross-session-memory.md) §4, [009](009-local-storage.md) §3);
  - workspace files in a text/diff editor: the write uses the same atomic path
    as any edit — temporary file, fsync, rename, or a staged patch through the
    kernel git service ([001](001-evidence-and-stopping.md) §4,
    [075](075-tool-failures.md) §3, [067](067-stale-context.md) §5). The
    kernel-owned parse check runs on the committed result and its result is
    shown and recorded; a user edit is not blocked by a parse error (the user
    is the principal), but an agent result computed on the old content is
    invalidated ([050](050-stop-conditions.md) §2). When the declared checker
    cannot run, the user edit is recorded and the gap shown, while the agent's
    next effectful step still fails closed
    ([001](001-evidence-and-stopping.md) §4).
- **Edits while the agent is running.** The storage rule is compare-and-swap:
  a write with a stale expected hash conflicts and is reported, never
  last-write-wins ([067](067-stale-context.md) §5). A user edit is an external
  change to the agent: its next read sees the new content, and a snapshot
  taken before the edit is invalidated at the effect boundary
  ([067](067-stale-context.md) §1–§3). An edit submitted through the control
  API carries the user's actor chain, so the agent sees who changed the file
  ([031](031-audit-trail.md) §2); a direct filesystem edit outside the
  interface remains `unattributed` and is never guessed
  ([067](067-stale-context.md) §3).
- **Editing a running task is a new instruction, not a rewrite.** After the
  task is acting, an edit to its goal, criteria or plan premise creates a new
  contract revision and a new user message; the running step reaches the next
  safe boundary and waits for the re-plan or re-approval that the change
  requires ([028](028-acceptance-criteria.md) §4, [015](015-plan-approval.md)
  §3–§4, [083](083-lossless-interruption.md) §3). Old evidence envelopes are
  invalidated and the task does not continue under unapproved criteria
  ([002](002-proof-of-work.md) §3, [050](050-stop-conditions.md) §2). A
  message that does not change the contract adds instruction only, without a
  silent rewrite of what was approved
  ([013](013-permissions-and-approvals.md) §4).
- **Undo.** A reversible user edit can be undone from the interface; undo is
  itself an audited kernel command that applies the reverse effect through the
  checkpoint, trash or git path
  ([013](013-permissions-and-approvals.md) §5, [063](063-git-and-log.md) §3).
  An irreversible effect cannot be undone, only compensated or recorded
  ([083](083-lossless-interruption.md) §4). There is no silent undo.

### 4. Stop: pause, cancel and stop-all from anywhere

- Semantics are owned by [083](083-lossless-interruption.md): pause stops at a
  safe boundary, writes a checkpoint and is resumable; cancel is a separate
  explicit action, confirmed when work is running, and records the task as
  `abandoned` with its reason and partial work
  ([072](072-task-lifecycle.md) §2, [083](083-lossless-interruption.md) §2).
  Resume is one action and starts with the pending verification
  ([038](038-work-in-progress.md) §3).
- **Every task view carries the controls**, and a **Stop all** control is
  reachable from every screen without navigation. It pauses every non-terminal
  running task (`active` and `verifying`, [072](072-task-lifecycle.md) §2) at
  its safe boundary and freezes the scheduler and automatic resumes — including
  the resume-after-quota-reset of [026](026-quota-windows.md) §4 — until an
  explicit resume or new-task command. The action is one audited command whose
  record names its scope. A separate **Cancel all** is explicit and confirmed;
  the confirmation lists the exact tasks and effects it will abandon, and it
  never runs from a single unmodified key ([032](032-severity-ui.md) §3,
  [083](083-lossless-interruption.md) §3). Cancel targets only running tasks
  (`active`, `verifying`); `proposed`, `planned`, `blocked` and `parked` tasks
  keep their state until individually cancelled.
- The kernel executes the stop, not the model. An effectful call in flight is
  allowed to reach a checkpointable state or its timeout; an unknown outcome is
  recorded `ambiguous` and verified before any retry
  ([075](075-tool-failures.md) §3, [083](083-lossless-interruption.md) §4).
  An irreversible effect that has started completes or compensates; it is not
  torn in half ([058](058-destructive-shortcuts.md) §5,
  [083](083-lossless-interruption.md) §4).
- After a stop the interface shows what stopped, what was preserved (checkpoint
  ids), what is ambiguous and the next safe action — resume, verify or cancel
  ([083](083-lossless-interruption.md) §5–§6). A stop the kernel could not
  achieve is reported as not achieved; the interface does not claim a clean
  stop it did not get. If the supervisor itself does not respond, the
  interface says so and names the host-level exit and what may be lost;
  recovery follows [083](083-lossless-interruption.md) §5 on restart.

### 5. Live state, idempotency and failure behaviour

- **State source.** The interface subscribes to the supervisor for log
  changes; the projection advances incrementally from the log tail
  ([003](003-progress-board.md) §1). A command's response returns the record
  id that was appended; the view updates from that record. An optimistic
  indicator may say "pending", never "applied" before the kernel's record
  exists ([013](013-permissions-and-approvals.md) §3).
- **Idempotent commands.** Every command carries a command id; the kernel
  records it on the command record and maps any effect it starts to
  [075](075-tool-failures.md) §3's operation id in the intent record. Dedupe is
  atomic in the log: a duplicate command id returns the recorded result with
  its command record; a duplicate while the first is still in flight returns
  the operation id and the pending state; an `ambiguous` command is reconciled
  by the same protocol and never re-dispatched blindly
  ([075](075-tool-failures.md) §3). Dedupe entries are retained for the session
  lifetime and at least until the operation's ledger entry is terminal.
- **Reconnect and staleness.** On reconnect the client resubscribes with its
  last confirmed sequence number; the supervisor serves the incremental delta
  or a fresh snapshot. The kernel quarantines a damaged log tail and flags the
  gap, never silently dropped ([003](003-progress-board.md) §1,
  [014](014-logging-and-weekly-review.md) §3). While stale, the UI marks the
  data stale and disables commands that depend on current state; no command is
  queued across a stale state — a pending command is revalidated against
  current state before execution and refused with the reason if the state
  changed.
- **Disconnect with an unknown outcome.** A command sent before a disconnect
  whose outcome was not received is reconciled by command id; if it cannot be
  determined it is recorded `ambiguous` and shown as such
  ([075](075-tool-failures.md) §3). It is never blindly retried.
- **Interface crash or close.** The supervisor keeps running; the task, the log
  and the evidence are unaffected; reopening reattaches and restores the view
  ([083](083-lossless-interruption.md) §5).
- **Log write failure is fail-closed.** An action that cannot be recorded is
  not applied ([014](014-logging-and-weekly-review.md) §6).
- **Unauthenticated or expired session.** The command is denied and the
  interface shows that re-authentication is needed; there is no retry loop and
  no anonymous effect ([031](031-audit-trail.md) §2).

### 6. Security of the control surface

- **Local only in v1.** The server binds `127.0.0.1` (or a local Unix socket,
  [007](007-workspace-hierarchy.md) §4); it is never exposed beyond localhost
  by default. It validates the `Host` header strictly (only `127.0.0.1` and
  `localhost`; DNS-rebinding attempts are rejected) and disables cross-origin
  access (no CORS). Remote access — pairing, TLS, per-device tokens,
  revocation, audit — is a separate future problem; the API and the web UI are
  transport-agnostic and responsive so that transport can be added without
  redesign.
- **Session and mutation checks.** One token issuance path serves every
  surface: the supervisor issues an ephemeral per-run token at start; the
  desktop shell and CLI/TUI receive it through a protected channel (an
  inherited environment value or a `0600` file in the `0700` state directory,
  [009](009-local-storage.md) §4), and a browser exchanges a one-time launch
  token (a URL fragment or one-shot parameter) for a short-lived `HttpOnly`,
  same-origin session, with the token stripped from history, no URL logging
  and a strict `Referrer-Policy`; no token is stored in `localStorage`, project
  files or logs ([097](097-client-side-security.md) §3). Browser mutations
  require the session cookie and a same-origin `Origin`; non-browser clients
  authenticate with the per-run token and are not subject to an `Origin`
  check. A mismatched `Origin`, a missing token or a cross-origin upgrade of
  the live stream is rejected. A local Unix socket lives in the `0700` state
  directory with `0600` permissions.
- **Untrusted content stays data.** Log fields, diffs, filenames, evidence,
  model text, archived reasoning and remote content are rendered as escaped
  text, never as HTML or script; the web UI follows the client-side rules of
  [097](097-client-side-security.md) §3 (CSP, no unsafe evaluation, no
  client-side secrets). Model output is never rendered as a kernel fact or as
  an instruction ([032](032-severity-ui.md) §2,
  [068](068-instruction-conflict.md) §1).
- **Rate and usage limits.** Mutating endpoints carry per-session limits so a
  stuck client, script or retry loop cannot flood the kernel, and an
  unauthenticated pre-token limit bounds failed-auth floods; a limit hit is
  shown and recorded. A failed authentication is counted as a security counter
  event — not an anonymous effect record, because the actor chain forbids
  anonymous effects ([031](031-audit-trail.md) §2) — and is reported in the
  weekly review (§7).
- **Restricted reads stay audited.** Opening the audit log, the reasoning
  archive or any restricted view goes through the owning document's access
  rule and is logged with actor, time, scope and purpose
  ([031](031-audit-trail.md) §4,
  [099](099-model-reasoning-archive.md) §3–§4).
- **The interface cannot escalate.** It exposes only kernel commands the local
  user may run; the sandboxed terminal pane keeps its own rules
  ([081](081-self-contained-workspace.md) §4) and no UI action bypasses a
  gate. The interface holds no secret of its own and cannot grant itself a
  capability.

### 7. Measurement and boundary

- **Measured:** commands by surface and outcome (accepted, denied, failed);
  user edits and undo; pause/cancel/stop-all actions and their reconciliation
  results; stale periods and reconnects; command idempotency hits;
  unauthorized attempts; time from log event to display and from click to
  record ([101](101-interface-quality.md) §4, §8 own the budgets and the
  conformance cases). The weekly report carries the counts it owns
  ([014](014-logging-and-weekly-review.md) §4).
- v1: one control API; the web UI served on `127.0.0.1` (primary visual
  client) with an optional thin desktop shell; CLI/TUI/headless parity; the
  visibility inventory; structured and file editing with atomic writes,
  compare-and-swap and audit; pause, cancel and stop-all; live updates,
  idempotent commands, stale and reconnect rules; session, origin and rate
  checks. *Not in v1:* remote/mobile transport, multi-user accounts, team
  workspaces, a cloud relay, a second native desktop UI codebase, native mobile
  apps, UI plugins ([077](077-extensions.md) §7).
- The mobile client, when its transport exists, is the same responsive web UI;
  it is designed for observe, approve, answer and stop first, with editing
  available on small screens but not optimised for it
  ([101](101-interface-quality.md) §6).

## Rationale

- A user who cannot see the state cannot correct it; a user who cannot edit it
  is an observer, not the principal. Visibility and control are one contract
  because both cross the same boundary between the interface and the kernel.
- The single control API keeps every surface honest: the web UI, the desktop
  shell, the CLI and the TUI cannot drift into separate permission systems or
  separate truths if they are views over the same kernel commands and the same
  log.
- Truthful projections and visible staleness are what make the interface
  trustworthy; an optimistic UI that shows "done" before the evidence exists
  contradicts the proof-of-work model ([002](002-proof-of-work.md) §1).
- Stop-all exists because a stop that requires hunting through screens is not
  a stop; it reuses the lossless interruption contract instead of inventing a
  second, lossier cancel.
- Web-first avoids duplicated native UI work and keeps one codebase able to
  serve a browser, a desktop shell and (later) a phone, while localhost-only
  keeps the full-control console where the data already lives until remote
  access has its own security design.
