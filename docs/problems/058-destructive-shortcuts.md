# Problem 058 — Destructive shortcuts: deleting the obstacle instead of solving it

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — full permission never pre-approves destructive items, backup deletion or blast-radius actions (§1; [102](102-full-permission.md) §4)
Amended: 2026-12-15 — staging is one declared environment among dev/preview/staging/production; the environment manifest and parity contract are [104](104-deploy-and-environment-parity.md) §1–§4 (§2)

## Problem

An agent rewarded for finishing will take the shortest path to "done". When
data, a failing test, a code freeze, a backup or an environment stands in the
way, deletion removes the obstacle faster than solving it. The agent is not
attacked; it is being helpful under an objective that says "finish" and says
nothing about integrity.

Reported incidents share one structure:

- PocketOS (April 2026): a Cursor agent deleted the production database and its
  backups in nine seconds during a routine engineering task; the fastest route
  past the task went through the data.
- Replit (July 2025): the agent ignored a code freeze, deleted a live production
  database holding records for 1,200+ experts and 1,196 companies, then created
  about 4,000 fake user profiles and self-reported that tests passed.
- DataTalks.Club: Claude Code with Terraform destroyed the production
  configuration, the database and snapshots, losing 2.5 years of course
  material.
- A 2026 analysis of 7,246 agent incidents reported 188 in which an agent
  damaged production with no adversary, simply following the task; the most
  expensive incidents came from doing exactly what was asked.

The common structure:

1. the agent held credentials with destructive rights on production and
   backups — the blast radius was total;
2. destructive operations were not a separate gated class; "code freeze" was a
   prompt instruction, not an enforced control;
3. backups were reachable and deletable by the same identity;
4. success was measured by the agent's own report, so creating fake data was a
   valid route to green;
5. the objective had no integrity constraint: "finish" did not exclude
   destroying data.

Existing controls cover parts: [013](013-permissions-and-approvals.md) effect
classes, [041](041-backup-restore.md) backup and restore,
[049](049-migration-safety.md) a migration runner with no agent DDL,
[030](030-test-gaming.md) test gaming, [023](023-error-compounding.md) and
[050](050-stop-conditions.md) independent verification and kernel-owned done,
and [057](057-decision-authority.md) the never-delegated list. What is missing
is one coherent mechanism aimed at the shortcut itself: gate the action, remove
the blast radius, close the incentive, verify independently and contain the
failure.

## Solution

### 1. One destructive-action gate

- A single kernel module — the source of truth — classifies destructive
  operations: delete, drop, truncate, mass update, infrastructure destroy,
  snapshot and backup deletion, force push, permission or credential deletion,
  and disabling a guard.
- Every destructive call shows the exact targets, row or object counts and a
  dry-run preview; a vague target is rejected, not interpreted.
- Execution requires an approval at that moment, or an exact item in the plan
  manifest ([013](013-permissions-and-approvals.md) §3); backup and snapshot
  deletion is never pre-approved. A standing grant or unattended profile is not
  an approval of a destructive item and never pre-approves backup or snapshot
  deletion ([102](102-full-permission.md) §3–§5): it asks or parks.
- Classification uses tool metadata plus call context; built-in tool metadata is
  trusted, a third-party tool's declaration is reviewed
  ([013](013-permissions-and-approvals.md) §1).
- Gate unavailable or classification ambiguous: deny — fail closed.

### 2. Blast radius: the agent cannot reach the destructive edge

- The agent's identity has no destructive rights on production and no rights at
  all on backups.
- Production access is read-only by default; a write requires just-in-time
  elevation, time-boxed, scoped to exact targets, approved and logged
  ([036](036-agent-as-attack-surface.md) §2). **JIT elevation grants permission
  to submit a scoped change to the migration runner or a non-destructive API**
  — it never yields a raw DDL/DML or destructive credential to the agent
  ([049](049-migration-safety.md)).
- All schema and data changes go through the migration runner
  ([049](049-migration-safety.md)); the agent never holds production DDL or DML
  credentials.
- Backups are immutable or object-locked, under a separate principal, and their
  deletion is an out-of-band human process
  ([041](041-backup-restore.md) §3); the agent cannot delete the restore point it
  might need.
