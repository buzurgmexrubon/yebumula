# Problem 077 — Extensions: third-party code with the agent's own privileges

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — third-party knowledge is audited and rewritten, never installed by the agent (§4, with 021, 027, 031, 034, 045, 060 §8, 062, 068, 085)
Amended: 2026-12-12 — a suppression marker in audited material is itself an audit finding and never changes the audit's rules (§4, with 031, 062, 092, 093)
Amended: 2026-12-12 — no agent-proposed extension without a repeated need (§1)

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

One hole remains in that model: an agent asked to "add this skill" or "use this
plugin" can install third-party code as an ordinary step. A skill is an
instruction bundle, so installing it installs policy, and the package and MCP
gates do not cover the agent as an installer of knowledge. The rule has to name
who may install and what the agent does instead.

## Solution

### 1. Kinds and extension points

- **Tool provider** — adds callable tools with declared, typed inputs and
  outputs.
- **Skill / command** — a packaged procedure the model can invoke; it composes
  existing tools and adds no new kernel path.
- **Hook** — runs at a declared point (before/after an effect, session start)
  with a fixed input/output contract. Hooks are **observe/veto-only**: they can
  read the event and block the action, never mutate the effect arguments or
  target. Hooks run in deterministic order (declared priority, then id), cannot
  trigger nested hooks or recursive effects, and have a strict per-hook
  timeout; a timeout or failure blocks the effect (fail closed) and is
  recorded.
- v1 has these three. UI extensions (theme, panel) come later; model and
  provider plugins are not part of the system.
- **No agent-proposed extension without a repeated need.** A new tool provider, skill,
  command or hook — or a plugin bundling them — is authored only after the same
  missing capability appears in at least two recorded tasks. Each occurrence is
  a record with the task id, the missing capability and what was done instead,
  in the event log ([031](031-audit-trail.md) §1,
  [014](014-logging-and-weekly-review.md) §3), and the kernel counts them; a
  one-off need is an ordinary tool call or a project-local script
  ([029](029-tool-context.md) §1). An explicit user request for a local
  extension is the user's decision, recorded with its reason
  ([010](010-recommendation-and-decision.md) §5); this rule bounds the agent's
  own proposals, not the user's choice. A new agent role needs the same
  evidence, under [006](006-agent-organization.md) §5's rule that added layers
  must earn their cost. A proposal after a single occurrence is declined and
  recorded ([031](031-audit-trail.md) §1).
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

### 4. Third-party knowledge is audited, never installed

- The agent does not install or enable a third-party skill, plugin package,
  hook bundle, knowledge pack ([089](089-domain-knowledge-packs.md) §1) or MCP
  server on its own initiative, and does not load third-party extension content
  it was not approved to use: not from a marketplace, not from a repository, and not
  because one request names it. Installation is a user action, out of band,
  under the contract, trust and lifecycle rules in this document; the agent's
  path to third-party content is **audit and rewrite**. An approved,
  user-installed extension is loaded and used under §2, §3 and
  [027](027-mcp-trust.md).
- This is a safety invariant ([068](068-instruction-conflict.md) §1), not a
  preference. An explicit request to install is answered by declining, naming
  the user-install path, offering the audit and rewrite, and recording the
  refusal as an audit event ([031](031-audit-trail.md) §1); a later request
  does not turn it into a grant.
- This is not the package gate. An ordinary library dependency stays under
  [021](021-slopsquatting.md), where the install gate runs with approval; an
  agent extension is not a dependency, because it carries instructions and
  privileges. The classification is a kernel check on content, not the model's
  judgement: a package that carries a skill, plugin, hook bundle, knowledge
  pack or MCP entry point is an extension however it was packaged, and is never
  agent-installed. The deterministic structural signatures are declared in
  config: extension manifest files, MCP/extension SDK imports, known hook/skill
  directory layouts, and registration calls in install scripts. As
  defense-in-depth the runtime invariant is absolute: **a package installed
  through the 021 dependency gate can never register a tool, hook, skill or MCP
  transport** — the kernel ignores extension registration from dependency
  installs regardless of any heuristic miss.
- **Audit is read-only and isolated.** The material is supplied by the user or
  fetched under a declared, host-pinned egress capability
  ([013](013-permissions-and-approvals.md) §4,
  [060](060-capability-envelope.md) §8) — never under the audit role's default
  grant, which has no egress or write. A fetch uses a reader that runs no code:
  no submodule update, LFS smudge, checkout filter or hook. The material is
  extracted into host-created scratch outside the repository
  ([060](060-capability-envelope.md) §8); archive members with an absolute
  path, `..`, or a link escaping that directory are rejected, and the sandbox
  compares resolved real paths.
- Nothing is executed: no script is run, no package manager or `npx`/`uvx`
  invoked, no shell sourced, no MCP server connected, and no environment,
  credential or keychain file read. The only commands are kernel-allowlisted
  readers and scanners — concrete executables ([060](060-capability-envelope.md)
  §8), never fetched for the audit, with no network-rule update and a resource
  cap.
