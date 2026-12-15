# Problem 013 — Permissions, approvals, and plan-time consent

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — subagent attenuation is against the parent's effective grant (§7, with [060](060-capability-envelope.md) §8)
Amended: 2026-12-15 — full permission is a bounded standing grant, not a bypass; an unanswered Ask parks, invariants unchanged (§2, §3, §4, §8; [102](102-full-permission.md) §1–§5)

## Problem

An agent that works on a real machine needs enough freedom to finish an approved
plan without a human confirming every step. Too many prompts are not safety:
people stop reading and approve reflexively, so the consent loses its meaning.
A blanket "full permission" is not safety either: it gives the model's own
judgment the last word over actions that cannot be undone — deleting uncommitted
work, publishing a package, pushing to a shared branch, sending a message to a
person, spending money, changing production data, letting a secret leave the
machine. The model cannot reliably classify its own actions, and untrusted input
— a repository file, a web page, an issue body — can steer it. The problem: how
to let an approved plan run to completion with no further questions, while every
irreversible action stays under kernel control and the human's approval stays
meaningful.

## Solution

### 1. The kernel classifies effects; the model never grants itself permission

- Every tool declares its effects: read, write-local, network (host),
  destructive (paths), publish, spend, secrets.
- One kernel module — the single source of truth — maps a call to an effect
  class from the tool metadata plus the call context: the target paths, the
  host, the branch, and whether the input came from untrusted content. The model
  requests; the kernel decides.
- Untrusted input is tagged. An effect that combines secret access with network
  egress, or that is driven by untrusted input, is escalated or refused no
  matter what the model says (D10; [009](009-local-storage.md)).
- Effect metadata is trusted only for built-in tools; a third-party tool's
  declarations require review before they are honored.
- A shell command, script, build or test runner is classified as arbitrary code
  execution under the task grant; paths, hosts and branches inferred from its
  text are advisory. The binding boundary is the OS sandbox
  ([060](060-capability-envelope.md) §1).

### 2. Free scope: reversible work needs no prompt

- Read-only operations are always free.
- Writes inside the workspace are free. Before any destructive write the kernel
  takes a checkpoint: a filesystem snapshot or a separate ref/stash that is
  never pushed — never an auto-commit on a pushable branch. Gitignored and
  untracked files that the change could destroy are copied into the snapshot
  too, since git does not track them.
- Deletions go to trash rather than unlink where the platform allows it. Where
  neither trash nor a snapshot is available, the deletion is classified as
  destructive and enters the plan manifest ([013] §3); it is never free.
- Commits on the plan's own feature branch, tests, builds and local formatting
  are free.
- Network access and installs are free only within the project's policy file:
  the package registries and hosts the project has allowed. Anything outside it
  is a plan-manifest item.
- **The policy file is a Protected Path.** A workspace write cannot change the
  allowed hosts, registries or free scope: writing the policy file is a
  protected change requiring explicit approval, and the kernel reads the
  effective policy from a user-trusted copy outside the workspace (or pinned at
  plan approval), not from a repo-supplied copy an untrusted repository can
  pre-authorize. A repo-supplied policy is honored only after the user trusts it.
- The free scope is project policy, not a per-session setting; it is versioned
  with the project.
- **The policy file also holds the standing grant** — the only legitimate form
  of a user's "full permission" ([102](102-full-permission.md) §3). It names the
  task classes, reversible effect classes, targets and caps it pre-authorizes
  inside the fixed capability ceiling ([102](102-full-permission.md) §2); it
  never contains an invariant, a user-only decision or a ceiling widening. A
  chat instruction to "do everything" is not this grant
  ([057](057-decision-authority.md) §5).
- "Free" changes the grant, never the OS boundary: tests, builds and installs
  run inside the [060](060-capability-envelope.md) §1 sandbox — no host
  filesystem outside the workspace, no egress beyond the effective policy, no
  inherited secrets ([008](008-isolation-supervision.md)).

### 3. Plan grant: exact scope, explicit list, expiry

- The planner must include a capability manifest in the plan: every effect
  outside the free scope, with concrete targets — hosts, branches, paths,
  packages, external recipients, spend ceilings.
- The manifest has a dedicated irreversible section, written so a non-expert can
  read it: exactly what will be deleted, published, pushed, sent, spent or
  changed in production, with targets and counts. A vague plan — no manifest, or
  "various files" — is rejected, not approved.
- Approving the plan is the single consent point. It grants exactly the
  manifest, for this plan and its time and budget window only. The grant does
  not carry over to another plan and expires when the plan does. Under a
  standing grant, the kernel may record the approval receipt without a human
  only for a declared autonomous-eligible task class and only when every
  manifest item is inside the standing grant; the plan artifact itself is still
  required ([102](102-full-permission.md) §3, [046](046-agent-limits.md) §1,
  [047](047-planning-gate.md) §2).
- **An approval receipt covers what the approver saw.** It records the reviewed
  revision/plan version, the effects and targets, preconditions and expiry; it
  is revalidated immediately before use and a material divergence (changed
  payload, target, cost or preconditions) requires renewed approval
  ([015](015-plan-approval.md) §3, [033](033-merge-gate.md) §2). Recording an
  approval is distinct from applying and verifying the change: approved →
  prepared → applied → verified are separate states
  ([019](019-cross-session-memory.md) §7, [031](031-audit-trail.md) §3).
