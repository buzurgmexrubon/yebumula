# Problem 092 — Security findings: a gate between a pattern hit and a finding

Status: accepted
Date: 2026-12-11
Amended: 2026-12-16 — every confirmed finding and every rejected pattern later seen in a real exploit maps to an attack-technique id (§5, with [106](106-threat-model-and-attack-catalog.md) §4)

## Problem

A security review that reports patterns reports noise. `eval(` appears, so the
report says "code injection". `innerHTML` appears, so "XSS". A SQL string is
concatenated, so "SQL injection". Many of these hits are real defects, but the
report does not distinguish them from hits where the input is a constant, the
sink is unreachable, or the impact is nil — and it assigns severity by the
pattern's reputation, not by what an attacker can actually do. Two failures
follow: a real blocking finding drowns among false positives, and the user
learns to skim security reports exactly as they skim approval prompts
([032](032-severity-ui.md)).

The reverse failure is as costly. A model asked to audit its own or someone
else's code produces a confident, plausible narrative for a bug that does not
exist, and a report that cannot be reproduced cannot be fixed or falsified. The
review rules name severity and independence ([025](025-review-burden.md) §3, §4),
verify by evidence ([001](001-evidence-and-stopping.md) §4) and let an
independent verifier reject without narrative ([023](023-error-compounding.md)
§5). What is missing is the gate in between: what turns a hit into a finding,
what a verdict commits to, and how severity is bounded by evidence.

## Solution

### 1. A finding has five parts

A security **code finding** from a review is a record with all five parts, not
a pattern name:

1. **sink** — the exact location: file, line, function, the expression that
   performs the dangerous operation;
2. **controlled input** — the input an attacker controls, and the precondition
   under which they control it (unauthenticated, authenticated, same-origin,
   local only);
3. **path** — the chain from that input to the sink: assignments, calls,
   decoders, storage round-trips, with each hop named;
4. **demonstrated impact** — what the attacker gains, shown by a reproduction:
   the payload, the command, the data returned, the effect observed — not the
   impact class the pattern implies. For the closed classes where dynamic
   execution in a review environment is infeasible — weak cryptographic
   parameters (hardcoded key, ECB mode, weak PRNG), missing TLS certificate
   verification, a TOCTOU race — a formal/static proof of reachability and
   state violation is the demonstration: the code path with the wrong parameter
   or missing check, the configuration, and the caller/precondition proof.
   The closed class list lives in this section; a new class is a new version;
5. **fix** — the specific change that closes the path, and the test that proves
   the fix closes it without breaking the legitimate use
   ([030](030-test-gaming.md) §2). Patch authoring is separate from
   confirmation: a finding is CONFIRMED when parts 1–4 are proven, blocking
   starts then, and the fix travels as a linked change — an unconfirmed
   "fix ready" never upgrades a pattern hit.

A record missing any of parts 1–4 is not a finding; part 5 (the fix) may follow
the confirmation as a linked change and never waits for it. A pattern hit with
no path is a starting point for validation, never a report line. Runtime incidents — an
unapproved guard removal, a bulk secret read, a production bypass — keep their
own records ([031](031-audit-trail.md), [036](036-agent-as-attack-surface.md)
§4, [085](085-guarded-config.md) §6, [087](087-enforcement-accuracy.md) §7);
when one is reported as a code finding, this gate applies to it.

### 2. Three verdicts, and what each one commits to

- **CONFIRMED** — parts 1–4 are present and the reproduction (dynamic, or the
  static proof for the §1 classes) was run by the verifier, who is not the
  finder. It counts as a finding and is blocking
  ([025](025-review-burden.md) §3 lists security as a blocking category); it
  stops the merge until fixed or waived ([033](033-merge-gate.md) §1).
- **NEEDS_VALIDATION** — the pattern or a partial path exists but a precondition
  is unproven: the input may not be controllable, the sink may be unreachable,
  the impact may be nil. The record names the missing part and the cheapest
  experiment that would decide it — a test request, a one-line repro, a read of
  the call site. It carries no severity, is not a finding, and is listed
  separately. An unvalidated item is never reported as blocking.
- **REJECTED** — a part is shown impossible: the input is not attacker-controlled,
  the sink is unreachable from it, the path is broken at a named hop, or the
  demonstrated impact is nothing. The reason is recorded with the evidence.
  Rejection is a result, not a dropped item
  ([001](001-evidence-and-stopping.md) §2: `rejected` is a recorded verdict).

