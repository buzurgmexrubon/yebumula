# Problem 094 — Debugging is a loop, not a patch

Status: accepted
Date: 2026-12-12

## Problem

A failure with an unknown cause invites the cheapest visible move: change
something, rerun, and keep whatever makes the error text disappear. The rule
set fixes the surrounding pieces — an attempt ledger with a hypothesis and a
verdict ([001](001-evidence-and-stopping.md) §2), diagnosis before retry (§3),
the escalation ladder (§5), an acceptance predicate
([050](050-stop-conditions.md) §1), and tests that cannot be gamed
([030](030-test-gaming.md)) — but it has no **debug procedure**: what to do
between "something is wrong" and "the attempt ledger has a verdict".

Without it the failures are predictable. There is no failing check before the
edit, so "it works now" means "this run happened to pass". The test case is
never minimised, so the fix is aimed at a ten-step scenario while the defect is
in step two. Hypotheses are never written down, so each attempt tests a new
guess instead of the most likely one. Several variables change per attempt, so
no observation can be attributed. Nothing says when to abandon a hypothesis,
so a plausible one is patched ten times. The session ends with tagged debug
logs in the diff and a status of "fixed" that was never re-run.

What is missing is a bounded debug loop: a deterministic reproduction, a
minimised case, ranked hypotheses, one variable per experiment, a per-hypothesis
stop rule, cleanup, and a final status the kernel sets from a re-run.

## Solution

### 1. A failing check before any edit

- A debug task starts with a **repro record**: the exact command, the input or
  fixture, the environment (commit, tool and dependency versions, seed, clock,
  network state), the expected result, the observed result and the exit code.
  The check is run before the first edit and must fail; a repro that cannot be
  made to fail is not a repro.
- The check is deterministic: same input, same command, same result. A flaky
  failure is made deterministic first — fix the seed, the clock, the ordering,
  or the network source — or looped enough times to measure a failure rate,
  which is recorded as the baseline. An unbounded "sometimes fails" is not a
  starting point.
- A failure that cannot be reproduced is a result, not a reason to guess: the
  report gives the conditions, the status is `unverified` (§7), and no
  speculative fix is applied. A regression may be narrowed with
  `git bisect run <check>`; the bisect result is recorded like any experiment.
- The repro record is the input to every later step and becomes the regression
  test of §6; it is not a scratch script that disappears with the session.

### 2. Minimise before diagnosing

- Cut the input, the steps and the dependencies one at a time, keeping the
  failure: remove an element, rerun the check, and keep the removal only while
  the check still fails. Stop when every remaining removal makes it pass.
- The minimal case goes in the record with what was removed. A fix aimed at the
  minimal case is aimed at the defect; a fix aimed at the original scenario is
  aimed at its surroundings.

### 3. Ranked hypotheses, each falsifiable

- Write **3–5 hypotheses**, ranked by the evidence at hand — the last change,
  the log line, the stack trace, the failing assertion — not by how easy each
  one is to test.
- Each hypothesis names the observation that would support it, the observation
  that would reject it, and its cost. Fewer than three plausible hypotheses is
  stated with the reason; "no idea" is a hypothesis to test, not a licence to
  edit.
- The list and its order go in the attempt ledger
  ([001](001-evidence-and-stopping.md) §2), which is what makes two attempts
  comparable instead of two guesses.

### 4. One variable per experiment

- An experiment changes **one variable**: one code path, one input, one
  configuration value, one dependency version. Several changes at once produce
  an observation no hypothesis can own.
- Temporary instrumentation carries one unique prefix per debug task, for
  example `DBG-<task>-<n>`, so it can be found and removed wholesale (§6). Each
  experiment records the hypothesis, the change, the command, the observation
  and the verdict — supported, rejected or inconclusive
  ([001](001-evidence-and-stopping.md) §2).
- An edit without a prediction is not an experiment; it is the guessing the
  ledger exists to prevent.

### 5. Stop per hypothesis, then per layer

