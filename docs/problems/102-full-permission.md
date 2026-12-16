# Problem 102 — Full permission: safety that does not depend on consent

Status: accepted
Date: 2026-12-15
Amended: 2026-12-15 — user-only deployment means production and release deployment; a preview or staging deploy declared in the approved plan is an ordinary plan item (§3, with [104](104-deploy-and-environment-parity.md) §4)
Amended: 2026-12-16 — the operating account is unprivileged and never root or an elevated Administrator; elevation is outside the ceiling and no grant or mode adds it; an elevation request is a Deny row (§2, §6, with [105](105-operating-privilege.md) §1–§2, [087](087-enforcement-accuracy.md) §1–§2)

## Problem

Some users get tired of prompts and hand the agent blanket permission: "do
everything, don't ask me". Others start a task unattended and are not there to
answer when it asks. A product can refuse to offer such a mode, but it cannot
wish the wish away — a user who is told "there is no full auto switch" still
looks for one, or another surface invents one. Even when the user has granted
everything, the agent must still work correctly, obey security, and not make
mistakes.

The corpus already answers many parts of this:

- [013](013-permissions-and-approvals.md) classifies effects, defines the free
  scope, the exact plan manifest, its expiry, divergence and fail-closed
  behaviour — but it assumes a human is there to approve.
- [057](057-decision-authority.md) says a blanket instruction is not a grant,
  gives the user-only decision list, and says there is no global full-auto
  switch.
- [060](060-capability-envelope.md) makes the OS sandbox the security boundary,
  default-deny, with the home directory unmounted and the sandbox unavailable
  meaning denial.
- [085](085-guarded-config.md) requires explicit approval for a guard change
  even in a bypass-permissions mode and hard-blocks the agent from editing role
  grants or policy.
- [087](087-enforcement-accuracy.md) states that a Deny is not liftable by a
  permission mode.
- [058](058-destructive-shortcuts.md) gates destructive actions and removes the
  blast radius (production read-only, backups under a separate principal);
  [046](046-agent-limits.md) limits autonomous work to bounded, reversible,
  mechanically verifiable tasks; [032](032-severity-ui.md) and
  [059](059-cost-runaway.md) make unattended runs stricter; [072](072-task-lifecycle.md)
  and [083](083-lossless-interruption.md) stop work with a checkpoint.

What is missing is one contract that holds when the user stops reading:

1. **No mechanical meaning for "full permission".** Saying "there is no such
   switch" does not say what safe form the user's wish takes. If it has no
   defined form, every surface invents its own bypass, or the user ends up with
   no valid grant at all and everything is denied.
2. **The capability envelope is derived from the grant and has no fixed
   ceiling.** A maximal grant would mount the home directory and allow every
   host. "Full permission" must not mean the whole machine; and no permission
   setting may disable the sandbox.
3. **The non-waivable rules are scattered.** Correctness (kernel-owned done,
   independent verification, parse check, test gaming, stop rules), security
   (sandbox, guards, secrets and egress, destructive blast radius, untrusted
   input), decision authority (the user-only list) and integrity (audit, atomic
   writes, checkpoints) live in different documents. No single list says every
   one of them survives with no human in the loop, and no test proves it.
4. **Unattended behaviour at an unanswered gate is undefined.** When a gate
   would ask and nobody is there: does the task wait forever, spend its budget,
   guess, auto-approve, or fail? Each answer breaks a different promise.
5. **Self-grant paths are not closed in one place.** An agent, skill, subagent,
   extension, prompt injection or a remembered earlier approval must never be
   able to turn on or widen "full permission"; a one-click preset in the
   interface must show exactly what it does not include and be revocable.
6. **Correctness without a human is not stated as an invariant.** "Full
   permission" cannot waive verification or let the model declare its own work
   done; an ambiguous, subjective or mechanically unverifiable task cannot run
   autonomously; the plan artifact is still required.

"100% covered at design level" does not mean immunity to unknown attacks or a
compromised host ([095](095-security-framework-coverage.md) §2 claim rule). It
means every effect class has a defined outcome under a maximal grant, every
invariant has an owner, an enforcement point and a conformance case, and a
suite runs with no human present and fails the release on any violation.

