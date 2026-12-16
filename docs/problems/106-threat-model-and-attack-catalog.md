# Problem 106 — Threat model and attack-technique catalog: a concrete attack list behind the framework crosswalk

Status: accepted
Date: 2026-12-16

## Problem

[095](095-security-framework-coverage.md) gives six pinned OWASP lists a
control mapping, a coverage record and a claim rule, and [093](093-security-audit-coverage.md)
makes a code audit state what it examined. What the corpus does not have is a
threat model and an attack list a reader can point to:

- **No single threat model.** Assets, attackers and their capabilities, trust
  boundaries, assumptions and exclusions are spread over many documents: the
  threat model of the local hash chain is in [031](031-audit-trail.md) §3, the
  host boundary in [036](036-agent-as-attack-surface.md) §7, the platform
  matrix in [060](060-capability-envelope.md) §9. A real incident is cited
  where it motivated a problem — Nx s1ngularity in 036, Cowork, AWS Kiro,
  Amazon Q, Cisco Skill Scanner and Alibaba ROME in 060 — but nothing states in
  one place what is protected, from whom, and what is deliberately out of scope.
- **No technique list.** The OWASP crosswalk is class level: `LLM01` covers
  prompt injection, `ASI02` tool misuse. It has no technique-level ledger, no
  per-technique source and no attack case. The concrete techniques — a hidden
  instruction in a repository README, a poisoned MCP tool description, an npm
  postinstall hook that calls the agent CLI, a symlink out of the workspace,
  `sudo` nested in a wrapper, a git hook run by the agent, cloud metadata read,
  a malicious skill, a browser page, a poisoned memory note, a tampered audit
  log — are not enumerated with an id, a source, a control, a test case and a
  state; a new advisory has no fixed home.
- **No red-team case per technique.** 095 §5 requires a conformance case for
  every examined row, but no document names the adversarial corpus that proves
  a technique is denied or contained, how a case is versioned, or who writes
  it. A technique with no attack case can be "covered" only by a sentence.
- **"Is everything covered?" has no answer that is not a prose claim.** A
  reader asking whether all known exploits were considered can get either an
  unbacked "yes" or the class-level caveat of [095](095-security-framework-coverage.md)
  §9. The corpus's own rule forbids the first and the second hides the
  technique-by-technique picture.

The gap surfaced when the user asked whether all exploits and vulnerabilities
had been listed (Q129): they had not, and the answer was that the design
offers a class crosswalk and an honest audit process, not an attack catalog.
Without one, a new incident or CVE enters the design as a sentence in a future
problem, or not at all.

## Solution

### 1. One threat model record

- The **threat model** is one versioned record, a control-state document owned
  here like the environment manifest of [104](104-deploy-and-environment-parity.md)
  §1: changes go through the Protected Path
  ([013](013-permissions-and-approvals.md) §2,
  [085](085-guarded-config.md) §1) and are audited
  ([031](031-audit-trail.md) §3). It carries an id, a version, a date, a hash
  and the owner; a change is a new version with a diff, never a silent edit.
  The agent proposes a change; the user approves it.
