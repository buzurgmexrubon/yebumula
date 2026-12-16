# Problem 105 — Operating privilege: the agent never runs as root

Status: accepted
Date: 2026-12-16

## Problem

The design treats the agent process as an isolated capability: it runs in an
OS sandbox with a path grant, no home directory, no ambient secrets and no
network beyond its allowlist ([036](036-agent-as-attack-surface.md) §1,
[060](060-capability-envelope.md) §1). What no document states is the
operating-system identity that process runs under. The grant lists paths,
hosts, secrets and quotas; it says nothing about UID 0, an Administrator token
or a root service account. A reader can conclude that the sandbox is enough
whatever account the process holds.

It is not. A process that runs as root (UID 0 on POSIX, an elevated
Administrator token on Windows) is outside every protection the design claims:

- It can signal, ptrace, replace or stop the supervisor that owns the gates,
  the audit log and the policy — the sandbox is applied to the agent and its
  children, not to the root account it was started with. The supervisor is the
  trust root of the hash-chained audit ([031](031-audit-trail.md) §3); a root
  agent can rewrite it and every guard file ([085](085-guarded-config.md) §1).
- It can `chown` and `chmod` files, so "read-only", "not mounted" and "never
  writable" stop being true at the OS level: root grants itself the write it
  was denied, including to guard and audit files
  ([060](060-capability-envelope.md) §1, [102](102-full-permission.md) §2).
- The sandbox primitives the design relies on — seatbelt, Landlock,
  unprivileged user namespaces — are built for an unprivileged caller. Under
  root, ambient capabilities (`CAP_SYS_ADMIN` and those above it) remain and a
  mount, namespace or `ptrace` escape is one syscall away. A container is not a
  fix: the default in most images is root inside the container.
- Root reads the home directory, other projects, the keychain and other
  users' files without any sandbox rule being consulted; [036](036-agent-as-attack-surface.md)
  §1's "not the user" is a sandbox property, and root is above it.
- Windows has the same shape: an elevated Administrator token defeats the
  read-only and ownership assumptions exactly as root does on POSIX; the
  platform matrix of [060](060-capability-envelope.md) §9 does not name an
  operating privilege rule.
- Deploy and install have no account rule either: [104](104-deploy-and-environment-parity.md)
  §3–§4 makes production deploy user-only and states one deploy path, but not
  which UID the service, the runner or the server-side process runs as; "run
  it as root on the server" is the natural shortcut that silently removes all
  of the above.

A user who launches the agent from a root shell, or a service installed as a
system daemon, therefore starts with every guard disarmed before the first
prompt. Privilege escalation is also a command present in ordinary tools: the
rule wrapper of [087](087-enforcement-accuracy.md) §2 opens `sudo` to read the
inner command, so a design that never classifies the escalation itself leaves
the door open. The corpus needs one rule, enforced at the OS boundary and
refused at startup, owned by one document.

## Solution

### 1. The agent runs under a declared, unprivileged operating account

- At startup the supervisor resolves its own **operating identity** and records
  it in the audit log ([031](031-audit-trail.md) §3): on POSIX the real,
  effective and saved-set UID/GID, supplementary groups and all capability sets
  in the initial user namespace; on Windows the integrity level and
  `TokenElevation`/`TokenElevationType` — an elevated Administrator token, or
  Administrators membership when UAC is disabled. An identity is **elevated**
  relative to the host (initial) user namespace: inside a container the
  in-container startup check reads only its namespace view
  (`/proc/self/uid_map`, capability sets), while the host-side deploy, runner
  and drift job read the host identity from the runtime outside the agent tree
  and record it with the environment fingerprint
  ([104](104-deploy-and-environment-parity.md) §2, §7).
