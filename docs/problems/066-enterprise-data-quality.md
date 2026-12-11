# Problem 066 — Enterprise data that is dirty, stale or contradictory: the agent believes it

Status: accepted
Date: 2026-12-11

## Problem

Enterprise data is rarely clean: copies go stale, the same entity has different
values in different systems, fields are missing, formats drift, identifiers and
units are ambiguous, and schemas change without notice. An agent that takes the
first value it reads as truth produces confident wrong work — and the failure is
invisible, because the agent cleaned a column, picked the newest row or dropped
bad records without saying so.

[045](045-source-trust.md) defines a source hierarchy, freshness and
cross-checking; [024](024-epistemic-status.md) propagates the weakest status;
[031](031-audit-trail.md) records the trail;
[061](061-grounding-generated-code.md) grounds code against the repository.
What is missing is the **dataset** as a governed unit: a contract checked at
read time, an explicit status for stale and conflicting data, and a quarantine
that forbids silent cleaning.

## Solution

### 1. Every dataset has a contract

- A dataset declares: a freshness SLA, completeness and uniqueness rules,
  allowed values and formats, the canonical source and its owner, and the
  schema version.
- The kernel checks the contract when the data is read — not once at the start
  of the task.
- A contract violation lowers the data's status
  ([024](024-epistemic-status.md)); it is never silently repaired.
- All reads go through one data-access layer (the single source of truth for
  validation); no feature reads a dataset around it.

### 2. Stale and conflicting data are statuses, not choices

- Data past its freshness SLA is `stale`; data that disagrees across sources is
  `conflicting`; data that fails its contract is `unverified`
  ([024](024-epistemic-status.md)).
- None of these is truth. Cross-check against the hierarchy of
  [045](045-source-trust.md); if the conflict is not resolved by evidence, ask
  the user ([039](039-clarification-protocol.md)).
- Never pick the newest row, the most popular value or the canonical source
  silently — a silent choice is a fabricated fact.

### 3. Dirty data is quarantined, not cleaned in place

- Invalid or contradictory records go to quarantine with the reason and the
  rule they violated.
- Cleaning is an explicit task with an approval
  ([057](057-decision-authority.md)): it records the raw and the cleaned form,
  the transformation, the row counts before and after, and is reversible
  ([063](063-git-and-log.md)).
- Downstream work uses only the cleaned, approved dataset, and its lineage
  points back to the raw source.

### 4. Weakest-link propagation

- A finding built on unverified data inherits the weakest status of its inputs
  ([024](024-epistemic-status.md)); it cannot be marked verified while its data
  is not.
- The UI and the report show the status next to the result, not only in the
  log.

### 5. Measurement

- Stale reads caught, contract violations, conflicts found and resolved,
  quarantined records, and downstream defects caused by data; reported in the
  weekly review ([014](014-logging-and-weekly-review.md)).
- A downstream defect traced to data that passed its contract is a contract
  gap, and the rule is amended with evidence.

### 6. Failure behaviour

- The dataset contract is missing: the data is `unverified` and no claim rests
  on it ([024](024-epistemic-status.md)).
- A contract check fails: quarantine or deny; no coerced read.
- Cleaning is attempted without approval: denied.
- The source is unavailable: data is `stale` after the SLA, not "current".
- Two sources disagree: `conflicting`, cross-check, then ask.
- The data-access layer is unavailable: the effect does not happen (fail
  closed).

### 7. Boundary

v1: structured datasets — databases, warehouses and CSV/Parquet files — with
contracts, read-time checks and quarantine. No automatic cleansing, no learned
data-quality scoring and no unstructured document parsing.

## Rationale

- The dangerous failure is not missing data but data that looks usable and is
  wrong; a contract turns that into a visible status.
- Silent cleaning destroys the evidence of the problem and cannot be audited;
  quarantine keeps the raw record.
- Weakest-link propagation reuses the status model the rest of the system
  already trusts.
- A single access layer is the only way to guarantee the check cannot be
  bypassed.