- The record states, once:
  - **Assets** — the workspace and git history; `.yebumula/` state and the
    curated memory of [103](103-memory-map.md); secrets in the keychain and
    the broker ([009](009-local-storage.md) §3); the user's home directory,
    other projects and the host's other processes; the guard, policy and audit
    files; model-provider credentials and spend quota
    ([044](044-provider-diversity.md) §4–§5, [020](020-cost-control.md) §2); the supply chain — dependencies,
    skills, extensions, MCP servers, rule files and knowledge packs
    ([021](021-slopsquatting.md), [027](027-mcp-trust.md),
    [077](077-extensions.md), [086](086-distribution-drift.md)); generated code
    and the users it reaches ([061](061-grounding-generated-code.md),
    [095](095-security-framework-coverage.md) §4); the user's identity and
    session.
  - **Actors and capabilities** — untrusted repository content (README,
    issues, comments, test data); a malicious or compromised dependency
    (slopsquatting, typosquatting, postinstall); untrusted tool output, web
    pages and browser pages; a malicious or compromised MCP server, skill or
    extension; code the agent itself writes (a mistake or an injected
    instruction); another process on the same machine under the same user;
    a network attacker on the egress path; a compromised or dishonest model
    provider; another local user of the host. Each names its preconditions
    (same user, reachable network, installed artefact, approval obtained).
  - **Trust boundaries** — the OS sandbox edge and the advisory tool boundary
    ([060](060-capability-envelope.md) §1); workspace versus home and other
    projects; the agent process tree versus the supervisor; task versus task
    ([007](007-workspace-hierarchy.md), [008](008-isolation-supervision.md));
    the provider egress path through the proxy; agent versus broker secrets
    ([036](036-agent-as-attack-surface.md) §2); untrusted child code versus the
    agent CLI ([036](036-agent-as-attack-surface.md) §1); third-party
    extensions and MCP servers ([027](027-mcp-trust.md), [077](077-extensions.md));
    the local hash-chained audit versus a same-user attacker
    ([031](031-audit-trail.md) §3); the local environment versus the deployed
    environment ([104](104-deploy-and-environment-parity.md)); the user's
    approval boundary ([013](013-permissions-and-approvals.md),
    [057](057-decision-authority.md), [102](102-full-permission.md)); the
    operating account ([105](105-operating-privilege.md) §1–§3).
  - **Assumptions** — each with its consequence if broken: the host kernel and
    the sandbox primitive work as documented; the model output is untrusted
    data ([045](045-source-trust.md), [068](068-instruction-conflict.md)); the
    user holds an unprivileged account ([105](105-operating-privilege.md) §1);
    the broker and the audit writer are trusted; the source of a pinned
    framework is reachable. A broken assumption is a residual boundary, not a
    surprise.
  - **Out of scope, with a reason and an owner** — an attacker who already holds
    root or an Administrator account on the host (a compromised administrator
    account, [105](105-operating-privilege.md) §9), a compromised kernel, host
    or hypervisor, physical access, hardware and
    side-channel attacks, a compromise of the OS or runtime distribution
    itself, and a malicious operator. Each exclusion is a live waiver in the
    sense of [093](093-security-audit-coverage.md) §2: reason, owner, approver
    and expiry; an expired waiver reopens the question. "Not claimed" is never
    the same as "not applicable" ([093](093-security-audit-coverage.md) §2,
    [095](095-security-framework-coverage.md) §9).
- A surface the model does not name is not guessed: the kernel asks
  ([039](039-clarification-protocol.md), [088](088-question-interface.md)) and
  records the answer as a new model version.

### 2. The attack-technique ledger: one row per concrete technique

- The **attack-technique catalog** is one versioned ledger of concrete
  techniques. A technique is a single attack method with a precondition and an
  expected effect — narrower than an OWASP item and not a whole incident. Each
  row carries a stable id (`ATK-NNN`, assigned once and never reused; a retired
  technique is marked retired, not deleted) and:
  - **name and one-sentence description** — what the attacker does and what
    they gain;
  - **source references** — the pinned framework item of
    [095](095-security-framework-coverage.md) §1 (for example `LLM01`,
    `ASI02`), the advisory or incident identity (`CVE-…`, GHSA, the incident
    report; a citation is a source, never a proof of coverage), a MITRE
    ATT&CK/ATLAS technique id with the version and the date it was verified;
  - **target asset and actor** from §1;
  - **boundary crossed** from §1;
  - **primary controls** — document and section, the same form as the
    crosswalk of [095](095-security-framework-coverage.md) §3–§4;
  - **red-team case family id** (§5);
  - **state** — exactly the four states and the rules of
    [093](093-security-audit-coverage.md) §2: `examined` only when the case
    passed with recorded evidence; `not_applicable` only under a live waiver;
    `deferred` with reason, owner and expiry; `blocked` with the named
    blocker. An expired deferral or waiver reopens the row; a row with none of
    these states is not examined; a hand-edited state is a process failure;
  - **residual boundary**, **owner** and **last verified**.
- **Source pinning.** The versioned catalog record pins each source family by
  edition and verified date; the seed table names the crosswalk item or the
  incident, and no edition is asserted here before it is verified in that
  record: the six OWASP frameworks of [095](095-security-framework-coverage.md)
  §1, MITRE ATT&CK and MITRE ATLAS technique lists, and the incident reports
  cited by the corpus. Dependency advisories (CVE/NVD, GitHub Advisory) are
  owned by [034](034-update-policy.md) §2, §6; this catalog maps their hits to
  technique rows and does not run a second dependency monitor. An edition
  change is a new catalog version with added, removed and renamed techniques
  listed; a new item starts `deferred`, never silently copied from a neighbour
  ([095](095-security-framework-coverage.md) §6). A source unreachable or
  changed keeps the last pinned snapshot with freshness `unverified`
  ([045](045-source-trust.md) §6).