- **Two failed attempts on the same hypothesis reject it**: move to the next
  ranked hypothesis, and do not patch the same one again. The kernel counts the
  attempts per hypothesis; the count is not the model's recollection.
- When every hypothesis is rejected or inconclusive, the failure is no longer
  local: change the layer — the solution, the diagnosis, the assumptions or the
  environment, the order or timing — then re-plan, then stop
  ([001](001-evidence-and-stopping.md) §3, §5,
  [050](050-stop-conditions.md) §4). Continuing to edit after the stop is the
  failure the rule prevents.
- Stopping reports what was tried, what was observed, which hypotheses remain
  and the next options; it is a result, not a failure
  ([001](001-evidence-and-stopping.md) §5).

### 6. The fix is proven by the repro

- The repro becomes a regression test: it fails before the fix, passes after
  it, and runs in the suite from then on
  ([030](030-test-gaming.md) §2).
- The fix goes through the normal gates — plan, review, tests — and follows
  the owning module's pattern rather than a local special case
  ([040](040-surgical-scope.md), [056](056-architecture-integrity.md) §2).
- Green means the full suite, lint and typecheck ran and passed. A test that
  had to change is shown with its diff and the reason; skipping, loosening or
  deleting a test to get green is a test-gaming defect
  ([030](030-test-gaming.md)), not a fix.

### 7. Cleanup and one final status

- **Cleanup is part of done.** Grep the instrumentation prefix, remove every
  tagged log and temporary file, and confirm the grep is empty; the report
  states the grep command and its empty result. A tagged log left in the diff
  is a recorded defect ([040](040-surgical-scope.md) §2).
- The task ends with exactly one status, set by the kernel from the runs, not
  by the model's prose:
  - **verified** — the repro passes and the suite, lint and typecheck are green,
    with the command output attached;
  - **partial** — some of the acceptance checks pass, the rest are named;
  - **failed** — the repro still fails;
  - **unverified** — the fix was not re-run, or the failure could not be
    reproduced (§1).
- "Fixed" without a re-run is `unverified`, never a completion
  ([050](050-stop-conditions.md) §1, [002](002-proof-of-work.md) §2).

### 8. Failure behaviour

- The repro cannot run — missing environment, access or dependency: the task is
  blocked and the missing piece is named; no speculative edit is made
  ([050](050-stop-conditions.md) §4).
- The repro does not fail after all: the premise is wrong — either the failure
  is elsewhere or the check is not the failing one; report and re-scope
  ([039](039-clarification-protocol.md)).
- Flaky failure without a measured rate: report the observed rate over a stated
  number of runs; do not present a single pass as evidence.
- Two attempts on the same hypothesis: reject it and move on; the kernel
  records the rejection, and a re-open of the same hypothesis needs new
  evidence.
- The stop rule fires with work remaining: the report lists the untested
  hypotheses and asks which one to try next; silent extra attempts are not
  allowed.

### 9. Boundary

v1: the repro record, minimisation, 3–5 ranked hypotheses, one-variable
experiments, the two-attempt stop, the regression test from the repro, the
cleanup check and the four-status report. No profiler, no production debugging,
no automatic delta-debugger and no learned triage; `git bisect run` is the only
automated narrowing, and its output is recorded like any experiment. A security
finding found while debugging goes through
[092](092-security-finding-gate.md); an audit that needs a method is
[093](093-security-audit-coverage.md).

## Rationale

- A failing check is what makes "fixed" falsifiable: without it the only
  evidence is that the error text changed, which is equally true of a moved
  exception.
- Minimisation is where most debugging time is saved: a minimal case names the
  defect, and a fix for it is small enough to review.
- Ranking and one variable per experiment turn attempts into evidence;
  unranked guesses produce a ledger of unrelated edits.
- A numeric stop per hypothesis is what stops the plausible-but-wrong
  hypothesis from consuming the task; the layer change is the escape hatch
  that still leaves a record.
- The cleanup check and the kernel-set status close the two cosmetic failure
  modes: debug residue in the diff and a confident "fixed".