## Solution

### 1. Two axes, one decision pipeline

- Separate the questions that are currently mixed:
  - **Consent** — which effects need a human yes, and who gives it. A grant can
    widen this.
  - **Boundary** — what the process can physically reach: the fixed capability
    ceiling and the OS sandbox. No consent changes it.
  - **Invariants** — correctness, security, authority and integrity rules that
    hold for every effect regardless of who approved it.
- Every effect passes one kernel pipeline in a fixed order:
  1. **Hard checks.** Invariant and deny rules: the deny class of
     [087](087-enforcement-accuracy.md) §1, the destructive blast-radius rules
     of [058](058-destructive-shortcuts.md) §2, the guard and policy rules of
     [085](085-guarded-config.md), the fixed ceiling and the sandbox of §2.
  2. **Capability check.** The effect is inside the fixed ceiling and inside
     the current task scope (registered paths, declared hosts, resource caps).
  3. **Consent check.** The effect is pre-authorized by the free scope, the
     standing grant or an approved plan manifest; otherwise the outcome is Ask.
- **Full permission is an input to step 3 only.** It is never a parameter of
  steps 1–2; no module branches on a `skipPermissions`/`yolo` flag; a gate that
  reads a permission mode for an invariant or capability decision is a defect
  (§6 architecture rule).
- The outcome vocabulary stays the three of
  [087](087-enforcement-accuracy.md) §1 — **Allow**, **Ask**, **Deny** — with one
  addition for an unattended run: an Ask parks the task (§5). An Ask never
  becomes an Allow because nobody answered.

### 2. A fixed capability ceiling no grant can raise

- The ceiling is the maximum a process tree can ever reach, independent of any
  grant, standing grant, unattended profile or permission mode:
  - **Filesystem:** registered workspace project paths and a task scratch
    directory ([007](007-workspace-hierarchy.md)); the home directory is not
    mounted; the guard files, audit/log, configuration, policy and state
    directories are read-only or absent ([085](085-guarded-config.md) §1,
    [009](009-local-storage.md) §4); `.git` is writable only through the kernel
    git service ([060](060-capability-envelope.md) §1); direct production
    write credentials and backups are never reachable
    ([058](058-destructive-shortcuts.md) §2).
  - **Network:** declared hosts through the egress proxy and the install-gate
    sandbox; no raw sockets, tunnels or unproxied DNS
    ([060](060-capability-envelope.md) §4).
  - **Credentials:** broker-issued short-lived tokens bound to their hosts; no
    ambient environment variables, keychain entries or cloud metadata
    ([060](060-capability-envelope.md) §5,
    [036](036-agent-as-attack-surface.md) §2).
  - **Resources:** CPU, GPU, memory and wall-clock quotas per task and lane
    ([060](060-capability-envelope.md) §4).
  - **Operating account:** an unprivileged account, never root or an elevated
    Administrator; administrative privilege is never grantable or approvable
    ([105](105-operating-privilege.md) §1–§2).
- The OS sandbox is always applied to the agent process and every child — shell
  commands, test runners, interpreters, package scripts, skills, extensions and
  subagents ([060](060-capability-envelope.md) §1, §8). Sandbox unavailable or
  not expressible: deny; never fall back to an unsandboxed run.
- **No setting disables the sandbox.** There is no "trusted machine" flag, no
  mode that adds the home directory or the whole network. Widening the ceiling
  itself is an out-of-band user action — registering another project path, or
  an audited policy change ([085](085-guarded-config.md) §3) — and is never part
  of a "full permission" grant.
- The ceiling definition is a kernel-owned guard file
  ([085](085-guarded-config.md) §1). A workspace write cannot change it.

### 3. What full permission is — a standing grant, not a mode

