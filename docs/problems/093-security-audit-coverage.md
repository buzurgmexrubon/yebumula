# Problem 093 — A clean security audit states what it did not examine

Status: accepted
Date: 2026-12-12
Amended: 2026-12-14 — classset v2 adds the client-side and application classes of [097](097-client-side-security.md) §3–§4; framework coverage claims follow [095](095-security-framework-coverage.md) (§2, §4, §7)
Amended: 2026-12-16 — confirmed findings, escaped defects and incidents map to an attack-technique id in [106](106-threat-model-and-attack-catalog.md) §4; the ledger states and claim rule are shared (§2, §7)

## Problem

[092](092-security-finding-gate.md) makes one finding honest: five parts, three
verdicts, severity capped by demonstrated impact. It does not define the audit
around the gate, and two failures slip past it.

The first is **a clean report that examined nothing**. The model greps for the
patterns it knows, finds none, and reports "no vulnerabilities". The report
never says which entry points, trust boundaries or bug classes it did not look
at, so "clean" is indistinguishable from "not examined" — absence of evidence
becomes evidence of absence. The reverse also happens: an audit stops at the
first confirmed finding and never looks for the same defect elsewhere.

The second is **a report that cannot be checked**. Findings live in free prose,
carry no stable identity, and are not validated against the gate of
[092](092-security-finding-gate.md) §1–§2. The same issue returns under a new
line number, or disappears silently; a malformed record passes as a finding.
Nothing joins two audits of the same code, so nobody can tell whether the audit
improved.

A diff audit adds a third failure: attributing a pre-existing flaw to the
current change, or clearing the change because the flaw predates it, without
checking provenance. The change's blast radius — the callers and entry points
that can now reach a sink — is asserted, not shown.

What is missing is the audit around the gate: modes that fix the scope, a
coverage ledger that makes the scope visible, a validated findings record, a
stable fingerprint, and a provenance rule for a diff audit.

## Solution

### 1. Modes fix the scope, and the kernel holds the scope

- **guidance** (default): advice on the question asked. It makes no coverage
  claim and never uses the word "clean"; there is no ledger.
- **full audit**: only when the request or the approved plan names a full
  audit; every unit in the declared scope ([046](046-agent-limits.md) §4,
  [056](056-architecture-integrity.md) §1 map) is classified.
- **diff audit**: the change's blast radius — touched entry points, the trust
  boundaries they cross, and the classes they can reach; pre-existing code only
  where the change makes it reachable or worse.
- The request→mode trigger is mechanical: the kernel maps the request and the
  plan to one mode before the audit starts, records the requested mode and the
  declared scope in the audit log ([031](031-audit-trail.md) §3), and rejects a
  report whose mode or scope is lower than requested, whose ledger omits a
  declared unit, or whose ledger names a unit outside the scope. The agent
  cannot upgrade a request to a full audit on its own, and cannot downgrade a
  requested mode; a changed mode is a new approval, not a quiet adjustment
  ([015](015-plan-approval.md) §3, [013](013-permissions-and-approvals.md) §3).

### 2. The coverage ledger

- The unit is **surface × boundary × class**. The **surface** is an entry point
  declared in the project map ([056](056-architecture-integrity.md) §1: modules
  and their edges; route, CLI command, job, bot callback or upload); where the
  map has no entry-point list, the audit extracts the declared surfaces and
  records the extraction before classifying. The **boundary** is the trust
  boundary the surface crosses, taken from the same map's SOT modules for auth
  and validation ([046](046-agent-limits.md) §4). The **class** comes from the
  closed class vocabulary of §4 (classset v2), not from a scanner's rule list;
  the security pack ([089](089-domain-knowledge-packs.md) §1) uses that list.
  A small change has a small ledger. No project map yet: the audit builds one
  first and says so.
- Each unit has a stable id, `<surface>:<boundary>:<class>`, and one state:
  **examined** with its evidence; **not_applicable** under
  a waiver — reason, owner, approver and expiry, and an expired waiver counts
  as not examined; **deferred** with the reason, owner and expiry, and an
  expired deferral reopens as not examined; **blocked** with the **blocker**
  named — a condition outside the auditor's control (missing access,
  environment or credentials) that prevents examining the unit. The states
  adapt [090](090-production-readiness-audit.md) §2: its `found` is examined,
  its `unknown` is blocked, its `N/A` is not_applicable; 090 reopens an expired
  waiver by running the check, here it counts as not examined until re-run. A
  unit with none of these states is not examined, whatever the report says.
