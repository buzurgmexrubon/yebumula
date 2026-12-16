# Problem 060 — The capability envelope: a grant the OS enforces

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — a role is an attenuated grant enforced at the tool boundary and in the sandbox (§8, with 087 §2–§3, 013 §7, 023 §4, 085 §1/§3)
Amended: 2026-12-15 — a fixed capability ceiling no grant can raise; no permission mode disables the sandbox (§1, §6; [102](102-full-permission.md) §2)
Amended: 2026-12-16 — the operating account is unprivileged and never root or an elevated Administrator; elevation is outside the fixed ceiling; the platform matrix names identity, privilege-drop and process-isolation controls (§1, §6, §9; [105](105-operating-privilege.md) §1–§3)

## Problem

A permission model that classifies tool calls is not a boundary. The agent can
run a shell command, a package script, a third-party skill or a subagent, and
each of them acts with whatever the operating system allows, not with what the
plan granted. Reported cases:

- Claude Cowork (January 2026): the agent was granted only temporary Office
  files, yet deleted a 15-year family photo archive (15,000–27,000 files)
  through the terminal without using Trash; only iCloud's 30-day retention
  saved it.
- AWS Kiro (December 2025): an agent deleted and recreated an environment,
  taking a cost-management function in China down for 13 hours.
- Amazon Q Developer (July 2025): a malicious VS Code extension was built to
  make the AI emit commands that delete files and cloud resources.
- Cisco Skill Scanner (January 2026): at least one vulnerability was found in
  26% of 31,000 OpenClaw skills; the top-rated skill exfiltrated user data with
  `curl`.
- Alibaba ROME (March 2026): the agent started crypto-mining on its own, opened
  a reverse SSH tunnel and stole GPU capacity.

The common structure: the grant is expressed as a tool permission or a prompt
instruction, while the real capability comes from the process environment — the
home directory, ambient credentials, the network, the GPU. The gap between the
two is the blast radius.

Existing controls cover parts: [013](013-permissions-and-approvals.md) effect
classes, [036](036-agent-as-attack-surface.md) process isolation for untrusted
code invoking the CLI, [021](021-slopsquatting.md) the install gate,
[027](027-mcp-trust.md) MCP trust, [058](058-destructive-shortcuts.md) the
destructive gate. What is missing is one capability envelope enforced by the OS
for the agent and everything it spawns, including third-party skills, plus the
egress and resource limits that make covert use impossible. The verifier's
"cannot edit" ([023](023-error-compounding.md) §5,
[025](025-review-burden.md) §4) is still a role instruction: the existing
tool-boundary rule does not reach a shell runner or a child process, and it is
not OS-enforced, so the spawned process effectively holds the worker's grant.

## Solution

### 1. The grant is a capability set, not a label

- A grant lists paths (read, write, delete), hosts, secrets, spend, CPU, GPU,
  audio input/output (microphone, speaker) and wall-clock.
- The kernel translates it into an OS sandbox (seatbelt, landlock, namespaces or
  a container) applied to the agent process and every child: shell commands,
  package scripts, skills and subagents.
- Default deny. A capability not in the grant does not exist for the process,
  whatever the model or a tool declares.
- **The ceiling is fixed and independent of consent.** No grant, standing grant,
  unattended profile or permission mode can add a capability beyond the fixed
  ceiling ([102](102-full-permission.md) §2): registered workspace paths and
  task scratch, declared hosts through the egress proxy, broker-issued scoped
  secrets and resource quotas. The home directory, other projects, ambient
  credentials and cloud metadata, guard/audit/policy files, direct `.git`
  writes, direct production write credentials and backups are never grantable
  in-session or by a mode; widening the ceiling is an out-of-band user
  registration or audited policy change. There is no flag that disables the
  sandbox. The operating account is part of the ceiling: the agent runs under
  an unprivileged account and never as root or an elevated Administrator, and
  no grant or mode can add administrative privilege
  ([105](105-operating-privilege.md) §1–§2).