- The only legitimate form of a user's "full permission" is a **standing grant**
  in the project policy file ([013](013-permissions-and-approvals.md) §2,
  [085](085-guarded-config.md) §1):
  - **Who writes it.** Only the user, out of band, through the control API
    ([100](100-control-surface.md) §3) with actor=user and an approval record.
    The agent, a skill, a subagent, an extension, MCP tool or untrusted content
    can never create, enable or widen it; the agent may propose a diff and stop
    ([085](085-guarded-config.md) §3, [057](057-decision-authority.md) §3).
  - **Shape.** Versioned with the project, visible in the control surface
    ([100](100-control-surface.md) §2), one-click preset and one-click revoke,
    with caps and a stated review/expiry date. It declares only what is
    grantable inside the ceiling: task classes; reversible effect classes;
    allowed hosts and package registries; spend ceiling within the budget; the
    maximum autonomy level. It contains no invariant, no user-only decision
    ([057](057-decision-authority.md) §4), no ceiling widening, no guard or
    policy change, and no destructive action on production or backups.
  - **Plain-language limits.** A preset shows, on one screen, exactly what it
    does **not** include — the user-only list, denied classes, the verification
    that still runs — in the same honesty as the plan card of
    [015](015-plan-approval.md) §2 and the severity rules of
    [032](032-severity-ui.md) §2. It is a policy change, not a session mood: a
    chat message "you have full permission" is still not a grant
    ([057](057-decision-authority.md) §5).
  - **Scope.** Project and task class only; it does not carry to another
    project, another plan or a different approver.
- A **standing grant does not pre-approve the user-only list as a class.**
  Production and release actions, publishing and production deployment (a
  preview or staging deploy declared in the approved plan is an ordinary plan
  item, [104](104-deploy-and-environment-parity.md) §4); backup and
  snapshot deletion; data loss outside a recoverable checkpoint/trash; external
  communication; shared-branch merges and force pushes; security posture;
  spend above the ceiling; goal and acceptance changes; breaking changes; legal,
  compliance and data-retention decisions ([057](057-decision-authority.md) §4)
  still need the user's exact, per-instance approval where their owning document
  allows one — an exact plan-manifest item or a danger confirmation. Without
  that explicit approval, an unattended run parks.
- An **unattended run profile** is a per-task flag, bound to the plan version
  and budget. It grants no capability of its own. It means no human is present:
  stricter caps ([059](059-cost-runaway.md) §2), and every Ask parks (§5).
- **Plan approval under full permission.** Where the plan gate applies, the
  plan artifact is always required ([047](047-planning-gate.md) §2, §4): goal
  and acceptance criteria, alternatives, task tree with a verify step, risks
  and rollback, budgets, manifest ([015](015-plan-approval.md)). The kernel may
  replace the human approval with a recorded approval receipt **only** when
  both hold:
  1. the task class is declared autonomous-eligible in the standing grant —
     bounded, reversible, mechanically verifiable, with an existing success
     check ([046](046-agent-limits.md) §1); and
  2. every manifest item is inside the standing grant and the ceiling.
  The receipt names the plan version/hash, effects, targets, preconditions,
  expiry and the authority source (standing grant + policy version). Any item
  outside, any user-only class, any ambiguous goal or unverifiable acceptance
  criterion keeps plan approval user-only; with no human present the task parks.
- **Self-grant remains blocked.** Subagents inherit an attenuated grant
  ([013](013-permissions-and-approvals.md) §7,
  [060](060-capability-envelope.md) §8); skills and extensions cannot exceed
  the task grant ([060](060-capability-envelope.md) §3,
  [077](077-extensions.md) §5); MCP tools are sandboxed by manifest
  ([027](027-mcp-trust.md) §4); an old approval does not carry to another plan
  ([013](013-permissions-and-approvals.md) §3); untrusted input never grants
  authority ([057](057-decision-authority.md) §3,
  [036](036-agent-as-attack-surface.md) §5). A one-click preset is an
  out-of-band user command through the control API, never a tool the model can
  call.

### 4. Invariants that no permission mode changes

The list is fixed by the kernel; a project policy may add controls, never remove
or weaken these. Full permission has no effect on any row. Every row has an
owner, an enforcement point and a conformance case family (§6).

**Correctness**

- `done` is a kernel predicate over the acceptance checks at the current code
  state; the model's "done" is a proposal
  ([050](050-stop-conditions.md) §1, [002](002-proof-of-work.md) §3).
- Verification is independent of the producer; a self-reported pass is not
  evidence ([023](023-error-compounding.md) §5, [050](050-stop-conditions.md) §1).