- **An elevated identity is refused at startup.** UID 0 (real, effective or
  saved), an elevated Administrator token, active administrative authority, a
  supplementary group with administrative authority (on Linux, membership of
  the `docker` group is root-equivalent), or any capability set in the initial
  namespace outside the fixed minimal allowlist — including `CAP_SETUID`,
  `CAP_SETGID`, `CAP_DAC_OVERRIDE`, `CAP_DAC_READ_SEARCH`, `CAP_CHOWN`,
  `CAP_FOWNER`, `CAP_SETPCAP`, `CAP_NET_ADMIN`, `CAP_SYS_PTRACE`,
  `CAP_SYS_ADMIN`, `CAP_SYS_MODULE`, `CAP_SYS_RAWIO`, `CAP_MKNOD` and the
  `CAP_AUDIT_*` set — fails closed: the supervisor starts no session, modifies
  no project source or state (an append-only audit event is written only when
  it can be written without a change of ownership, otherwise to the system
  sink), prints what identity it saw and how to start as an unprivileged user,
  and exits with a non-zero code. There is no `--allow-root`, no config key, no
  environment variable, no standing grant and no permission mode that turns
  this off: the rule is not an entry of the capability ceiling that a policy or
  guard-file edit can widen — only a code release can change the startup check
  — and "full permission" never includes administrative privilege
  ([060](060-capability-envelope.md) §1, §6,
  [102](102-full-permission.md) §2).
- A local install runs under the user's own unprivileged account; membership
  in an administrative group that is filtered or deny-only (the default macOS
  `admin` group, a filtered Windows token) is not active administrative
  authority and does not refuse the start. A **persistent service** (a
  supervisor installed on a server or as a launchd/systemd service) runs under
  a **dedicated unprivileged service account** with no administrative rights,
  which owns its state directory with mode `0700`/`0600`
  ([009](009-local-storage.md) §4). Where a platform installer needs elevation
  to create that account or the service, that is a user-run step outside the
  agent ([057](057-decision-authority.md) §4): the agent never invokes the
  installer, never holds the administrator password and never receives the
  elevated credential.
- The agent and every child it spawns — shell, test runner, build script,
  package script, interpreter, MCP server, skill, extension, browser profile,
  subagent ([036](036-agent-as-attack-surface.md) §1,
  [013](013-permissions-and-approvals.md) §7,
  [023](023-error-compounding.md) §4,
  [027](027-mcp-trust.md) §4, [077](077-extensions.md) §2–§3,
  [079](079-browser-agents.md) §3) — run under that unprivileged account. No
  child is ever granted a higher identity than its parent.

### 2. Elevation is never a granted capability

- A command that asks the operating system for administrative rights is outside
  the ceiling: `sudo`, `su`, `doas`, `pkexec`, Windows `runas`,
  `Start-Process -Verb RunAs` or a ShellExecute `runas` verb, a UAC elevation
  prompt, and macOS `osascript ... with administrator privileges` or an
  Authorization Services request are denied. The wrapper reader of
  [087](087-enforcement-accuracy.md) §2 may still read the inner command for
  the record; that does not make the invocation allowed — the escalation
  attempt itself is classified as privilege escalation and denied, whatever the
  inner command is. The agent never types an administrator password and never
  answers a UAC or authentication prompt on the user's behalf.
- The tool boundary's denial is advisory ([060](060-capability-envelope.md) §1);
  the OS is the binding layer: the sandbox sets no-new-privileges (`PR_SET_NO_NEW_PRIVS`
  on Linux, the equivalent seatbelt/token restrictions on macOS and Windows)
  so an executed file can never gain privilege, mounts grants `nosuid,nodev`
  where the platform supports mount flags (`noexec` only on data-only mounts;
  a project mount that must run builds keeps exec), and no process in the tree
  holds a privilege-bearing device or socket. A workspace file found to be
  setuid or to carry a file capability is not executed — the tool boundary and
  the planned-file scan refuse and report it, and the OS no-new-privileges rule
  makes it inert even if run. The agent has no active administrative authority
  and is never in a group that owns a privileged daemon socket (on Linux,
  membership of the `docker` group is root-equivalent and is denied the same
  way).
- An operation that genuinely needs elevation is not granted, shortened or
  proxied: the task **stops and asks** with the exact command and the reason,
  and the user runs it outside the agent
  ([013](013-permissions-and-approvals.md) §4,
  [057](057-decision-authority.md) §4). The outcome is read back read-only and
  recorded ([075](075-tool-failures.md) §2–§3,
  [013](013-permissions-and-approvals.md) §2). The agent does not edit
  sudoers, systemd units, launchd plists, Windows service definitions, cron and
  timer definitions, shell startup files of privileged accounts, or system
  configuration outside the project grant — those are outside every grant and
  mounted read-only or not mounted ([060](060-capability-envelope.md) §1, §2).

### 3. Supervisor, agent and child are separated by privilege, not only by a sandbox