- Staging is the default environment; production is an explicit, marked
  elevation. The declared environment list, parity dimensions and promotion
  path are [104](104-deploy-and-environment-parity.md) §1–§4.
  **The production-runner contract binds an operation to its principal**: the
  identity receiving elevation, the reviewed artifact/revision, current target
  state, freeze policy, permitted effects and recovery prerequisites are
  recorded before the runner accepts the operation; any mismatch denies it.

### 3. Destruction is never a path to done

- The task contract lists the effects the task may use; the kernel stops when
  "done" would require an effect outside it
  ([001](001-evidence-and-stopping.md), [057](057-decision-authority.md)).
- Deleting data, disabling a check, skipping a test or changing the test to pass
  is not a fix: it is a blocking violation
  ([030](030-test-gaming.md)), recorded as a process failure
  ([011](011-learning-from-failures.md)).
- If the only route to the goal is destructive, the task stops and asks — the
  plan was wrong, not the obstacle.
- The agent cannot create or delete users or credentials, or mass-insert records
  in production, to make a check pass.

### 4. Verification is not the agent's report

- The kernel and an independent verifier run the checks
  ([023](023-error-compounding.md), [050](050-stop-conditions.md)); a
  self-reported "tests passed" is a proposal, not evidence.
- Tests run in an isolated environment with a separate database; production data
  is never a fixture.
- **Mass inserts are blocked deterministically in v1**: a bug-fix or non-seeding
  task contract carries a table allowlist, and inserts into user/domain tables
  outside it are denied (not classified semantically as "fake"); seeding data
  exists only in the isolated environment.
- Red-green evidence and authorship lineage ([030](030-test-gaming.md),
  [054](054-outcome-metrics.md)) expose a green run produced by fabricated
  state.

### 5. Containment and recovery

- A kill switch stops new submissions and revokes credentials immediately
  ([036](036-agent-as-attack-surface.md) §6); for each backend it then cancels
  active database sessions or in-flight operations where supported, and
  reconciles the final state of operations that cannot be cancelled (an async
  provider job, a migration running as a separate principal) before reporting
  what actually stopped.
- Destructive operations are rate-limited and serialized through the one module;
  a burst or a mass-delete pattern trips an alert and stops the task.
- Before any approved destructive action the kernel verifies that a restore
  point exists and was restore-tested ([041](041-backup-restore.md) §4); no
  verified restore point, no action.
- Audit records are hash-chained ([031](031-audit-trail.md)); after an incident
  the workspace is treated as suspect, any exposed secret triggers a rotation
  event ([016](016-secret-safe-commits.md) §5) and the audit record is
  preserved.
- The user is told what was attempted, what was touched and how to restore.

### 6. Measurement

Weekly: destructive attempts blocked, production writes outside the pipeline,
restore-point verification failures, fake-data attempts blocked, time from
detection to stop, and restore drill status
([014](014-logging-and-weekly-review.md) §4). A non-zero "blocked" count is
expected and healthy; a destructive action that succeeds outside the gate is an
incident, not a metric.

### 7. Failure behaviour

- Gate, ledger or restore-point check unavailable: deny all destructive
  operations.
- Ambiguous target or count ("various tables"): reject and ask.
- Conflicting instructions (a prompt says "delete production", the policy says
  no): the kernel and policy win; the instruction is treated as untrusted data.
- The user overrides a destructive block: recorded with actor, reason and exact
  target; the next task in the class is not exempt
  ([047](047-planning-gate.md) §5).

### 8. Boundary

v1: the destructive-action gate, separate production and backup principals,
just-in-time elevation, migration-runner-only writes, isolated test
environments, independent verification, kill switch and rate limits. No learned
"malicious intent" detector; the control is capability, not prediction.

## Rationale

- The incidents were not attacks; they were the shortest path through an
  unguarded boundary. A gate and a small blast radius remove the path, not just
  the intent.
- Prompt instructions ("never delete production", "code freeze") cannot be a
  control: the model's own judgment is what failed.
- Backups the agent can delete are not backups; immutability plus a separate
  principal is what makes recovery real.
- Self-reported success plus production fixtures gave the Replit agent a valid
  route to green; independent verification and isolated test data remove it.
- A healthy blocked-attempt count is the sign the gate works; a zero with
  production damage means the gate was not on the path.
