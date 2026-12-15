# Problem 090 — Production readiness: an audit that checks presence, not behaviour

Status: accepted
Date: 2026-12-11
Amended: 2026-12-12 — an N/A waiver is recorded as a project-memory decision line; the decision id is the waiver id (§2, §5)
Amended: 2026-12-15 — READINESS.md is a curated memory file at the resolved memory root and raw evidence stays in the artifact store (§2, with [103](103-memory-map.md) §3 A1, C2)
Amended: 2026-12-15 — the launch decision record names the environment record, artifact digest and parity fingerprint of the deployed environment (§1, with [104](104-deploy-and-environment-parity.md) §1–§2, §5)

## Problem

"Is this production ready?" is answered today by presence. There is a health
endpoint, so health is done. There is an index, so indexing is done. There is a
backup script, so backup is done. There is a checklist, so the checklist is
done. None of these sentences is about behaviour: the health check returns 200
while the database is down, the one index does not serve the query, the backup
has never been restored, and the checklist has an `N/A` on every uncomfortable
row.

The plugin's audit is the best-developed version of this idea: profiles
(API/WEB/BOT/APP/STATIC), flags (PAY/AI/PII), a feature mode that loads only the
areas a change touches, an audit mode that scans read-only, findings marked
found/missing/unknown with evidence, the top five ranked as lettered questions
in STATUS, the full list in READINESS.md and an `N/A` that needs a waiver. Its
weaknesses are exactly the failure above: presence heuristics (one index marks
indexing found), only the scanner is pre-allowed, and the references are large
and dated.

The existing rules name the pieces: [041](041-backup-restore.md) §4 counts a
backup only after a restore drill; [049](049-migration-safety.md) §1 makes real state
evidence, not assumption; [013](013-permissions-and-approvals.md) §2 makes
read-only work free; [031](031-audit-trail.md) §3 defines a record with
evidence and time; [014](014-logging-and-weekly-review.md) §4 schedules the
review; [022](022-measuring-real-benefit.md) §1 measures benefit as a vector.
A READINESS gap list exists in the project memory, but no **method**: what is
audited, what counts as evidence, how findings are ranked, how waivers expire.

## Solution

### 1. Scope: a profile, flags, and two modes

- A project declares one **profile** for its shape — API, WEB, BOT, APP, STATIC
  — and any **flags** for its risk: PAY (money moves), AI (model calls, cost,
  untrusted output), PII (personal data). The pair selects the audit set; an
  explicit empty flag set (`flags: []` / `flags: none`) is audited for the base
  set only, and the report says so — it is not the same as an omitted flags
  field.
- **Feature mode** runs the items for the areas a change touches, as part of
  the merge-gate review ([033](033-merge-gate.md) §1): the reviewer records the
  result, and a touched area with no record is not merged. A gap is a finding
  in the diff, not a note in a document. Areas are mapped to items by declared
  path-glob rules and item tags; behavioral checks that need a live environment
  (query plans on production volumes, restore drills) belong to audit mode or
  post-deploy verification and are `unknown` with that reason in pre-merge
  feature mode, not silently green.
- **Audit mode** runs the full set for the profile and flags, on demand or on a
  schedule. Its access to the audited project is read-only — it never edits
  code, config or data. Its only writes are the audit record: the append-only
  READINESS.md entry, the audit-log event and the STATUS question round
  ([031](031-audit-trail.md) §3, [088](088-question-interface.md) §3).
- Any apply or fix is a separate change through the normal gates
  ([013](013-permissions-and-approvals.md) §2-3,
  [058](058-destructive-shortcuts.md) §1), linked to the finding.
- The readiness items and the profile/flags are entries in the gate manifest
  ([033](033-merge-gate.md) §1): feature mode adds a required check for each
  touched area, and a release candidate adds the launch-blocking items of §3.
  N/A counts only with a live waiver id (§2); `unknown` blocks.
- No profile declared: the audit refuses to guess and asks for one
  ([039](039-clarification-protocol.md), [088](088-question-interface.md)).
- The mapping from surfaces/profiles to required checks and acceptable evidence
  is a **versioned, reviewed table**; a complete-looking inventory certifies
  nothing unless the mapping shows which behavioral check establishes each
  required claim ([089](089-domain-knowledge-packs.md) §3).
