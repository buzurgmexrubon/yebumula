# Problem 074 — Performance is invisible: "it works" without a measured budget

Status: accepted
Date: 2026-12-11

## Problem

"Done" currently means correct, not affordable to operate. An agent can deliver a
feature whose tests pass and which is quadratic in the input size, keeps the
whole dataset in memory, opens a connection per request, or recomputes a list on
every keystroke. The tests ran on ten rows; production has a million. The reverse
failure is just as common: a change adds a cache, a queue, an index or a worker
pool with no stated requirement — speculative optimization that adds failure
modes (staleness, ordering, concurrency) to a path that had no measured problem.

The design touches parts: [028](028-acceptance-criteria.md) §2 translates
"optimize" into a metric and §1 requires measurable acceptance criteria;
[010](010-recommendation-and-decision.md) §3 includes expected load and
proportionality in the fixed rubric; [050](050-stop-conditions.md) requires
evidence at the current state; [033](033-merge-gate.md) gates the merge;
[071](071-test-environment-mismatch.md) fixes test-environment fidelity;
[059](059-cost-runaway.md) bounds the agent's own spend, not the product's. What
is missing is the **performance contract**: which metric, what threshold, measured
how, against what load — and the rule that an unmeasured performance claim is
unverified, not accepted.

## Solution

### 1. Performance is part of the task contract on critical paths

- For task classes ([070](070-tool-selection.md) §2) that touch a
  performance-critical path — defined by concrete criteria, not by category:
  a request rate above a configured threshold, an unbounded or large dataset
  (above a configured cardinality), a blocking startup or render path, or an
  explicit user SLA — the contract names the metric (latency p50/p95, memory,
  throughput, resource cost), the threshold, the measurement method (benchmark
  command, dataset, environment) and the load model
  ([028](028-acceptance-criteria.md) §1–2). Routine low-traffic code is not
  critical and gets no full benchmark.
- The threshold comes from the expected load: the request rate, data volume or
  user count the system must serve, plus headroom
  ([010](010-recommendation-and-decision.md) §3 — expected load is a rubric
  item).
- "Make it fast" is not a contract. If the user cannot name a metric,
  [028](028-acceptance-criteria.md) §3 applies: propose one threshold and confirm
  it, rather than optimizing blindly.

### 2. Measure before and after; no baseline means unverified

- A performance-critical change measures the current state first (baseline) and
  the changed state after, with the same benchmark, dataset and environment.
- A single run is not a benchmark: repeat, report the distribution (p50/p95),
  record the environment fingerprint and predeclare the workload, sampling plan
  and acceptance threshold before the run — noise or a workload change never
  decides a pass
  ([050](050-stop-conditions.md) §2,
  [071](071-test-environment-mismatch.md) §3).
- A claim without a measured benchmark is `unverified`
  ([024](024-epistemic-status.md) §1, [050](050-stop-conditions.md) §1) — "it
  feels fast" is not evidence. A **net-new critical path with no prior
  implementation** has no before-state: it is verified against its absolute
  contract threshold, and that measurement establishes the initial baseline for
  later changes.

### 3. The load model is explicit; an estimate is an assumption

- **Volume/scaling benchmarks are v1; concurrent request-rate load testing is
  a separate task.** Component and micro-benchmarks test algorithmic scaling on
  realistic data volumes in-process at expected volume and headroom (a
  configured multiple, default around peak × 2), not only on the developer's
  sample data ([010](010-recommendation-and-decision.md) §3). System-level
  concurrency load tests (many simultaneous requests) are deferred to a
  justified separate task unless the project already has the harness.
- When real load data does not exist, the estimate is written down as `assumed`
  with its basis ([024](024-epistemic-status.md) §1); it is not presented as
  measured. When production data exists, it replaces the estimate and the
  threshold is re-checked.

### 4. A regression guard on the merge gate

- Performance-critical paths carry a benchmark in CI with a threshold; a
  regression beyond the tolerated delta fails the gate or needs an explicit,
  recorded waiver ([033](033-merge-gate.md) §1–2,
  [050](050-stop-conditions.md) §1 waiver pattern).
- The guard compares distributions, not single runs, so noise does not create
  false regressions; a flaky benchmark is a defect in the benchmark and is
  fixed, not ignored — a check is never weakened to pass
  ([030](030-test-gaming.md)).
- The benchmark is versioned with its dataset, like an artifact
  ([062](062-artifact-contracts.md)). Benchmark datasets are synthetically
  generated to match production distributions/cardinality or strictly
  anonymised before versioning — production PII never enters a benchmark
  artifact. For a merge candidate touching a critical path the benchmark is a
  required check in the gate manifest ([033](033-merge-gate.md) §1); a
  threshold miss blocks unless a live waiver is recorded there.

### 5. Proportionality: no speculative optimization

- A cache, index, queue or worker is added only for a stated requirement or
  measured load; its failure modes — staleness, ordering, concurrency — are part
  of its cost ([010](010-recommendation-and-decision.md) §3).
- Conversely, a correct but slow critical path is not done: "works" is
  correctness, not performance ([050](050-stop-conditions.md)).
- An optimization that changes behaviour outside the contract is a separate
  task, not a free win ([040](040-surgical-scope.md) §2).

### 6. Measurement and failure behaviour

- Metrics: benchmark coverage of critical paths, regressions caught at the gate,
  budget violations, false regressions from noise, and escaped performance
  defects found in production or by the user
  ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md) §4).
- An escaped performance defect is a process failure, not bad luck: a critical
  path had no threshold or no guard, and the missing check is added
  ([011](011-learning-from-failures.md)).
- A critical path without a threshold: the performance claim is unverified and
  the task cannot be accepted on that ground; ask one question
  ([039](039-clarification-protocol.md)).
- Benchmark environment differs from the target: the result is invalid
  ([050](050-stop-conditions.md) §2,
  [071](071-test-environment-mismatch.md) §3) — re-run or label `unverified`.
- No benchmark available at all: `unverified`, never "probably fine".

### 7. Boundary

v1: per-task performance contracts, before/after measurement, a threshold-based
benchmark guard on critical paths, load-model assumptions and evidence labels. No
continuous profiling infrastructure, no full load-testing platform, no
auto-tuning and no learned performance predictor. A critical path that warrants
load testing gets it as a separate, justified task
([010](010-recommendation-and-decision.md) §3).

## Rationale

- Performance that is not in the contract cannot be verified, and an unverified
  "fast enough" is the same failure as an unverified "done"
  ([050](050-stop-conditions.md)).
- Measuring before and after turns a subjective claim into evidence with a
  baseline; that is the only way a regression can be attributed to the change.
- A threshold tied to expected load prevents both failures — shipping quadratic
  code because the sample was small, and adding a cache because caching sounds
  fast.
- The merge-gate guard is the cheapest point to catch a regression: before
  review, deploy and a production surprise ([033](033-merge-gate.md)).
- Labels keep the honest answer possible: `unverified` is a valid state, and it
  tells the user what is missing instead of hiding it
  ([024](024-epistemic-status.md) §6).
