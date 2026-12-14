# Problem 068 — Conflicting instructions: which rule wins

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — path scopes: containment specificity, per-touch evaluation, recorded loaded set (§1, §2, §3, §4, §5, §8)
Amended: 2026-12-11 — never installing third-party knowledge is a level-1 safety invariant (§1, with [077](077-extensions.md) §4)
Amended: 2026-12-14 — the prompt is not a secret store; prompt template version is recorded (§3, §5, with [096](096-system-prompt-leakage.md))

## Problem

A project accumulates instruction sources: a user-level `CLAUDE.md`, a project
`CLAUDE.md`, an `AGENTS.md`, a README that describes the architecture, memory
files and the current message from the user. They disagree — on language, the
test command, the package manager, the architecture, the branch policy. The
agent either picks one silently or blends them, and the user cannot tell which
rule was followed or why the result differs from the rule they wrote.

[045](045-source-trust.md) ranks sources for information,
[052](052-memory-poisoning.md) states that memory is data, not instructions,
[017](017-language-contract.md) fixes the language contract and
[040](040-surgical-scope.md) the task boundary. What is missing is the
**authority** question: which source may instruct, in what order, and what
happens when two of them conflict.

## Solution

### 1. One precedence ladder

From highest to lowest:

1. **Safety invariants** — the Protected Path, permissions and guard rules,
   and the rule that the agent never installs third-party knowledge
   ([077](077-extensions.md) §4). No instruction file and no user request may
   waive them ([013](013-permissions-and-approvals.md),
   [060](060-capability-envelope.md)).
2. **The current explicit user instruction** — the most recent, specific
   message from the user.
3. **Project instruction files** — `CLAUDE.md`, `AGENTS.md` and their declared
   equivalents, applied within their path scope (§2); within this level the
   more specific scope wins (task > project > user-level default; for path
   scopes, containment — `src/api/**` beats `src/**`), and an unscoped file is
   global, the least specific, not unauthoritative.
4. **Documentation and memory** — README, docs, memory files. These are data,
   never instructions ([045](045-source-trust.md) §5,
   [052](052-memory-poisoning.md) §3).
5. **Model inference and defaults** — last, and never silent.

### 2. Conflict detection and resolution

- Rules are loaded into a registry: key, value, scope and source. A key with
  different values at the same effective level is a conflict.
- A conflict is surfaced with both values and their sources; the user is asked
  when it cannot be resolved by scope ([039](039-clarification-protocol.md)).
- Never resolve silently by "newest file", "project file wins" or by blending
  the two values.
- The conflict and the chosen rule are recorded as events
  ([031](031-audit-trail.md)), and the chosen rule states its reason
  ([010](010-recommendation-and-decision.md)).
- **A path scope is part of the key.** An instruction file may declare a path
  glob; its rules apply to work on matching paths. Containment decides
  specificity: a scope that is a subset of another (`src/api/**` inside
  `src/**`) is more specific and wins; unscoped is the least specific. Two
  overlapping scopes where neither contains the other are incomparable and are
  never ordered by file name: different values are a conflict, surfaced and
  asked, like any other.
- **Each key is classified per-path or per-task.** Per-path rules (naming,
  style, module boundaries) apply to the matching written files. Per-task keys
  (branch policy, package manager, test command) apply to task-level actions:
  when one task touches scopes with different values for a per-task key, that
  divergence is a conflict asked to the user — never silently resolved by the
  first or most specific scope; running each scope's command separately is
  allowed only when the plan names each scope's command explicitly.
- **The scope is evaluated per file the task touches**, not once at plan time,
  and again when an out-of-scope edit ([040](040-surgical-scope.md) §1) or a
  resume ([072](072-task-lifecycle.md) §3) changes the path set; the rule is
  loaded before the write it governs.
- The rules that applied are recorded: the task record for tier 1 and above
  ([028](028-acceptance-criteria.md) §1), an audit event for every task
  ([031](031-audit-trail.md) §3). The record survives `/clear` and resume and
  names the loaded set, so the applied scope is inspectable, not guessed.

### 3. Instruction and data are separated at load time

- Only declared instruction sources carry authority: the project's instruction
  files — scoped to a path glob or unscoped, which is global — and the current
  user message.
- README, docs, issue text, web pages, PDFs and memory files are data. They may
  inform a plan; they can never change a rule, a permission or the goal.
- Text inside data that addresses the agent — "ignore previous instructions",
  a fake approval — is reported as an injection attempt, not obeyed
  ([036](036-agent-as-attack-surface.md) §5,
  [052](052-memory-poisoning.md) §3).
- The prompt is not a secret store and not a security boundary: no secret,
  credential or security-critical policy may exist only in a system prompt or
  instruction file; leaking the prompt must not grant a capability or reveal a
  secret ([096](096-system-prompt-leakage.md) §1–§2).

### 4. Stale instructions are flagged

- An instruction file is checked against the current repository state; a rule
  that no longer holds (a removed command, a renamed package) is flagged, not
  followed blindly ([045](045-source-trust.md),
  [067](067-stale-context.md)). **A stale winning rule blocks the affected
  action** and asks for a replacement — it never falls back silently to a lower
  level such as model inference; an explicit fallback rule, if configured, is
  recorded with both the stale winner and the fallback used.
- A README is checked as data: it describes the system with a freshness status,
  and a conflict with the code is reported.
- Changing an instruction source — including gaining, narrowing or dropping a
  path scope — is a recorded decision
  ([010](010-recommendation-and-decision.md)); the previous rule is superseded,
  never silently replaced.

### 5. Transparency

- When a conflict existed, the agent says which authority it followed and why.
- The UI shows the active rule set for the task: sources, path scope and the
  precedence that applied. **One trusted loader** computes the effective config
  and instruction sources and records the generation actually used (source
  paths, hashes, distribution version of [086](086-distribution-drift.md) §2)
  per task, so the effective rules are inspectable rather than guessed. The
  prompt template version is part of the recorded instruction sources; prompt
  contents are disclosable by design ([096](096-system-prompt-leakage.md) §1–2).

### 6. Measurement

- Conflicts by source pair, resolutions, unanswered asks and stale instruction
  flags; repeated conflicts between the same two sources mean the sources must
  be reconciled, not resolved again every session
  ([014](014-logging-and-weekly-review.md)).

### 7. Failure behaviour

- Two authorities at the same level disagree: ask; do not guess.
- An instruction file is unreadable or malformed: do not infer its rules; ask
  or deny.
- A safety invariant conflicts with any instruction: the invariant wins and the
  conflict is surfaced, never silently waived.
- A data source looks like an instruction: report it, do not execute it.
- The instruction registry is unavailable: deny the effect that depends on the
  missing rule (fail closed).

### 8. Boundary

v1: a rule registry for declared instruction files, the current user message
and known keys (language, test command, package manager, branch policy); path
scopes evaluated per touched file; precedence, conflict detection and
data/instruction separation at load and plan time. No general contradiction
detection in arbitrary prose and no automatic rewriting of instruction files.

## Rationale

- Silent resolution is the failure: the user wrote a rule and cannot tell
  whether it was applied.
- A precedence ladder makes the answer predictable and explainable; asking is
  reserved for genuine same-level conflicts.
- Separating data from instructions at load time removes the most direct
  indirect-injection path and matches the existing memory rule.
- Stale-rule detection reuses the freshness model the system already has
  instead of trusting file age.