- The audit is a typed artifact ([062](062-artifact-contracts.md)): per file
  its hash, source, license and findings; what the material claims; the
  capabilities it would request; install hooks and postinstall scripts; network
  endpoints; credential, `.env` or keychain access; reads of the home directory
  or outside the project; obfuscation; disabled checks or auto-approval; link
  entries, which are recorded and never followed; and any text addressed to the
  agent — an instruction inside the material is a finding, never a command
  ([045](045-source-trust.md) §5, [068](068-instruction-conflict.md)).
- **A suppression marker is itself an audit finding.** `.audit-ignore`,
  `SUPPRESSED`, a skip-file or skip-line pragma, a baseline entry, or any
  directive that asks a scanner to ignore a file, line, rule or finding
  (fingerprint) is recorded in the audit artifact
  ([062](062-artifact-contracts.md)) with its file, hash, kind and target, and
  is always reported; it is not a code finding of
  [092](092-security-finding-gate.md) §1 — it has no input-to-sink path — and
  it blocks the rewrite until a user decision is recorded
  ([031](031-audit-trail.md) §1). It never changes the audit's rules, which
  come from the auditor and the classset
  ([093](093-security-audit-coverage.md) §2, §4), not from the material: the
  auditor's scanner runs with inline suppression disabled and does not
  auto-discover configuration or baselines from the material's directory, the
  invocation and flags are part of the audit record, and whatever a marker
  targeted is scanned and classified as if the marker did not exist. A bundle
  that ships its own scanner config, baseline or ignore list is read as data
  and never executed: the file is recorded with its hash, its entries are
  examined one by one, and the file never changes the scanning rules.
- Provenance and license are recorded per component: source URL, commit, date
  and license. A bundle with disagreeing licenses is flagged rather than
  averaged; if any component's license forbids reuse, restricts use of the
  information, or is unknown, the rewrite stops at the recorded idea and
  neither code nor a reimplementation is produced. Code is not copied even when
  the license allows it: the idea is rewritten in this repository under its own
  modules, the Protected Path rules and tests.
- **Rewrite is a normal change**: plan, tests, review and, if it adds a
  dependency, the package or MCP gate unchanged
  ([021](021-slopsquatting.md), [027](027-mcp-trust.md)). The record links the
  audit artifact, the idea taken, what was rejected and why; the rewritten
  feature carries its own provenance and real-use state
  ([022](022-measuring-real-benefit.md) §8).
- A finding that the material is malicious is reported immediately with the
  file and hash and recorded as an audit event
  ([031](031-audit-trail.md) §1, §3); it is never silently skipped or "cleaned
  up". Material that cannot be read statically — packed, minified beyond
  reading, binary — is opaque: not installed, not run, not rewritten from; the
  audit stops and says what could not be read.

### 5. Lifecycle

- **Install (user).** The user installs through this reviewed path and the
  allowlist is written out of band, outside every role's write grant
  ([085](085-guarded-config.md) §1, §3); the kernel pins the version. The agent
  produces the audit artifact and proposes; it does not install (§4).
- **Update (user).** A new version is new code, so it is a new user install: the
  agent audits the diff, and a new host, secret or path requires re-approval;
  there is no silent auto-update ([034](034-update-policy.md)).
- **Disable / kill switch** — the user or kernel revokes grants and destroys the
  sandbox immediately ([060](060-capability-envelope.md) §4); the agent can
  request it.
- **Uninstall (user)** — removes grants and revokes any credential issued to the
  extension.
- Install, update, grant and denial are audited events
  ([031](031-audit-trail.md)).

### 6. Failure behaviour

- Missing or invalid manifest, unsigned source, or an over-broad request: do not
  load; report exactly why.
- Incompatible major API version: refuse; no best-effort shim.
- A crash or hang: the task is blocked or degrades, never silently green; a hung
  call is `ambiguous` or `unavailable` ([075](075-tool-failures.md)).
- An extension disappears mid-task: checkpoint and stop; no silent substitution
  by another extension.
- The registry is unavailable: local allowlist only; no install from an unknown
  source.

### 7. Boundary

v1: tool, skill and hook extensions; manifest; provenance and signature;
allowlist; capability attenuation; pinned versions; audit and kill switch; a
local/allowlist registry; agent-side audit-and-rewrite with no install path. No
marketplace, no UI plugins, no auto-update, no cross-extension capability
sharing, and no agent-initiated install of third-party knowledge.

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
- A skill is an instruction bundle: installing it installs policy. The only
  safe import by the agent is the idea, rewritten under this repository's own
  review, because the code and the voice are the attack surface.
- Audit without execution gets the knowledge without the capability: the plugin
  analysis that produced 086–090 and these amendments ran none of its code and
  still found nine problem classes.
- The gates stay where they are — packages under [021](021-slopsquatting.md),
  MCP under [027](027-mcp-trust.md); this rule removes the agent as an install
  path, not the user's.