- **Ledger entry schema and clean-unit evidence.** A ledger entry is not a
  finding record: a clean `examined` unit attaches typed evidence directly to
  the ledger entry (the §3 types: `location`, `command`, `test`, `repro`) and
  does not emit a REJECTED finding record. The minimum evidence for `examined`
  is at least a `location` citing the inspected entry point and boundary
  enforcement code, or a command/test output that proves the boundary holds;
  "grepped for a pattern and found none" is not `examined`.
- The ledger is written before findings are reported, and its scope is shown
  when the audit starts; a unit added later names what revealed it. The ledger
  is the audit's claim, and [092](092-security-finding-gate.md) §5's report is
  its result.
- **A clean run lists both the examined and the not-examined units.** The
  not-examined list is part of the result, not an appendix (§7 defines when the
  word "clean" is allowed). A clean claim without a ledger is not a result.

### 3. One report record, validated before it is reported

- Every **report record** carries the fields common to all verdicts: **id**
  (this §4), title, **fingerprint** (this §4), **verdict**
  ([092](092-security-finding-gate.md) §2), **units** (this §2) — one or more
  unit ids, because one sink can belong to several units — the **mode**
  (this §1), and **confidence**, set by the kernel from its status events
  ([024](024-epistemic-status.md) §1). A missing or malformed confidence is
  recorded as `unverified`, never as an invalid record. It also binds the
  evidence envelope ids and the examined revision and input manifest
  ([002](002-proof-of-work.md) §3); when that revision or manifest changes, the
  kernel invalidates the report ([050](050-stop-conditions.md) §2).
- The verdict adds its own fields:
  - **CONFIRMED** — a finding: the five parts
    ([092](092-security-finding-gate.md) §1), impact facts and severity
    ([092](092-security-finding-gate.md) §3), the **verifier** identity
    ([092](092-security-finding-gate.md) §4), and reproduction evidence;
    confidence is `verified`, and a record the kernel has no verification
    event for is invalid.
  - **NEEDS_VALIDATION** — the missing part and the cheapest deciding
    experiment; no severity field, because it is not a finding
    ([092](092-security-finding-gate.md) §2).
  - **REJECTED** — the reason and the evidence that decided it.
- Evidence is a typed entry, not free text: **location** (`file:line`),
  **command** (the command and its output or exit code), **test** (the test id
  and its result), **repro** (the payload and the effect observed). A CONFIRMED
  record requires a sink location and a repro entry produced by the verifier.
- The kernel validates the record before it enters a report. It is **invalid**
  when a field required for its verdict is missing, its id repeats, two records
  share a fingerprint without a re-open link (§4), an evidence entry is not one
  of the four types, a CONFIRMED record lacks the verifier or the repro or has
  no examined unit, or its confidence is not `verified`. An invalid record is
  rejected and makes the audit **incomplete**, never clean
  ([075](075-tool-failures.md) §1, [024](024-epistemic-status.md) §1).
- A **validator failure is not an invalid record**: if the validator crashes or
  is unavailable, no report is issued and the audit is incomplete; the failure
  is recorded in the event log ([014](014-logging-and-weekly-review.md) §3) and
  surfaced to the user ([031](031-audit-trail.md) §6). The two outcomes are
  logged separately and never conflated.
- Hardening advice is not a finding and does not enter the finding record: it
  is a **hardening record** with a required id, title, units and the advice,
  validated for its id and units, and never counted as blocking or as clean
  coverage (§7). A report does not pad with LOW items and never says "secure".
  The verdicts and their meaning stay [092](092-security-finding-gate.md)
  §2–§3; this document adds the record and its validation, not a second gate.

### 4. A stable fingerprint

- **classset v2** is the current closed class list. The v1 tokens are
  `injection`, `cross-site-scripting`, `authorization`,
  `authentication-and-session`, `secrets-and-credentials`, `deserialization`,
  `ssrf`, `path-traversal`, `file-upload`, `cryptographic-misuse`,
  `race-condition`. The v2 additions of
  [097](097-client-side-security.md) §3–§4 are `dom-based-xss`,
  `client-side-access-control`, `client-side-data-exposure`,
  `third-party-script-integrity`, `proprietary-client-information`,
  `security-misconfiguration`, `security-logging-failure`,
  `exceptional-condition-handling`, `over-exposure`, `resource-exhaustion`,
  `unsafe-api-consumption`, `insecure-communication`, `privacy-data-flow`,
  `vulnerable-component`. This document owns the list; a security domain pack
  ([089](089-domain-knowledge-packs.md) §1) references it, and a new class is
  a new classset version (`classset v3`), never a free-text label. `classset
  v1` stays readable for old records; a v2 class token is new and never
  collides with a v1 token.