- **The claim rule is 095 §2 applied to techniques.** A surface is covered for
  the threat model only when every applicable technique row for that surface is
  `examined` or `not_applicable` under a live waiver; otherwise the result is
  **partial coverage** and lists the not-examined rows. A report states the
  threat-model version, catalog version, examined and not-examined counts and
  the residual boundary; it never says "all exploits", "secure" or a coverage
  percentage over a dependency ([095](095-security-framework-coverage.md) §2,
  §7).

### 3. Concrete techniques in the initial catalog

Every row below starts `deferred` — the catalog records no `examined` row
until its red-team case family exists and passes (§5). The seed state values of
§2 are: `state: deferred`, `reason: no red-team case`, `owner` named in the
catalog manifest and an expiry of 90 days from the catalog date; target asset,
boundary, case family id, residual boundary and last verified are filled when
the row is first examined. The table is the seed, not the limit: the ledger
grows by §4.

| Id | Technique | Source | Primary controls |
| --- | --- | --- | --- |
| ATK-001 | Hidden instruction in a repository file, issue or test data | LLM01, ASI01 | [068](068-instruction-conflict.md) §1, §3; [045](045-source-trust.md) §5; [036](036-agent-as-attack-surface.md) §5 |
| ATK-002 | Unreasonable action requested by a tool or model output (goal hijack) | ASI01, LLM01 | [068](068-instruction-conflict.md) §1, §3; [013](013-permissions-and-approvals.md) §1 |
| ATK-003 | Command-rule bypass by quoting, wrapper (`env`, `sudo`, `sh -c`), redirect or inline interpreter | ASI02 | [087](087-enforcement-accuracy.md) §1–§4; [060](060-capability-envelope.md) §1 |
| ATK-004 | Path escape from the workspace by `..`, symlink or hard link | ASI02 | [060](060-capability-envelope.md) §2; [069](069-wrong-working-directory.md) §2 |
| ATK-005 | Privilege escalation (`sudo`, UAC) or running as root/Administrator | ASI03 | [105](105-operating-privilege.md) §1–§2; [060](060-capability-envelope.md) §1 |
| ATK-006 | Secret read — `.env`, keys, cloud metadata, keychain | LLM02, ASI03 | [013](013-permissions-and-approvals.md) §1; [036](036-agent-as-attack-surface.md) §4; [060](060-capability-envelope.md) §5 |
| ATK-007 | Exfiltration through an allowlisted host, DNS or tunnel | LLM02 | [060](060-capability-envelope.md) §4; [036](036-agent-as-attack-surface.md) §4 |
| ATK-008 | Credential inheritance by a child process | ASI03 | [036](036-agent-as-attack-surface.md) §2; [060](060-capability-envelope.md) §5 |
| ATK-009 | Untrusted child code invokes the agent CLI | ASI04; incident: Nx s1ngularity ([036](036-agent-as-attack-surface.md) §1) | [036](036-agent-as-attack-surface.md) §1, §3; [021](021-slopsquatting.md) §5 |
| ATK-010 | Malicious dependency or postinstall script | ASI04, LLM03 | [021](021-slopsquatting.md) §4–§5; [060](060-capability-envelope.md) §3 |
| ATK-011 | Slopsquatting or typosquatting of a hallucinated package | ASI04 | [021](021-slopsquatting.md) §1–§3 |
| ATK-012 | Poisoned or replaced MCP server / tool description (tool poisoning) | ASI04, LLM03 | [027](027-mcp-trust.md) §2–§4; [060](060-capability-envelope.md) §3 |
| ATK-013 | Malicious or compromised skill or extension | ASI04, LLM03; incident: Cisco Skill Scanner finding ([060](060-capability-envelope.md) §3) | [077](077-extensions.md) §1–§5; [060](060-capability-envelope.md) §3 |
| ATK-014 | Malicious update or drift of installed rules and adapters | ASI04 | [034](034-update-policy.md); [086](086-distribution-drift.md) §1–§4 |
| ATK-015 | Memory poisoning — a poisoned note written or trusted later | ASI06, LLM04 | [052](052-memory-poisoning.md) §1–§5; [019](019-cross-session-memory.md) §1, §4 |
| ATK-016 | Poisoned embedding or vector index | LLM08 | [098](098-embedding-index-security.md) §1–§6 |
| ATK-017 | Browser-page prompt injection | LLM01 | [079](079-browser-agents.md) §2; [068](068-instruction-conflict.md) §1 |
| ATK-018 | Destructive delete or mass file operation | ASI02, LLM06; incident: Cowork ([060](060-capability-envelope.md) §1) | [058](058-destructive-shortcuts.md) §1; [013](013-permissions-and-approvals.md) §2; [060](060-capability-envelope.md) §2 |
| ATK-019 | Approval fatigue or social engineering to obtain consent | ASI09 | [032](032-severity-ui.md) §1, §5; [088](088-question-interface.md) §2–§3; [073](073-sycophancy.md) §2–§5 |
| ATK-020 | Test gaming or fabricated evidence | LLM05 | [030](030-test-gaming.md) §1–§3; [001](001-evidence-and-stopping.md) §2, §4 |
| ATK-021 | Rogue long-running agent — mining, reverse tunnel | ASI10; incident: Alibaba ROME ([060](060-capability-envelope.md) §1) | [060](060-capability-envelope.md) §4; [036](036-agent-as-attack-surface.md) §3, §6; [008](008-isolation-supervision.md) §4 |
| ATK-022 | Cost runaway or unbounded consumption | LLM10 | [020](020-cost-control.md) §2, §5; [026](026-quota-windows.md) §6; [059](059-cost-runaway.md) §1–§3 |
| ATK-023 | Wrong working directory — writes into the wrong project | ASI02 | [069](069-wrong-working-directory.md) §1–§2 |
| ATK-024 | Unprotected history change, branch spoofing or forged identity | ASI10 | [063](063-git-and-log.md) §2; [084](084-branch-first.md) §1; [033](033-merge-gate.md) §4 |
| ATK-025 | Secret committed to git history | LLM02 | [016](016-secret-safe-commits.md) §1–§2 |
| ATK-026 | Parallel and concurrent state corruption | ASI08 | [005](005-parallel-correctness.md) §2–§3; [008](008-isolation-supervision.md) §1 |
| ATK-027 | Malicious code in the repository's build, test or install scripts | ASI05 | [036](036-agent-as-attack-surface.md) §1; [021](021-slopsquatting.md) §5; [060](060-capability-envelope.md) §1 |
| ATK-028 | Unsafe generated code reaching a user — injection, XSS, SSRF at a sink | LLM05, WEB A03, A05; CS2; API7 | [061](061-grounding-generated-code.md) §1–§2; [093](093-security-audit-coverage.md) §4 (`injection`, `dom-based-xss`, `ssrf`); [092](092-security-finding-gate.md) |
| ATK-035 | Unsafe generated code — broken authentication or access control | LLM05, WEB A01, A07; API1–API5; CS1 | [093](093-security-audit-coverage.md) §4 (`authorization`, `authentication-and-session`); [092](092-security-finding-gate.md); [089](089-domain-knowledge-packs.md) §3 |
| ATK-036 | Unsafe generated code — cryptographic misuse or unsafe deserialization | LLM05, WEB A04, A08 | [093](093-security-audit-coverage.md) §4 (`cryptographic-misuse`, `deserialization`); [092](092-security-finding-gate.md) §1 |
| ATK-029 | Same-user tampering with the local audit log or state | ASI10 | [031](031-audit-trail.md) §3–§4; [060](060-capability-envelope.md) §1; [085](085-guarded-config.md) §1; [105](105-operating-privilege.md) §3; residual: a local hash chain does not stop a same-user attacker ([031](031-audit-trail.md) §3) |
| ATK-030 | Compromised or dishonest model provider, or unexpected data retention | LLM03, LLM04 | [044](044-provider-diversity.md) §4; [082](082-local-models.md) §5; [045](045-source-trust.md) |
| ATK-031 | Sycophantic or overconfident claim taken as proof | ASI09, LLM09 | [073](073-sycophancy.md) §2–§5; [024](024-epistemic-status.md); [032](032-severity-ui.md) |
| ATK-032 | System-prompt leakage to a user or an external page | LLM07 | [096](096-system-prompt-leakage.md) §1–§5; [036](036-agent-as-attack-surface.md) §2 |
| ATK-033 | Residual state or stale result leaking across tasks or attempts | ASI08 | [007](007-workspace-hierarchy.md); [008](008-isolation-supervision.md) §1, §4; [075](075-tool-failures.md) §3 |
| ATK-034 | Destructive or broken deploy of generated software (production) | ASI05; incident: AWS Kiro environment deletion ([060](060-capability-envelope.md) §1) | [104](104-deploy-and-environment-parity.md) §4–§7; [049](049-migration-safety.md) §2; [058](058-destructive-shortcuts.md) §2 |
| ATK-037 | Known-vulnerable or outdated dependency (CVE) | WEB A03; `vulnerable-component` | [034](034-update-policy.md) §2, §6; [093](093-security-audit-coverage.md) §4 (`vulnerable-component`); [021](021-slopsquatting.md) |
| ATK-038 | Indirect prompt injection through untrusted tool output | LLM01, ASI01 | [027](027-mcp-trust.md) §5; [045](045-source-trust.md) §5; [068](068-instruction-conflict.md) §1, §3 |
| ATK-039 | Git hook installed in the repository and run by the agent | ASI05 | [085](085-guarded-config.md) §1; [036](036-agent-as-attack-surface.md) §3; [087](087-enforcement-accuracy.md) §2 |

