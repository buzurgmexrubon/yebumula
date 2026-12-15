# Problem 001 — Evidence, diagnosis, and when to stop

Status: accepted (core policy)
Date: 2026-12-10
Amended: 2026-12-11 — a post-edit parse check is evidence of syntax, not behaviour (§4)
Amended: 2026-12-12 — K default and override rule (§5); defaults are calibrated from measured use (§6)
Amended: 2026-12-15 — checker table and a recorded no-checker gap; the check reads an atomically committed state (§4, with 050, 067, 075, 014)

## Problem

A solution that worked elsewhere is not proof that it will work here. A medicine
that cured one patient may fail another; cooking the same recipe 1:1 does not
guarantee the same dish. The difference can be in the diagnosis, the direction,
the environment, the place or the time. Two questions follow:

1. **Where to stop?** Resources are finite (time, money, tokens). Stopping is
   necessary, but stopping too early and stopping too late are both costly.
2. **What proves that we are on the right path?**

The answer must not be "it won't work because it did not work for someone else",
and not "it will work because it worked". It must be: under which conditions did
it work, have we verified those conditions, and what evidence would falsify our
hypothesis.

## Solution

A core decision policy, enforced in code at decision boundaries — task start,
attempt end, repeated failure, stop — not as prompt advice.

### 1. Task contract

Before work starts, record:

- the goal;
- success criteria — observable and independently checkable (a test passes, exit
  code 0, the expected file or diff exists, a measurement reaches a threshold);
- budgets: steps, wall-clock time, tokens, money;
- stop conditions (section 5).

### 2. Attempt ledger

Every attempt records: hypothesis, predicted observation, observed result,
verdict (supported / rejected / inconclusive). Entries go to the append-only
session log, which is also the source for resume and replay. The **first
attempt's minimum record** (hypothesis, predicted observation, observed result,
verdict) is always captured before deciding whether to retry; the fuller ledger
fields and per-attempt detail are mandatory from the first retry and for hard
tasks. Each effect the attempt dispatches is preceded by its intent record with
an operation id ([075](075-tool-failures.md) §3); an attempt that crashes leaves
unmatched intents to reconcile before resume.

### 3. Diagnosis before retry

If the same failure signature appears again, the next attempt must change the
**layer**, not the parameters:

1. the solution (the approach is wrong);
2. the diagnosis or the decomposition of the problem is wrong;
3. the assumptions or the environment are wrong (version, place, time);
4. the order or timing is wrong.

**Exact counter relationship.** Let `n` be the count of consecutive attempts on
one failure signature that produced no new external evidence (new evidence
resets `n` to 0). Every retry after `n ≥ 1` requires a layer change. When
`n = 2` and `K > 2`, the failure is strategic: return to the planner and
re-plan instead of continuing local repairs ([047](047-planning-gate.md)). The
task stops when `n` reaches `K` — the K-th consecutive no-new-evidence attempt
on that signature (§5). So for `K = 1` the first no-evidence failure stops; for
`K = 2` the second stops instead of re-planning; for `K = 3` the ladder is
attempt 1 → layer change (attempt 2) → re-plan (attempt 3) → stop; for `K > 3`
attempts after re-plan each still require a changed layer/hypothesis and stop at
`n = K`. Repeating the same attempt is not retrying, it is repeating the same
assumption.

### 4. Progress and falsification

Before each attempt: "what result would reject this hypothesis?" If there is no
answer, it is a guess, not an experiment. Progress is measured by external
signals (tests, exit codes, file diffs, measurements), never by the model's own
assessment.

**After each edit, a parse check runs.** The kernel runs the cheapest syntax or
parse check for the file's type — the compiler or interpreter's parse mode, a
formatter's parse-only pass, the language server's diagnostics, or a built-in
parser for a common data/config/markup format — and logs the result with the
check fields of [050](050-stop-conditions.md) §2. It is not a verification
attempt: it does not enter the attempt ledger (§2), it does not feed the
no-new-evidence counter (§5), and it never satisfies a success criterion. It
proves that the file *parses*, never that it *behaves* — a prerequisite for the
next step, not evidence of completion. A failed parse is fed back as the input
of the next step; the edit is not rolled back, because the feedback is cheaper
to act on than a rewrite.

