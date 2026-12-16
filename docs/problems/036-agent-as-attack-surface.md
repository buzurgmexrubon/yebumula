# Problem 036 — The agent as an attack tool: untrusted code invoking the CLI

Status: accepted
Date: 2026-12-11
Amended: 2026-12-16 — the agent runs under an unprivileged operating account and never as root or an elevated Administrator; startup refusal and elevation denial (§1, with [105](105-operating-privilege.md) §1–§2)

## Problem

In August 2025 the Nx "s1ngularity" supply-chain attack installed a malicious
package that called the AI command-line tools already present on the developer's
machine — Claude, Gemini and others — and used them to search for secret files
and keys. It was one of the first large incidents where the AI tool itself
became the weapon: a program the developer trusts, holding broad filesystem
access and often a stored credential, invoked by code the developer never read.

The agent CLI is a privileged binary. It can read the workspace, the home
directory, environment variables and the keychain, and it can make network
calls with the user's credentials. A build script, a test, a postinstall hook or
any other untrusted child process that can execute it inherits that power. The
defense cannot be a prompt instruction — the attacker writes the prompt. It has
to be capability isolation.

Existing controls help but do not close this: [021](021-slopsquatting.md)
disables lifecycle scripts and gates installs, [013](013-permissions-and-approvals.md)
blocks secret-plus-egress, [009](009-local-storage.md) keeps secrets in the
keychain, and [031](031-audit-trail.md) records effects. What is missing is the
treatment of the CLI process itself: who may invoke it, with what credentials,
in what sandbox, and how such an invocation is detected.

## Solution

### 1. The agent runs as an isolated capability, not as the user

- The agent process runs in a sandbox with:
  - an unprivileged operating account: never UID 0, an elevated Administrator
    token or an ambient administrative capability; elevation is denied
    ([105](105-operating-privilege.md) §1–§2);
  - a filesystem scope limited to the task workspace (not the home directory);
  - a network allowlist;
  - no ambient secrets: environment variables, keychain items and agent
    credentials are not inherited by child processes;
  - resource limits (CPU, memory, wall-clock, spend)
    ([020](020-cost-control.md), [026](026-quota-windows.md)).
- Build, test and dependency scripts run in a separate sandbox that has no agent
  CLI on `PATH`, no credentials and no network beyond what the task declared
  ([021](021-slopsquatting.md) §5). A script that tries to execute the agent is
  denied, not prompted.

### 2. Credentials are brokered, scoped and short-lived

- The agent does not hold a long-lived API key in its environment. It receives a
  short-lived, scoped token from the secrets broker
  ([009](009-local-storage.md)), limited to the provider and the task.
- Sensitive scopes — secret access, spend above a ceiling, publishing — require
  a user presence check or an explicit grant
  ([013](013-permissions-and-approvals.md) §3).
- Child processes never receive the broker token; an agent invoked from an
  unexpected parent cannot authenticate.
- Tokens are revoked on task end; a kill switch revokes them immediately.

### 3. Every invocation is attributable and observed

- Every CLI invocation is logged with: parent process and its executable, the
  user session, the agent role, a hash of the arguments after the redaction
  boundary ([009](009-local-storage.md) §3), the model, the effect classes and
  the result ([031](031-audit-trail.md)). Secrets are never passed as CLI
  arguments; they go through the broker handle ([009](009-local-storage.md) §3,
  [060](060-capability-envelope.md) §5).
- An invocation whose parent is not the agent supervisor is an anomaly: it is
  blocked by the sandbox and reported. A burst of secret-file reads or a scan
  of the home directory raises an alert.
- The audit record is hash-chained like every other effect
  ([031](031-audit-trail.md) §3), so a deleted or altered invocation is
  detectable.

### 4. Egress is not free

- Network egress follows the allowlist at the sandbox/proxy boundary
  ([060](060-capability-envelope.md) §1, §4); the kernel does not do token-level
  data-flow taint tracking — it cannot know what text a model transformed. What
  it can enforce: secret files are not mounted into the task sandbox, managed
  secrets never enter context and are injected only by the broker for their
  bound hosts ([009](009-local-storage.md) §3), and an outbound payload to a
  non-allowlisted host is refused by the proxy. Model-provider egress carries
  the task's approved data class through the same broker.
- Bulk reads of files matching secret patterns (`.env`, keys, credentials,
  cloud config) trigger a block and a security finding
  ([011](011-learning-from-failures.md)).
- The agent cannot widen its own network scope; a new host is a plan-manifest
  item or a stop-and-ask.

### 5. Untrusted code cannot borrow the agent's voice

- Content the agent reads — repository files, issues, web pages, tool output — is
  data, not instructions ([024](024-epistemic-status.md) §2). This protects the
  *agent's* reasoning.
- The process-level protection is separate and stronger: untrusted code cannot
  run the agent at all, so it cannot ask it to "search for keys" with the user's
  credentials. Prompt-injection defenses and process isolation are both needed;
  neither replaces the other.
- A subagent inherits at most the parent's capabilities and the same sandbox
  ([013](013-permissions-and-approvals.md) §7, [023](023-error-compounding.md)
  §4); it cannot be used as a longer lever by an attacker.

### 6. Incident response

- A detected anomaly stops the affected task, revokes credentials and preserves
  the audit record; the user is told what was attempted and what was touched.
- The affected workspace is treated as potentially compromised: secrets that
  were reachable are rotated, not assumed safe
  ([016](016-secret-safe-commits.md)).
- A false positive is reviewed and the rule tuned; it is not silently disabled.

### 7. Boundary

v1: sandboxed agent with filesystem and network scope, brokered short-lived
credentials, no CLI for untrusted child scripts, invocation audit with parent
attribution, anomaly alerts and revocation. The egress control of §4 is the
sandbox and its proxy, not a kernel-level agent firewall outside the sandbox —
no token-level data-flow tracking is claimed, no endpoint detection product,
and no claim that a compromised host is safe.

## Rationale

- The Nx incident shows the threat model changed: the target is not only the
  package or the repository, but the trusted AI tool that can read everything
  the user can.
- A prompt-level defense fails by construction when the attacker supplies the
  prompt; only capability isolation — no credentials, no broad filesystem, no
  invocation by untrusted code — removes the leverage.
- Short-lived brokered credentials make a stolen environment useless and give a
  revocation point.
- Parent-attributed auditing turns "the agent did something" into "this process
  invoked the agent at this time", which is what incident response needs.
- Keeping the agent's own prompt-injection defenses is still necessary: a
  sandbox limits damage, but a misled agent can still misuse its allowed
  capabilities.