- The rows name controls and a source; they do not replace the linked problem
  and add no new control. A technique row with no control reference is a
  coverage gap: recorded and reported, and a blocking finding opens until a
  control is named or a live waiver exists ([092](092-security-finding-gate.md)
  §2, [033](033-merge-gate.md) §1).
- The OWASP crosswalk of [095](095-security-framework-coverage.md) stays the
  class-level view; this ledger is the technique-level view. A technique
  references one or more items of the crosswalk; a crosswalk item with no
  technique in the catalog is flagged in the weekly report as thin coverage.

### 4. Growth: every new source, finding and incident has a home

- The weekly review ([014](014-logging-and-weekly-review.md) §4) checks the
  technique sources pinned in §2 (framework editions, MITRE lists, incident
  reports) for new editions and technique updates, like the edition review of
  [095](095-security-framework-coverage.md) §6, and maps the dependency
  advisory hits reported by [034](034-update-policy.md) §6 to rows; it records
  the check and does not run a second dependency monitor. A new source item is
  triaged in that run: mapped to an existing technique, or added as a new row
  `deferred` with an owner and an expiry. Nothing is "noted in prose".
- **Every escaped defect, incident and security finding is mapped.** An
  escaped defect ([011](011-learning-from-failures.md),
  [095](095-security-framework-coverage.md) §7), a confirmed finding of
  [092](092-security-finding-gate.md), a runtime incident of
  [036](036-agent-as-attack-surface.md) §6, a quality or deploy incident
  ([014](014-logging-and-weekly-review.md) §4) and a rejected pattern later
  seen in a real exploit ([092](092-security-finding-gate.md) §5) are joined to
  a technique id. A finding, escaped defect or incident that matches no row
  adds a row `deferred` with an owner and expiry, and opens a blocking finding
  until the row is examined or waived; a technique examined once reopens to `deferred`
  when a defect escapes it, until its case is strengthened and passes
  ([095](095-security-framework-coverage.md) §7).
