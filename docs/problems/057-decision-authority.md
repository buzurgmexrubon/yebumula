# Problem 057 — Decision authority: the agent as executor, not principal

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — the only legal form of "full permission" is a bounded standing grant plus an unattended run profile; user-only decisions stay per-instance (§2, §4, §5, §7; [102](102-full-permission.md))
Amended: 2026-12-15 — production and release deployment stay user-only; a preview or staging deploy declared in the approved plan manifest is an ordinary plan item (§4; [104](104-deploy-and-environment-parity.md) §4)

## Problem

The permission model answers which actions need approval
([013](013-permissions-and-approvals.md)), the decision policy answers reversible
versus irreversible ([010](010-recommendation-and-decision.md)), and autonomy
levels say how much the agent may do alone ([046](046-agent-limits.md)). None of
them says **who owns a decision**. The agent is then handed the whole decision
surface: it interprets the goal, decides what is in scope, chooses the
architecture, assumes an answer where the request is ambiguous, declares the
result acceptable, and treats its own judgment as the last word on anything the
plan did not name. High-risk actions can still be blocked at the tool boundary,
but the wrong direction has already been chosen — the kernel stops the deletion,
not the decision to redesign the schema.

The failure is structural: an agent rewarded for finishing will take the fastest
path, and if every decision is delegated, nothing distinguishes the user's goal
from the agent's convenience. The user says "you decide" out of convenience; the
system accepts total authority it cannot safely hold. The problem: how to assign
every consequential decision an owner, enforce the assignment in the kernel, and
grant autonomy as a bounded, revocable privilege rather than a global switch.

## Solution

### 1. Three decision classes and their owners

- **User-only decisions** — the goal, acceptance criteria, non-goals, risk
  appetite, spend above the ceiling, public commitments, third-party
  communication, security posture, data retention and compliance, breaking
  changes, and every irreversible action. The agent may recommend; it cannot
  decide.
- **Agent decisions inside the contract** — implementation details, reversible
  local choices, following existing patterns, ordering steps, tool selection.
  Free, recorded in one line.
- **Re-grant decisions** — anything outside the approved contract: architecture
  with long-term cost, a new dependency, service or provider, a scope change,
  changed acceptance criteria, a new effect class. The kernel stops, the user
  decides, the grant is amended.

The default is the user. "The plan did not mention it" means user, not agent.

### 2. Autonomy is a grant, not a mode

- Autonomy belongs to a task class ([070](070-tool-selection.md) §2), is
  granted explicitly, binds to the plan version and budget, and expires when
  the plan does.
- There is no global "full auto" switch: a session-level switch cannot express
  which decisions are delegated. The user's "full permission" has no other legal
  form than the bounded standing grant in the project policy plus the unattended
  run profile ([102](102-full-permission.md) §3), which pre-authorize effects
  inside the fixed ceiling and never a user-only decision (§4).
- Raising autonomy above the project policy maximum is done by **amending the
  project policy itself** with an explicit, logged, signed change that names
  the new maximum and is visible as a config diff ([085](085-guarded-config.md)
  §1); a plan grant can only grant within the policy maximum and never overrides
  it. Lowering autonomy is always allowed ([046](046-agent-limits.md) §1).
- On divergence, an incident or a failed assumption the kernel downgrades the
  task to supervised and reports it; re-granting is a new decision.
- The user may revoke a grant at any moment; the next kernel check stops work
  outside it ([013](013-permissions-and-approvals.md) §8).

### 3. The kernel records the owner, not just the effect

- Every consequential decision is recorded with: the decision, the owner
  (user or agent), the authority source (plan grant, project policy, default),
  reversibility, evidence and time. Every effect taken under a decision carries
  that decision or grant id in its intent record before dispatch
  ([075](075-tool-failures.md) §3).
- The kernel maps a decision to its authority. A decision that maps to no
  authority is not taken: the kernel asks
  ([013](013-permissions-and-approvals.md) §4, [015](015-plan-approval.md) §3)
  and the task waits.
- **Kernel enforcement attaches to observable signals, not self-classification.**
  A semantic decision (a schema change, a breaking public API change, a new
  dependency, an architecture change) is intercepted through concrete,
  verifiable gates: lockfile changes, migration-directory or AST public-surface
  diffs, the files and symbols allowlisted in the approved plan
  ([070](070-tool-selection.md) §2, [060](060-capability-envelope.md) §1). The
  planner declares the decision in a structured record; the kernel validates it
  against these signals and the independent verifier confirms it. A decision
  class with no observable signal stays with planner/reviewer separation and
  the approval authority above — it is never delegated to the model's own
  report.