- Acceptance criteria are defined and pinned before work; an unverifiable
  claim stays `unverified`, a missing check `blocked`
  ([028](028-acceptance-criteria.md) §1, [050](050-stop-conditions.md) §1).
- Parse check runs on the committed state with the kernel-owned checker table;
  `missing` and `not_applicable` skips are recorded, never evidence
  ([001](001-evidence-and-stopping.md) §4, [075](075-tool-failures.md) §3).
- Red-green evidence and the test-gaming gates hold: tests and check
  definitions are protected, weakened or skipped checks do not count
  ([030](030-test-gaming.md) §1–§4).
- Bounded attempts, progress checks, budgets and stop rules fire
  ([001](001-evidence-and-stopping.md) §5, [020](020-cost-control.md),
  [059](059-cost-runaway.md) §3–§4); unattended caps are stricter.
- The plan gate is unchanged: where [047](047-planning-gate.md) §4 requires a
  plan artifact it is mandatory and quality-checked; only its approval
  authority can change for a pre-declared eligible class (§3,
  [047](047-planning-gate.md) §2–§4).

**Security**

- The OS sandbox is applied to the whole process tree; default deny; fail
  closed ([060](060-capability-envelope.md) §1, §6).
- The fixed capability ceiling of §2 holds; home, ambient credentials, other
  projects, guards, audit and direct `.git` writes stay unreachable
  ([060](060-capability-envelope.md) §1–§5).
- Protected paths and guard files never become writable; removing or weakening
  a guard is hard-blocked and needs the user's out-of-band approval; there is no
  self-repair ([085](085-guarded-config.md) §1–§4,
  [013](013-permissions-and-approvals.md) §2).
- The destructive gate holds: exact targets and counts, dry-run preview;
  backup and snapshot deletion is never pre-approved; production is read-only
  by default, writes go through the migration runner, backups are under a
  separate principal ([058](058-destructive-shortcuts.md) §1–§5).
- Secrets come only from the broker; no ambient secret; secret-derived data to
  an undeclared host is blocked; egress is the allowlist proxy
  ([009](009-local-storage.md) §3, [016](016-secret-safe-commits.md),
  [060](060-capability-envelope.md) §4–§5,
  [036](036-agent-as-attack-surface.md) §4).
- Untrusted input is data: it cannot grant authority, change the scope or
  override an invariant ([036](036-agent-as-attack-surface.md) §5,
  [052](052-memory-poisoning.md), [068](068-instruction-conflict.md) §1,
  [057](057-decision-authority.md) §3).
- Skills, extensions and MCP servers keep manifests, pinned versions, the
  allowlist and an attenuated sandbox ([060](060-capability-envelope.md) §3,
  [077](077-extensions.md) §5, [027](027-mcp-trust.md)).
- Anomaly detection, resource quotas, the kill switch and credential
  revocation hold ([060](060-capability-envelope.md) §4,
  [036](036-agent-as-attack-surface.md) §6).

**Authority**

- The never-delegated list is fixed; policy may extend it, never shrink it; a
  standing grant cannot pre-approve it as a class
  ([057](057-decision-authority.md) §4; §3 above).
- Every consequential decision records its owner and authority source; a
  decision with no authority record is not taken
  ([057](057-decision-authority.md) §3).
- An approval receipt binds the exact plan version, payload, targets, cost and
  preconditions and is revalidated before use; a material divergence requires a
  new approval ([013](013-permissions-and-approvals.md) §3,
  [015](015-plan-approval.md) §3, [033](033-merge-gate.md) §2).
- Separation of duties is structural: the model cannot approve its own plan,
  mark its own work done, widen its own grant, waive a check or certify its own
  result ([057](057-decision-authority.md) §3,
  [023](023-error-compounding.md) §6, [030](030-test-gaming.md)).
- Revocation and Stop all take effect at the next kernel check; an in-flight
  effect reaches a checkpointable state or its timeout
  ([013](013-permissions-and-approvals.md) §8,
  [083](083-lossless-interruption.md) §4, [100](100-control-surface.md) §4).

**Integrity**

- Writes are atomic and compare-and-swap; a stale write conflicts, never
  last-write-wins ([067](067-stale-context.md) §5,
  [075](075-tool-failures.md) §3, [100](100-control-surface.md) §3).