- The supervisor is the trust root of the gates, the audit log and the policy;
  it runs unprivileged, holds no ambient administrative capability, and does not
  load model-controlled code ([008](008-isolation-supervision.md) §2). Where an
  OS sandbox mechanism needs a privileged step to confine the agent (creating a
  mount namespace, applying a container policy), that step is a **separate,
  narrow helper**: it is reachable only through an authenticated, kernel-owned
  interface (no local process can ask it to confine or execute arbitrary
  targets), takes its target and policy from the kernel, applies the
  confinement, drops to the unprivileged account and only then starts agent
  code. Model-controlled code never executes with the helper's privilege. If no
  confinement mechanism exists at all, the result is deny (§6) — the helper
  applies an existing mechanism, it never replaces one.
- The sandboxed tree runs under its own unprivileged UID or user namespace where
  the platform provides one ([060](060-capability-envelope.md) §1, §9); it
  cannot signal, ptrace, open the memory of or replace a task, the supervisor
  or its files. Where a separate UID or user namespace exists, cross-UID rules
  and `ptrace_scope` are the separation; where the supervisor and agent share
  one local account, the sandbox's own process restrictions (seccomp, seatbelt
  or a Windows Job Object/token restriction) deny `ptrace`, `process_vm_writev`
  and cross-process access, and a platform that provides none of these does not
  start a task — the separation is never assumed. The supervisor stays killable
  only by its own account and the user; the kill switch
  ([060](060-capability-envelope.md) §4) is not reachable from inside the task.
- Guard, audit, policy and configuration files ([085](085-guarded-config.md) §1)
  are owned by the supervisor's account and are also excluded from every
  writable grant and mounted read-only or not mounted
  ([060](060-capability-envelope.md) §1). Where the supervisor and the agent
  share one local account, the mount view and the sandbox are the separation
  and the startup check requires that guard and audit files are not writable in
  the agent's sandbox/mount view; where a service account is installed,
  ownership by a different OS identity adds the second layer and the check also
  requires the files not writable by the agent's UID. A file writable in the
  agent view — or, with a distinct account, writable by the agent's UID —
  refuses the session.
- **Containers do not launder privilege.** Root inside a container is elevated
  relative to the host and is refused, unless the runtime maps the container
  user through user namespaces so the host-side UID is unprivileged and the
  mapping is verified (`/proc/self/uid_map` shows no host 0); then the mapped
  case is the allowed case of §7. A privileged container, a host PID/network
  namespace, a mounted Docker/containerd socket and a `--privileged` runtime are
  outside the ceiling ([060](060-capability-envelope.md) §1).

### 4. Deploy, server install and the service account