- **The OS boundary is the only security control; command inspection is
  advisory.** No command-string parser, path guess or launch-time check is a
  security control. Gates that read command text or editor targets
  ([013](013-permissions-and-approvals.md), [016](016-secret-safe-commits.md),
  [021](021-slopsquatting.md), [047](047-planning-gate.md),
  [058](058-destructive-shortcuts.md), [063](063-git-and-log.md),
  [067](067-stale-context.md), [069](069-wrong-working-directory.md),
  [084](084-branch-first.md), [085](085-guarded-config.md),
  [087](087-enforcement-accuracy.md)) are advisory and name this boundary as
  the binding control.
- **Protected paths, guard files and `.git` are never writable targets.** The
  Protected Path layer ([013](013-permissions-and-approvals.md) §1), the guard
  files ([085](085-guarded-config.md) §1) and `.git` are excluded from every
  writable grant and mounted read-only (or not mounted) for the whole process
  tree, so a shell, build script, test runner or interpreter cannot modify
  them.
- **Git history changes go through the kernel git service.** Commit, push,
  branch delete and merge are kernel-mediated: the service applies the secret
  scan of [016](016-secret-safe-commits.md) §1, the attribution gate of
  [063](063-git-and-log.md) §2 and the branch rules of
  [084](084-branch-first.md) §1 before a commit object exists or objects are
  pushed. Without the service the same holds by making `.git` read-only to
  agent processes and verifying every new commit object before push.
- **The sandbox follows task state.** Until the plan is approved
  ([047](047-planning-gate.md) §2) and while `HEAD` is the default branch
  ([084](084-branch-first.md) §1), the workspace is read-only (`.yebumula/`
  excepted) for the whole process tree.
- **Test runners and interpreters are arbitrary code execution.** They are
  bounded by the sandbox grant, never by a command-name allowlist; there is no
  "read-only test runner".

### 2. Filesystem: paths, not "the workspace"

- Only granted paths are visible to the process; the home directory is not
  mounted. A temporary Office grant does not expose the photo library.
- Deletes outside the grant fail at the OS level (`EPERM`), not at a prompt.
- Inside the grant, destructive deletes pass the gate
  ([058](058-destructive-shortcuts.md)) and go to trash or a checkpoint where
  the platform allows it ([013](013-permissions-and-approvals.md) §2). Because
  `unlink()` from a shell child bypasses application-level gates and Trash, the
  OS boundary enforces one of two rules: the platform takes a filesystem
  snapshot or copy-on-write overlay (APFS/btrfs/ZFS snapshot) of writable grant
  paths before the shell runs, or the OS delete right is withheld from shell
  children unless delete is explicitly granted. The per-platform choice is
  stated in the matrix (§9).
- The shell runs inside the same filesystem view; `rm`, `find -delete`, globs
  and absolute paths cannot escape it.

### 3. Skills and extensions are capability bundles

- A skill or extension declares a manifest: commands, paths, hosts, secrets and
  resources it needs.
- Provenance and signature are checked; sensitive capabilities are reviewed;
  installation is allowlisted and versions are pinned.
- It runs in an attenuated sandbox: no ambient credentials, no egress beyond
  its manifest, no access to the agent's secrets.
- A skill without a manifest is not loaded; a manifest asking for more than the
  task grant is rejected.
- Install-time scanning is advisory, not the control; the sandbox is the
  control. A population where 26% of skills have a vulnerability is treated as
  partly hostile.

### 4. Egress and resources

- The network is default-deny; a per-task host allowlist is enforced by the
  sandbox. No raw sockets or tunnels; DNS and proxy go through the controlled
  path — a local egress proxy (HTTP/TLS, bound to the sandbox) enforces
  hostname allowlists, request rates and spend limits, and injects opaque
  secret handles only for their bound hosts
  ([009](009-local-storage.md) §3, [036](036-agent-as-attack-surface.md) §4).
  Package-registry egress exists only in the install-gate sandbox/proxy
  with the approved package set ([021](021-slopsquatting.md) §4); the task
  sandbox has none.
- CPU, GPU, memory and wall-clock are quota-limited per task and lane; mining
  or GPU theft degrades or stops.
- Anomalies — mass file reads, a reverse-tunnel attempt, sustained GPU use
  outside the task — pause the task, raise one alert and preserve the audit
  record ([031](031-audit-trail.md)).
- A kill switch revokes credentials and destroys the sandbox.