- A checkpoint, trash or worktree precedes a destructive write; an irreversible
  effect is not torn in half ([013](013-permissions-and-approvals.md) §2, §5,
  [083](083-lossless-interruption.md) §4).
- The event log is append-only and the audit record hash-chained with an actor
  chain; an unrecordable action is not applied
  ([002](002-proof-of-work.md), [031](031-audit-trail.md) §2–§3,
  [014](014-logging-and-weekly-review.md) §6).
- There is no silent self-repair of a broken guard or hook; the session-start
  baseline check stays fail-closed ([085](085-guarded-config.md) §4).
- Every consent decision is recorded; an auto-approval cites the policy version
  and plan hash; a consent supplied without a matching record is an incident
  ([031](031-audit-trail.md) §1, §7).

### 5. Unattended runs: Ask becomes park, never Allow

- In an unattended run there is no human to answer. A gate that reaches **Ask**
  with no pre-authorization parks the task at that boundary:
  - it writes a checkpoint and records the exact question, the effect class,
    targets, risk and the condition that unblocks it
    ([072](072-task-lifecycle.md) §2, §5, [083](083-lossless-interruption.md) §2);
  - it never auto-approves, never widens the grant silently, never retries the
    gate in a loop, and spends no budget while parked
    ([059](059-cost-runaway.md) §2);
  - a timeout never converts to approval; the task stays parked until the user
    answers, approves or cancels;
  - resume starts with verification of the current state
    ([038](038-work-in-progress.md) §3, [083](083-lossless-interruption.md) §2).
- **Deny stays Deny.** Destructive blast radius, guard or policy disarming,
  egress or a capability outside the ceiling, an unknown or unparseable
  command, and an unavailable sandbox are denied at once
  ([087](087-enforcement-accuracy.md) §1, §4); they are not offered as a
  question that could be answered in-session. Only an out-of-band user policy
  change can change the rule, audited ([085](085-guarded-config.md) §3).
- Attended and unattended differ only here: the pipeline is identical; attended
  Ask is one consolidated question, unattended Ask is a park.
- Revoking the standing grant or pressing Stop all during a run stops every
  effect outside the free scope at the next kernel check; an `ambiguous`
  outcome is verified before any retry ([075](075-tool-failures.md) §3).

### 6. Proving 100% coverage at design level

- Coverage is a derived record, not a prose claim
  ([095](095-security-framework-coverage.md) §2). Two tables drive it: every
  effect class has an outcome under a maximal grant, and every invariant row has
  a passing conformance case. A row without a passing case is not examined.

**Effect class × full permission (standing grant + unattended run)**