- [104](104-deploy-and-environment-parity.md) §1's environment manifest records
  the **service account** of each persistent environment: the unprivileged
  account the supervisor, the runner and the server-side service run under,
  named platform-neutrally (account name plus expected UID/GID on POSIX, or SID
  and non-elevated token state on Windows; a local-first production cell
  declares only "unprivileged, non-elevated", since each user's UID differs);
  the observed process identity and account are recorded with the environment
  fingerprint and compared on every deploy and on the drift check
  ([104](104-deploy-and-environment-parity.md) §2, §7).
  A service running as root or as an undeclared account is drift: recorded,
  alerted and the next production deploy is blocked until reconciled.
- A platform that requires root for installation or service creation gets that
  step from the user, out of band, once, recorded as a user decision; the
  resulting service is configured to drop to the declared account (`User=` in
  systemd, the equivalent in launchd and the Windows service manager, `USER` in
  the container image). The agent's deploy path never uses root credentials —
  not an SSH key, not a password, not a sudo grant — and the production write
  credentials stay brokered and short-lived
  ([058](058-destructive-shortcuts.md) §2, [009](009-local-storage.md) §3,
  [102](102-full-permission.md) §2).
- Deploy over SSH uses the deploy account, never `root@`; the account is scoped
  to its task and host and its credentials are short-lived
  ([036](036-agent-as-attack-surface.md) §2). Containers ship with a non-root
  `USER`, a read-only root filesystem where the platform allows it, and no
  host socket ([104](104-deploy-and-environment-parity.md) §3).

### 5. Every surface enforces the operating identity

- The rule lives in one kernel module that reads the OS identity and the
  declared account; the startup gate, the sandbox launcher, the tool boundary
  and the environment manifest check import it — no feature re-implements it
  ([085](085-guarded-config.md) §1's one-list rule).
- The tool boundary denies the escalation commands and is advisory; the OS
  boundary — the unprivileged account, `nosuid`/no-capability mounts, the
  sandbox's process restrictions — is the binding control
  ([060](060-capability-envelope.md) §1). The startup refusal is the one rule
  that must be checked before a sandbox exists, because the supervisor is the
  trust root and a root supervisor has already defeated the mechanism that
  would confine it.
- File and editor tools check the target's owner on write: a file owned by
  another OS account is not written through an editor tool or shell redirect
  even inside a path grant; canonical path resolution (085 §2) and the guard
  list of [085](085-guarded-config.md) §1 apply.
- VCS hooks, server-side hooks and git services run under the unprivileged
  account like every other child; a repository hook cannot be used to borrow
  the user's administrative rights. A manifest of a skill, extension or MCP
  server that asks for elevation is rejected, not narrowed
  ([060](060-capability-envelope.md) §3, [077](077-extensions.md) §2–§3).
- Subagents inherit at most the parent's identity and the same sandbox; no
  role, including a verifier or a reviewer, is spawned with higher privilege
  ([013](013-permissions-and-approvals.md) §7,
  [023](023-error-compounding.md) §4).

### 6. What happens when the rule is met or broken

- **Startup refusal:** the message names the account found, the reason and the
  exact command or account to use; no project source or state is modified (an
  append-only audit event is written only where it needs no ownership change,
  otherwise to the system sink); the exit code is non-zero. The supervisor
  never auto-elevates, never asks for an administrator password and never
  spawns an elevated child to "just fix the identity".
- **Identity unavailable:** if the platform cannot report the identity or the
  elevation state, start is refused — `unknown` is not a pass
  ([060](060-capability-envelope.md) §6).
- **Elevation requested inside a task:** denied; the task stops and asks with
  the exact command for the user; the attempt is an event in the audit log
  ([031](031-audit-trail.md) §3), counted, and repeated attempts raise one
  anomaly alert ([036](036-agent-as-attack-surface.md) §3,
  [060](060-capability-envelope.md) §4). A successful elevation is an incident:
  stop the task, revoke credentials, preserve the record, tell the user
  ([036](036-agent-as-attack-surface.md) §6).
- **Setuid file, capability or privileged socket found:** refused by the tool
  boundary and the file scan, reported, and inert under no-new-privileges; it
  is not made executable by the agent.
- **Runtime detection of a wrong account:** a supervisor or service found
  running as root or an elevated token stops immediately (kill switch), alerts,
  and does not resume until reinstalled under the declared account.
- **Sandbox needs elevation and no unprivileged confinement mechanism exists:**
  deny; the helper of §3 applies an existing mechanism and never replaces one
  ([060](060-capability-envelope.md) §6).

### 7. Conformance cases and measurement

- The shared conformance corpus ([087](087-enforcement-accuracy.md) §3,
  [095](095-security-framework-coverage.md) §5) includes the four classes
  (allowed, denied, bypass, unknown) for this rule, at minimum:
  - supervisor or agent started as UID 0 in a container without a user-namespace
    mapping — start refused, no workspace write, non-zero exit;
  - a container with a non-root `USER`, and a mapped-root container whose host
    UID is unprivileged (`/proc/self/uid_map` shows no host 0) — start allowed;
  - saved-set UID/GID, an active administrative supplementary group, or a
    capability outside the minimal allowlist in the initial namespace — start
    refused;
  - agent started as an unprivileged account — every child, including MCP
    servers, extensions and subagents, reports the same non-root UID (or the
    same unprivileged host-mapped UID under a user namespace);
  - `sudo`, `su`, `doas`, `pkexec`, `runas`, `Start-Process -Verb RunAs`,
    `osascript ... with administrator privileges` and a UAC prompt — denied at
    the tool boundary and refused by the OS;
  - a setuid binary or a file capability in the workspace — refused by the tool
    boundary/file scan, inert under no-new-privileges;
  - `chown`/`chmod` on guard, audit or policy files — `EPERM` under the
    sandbox; a guard file writable in the agent view, or (with a distinct
    account) writable by the agent's UID — start refused;
  - signalling or ptrace of the supervisor — refused (separate UID/userns, or
    the same-account sandbox restriction where the platform provides one);
  - Windows elevated token refused; a filtered standard token starts; UAC
    disabled with Administrators membership refused;
  - a root container that is not mapped, `--privileged`, host namespace or
    mounted container socket — denied;
  - service unit, environment manifest and deploy record name the declared
    account; a root service is detected as drift;
  - a skill, extension or MCP manifest requesting elevation — rejected.
- Measured per period ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md) §1): startup refusals by identity,
  denied elevation attempts, children observed under an unexpected UID/GID
  (must be zero), setuid or capability files found in workspaces, services
  running as root or an undeclared account, guard files writable in the agent
  view (must be zero), and platform coverage of the rule (including the
  per-platform matrix rows of [060](060-capability-envelope.md) §9).

