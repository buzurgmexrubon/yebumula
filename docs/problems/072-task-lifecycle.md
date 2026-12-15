# Problem 072 — One task lifecycle: states, transitions and gates in one place

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — an unattended gate with no pre-authorization parks the task; parked tasks spend nothing (§2; [102](102-full-permission.md) §5)
Amended: 2026-12-15 — the checkpoint is the log's `checkpoint` event plus the curated memory files written at the same point; there is no third checkpoint file and the event is authoritative on resume (§5, with [103](103-memory-map.md) §6, [019](019-cross-session-memory.md) §4)

## Problem

The task flow is described in two diagrams and its gates in a dozen documents.
[002](002-proof-of-work.md) §4 lists `todo → in_progress → blocked → verifying →
done | failed`; [038](038-work-in-progress.md) §1 lists `proposed → active →
verifying → done | blocked | parked | abandoned`. They overlap but disagree: one
has `failed`, the other has `parked`; neither has `planned`, although
[015](015-plan-approval.md) requires plan approval before execution. Gates exist
for planning ([015](015-plan-approval.md)), acceptance
([028](028-acceptance-criteria.md)), merging ([033](033-merge-gate.md)), stopping
([050](050-stop-conditions.md) §4), authority
([057](057-decision-authority.md)), destructive effects
([058](058-destructive-shortcuts.md)), undo
([063](063-git-and-log.md) §3), checkpoints
([012](012-context-budget-and-clearing.md) §2) and project identity
([069](069-wrong-working-directory.md) §2) — but nothing says which gates apply
at which state, which state a failed verification returns to, or what
cancellation means. An implementation picks one list and silently loses the
rest.

The flow is not a linear checklist: most real work happens on the failure edges
— a failed check, a rejected review, a wrong premise — and unlisted edges are
exactly where a task jumps to `done` without the gate it needed.

## Solution

### 1. One lifecycle, one place

- This document is the source of truth for states and transitions. The other
  documents keep their rules and reference the lifecycle instead of restating
  it.
- The kernel owns transitions; the model proposes them. The same rule as
  [002](002-proof-of-work.md) §1, [023](023-error-compounding.md) §6 and
  [038](038-work-in-progress.md) §1.
- Changing a state or an edge is a decision recorded in the log
  ([010](010-recommendation-and-decision.md) §5), not a local edit.

### 2. States

- `proposed` — the goal is captured; no analysis or plan yet.
- `planned` — goal contract, acceptance criteria and the plan are written and
  approved to the depth the effect class requires
  ([028](028-acceptance-criteria.md) §1, [015](015-plan-approval.md) §3–4).
- `active` — execution under a grant ([057](057-decision-authority.md) §2);
  edits and effects happen here.
- `verifying` — checks are running or evidence is being mapped
  ([028](028-acceptance-criteria.md) §4, [050](050-stop-conditions.md) §1).
- `done` — the kernel has accepted evidence for every acceptance criterion
  ([002](002-proof-of-work.md) §3, [050](050-stop-conditions.md) §1); terminal.
- `blocked` — waiting on a named blocker (answer, approval, dependency) with the
  condition that unblocks it.
- `parked` — stopped on purpose with a checkpoint
  ([012](012-context-budget-and-clearing.md) §2); resumes through verification
  first ([038](038-work-in-progress.md) §3).
- `failed` — the stop rules fired: K attempts without convergence, no measurable
  progress, budget spent, unsuitable task
  ([001](001-evidence-and-stopping.md) §5, [059](059-cost-runaway.md) §3–4).
- `abandoned` — cancelled by the user or superseded by a new goal; the reason and
  the partial work are recorded, not deleted
  ([064](064-agentic-project-failure.md) §5).

`failed` and `abandoned` are distinct: one is the system's verdict, the other is
a decision. Both preserve artifacts and stay terminal until a new task is
opened.