- The fingerprint is **`fp1:cs2:<class>:<path>:<sink>:<sink-detail>`**:
  - **class** — one entry of the current classset (§4);
  - **path** — the repository-relative POSIX path from the repository root,
    symlinks resolved, no `./` segment, no line numbers, case as on disk;
  - **sink** — the enclosing symbol (function, method, handler), or the
    declaration name when there is none;
  - **sink-detail** — the sink differentiator: the target callee/API symbol or
    normalized sink expression (for example `db.query`, `res.send`, `eval`),
    disambiguating two defects of the same class inside one function. If two
    distinct sinks still normalize identically, an explicit discriminator
    suffix is required rather than sharing a fingerprint.
- Each component is percent-encoded (RFC 3986), so a `:` inside a path or a
  symbol such as `auth::check` cannot collide with the separators.
- **`fp<N>` and `cs<M>` version independently.** `fp` versions the fingerprint
  structure and normalization; `cs` versions the classset. A later classset is
  `cs3` without forcing `fp2`; fingerprints with the same `fp` version compare
  across classset versions (`cs1`, `cs2`, `cs3`) when the `<class>` token
  itself is unchanged; a normalization change alone is `fp2` and never
  compared with `fp1`.
- The same defect keeps its fingerprint across edits and reformatting; a
  changed sink or path is a new fingerprint that names what changed.
- **Identity rules:** the record **id** is scoped to one report and must be
  unique there. Duplicate detection runs on the **fingerprint** within that
  report; a record carrying `reopens: <fingerprint>` is a re-open and exempt. A
  finding already CONFIRMED and unchanged is referenced, not re-found; a closed
  finding that returns opens a new record linked this way.
- Unit ids join findings to the ledger; the fingerprint joins findings across
  runs — references and re-opens. The per-pattern metrics are
  [092](092-security-finding-gate.md) §5's.

### 5. The variant sweep

- A confirmed finding triggers a search for the same class in the same scope
  before the audit closes: other call sites of the sink, other handlers of the
  same input, other providers of the same protocol. Each variant is a ledger
  unit or a finding, with the same evidence rules
  ([092](092-security-finding-gate.md) §1).
- "Fixed the one hit" without the sweep is an incomplete fix; the report states
  whether the sweep ran and what it covered.
- A variant with a pattern but no path is NEEDS_VALIDATION, never a finding
  ([092](092-security-finding-gate.md) §2).

### 6. Diff audit: provenance before attribution

- For every candidate in the diff scope, provenance is checked before the
  change is blamed: `git blame` and `git log -S` on the sink and the lines
  that reach it. The result is **introduced_by_change**, **predates_change** or
  **unknown**, and it goes in the record.
- A pre-existing flaw is reported as pre-existing with the same five parts and
  the same gate: a CONFIRMED pre-existing finding is blocking per
  [092](092-security-finding-gate.md) §2–§3, until fixed or waived
  ([033](033-merge-gate.md) §1, waiver shape in
  [050](050-stop-conditions.md) §1: reason, approver, expiry). Provenance
  decides who is blamed, not whether the gate applies. A flaw outside the diff
  scope is not a finding of this audit; the report lists it as out of scope.
- A security-relevant path changed without a test that exercises it is a
  **hardening item** (§7), not a finding — the gap has no sink, controlled
  input or demonstrated impact. The fix's own test stays required by
  [092](092-security-finding-gate.md) §1 part 5
  ([030](030-test-gaming.md) §2). An unknown provenance is reported as
  unknown, never guessed.
- Blast radius is followed from the changed symbols to their callers and entry
  points in call-graph hops; the depth is capped at a default of 3 in config,
  and the task contract may lower it. The kernel records the depth used and
  stops there; beyond it the unit is deferred with an owner and an expiry,
  never assumed safe.

### 7. Reporting