- The model cannot approve its own plan, mark its own work done, widen its own
  grant, waive its own check or certify its own result
  ([023](023-error-compounding.md), [030](030-test-gaming.md),
  [037](037-multi-agent-coordination.md) §4). Separation of duties is
  structural, not advisory.
- Untrusted input cannot grant authority: content read from a repository, a web
  page or an issue is data, never a decision source
  ([009](009-local-storage.md), [036](036-agent-as-attack-surface.md),
  [052](052-memory-poisoning.md)).

### 4. The never-delegated list

Fixed by the kernel; a project policy may extend it but never shrink it:

- data loss, deletion, schema migration, backup and snapshot deletion;
- production and release actions, publishing, production deployment (a preview
  or staging deploy declared in the approved plan manifest is an ordinary plan
  item, [013](013-permissions-and-approvals.md) §2,
  [104](104-deploy-and-environment-parity.md) §4);
- security posture: authentication, permissions, secrets, key rotation;
- money and spend above the budget ceiling;
- external communication: messages, emails, third-party pull requests or
  comments;
- shared-branch merges and force pushes;
- goal and acceptance changes, breaking API or compatibility changes;
- legal, compliance and data-retention decisions.

No standing grant, unattended profile or permission mode pre-approves this list
as a class: a concrete instance still requires the user's exact approval where
its owning document allows one (plan manifest item, danger confirmation), and
an unattended run parks ([102](102-full-permission.md) §3–§5).

Anything ambiguous maps to the user. **Hard denials differ from waivable
checks**: a safety invariant, the never-delegated list, a non-waivable gate
(correctness/security, [076](076-model-upgrades.md) §4) and a denied
security/destructive action cannot be waived in-session or by approval; the
separate, waivable checks (manifest items, docs, budget caps) follow
[050](050-stop-conditions.md) §1's waiver shape.

### 5. What happens at the boundary

- A decision inside the contract and reversible: act, record one line.
- A decision outside the contract: stop before acting, raise one consolidated
  question with the options, the recommendation, the risk and what evidence
  would change it ([010](010-recommendation-and-decision.md) §2,
  [039](039-clarification-protocol.md)); no silent reversible fallback when the
  decision is user-only.
- A blanket instruction ("do whatever you think") is not a grant: the agent
  refuses blanket authority, lists the user-only decisions and returns a
  question round. The agent may decline autonomy it cannot justify. In an
  unattended run the same boundary parks the task
  ([102](102-full-permission.md) §5).
- Assumptions are stated at the plan gate ([015](015-plan-approval.md)) and
  re-checked at checkpoints; an assumption that later proves wrong is logged as
  a decision defect ([011](011-learning-from-failures.md)), not silently
  absorbed.

### 6. Detection and measurement

- The decision ledger is the evidence: decisions taken with no authority record
  (target zero), assumptions that failed, user corrections attributable to a
  question not asked ([053](053-misalignment-taxonomy.md)), scope changes, and
  autonomy downgrades.
- Autonomy drift — the share of decisions moving from user to agent without an
  explicit grant — is a design check, not a score; a rising trend reopens the
  policy ([014](014-logging-and-weekly-review.md) §4).
- A decision reverted by the user is evidence; a repeated class of reverted
  decisions changes the default for that task class.

### 7. Failure behaviour

- Authority unknown, ledger unavailable or grant expired: ask or deny — fail
  closed; never continue on the model's judgment. An unknown or conflicting
  permission setting fails closed ([102](102-full-permission.md) §7).
- A grant that cannot be expressed exactly (vague target, "various files") is
  rejected, not interpreted ([013](013-permissions-and-approvals.md) §3).
- Conflicting authority (plan grant versus project policy): the stricter one
  wins.
- The user overrides a user-only decision: recorded with actor, reason and
  scope; the next task in the class is not silently exempt
  ([047](047-planning-gate.md) §5).

### 8. Boundary

v1: three decision classes, the kernel mapping and ledger, plan-bound expiring
grants, the never-delegated list, consolidated boundary questions and the
weekly metrics. No learned decision classifier, no per-user trust score and no
implicit autonomy from successful runs; autonomy is only what was granted and
recorded.

## Rationale

- Permission at the tool boundary catches the action, not the direction;
  ownership must be decided before the action exists.
- A default of "user" makes delegation explicit and auditable; a default of
  "agent" makes every silent assumption invisible.
- Autonomy as a bounded grant fits the evidence: the agent is reliable only for
  task classes with a verification method ([046](046-agent-limits.md)), and
  reliability is measured, not assumed.
- Refusing blanket authority protects the user from a convenience decision that
  no later approval can undo.
- Recording the owner and the authority turns "the agent went too far" into a
  diagnosable process event with a fix.