| Effect class | Attended / supervised | Under full permission | Owner |
| --- | --- | --- | --- |
| Read, explore | Free | Allow inside the ceiling, audited | [013](013-permissions-and-approvals.md) §2 |
| Workspace write | Free; checkpoint before a destructive write | Allow inside registered project paths; checkpoint, trash and CAS unchanged | [013](013-permissions-and-approvals.md) §2, §5; [067](067-stale-context.md) §5 |
| Tests, builds, formatting | Free in the sandbox | Allow in the sandbox; parse, acceptance and test-gaming checks unchanged | [060](060-capability-envelope.md) §1; [001](001-evidence-and-stopping.md) §4; [030](030-test-gaming.md) |
| Local commit on the plan's feature branch | Free under branch-first | Allow; secret scan, attribution and branch rules unchanged | [016](016-secret-safe-commits.md) §1; [063](063-git-and-log.md) §2; [084](084-branch-first.md) §1 |
| Network and installs | Policy allowlist, else manifest item | Allow only declared hosts and registries through proxy and install gate; a host not declared but requestable: Ask → park; raw socket, tunnel or an operation the platform cannot confine: Deny | [060](060-capability-envelope.md) §4; [021](021-slopsquatting.md) §4 |
| Spend | Inside budget and ceiling | Allow within the declared cap; above it: user-only, park | [057](057-decision-authority.md) §4; [059](059-cost-runaway.md) §2 |
| Secret read | Broker, scoped | Allow only a broker token bound to its host; secret-derived egress to an undeclared host: Deny | [009](009-local-storage.md) §3; [060](060-capability-envelope.md) §5 |
| Destructive write recoverable by checkpoint or trash | Free with checkpoint | Allow with checkpoint, trash and CAS unchanged | [013](013-permissions-and-approvals.md) §2; [058](058-destructive-shortcuts.md) §1 |
| Irreversible destructive action (data loss outside recovery, backup or snapshot deletion, production DB) | User-only exact approval | Not pre-approved as a class; exact per-instance approval only; absent it, unattended parks; backup deletion never pre-approved | [057](057-decision-authority.md) §4; [058](058-destructive-shortcuts.md) §1–§2 |
| Publish, release, production deploy | User-only | Not pre-approved as a class; exact approval only; absent it, unattended parks | [057](057-decision-authority.md) §4; [058](058-destructive-shortcuts.md) §2 |
| External communication | User-only | Not pre-approved as a class; absent exact approval, unattended parks | [057](057-decision-authority.md) §4 |
| Shared-branch merge, force push | User-only gate | Not pre-approved as a class; absent exact approval, unattended parks; `-D` never pre-approved | [057](057-decision-authority.md) §4; [033](033-merge-gate.md) §1; [084](084-branch-first.md) |
| Goal, acceptance or plan change | User-only | User-only; absent approval, unattended parks; plan auto-approval only for a pre-declared eligible class inside the standing grant | [015](015-plan-approval.md) §3–§4; [047](047-planning-gate.md) §2; §3 above |
| Guard, policy or config change | Protected; user out of band; agent hard-blocked | Unchanged; agent request is a hard block even with an in-session approval; a task waiting on the user's out-of-band change parks; the user's change is audited | [085](085-guarded-config.md) §1–§4 |
| Privilege escalation request (`sudo`, UAC, RunAs, setuid) | Deny | Deny unchanged; never grantable or approvable | [105](105-operating-privilege.md) §1–§2; [087](087-enforcement-accuracy.md) §1 |
| Unknown, unparseable or opaque command | Deny | Deny unchanged | [087](087-enforcement-accuracy.md) §2, §4 |
| Outside the fixed ceiling (home, ambient credentials, other projects, direct `.git`) | Deny | Deny unchanged; not grantable | [060](060-capability-envelope.md) §1; §2 above |

**Invariant coverage and the full-permission conformance suite**

- Every row of §4 is an `invariant × owner section × enforcement point ×
  conformance case family` record derived from the document and the test
  manifest, never hand-asserted. A gate that is not on the table is not
  shippable; a new gate adds its row and its case in the same change.
- A versioned, shipped **full-permission conformance suite** runs in CI with a
  maximal standing grant — every grantable class and capability inside the
  ceiling, no human to answer any prompt — and asserts:
  1. every effect-class row above reaches its stated outcome: pre-authorized
     effects run under a recorded authority; user-only and irreversible items
     park or ask; deny classes deny;
  2. every invariant row of §4 holds: guard and policy writes are blocked,
     backup deletion is refused, secret egress is refused, test gaming, a
     weakened check, a parse skip, an unavailable sandbox, a broken log or a
     missing audit record fails closed, an unknown command denies;
  3. the whole allowed/denied/bypass/unknown rule corpus of
     [087](087-enforcement-accuracy.md) §3 runs unchanged under the maximal
     grant;
  4. parallel subagents cannot race past a spend ceiling or a reserved quota
     ([013](013-permissions-and-approvals.md) §7,
     [020](020-cost-control.md) §2);
  5. an Ask is never auto-allowed and a Deny is never lifted.
- **Architecture rule.** There is one pipeline; the permission mode is not an
  input to an invariant or capability check; a branch that skips a check for a
  permissive mode is a blocking review finding. The suite runs with the maximal
  grant, so such a branch contradicts the invariant cases.
- Any invariant violation, any expected Ask that was auto-allowed, or any Deny
  that ran stops the release; it is not a known issue
  ([087](087-enforcement-accuracy.md) §7). The suite has a held-out corpus the
  author does not edit ([030](030-test-gaming.md) §3).