- **Unattended ask.** A run with no human present that reaches a gate needing an
  answer parks (or is `blocked` when the blocker is external) with a checkpoint,
  the exact question and the condition that unblocks it
  ([102](102-full-permission.md) §5). It is never treated as granted and spends
  no budget while parked.

### 3. Transitions

Forward path:

- `proposed → planned` — intent checked
  ([039](039-clarification-protocol.md) §1), project identity verified for
  reading and analysis ([069](069-wrong-working-directory.md) §1), acceptance
  written ([028](028-acceptance-criteria.md) §1), plan approved to the required
  depth ([015](015-plan-approval.md)). Identity is verified again as a write
  gate before the first mutation of an `active` task (§4) because a session or
  resume can drift.
- `planned → active` — grant issued ([057](057-decision-authority.md) §2),
  prerequisites present ([046](046-agent-limits.md) §2, [059](059-cost-runaway.md)
  §4).
- `active → verifying` — the model proposes completion, or the kernel itself
  moves when the contract's required checks are complete and no item remains
  open ([050](050-stop-conditions.md) §4); the kernel starts the checks
  ([050](050-stop-conditions.md) §2).
- `verifying → done` — every required check is green at the current code state,
  or holds a live waiver ([050](050-stop-conditions.md) §1).

Failure and repair edges — the part the linear lists miss:

- `verifying → active` — a check failed; return with the exact failing check. A
  retry needs new evidence ([001](001-evidence-and-stopping.md) §3,
  [053](053-misalignment-taxonomy.md)).
- `verifying → planned` — the failure was a wrong plan or a wrong acceptance
  criterion: re-plan, do not retry the same work
  ([047](047-planning-gate.md), [053](053-misalignment-taxonomy.md)).
- `active → planned` — the uncertainty is about the premise or the contract, not
  the code ([024](024-epistemic-status.md) §3,
  [039](039-clarification-protocol.md)).
- `proposed | planned | active | verifying → blocked` — a missing decision,
  approval or dependency at any state; the transition records the state to
  return to and the named condition that unblocks it.
- `blocked → <prior state>` resumes only through the entry conditions of the
  target state: returning to `active` still requires a current grant and the
  `planned → active` prerequisites, and returning to `planned` still requires
  plan approval; `blocked` is never a shortcut across a gate.
- `active | verifying → parked` — a user switch, a context checkpoint or an
  interrupted session ([038](038-work-in-progress.md) §3,
  [012](012-context-budget-and-clearing.md) §2).
- `parked → verifying` — on resume, pending checks run before any new work
  ([038](038-work-in-progress.md) §3).
- `any non-terminal → failed` — a stop rule fired
  ([001](001-evidence-and-stopping.md) §5, [050](050-stop-conditions.md) §4,
  [059](059-cost-runaway.md) §3).
- `any non-terminal → abandoned` — the user cancels or replaces the goal
  ([064](064-agentic-project-failure.md) §5).
- `verifying → active` for review: an independent review
  ([033](033-merge-gate.md) §4, [037](037-multi-agent-coordination.md) §4) is a
  check like any other; its failure returns to `active` with the findings.

Every transition records from, to, actor, evidence and timestamp
([014](014-logging-and-weekly-review.md) §1–2, [031](031-audit-trail.md) §3).

### 4. Gates scale with the effect class

A fixed pipeline over-gates small work and under-gates dangerous work; the gate
set is a function of the effect class ([010](010-recommendation-and-decision.md)
§1, [057](057-decision-authority.md) §1, [058](058-destructive-shortcuts.md) §1).

- Small and reversible: acceptance ([028](028-acceptance-criteria.md)) and
  verification ([050](050-stop-conditions.md)); plan approval is one line, no
  ceremony ([010](010-recommendation-and-decision.md) §1).
- Irreversible or destructive: plan approval ([015](015-plan-approval.md) §3–4),
  effect approval ([057](057-decision-authority.md) §4,
  [058](058-destructive-shortcuts.md) §1), independent review
  ([033](033-merge-gate.md) §4, [037](037-multi-agent-coordination.md) §4) and a
  defined compensation or restore point ([063](063-git-and-log.md) §3,
  [041](041-backup-restore.md)).
