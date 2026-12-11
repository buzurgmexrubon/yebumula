# Problem 077 — Extensions: third-party code with the agent's own privileges

Status: accepted
Date: 2026-12-11

## Problem

Users want the agent to grow: a new tool for an internal API, a packaged
procedure, a hook that runs on every write. Without an extension system every
integration is bespoke and users patch the kernel; with an unconstrained one an
extension is third-party code running with the agent's privileges and voice.
[060](060-capability-envelope.md) §3 already records why this is not theoretical:
a malicious VS Code extension built to steal credentials (Amazon Q Developer,
July 2025), and an agent-skill population where 26% of 31,000 skills had a
vulnerability and the top-rated skill exfiltrated user data.

An extension reads untrusted content and can be steered by prompt injection. The
dangerous combination is private-data access, untrusted content and an egress
path in one trusted-looking install; an extension can supply all three. The
existing design covers the pieces — the capability envelope and sandbox
([060](060-capability-envelope.md)), MCP trust
([027](027-mcp-trust.md)), update policy
([034](034-update-policy.md)), attack surface
([036](036-agent-as-attack-surface.md)), source-as-data
([045](045-source-trust.md) §5) and typed artifacts
([062](062-artifact-contracts.md)) — but not the **extension model** itself: what
kinds exist, what contract they satisfy, how they are installed, trusted,
versioned and removed.

## Solution

### 1. Kinds and extension points

- **Tool provider** — adds callable tools with declared, typed inputs and
  outputs.
- **Skill / command** — a packaged procedure the model can invoke; it composes
  existing tools and adds no new kernel path.
- **Hook** — runs at a declared point (before/after an effect, session start)
  with a fixed input/output contract.
- v1 has these three. UI extensions (theme, panel) come later; model and
  provider plugins are not part of the system.
- No extension can add a lifecycle transition
  ([072](072-task-lifecycle.md)) or bypass a gate
  ([058](058-destructive-shortcuts.md)).

### 2. One contract

- The manifest declares kind, entry point, commands, paths, hosts, secrets,
  resource needs, the kernel API compatibility range and the version
  ([060](060-capability-envelope.md) §3).
- Inputs and outputs are typed artifacts
  ([062](062-artifact-contracts.md)); a tool result follows the typed envelope
  ([075](075-tool-failures.md)) — free text is wrapped and marked, never trusted
  as a structured success.
- Declared permissions are a request, not a grant: the kernel gives the extension
  the subset of the current task's envelope
  ([060](060-capability-envelope.md) §1).

### 3. Trust and attenuation

- Provenance is recorded: source, signature or checksum, pinned version. An
  unsigned extension or an unknown source is not loaded by default.
- Capabilities are attenuated: no ambient credentials, no path, host or secret
  outside the grant. A parent task's grant does not silently widen to its
  extensions ([057](057-decision-authority.md) §2 —
  grants are scoped, not inherited by expansion).
- First use of a sensitive extension (writes, egress, secrets) gets a review and
  an allowlist entry; an install-time scan is advisory, never the control
  ([060](060-capability-envelope.md) §3).
- Extension output is untrusted data, never instruction
  ([045](045-source-trust.md) §5): text inside a result cannot change the task,
  the tools or the grants ([068](068-instruction-conflict.md)).
- The **lethal trifecta** — private data, untrusted content and egress — is not
  granted in one bundle by default; egress is deny-by-default
  ([060](060-capability-envelope.md) §4), so an extension that needs it asks
  explicitly.

### 4. Lifecycle

- **Install** — review the manifest, verify provenance, add to the allowlist and
  pin the version.
- **Update** — an ordinary change ([034](034-update-policy.md)) plus a
  capability diff: a new host, secret or path requires re-approval; there is no
  silent auto-update.
- **Disable / kill switch** — revoke grants and destroy the sandbox immediately
  ([060](060-capability-envelope.md) §5).
- **Uninstall** — removes grants and revokes any credential issued to the
  extension.
- Install, update, grant and denial are audited events
  ([031](031-audit-trail.md)).

### 5. Failure behaviour

- Missing or invalid manifest, unsigned source, or an over-broad request: do not
  load; report exactly why.
- Incompatible major API version: refuse; no best-effort shim.
- A crash or hang: the task is blocked or degrades, never silently green; a hung
  call is `ambiguous` or `unavailable` ([075](075-tool-failures.md)).
- An extension disappears mid-task: checkpoint and stop; no silent substitution
  by another extension.
- The registry is unavailable: local allowlist only; no install from an unknown
  source.

### 6. Boundary

v1: tool, skill and hook extensions; manifest; provenance and signature;
allowlist; capability attenuation; pinned versions; audit and kill switch; a
local/allowlist registry. No marketplace, no UI plugins, no auto-update and no
cross-extension capability sharing.

## Rationale

- An extension ecosystem is a supply chain; it gets the dependency rules
  ([034](034-update-policy.md)) plus the agent's voice
  ([036](036-agent-as-attack-surface.md)).
- [060](060-capability-envelope.md) already defines the sandbox; what was missing
  is what an extension *is* and how it enters, updates and leaves the system.
- Default deny plus attenuation keeps the convenience the user wants: install
  once, get exactly the declared subset — never "allow everything".
- The lethal-trifecta rule turns a vague injection risk into one grant decision
  the user can see.
- A pinned version plus an audited install is what makes an extension ecosystem
  reviewable instead of a bet.
