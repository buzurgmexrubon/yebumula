# Problem 093 — A clean security audit states what it did not examine

Status: accepted
Date: 2026-12-12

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
  ([010](010-recommendation-and-decision.md) §5).

### 2. The coverage ledger

- The unit is **surface × boundary × class**. The **surface** is an entry point
  declared in the project map ([056](056-architecture-integrity.md) §1: modules
  and their edges; route, CLI command, job, bot callback or upload); where the
  map has no entry-point list, the audit extracts the declared surfaces and
  records the extraction before classifying. The **boundary** is the trust
  boundary the surface crosses, taken from the same map's SOT modules for auth
  and validation ([046](046-agent-limits.md) §4). The **class** comes from the
  closed class vocabulary of the domain pack's registry
  ([089](089-domain-knowledge-packs.md) §1–§3), not from a scanner's rule list.
  A small change has a small ledger. No project map yet: the audit builds one
  first and says so.
- Each unit has a stable id, `<surface>:<boundary>:<class>`, and one state:
  **examined** with its evidence (the entries of §3); **not_applicable** under
  a waiver — reason, owner and expiry, and an expired waiver counts as not
  examined; **deferred** with the reason, owner and expiry, and an expired
  deferral reopens as not examined; **blocked** with the **blocker** named — a
  condition outside the auditor's control (missing access, environment or
  credentials) that prevents examining the unit. This is the state model of
  [090](090-production-readiness-audit.md) §2; a unit with none of these states
  is not examined, whatever the report says.
- The ledger is written before findings are reported, and its scope is shown
  when the audit starts; a unit added later names what revealed it. The ledger
  is the audit's claim, and [092](092-security-finding-gate.md) §5's report is
  its result.
- **A clean run lists both the examined and the not-examined units.** The
  not-examined list is part of the result, not an appendix (§7 defines when the
  word "clean" is allowed). A clean claim without a ledger is not a result.

### 3. One findings record, validated before it is reported

- A finding is a structured record with required fields: **id** (§4), title,
  **fingerprint** (§4), verdict ([092](092-security-finding-gate.md) §2),
  impact facts and severity (§3), the five parts (§1), **units** (§2) — one or
  more unit ids, because one sink can belong to several units, **evidence**,
  **confidence**, the mode (§1), and, for a diff audit, **provenance** (§6). A
  CONFIRMED record adds the **verifier** identity (§4) and reproduction
  evidence; a NEEDS_VALIDATION record names the missing part and the deciding
  experiment; a REJECTED record the reason and the evidence.
- Evidence is a typed entry, not free text: **location** (`file:line`),
  **command** (the command and its output or exit code), **test** (the test id
  and its result), **repro** (the payload and the effect observed). At least
  one location at the sink is required; a CONFIRMED record requires a repro
  entry produced by the verifier.
- **Confidence** uses the status vocabulary of
  [024](024-epistemic-status.md) §1 — verified, unverified, assumed — and is
  recorded separately from severity; the kernel validates it like any other
  status.
- The kernel validates the record before it enters a report. It is **invalid**
  when a required field is missing, an id repeats within the report, an
  evidence entry is not one of the four types, a CONFIRMED record lacks the
  verifier, the repro or a sink location, or a blocker remains open on a
  CONFIRMED finding. An invalid record is rejected and makes the audit
  **incomplete**, never clean ([075](075-tool-failures.md) §1,
  [024](024-epistemic-status.md) §1).
- A **validator failure is not an invalid record**: if the validator crashes or
  is unavailable, no report is issued and the audit is incomplete; the failure
  is recorded in the event log ([014](014-logging-and-weekly-review.md) §3) and
  surfaced to the user ([031](031-audit-trail.md) §6). The two outcomes are
  logged separately and never conflated.
- Hardening advice is not a finding and does not enter the finding record; a
  report does not pad with LOW items and never says "secure". The verdicts and
  their meaning stay [092](092-security-finding-gate.md) §2–§3; this document
  adds the record and its validation, not a second gate.

### 4. A stable fingerprint

- The fingerprint is **`fp1:<class>:<path>:<sink>`**:
  - **class** — from the closed class vocabulary of the domain pack registry
    ([089](089-domain-knowledge-packs.md) §1–§3); a new class is a pack change
    first, never a free-text label;
  - **path** — the repository-relative POSIX path from the repository root,
    symlinks resolved, no `./` segment, no line numbers, case as on disk;
  - **sink** — the enclosing symbol (function, method, handler), or the
    declaration name when there is none.
- The scheme is versioned by its `fp1:` prefix. A change to the normalization
  is a new version (`fp2:`), the audit states which version it used, and
  fingerprints of different versions are never compared.
- The same defect keeps its fingerprint across edits and reformatting; a
  changed sink or path is a new fingerprint that names what changed.
- **Identity rules:** the record **id** is scoped to one report — duplicate
  detection runs inside that report only. The **fingerprint** is the stable
  key across reports. A finding already CONFIRMED and unchanged is referenced,
  not re-found; a closed finding that returns opens a new record carrying
  `reopens: <fingerprint>`, which is a re-open and exempt from duplicate
  detection.
- The fingerprint is what makes the ledger, the report and the per-pattern
  metrics of [087](087-enforcement-accuracy.md) §5 joinable across runs.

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
  **hardening item** (§7), not a finding — it has no sink, path or impact. The
  fix's own test stays required by [092](092-security-finding-gate.md) §1 part
  5 ([030](030-test-gaming.md) §2). An unknown provenance is reported as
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
- The finding sections and the ledger summary are generated from the validated
  records, not from prose; hardening records are attached as their own section
  and are never merged into findings.
- The report records its own content hash and the **ledger hash** — the hash of
  the canonical ledger record, which is the ledger's version. Both go in the
  audit log ([031](031-audit-trail.md) §3), which is the event log
  ([014](014-logging-and-weekly-review.md) §3) — one store, not two.
- **"Clean" is allowed only when every unit in the ledger is examined or
  not_applicable under a live waiver.** Any blocked or deferred unit makes the
  report **partial coverage**, never clean. A clean report still lists what was
  examined and what was not. A report that cannot be regenerated from its
  records is not evidence ([002](002-proof-of-work.md) §2).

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