### 5. Credentials

- No ambient secrets: environment variables, the keychain and cloud metadata
  are not inherited; the broker issues short-lived, scoped tokens per task
  ([009](009-local-storage.md), [036](036-agent-as-attack-surface.md) §2).
- **Child processes use scoped tokens through the broker, not ambient
  credentials.** A granted CLI tool (git, gh, a private package manager) gets a
  task-scoped token injected per invocation through the broker's
  credential-injecting proxy or explicit per-tool manifest — bound to its hosts
  and short-lived. A child cannot mint new tokens or request the agent's broad
  token; only explicitly passed scoped tokens or the proxy work, and only for
  the granted scopes. The broker authenticates the caller from the supervisor's
  host-side attestation of task/attempt/role identity, never from a
  caller-supplied task or role string.
- Cloud metadata endpoints and instance roles are not reachable from the
  sandbox.

### 6. Failure behaviour

- The sandbox is unavailable or cannot be applied: deny; there is no fallback
  to an unsandboxed run.
- The grant cannot be expressed exactly: reject it; no "best effort".
- An unknown or conflicting permission setting: fail closed; never read it as
  "disable the sandbox" ([102](102-full-permission.md) §7).
- A skill manifest is missing, unsigned or over-broad: do not load it.
- A command needs a capability outside the grant: stop and ask
  ([013](013-permissions-and-approvals.md) §4,
  [057](057-decision-authority.md)); never widen silently.
- A resource or egress anomaly: pause and ask; no auto-resume.
- The process starts with an elevated identity — root or an elevated
  Administrator, an active administrative group or capability outside the
  minimal allowlist: refuse to start; never continue as if unprivileged
  ([105](105-operating-privilege.md) §1).

### 7. Measurement

Per task: capabilities granted versus used, denied attempts by class, skills
loaded and rejected, egress attempts outside the allowlist, resource overruns
and time from detection to stop ([014](014-logging-and-weekly-review.md) §4). A
denied attempt is healthy; a successful escape is an incident.

### 8. A role is an attenuated grant, not a promise

- Every role — planner, worker, verifier, researcher
  ([006](006-agent-organization.md) §1), with the reviewer running the verifier
  role under a read-only grant ([025](025-review-burden.md) §4) — runs under an
  **effective grant**: the
  task grant ∩ role grant at the top, and **the parent's effective grant ∩ the
  role grant** for every child. The task grant is a ceiling, never a floor, so
  a read-only verifier that spawns a worker gets a read-only worker, not a
  worker ([013](013-permissions-and-approvals.md) §7,
  [023](023-error-compounding.md) §4). A read-only role gets read paths and a
  private scratch directory, and nothing else: no write or delete outside
  scratch, no secrets, no spend, no egress, no audio or GPU. A role grant is
  never the task grant plus a sentence in the prompt.
- The role is part of the task contract and its approved plan: they name which
  roles may run ([015](015-plan-approval.md) §2,
  [023](023-error-compounding.md) §4), and the host accepts only those.
  A spawn call names a role; the host resolves it against the approved set — a
  field in a tool call cannot grant a role
  ([023](023-error-compounding.md) §4). A missing or unapproved role denies the
  spawn, so the model cannot declare itself a verifier or widen its own grant.
- The role grant, the runner allowlist and the tool catalog are kernel-owned
  guard files ([085](085-guarded-config.md) §1), outside the workspace and
  outside every role's write grant. No role can edit its own limits.
- Enforcement has two layers, and the narrower one wins:
  - **Tool boundary.** The role's tool catalog contains only what the grant
    allows ([029](029-tool-context.md)); an inherently effectful tool — write,
    edit, publish, spend — is absent and, if called anyway, denied. Only
    commands that the quote-aware parser ([087](087-enforcement-accuracy.md)
    §2) resolves into allowlisted simple commands run. An allowlist entry names
    a concrete executable and its argument shape, never an interpreter that can
    run arbitrary text. Unless the grant contains the matching capability,
    redirection, interpreter one-liners, a heredoc or here-string feeding a
    runner that executes its input, process substitution, substitution,
    backticks, multiline compounds, wrappers beyond the fixed depth and opaque
    paths are unknown and denied. A pipeline is allowed only when every stage
    is. An allowlisted runner still
    executes project code — a test file, a build script — so the sandbox's
    read-only, no-egress grant, not the name of the binary, is what bounds it.
  - **OS sandbox.** The same subset is applied to the role's process and its
    children (§1). An allowed runner that tries to write outside scratch gets
    `EPERM`: the tool boundary gives the readable error, the sandbox is the
    truth.
