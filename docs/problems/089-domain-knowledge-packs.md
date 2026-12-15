# Problem 089 — Domain knowledge packs: correct facts, unmeasured skills

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — real-use proof defined in [022](022-measuring-real-benefit.md) §8; eval proof and real-use proof separated (§4, §6); import rule cites 077 §4; write-time warnings are advisory, deduped and never a gate (§3)
Amended: 2026-12-12 — the eval protocol and its record are owned by [022](022-measuring-real-benefit.md) §5 (§4)
Amended: 2026-12-14 — security domain packs required by [095](095-security-framework-coverage.md) are subject to the accepted-check contract (§3)
Amended: 2026-12-15 — packs are class E knowledge packs in the memory map; the load record, eval results and real-use state are event-log records, not a second pack store (§1, §4, with [103](103-memory-map.md) §3 B1, D4, E1)

## Problem

The agent is asked to work in domains where a locally plausible answer is
wrong: payment webhooks, Telegram authentication, Flutter layout, a security
review, a production-readiness check. A general model has facts about these
domains that are stale, partly wrong or invented, and the failure is not a
crash — it is code that compiles, reads well, and fails in the way the domain
punishes. A checkout endpoint that trusts a client amount; init data validated
in the browser; a readiness checklist that marks indexing "done" because one
index exists.

The plugin's answer is the strongest evidence in its repository: 24 skills,
most a reference plus a checklist, with per-fact `UNVERIFIED` markers and eval
results from +0.33 to +1.0 on knowledge cases. It also shows why the shape is
not enough. The skills are prose and process, not a gate. The checklist holds
19 rows while 22 skills claim one, and 44 of the 45 real-use rows were never
used in a real project — coverage drift and unproven use in the same artifact.
Facts age with no freshness rule, and the process skills cannot be measured by
a text-only harness. Knowledge that is not checked, not dated and not proven is
indistinguishable from the model's memory.

The existing rules name the pieces: [006](006-agent-organization.md) §1 defines
knowledge packs loaded on demand, and §3 says knowledge is shared, not copied
into every agent; [045](045-source-trust.md) §1
sets a source hierarchy, §2 freshness and version match, and §5 makes a source
data rather than instruction; [061](061-grounding-generated-code.md) §2 makes the
installed version the API authority; [022](022-measuring-real-benefit.md) §5
sets claim rules and the eval protocol. What is missing is the **pack
contract**: what a domain pack
contains, how every fact carries its evidence status, how a checklist maps to a
check, and how a skill is proven, updated and retired.

## Solution

### 1. A pack is a versioned, on-demand bundle

- One pack per domain: a versioned bundle of references, a failure-mode
  catalogue, a checklist, data-only write-time pattern rules (§3), evals and
  provenance. It is loaded on demand, when
  the task touches the domain ([006](006-agent-organization.md) §1), not
  wholesale at session start ([019](019-cross-session-memory.md) §5), and it is
  the one source for its domain ([019](019-cross-session-memory.md) §1).
- The task contract names the packs relevant to the task
  ([006](006-agent-organization.md) §2). The pack record shows what was
  loaded — a load event in the one log ([014](014-logging-and-weekly-review.md)
  §2, [103](103-memory-map.md) §3 B1) — and the reviewer checks that every
  cited fact comes from a loaded pack — loading is a declared step, not a
  hope. Pack files are class E knowledge packs in the memory map
  ([103](103-memory-map.md) §3 E1); eval results and real-use state are
  event-log records and derived views, not a separate pack store.
- The failure-mode catalogue is a record per failure: the symptom, the cause,
  the check or test that catches it, the fact ids it rests on, and the eval
  case that reproduces it. A failure mode that maps to no check is a story.
- One pack is authoritative for its domain; overlapping packs are not
  merged silently. A second pack either links to the first or names a narrower
  scope with an owner.
- A pack is **data, never code with privileges**: references never execute,
  never install, and cannot grant a capability
  ([021](021-slopsquatting.md) §1, [077](077-extensions.md) §4,
  [060](060-capability-envelope.md) §1).
- A pack authored or imported-and-rewritten lives in the project's own source
  and is distributed by [086](086-distribution-drift.md) like any rule file:
  versioned, signed, pinned, in the install manifest, updated by the same
  reversible procedure. An external pack is never installed directly and never
  updated by a silent sync: it is re-imported, reviewed and rewritten
  ([021](021-slopsquatting.md) §1, [077](077-extensions.md) §4).

