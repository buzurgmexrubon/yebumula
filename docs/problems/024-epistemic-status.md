# Problem 024 — Error propagation: a guess must not become a fact

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — uncertainty in dialogue (§6, §7)

## Problem

In a chain of agents an upstream guess is handed downstream as an input. The
downstream agent builds on it; a third agent sees the result and cites it; after
a few hops the original guess is treated as a trusted fact. The error has not
only survived — it has gained authority, and it may have fanned out into several
branches before anyone checks it.

[023](023-error-compounding.md) §3 removes free-text retelling and requires
artifacts with hashes, but a hash proves **identity, not truth**: a wrong
artifact is passed faithfully. [019](019-cross-session-memory.md) §2 defines
three knowledge states and blocks unsourced facts in the final answer, but the
intermediate claims, artifacts and agent-to-agent channel have no enforced
status. Three holes remain:

1. **No status on intermediate work.** Once a model output becomes an artifact or
   a handoff input, nothing records whether it is verified, a guess or an
   assumption.
2. **Derivation silently upgrades.** A summary, a reformat or a combination of
   unverified inputs is often passed on as if it were established.
3. **Repetition looks like evidence.** Several agents repeating the same guess,
   or agreeing with it, reads as confirmation; in practice they share the same
   model bias and the same missing check.

## Solution

### 1. Every claim and artifact carries a status

Four discrete states, set and validated by the kernel:

- **verified** — an independent check is mapped to this specific claim; the
  record carries the checker's identity, method, evidence and time.
- **unverified** — produced by a model or a step and not independently checked.
  This is the default, including for any record with no label.
- **assumed** — an explicit assumption or a user statement
  ([019](019-cross-session-memory.md) §2), with the cheapest check scheduled
  before it is relied on. An assumption is not evidence.
- **rejected / superseded** — failed a check or was replaced; kept for history,
  never used as input to new work.

The model cannot label its own output `verified`; only a kernel-recorded
verification event can. A missing or malformed status is treated as
`unverified` and the dependent action fails closed.

### 2. Weakest-link propagation

- Rejected and superseded inputs are **inadmissible**, not a rank: a derivation
  with one cannot be used as input to new work.
- Among admissible inputs the rule is a total order: `verified` > `assumed` >
  `unverified` (unverified is weakest). The status of a derived result is the
  weakest input status, unless an independent check verifies the derivation
  itself. So `assumed` + `unverified` → `unverified`.
- An `assumed` result requires an explicit assumption declaration by the worker
  and a scheduled check; propagation alone never creates `assumed` — a result
  from assumed inputs without the declaration is `unverified`.
- A summary, paraphrase or reformat of unverified input remains unverified.
- Repetition and agreement never upgrade: several agents saying the same thing is
  one unverified claim with several authors, not several pieces of evidence.
- A deterministic transformation of verified inputs by a verified tool (for
  example, a computation or a schema validation) may preserve `verified`; the
  derivation rule is recorded explicitly. Anything else is unverified.
- A result may be `assumed` only when the worker explicitly declares the
  assumption and schedules its check; it does not become verified by surviving.

### 3. Status travels with the handoff and the artifact

- Every handoff input and artifact carries: status, provenance edges
  (derived-from), content hash, and the check record when verified
  ([023](023-error-compounding.md) §3).
- **Downstream eligibility is one rule:** rejected/superseded are inadmissible;
  quarantined content is never an input; unverified and assumed may feed only
  provisional work marked unverified (never a high-risk effect); stale reverts
  to unverified until re-checked; conflicting verified claims block the branch.
- The task contract declares the required input status for each step — `needs
  verified` or `unverified allowed (provisional)`.
- If a step requires verified input and receives unverified input, the kernel
  blocks the step until a check runs. Checks go cheapest first: read the file,
  run the test, query the docs, ask the user.
- **What asking the user confers.** A user's answer about a domain fact is
  `assumed`, not `verified` — a user statement is not evidence — and it cannot
  satisfy a `needs verified` step unless the contract explicitly allows
  assumptions. What *is* verified is an authorized approval: when a user with
  authority signs off a check or a high-risk effect, the kernel records that
  approval event with the approver's identity, and that event is the verified
  evidence of authority, not of the underlying fact.