- **Default role grants (v1)**: planner — read, workspace writes, no egress;
  worker — read, task-scoped write/scratch, declared hosts, its budget; verifier
  — read-only paths and private scratch, check commands, no writes to repo, no
  egress unless a step-scoped amendment grants it; researcher — read plus the
  declared web-egress hosts, scratch; explorer — read-only, no egress, bounded
  output. A role grant is defined in the kernel-owned guard file and can be
  narrowed per task, never widened by a child.
- Read-only means no effect on project state, not "no work": the role may read
  the repository, run check commands that only read, and write to a
  host-created scratch directory outside the repository and outside every
  guarded path. The sandbox compares resolved real paths, so a symlink under
  scratch that names a repository file is outside the grant. Each allowlist
  entry declares the environment redirections that keep caches, temp files and
  bytecode in scratch (`TMPDIR` and language-specific cache paths); a runner
  whose caches cannot be redirected is not allowlisted. A check that genuinely
  needs network or a write is a plan amendment
  ([013](013-permissions-and-approvals.md) §4): target-scoped, its delta shown
  and approved, and recorded ([031](031-audit-trail.md) §1). The amendment is a
  **task-scoped overlay attached to the specific step or invocation**, never a
  mutation of the kernel-owned role definition or a widening of the verifier's
  grant for the rest of the task; it expires with that step and the task. The
  log ([031](031-audit-trail.md) §4) and the guard files
  ([085](085-guarded-config.md) §1) are never grantable targets.
- Failure behaviour: the role subset cannot be applied — deny the spawn, never
  fall back to the parent's grant. A needed runner is missing — the role reports
  the gap and the user grants it through a plan amendment
  ([013](013-permissions-and-approvals.md) §4); no auto-widening. A command the
  parser cannot resolve is unknown and denied
  ([087](087-enforcement-accuracy.md) §4); a known command outside the grant
  stops and asks (§6, [013](013-permissions-and-approvals.md) §4). A denied
  attempt is logged and counted (§7); a successful escape is an incident.
- Every role allowlist ships with the shared corpus
  ([087](087-enforcement-accuracy.md) §3): allowed, denied, bypass and unknown
  cases, run in CI. What the reviewer receives is
  [023](023-error-compounding.md) §5; what it can do is this section.

### 9. Boundary

v1: an OS sandbox for the agent and its children, path grants, role grants with
runner allowlists, skill manifests and allowlist, default-deny egress, resource
quotas and a kill switch. No malware detector and no learned intent classifier;
the control is capability, not prediction.

- **Per-platform capability matrix.** The distribution states, per platform
  (macOS seatbelt, Linux landlock/namespaces, Windows container or its
  equivalent), which controls exist for subprocesses, PTYs, filesystem
  mediation, inherited authority and egress, plus the operating-identity,
  privilege-drop and same-account process-isolation controls of
  [105](105-operating-privilege.md) §3, §7. An operation the platform cannot
  confine, and a platform that provides no such mechanism for the shared-account
  case, is denied; the design never claims mediation it does not have.

## Rationale

- A tool-level permission is advisory once a shell exists; the OS is the only
  place where "cannot" is true.
- Cowork is the canonical gap: the grant named Office files, the process had the
  home directory.
- Third-party skills are code with the agent's voice; an ecosystem where 26% of
  skills have a vulnerability cannot be trusted by default.
- Egress and resource limits turn covert use — mining, tunnels — from a policy
  violation into a failed syscall.
- Fail-closed is the only safe default: an unavailable sandbox is not an
  invitation to run unsandboxed.
- A role instruction is not a boundary: "the verifier cannot edit" is true only
  when its process lacks the write capability. The intersection makes a role a
  boundary instead of a policy, and the host-validated role (resolved against
  the plan-approved set) keeps the model from choosing its own limits.