- The CONFIRMED, NEEDS_VALIDATION and REJECTED sections, their ordering and
  their evidence rules are [092](092-security-finding-gate.md) §5 and are not
  restated here. This document adds three sections: **pre-existing** (a tag and
  provenance on the CONFIRMED list), **hardening** (advice records, each with
  its own id and units, never findings), and the **ledger summary** (examined
  and not examined).
- The finding sections are generated from the validated finding records; the
  ledger summary is generated from the canonical ledger record (§2), so it can
  list examined units with no finding. Hardening records are attached as their
  own section and are never merged into findings.
- The report records its own content hash and the **ledger hash** — the hash of
  the canonical ledger record, which is the ledger's version. Both go in the
  audit log ([031](031-audit-trail.md) §3), which is the event log
  ([014](014-logging-and-weekly-review.md) §3) — one store, not two.
- **"Clean" is allowed only when every unit in the ledger is examined or
  not_applicable under a live waiver.** Any blocked or deferred unit makes the
  report **partial coverage**, never clean. A clean report still lists what was
  examined and what was not. A report that cannot be regenerated from its
  records is not evidence ([002](002-proof-of-work.md) §2).
- For the exact candidate, the security audit and coverage result is a required
  check in the gate manifest ([033](033-merge-gate.md) §1): a CONFIRMED finding
  is `failed`, an incomplete or blocked coverage is `unknown`, and both block
  unless a live waiver or §7 of [033](033-merge-gate.md) bypass applies.
- **One disposition record joins the pieces**: finding verdict
  ([092](092-security-finding-gate.md) §2), coverage completeness (§2 here),
  remediation state (`open → fixed → verified → closed`) and the resulting
  merge/launch disposition. An incomplete investigation and a confirmed blocker
  are distinct fields, never collapsed into one "security status".
- **Framework-level coverage uses the same states.** A claim about an OWASP
  item ([095](095-security-framework-coverage.md) §2) is `examined` only with
  a conformance case and is `not_applicable` only under a live waiver; this
  section owns the audit's units and finding classes, while 095 owns the
  framework claim, its pinned edition and its conformance corpus. A framework
  claim does not replace this ledger, and this ledger is not a framework claim.
- **Technique-level mapping.** Every CONFIRMED finding, escaped defect and
  incident carries an attack-technique id from
  [106](106-threat-model-and-attack-catalog.md) §2–§4. A finding with no
  matching technique adds a row `deferred` there and is a coverage gap; the
  attack-technique id is separate from the classset token of §4 and does not
  replace it.

### 8. Failure behaviour

- No ledger: no clean claim.
- A blocked unit is reported as blocked, never converted into a finding or into
  "not applicable" to make the report clean; the audit may finish with blocked
  units and says so.
- Validator returns invalid: the record is rejected and the audit is
  incomplete. Validator crashes or is unavailable: no report is issued and the
  audit is incomplete ([087](087-enforcement-accuracy.md) §4 applies the
  fail-closed rule); both are logged ([031](031-audit-trail.md) §6).
- Time or cost cap reached: the remaining units are deferred with the reason
  and the report states partial coverage ([020](020-cost-control.md) §2–§3,
  [050](050-stop-conditions.md) §4). The cap is a result, not a failure to
  hide.

### 9. Boundary

v1: the three modes, the coverage ledger, a findings record validated by the
kernel, the stable fingerprint, the variant sweep, diff provenance and a report
generated from records. No CVSS, no learned triage, no third-party scanner and
no automatic fix ([092](092-security-finding-gate.md) §6); dependency and
supply-chain review stays with [021](021-slopsquatting.md) and
[027](027-mcp-trust.md); commit-time secret scanning stays with
[016](016-secret-safe-commits.md). The domain checklists themselves are
knowledge packs ([089](089-domain-knowledge-packs.md) §1–§3), not this
document.

## Rationale

- A finding gate makes one claim honest; a ledger makes the absence of a claim
  honest. "Clean" is a statement about coverage, not about the absence of
  grep hits.
- A machine-checked record is the only way to dedupe across runs and to see
  whether an audit improved; prose cannot be joined, validated or compared.
- Provenance prevents the two diff-audit errors: blaming the change for an old
  flaw, and clearing the change because the flaw is old. It changes whom the
  gate blames, not whether the gate fires.
- The ledger stays proportional because its units come from the change's real
  entry points, not from a scanner's rule list; a small change does not need a
  large audit.
