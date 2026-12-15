# Problem 047 — Planning skipped on complex tasks: is automatic plan mode the answer?

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — the tier-3 definition defers to 070 §2 (§1)
Amended: 2026-12-12 — the pre-user check covers the project instruction file's sections and count (§3, with [015] §9)
Amended: 2026-12-15 — the plan artifact is mandatory under full permission; plan approval may be auto only for standing-grant-eligible classes (§2, §5; [102](102-full-permission.md) §4)

## Problem

Complex work is executed without upfront analysis: the agent reads a little,
then edits. The plan, if it exists, is reconstructed after the fact from the
diff. [015](015-plan-approval.md) already requires a goal contract and an
approved plan for tier 3, and [004](004-small-steps.md) requires a task tree —
but the policy is not enforced. The agent can skip it, and the user often does
not notice until the change is large.

The intuitive fix is "switch to plan mode automatically". It is directionally
right and not sufficient as stated: plan mode in the CLI is a user-controlled
mode, and the model cannot reliably switch it, nor should the guarantee depend
on the model choosing correctly. The enforceable version is a **planning gate**:
the kernel blocks writes until a plan artifact exists and is approved. The UI
plan mode can display that state, but it is not the mechanism.

## Solution

### 1. A deterministic trigger

Planning is mandatory when any of these is true:

- tier 3 (the definition in [070](070-tool-selection.md) §2: a module, an
  architecture change, or a change on the Protected Path);
- a structural change across several files or modules
  ([004](004-small-steps.md));
- an irreversible or high-risk effect: data, migration, auth, payments,
  security, publish, spend, production
  ([013](013-permissions-and-approvals.md));
- an unfamiliar codebase or a legacy/custom framework with no project map
  ([046](046-agent-limits.md) §4);
- the acceptance check cannot be written yet
  ([028](028-acceptance-criteria.md)).

Tier 2 gets a short plan in chat; tier 0-1 skips it. The classifier follows the
classification rule in [070](070-tool-selection.md) §2: observable signals
first; semantic properties such as an architecture change or an unfamiliar
codebase are proposed by the planner and confirmed by the independent verifier
or reviewer. A model opinion alone never lowers the tier. The user can raise
the level; lowering below the kernel minimum requires an explicit, logged
override.

- **Static triggers are checked before the first write; cumulative triggers at
  every write.** Protected Path, missing project map, high-risk effect class
  and similar pre-write conditions are static checks. "Several files or
  modules" is cumulative: the kernel counts distinct files and modules written
  in the task and opens the gate when the second one is about to be written
  without an approved plan, so the classifier does not need to predict future
  intent at the first write.
- **Semantic triggers are proposed and confirmed, not rule-parsed.** "An
  architecture change" or "the acceptance check cannot be written yet" is
  proposed by the planner in a structured field and confirmed by the
  independent verifier or reviewer ([070](070-tool-selection.md) §2); a model
  opinion alone never closes the gate.

### 2. The gate enforces, the UI only shows

- Before the first write, the kernel requires a plan artifact with the
  [015](015-plan-approval.md) fields: goal and success criteria, alternatives
  considered ([042](042-alternatives.md)), a task tree with a verify step per
  task, risks and rollback, budgets and time range
  ([001](001-evidence-and-stopping.md), [043](043-time-estimates.md)), and open
  questions with recommendations ([039](039-clarification-protocol.md)).
- Until the plan is approved, write tools are disabled and only read-only tools
  are available. The user sees exploration, not a half-finished edit.
- **One exemption: writing the plan itself.** A dedicated, schema-validated
  `submit_plan` tool (or writes to the kernel-owned plan-artifact path only) is
  allowed while the gate is closed, so the agent can create and revise the plan
  the verifier hashes; every other workspace write stays blocked and the
  exemption never covers source files.
- The binding control is the sandbox, not the tool list: until the plan is
  approved, the workspace is mounted read-only (`.yebumula/` excepted) for the
  whole process tree, so a shell or build tool cannot write either
  ([060](060-capability-envelope.md) §1). The tool boundary (hook/permission)
  gives the readable error; it works whether or not a UI "plan mode" exists and
  whether or not the model would have chosen it.
- The approval binds to the plan version/hash; a change to the plan after
  approval re-opens the gate ([033](033-merge-gate.md) §2).
- **Full permission does not waive the plan artifact.** Where this gate applies
  (§4), the plan is written as always. The human approval may be replaced by a
  kernel-recorded approval receipt only when the standing grant declares the
  task class autonomous-eligible and every manifest item is inside the standing
  grant ([102](102-full-permission.md) §3–§4, [046](046-agent-limits.md) §1). A
  plan outside the standing grant, a user-only item, an ambiguous goal or an
  unverifiable acceptance criterion still needs the user; with no human present
  the task parks.

### 3. Plan quality is checked before the user sees it

- The verifier checks the plan against the goal and acceptance criteria: every
  task has a verification step, the risk list is complete, and no requirement is
  unaddressed ([015](015-plan-approval.md),
  [023](023-error-compounding.md) §5). The project instruction file is checked
  for the fixed sections and the count of [015](015-plan-approval.md) §9 before
  the user sees it **only when the plan proposes creating or modifying that
  file**; for other plans the existing file is read, not revalidated. An
  adopted file missing a section is grandfathered at adoption
  ([019](019-cross-session-memory.md) §7).
- A vague plan — "refactor the module", "various files" — is rejected, not
  approved ([013](013-permissions-and-approvals.md) §3).
- Readiness is reported as counts of checks and open questions, never as a
  confidence percentage ([015](015-plan-approval.md)).

### 4. Proportionality and the emergency path

- Tier 0-1: no plan artifact; the expected result and the check in one line.
- Tier 2: a short chat plan with verification per step, no approval ceremony.
- Tier 3: the full artifact and one approval.
- An emergency fix may proceed only with an explicit user override; the override
  is logged with an owned follow-up record (owner, deadline), and a post-hoc
  plan and review are required within a fixed window
  ([033](033-merge-gate.md) §5 applies the same pattern to merge bypass). A
  missed review deadline escalates and opens a tracked defect.

### 5. Failure behaviour

- No plan, no approval, or a stale plan: writes are blocked (fail closed).
  Unattended and unable to obtain a required approval: park, never auto-approve
  outside §2 ([102](102-full-permission.md) §5).
- The gate itself is unavailable: writes are blocked; reads still work.
- A plan that no longer matches the code (scope changed, files moved):
  re-plan and re-approve; never edit against a stale plan.
- The user overrides: recorded with actor, reason and expiry; the next task in
  the same class is not silently exempt.

### 6. Measurement

Per period: complex tasks started without a plan (target zero), plans rejected
by the verifier, plan-to-actual scope drift, rework after a skipped plan, and
plan approval time ([014](014-logging-and-weekly-review.md) §4,
[022](022-measuring-real-benefit.md)). These numbers show whether the gate is
working without measuring the model's intentions.

### 7. Boundary

v1: the rule-based trigger, the plan artifact, write-blocking until approval and
the verifier's plan check. No learned complexity classifier and no dependence on
a particular UI mode; the gate is a kernel capability.

## Rationale

- "The agent should plan" as advice fails exactly on the tasks where planning
  matters most; a write gate makes it a precondition, not a preference.
- The model cannot be trusted to switch its own mode, and the UI mode may not
  exist in every surface; enforcing read-only until approval works everywhere.
- A plan checked before the user sees it protects the approval from becoming a
  rubber stamp on a vague document.
- Proportionality keeps the gate from becoming ceremony on a one-line fix.
- An audited emergency path is what allows the gate to be strict the rest of the
  time.
