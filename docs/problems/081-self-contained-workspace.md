# Problem 081 — The borrowed workspace: terminal-first UX and external tools

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — web-first interface: one web UI served by the supervisor, a thin desktop shell, panes hosted server-side; the web UI is the control surface (§1, §3, §5, §7, §9; [100](100-control-surface.md))

## Problem

The agent's workspace is assembled from tools the user has to install and
operate: a terminal, a browser, an editor, an emulator or a simulator. Each
external surface brings its own version, permissions and failure modes, and
the agent's actions inside it leave the kernel's view: a command typed into
someone else's shell, a click in the user's everyday browser, a build inside an
IDE the agent did not configure. Environment drift between these surfaces is
already a defect class ([071](071-test-environment-mismatch.md) §3), but the
larger problem is the product surface itself.

The terminal is a poor primary interface for this work. It shows a stream
instead of a state, hides approvals in a wall of logs, makes accidental input
destructive, and asks the user to remember commands instead of choosing
actions. "Open a terminal and run this" is not a user interface; it is a
transfer of the interface's job to the user.

[018](018-implementation-language.md) places PTY access behind one adapter,
[032](032-severity-ui.md) defines how severity is presented,
[060](060-capability-envelope.md) bounds what a task may touch,
[079](079-browser-agents.md) defines a safe browser capability, and
[083](083-lossless-interruption.md) makes interruption safe. What is missing is
the **workspace contract**: which surfaces the agent ships, what "self-contained"
honestly means, and how embedded surfaces stay on the kernel's path.

## Solution

### 1. The interface is part of the agent

- One workspace UI is the product: task state, plan and approvals, the diff,
  the terminal, the browser and the file viewer live in the same window and the
  same session. It is the web UI served by the supervisor
  ([007](007-workspace-hierarchy.md) §4); the desktop application is that same
  UI in a thin shell, not a second codebase, and the web UI is the primary
  control surface ([100](100-control-surface.md) §1). The thin shell is the
  one-install desktop path and renders with a bundled engine — the same pinned
  engine as §5 or a bundled Chromium — not an OS-provided WebView; opening the
  web UI in the user's existing browser needs no additional install.
- The user installs one artifact. They do not install a terminal, a browser, an
  IDE or an emulator in order to use the agent.
- Every action in every pane passes the same kernel gates as any other action
  ([013](013-permissions-and-approvals.md),
  [057](057-decision-authority.md)); the pane is a view, not a second
  permission system.

### 2. What "self-contained" means

- Self-contained means the **user** installs no editor, browser, terminal or
  other workspace surface beyond the one artifact. The runtime ships its
  dependencies, and the surfaces in §3 are hosted and shown in the workspace
  UI.
- **Project toolchains are provisioned, not claimed.** Language toolchains,
  compilers, package managers and databases needed by a task come from a
  declared sandbox image or are provisioned per task; a toolchain the image
  lacks is a declared external dependency of that task, named in the contract,
  and its absence blocks the task — not an unstated promise that the user
  installs nothing.
- It does not mean zero third-party code: the operating system, the network
  and the model provider are declared dependencies
  ([060](060-capability-envelope.md) §1, [082](082-local-models.md)), and the
  embedded components are third-party libraries. Internal components are
  pinned, inventoried and patched like any other dependency
  ([034](034-update-policy.md)).
- It does not mean offline-only: a cloud model remains a declared, approved
  dependency ([044](044-provider-diversity.md) §4).

### 3. The shell: web UI with hosted panes

- The primary interface is the web UI organised around the task: board, plan,
  approval, evidence, diff, terminal and browser
  ([002](002-proof-of-work.md), [003](003-progress-board.md)); it opens in a
  browser or in the thin desktop shell.
- The UI is keyboard-first and remappable; no action requires a mouse.
- Every pane can be hidden; the task remains usable as a structured view. The
  terminal is one pane among several, never the only way to see or approve
  work.
- The interface can run headless ([032](032-severity-ui.md) §6): the same
  gates, checkpoints and text confirmations, with no GUI-only feature.

### 4. The terminal pane

- A real PTY ([018](018-implementation-language.md) §2) inside the task
  sandbox, with the task's working directory and environment — never the
  user's ambient shell.
- Output is captured and attached to the task so a command and its result are
  evidence ([031](031-audit-trail.md)), not scrollback the user must copy.