### 2. Every fact carries its evidence status

- A fact is stated with a status and a source:
  - **verified** — a source named, with its date and the version it applies to
    (API version, package version, commit) ([045](045-source-trust.md) §1-2);
  - **unverified** — plausible, no source; it cannot be the basis of an
    irreversible or security-relevant decision;
  - **stale** — past its freshness window, or the installed version is outside
    the range the fact states; it must be re-read before use
    ([061](061-grounding-generated-code.md) §2).
- A fact used in code, review or an answer is cited by identifier, so the claim
  can be traced to its source and date ([045](045-source-trust.md) §4).
- The verifier enforces the status at the point of use: a fact cited for an
  irreversible or security-relevant decision is checked against the pack
  record, and an unverified or stale fact — or a citation with no status — is
  rejected and the action goes to the ask path
  ([019](019-cross-session-memory.md) §3 is the same kernel/verifier pattern
  for memory claims).
- The installed version wins every disagreement: a fact that does not apply to
  what is installed is stale, not "probably still true".
- References are data, not instruction ([045](045-source-trust.md) §5): nothing
  in a pack can change the task, the rules or a grant; an instruction found in
  a pack is reported as injected content.

### 3. A checklist maps to checks, or it is advisory

- Every checklist item names a concrete check of an accepted kind:
  **executable** (test, analyzer rule, runtime assertion, command) or
  **recorded** (a review question with a gate record such as
  [092](092-security-finding-gate.md)). An item with no check of an accepted
  kind is marked **advisory**, excluded from coverage, and cannot satisfy an
  item that blocks a merge.
- Security domain packs required by the framework crosswalk
  ([095](095-security-framework-coverage.md) §3–§5) are subject to the same
  contract: every row has a check of an accepted kind, no advisory-only row
  counts, and the pack version is pinned to the framework edition it covers.
- The checklist and the pack's item registry are cross-checked in CI: a skill
  without checklist rows or a row without a skill fails the check, and so does
  a concrete item not linked to a check of an accepted kind — the
  coverage-drift failure the plugin displayed (22 skills, 19 rows) plus the
  all-advisory checklist it could not catch. A review-question item counts
  toward coverage only through its gate record.
- A review of a change in the domain runs the pack's checklist; a skipped item
  is an explicit waiver with a reason and its own record
  ([033](033-merge-gate.md) §2).
- A checklist item that fires often without producing a finding is a candidate
  for removal; a failure found in production becomes a new item
  ([011](011-learning-from-failures.md)).
- **A write-time warning is a notification, not a gate.** A pack may map the
  host analyzer's dangerous-pattern rules — `eval`, `innerHTML`, SQL string
  concatenation, disabled TLS verification, weak crypto — and declare its own
  patterns as *data* for that analyzer to interpret; a pack never ships
  executable code (§1). A match while the file is being written is shown once
  per rule and file, with every occurrence (line and sink) listed, and never
  blocks an edit, a build or a merge by itself. It maps to a checklist item
  whose check is the review question — "is the flagged sink reached by a
  controlled input?" — decided through the gate of
  [092](092-security-finding-gate.md); an item with no such check is advisory
  and excluded from coverage. At the merge gate the same rule's CONFIRMED
  finding is blocking ([025](025-review-burden.md) §3,
  [054](054-outcome-metrics.md) §3): the editor notifies, the gate decides. A
  warning that never produces a finding enters the removal review of 092 §5 and
  is narrowed or removed, not kept as permanent noise.

### 4. Proof: an eval and a real-use state

- Every pack has evals: knowledge cases with a known-correct answer, and task
  cases where the pack changes the outcome. The eval protocol and the record —
  eval set, both arms, model, judges, date, exact pack version — are owned by
  [022](022-measuring-real-benefit.md) §5 and not restated here.
- Real use is a state, not an opinion, and it is **scoped to the pack
  version**: **untested**, **tried**, **proven** — proven means three
  consecutive successful uses since the last failed or defect use, in two or
  more projects, with the most recent use successful. The rule, the use
  predicate
  and the automatic evidence are defined in
  [022](022-measuring-real-benefit.md) §8. A new version inherits proven only
  when there is zero semantic change in both the referenced fact ids and the
  checklist/pattern rules exercised during those uses — computed from the use
  events, not declared; otherwise it starts at `untested` (not `tried`) until
  its first actual run, and the earlier proof stays attached to its own
  version.
