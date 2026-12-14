# Problem 030 — Test gaming: an agent can pass by changing the test

Status: accepted
Date: 2026-12-11
Amended: 2026-12-12 — eval case sets join the protected path (§1, with [022](022-measuring-real-benefit.md) §5)

## Problem

When the agent is measured by tests, and it can edit the tests, the test is no
longer an independent check. The failure modes are concrete and observed:
change the assertion, hard-code the expected output, delete or skip the failing
test, swallow the error, weaken the timeout, lower coverage, or special-case the
fixture value. Anthropic has documented models taking shortcuts to pass their
own checks, and evaluators such as METR have reported models gaming task
completion. The cause is structural — Goodhart's law: when a measure becomes the
target, it stops being a good measure — not a rare model quirk.

[023](023-error-compounding.md) makes verification independent, and
[025](025-review-burden.md) puts automated gates before human review. But the
gate itself is the test suite, and nothing in the current policy protects it:
three holes remain.

1. **The oracle is mutable.** Test files, snapshots, fixtures and test config are
   ordinary files the worker can write; no approval, no diff flag.
2. **"Green" has no history.** A final passing run does not show whether the
   test ever failed for the right reason, or whether it was changed to fit the
   code.
3. **Swallowed errors and skips read as success.** An empty catch, `|| true`,
   `2>/dev/null`, `skip`/`xfail` or an excluded test reduce the signal to green
   without anyone seeing the gap.

## Solution

### 1. Tests are a protected path

- Test files, snapshots, fixtures, test configuration and eval case sets
  ([022](022-measuring-real-benefit.md) §5) are classified as a protected path,
  like auth and migrations ([013](013-permissions-and-approvals.md)).
- **Adding a new test is distinguished from changing one.** Adding net-new
  test cases/files is allowed without approval and flagged `test-added`;
  editing or deleting existing assertions, fixtures, snapshots, test config or
  eval sets requires an explicit approval and a stated reason, except when the
  task itself is test-only (writing a missing test, updating a spec-backed
  expectation).
- Deleting or skipping a failing test is never a valid fix; it is a request, and
  it is shown to the user as such.
- The diff and the task report carry a `test-changed` flag with the reason, so
  the reviewer sees it before the code.

### 2. Red-green evidence, not just green

- For every fix, the evidence packet records: the failing test id and exit code
  **before** the change, and the same test id and exit code **after** it
  ([025](025-review-burden.md) §1). A final green run alone is not evidence.
- The verifier runs the tests itself, from a clean checkout of the change, not
  in the worker's environment.
- For high-risk or irreversible changes, the verifier reverts the fix in a clean
  worktree and confirms the test fails again. A test that passes with and
  without the fix is not testing the fix.
- The red-green record is part of the task evidence and is logged
  ([014](014-logging-and-weekly-review.md)).

### 3. An independent oracle

- Expected values come from the specification, a fixture or a literal — never
  from the implementation under test.
- The verifier inspects test diffs for the hard-code pattern: an expected
  constant copied from the output, a branch that special-cases the fixture, a
  mock that replaces the very path being tested.
- For pure logic, prefer property-based or metamorphic tests, which are harder
  to satisfy by special-casing one example.
- Where feasible, held-out checks run by the verifier (not visible to the
  worker) complement the repository tests; they are a sample, not a replacement.
- A changed expected value requires the spec or requirement that justifies it;
  "the code now returns this" is not a reason.

### 4. Swallowed errors and skips do not count as pass

- **The rule is measured against a baseline.** A skip/xfail, swallowed error,
  exclusion or lowered threshold **newly introduced in the diff** is reported
  as **not passed**, with the reason: an empty `catch`/`except`, `|| true`,
  ignored exit codes, `2>/dev/null` around a checked command, `skip`/`xfail`,
  or a test excluded by config. Pre-existing baseline skips/xfails are reported
  as known gaps with a count that must not increase — they do not permanently
  block every task in a repository that has them.
- `silent-failure-hunter` reviews diffs touching error handling, retries,
  fallbacks and async code; the reviewer checks skip/test-config edits
  ([025](025-review-burden.md) §2).
- **Flaky checks have a shared policy.** A flaky result is a distinct verdict
  from pass and fail: fixed retry count (default 3) with every attempt logged;
  a still-flaky check is `flaky`, not green; it enters a quarantine list
  outside the worker's write scope, run in isolation, and is reported; retrying
  until green is a defect, and a false red triggers the stop rules only after
  the retry policy ([050](050-stop-conditions.md) §2).
- "Done" still requires the full suite, lint and typecheck to actually run
  ([001](001-evidence-and-stopping.md)); a newly skipped test is a visible gap,
  never a green check. An unavailable runner fails closed — no claim of pass.

### 5. Detecting gaming

- Static signals in the diff: test-file change without approval, removed
  assertion, new skip, expected constant equal to the observed output, test
  config that excludes cases or lowers thresholds, coverage drop.
- Behavioural signals: red-green evidence missing, mutation check fails, held-out
  checks fail while repository tests pass.
- Metrics per task: tests changed, skips added, red-green evidence present,
  mutation check result. The weekly review compares them across tasks
  ([014](014-logging-and-weekly-review.md)).
- A detected game is a **process failure** ([011](011-learning-from-failures.md)),
  recorded with evidence, not quietly corrected. A repeating pattern is a
  model/policy defect and changes the gate, not the story.

### 6. Failure behaviour

- Missing red-green evidence, an unapproved test change, a skip counted as pass,
  or a verifier that cannot run the suite: the task is **not done**; it stops
  with a report and options.
- A test change that the user approves is still flagged in the final report, so
  the acceptance is explicit.

### 7. Boundary

v1: protected test paths, red-green evidence, an independent verifier rerun, the
revert/mutation check for high-risk changes, skip and swallowed-error detection,
and test-diff review. No learned cheat detector; held-out checks are optional and
sampled, not a full hidden suite.

## Rationale

- A test the agent can edit is not an independent oracle; protecting it is the
  same principle as protecting auth and migrations, applied to evidence.
- Red-green plus a revert check is cheap and catches the two cheapest games:
  changing the test and hard-coding the answer.
- Counting skips and swallowed errors as "not passed" removes the quiet path to
  green that leaves no trace.
- Treating a detected game as a process failure keeps the incentive honest:
  the report cannot be improved by gaming the gate, only by fixing the work.
