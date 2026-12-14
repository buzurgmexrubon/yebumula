# Problem 094 — Debugging is a loop, not a patch

Status: accepted
Date: 2026-12-12

## Problem

A failure with an unknown cause invites the cheapest visible move: change
something, rerun, and keep whatever makes the error text disappear. The corpus
has the surrounding pieces — reproducing is the first task when a request says
"fix" ([028](028-acceptance-criteria.md) §2); every attempt records a
hypothesis and a verdict ([001](001-evidence-and-stopping.md) §2); a repeated
failure signature forces a layer change (§3); stop rules bound the loop (§5);
the browser verifier gets one reproduction per bug and a stop cap
([079](079-browser-agents.md) §5); done is a kernel predicate over the
acceptance checks ([050](050-stop-conditions.md) §1). It has no **debug
procedure**: what to do between "something is wrong" and "the attempt ledger
has a verdict".

Without it the failures are predictable. There is no failing check before the
edit, so "it works now" means "this run happened to pass". The test case is
never minimised, so the fix is aimed at a ten-step scenario while the defect is
in step two. Hypotheses are never written down, so each attempt tests a new
guess instead of the most likely one. Several variables change per attempt, so
no observation can be attributed. Nothing says when to abandon a hypothesis,
so a plausible one is patched ten times. The session ends with tagged debug
logs in the diff and a "fixed" that was never re-run.

This document adds the method around those rules: a deterministic repro record,
minimisation, ranked hypotheses with kernel ids, one variable per experiment,
the composition of the per-hypothesis and per-signature counters, and a cleanup
check the kernel runs. It replaces no existing rule; it says how the loop is
driven.

## Solution

### 1. A failing check before any edit

- A debug task starts with a **repro record**: the evidence bundle of
  [002](002-proof-of-work.md) §3 — criterion and expected result, exact command,
  exit code and output digest, timestamp, artifact hashes, the code state
  (commit and working-tree hash, [050](050-stop-conditions.md) §2) — plus the
  inputs, the fixture hashes (this record), the seed, the clock source and the
  network state. It is run before the first edit and must fail.
- **Deterministic** means: same input, same command, same code state, same
  result. A factor the run does not control (seed, clock, locale, ordering,
  network) is either pinned in the record or treated as a variable of the
  failure.
- A flaky failure is bounded first: the check is looped **N times** (default 20,
  in config) and the failure count is recorded as the baseline. Pinning a factor
  that makes the failure deterministic is part of the repro; pinning one that
  makes the failure disappear marks that factor as a variable the repro must
  control, and the check is not a repro until it fails deterministically. A
  rate-only repro becomes a repeated-run check — N runs, at least the recorded
  number failing. It cannot serve as the deterministic CI regression test of
  §6; it is accepted statistically there and runs as a scheduled check when its
  runtime does not fit CI.
- A regression is narrowed with `git bisect run <check>`, which runs the check
  on historical checkouts through the policy gate, sandbox and timeout of
  [002](002-proof-of-work.md) §6; the bisect result is recorded like any
  experiment. A bisect wrapper classifies each checkout: **bad** only when the
  target failure is observed, **good** only when the check completes and
  passes, **untestable** (exit code 125, skipped) when a build fails or the
  result cannot be classified — never treating a broken historical build as
  containing the bug. Trustworthy good and bad endpoints are required; if
  skipped commits prevent isolation, the range is reported as ambiguous.
- A failure that cannot be reproduced is a result: the task is blocked with the
  missing access named ([002](002-proof-of-work.md) §4,
  [050](050-stop-conditions.md) §4) or parked with the conditions, the root
  cause stays unverified ([024](024-epistemic-status.md) §1), and no
  speculative fix is applied.
- The repro record is the input to every later step and becomes the regression
  test of §6; it is not a scratch script that disappears with the session.

### 2. Minimise before diagnosing

- Cut the input, the steps and the dependencies one at a time, keeping the
  failure. Each removal trial is a record: the element removed, the command, the
  result (fails / passes) and whether it was kept. Stop when every remaining
  removal makes the check pass.