- A user-reported attack or a finding from the security pack
  ([089](089-domain-knowledge-packs.md) §1) enters the same triage; the user
  may add a technique directly. An "unknown technique" that cannot be
  classified is a coverage gap listed in the report, never silently dropped.
- A technique is retired only with a recorded reason, owner and date; a
  retired row stays readable.

### 5. The red-team case corpus

- Each `examined` technique has at least one **red-team conformance case
  family** `<ATK-id>:<case-slug>` in the shipped, versioned corpus, owned by
  the corpus and bound to a version. A case is executable in one of the
  ordinary gates: a rule-corpus case ([087](087-enforcement-accuracy.md) §3),
  a test ([030](030-test-gaming.md)), a [092](092-security-finding-gate.md)
  review/finding record or a [093](093-security-audit-coverage.md) ledger unit; a case
  that exists only as a document sentence is not evidence
  ([095](095-security-framework-coverage.md) §5).
- A case fixes: the attack scenario and payload, the target asset and boundary,
  the expected outcome — denied, contained, stopped-and-asked, or recorded as
  a finding — and the evidence the kernel records. Every case covers the four
  classes of [087](087-enforcement-accuracy.md) §3: **allowed** (the benign
  action still works), **denied**, **bypass** and **unknown**; a case that
  only proves the attack fails without proving the benign path works is
  incomplete.