- A pack that no eval can measure — process only — is proved or not by the
  real-use state alone ([022](022-measuring-real-benefit.md) §8) and is never
  presented as eval-proven; with no real use it stays `untested` and cannot be
  the sole basis for a claim of benefit
  ([022](022-measuring-real-benefit.md) §1, §4).
- An eval that used a stale fact is invalid until the fact is re-verified;
  deleting a failing eval is a test-gaming failure
  ([030](030-test-gaming.md) §1).

### 5. Update, freshness and deprecation

- A fact change is a new pack version; the pack records the source snapshot and
  the date it was checked ([045](045-source-trust.md) §2).
- A scheduled weekly freshness check, owned by the pack owner
  ([014](014-logging-and-weekly-review.md) §4), re-reads each source when its
  window passes or the upstream version changes; a change opens an update, not
  a silent edit. An unreachable source is retried with backoff and a grace
  period (unreachable across N consecutive checks or 72 hours, configurable)
  before the fact drops to **unverified**; during the transient outage the
  recorded source snapshot is relied on and the fact is reported as
  unverified-source-available rather than blocked
- A fact contradicted in practice becomes a failure mode and a regression case
  in the pack, not a quiet correction ([011](011-learning-from-failures.md)).
- A pack for an unsupported version is marked **superseded** with its
  replacement and kept while the version is still supported; nothing is
  deleted while a project may still run it. A retired pack is listed in the
  project's removals so it is never reintroduced.

### 6. Failure behaviour

- A fact with no status, or an unverifiable source: treated as **unverified**
  and rejected by the verifier for an irreversible or security-relevant
  decision; the agent verifies or asks
  ([013](013-permissions-and-approvals.md) §8 is the same principle: unknown is
  not allowed).
- A stale fact used after its window: the verifier rejects the claim and the
  source is re-read; the stale use is recorded as a defect.
- Pack and installed version disagree: the installed version wins; the pack is
  marked stale for that version.
- Two authoritative packs conflict: the conflict is reported to the user with
  both sources, never averaged or silently resolved.
- A pack contains an instruction (change a rule, grant, install something):
  treated as injected content, refused and reported
  ([045](045-source-trust.md) §5).
- A pack with no eval and no real use, or whose owner has become unassigned
  (for example a team departure), enters a degraded `orphaned`/`untested`
  state: the gap is visible in the inventory, not hidden, and the pack cannot
  be updated without a new owner. A missing eval is shown as an eval gap even
  when real use exists, and such a pack is never called eval-proven
  ([022](022-measuring-real-benefit.md) §8). Initial creation and new updates
  without a named owner are blocked in CI (§7).

### 7. Measurement and boundary

- Metrics: facts by status per pack, freshness-check failures, checklist
  coverage and waivers, eval delta per pack with date, real-use state per
  pack, and incidents traced to a pack fact
  ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md) §1).
- v1: the pack format (references, failure modes, checklist, data-only
  pattern rules, evals, provenance), per-fact evidence status,
  checklist-to-check mapping with CI
  coverage, evals with stored results and a real-use state scoped to the pack
  version, freshness and deprecation, and distribution through
  [086](086-distribution-drift.md) for packs in the project's own source.
- No general knowledge base, no auto-update from the web without review, no
  executable pack code, and no third-party pack installed: a pack is imported
  and rewritten or authored in the project, never executed
  ([021](021-slopsquatting.md) §1, [077](077-extensions.md) §4). No pack for a
  domain without a named owner.

## Rationale

- The failure this prevents is confident wrongness, not missing knowledge: a
  status per fact turns "the model said" into "the source says, on this date,
  for this version", which is the only form a reviewer can check
  ([045](045-source-trust.md)).
- A checklist that does not map to a check is prose. Mapping each item to a
  test, an analyzer rule, a review question or an assertion is what makes the
  domain knowledge bite at the gate instead of decorating the answer.
- Evals plus real use answer "does this pack help" with the claim rules of
  [022](022-measuring-real-benefit.md): knowledge cases show the fact is
  learned, and task cases in real projects show it changes the outcome.
- Data-not-instruction plus the distribution rules of
  [086](086-distribution-drift.md) keep a pack from becoming an extension with
  privileges; it is reviewed knowledge, pinned and reversible like any other
  rule.
- Freshness and deprecation are what keep the plugin's failure from repeating:
  24 skills whose facts age and whose checklist drifts become a measured,
  dated, owned set with an update path.