- The minimal case goes in the record with the trials that produced it. "Every
  remaining removal makes it pass" is a claim a reader can check against the
  trials; a fix aimed at the minimal case is aimed at the defect.

### 3. Ranked hypotheses, each falsifiable

- The attempt ledger ([001](001-evidence-and-stopping.md) §2) holds **at least
  three hypotheses**, each with a kernel id (`H1`, `H2`, …): the claim, the
  observation that would support it, the observation that would reject it, and
  its cost. They are ranked by the evidence at hand — the last change, the log
  line, the stack trace, the failing assertion — not by how easy each one is to
  test.
- A single hypothesis is allowed only when minimisation has already isolated
  the cause, with a recorded one-hypothesis waiver naming that evidence.
- "No idea" is a hypothesis to test — instrument the boundary and observe — not
  a licence to edit.

### 4. One variable per experiment

- An experiment is one attempt-ledger entry with a kernel id, the hypothesis id,
  the **predicted observation**, the single change, the command, the
  kernel-recorded result and the verdict — supported, rejected or inconclusive
  ([001](001-evidence-and-stopping.md) §2). It changes one variable: one code
  path, one input, one configuration value, one dependency version.
- Temporary instrumentation carries the kernel task id as its prefix, for
  example `DBG-<task-id>-<n>`, so it can be found and removed wholesale (§7).
  Instrumentation logs no secret and is redacted at write time
  ([031](031-audit-trail.md) §4,
  [014](014-logging-and-weekly-review.md) §2).
- An edit without a prediction is not an experiment; it is the guessing the
  ledger exists to prevent.

### 5. Stop per hypothesis, then per signature

- The kernel counts attempts per hypothesis; an attempt is counted when its
  verdict is **rejected or inconclusive**. Two attempts on the same hypothesis
  reject that hypothesis: advance to the next ranked one; this rejection alone
  does not stop the loop.
- The loop stops only when **all ranked hypotheses are exhausted**, the
  per-signature no-new-evidence counter of
  [001](001-evidence-and-stopping.md) §5 fires (a repeated failure signature
  forces the layer change of [001](001-evidence-and-stopping.md) §3 regardless
  of the hypothesis list), or the global budget is spent. The same failure is
  not retried under a new hypothesis number.
- Re-opening a rejected hypothesis needs a recorded user decision and new
  evidence; the decision is logged with the task, so the count cannot reset
  silently.
- When the loop stops, the failure is no longer local: change the layer — the
  solution, the diagnosis, the assumptions or the environment, the order or
  timing — then re-plan, then stop ([001](001-evidence-and-stopping.md) §3,
  [050](050-stop-conditions.md) §4). Continuing to edit after the stop is the
  failure the rule prevents.
- Stopping reports what was tried, what was observed, which hypotheses remain
  and the next options; it is a result, not a failure
  ([001](001-evidence-and-stopping.md) §5).

### 6. The fix is proven by the repro

- The repro becomes a regression test. The evidence packet records the failing
  test id and exit code *before* the change and the same id and exit code
  *after* it — red-green, not just green ([030](030-test-gaming.md) §2).
- Test files are a protected path: adding a **new** regression test (or a new
  test case) from this repro record is permitted inside a debug task without
  the `test-changed` approval gate (it carries the `test-added` flag); approval
  is reserved for modifying or deleting **existing** test assertions,
  fixtures or config — except a spec-backed expectation
  ([030](030-test-gaming.md) §1). Skipping, loosening or deleting a test to
  get green is a test-gaming defect, not a fix.
- The verifier runs the checks itself from a clean checkout
  ([030](030-test-gaming.md) §2, [050](050-stop-conditions.md) §2); done needs
  every required check of the task class ([070](070-tool-selection.md) §2)
  green at the current code state, or a
  live waiver ([050](050-stop-conditions.md) §1).