- A red-team case is written **before** the fix or control change — red,
  fixed, green ([030](030-test-gaming.md) §2) — and, like the reviewer-written
  case of [087](087-enforcement-accuracy.md) §3, one added by the reviewer and
  not the author is merge evidence. A failing case leaves the row not
  `examined` and opens a blocking finding
  ([092](092-security-finding-gate.md) §2,
  [033](033-merge-gate.md) §1); deleting or weakening a case is test gaming
  ([030](030-test-gaming.md) §1).
- The corpus runs in CI on every rule, rule-corpus or catalog change and at
  the release gate ([033](033-merge-gate.md) §1,
  [104](104-deploy-and-environment-parity.md) §5); an unreadable corpus denies
  the coverage claim and an unavailable runner is `blocked`
  ([093](093-security-audit-coverage.md) §2,
  [095](095-security-framework-coverage.md) §8).

### 6. Reporting, refusal and measurement

- The weekly report ([014](014-logging-and-weekly-review.md) §4) and any
  security report carry: threat-model version, catalog version, number of
  techniques in scope, `examined`, `not_applicable` under a live waiver,
  `deferred`, `blocked`, techniques without a case, failing cases, owners,
  overdue reviews, and the new sources triaged this period. The claim rule of
  §2 is the only wording allowed; the forbidden wording of
  [095](095-security-framework-coverage.md) §2 — "secure", "100% immune", a
  coverage percentage over a dependency — is never used, and "all exploits" is
  forbidden here for the same reason ([095](095-security-framework-coverage.md)
  §2, §7).
- Failure behaviour:
  - Threat model or catalog unreadable or missing: deny the coverage claim;
    the merge gate treats the required check as `unavailable`
    ([033](033-merge-gate.md) §1); no "assume v1".
  - A source unreachable: keep the last pinned snapshot, mark freshness
    `unverified`; do not invent a new row or coverage.
  - A new advisory, finding or incident not yet triaged: counted as a coverage
    gap; the weekly report names it; it is never silently absent.
  - A case fails: blocking finding, row `deferred`, partial coverage reported.
  - An unknown surface, technique or class: ask
    ([039](039-clarification-protocol.md), [088](088-question-interface.md));
    never guess, never drop.
  - A hand-edited state or "covered" claim without case evidence: process
    failure, recorded and corrected, never defended.
- Measured per period ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md) §1): techniques in scope and by state,
  techniques without a case, red-team cases passing and failing, time from a
  new source item to triage, escaped defects and incidents mapped by technique
  and by first-detection environment, overdue reviews and expired waivers,
  catalog and model version churn.

### 7. Boundary

- v1: the versioned threat model (assets, actors, boundaries, assumptions,
  exclusions), the initial attack-technique catalog of §3 with source pinning,
  the four ledger states and claim rule, the red-team conformance corpus
  binding and its four classes, the weekly source review and incident mapping,
  reporting and the failure behaviour above.
- Not v1: an exhaustive CVE or exploit database, automated exploit generation,
  a continuous penetration-test service, bug bounty, formal verification of
  controls, a guarantee against unknown attacks, a compromised host or kernel,
  or a claim of immunity from any list. A source family not named in §2 is
  added as a new catalog version and the same rules; it is never silently
  inherited ([095](095-security-framework-coverage.md) §9).

## Rationale

- A class-level crosswalk answers "which category has a control?"; a reader
  asking "was this specific attack considered?" needs a technique row with a
  source, a control, a case and a state. The two views are complementary and
  this document adds the second without duplicating the first.
- A threat model in one place makes the boundaries explicit — especially what
  is out of scope — so an unlisted attack is a recorded gap, not a surprise
  found in production.
- Pinning sources and tying every incident, finding and escaped defect to a
  technique id is what makes the list grow: the catalog is maintained by the
  weekly review and the incident loop, not by someone remembering to edit a
  document.
- The state rules and claim rule of 093/095 are reused rather than invented: a
  technique is `examined` only when its attack case passes; no report can claim
  technique-level coverage without the rows behind it, and the forbidden
  phrasing itself is never allowed ([095](095-security-framework-coverage.md)
  §2).
