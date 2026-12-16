# Problem 095 — Framework coverage on paper: no OWASP crosswalk and no ledger

Status: accepted
Date: 2026-12-14
Amended: 2026-12-16 — the technique-level threat model, attack-technique ledger and red-team case corpus live in [106](106-threat-model-and-attack-catalog.md); the crosswalk stays class-level and a crosswalk item with no technique is thin coverage (§2, §5, §9)

## Problem

The security controls are written across many documents — effect gates
([013](013-permissions-and-approvals.md)), the capability envelope
([060](060-capability-envelope.md)), memory poisoning
([052](052-memory-poisoning.md)), the finding gate
([092](092-security-finding-gate.md)) and the audit ledger
([093](093-security-audit-coverage.md)) — but no document maps them to the
OWASP risk frameworks. A claim that "OWASP is covered" therefore has no
artifact behind it: the framework versions are unnamed, an unexamined item is
indistinguishable from a covered one, residual risks and not-applicable items
are invisible, and a new OWASP edition is not noticed.

Four classes also had no owner when the corpus was read against the lists:
system prompt leakage ([096](096-system-prompt-leakage.md)), client-side and
mobile checks ([097](097-client-side-security.md)), embedding and vector-index
risk ([098](098-embedding-index-security.md)), and the external-agent boundary
([037](037-multi-agent-coordination.md) §2 and §7). The rest of the work is to
make coverage a computed, reviewable record — not a prose claim and never a
claim of immunity.

## Solution

### 1. Pinned framework inventory and applicability

- The crosswalk is versioned and pins each framework by id, edition and the
  date it was verified. A new edition is a new crosswalk version, never a
  silent edit.

| Id | Framework (pinned) | Items | Verified |
| --- | --- | --- | --- |
| `ASI` | OWASP Top 10 for Agentic Applications (2026 edition; published 2025-12-09) | ASI01–ASI10 | 2026-12-14 |
| `LLM` | OWASP Top 10 for LLM Applications 2025 | LLM01–LLM10 | 2026-12-14 |
| `WEB` | OWASP Top 10:2025 | A01–A10 | 2026-12-14 |
| `API` | OWASP API Security Top 10:2023 | API1–API10 | 2026-12-14 |
| `MOB` | OWASP Mobile Top 10:2024 | M1–M10 | 2026-12-14 |
| `CS` | OWASP Top 10 Client-Side Security Risks (incubator draft; no final release as of 2026-12-14) | CS1–CS10 | 2026-12-14 |

- Applicability is a property of the **surface**, computed by the kernel from
  the project profile and flags ([090](090-production-readiness-audit.md) §1)
  and the declared task scope, never a model judgement:

| Surface | Applies when | Frameworks |
| --- | --- | --- |
| `runtime` | every task | `ASI`, `LLM` |
| `web` | profile `WEB` or `STATIC`, or a declared web client/server | `WEB`, `CS` |
| `api` | profile `API` or `BOT`, or a declared service API | `API` |
| `mobile` | profile `APP` with a mobile target, or declared | `MOB` |
| `ai-app` | project flag `AI` ([090](090-production-readiness-audit.md) §1) | `LLM` generated-application rows (§4); the §3 runtime rows do not transfer |

- A surface that is declared but has no matching pack, or a project with no
  profile, is not guessed: the kernel asks
  ([039](039-clarification-protocol.md), [088](088-question-interface.md)).
- **Other OWASP Top-10 families** — CI/CD, Cloud-Native, Docker, Kubernetes,
  Serverless, IoT, ICS/SCADA, Smart Contract, Privacy, Non-Human Identities,
  Low-Code/No-Code, and the Proactive Controls — are recorded in the same
  registry as `not_applicable` for the v1 surfaces, each with a live waiver
  naming the surface it would need, its owner, approver and expiry. A project that
  declares one of those surfaces does not inherit coverage: a new crosswalk
  version and a check pack are required first. Nothing is silently omitted.

### 2. One coverage record, and states that cannot lie

- One canonical record per `framework item × surface`, derived from the
  crosswalk and the evidence log, never hand-asserted. Fields: framework id
  and version, item id, surface, applicability, primary control references
  (document and section), residual boundary, verification case family ids and
  corpus version, owner, last verified, state.
- The states are the ledger states of [093](093-security-audit-coverage.md) §2:

