# Problem 054 — Outcome metrics: is agent output actually used, and does it add risk?

Status: accepted
Date: 2026-12-11

## Problem

The system measures the process — tasks verified, checks green, rework, user
corrections — but not the outcome: how much of the agent's output the user
actually keeps, and whether that output makes the codebase riskier. The
SWE-chat dataset (Baumann et al., COLM 2026, arXiv:2604.20779; about 18,000
sessions, 229,000 prompts, 2 million tool calls, 501 users, 700+ public
repositories) reports that only 59% of agent-produced code survives into user
commits, that agent-written code introduces more security vulnerabilities than
human code, that usage is bimodal (41% of sessions are "vibe coding" where the
agent authors nearly all committed code, 25% are fully human), and that users
push back in 50% of turns.

Without a survival and security-delta measurement, a system can look successful
by its own checks while most of its output is discarded, and it can report "all
gates green" while adding vulnerabilities. Process metrics cannot distinguish
accepted work from plausible work that the user deleted.

[022](022-measuring-real-benefit.md) defines benefit as a vector,
[033](033-merge-gate.md) verifies before merge, [050](050-stop-conditions.md)
requires acceptance evidence, [053](053-misalignment-taxonomy.md) counts user
pushback, [046](046-agent-limits.md) defines autonomy levels,
[036](036-agent-as-attack-surface.md) covers the security surface, and
[031](031-audit-trail.md) logs the trail. What is missing is measurement after
merge: attribution of agent-authored lines, survival over time, security delta
against a human baseline, and reporting per autonomy mode.

## Solution

### 1. Authorship attribution

- Record line-level attribution at commit time: which lines came from an agent
  session, which were human-written, and which were edited afterwards
  ([014](014-logging-and-weekly-review.md), [031](031-audit-trail.md)).
- **Mechanism.** At commit/merge time the kernel matches the committed blob
  against the recorded agent-session patches (normalized token/AST diff, so
  formatter changes do not break lineage) and stores the result keyed by
  blob/line hash in the audit store and as a commit trailer. Lines with
  similarity above the threshold (default 0.8) are `agent-authored`;
  partial matches are `human-edited`; below the threshold they are
  `reverted/replaced`.
- Attribution unknown means `unverified` and excluded from survival claims
  ([024](024-epistemic-status.md)); never guess authorship.
- Mixed and edited changes keep their lineage (generated → human-edited) so
  survival can distinguish "kept as generated" from "kept after rewrite".

### 2. Survival at defined horizons

- For each agent-authored change, measure at fixed horizons: included in the
  user's commit (the 59% analog), still present after 7 days, after N further
  commits, and at the next release — survived unchanged, survived modified, or
  reverted/removed.
- Report per task class ([070](070-tool-selection.md) §2), per autonomy mode
  and per surface; a survival number is
  not a quality score: code can survive because it was never touched. It is
  always read together with corrections
  ([053](053-misalignment-taxonomy.md)) and verification evidence
  ([050](050-stop-conditions.md)).
- A horizon that has not elapsed is `pending`, never success.

### 3. Security delta

- Run the repository's configured static analysis, secret scan and dependency
  audit on agent-authored and human-authored changes over the same period, and
  record findings **introduced** vs. pre-existing, with severity and reachability
  ([036](036-agent-as-attack-surface.md)).
- Compare the delta ratio, not only the absolute count; a new critical/high
  **CONFIRMED** finding ([092](092-security-finding-gate.md) §2) blocks like any
  other gate ([013](013-permissions-and-approvals.md),
  [033](033-merge-gate.md)); a static or advisory pattern hit without a
  CONFIRMED record is NEEDS_VALIDATION, never blocking
  ([092](092-security-finding-gate.md) §2). The security delta is a required
  check in the gate manifest ([033](033-merge-gate.md) §1), with `failed`,
  `unknown` or `unavailable` blocking.
- **Pre-merge gate and post-merge delta are different measures.** The
  pre-merge gate blocks a CONFIRMED critical/high finding on the change; it
  applies identically to agent-authored and human-authored changes. The
  post-merge delta is measured with the same scanner and rules on both
  baselines, counting attempted introductions per KLOC at review time (gate
  findings, including fixed ones), medium/low findings that survive, gate
  overrides, and newly discovered advisories evaluated retroactively on the
  surviving lines — so the ratio is not skewed by one side having a gate.
- Scanner unavailable or not configured: the delta is `unknown`, never zero.

### 4. Per-autonomy-mode reporting

- Assisted, supervised and autonomous work
  ([046](046-agent-limits.md)) are reported separately: "vibe coding" and
  human-written work are different products, and an average across them hides
  both.
- Per-mode survival, security delta, corrections and verification rates are the
  input to the autonomy-level decision — a mode with poor outcomes is not
  expanded.

### 5. Reporting

- The weekly report carries the outcome vector: survival per horizon, security
  delta, corrections and verification pass rate — counts and dates, no composite
  score and no benchmark-parity claim ([022](022-measuring-real-benefit.md)).
- A regression in survival or security delta triggers a design check in the
  weekly review, the same way a failing gate does
  ([014](014-logging-and-weekly-review.md) §4).

### 6. Failure behaviour

- Missing attribution: exclude the change from survival claims and report the
  gap; never infer authorship.
- Missing scan or audit: report `unknown`; do not treat absence of findings as
  absence of risk.
- Sample too small: say "no data"; do not generalize from a few commits.
- Survival windows not elapsed: `pending`; the report shows the incomplete
  horizon explicitly.

### 7. Boundary

v1: authorship attribution, survival at defined horizons, security delta
comparing agent-authored and human-authored changes, per-autonomy-mode
reporting. No learned quality score, no claim that survival equals
correctness, and no cross-user comparison.

## Rationale

- The user's commit is the strongest available signal of usefulness; measuring
  it moves the system from "the agent said done" to "the work was kept".
- The security delta is the part of the outcome the agent's own checks miss:
  green tests say nothing about introduced vulnerabilities.
- Bimodal usage means one aggregate number would be meaningless; autonomy mode
  is the correct partition ([046](046-agent-limits.md)).
- A survival metric with its limitation stated is honest; a survival score
  presented as quality would be exactly the kind of false confidence
  [022](022-measuring-real-benefit.md) forbids.
- Attribution is also what makes pushback analysis possible: a correction can be
  tied to the lines and the session that produced them
  ([053](053-misalignment-taxonomy.md)).