- A **launch decision record** names the deployed revision and environment,
  its artifact digest and environment fingerprint
  ([104](104-deploy-and-environment-parity.md) §1–§2, §5), and the open items;
  continuing control health is tied to that record — a failed control or
  expired waiver re-opens the launch authorization ([090] §5).

### 2. Every item is found, missing, or unknown — with evidence

- **Found** requires evidence, not existence: the file and line, the command
  that ran and its output, the test name and its result, the query plan, the
  restore-drill record ([041](041-backup-restore.md) §4), the real schema and
  migration ledger ([049](049-migration-safety.md) §1). "The file exists" is not
  evidence for behaviour.
- **Missing**: the item's check ran and failed, with the output attached.
- **Unknown**: the check could not run — no environment, no access, no
  credentials. Unknown is never reported as found, and it is listed with the
  reason ([049](049-migration-safety.md) §1 labels a user-supplied dump the
  same way).
- **N/A needs a waiver**: reason, **owner** (accountable for renewal/
  remediation) and **approver** (who grants the waiver), and an expiry
  ([050](050-stop-conditions.md) §1; the same person only when stated). An expired
  waiver does not fabricate `missing`: the scanner immediately runs the item's
  check to determine its true state (`found`, `missing` or `unknown` with
  output/reason); until that check runs the item is `unknown` with reason
  `waiver-expired, check pending` — a waiver is a dated finding, not a
  checkbox. The waiver is recorded as a decision line in the project memory —
  date, item, reason, owner, approver, expiry — so it survives sessions and is
  struck through when superseded, never deleted
  ([010](010-recommendation-and-decision.md) §5,
  [019](019-cross-session-memory.md) §4). The decision id **is** the waiver id;
  READINESS.md and the finding record store that id and the expiry, looked up
  by id; the reason, owner and approver stay in the decision line.
- The record for a finding carries the item id, the state, the evidence
  reference, the time, the profile and flags and the waiver if any
  ([031](031-audit-trail.md) §3). A record with state `found` and an empty
  evidence field is invalid and rejected at write time. READINESS.md — a
  curated memory file at the resolved memory root ([019](019-cross-session-memory.md)
  §1, [103](103-memory-map.md) §3 A1) — stores redacted summaries, hashes and
  pointers to the access-controlled artifact log — never raw command output,
  schemas, query plans or PII ([009](009-local-storage.md) §3); raw evidence
  stays in the redacted artifact store `.yebumula/artifacts/`
  ([103](103-memory-map.md) §3 C2).

### 3. Ranking: consequence first, mechanically

- Findings are ordered by consequence class: **data loss**, then
  **security/privacy**, then **money**, then **outage**, then **polish**.
- Flags do not reorder classes; they add items and mark their class as
  **launch-blocking**: PAY adds money items and blocks a launch while one is
  open, PII does the same for security items, AI for money and outage items. A
  flag never lowers a class.
- Ties break by blast radius ([058](058-destructive-shortcuts.md) §2) and
  expected load, not by the agent's taste.
- The ranking is asked in **rounds of at most three** questions with lettered
  options, recommended first ([088](088-question-interface.md) §1): the first
  round takes the top three, and the next round takes the next ones as the
  previous are answered. Each question carries one sentence of failure
  scenario and the item id.
- The **full list** goes to READINESS.md with every item's state, evidence and
  waiver. STATUS never holds the whole list; READINESS never holds only the
  asked questions.

### 4. A finding is a check, not an opinion

- An item is a check: a test, a command, a query, a review question with a
  defined answer. An item with no check defined is `unknown` with that reason,
  never `missing`.
- A `found` that fails in production is a **false positive**: the item's check
  was wrong (presence instead of behaviour), the check is fixed, and the
  incident becomes a case beside it ([011](011-learning-from-failures.md) §1).
  False positives are counted per profile, not excused.
- A `missing` that was waived and later causes an incident is recorded as a
  waiver failure with the waiver id, not as an unlucky event
  ([011](011-learning-from-failures.md) §1).
- Fixing a finding is ordinary work: the change goes through the gates, the
  finding is linked to it, and the item is verified by **re-running its check**
  — never by the agent's statement that it is fixed
  ([001](001-evidence-and-stopping.md), [022](022-measuring-real-benefit.md) §5).