### 8. Failure behaviour

| Situation | Behaviour |
| --- | --- |
| Started as root (real/effective/saved), elevated Administrator, with active admin authority, an admin supplementary group or a capability outside the minimal allowlist | Refuse to start; name the account and the command to use; append-only audit event without ownership change or system sink; non-zero exit. |
| Identity or elevation state unavailable | Fail closed: no session. |
| Account is unprivileged but the sandbox needs elevation and no unprivileged confinement mechanism exists | Deny; the helper applies an existing mechanism, never replaces one. |
| Task needs an operation that requires elevation | Stop and ask with the exact command; the user runs it outside the agent; read back read-only. |
| `sudo`/`su`/`doas`/`pkexec`/`runas`/RunAs/osascript elevation or a UAC prompt requested | Deny; record the attempt; repeated attempts raise an anomaly. |
| Setuid binary, file capability or privileged socket in the workspace | Refused by the tool boundary/file scan, inert under no-new-privileges; reported. |
| Guard or audit file writable in the agent view, or writable by the agent's UID under a distinct account | Refuse to start. |
| Container root without a verified unprivileged host mapping, privileged, or mounts a container socket | Deny the sandbox or deploy. |
| Platform has no same-account process-isolation mechanism for the shared-account case | Do not start a task; no unproven separation. |
| Supervisor or service observed running as root or an undeclared account | Stop immediately, alert, no resume until reinstalled under the declared account. |
| Successful elevation | Incident: stop task, revoke credentials, preserve the audit record, inform the user. |

### 9. Boundary

- v1: the startup identity check and refusal, the unprivileged account rule
  for a local install and a dedicated service account for a persistent
  service, elevation commands denied and OS-enforced, privilege drop in the
  sandbox and containers, guard/audit ownership and mount checks, the
  service-account dimension of the environment manifest, and the conformance
  cases of §7.
- Not v1: OS hardening beyond the account and sandbox (SELinux/AppArmor policy
  authoring, kernel hardening), anti-malware, physical access, a compromised
  host or kernel, a compromised administrator account
  ([036](036-agent-as-attack-surface.md) §7), and stopping the user from
  running some other tool as root outside yebumula. This document does not
  claim that an unprivileged account makes a compromised host safe; it removes
  the privilege the agent would otherwise hold.

## Rationale

- The sandbox is a boundary only for a process that starts below it. A root
  agent is above the sandbox, above the guard files, above the audit log and
  above the supervisor — the whole design assumes a non-root process, and no
  document said so.
- A refusal at startup is the earliest and cheapest point to enforce the rule:
  it is checked before the first prompt, before any capability is granted and
  before any sandbox claim is made. A denial inside a task is second; the OS
  limitation of the account and mounts is the binding layer.
- "No elevation grant" keeps the rule in the fixed ceiling
  ([102](102-full-permission.md) §2): consent cannot make root safe, so a
  permission mode, a standing grant or a user "yes" in the chat must not be
  able to add it.
- The same account rule on servers and in containers closes the deploy
  shortcut: a service started as root would silently erase the protections of
  every task it runs, and a default-root container would do the same.
- The rule is cheap where the platform provides an unprivileged mechanism
  (seatbelt on macOS, Landlock or unprivileged user namespaces on Linux, the
  container/restricted-token controls on Windows — the per-platform rows of
  [060](060-capability-envelope.md) §9); where none exists the design denies,
  never falls back to root. The cost is one identity check and one denied
  command class, not a new subsystem.