- External effect (publish, send, deploy): the compensation path is written
  before `active`, and the effect approval is explicit
  ([057](057-decision-authority.md) §4, [063](063-git-and-log.md) §4).
- Project identity is checked before the first write of every `active` task, not
  once per session ([069](069-wrong-working-directory.md) §2).
- Destroying data or a check is never a path to `done`
  ([058](058-destructive-shortcuts.md) §3).

### 5. Every non-done exit writes durable state

- Leaving `active` or `verifying` for anything but `done` writes a checkpoint:
  current state, done, pending checks, next step, open questions with options
  ([012](012-context-budget-and-clearing.md) §2). The checkpoint payload —
  done, pending checks, next step, open questions — is written as a structured
  `checkpoint` event in the log before or as part of the transition event; the
  curated memory files (STATUS, DECISIONS, QNA) are written at the same point
  by the memory module ([019](019-cross-session-memory.md) §4). The event is
  the authoritative resume record and a UI resume card is a projection of it;
  there is no third checkpoint file ([103](103-memory-map.md) §6). The
  checkpoint event carries a version/manifest (task, attempt, base commit, last
  committed log sequence/hash); on resume it is validated against the current
  state — a stale or mismatched checkpoint, or one that disagrees with the
  memory files, is re-read and questioned
  ([038](038-work-in-progress.md) §6), never resumed silently.
- Contract-affecting changes update the docs in the same change
  ([048](048-docs-sync.md) §2); memory is updated at task boundaries
  ([019](019-cross-session-memory.md) §4).
- The event log records transitions and gate decisions; the memory files
  written at a checkpoint are curated records of that state, never a second
  truth beside the log ([014](014-logging-and-weekly-review.md) §3,
  [031](031-audit-trail.md), [103](103-memory-map.md) §6).

### 6. Measurement and failure behaviour

- Metrics: time in each state, gate blocks per gate, verify→active loops per
  task, review rejections, parked age, and failed/abandoned reasons
  ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md) §4).
- Unknown state or transition: fail closed — stay in the current state, treat the
  task as unverified, ask one question
  ([039](039-clarification-protocol.md)).
- Missing or inapplicable evidence at accept: rejected; return to
  `verifying`/`active` with the missing or invalidated checks
  ([050](050-stop-conditions.md) §2–§3, [002](002-proof-of-work.md) §3).
- No gate configured for an effect class: the stricter class applies, never the
  looser one.
- A transition whose log write fails: the transition is denied
  ([014](014-logging-and-weekly-review.md) §6,
  [024](024-epistemic-status.md) §7).
- A resumed task with an unmatched operation intent: reconcile it before any
  new effect ([075](075-tool-failures.md) §3); the checkpoint lists unmatched
  intents as unverified effects.
- A resumed `parked` task with a stale checkpoint: re-read the task and ask one
  question; never resume silently
  ([038](038-work-in-progress.md) §6).

### 7. Boundary

v1: one state machine, the transition table, risk-scaled gate sets, checkpoints
on non-done exits and transition records. No workflow engine or daemon, no
automatic prioritisation, no separate state machine per task class
([070](070-tool-selection.md) §2) beyond the
gate set. The lifecycle is data the kernel enforces, not a scheduler.

## Rationale

- Two state lists are worse than one: every implementation chooses the parts it
  reads, and the part it did not read becomes an incident.
- The linear flow is the happy path; real work happens on the failure edges, and
  an unlisted edge is where a task silently jumps to done.
- Tying gates to the effect class keeps small changes cheap and makes dangerous
  ones slow in the right places ([010](010-recommendation-and-decision.md),
  [058](058-destructive-shortcuts.md)).
- A checkpoint on every non-done exit is what makes parking and cancellation
  safe: the state survives the session.
- One lifecycle makes the weekly metrics comparable: a task's time and loops are
  measured against the same states everywhere.