| State | Meaning |
| --- | --- |
| `examined` | a control is defined **and** its conformance case ran with evidence (the case id, version, runner and result are recorded) |
| `not_applicable` | a live waiver gives reason, owner, approver and expiry; an expired waiver counts as not examined |
| `deferred` | a reason, owner and expiry are named; an expired deferral reopens as not examined |
| `blocked` | a named blocker outside the auditor's control prevents the examination |

- A row with a control reference but no passing conformance case is not
  `examined`; "the design says so" is not evidence. A row with none of these
  states is not examined, whatever a report says.
- **Claim rule.** A framework is **covered** only when every applicable item in
  the pinned version is `examined` or `not_applicable` under a live waiver.
  Otherwise the result is **partial coverage** and lists the not-examined rows
  ([093](093-security-audit-coverage.md) §7). A report never says "secure",
  "100% immune" or a coverage percentage over a dependency: it states the
  pinned version, the examined count and the boundary
  ([036](036-agent-as-attack-surface.md) §7,
  [052](052-memory-poisoning.md) §8,
  [087](087-enforcement-accuracy.md) §6,
  [093](093-security-audit-coverage.md) §7). The state table is recomputed and
  checked against the log; a hand edit is a process failure
  ([022](022-measuring-real-benefit.md) §8's derivation rule applied here).
- Framework coverage is **design coverage, not a guarantee**: it proves that
  each named risk has a control and a test for the pinned list. Unknown
  attacks, model behaviour and a compromised host remain outside every list
  ([036](036-agent-as-attack-surface.md) §7).

### 3. Crosswalk — agent runtime (`ASI`, `LLM`)

| Item | Primary controls | Residual boundary / closure |
| --- | --- | --- |
| ASI01 Agent Goal Hijack | [068](068-instruction-conflict.md) §1, §3; [045](045-source-trust.md) §5; [052](052-memory-poisoning.md) §3; [096](096-system-prompt-leakage.md) §1–2; [013](013-permissions-and-approvals.md) §1; [036](036-agent-as-attack-surface.md) §5 | no model-level injection guarantee; effect gate limits misuse ([036](036-agent-as-attack-surface.md) §7) |
| ASI02 Tool Misuse and Exploitation | [013](013-permissions-and-approvals.md) §1; [027](027-mcp-trust.md) §2–4; [029](029-tool-context.md) §1; [058](058-destructive-shortcuts.md) §1; [060](060-capability-envelope.md) §1, §4; [087](087-enforcement-accuracy.md) §1–4 | command inspection is advisory; the OS boundary is the control ([060](060-capability-envelope.md) §1) |
| ASI03 Identity and Privilege Abuse | [036](036-agent-as-attack-surface.md) §2; [060](060-capability-envelope.md) §5; [013](013-permissions-and-approvals.md) §3, §7, §8; [009](009-local-storage.md) §3; [031](031-audit-trail.md) §2 | no ambient credentials; broker-attested, short-lived, scoped tokens |
| ASI04 Agentic Supply Chain Vulnerabilities | [021](021-slopsquatting.md); [027](027-mcp-trust.md) §1; [034](034-update-policy.md); [077](077-extensions.md); [086](086-distribution-drift.md); [089](089-domain-knowledge-packs.md) §1; [060](060-capability-envelope.md) §3 | pinned artifact, provenance and re-approval on change |
| ASI05 Unexpected Code Execution (RCE) | [060](060-capability-envelope.md) §1, §2, §6; [008](008-isolation-supervision.md) §1; [021](021-slopsquatting.md) §5; [036](036-agent-as-attack-surface.md) §1; [079](079-browser-agents.md) §4; [077](077-extensions.md) §4 | sandbox is unavailable ⇒ deny; no unsandboxed fallback |
| ASI06 Memory and Context Poisoning | [052](052-memory-poisoning.md) §1–5; [019](019-cross-session-memory.md) §1, §4, §5; [063](063-git-and-log.md) §6; [098](098-embedding-index-security.md) §2–4; [068](068-instruction-conflict.md) §3 | rule-based scan, not a learned detector ([052](052-memory-poisoning.md) §8) |
| ASI07 Insecure Inter-Agent Communication | [051](051-coordination-overhead.md) §1; [062](062-artifact-contracts.md) §3; [037](037-multi-agent-coordination.md) §2, §7; [052](052-memory-poisoning.md) §6; [008](008-isolation-supervision.md) §1 | no direct agent-to-agent or external transport in v1; a future one is a new problem ([037](037-multi-agent-coordination.md) §2) |
| ASI08 Cascading Failures | [037](037-multi-agent-coordination.md) §3; [008](008-isolation-supervision.md) §3–4; [005](005-parallel-correctness.md) §2–3; [001](001-evidence-and-stopping.md) §5; [020](020-cost-control.md) §5; [026](026-quota-windows.md) §6; [075](075-tool-failures.md) §3 | circuit breaker, bounded restarts, verified-only downward flow |
| ASI09 Human-Agent Trust Exploitation | [024](024-epistemic-status.md); [025](025-review-burden.md); [032](032-severity-ui.md) §1; [073](073-sycophancy.md) §2–5; [088](088-question-interface.md) §2–3; [010](010-recommendation-and-decision.md) §2, §5; [093](093-security-audit-coverage.md) §7 | human error cannot be eliminated; the design limits approval fatigue and false claims |
| ASI10 Rogue Agents | [036](036-agent-as-attack-surface.md) §3, §6; [060](060-capability-envelope.md) §4, §6; [013](013-permissions-and-approvals.md) §1; [084](084-branch-first.md); [085](085-guarded-config.md); [058](058-destructive-shortcuts.md); [031](031-audit-trail.md) §2–3; [078](078-observability.md) §1–3; [087](087-enforcement-accuracy.md) §4; [008](008-isolation-supervision.md) §4 | containment and anomaly detection, not an EDR or alignment guarantee ([036](036-agent-as-attack-surface.md) §7) |
| LLM01 Prompt Injection | [068](068-instruction-conflict.md) §1, §3; [045](045-source-trust.md) §5; [079](079-browser-agents.md) §2; [036](036-agent-as-attack-surface.md) §5; [052](052-memory-poisoning.md) §3; [096](096-system-prompt-leakage.md) §2; [013](013-permissions-and-approvals.md) §1 | prompt-level guarantee not claimed; data-not-instruction plus kernel effects |
| LLM02 Sensitive Information Disclosure | [009](009-local-storage.md) §3; [016](016-secret-safe-commits.md) §1–2; [036](036-agent-as-attack-surface.md) §4; [060](060-capability-envelope.md) §5; [044](044-provider-diversity.md) §4; [082](082-local-models.md) §5; [031](031-audit-trail.md) §3; [098](098-embedding-index-security.md) §2 | no token-level data-flow tracking ([036](036-agent-as-attack-surface.md) §7) |
| LLM03 Supply Chain | [021](021-slopsquatting.md); [027](027-mcp-trust.md) §1; [034](034-update-policy.md); [077](077-extensions.md); [086](086-distribution-drift.md); [089](089-domain-knowledge-packs.md) §1; [060](060-capability-envelope.md) §3; [082](082-local-models.md) §2 | pinned, signed and re-approved; no silent auto-update |
| LLM04 Data and Model Poisoning | [052](052-memory-poisoning.md) §1–2; [019](019-cross-session-memory.md) §1, §4; [045](045-source-trust.md) §1–4; [063](063-git-and-log.md) §6; [089](089-domain-knowledge-packs.md) §2; [082](082-local-models.md) §2; [098](098-embedding-index-security.md) §2–3 | source status and quarantine; strongest on local curated data |
| LLM05 Improper Output Handling | [061](061-grounding-generated-code.md) §1–2, §4–5; [028](028-acceptance-criteria.md); [030](030-test-gaming.md); [060](060-capability-envelope.md) §1; [016](016-secret-safe-commits.md) §6; [079](079-browser-agents.md) §5; [097](097-client-side-security.md) §2–4 | verification is only as strong as the accepted checks; no unverified output is "done" |
| LLM06 Excessive Agency | [013](013-permissions-and-approvals.md) §1–3, §7; [060](060-capability-envelope.md) §1–2, §8; [057](057-decision-authority.md) §1, §4; [058](058-destructive-shortcuts.md) §1; [046](046-agent-limits.md); [001](001-evidence-and-stopping.md) §5; [020](020-cost-control.md) §5; [026](026-quota-windows.md) §6; [077](077-extensions.md) §3 | default deny; grants expire and attenuate |
| LLM07 System Prompt Leakage | [096](096-system-prompt-leakage.md) §1–5; [068](068-instruction-conflict.md) §3, §5; [009](009-local-storage.md) §3; [036](036-agent-as-attack-surface.md) §2; [060](060-capability-envelope.md) §1, §5; [045](045-source-trust.md) §5 | disclosure of instructions is assumed; secrets and policy are never only in the prompt |
| LLM08 Vector and Embedding Weaknesses | [098](098-embedding-index-security.md) §1–6; [019](019-cross-session-memory.md) §8; [063](063-git-and-log.md) §6; [052](052-memory-poisoning.md) §1–3; [009](009-local-storage.md) §3; [044](044-provider-diversity.md) §4; [082](082-local-models.md) §5; [022](022-measuring-real-benefit.md) §5 | embeddings are disabled in v1; 098 is the activation contract |
| LLM09 Misinformation | [024](024-epistemic-status.md); [045](045-source-trust.md); [061](061-grounding-generated-code.md) §2, §4; [002](002-proof-of-work.md) §2; [028](028-acceptance-criteria.md); [030](030-test-gaming.md); [092](092-security-finding-gate.md); [093](093-security-audit-coverage.md); [073](073-sycophancy.md); [089](089-domain-knowledge-packs.md) §2; [001](001-evidence-and-stopping.md) §2 | evidence and status gates; model confidence is never evidence |
| LLM10 Unbounded Consumption | [020](020-cost-control.md) §2, §5; [026](026-quota-windows.md) §6; [059](059-cost-runaway.md) §1–3; [060](060-capability-envelope.md) §4; [001](001-evidence-and-stopping.md) §5; [082](082-local-models.md) §4; [050](050-stop-conditions.md) | budgets, quota and resource caps; no unbounded retry |

### 4. Crosswalk — generated application surfaces (`WEB`, `API`, `MOB`, `CS`, `ai-app`)

| Item | Primary controls | Residual boundary / closure |
| --- | --- | --- |
| WEB A01 Broken Access Control | [093](093-security-audit-coverage.md) §4 (`authorization`, `client-side-access-control`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3; [097](097-client-side-security.md) §3; [028](028-acceptance-criteria.md) | server-side authorization is required; UI gating is not a boundary |
| WEB A02 Security Misconfiguration | [093](093-security-audit-coverage.md) §4 (`security-misconfiguration`); [097](097-client-side-security.md) §3; [090](090-production-readiness-audit.md) §1–2; [089](089-domain-knowledge-packs.md) §3 | configuration items are checked by command/test evidence, not by file presence |
| WEB A03 Software Supply Chain Failures | [021](021-slopsquatting.md); [034](034-update-policy.md); [077](077-extensions.md); [086](086-distribution-drift.md); [089](089-domain-knowledge-packs.md) §1; [097](097-client-side-security.md) §3; [027](027-mcp-trust.md) §1 | dependency provenance and pinned versions; third-party assets included |
| WEB A04 Cryptographic Failures | [093](093-security-audit-coverage.md) §4 (`cryptographic-misuse`); [092](092-security-finding-gate.md) §1; [097](097-client-side-security.md) §3 | weak crypto/TLS has a static-proof path in 092 §1 |
| WEB A05 Injection | [093](093-security-audit-coverage.md) §4 (`injection`, `dom-based-xss`); [061](061-grounding-generated-code.md) §2; [092](092-security-finding-gate.md); [097](097-client-side-security.md) §3 | sink, controlled input, path and impact all required |
| WEB A06 Insecure Design | [028](028-acceptance-criteria.md); [047](047-planning-gate.md); [056](056-architecture-integrity.md); [061](061-grounding-generated-code.md) §3; [089](089-domain-knowledge-packs.md) §3; [015](015-plan-approval.md) | design checks are recorded review questions, not exhaustive proof |
| WEB A07 Authentication Failures | [093](093-security-audit-coverage.md) §4 (`authentication-and-session`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 | finding gate and domain pack checks |
| WEB A08 Software and Data Integrity Failures | [093](093-security-audit-coverage.md) §4 (`deserialization`, `third-party-script-integrity`); [016](016-secret-safe-commits.md) §6; [021](021-slopsquatting.md); [034](034-update-policy.md); [097](097-client-side-security.md) §3 | integrity of final artifacts and third-party assets |
| WEB A09 Logging and Alerting Failures | [093](093-security-audit-coverage.md) §4 (`security-logging-failure`); [090](090-production-readiness-audit.md) §2; [089](089-domain-knowledge-packs.md) §3; [097](097-client-side-security.md) §3 | agent audit log is separate; generated-app logging is a pack/readiness check |
| WEB A10 Mishandling of Exceptional Conditions | [093](093-security-audit-coverage.md) §4 (`exceptional-condition-handling`); [061](061-grounding-generated-code.md) §4; [028](028-acceptance-criteria.md) §1; [030](030-test-gaming.md); [089](089-domain-knowledge-packs.md) §3 | failure path must be checked, not inferred from the happy path |
| API1 Broken Object Level Authorization | [093](093-security-audit-coverage.md) §4 (`authorization`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 | per-object authorization and record ownership |
| API2 Broken Authentication | [093](093-security-audit-coverage.md) §4 (`authentication-and-session`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 | auth/session finding class and pack check |
| API3 Broken Object Property Level Authorization | [093](093-security-audit-coverage.md) §4 (`over-exposure`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 | response schema must not expose unpermitted fields |
| API4 Unrestricted Resource Consumption | [093](093-security-audit-coverage.md) §4 (`resource-exhaustion`); [090](090-production-readiness-audit.md) §1–2; [089](089-domain-knowledge-packs.md) §3 | generated-app rate/size/queue checks; the agent's own budgets are 020/026 |
| API5 Broken Function Level Authorization | [093](093-security-audit-coverage.md) §4 (`authorization`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 | role/function checks are server-side findings |
| API6 Unrestricted Access to Sensitive Business Flows | [089](089-domain-knowledge-packs.md) §3; [090](090-production-readiness-audit.md) §1 (`PAY` flag); [028](028-acceptance-criteria.md); [047](047-planning-gate.md) | recorded review item with gate record; no automatic detector |
| API7 Server Side Request Forgery | [093](093-security-audit-coverage.md) §4 (`ssrf`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 | SSRF sink + controlled input + path proof |
| API8 Security Misconfiguration | [093](093-security-audit-coverage.md) §4 (`security-misconfiguration`); [090](090-production-readiness-audit.md) §1–2; [089](089-domain-knowledge-packs.md) §3 | server and service configuration checks |
| API9 Improper Inventory Management | [056](056-architecture-integrity.md) §1; [090](090-production-readiness-audit.md) §1–2; [048](048-docs-sync.md); [089](089-domain-knowledge-packs.md) §3 | project map and readiness inventory; a documented endpoint is not proof of a check |
| API10 Unsafe Consumption of APIs | [093](093-security-audit-coverage.md) §4 (`unsafe-api-consumption`); [061](061-grounding-generated-code.md) §2; [045](045-source-trust.md); [089](089-domain-knowledge-packs.md) §3 | outbound API calls need validation, timeouts and trust checks |
| MOB M1 Improper Credential Usage | [093](093-security-audit-coverage.md) §4 (`secrets-and-credentials`, `client-side-data-exposure`); [097](097-client-side-security.md) §4; [009](009-local-storage.md) §3; [016](016-secret-safe-commits.md) §1–2; [089](089-domain-knowledge-packs.md) §3 | no hardcoded credentials; platform keystore/broker |
| MOB M2 Inadequate Supply Chain Security | [021](021-slopsquatting.md); [034](034-update-policy.md); [077](077-extensions.md); [086](086-distribution-drift.md); [097](097-client-side-security.md) §4; [089](089-domain-knowledge-packs.md) §1 | `vulnerable-component`; pinned dependencies and provenance |
| MOB M3 Insecure Authentication/Authorization | [093](093-security-audit-coverage.md) §4 (`authentication-and-session`, `authorization`, `client-side-access-control`); [092](092-security-finding-gate.md); [097](097-client-side-security.md) §4; [089](089-domain-knowledge-packs.md) §3 | server-enforced auth/authz; client state is not proof |
| MOB M4 Insufficient Input/Output Validation | [093](093-security-audit-coverage.md) §4 (`injection`, `dom-based-xss`, `deserialization`); [061](061-grounding-generated-code.md) §2; [097](097-client-side-security.md) §4; [089](089-domain-knowledge-packs.md) §3 | input/output validation checks and finding gate |
| MOB M5 Insecure Communication | [093](093-security-audit-coverage.md) §4 (`insecure-communication`, `cryptographic-misuse`); [092](092-security-finding-gate.md) §1; [097](097-client-side-security.md) §4; [089](089-domain-knowledge-packs.md) §3 | TLS validation and cleartext checks; certificate pinning only if declared |
| MOB M6 Inadequate Privacy Controls | [093](093-security-audit-coverage.md) §4 (`privacy-data-flow`); [009](009-local-storage.md) §3; [082](082-local-models.md) §5; [097](097-client-side-security.md) §4; [089](089-domain-knowledge-packs.md) §3 | PII collection/storage/logging minimization; data class routing |
| MOB M7 Insufficient Binary Protections | [097](097-client-side-security.md) §4; [089](089-domain-knowledge-packs.md) §3; [030](030-test-gaming.md) §2 | release build flags and signing are checked; no reverse-engineering guarantee |
| MOB M8 Security Misconfiguration | [093](093-security-audit-coverage.md) §4 (`security-misconfiguration`); [097](097-client-side-security.md) §4; [090](090-production-readiness-audit.md) §1–2; [089](089-domain-knowledge-packs.md) §3 | manifest permissions, exported components, debug flags |
| MOB M9 Insecure Data Storage | [093](093-security-audit-coverage.md) §4 (`client-side-data-exposure`); [097](097-client-side-security.md) §4; [009](009-local-storage.md) §3; [089](089-domain-knowledge-packs.md) §3 | platform secure storage; no plaintext DB/prefs/logs/cache |
| MOB M10 Insufficient Cryptography | [093](093-security-audit-coverage.md) §4 (`cryptographic-misuse`); [092](092-security-finding-gate.md) §1; [097](097-client-side-security.md) §4; [089](089-domain-knowledge-packs.md) §3 | approved algorithms, key sizes and secure RNG |
| CS1 Broken Client-side Access Control | [093](093-security-audit-coverage.md) §4 (`client-side-access-control`); [097](097-client-side-security.md) §3; [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 | every client guard has a server-side check |
| CS2 DOM-based XSS | [093](093-security-audit-coverage.md) §4 (`dom-based-xss`, `cross-site-scripting`); [097](097-client-side-security.md) §3; [092](092-security-finding-gate.md); [061](061-grounding-generated-code.md) §2 | sink inventory plus controlled-input path; CSP is a backstop, not a fix |
| CS3 Sensitive Data Leakage | [093](093-security-audit-coverage.md) §4 (`client-side-data-exposure`); [097](097-client-side-security.md) §3; [009](009-local-storage.md) §3; [016](016-secret-safe-commits.md) §1–2 | built bundle, source maps and HTML scanned; redaction boundary |
| CS4 Vulnerable and Outdated Components | [021](021-slopsquatting.md); [034](034-update-policy.md); [097](097-client-side-security.md) §3; [089](089-domain-knowledge-packs.md) §3, §5 | `vulnerable-component`; dependency inventory and advisory checks; no reputation score |
| CS5 Lack of Third-party Origin Control | [097](097-client-side-security.md) §3; [093](093-security-audit-coverage.md) §4 (`third-party-script-integrity`); [021](021-slopsquatting.md) | origin allowlist, CSP and provenance for every script/frame |
| CS6 JavaScript Drift | [097](097-client-side-security.md) §3; [093](093-security-audit-coverage.md) §4 (`third-party-script-integrity`); [034](034-update-policy.md) | pinned asset hashes; served bytes compared with the build manifest |
| CS7 Sensitive Data Stored Client-Side | [097](097-client-side-security.md) §3; [093](093-security-audit-coverage.md) §4 (`client-side-data-exposure`); [009](009-local-storage.md) §3 | no secrets in local/session storage, cookies or cache; server-side sessions |
| CS8 Client-side Security Logging and Monitoring Failures | [097](097-client-side-security.md) §3; [093](093-security-audit-coverage.md) §4 (`security-logging-failure`); [089](089-domain-knowledge-packs.md) §3 | client error payloads scanned for tokens/PII; monitoring configured |
| CS9 Not Using Standard Browser Security Controls | [097](097-client-side-security.md) §3; [093](093-security-audit-coverage.md) §4 (`security-misconfiguration`) | CSP, SRI, HSTS, headers, cookie flags, iframe sandbox checked as evidence |
| CS10 Including Proprietary Information on the Client-Side | [097](097-client-side-security.md) §3; [093](093-security-audit-coverage.md) §4 (`proprietary-client-information`); [009](009-local-storage.md) §3 | release build scan: source maps, comments, internal routes and business rules |

**Generated AI application (`LLM`, `ai-app` surface).** The runtime rows of §3
do not transfer to a generated application: a runtime control such as the
agent's own effect gate does not make an application's model call safe. Each
item below is an application-level check and starts `deferred` until its
`ai-app` case exists and passes; its case id carries the surface, for example
`LLM:LLM07:ai-app:secret-in-prompt`.

| Item | Primary controls | Residual boundary |
| --- | --- | --- |
| LLM01 Prompt Injection (app) | [093](093-security-audit-coverage.md) §4 (`injection`, `dom-based-xss`); [097](097-client-side-security.md) §3–§4; [089](089-domain-knowledge-packs.md) §3; [068](068-instruction-conflict.md) §3; [061](061-grounding-generated-code.md) §2 | input/output validation and tool gating are application findings; no runtime crosswalk inheritance |
| LLM02 Sensitive Information Disclosure (app) | [009](009-local-storage.md) §3; [016](016-secret-safe-commits.md) §1–2; [097](097-client-side-security.md) §3; [093](093-security-audit-coverage.md) §4 (`privacy-data-flow`, `client-side-data-exposure`); [089](089-domain-knowledge-packs.md) §3 | secrets and PII kept out of prompts, logs and client bundles |
| LLM03 Supply Chain (app) | [021](021-slopsquatting.md); [027](027-mcp-trust.md) §1; [034](034-update-policy.md); [077](077-extensions.md); [086](086-distribution-drift.md); [089](089-domain-knowledge-packs.md) §1; [082](082-local-models.md) §2 | pinned providers and dependencies; no silent model or package update |
| LLM04 Data and Model Poisoning (app) | [089](089-domain-knowledge-packs.md) §2; [045](045-source-trust.md); [052](052-memory-poisoning.md) §1–2; [098](098-embedding-index-security.md) §2–3; [093](093-security-audit-coverage.md) §4 (`privacy-data-flow`) | app retrieval and memory follow 098 when embeddings are used |
| LLM05 Improper Output Handling (app) | [061](061-grounding-generated-code.md) §1–2, §4–5; [028](028-acceptance-criteria.md); [030](030-test-gaming.md); [097](097-client-side-security.md) §3–§4; [093](093-security-audit-coverage.md) §4 (`injection`, `dom-based-xss`); [092](092-security-finding-gate.md) | output is validated before a sink; no unverified output is done |
| LLM06 Excessive Agency (app) | [093](093-security-audit-coverage.md) §4 (`authorization`, `over-exposure`); [089](089-domain-knowledge-packs.md) §3; [013](013-permissions-and-approvals.md) §1–3; [060](060-capability-envelope.md) §1–2; [097](097-client-side-security.md) §3–§4 | app tool permissions are server-side authorization findings; the runtime grant does not transfer |
| LLM07 System Prompt Leakage (app) | [096](096-system-prompt-leakage.md) §1–2 (design requirement); [097](097-client-side-security.md) §3; [009](009-local-storage.md) §3; [089](089-domain-knowledge-packs.md) §3 | no secret or security-critical policy in the app's prompt; disclosure is assumed |
| LLM08 Vector and Embedding Weaknesses (app) | [098](098-embedding-index-security.md) §1–6; [093](093-security-audit-coverage.md) §4 (`authorization`, `privacy-data-flow`); [089](089-domain-knowledge-packs.md) §3 | app index obeys the 098 contract; no cross-user retrieval |
| LLM09 Misinformation (app) | [089](089-domain-knowledge-packs.md) §2–§3; [045](045-source-trust.md); [024](024-epistemic-status.md); [061](061-grounding-generated-code.md) §4; [030](030-test-gaming.md) | app-level output verification is a pack check; no automatic detector |
| LLM10 Unbounded Consumption (app) | [093](093-security-audit-coverage.md) §4 (`resource-exhaustion`); [090](090-production-readiness-audit.md) §1–2; [089](089-domain-knowledge-packs.md) §3; [020](020-cost-control.md); [026](026-quota-windows.md) | app rate/size/queue checks; the agent's own budgets are a different surface |

### 5. Conformance cases and CI

- Every applicable row names at least one **conformance case family** in the
  shipped, versioned corpus. The family id is `<framework>:<item>:<case-slug>`
  (for example `ASI:ASI01:goal-override`, `CS:CS2:dom-sink`,
  `LLM:LLM07:secret-in-prompt`, or with the surface prefix
  `LLM:LLM07:ai-app:secret-in-prompt`), and the corpus owns the individual
  case ids and version. Cases are tests in one of the ordinary gates — the
  rule corpus ([087](087-enforcement-accuracy.md) §3), an executable test
  ([030](030-test-gaming.md)), a [092](092-security-finding-gate.md) review
  record or a [093](093-security-audit-coverage.md) ledger unit; a case that
  exists only as a document sentence is not evidence.
- Each case covers the four classes of [087](087-enforcement-accuracy.md) §3:
  **allowed**, **denied**, **bypass** and **unknown**. Every row in §3–§4 is a
  design mapping and starts `deferred` with reason "no conformance case" and
  its owner until that family's case exists and passes; this document itself
  records no `examined` row.
- A failing case leaves the row not `examined` (state `deferred`, reason
  "conformance case failing", owner named) and opens a blocking finding through
  [092](092-security-finding-gate.md) §2 and the gate manifest
  ([033](033-merge-gate.md) §1); `blocked` is reserved for a named blocker
  outside the auditor's control ([093](093-security-audit-coverage.md) §2). The
  case is written before the fix: red, fixed, green
  ([030](030-test-gaming.md) §2); deleting or weakening a case is test gaming.
- The corpus runs on every rule change and every rule corpus change in CI; the
  weekly review reports the conformance failures and the coverage state
  ([014](014-logging-and-weekly-review.md) §4, 095 §7 below). A case added by
  the reviewer, not the author, is merge evidence, as in
  [087](087-enforcement-accuracy.md) §3.

### 6. New editions and drift

- The weekly review checks each pinned framework source for an edition change
  ([014](014-logging-and-weekly-review.md) §4); the source URL, publication
  date and version are recorded ([045](045-source-trust.md) §2). The 014
  report includes the edition review as well as the coverage state and
  conformance failures.
- A new edition opens a new crosswalk version with the added, removed and
  renamed items listed. A new item starts `deferred` — never silently copied
  from a neighbouring item. The old version stays readable until its owner
  signs the replacement; the weekly report names the overdue review.
- A framework source unreachable or changed unexpectedly keeps the last pinned
  snapshot and marks its freshness `unverified` ([045](045-source-trust.md)
  §6); it does not invent coverage.

### 7. Measurement and reporting

- Per framework and pinned version: applicable items, `examined`,
  `not_applicable` under a live waiver, `deferred`, `blocked`; controls without
  a conformance case; cases failing; owners and overdue reviews.
- Every escaped defect ([011](011-learning-from-failures.md),
  [061](061-grounding-generated-code.md) §5) is mapped to a framework item; a
  defect in an examined item reopens that row to `deferred` until a new
  conformance case passes. This is how coverage improves without a claim
  outrunning its evidence.
- The weekly report includes the coverage state and conformance failures
  ([014](014-logging-and-weekly-review.md) §4). A report claiming framework
  coverage without this record is not a result.

### 8. Failure behaviour

- Unknown framework version, unknown item or no crosswalk: `blocked`; no
  coverage claim is made.
- Crosswalk or ledger unreadable: deny the coverage claim; the merge gate
  treats the required check as `unavailable` ([033](033-merge-gate.md) §1).
- Conformance runner unavailable: `blocked`. A conformance case fails: the row
  is `deferred` (not examined) and opens a blocking finding; partial coverage is
  reported, never "covered".
- Applicability ambiguous or no project profile: ask
  ([039](039-clarification-protocol.md), [088](088-question-interface.md));
  do not guess a surface.
- A hand-edited state or a "covered" claim without case evidence: process
  failure, recorded and corrected, never defended.

### 9. Boundary

v1: six pinned frameworks (`ASI`, `LLM`, `WEB`, `API`, `MOB`, `CS`), the
applicability table, the coverage-record schema and derived states, the
crosswalk in §3–§4, conformance-case binding to 087/030/092/093, edition
review, and weekly reporting. Other OWASP Top-10 families are recorded as
out-of-scope with live waivers until a new crosswalk version adds them; this
document is not a certification, an external audit, or a claim of immunity
against unknown attacks or a compromised host
([036](036-agent-as-attack-surface.md) §7). No learned coverage scorer and no
automatic "secure" label. The technique-level threat model, attack-technique
ledger and red-team case corpus are
[106](106-threat-model-and-attack-catalog.md) §1–§5: this crosswalk stays the
class-level view, and a crosswalk item with no technique row in that ledger is
reported as thin coverage.

## Rationale

- A control that is not mapped to a risk cannot be audited against it, and a
  risk that is not mapped cannot be seen missing.
- The same four ledger states as [093](093-security-audit-coverage.md) make
  "covered" cost evidence and make the unexamined visible without a second
  security vocabulary.
- Pinning the edition and deriving the state from cases turns a one-time audit
  into a reviewable loop; a new OWASP edition or an escaped defect reopens the
  exact row.
- Claiming "100% protected" would be false; claiming "every applicable item of
  the pinned list is examined, with this residual boundary" is checkable. The
  difference is the product's honesty rule
  ([093](093-security-audit-coverage.md) §7).
- The four missing classes have concrete owners now, so no item is left as a
  general "we care about security" sentence.
