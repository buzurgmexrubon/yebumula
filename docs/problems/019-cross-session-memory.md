# Problem 019 — Memory across sessions: a curated record, a searchable archive, and an explicit knowledge state

Status: accepted
Date: 2026-12-10

## Problem

A new session starts empty. Either the user re-explains everything, or the
agent fills the gap by assumption: it treats an old design as current, invents
a path, or states a fact it never saw. Both failures cost real time — the
first repeats work, the second produces wrong work with confident wording.
The difference between them is not retrievability: it is whether the agent
knows, and shows, what it knows.

The evidence is not anecdotal. In a controlled run on this project's own
history (27 questions, §Evidence), full-transcript retrieval alone answered
41% correctly and produced three wrong answers — each one a superseded design
returned as current. Curated memory alone answered 52% and missed details that
live in long documents. The combination answered 78% with no wrong answers.
The problem: how should the agent remember across sessions, and how does it
know what it knows, so a fresh session resumes without the user repeating
themselves and a guess is never presented as a fact.

## Solution

### 1. Two layers, one authority

- **Curated project memory — the authority.** `.yebumula/memory/` holds
  `state.md` (goal, done, in progress, next, open questions), `decisions.md`,
  `preferences.md` and `lessons.md`. Every record carries a source and a date;
  the user can read, edit and delete them. It is local project state
  ([009](009-local-storage.md)).
- **Transcript archive — evidence only.** The append-only session log
  ([014](014-logging-and-weekly-review.md)) with its rebuildable SQLite index
  is searchable. A hit is a recollection: it is shown with its session and
  time and never overrides a current curated record.
- Superseded decisions are marked, not deleted. When the archive returns an
  old design that the curated record replaced, the curated record wins and the
  conflict is shown to the user, not silently resolved.
- Why two layers: only the curated record can say which of two designs is
  current; only the archive holds the reasons, alternatives and failed
  attempts that make a decision revisitable ([011](011-learning-from-failures.md)).

### 2. Three knowledge states

- **Known** — the fact has a source the agent can cite: a file, a commit, a
  log entry or a direct user statement.
- **Assumed** — a guess needed to proceed. It is openly labelled an
  assumption, and the cheapest verification is run immediately (read the file,
  check the docs, `--help`) or scheduled before the assumption is relied on.
- **Unknown** — the agent asks or checks; it does not infer.
- Every answer surfaces the state: a source for facts, a visible label for
  assumptions, a question for unknowns. A guess is never stated as a fact.

### 3. Enforced by the kernel and the verifier

- The model cannot certify its own knowledge. The verifier compares each
  factual claim with its cited source, the curated memory or the log.
- An unsourced fact or an unlabelled assumption blocks the final answer
  (fail-closed, the same model as [013](013-permissions-and-approvals.md) and
  [015](015-plan-approval.md)). The answer returns to the worker with the
  missing source; repeated failure escalates ([008](008-isolation-supervision.md)).
- Every check is logged with its verdict and the sources used; the user sees
  which claims were verified and which are assumptions.
- For low-risk, reversible work the verifier may flag instead of block, but a
  flag is never silent.

### 4. Write points and lifecycle

- The checkpoint before clear ([012](012-context-budget-and-clearing.md)) is
  the primary write point: goal, done, in progress, next, open questions,
  decisions.
- A decision is written when it is made; a lesson when an expectation fails
  ([011](011-learning-from-failures.md)); a preference when the user states it.
- Before a record is used, it is checked against live state — file exists,
  commit present, status matches. A stale record is updated or marked stale;
  it is never silently trusted.
- Secrets never enter memory ([009](009-local-storage.md),
  [016](016-secret-safe-commits.md)); the archive is scanned by the same rule.

### 5. Load small, search on demand

- A fresh session loads the curated memory — small and always — and retrieves
  the archive only when a question needs it, never wholesale. Budgets are
  measured on real text ([012](012-context-budget-and-clearing.md)).
- Measured in the experiment: curated context ~7.1k tokens per question,
  retrieval ~2.0k, both ~9.1k. Loading everything is not cheaper than loading
  the right thing, and it is less accurate.

### 6. Conflict and failure behaviour

- Conflicting records: show both with sources and dates, verify or ask; never
  merge silently.
- Missing memory: say unknown; do not reconstruct the answer from priors.
- Archive unreachable: continue on curated memory; do not fabricate.
- Empty project (no curated memory): create the skeleton and ask the one
  question that matters — the goal — in the user's words
  ([015](015-plan-approval.md)).

### 7. Boundary

v1: local curated memory, local archive index (FTS first; embeddings only if a
measured gap demands it), three knowledge states, kernel/verifier enforcement,
checkpoint writes, staleness checks. No cloud memory service, no cross-user or
cross-workspace sharing, no automatic replay of whole transcripts into context,
and no second memory format.

## Evidence (memory-recall experiment, 2026-12-10)

Method: 27 questions with gold answers drawn from this project's own history;
corpus = 5 prior sessions (138 text messages; tool calls excluded); the live
session excluded so the questions could not leak into the index. Arms:

- A — curated memory only (STATUS, DECISIONS, answer index, rules, external
  state, git snapshot);
- B — full-transcript FTS5 retrieval only (top 8 chunks);
- C — both.

Answers by `claude-haiku-5-5`; blind grading by `claude-sonnet-5-5`. Scripts,
questions and the per-question verdicts: `experiments/memory-recall/`.

| Arm | Correct | Partial | Wrong | Unknown | Context |
| --- | --- | --- | --- | --- | --- |
| A | 14/27 (52%) | 12 | 1 | 0 | ~7.1k tokens |
| B | 11/27 (41%) | 8 | 3 | 5 | ~2.0k tokens |
| C | 21/27 (78%) | 6 | 0 | 0 | ~9.1k tokens |

Findings:

- Retrieval alone returned superseded designs as current — a cache path and a
  secrets-in-file variant replaced by [009](009-local-storage.md), and another
  project's Rust audit returned for the Rust question. All three wrong answers
  came from this staleness.
- Curated memory alone was reliable but thin: it missed details that live in
  long documents (checkpoint contents, the default restart strategy, plan
  approval details).
- The combination answered best and never contradicted a gold fact; its six
  partial answers were incomplete, not wrong.

Limitations: 27 questions is a small sample; retrieval is lexical, not
embedding-based; one judge model; the live session is absent from the archive.
The numbers are a comparative signal, not a benchmark. Embeddings may reduce
the five unknowns; they do not fix stale-source contamination, which is a
provenance problem (§1).

## Rationale

- The curated record is the only layer that can mark a decision as current or
  superseded; the archive cannot know which of two designs won.
- The archive is where reasons, alternatives and failed attempts live;
  discarding it makes the agent repeat history
  ([011](011-learning-from-failures.md)).
- The knowledge-state rule turns the two failure modes into visible, checkable
  behaviour ([010](010-recommendation-and-decision.md)).
- Enforcement in the kernel matches the product's model everywhere else: the
  model proposes, the kernel and verifier accept
  ([001](001-evidence-and-stopping.md), [002](002-proof-of-work.md),
  [015](015-plan-approval.md)).
- The measured cost shows the combined layer is affordable at session start;
  replaying the whole archive would be slower and no more correct.