- **An answer to a question is not an authorization by itself.** Only the
  explicit mapping recorded here creates authority: plan approval → plan grant,
  a danger confirmation → that effect's approval, a question answer → a decision
  record ([057](057-decision-authority.md) §3). Advice, answer and execution
  permission are distinct types.
- **All applicable gates compose.** When one operation has several effect
  classes or a submission contains several operations, every applicable gate
  applies — the most restrictive wins. A read label, a low tier or an approved
  component never suppresses a network, destructive, spending or
  protected-change prerequisite ([072](072-task-lifecycle.md) §4).
- An action outside the grant is not "covered by approval": the kernel blocks
  it. Approval is a boundary, not a mood.
- **The ceiling and the invariants are not part of any grant.** Even a maximal
  standing grant pre-authorizes effects only inside the fixed capability
  ceiling and never waives verification, a deny or the never-delegated list
  ([057](057-decision-authority.md) §4, [102](102-full-permission.md) §1–§4).
- Irreversible items are approved once, at plan time, and execution asks
  nothing. This is the deliberate trade: fewer, well-structured decision points
  instead of many micro-prompts.
- The grant and every action taken under it are appended to the board log
  ([002](002-proof-of-work.md), D18) for audit; each effect is dispatched only
  after its intent record referencing the grant or approval
  ([075](075-tool-failures.md) §3).

### 4. Divergence during execution

- If execution needs an effect that is not in the manifest, the kernel stops the
  task and raises one consolidated question — what is needed, why, what the risk
  is — then waits. In an unattended run it parks the task at that boundary with
  a checkpoint, the question and the condition that resumes it
  ([102](102-full-permission.md) §5, [072](072-task-lifecycle.md) §2,
  [083](083-lossless-interruption.md) §2); it never auto-approves an unlisted
  effect and never waits while spending budget.
- The event is logged as a plan defect (kind: process or decision,
  [011](011-learning-from-failures.md)) and fed back to the planner. Repeating
  divergence on the same effect class signals a planner bug, not bad luck.
- The kernel never widens the grant silently, and the model cannot amend the
  manifest.
- A plan amendment is a new approval: the delta is shown, the user approves the
  delta, and the new grant replaces the old one.

### 5. Reversibility insurance shrinks the irreversible class

- Checkpoint before destructive writes; trash instead of unlink; a per-task
  worktree or sandbox ([008](008-isolation-supervision.md)); a dry run for
  publish and migrations; a draft for any external message; spend ceilings from
  the task budget ([001](001-evidence-and-stopping.md), D16).
- The smaller the irreversible class, the fewer approval points and the more
  autonomy the agent has. Insurance is what makes "full permission" affordable
  rather than reckless.

### 6. Budgets and secrets are part of the grant

- Spend ceilings for APIs and paid services are effects and appear in the
  manifest; crossing one stops the task.
- Secrets are read through the secrets broker ([009](009-local-storage.md)). A
  call that would send secret-derived data to the network is blocked at the
  kernel, not left to the model's discretion.

### 7. Subagents inherit a subset

- A subagent receives at most its parent's **effective** grant intersected with
  its role grant, and cannot escalate; the task grant is only a ceiling
  ([060](060-capability-envelope.md) §8). The supervisor tree enforces the
  attenuation (D22, D24; [008](008-isolation-supervision.md)).
- Parallel workers share the parent's grant split by scope; overlapping
  destructive targets are serialized or rejected.
- **Quantitative grants are partitioned or reserved atomically.** A spend
  ceiling or an action count (for example "send 1 message", "spend up to $5")
  is either statically partitioned among parallel subagents at spawn time or
  metered through one centralized kernel counter with pre-execution reservation
  ([020](020-cost-control.md) §2); concurrent workers can never race past the
  ceiling.

### 8. Failure behaviour

- Kernel unavailable or classification ambiguous: deny — fail closed.
- Grant expired or plan finished: everything outside the free scope is denied.
- The user can revoke a grant at any moment; running tasks stop at the next
  kernel check.
- Full permission changes consent only: no permission mode lifts a deny or an
  invariant, and an unattended Ask parks rather than allows
  ([102](102-full-permission.md) §1, §5).
- Every decision — allow, deny, ask — is logged with the effect class and the
  target.

### 9. Boundary

v1: effect metadata for built-in tools, a project policy file, the plan
manifest, the approval screen, grant enforcement, board-log audit,
checkpoint/trash/worktree insurance, and secrets-broker integration. No
user-authored effect scripts, no learned risk classifier, and no third-party
plugin effect declarations without review.

## Rationale

- Approval fatigue is a real failure mode: many prompts produce rubber-stamping,
  so safety comes from fewer and better-structured consent points, not from
  more prompts.
- The kernel must hold the classification because the model cannot be trusted to
  recognize irreversibility and untrusted input can steer it.
- An exact-scope plan grant makes "nothing is asked after approval" true without
  turning approval into a blank check: anything unlisted is denied and treated
  as a plan defect.
- Reversibility insurance keeps the irreversible list short enough to read,
  which is what lets the agent run with broad autonomy.