- Destructive commands pass the destructive gate
  ([058](058-destructive-shortcuts.md) §1); the command check is advisory and
  the pane runs in the task sandbox, which binds
  ([060](060-capability-envelope.md) §1, [087](087-enforcement-accuracy.md) §8);
  the pane cannot be used to bypass an approval.
- The user can take over the pane, but handover and return are explicit and
  recorded; the agent does not type into a shell the user is using.

### 5. The browser pane

- **One bundled, pinned engine hosted by the supervisor** (Chromium/CEF) and
  shown in the web UI, not an OS-provided WebView chosen per platform and not a
  remote-control channel to the user's everyday browser: a system WebView
  cannot be pinned or rolled back, and mixing engines reintroduces the
  cross-platform rendering drift this problem exists to remove.
- The browser runs as the declared capability of
  [079](079-browser-agents.md): ephemeral profile, origin allowlist,
  content-as-data, hidden-text flags, effect-classified actions and
  credential brokering.
- The engine is a pinned dependency with a security-update path
  ([034](034-update-policy.md)); the user's extensions, cookies and password
  manager are not available.
- Writing a rendering engine is out of scope: maintaining one is a product in
  itself and would move the security-update burden onto this project.

### 6. Emulator and simulator: a reserved surface, later

- Mobile and device emulators are heavy, licensed and platform-specific.
  Requiring the user to install Android Studio or Xcode is exactly the
  external dependency this problem rejects.
- v1 does not ship them. The architecture reserves the surface — same sandbox,
  same allowlist, same effect classes — so adding one later is a declared
  capability, not a redesign.
- When an emulator is unavailable, the task is `blocked`, not silently skipped
  or replaced by a screenshot.

### 7. Fallbacks are first-class

- A TUI and a headless mode exist for remote sessions and automation; they
  expose the same state and the same gates as the web UI
  ([032](032-severity-ui.md) §6).
- An external editor or terminal may attach as an optional client, but it is
  never required and never the place where an approval happens. Its attachment
  boundary is defined: it communicates through a kernel-mediated protocol
  (virtual filesystem, LSP/RPC) or its direct host-filesystem edits are detected
  against pre/post hashes, passed through the same gates, and recorded in the
  audit trail — an external editor never edits the workspace invisibly.
- The web UI is the primary control surface; every action in it goes through
  the same kernel control API ([100](100-control-surface.md) §1). There is no
  second control surface and no second permission system. Remote transport is
  out of v1 ([100](100-control-surface.md) §6–§7).

### 8. Failure behaviour

- An embedded pane crashes: isolate and restart it ([008](008-isolation-supervision.md)),
  keep the task checkpoint ([083](083-lossless-interruption.md)) and report the
  crash; the task does not silently continue without the pane.
- An engine update breaks rendering: roll back to the pinned version only when
  the prior version has no known exploitable CVEs (checked against the
  engine's advisory feed); a **security update** that breaks rendering fails
  closed — disable or restrict the browser capability and mark affected tasks
  blocked rather than re-exposing the workspace to known browser CVEs
  ([034](034-update-policy.md), [076](076-model-upgrades.md)). Do not patch
  around a browser defect.
- A headless run cannot render a pane: use the text path; a missing GUI never
  weakens a gate (fail closed).
- The embedded surface cannot enforce a kernel gate: the action is denied, not
  performed "carefully".

### 9. Boundary

v1: one web UI served by the supervisor (opened in a browser or in a thin
desktop shell) with a hosted PTY, a hosted pinned browser and a file viewer;
CLI/TUI and headless fallback; one install; pinned and patched internal
components. No separate native desktop UI codebase and no native mobile app;
the mobile client is the same responsive web UI when a remote transport exists
([100](100-control-surface.md) §7). No mobile emulators, no OS-level
computer-use, no custom browser engine and no cloud IDE dependency.

## Rationale

- The user asked for a workspace that does not make them operate plumbing.
  One install with embedded panes is the only version of that promise that
  survives contact with version drift.
- Actions inside an external app are invisible to the audit trail. Embedding
  the surface keeps every effect on the kernel's path, which is the actual
  security property.
- A terminal is a power-user tool, not a user interface: it shows a stream,
  hides state and makes accidental input costly. It belongs in a pane, not in
  the centre.
- Reusing a maintained browser engine is the production choice: the project
  inherits the security updates instead of owning an engine it cannot patch.
- "Self-contained" stated honestly — one install, declared dependencies —
  avoids both the false promise of zero dependencies and the failure of
  requiring a toolchain the user does not have.