A CONFIRMED verdict is a structured record with the impact facts, the evidence
links and the verifier's identity ([025](025-review-burden.md) §4,
[023](023-error-compounding.md) §5), not a free-text opinion; NEEDS_VALIDATION
and REJECTED carry the missing or broken part and the evidence that decided
them. A verdict changed after new evidence is a new record that names what
changed; it is never silently overwritten ([031](031-audit-trail.md)). Every
record carries the evidence envelope id and the revision and input manifest it
verified ([002](002-proof-of-work.md) §3); when the code, manifest or contract
changes, the record is invalidated as in [050](050-stop-conditions.md) §2 —
never silently kept as a live verdict. A later incident is classified against
the original revision, scope, environment and preconditions before an earlier
verdict is called wrong: an erroneous verdict and a later drift or coverage gap
are recorded separately. A CONFIRMED finding is a `failed`
blocker in the gate manifest ([033](033-merge-gate.md) §1) until fixed and
re-verified or covered by a live waiver.

### 3. Severity is capped by demonstrated impact

- Every CONFIRMED finding is **blocking** in the taxonomy of
  [025](025-review-burden.md) §3: it stops the merge. The demonstrated impact
  sets its rank among blocking findings — what gets fixed first — not whether
  it blocks.
- Severity claimed is capped by the demonstrated impact. A pattern-class high —
  `eval`, a concatenated query, TLS verification disabled — with a locally
  controlled or constant input is no more severe than the impact shown; if no
  impact is shown, it is not a finding yet.
- The precondition changes the impact, never the other way round: an
  unauthenticated network-reachable path to the same sink outranks an
  admin-only local one even when the pattern is identical.
- The record carries the impact facts — who is affected, how much data, the
  reachability and the precondition — and the kernel owns the user-facing level,
  derived from those facts and the effect class ([032](032-severity-ui.md) §1);
  the model cannot upgrade a pattern hit to blocking in prose.

### 4. A second verifier tries to disprove it

- Confirmation needs an independent verifier with fresh context: it receives
  the five-part record and the artifacts, not the finder's narrative, and its
  job is to break the path — find the constant input, the unreachable sink, the
  sanitizer the finder missed ([023](023-error-compounding.md) §5,
  [025](025-review-burden.md) §4).
- The finding is CONFIRMED only when the disprover fails and reproduces the
  impact itself (or, for the §1 static classes, fails to break the reachability
  and configuration proof). The finder cannot confirm their own finding, and
  the author of the change cannot confirm a finding about it.
- The disprover's failed attempt is evidence too: it goes in the record, so a
  later reader sees what was tried, not only the conclusion.

### 5. Reporting and feedback

- The report separates CONFIRMED findings, ranked by demonstrated impact, from
  the NEEDS_VALIDATION list, ranked by the cost of the deciding experiment.
  Mixing them is a defect in the report, not a presentation preference.
- Every confirmed finding names the five parts and links the reproduction; a
  report that cannot be reproduced from its own record is not evidence
  ([002](002-proof-of-work.md) §2).
- The gate is measured per pattern and rule: counts of CONFIRMED, REJECTED and
  NEEDS_VALIDATION. The false-positive budget (one in 100 decisions per week)
  applies to **verifier-stage claims**: findings the finder promoted as
  exploitable that the disprover then REJECTED — never to raw upstream pattern
  hits, whose rejection in validation is the filter working, not a false
  positive. A verifier claim pair above the budget opens a rule review and the
  rule is narrowed or removed from the analyzer, not kept as a permanent report
  line. Pattern-stage rejection rates are reported for rule tuning without a
  1% cap.
- A REJECTED pattern that later appears in a real exploit is a lesson
  ([011](011-learning-from-failures.md)): the rejection reason was wrong and the
  case is added to the corpus before the rule changes
  ([087](087-enforcement-accuracy.md) §3). Every confirmed finding and every
  rejected pattern later seen in a real exploit carries an attack-technique id
  from [106](106-threat-model-and-attack-catalog.md) §2–§4; no matching id
  adds a deferred technique row there.

### 6. Boundary

v1 is a deterministic gate over structured records: five parts, three verdicts,
impact-ranked blocking findings, an independent disprover and per-pattern
feedback. No CVSS calculator, no learned triage, no third-party scanner
installed by the agent ([021](021-slopsquatting.md), [027](027-mcp-trust.md)) and
no automatic fix: the fix is proposed with the finding and applied through the
normal approval path, because a security patch touches the Protected Path
([013](013-permissions-and-approvals.md)).

## Rationale

- A pattern hit is a hypothesis; a finding is a demonstrated path to an impact.
  Reporting the first as the second is the security equivalent of claiming a
  test passed because the file exists.
- Severity assigned by pattern class is unfalsifiable and inflates the report;
  an impact that caps it is something the user and the fixer can check.
- Independence is what turns an opinion into a verdict: a second context that
  tries to break the path catches the plausible-but-impossible finding that a
  single narrative would pass.
- Measuring per pattern closes the loop: the analyzer's rules improve or are
  removed from evidence, instead of accumulating warnings nobody acts on.