- A defect with no deterministic trigger is accepted statistically: the baseline
  rate p is measured over N₀ runs, then the fix runs N₁ = ceil(ln 0.05 / ln(1 −
  p)) times with zero failures, so the false-pass chance stays below 5%. The
  record states p, N₀ and N₁; a smaller sample does not clear the defect and
  leaves the task parked ([072](072-task-lifecycle.md) §2).
- The fix follows the owning module's pattern rather than a local special case
  ([040](040-surgical-scope.md), [056](056-architecture-integrity.md) §2).

### 7. Cleanup and the recorded outcome

- **Cleanup is part of done.** The kernel greps the instrumentation prefix over
  the working tree, the staged diff and untracked files, removes every tagged
  log and temporary file, and records the empty result; a tagged log left in the
  diff is a changed line that traces to no acceptance check
  ([040](040-surgical-scope.md) §1).
- The **task state** is the one lifecycle of
  [072](072-task-lifecycle.md) §2, which merged the earlier state machines of
  [038](038-work-in-progress.md) §1 and [002](002-proof-of-work.md) §4 (D93);
  done is [050](050-stop-conditions.md) §1's predicate. A fix that was not
  re-run is never done.
- The **root cause** is a separate claim with a status from
  [024](024-epistemic-status.md) §1: `verified` only by a kernel-recorded check
  that the predicted observation occurred, **and** the verification record
  explains how the observed result distinguishes the claimed cause from the
  plausible alternatives (for example a broad workaround suppressing the
  symptom is not proof of the cause); if the evidence only shows that the fix
  works while the cause could be another explanation, the task may be `done`
  with the root cause left `unverified`. `unverified` also when the failure was
  not reproduced or the fix was not re-run. The report states the task state,
  the root-cause status and what was tried, so "fixed" is never a state the
  model writes.

### 8. Failure behaviour

- The repro cannot run — missing environment, access or dependency: the task is
  blocked and the missing piece is named; no speculative edit is made
  ([002](002-proof-of-work.md) §4, [050](050-stop-conditions.md) §4).
- The repro does not fail after all: the premise is wrong — either the failure
  is elsewhere or the check is not the failing one; re-scope per
  [001](001-evidence-and-stopping.md) §3, and ask when a missing fact decides it
  ([039](039-clarification-protocol.md) §1).
- Flaky failure without a measured rate: report the rate over N runs and the
  config that set N; a single pass is not evidence.
- Two attempts on the same hypothesis: reject that hypothesis and advance to
  the next ranked one (not a loop stop); a re-open needs the recorded user
  decision of §5.
- The loop stops with work remaining only when all hypotheses are exhausted,
  the per-signature no-new-evidence counter of
  [001](001-evidence-and-stopping.md) §5 fires, or the global budget is spent:
  the report names which one, lists the untested hypotheses, and takes only a
  user-approved next step.

### 9. Boundary

v1: the repro record, minimisation with recorded trials, at least three ranked
hypotheses, one-variable experiments with kernel ids, the composed stop rules,
red-green evidence, the kernel cleanup check and the separate root-cause
status. No profiler, no production debugging, no automatic delta-debugger and
no learned triage; `git bisect run` is the only automated narrowing, and it runs
under the sandbox of §1. A security finding found while debugging goes through
[092](092-security-finding-gate.md); an audit that needs a method is
[093](093-security-audit-coverage.md).

## Rationale

- A failing check is what makes "fixed" falsifiable: without it the only
  evidence is that the error text changed, which is equally true of a moved
  exception.
- Minimisation is where most debugging time is saved: a minimal case names the
  defect, and a fix for it is small enough to review.
- Ranked, kernel-numbered hypotheses and one variable per experiment turn
  attempts into evidence; unranked guesses produce a ledger of unrelated edits,
  and a model-owned count can reset itself.
- Composing the per-hypothesis count with the per-signature counter keeps the
  strictest existing rule in force; the layer change is the escape hatch that
  still leaves a record.
- The kernel-run cleanup check and the separate root-cause status close the two
  cosmetic failure modes: debug residue in the diff and a confident "fixed".
