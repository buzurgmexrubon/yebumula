# Problem 034 — Stale versions: continuous update and vulnerability patching

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — a new extension or MCP version is a new user install (§5, with [077](077-extensions.md) §4)

## Problem

Pinning a dependency is not the end of supply-chain work; it is the start. A
pinned version eventually contains a known vulnerability, and an old version is
an attack surface that nobody is watching. The same is true of the runtime, the
operating system, base images, MCP servers and the agent itself. Most teams do
not ignore this deliberately — they simply have no inventory, no advisory feed,
no owner and no cadence, so an update happens when something breaks, which is
the worst possible trigger.

[021](021-slopsquatting.md) gates installation and pins exact versions,
[018](018-implementation-language.md) minimises dependencies and pins Node LTS,
and [027](027-mcp-trust.md) pins MCP servers. But there is no lifecycle policy:
nothing watches advisories, nothing defines how fast a severity must be patched,
nothing tracks end-of-life, and nothing turns an update into a verified change
with a rollback.

## Solution

### 1. Inventory and SBOM

- The project keeps a machine-generated inventory (SBOM) of exact versions:
  direct and transitive dependencies, the runtime and OS, base images, CI
  actions, MCP servers and plugins, and the agent/plugin version itself.
- The inventory is generated from lockfiles and runtime probes, updated whenever
  a dependency or tool changes, and stored as an artifact
  ([025](025-review-burden.md) §1). An unknown version is an inventory gap, not
  "probably fine".

### 2. Advisory monitoring

- The kernel checks advisories (OSV/GitHub-style feeds) against the inventory on
  a schedule (default daily) and before an install (the gate in
  [021](021-slopsquatting.md)).
- Every hit is classified by severity, reachability (is the vulnerable code path
  actually used) and exploitability. Reachability changes priority but never
  makes a critical advisory ignorable. Automated reachability analysis is
  scoped to ecosystems with deterministic tooling; elsewhere reachability
  defaults to `unknown`/assumed reachable, with optional human triage
  annotations — never an LLM guess (§8).
- If the advisory feed is unavailable, the status is **unknown**, shown as such,
  and retried; the system never reports "clean" from a failed check.

### 3. Patch SLA and end-of-life

- Severity-based target times: critical 24-72 hours, high 7 days, medium 30
  days, low in the next regular cycle. The clock starts when the advisory is
  matched, and it is visible in the weekly review.
- A deliberate delay is a recorded risk acceptance with a reason, an owner and
  an expiry date — not a silent backlog.
- **No-fix cases.** An advisory with no upstream fix yet, or whose fix requires
  an incompatible major upgrade, does not breach the SLA as a failure: it
  enters a tracked mitigation path — disable the feature, remove the dependency,
  add a compensating control, or a mandatory recorded risk acceptance within
  the SLA window — and is tracked until a fix ships.
- End-of-life dates for the runtime, framework and OS are tracked; an upgrade
  plan exists before the EOL date, not after it.

### 4. An update is a change, not an install

- Updating is a normal change: a branch, the required checks, release-note
  review for breaking changes, the lockfile update, a rollback plan, and the
  merge gate ([033](033-merge-gate.md)).
- Security patches may be expedited, but not unverified; the required checks
  still run. Staged or canary rollout is used where the deployment supports it.
- After the change, the affected behaviour is monitored; a regression is
  reverted to the pinned previous version and recorded
  ([011](011-learning-from-failures.md)).

### 5. Automation boundaries

- A bot or scheduled job may propose updates (a merge request with changelog and
  test results). It may not push to a protected branch
  ([033](033-merge-gate.md)).
- Automatic merge is allowed only for a security patch with green checks, an
  allowed update class and an explicit configuration, and only after the new
  version passes the [021](021-slopsquatting.md) install gate: a minimum
  release age (cooldown), a provenance/signature check, and the version
  explicitly named as the fix in the advisory. An update whose diff touches
  install scripts or adds new transitive dependencies is rejected from
  auto-merge and goes to a human. Major/breaking upgrades always need a human
  decision. Auto-merge is a pre-authorized, recorded waiver in the gate
  manifest's permitted exceptions — the independent-approval requirement of
  [033](033-merge-gate.md) §1 is satisfied by that configured waiver, never
  silently bypassed.
- The runtime, the agent itself and MCP servers are never silently
  auto-updated; a version change re-enters their approval
  ([018](018-implementation-language.md), [027](027-mcp-trust.md)). A new
  version of an extension or an MCP server is new code and re-enters the user's
  reviewed install path, audited by the agent; it is never an agent-side update
  ([077](077-extensions.md) §4, §5).

### 6. Reporting

- The weekly review ([014](014-logging-and-weekly-review.md) §4) gains an update
  section: open advisories by severity, SLA breaches, stale dependencies, EOL
  dates approaching, updates applied/reverted, and risk acceptances expiring.
- The dashboard shows the same; a stale critical advisory is a visible failure,
  not a line in a log nobody reads.

### 7. Failure behaviour

- Advisory feed unavailable: mark unknown, retry, and say so; no false clean.
- Update fails its checks or regresses: roll back to the previous pinned
  version only if that version has no known exploitable advisory against the
  current security baseline; otherwise prefer a safe forward fix or isolation
  and keep the security patch — never roll back into a known vulnerable
  version. The failure is recorded and the next attempt needs a different
  approach ([001](001-evidence-and-stopping.md) §3).
- No inventory or no lockfile: the update gate is not satisfied; the project is
  reported as unmanaged, not assumed current.
- The agent cannot run the checks (for example, no test command): security
  patches are not auto-merged; a human decides with the gap stated.

### 8. Boundary

v1: SBOM generation, scheduled advisory matching, severity SLA with recorded
risk acceptances, EOL tracking, bot-proposed updates through the normal gate,
and the weekly report. Automated reachability analysis only for ecosystems with
deterministic tooling (else `unknown` + optional human triage). No fully
automatic major upgrades and no third-party security-score product as the
source of truth.

## Rationale

- A pinned version is a snapshot; without monitoring it becomes a liability.
  The attack surface grows with age, not with the number of dependencies alone.
- Reachability makes priority honest, but it must not become an excuse: a
  critical advisory with an unclear path is still critical until shown
  otherwise.
- An SLA with a recorded, expiring risk acceptance is the difference between a
  managed delay and an invisible backlog.
- Updates that bypass tests and rollback create more incidents than the
  vulnerabilities they fix; the merge gate applies to security work too.
- Automatic merge only for a narrow, configured class keeps the speed benefit
  without handing the supply chain to a bot.