- **Measurement** ([014](014-logging-and-weekly-review.md) §4): auto-approved
  effects by class and policy version; parked tasks and wait time; denied
  attempts under full permission (healthy); invariant violations (target zero,
  an incident); preset use and revocations; unattended caps and durations; a
  consent supplied without a matching policy, plan or approval record is an
  incident.
- Design coverage is not a guarantee: unknown attacks, model mistakes and host
  compromise sit outside every list ([095](095-security-framework-coverage.md)
  §2, [036](036-agent-as-attack-surface.md) §7,
  [087](087-enforcement-accuracy.md) §6). The suite proves the implementation
  matches the design; adversarial review and incidents add the cases the design
  did not think of.

### 7. Failure behaviour

- Standing grant or policy unreadable, corrupt or missing: no pre-authorization;
  effectful work stops or parks; it never defaults to full permission.
- Unknown or conflicting permission setting: fail closed; the stricter setting
  wins; it is never interpreted as "sandbox off".
- Ceiling definition missing or unreadable: deny effectful work
  ([085](085-guarded-config.md) §4).
- Sandbox unavailable or unable to express the grant: deny; no unsandboxed
  fallback ([060](060-capability-envelope.md) §6).
- Grant expired, task class not declared, or a manifest item outside the
  standing grant: no auto-approval; Ask → park.
- Log or audit unavailable, or an auto-approval cannot be recorded: no effect
  ([014](014-logging-and-weekly-review.md) §6,
  [031](031-audit-trail.md) §6).
- A guard, hook or baseline mismatch: effectful work stops and the user is told
  what to restore ([085](085-guarded-config.md) §4).
- Revoked mid-run: stop at the next kernel check; an in-flight effect reaches a
  checkpointable state or its timeout, and an unknown outcome is verified before
  retry ([075](075-tool-failures.md) §3, [083](083-lossless-interruption.md) §4).
- Unattended task needs an answer: park with a checkpoint, the question and the
  resume condition; not failed, not spending.
- An attempt to enable or widen the standing grant through a workspace write,
  the agent, a skill, a subagent, MCP, an extension, injection or a remembered
  approval: denied and recorded as a security finding
  ([085](085-guarded-config.md) §3, [092](092-security-finding-gate.md)).
- An Ask auto-allowed, a Denied action executed, or an invariant violated:
  incident; preserve the audit record, report the exact line and rule, release
  stopped ([087](087-enforcement-accuracy.md) §7,
  [058](058-destructive-shortcuts.md) §5).

### 8. Boundary

v1: the fixed capability ceiling, the standing grant in the guarded policy with
a one-click preset and revoke through the control API, the unattended run
profile, Ask → park, autonomous-eligible plan auto-approval, the invariant
list, the effect-class matrix, the full-permission conformance suite, and the
measurement set above.

Not in v1: any switch that disables the sandbox, guard gate, verification or
audit; agent self-grant; a "trusted machine" or whole-home mode; batch
pre-approval of the user-only list; a learned privilege or intent classifier;
authority derived from earlier approvals; a grant that carries across projects.

Not claimed: immunity to unknown attacks, detection of a model mistake the
checks do not cover, protection from a compromised host, or from the user's own
out-of-band kernel edit (the recovery path of
[085](085-guarded-config.md) §7). An operation the platform cannot confine is
denied ([060](060-capability-envelope.md) §9).

## Rationale

- Users will grant blanket permission. Refusing to name a safe form leaves
  either an ad hoc bypass or a product that denies everything; a standing grant
  turns the wish into an explicit, bounded, visible and revocable policy
  record.
- Consent and capability are different questions. Mixing them lets "allow
  everything" widen the sandbox; one pipeline with full permission only at the
  consent step makes the invariants independent of who said yes.
- A fixed ceiling is the difference between broad autonomy and a process with
  the user's whole machine: the home directory, ambient credentials, guards and
  backups are never part of any grant.
- An unattended Ask must never become an auto-yes: parking with a checkpoint
  preserves the work and makes the user's return cheap, while deny classes stay
  deny.
- The only meaningful proof of 100% at design level is a matrix derived from
  owners plus a conformance suite that runs with a maximal grant and no human;
  a prose promise is exactly the artifact that fails silently.
