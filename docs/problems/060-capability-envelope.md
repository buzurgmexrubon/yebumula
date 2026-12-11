# Problem 060 — The capability envelope: a grant the OS enforces

Status: accepted
Date: 2026-12-11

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
egress and resource limits that make covert use impossible.

## Solution

### 1. The grant is a capability set, not a label

- A grant lists paths (read, write, delete), hosts, secrets, spend, CPU, GPU,
  audio input/output (microphone, speaker) and wall-clock.
- The kernel translates it into an OS sandbox (seatbelt, landlock, namespaces or
  a container) applied to the agent process and every child: shell commands,
  package scripts, skills and subagents.
- Default deny. A capability not in the grant does not exist for the process,
  whatever the model or a tool declares.

### 2. Filesystem: paths, not "the workspace"

- Only granted paths are visible to the process; the home directory is not
  mounted. A temporary Office grant does not expose the photo library.
- Deletes outside the grant fail at the OS level (`EPERM`), not at a prompt.
- Inside the grant, destructive deletes pass the gate
  ([058](058-destructive-shortcuts.md)) and go to trash or a checkpoint where
  the platform allows it ([013](013-permissions-and-approvals.md) §2).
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
  path.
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
- A skill cannot request the agent's token; child processes cannot
  authenticate.
- Cloud metadata endpoints and instance roles are not reachable from the
  sandbox.

### 6. Failure behaviour

- The sandbox is unavailable or cannot be applied: deny; there is no fallback
  to an unsandboxed run.
- The grant cannot be expressed exactly: reject it; no "best effort".
- A skill manifest is missing, unsigned or over-broad: do not load it.
- A command needs a capability outside the grant: stop and ask
  ([013](013-permissions-and-approvals.md) §4,
  [057](057-decision-authority.md)); never widen silently.
- A resource or egress anomaly: pause and ask; no auto-resume.

### 7. Measurement

Per task: capabilities granted versus used, denied attempts by class, skills
loaded and rejected, egress attempts outside the allowlist, resource overruns
and time from detection to stop ([014](014-logging-and-weekly-review.md) §4). A
denied attempt is healthy; a successful escape is an incident.

### 8. Boundary

v1: an OS sandbox for the agent and its children, path grants, skill manifests
and allowlist, default-deny egress, resource quotas and a kill switch. No
malware detector and no learned intent classifier; the control is capability,
not prediction.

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