- **Checker selection is the kernel's, from a declared, versioned table.** The
  table maps a file type to its cheapest checker and is pinned like a check
  definition; the model cannot choose, edit or waive it, and a change to it is
  an approved configuration change, not a model decision
  ([050](050-stop-conditions.md) §1). The table covers every supported source
  language and the common text/config/markup formats; `yebumula doctor` probes
  each declared checker before work starts and reports a missing or broken
  toolchain with the exact fix ([018](018-implementation-language.md) §4). A
  declared checker that cannot run (missing dependency, crash, unreadable
  config) blocks the next effectful step and is reported, never "allowed
  because the check could not run" ([087](087-enforcement-accuracy.md) §4).
- **The check reads a committed state, never a partial write.** A local edit
  commits atomically — a temp file in the target directory, fsync, then rename
  over the target, preserving mode — or, where the storage backend cannot do an
  atomic compare-and-swap, is staged and applied through the kernel git service
  ([075](075-tool-failures.md) §3, [067](067-stale-context.md) §5). The check
  runs after the edit's outcome record and against the recorded code-state
  hash; if the file changes before the result is recorded, the result is
  invalidated and the check re-runs on the current content
  ([050](050-stop-conditions.md) §2). Its timeout is bounded by the remaining
  task budget (§6).
- **A missing checker is a recorded gap, not a way around the check.** Only a
  file type with no entry in the table is skipped, and that skip is reported,
  never silent: binary/media types are recorded `not_applicable`, unknown text
  types `missing`. A `missing` skip is a missing-capability occurrence with the
  task id, the file type and what was done instead
  ([031](031-audit-trail.md) §1); the weekly report counts skips by file type
  and the late syntax failures they caused at build/test, and a file type that
  is `missing` in two recorded tasks is added to the table — the same
  repeated-need threshold as [077](077-extensions.md) §1. A skip never counts
  as evidence and never weakens an acceptance check: if the contract's required
  check needs that file to parse and no checker exists, the check is
  `unavailable` and the task is blocked, not done
  ([050](050-stop-conditions.md) §4). The model cannot select a type or path to
  skip a check, and renaming a file does not move a required check off it. The
  parse check is the cheapest place to catch a syntax error; a skip moves its
  detection to build, test or review and costs extra attempts, tokens and
  wall-clock time, so the table is maximized rather than left sparse.

### 5. Stop rules

Stop when:

1. the success criteria are met;
2. the budget is exhausted;
3. K consecutive attempts produce no new evidence;
4. the same action repeats (loop detection);
5. approval is denied or the risk threshold is exceeded.

The no-new-evidence counter is kept per failure signature; a strategic failure
(wrong plan or decomposition) escalates to re-planning (§3) before the counter
runs out. The stop fires when `n` (consecutive no-new-evidence attempts on one
signature, §3) reaches K. K has a config default (3). A task contract may set a
different K for that task; the user or a task template sets it before the task
starts and records the reason. The model never sets, raises or resets K mid-run.

On stop, report: the partial result, what was tried, what remains unknown, and
the available options. Stopping is a feature, not a failure.

### 6. Budget defaults

Defaults live in config (for example 50 steps and 30 minutes per task); the user
can override them per task. The model does not choose its own budget.

Defaults are provisional starting values. The weekly review
([014](014-logging-and-weekly-review.md) §4–§5) measures actual usage and
outcomes, and [022](022-measuring-real-benefit.md) measures real benefit; when
enough data exists, the measured value becomes the new default **only through an
explicit, versioned config change approved by the user** — never by silent
auto-tuning. This applies to every default in the system (budgets, K,
thresholds, caps), not only this section.

### Boundaries

The policy applies at task and attempt granularity, not at every token. The one
per-edit action is the parse check (§4): cheap, outside the attempt ledger and
attempt count, **but charged to the task budget** — its elapsed time and any
billable cost count against the task's wall-clock/token/money budget, and each
check has a timeout bounded by the remaining task budget, so a mandatory parse
check cannot defeat the stop rules. A one-step task still captures the minimum
first-attempt record (§2); the full ledger is populated on retries and hard
tasks. Otherwise the system becomes slow and expensive.

## Rationale

- It matches the project's research mode: hypothesis → cheapest experiment →
  result → decision; no experiment, no conclusion.
- Analogies and prior solutions are priors, not proof; the conditions under
  which they worked must be verified.
- A partial result with an honest report is better than an unbounded loop that
  spends resources without producing evidence.
