# Problem 061 — Plausible but wrong: grounding generated code

Status: accepted
Date: 2026-12-11

## Problem

The agent writes a 200-line architecture at "principal engineer" level, then
makes a basic error in its own language's standard library. The causes are
structural, not carelessness:

1. **Context retrieval.** Editing a large file, it does not see a helper
   function written 3,000 lines earlier; attention scatters. This is a
   retrieval failure, and telling the model to pay attention does not fix it.
2. **Temporal hallucination.** The model was trained in the past. It does not
   know the new version's API but writes the old one confidently — for example
   `ReactDOM.render()` where `createRoot()` is required.
3. **The 95% optimization.** The code is 95% right: an edge case is forgotten,
   an error is silently swallowed (`catch {}`), an import path is wrong.
   Training-data "average" patterns repeat.
4. **Company conventions.** The project's custom architecture is not in the
   training data, so the agent falls back to a generic pattern.

Existing controls cover parts: [045](045-source-trust.md) the source hierarchy
and version match, [024](024-epistemic-status.md) known/assumed/unknown,
[019](019-cross-session-memory.md) memory, [028](028-acceptance-criteria.md)
done, [030](030-test-gaming.md) tests, [023](023-error-compounding.md) the
verifier, [040](040-surgical-scope.md) scope, [046](046-agent-limits.md) legacy
code and [056](056-architecture-integrity.md) the project map. What is missing
is **code-level grounding**: a symbol index, enforced resolution against the
installed API, a convention index and edge-case completeness.

## Solution

### 1. The repository is the context, not the model's memory

- The project has a symbol/AST index: functions, types, exports and call sites.
- **Index entries are bound to the workspace content.** Each entry carries the
  file hash/revision it was built from; a change on disk, a commit or another
  writer invalidates the changed entries and triggers re-index. When freshness
  cannot be verified, the agent falls back to direct source reads and the stale
  index is not treated as evidence.
- Before writing, the agent searches for an existing symbol; a duplicate or
  similar helper is flagged, not silently re-created.
- The context pack for an edit contains the target symbols, their definitions,
  call sites and the relevant tests — not a blind window of lines
  ([056](056-architecture-integrity.md)). For a high fan-out symbol the pack
  is bounded: call sites are ranked by relevance, representative sites sampled,
  the rest summarised with counts, and the edit flagged high-risk.
- Long files are navigated by symbol, not scrolled; the kernel supplies the
  definitions the edit depends on.

### 2. The installed version is the API authority

- Every external API is resolved against the installed dependency: type
  definitions, source and the lockfile version
  ([045](045-source-trust.md) §2).
- The compiler or typechecker is a gate; an unresolved symbol is not written.
- Deprecation and removal notices for the installed version are checked. An API
  taken from memory without a resolved definition is an assumption, not a fact
  ([024](024-epistemic-status.md)).
- For dynamic languages, the nearest equivalent is enforced: static analysis
  (for example Pyright/Mypy/Ruff or ESLint) is the primary gate; import
  resolution and a stub/type check come next. A runtime smoke check or import
  executes arbitrary code and runs only in an isolated, network-disabled
  sandbox — never in the working environment.

### 3. Conventions are indexed, and deviation is a decision

- The project's conventions — module boundaries, SOT modules, naming, error
  handling, patterns — are captured with a real example from the repository
  ([056](056-architecture-integrity.md), [040](040-surgical-scope.md) §4).
- The agent follows the example; a new pattern is a decision with a reason,
  shown in the diff and the report, never a silent generic choice
  ([046](046-agent-limits.md) §4).
- A convention deviation is flagged by the reviewer and, where possible, by a
  lint rule.

### 4. 95% is not done

- Done covers three paths: the happy path, boundary and edge cases, and the
  failure path. Each has an acceptance check ([028](028-acceptance-criteria.md))
  and evidence from the verifier ([023](023-error-compounding.md)).
- Silent error handling — an empty `catch`, `|| true`, an ignored exit code,
  `2>/dev/null` around a checked command — is reported as **not passed**
  ([030](030-test-gaming.md) §4).
- Edge cases come from the contract and the domain, not from the implementation;
  property-based or boundary tests are used where they fit.
- A diff that "looks right" without a check is unverified, not done.

### 5. Verification and measurement

- Gates: typecheck, lint, tests and independent review. The model's confidence
  is not evidence ([024](024-epistemic-status.md)).
- Escaped-defect taxonomy: API/version, retrieval, convention, edge case and
  silent error. Each escaped defect is a process failure
  ([011](011-learning-from-failures.md)) and feeds the gate or the index.
- Weekly: unresolved-symbol attempts, duplicate-helper findings, convention
  deviations and escaped defects by cause
  ([014](014-logging-and-weekly-review.md) §4).
- A rising class reopens the index or the rule, not the prompt.

### 6. Failure behaviour

- The symbol index or type information is unavailable: treat the API as
  unknown; do not write it from memory — check the source or ask
  ([001](001-evidence-and-stopping.md)).
- The compiler or typecheck fails: stop; there is no delivery. On a legacy
  repository with pre-existing failures, compare against a baseline under the
  same configuration: new failures block; unchanged baseline failures require
  repair, escalation, or an explicitly qualified delivery, and the gate is never
  reported as passed.
- A convention conflict: ask or propose a recorded decision; never pick the
  generic pattern silently.
- An edge case cannot be checked: mark it as an open gap in the report; it is
  not done.

### 7. Boundary

v1: the symbol/AST index, search-before-write, installed-API resolution, the
compiler gate, the convention index, the edge-case checklist, silent-error
detection and the escaped-defect taxonomy. No learned code-quality scorer; the
toolchain is the oracle.

## Rationale

- The model is good at structure and bad at exact recall; the fix is to stop
  asking memory to be exact.
- Retrieval failure is fixed by supplying the right context, not by telling the
  model to pay attention.
- The installed version is the only API truth; a plausible old API is the most
  common confident error.
- Conventions are local knowledge; without an index the model regresses to the
  training-data average.
- 95% correctness is unverified correctness; the edge and failure paths are
  where the remaining risk lives.