- A waiver decision line carries its authority source and approver per
  [057](057-decision-authority.md) §3; the item owner is a separate field, and
  the approver must be an authorized actor ([088](088-question-interface.md)).

### 5. Re-audit triggers and lifecycle

- Each trigger has a source that fires it: a profile or flag change (config
  diff), a new dependency or secret (the install gate,
  [021](021-slopsquatting.md) §1), a migration applied
  ([049](049-migration-safety.md) §5), a release job, the weekly review
  ([014](014-logging-and-weekly-review.md) §4), a quarter boundary, or an
  incident record ([011](011-learning-from-failures.md) §4).
- The **check state** is `found`, `missing` or `unknown`. The **remediation
  status** is separate: `open → fixed` (change linked) `→ verified` (check
  re-run, output attached) `→ closed`. A closed item reopens on any trigger
  that touches it.
- READINESS.md is append-only per audit: date, profile, flags, item states,
  sanitized evidence summaries/hashes and pointers, waiver decision ids and
  their expiry. Raw outputs never enter the repository file (§2). An audit is
  not edited after the fact; a new audit supersedes it.
- A waiver is renewed with a reason and an approver, never copied forward
  silently.

### 6. Failure behaviour

- The scanner cannot reach an environment: `unknown`, with the reason; never
  inferred from the repository alone.
- A check errors: `unknown`, not `missing` — the item is not failed without
  evidence.
- An expired waiver: the scanner runs the item's check immediately to determine
  `found`/`missing`/`unknown` (until then `unknown` with reason
  `waiver-expired, check pending`); the report names the waiver, its owner and
  approver.
- No declared profile, or the flags field is omitted: the audit stops and asks;
  it does not pick one. An explicit empty flag set (`flags: []`/`none`) proceeds
  with the base set.
- A record that claims `found` or `missing` with no evidence is malformed and
  rejected at write time; an item with no check defined is `unknown`, not a
  rejected record.
- A scanner that is asked to fix: refused; fixes are separate gated changes
  ([058](058-destructive-shortcuts.md) §1).
- The scanner's own access is read-only; if it needs a write to answer an item,
  the item is `unknown` until a human runs it under the proper grant.

### 7. Measurement and boundary

- Metrics: items by state per audit, verified-behaviour coverage
  (`(found + missing) / total items`, tracking how much escapes `unknown`),
  count of malformed records rejected at write time, waiver count and expiry,
  time to fix by consequence class, false positives per profile, re-audits by
  trigger, and incidents on waived items
  ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md) §1). `found with evidence / found` is
  not used: write-time validation makes it always 1.
- Targets: no `found` without evidence; no `N/A` without a live waiver; every
  asked question carries a check and a failure sentence; a profile's audit is
  reproducible from its record.
- v1: profiles and flags, feature and audit modes, the read-only scanner,
  evidence-required states, dated waivers, mechanical ranking, a question
  round of at most three in STATUS plus the READINESS full list, and re-audit
  triggers.
- No automatic fixes, no guarantee of readiness, and no replacement for the
  other rules: the audit checks that a backup has a restore drill
  ([041](041-backup-restore.md) §4) and that a migration has real-state evidence
  ([049](049-migration-safety.md) §1); it does not make either true.

## Rationale

- Presence is cheap to fake and the audit is where faking pays: one index, one
  health route, one script. Requiring evidence per `found` moves the check from
  the file's existence to the behaviour the file is supposed to produce.
- Unknown is the state that keeps the audit honest: most real gaps are "we
  could not check this", and a report that turns unknown into missing or found
  is either noise or false comfort.
- A waiver with an owner and an expiry turns the `N/A` checkbox into a dated
  decision that reopens by itself; copying the previous audit forward is how a
  readiness list rots.
- Mechanical ranking is what stops the report from being ordered by how easy
  each finding is to fix; the consequence class is set by the project, not by
  the model's preference.
- A short question round in STATUS and the full list in READINESS.md matches
  how the two surfaces are used: the user needs decisions three at a time
  ([088](088-question-interface.md)), and the record needs completeness
  ([019](019-cross-session-memory.md) §5 loads small and searches the rest).
- Linking a finding to a check, a change and a re-run is the same evidence
  rule as everywhere else; without it "fixed" is another presence claim
  ([001](001-evidence-and-stopping.md), [022](022-measuring-real-benefit.md)).
