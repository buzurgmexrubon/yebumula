# Problem 069 — Wrong working directory: editing another project

Status: accepted
Date: 2026-12-11

## Problem

A terminal agent works from a working directory and from paths. If the session
starts in the wrong folder, if a path is carried over from an earlier task, or
if the user has an old clone of the same repository, the agent edits another
project or a stale copy without noticing. The write succeeds, the tests run on
the wrong tree, and the damage is found later or never.

[007](007-workspace-hierarchy.md) defines the workspace and project,
[009](009-local-storage.md) where state lives, [060](060-capability-envelope.md)
grants path access and [067](067-stale-context.md) checks whether a file changed.
What is missing is **identity**: before a write, prove which project the agent
is actually in.

## Solution

### 1. A project identity, recorded

- The task records the project identity: the git root, the remote URL (or a
  project id), the checkout/clone path, the linked worktree path if any, and
  the task's branch; the full mapping is [007](007-workspace-hierarchy.md) §2.
- The identity is set at session start and shown in the UI: project name, root
  and remote. It is validated against prior workspace/project registrations
  ([007](007-workspace-hierarchy.md)); a session starting in an unrecognized
  root, or in one of several local clones of the same remote, requires explicit
  user confirmation before any write — the session never accepts whatever
  folder it started in as authoritative.
- A path alone is not identity; two different paths can be the same project and
  one path can be a stale clone.

### 2. Verify before every effect

- At session start and before every write or command, the kernel resolves the
  cwd and the target paths and checks they lie inside the identified root, and
  re-checks the root's identity (git directory, remote) rather than trusting the
  path string.
- Target-path extraction from a command string is advisory; the binding control
  is the sandbox: it mounts only the verified root and **restricts writes of
  the command and every descendant to the verified task scope** — capability
  exceptions stated explicitly — so a child process writing outside it gets
  `EPERM` ([060](060-capability-envelope.md) §1). Where that enforcement is
  unavailable, v1 limits itself to mediated writes and says so; it never claims
  to constrain arbitrary commands.
- A verification from earlier proves nothing after the working tree or directory
  changed ([067](067-stale-context.md)).

### 3. Mismatch blocks the write

- On a mismatch the write or command is blocked; reads remain allowed.
- The message names the expected project and the actual one, with both roots
  and remotes, and the user is asked
  ([039](039-clarification-protocol.md)).
- The agent never auto-`cd`s to the expected path: the expected path may be the
  stale one, and moving silently only hides the mistake.

### 4. Monorepos and subdirectories

- The identity is the repository root; the task scope is a path inside it.
- A subdirectory of the same root is allowed when it is inside the task scope;
  outside the scope it is denied ([060](060-capability-envelope.md)).

### 5. Several clones of the same remote

- The check uses remote, path and an optional project id together; matching
  remote alone is not enough.
- When the same remote exists in more than one clone, the difference is shown
  and the user chooses; an old copy is never selected silently.

### 6. Measurement and boundary

- Record identity checks, blocked mismatches and ambiguous asks, and show them
  in the log and UI ([014](014-logging-and-weekly-review.md)).
- v1: identity recorded in the task, checked at every write **and command
  launch**, blocking on mismatch; command execution is gated through the
  sandbox write policy. If command enforcement is deferred on a platform, the
  boundary lists the command capabilities that remain outside the guarantee;
  nothing is silently left unchecked. No automatic discovery of "the right
  project" when the identity is ambiguous — the user decides.

### 7. Failure behaviour

- Git state unavailable (not a repository, broken metadata): writes require an
  explicit identity confirmation from the user.
- Identity ambiguous: deny writes until resolved.
- The root changes during the session: re-verify and re-ask.
- A target path escapes the root through a symlink or `..`: deny. Kernel file
  writes use directory file descriptors / `O_NOFOLLOW` where possible to avoid
  a check-then-use race; commands are contained by the OS sandbox, whose path
  check is not a user-space pre-check. Package-manager store symlinks (for
  example `pnpm`'s `node_modules`) are allowed only when their resolved target
  lies inside a granted read path.

## Rationale

- The failure is silent and expensive: the wrong project is modified and the
  right one is untouched, while every check reports green on the wrong tree.
- Git root and remote are cheap, exact and already present; they identify a
  project better than any path string.
- Blocking before the effect keeps the mistake visible instead of discovering it
  in a diff that belongs to another repository.