- Provisional work is allowed, but its output is marked unverified and cannot
  feed a high-risk effect.

### 4. Provenance graph and the amplification guard

- The kernel keeps a DAG: nodes are claims and artifacts (keyed by id or hash),
  edges are derivations, and verification events attach evidence to a node.
- **Fan-out guard:** when one unverified node feeds more than a configured number
  of downstream steps, the kernel requires a check at the fan-out point before
  dependent work continues; fan-out capacity is reserved atomically so
  concurrent consumers cannot exceed the limit before the breaker runs.
  Checking once where a claim becomes load-bearing is
  cheaper than checking every branch and stops amplification early.
- High-risk effects — delete, publish, spend, production change, security —
  require verified inputs ([013](013-permissions-and-approvals.md) §6). No
  provisional value reaches them.
- **Contradiction:** two verified nodes that conflict stop the branch; both
  provenance chains are shown. The system never silently picks one.

### 5. Verification lifecycle

- Upgrade happens only through independent evidence mapped to the specific
  claim; a verifier does not inherit trust from the worker or from a previous
  agent.
- Verification is cached by `(claim hash, evidence hash)`; the same evidence does
  not re-verify a different claim, and a repeated check does not count as new
  evidence.
- A verified claim is rechecked when its source, version or time scope changes;
  until then it reverts to `unverified`. This mirrors stale lessons
  ([011](011-learning-from-failures.md) §6) and stale memory
  ([019](019-cross-session-memory.md)).
- A verifier can downgrade a previously verified claim with new evidence;
  superseded claims are marked, not deleted.

### 6. Where the status surfaces

- Final answers and task cards distinguish verified facts from assumptions and
  unknowns ([019](019-cross-session-memory.md) §3); reports never present
  unverified material as fact ([010](010-recommendation-and-decision.md),
  [022](022-measuring-real-benefit.md)).
- **Uncertainty in dialogue:** every factual answer states its basis — verified,
  assumed or unverified, or unknown. "I don't know" is a complete answer, and a
  confident tone never substitutes for a status. The cheapest check runs before
  an answer; if it cannot run, the answer says exactly what remains unverified
  ([045](045-source-trust.md) §6).
- Memory entries carry status, source and date; loading a memory keeps its
  status. A derived memory inherits the weakest input status; a stale source
  reverts to `unverified` under the same invalidation transition as §5 —
  `assumed` is assigned only through the explicit assumption flow.
- Status transitions and provenance edges are logged
  ([014](014-logging-and-weekly-review.md)); a replay can reconstruct why a claim
  was trusted at the time.

### 7. Failure behaviour

- Missing status, broken provenance edge, hash mismatch or unknown status: fail
  closed; the branch stops and reports the gap.
- A model asserting "this is verified": ignored; only the kernel's verification
  record counts.
- A model presents an inference as verified in dialogue: the answer is rejected
  and reworded with the correct status; an unverifiable claim is labeled, never
  asserted in a confident tone.
- A verification or log write that cannot be recorded: the effect is denied
  ([014](014-logging-and-weekly-review.md) §6).

### 8. Boundary

v1: four statuses, a provenance DAG in the event log, kernel enforcement, the
fan-out threshold, and the handoff schema. No probabilistic truth score, no
confidence percentages, no model self-certification, no learned fact-checker, and
no automatic web verification — checks are configured tools and human input.

## Rationale

- A hash proves that the bytes did not change, not that they are true; truth
  needs a separate, recorded check.
- Weakest-link propagation is the only rule that does not require trusting the
  model's judgment; it is conservative, mechanical and auditable.
- Consensus and repetition are known false signals in multi-agent systems: the
  agents frequently share the same model, context and blind spot.
- The fan-out guard spends verification where it matters — where one claim
  becomes the basis of many steps — instead of taxing every step equally.
- Status that travels with memory prevents a stale guess from reappearing as
  "known" in a new session, which is how errors survive across time as well as
  across agents.
