# Problem 051 — Coordination overhead: more agents, more work about agents

Status: accepted
Date: 2026-12-11

## Problem

One agent pays no coordination cost: there is no one to brief, hand off to,
merge with, or verify against. Every additional agent adds work that does not
produce the task's output: distributing tasks, keeping contexts in sync,
merging results, resolving conflicts, and verifying each other. When agents talk
to each other directly the cost grows with the number of pairs; when results are
cross-checked pairwise, verification becomes the dominant cost. The token bill
shows the sum but not the shape, and a task split across five agents can finish
slower, cost more, and land worse than the same task done serially.

The failure is structural, not a budget mistake: the agent responds to a large
task by adding agents, and nothing bounds the fan-out, the communication graph,
or the merge surface. [037](037-multi-agent-coordination.md) already says one
agent by default and "add only with a measured reason"; [005](005-parallel-correctness.md)
allows parallel work only on independent DAG nodes and defaults to serial;
[038](038-work-in-progress.md) caps work in progress; [022](022-measuring-real-benefit.md)
requires measurement and [025](025-review-burden.md) counts the review cost.
What is missing is the structural bound: a topology, a fan-out cap, a single
merge and verification point, and a coordination budget — so overhead is
limited by design instead of observed after the fact.

## Solution

### 1. Star topology: the kernel is the only hub

- Agents never message each other directly. A handoff is an artifact — a task
  assignment, a patch, a report — written to the append-only board/log
  ([003](003-progress-board.md)); the kernel routes it.
- No free-form chat mesh and no agent-to-agent negotiation. With a star the
  coordination cost grows linearly with agents, not quadratically with edges.
- Every artifact names its author, the task it belongs to, and the evidence it
  carries ([031](031-audit-trail.md), [037](037-multi-agent-coordination.md)).

### 2. Distribution and fan-out are capped

- A single planner assigns tasks from the DAG; an agent never picks its own
  work, and agents do not redistribute tasks among themselves.
- The WIP limit ([038](038-work-in-progress.md)) and a fan-out cap bound
  concurrency: default at most 3-5 concurrent agents; the hierarchy is two
  levels total — planner plus leaf instances — as
  [006](006-agent-organization.md) §5 and [008](008-isolation-supervision.md) §6
  define, so the cap bounds width, not depth.
- Raising the cap is a measured decision for a named task class
  ([022](022-measuring-real-benefit.md); [070](070-tool-selection.md) §2), not
  a default; when the evidence is
  absent, serial execution is the answer ([005](005-parallel-correctness.md)).

### 3. One integration point, verification once

- Agents produce patches/artifacts; the kernel applies them at a single
  integration point. There is no pairwise cross-verification and no "every agent
  checks every other agent" — that is where coordination cost explodes.
- A result is verified once by an independent verifier at the integration
  boundary ([037](037-multi-agent-coordination.md),
  [044](044-provider-diversity.md)); downstream tasks trust the verified result
  and never re-verify it. The trust holds while the result's envelope is
  applicable ([002](002-proof-of-work.md) §3, [050](050-stop-conditions.md)
  §2): a changed input, output, contract or integration revision invalidates
  it through a kernel event, and the kernel requests re-verification — agents
  still never pairwise re-verify.
- **Not pairwise re-verification is not skipping the integrated state.** The
  same artifact is never re-checked pairwise, but after merging the combined
  result gets one integration check at the integration point
  ([005](005-parallel-correctness.md) §3); several individually verified
  patches can still conflict semantically or interact badly. A verified result
  also loses its status when any input or base it depended on changes (next
  bullet).
- Conflicts are resolved against the task contract and external evidence, not
  by voting, majority, or negotiation between agents.

### 4. A coordination budget per task

- Every multi-agent task carries a coordination budget: tokens/time spent on
  assignment, handoff and merging, plus human attention
  ([025](025-review-burden.md), [043](043-time-estimates.md)).
- Add an agent only when the expected parallel gain exceeds the marginal
  coordination cost, measured per task class; the burden of proof is on adding,
  not on staying serial.
- When the budget is exhausted, fan-out stops and the kernel reports; work
  continues serially. Verification is never reduced to fit the budget — a
  cheaper "green" is not a saving.

### 5. Measurement

Per verified result: coordination tokens and steps, handoff latency, duplicate
work, conflicts and their resolution time, rework caused by misunderstanding,
and verification load — each compared with a single-agent baseline on the same
task class ([022](022-measuring-real-benefit.md)). Overhead vs. agent count is
tracked as a trend, so the cap is reviewed against data rather than intuition.

### 6. Failure behaviour

- The coordination channel is unavailable: run serially; never invent a direct
  channel between agents.
- A conflict cannot be resolved from the contract: the kernel stops and reports;
  it does not pick by majority.
- Verification for a result is missing: the result stays unverified and
  downstream tasks are blocked ([037](037-multi-agent-coordination.md)).
- The budget is exhausted: stop fan-out and report; do not degrade quality to
  stay under it.
- More agents are requested without evidence: reject and state the serial
  alternative.

### 7. Boundary

v1: star topology, WIP and fan-out caps, single integration point,
verify-once, coordination budget and metrics. No automatic scaling, no learned
topology selection, no agent market or negotiation protocol, and no
agent-to-agent direct messaging.

## Rationale

- Pairwise communication and pairwise verification are the two costs that turn
  agent count into a quadratic bill; a star and one integration point keep the
  cost linear.
- A fan-out cap converts "add agents until it works" into a decision that needs
  evidence, which is the rule [037](037-multi-agent-coordination.md) already
  states but does not bound.
- Verify-once preserves independence (the verifier is still independent) while
  preventing the same result from being checked n times.
- A coordination budget makes the trade-off explicit before the work starts;
  the user pays for coordination in attention as well as tokens
  ([025](025-review-burden.md)).
- Stopping fan-out when the budget is spent keeps the quality bar fixed and
  makes the cost visible instead of hiding it in a longer run.
