# Problem 104 — Deploy and environment parity: the same artifact, verified in the environment it runs in

Status: accepted
Date: 2026-12-15
Amended: 2026-12-16 — persistent environments declare an unprivileged service account; server install, deploy and containers run under it, never root; operating account is a parity dimension (§1–§3, with [105](105-operating-privilege.md) §4)

## Problem

"It works on my machine" is not a joke; it is the moment the distance between
the developer's environment and the real environment becomes a production
failure. One big-bang deploy at the end collects every difference at once:
another OS or runtime version, a different package lockfile, a database engine
one minor version behind, a config key that exists only locally, a file
permission that was granted by hand, a secret present in one place and missing
in another. The tests were green because they ran in the environment they
described, not in the environment the product runs in
([071](071-test-environment-mismatch.md)), and nothing before the release
compared the two.

The corpus already names the pieces around the release moment:

- [071](071-test-environment-mismatch.md) §2–§3 defines evidence fidelity and
  the test-environment fingerprint (runtime, OS, database version,
  configuration keys, lockfile), and says parity is checked, not assumed — for
  a **test run** against its target.
- [090](090-production-readiness-audit.md) §1–§3 audits readiness with evidence
  states, a launch decision record named with revision and environment, and
  post-deploy verification as `unknown` until it runs.
- [033](033-merge-gate.md) §1 gates a merge on a manifest of required checks
  for the exact candidate.
- [058](058-destructive-shortcuts.md) §2 makes staging the default environment
  and production an explicit, marked elevation with a production-runner
  contract; [057](057-decision-authority.md) §4 and
  [102](102-full-permission.md) §3 make deploy a user-only action.
- [049](049-migration-safety.md) §2 requires every migration to be reversible
  or explicitly irreversible and tested; [041](041-backup-restore.md) §4 counts
  a backup only after a restore drill; [078](078-observability.md) §5–§6
  defines the signals and failure behaviour of the trace.
- [018](018-implementation-language.md) §7 packages the product for three
  platforms and [086](086-distribution-drift.md) governs drift of the installed
  rule files.

What no document owns is the **release and environment contract** between all
of these: which environments a project has and what each one must match, how
one built artifact reaches them, when a release is allowed, what rollback
means, what verification makes a deploy complete, and how drift in a running
environment is detected. Without that contract each project invents its own
release: every environment is built differently, a change is tested where it
was written, "deployed" is treated as "working", the previous good version is
gone once overwritten, and there is no root for the agent to compare the
running environment with. The gap is narrow and known — it is the same root
cause as 071 at the release boundary — and it must be closed in one place so
that every project inherits one path from a change to production.

## Solution

### 1. Environments are declared records

- A project declares its **environments** in a versioned environment manifest
  in the project source tree. The manifest is control state, not memory
  ([103](103-memory-map.md) §3 — not memory); changes to it are guarded
  configuration through the Protected Path
  ([085](085-guarded-config.md) §1,
  [013](013-permissions-and-approvals.md) §2) and are audited
  ([031](031-audit-trail.md) §3). The agent proposes a change; it does not
  silently edit the environment.
- Each environment record names:
  - **role** — `dev` (a developer's local workspace; not a release target and
    never evidence for release), `preview` (ephemeral, one per candidate
    change, destroyed when the change closes), `staging` (persistent,
    production-like; the default deploy target,
    [058](058-destructive-shortcuts.md) §2), `production` (where users are);
  - **parity reference** — the environment it must match and the dimensions
    that apply (§2), including declared differences with their reason;
  - **actors** — who and what may deploy to it; production deploy is user-only,
    exact approval per instance, and an unattended run parks
    ([057](057-decision-authority.md) §4,
    [102](102-full-permission.md) §3–§5);
  - **service account** — for a persistent environment, the unprivileged account
    the supervisor, runner and server-side service run under, named
    platform-neutrally (account name plus expected UID/GID on POSIX, or SID and
    non-elevated token state on Windows; a local-first production cell declares
    only "unprivileged, non-elevated"); never root or an elevated
    Administrator, and a mismatch is drift
    ([105](105-operating-privilege.md) §4);
  - **config source** — the key set the environment supplies and where values
    come from (§2);
  - **fingerprint** — the environment fingerprint of [071](071-test-environment-mismatch.md)
    §3 (runtime, OS, database version, configuration keys, lockfile) extended
    to the full parity dimensions of §2;
  - **rollback policy** — the number of retained known-good artifacts and how a
    rollback is exercised (§6).
- The manifest is the declaration; the running environment is checked against
  it (§2, §7). An environment that is not declared does not exist for the
  release gate: a deploy to it is denied, and no parity claim is made for it.
- A project with no deploy target declares one environment list entry with no
  deploy target (`none`); release checks are then not applicable with a live
  waiver ([050](050-stop-conditions.md) §1), never a green.

### 2. Parity is a declared, checked contract

- **Parity is between two named environments** — preview against staging where
  the project declares it, staging against production always — and is stated
  per **dimension**. The fingerprint of [071](071-test-environment-mismatch.md)
  §3 is the single format; this document owns how two environments are compared.
- The dimensions are:
  1. **artifact digest** — identical bits; one build (§3);
  2. **OS and runtime** — platform (OS and architecture) and pinned runtime
     line ([018](018-implementation-language.md) §1, §5);
  3. **dependencies** — lockfile hash and native prebuilds for the platform;
  4. **database** — engine and version, schema revision
     ([049](049-migration-safety.md) §1);
  5. **configuration** — the key set and non-secret values; secrets are
     compared by presence and shape only, never exported or logged
     ([009](009-local-storage.md) §3,
     [071](071-test-environment-mismatch.md) §1);
  6. **external services** — endpoint class (real sandbox or contract-tested
     fake) per [071](071-test-environment-mismatch.md) §1;
  7. **feature flags and runtime limits** — the flag set and the limits that
     change behaviour;
  8. **filesystem permissions** — file modes and executable bits the
     distribution relies on ([018](018-implementation-language.md) §7);
  9. **operating account** — the declared service account of §1 (account name
     plus expected UID/GID or SID and non-elevated token state), compared
     against the observed process identity; a root or undeclared account is a
     mismatch ([105](105-operating-privilege.md) §4).
- A **declared difference** is allowed when the manifest states the dimension
  and the reason (for example, staging uses sandbox credentials and sanitized
  data, [071](071-test-environment-mismatch.md) §1). An undeclared difference
  is a parity mismatch: the deploy is blocked with the differing dimensions
  listed. A mismatch is fixed in the declaration or the build and redeployed;
  the running environment is never patched by hand to match.
- **Config parity** works on the key set: a missing or extra key is a mismatch,
  not a default; environment-specific values are supplied at deploy or run time
  through the environment's config source, never baked into the artifact and
  never stored in a memory file ([103](103-memory-map.md) §3).
- **Parity is checked, not assumed.** The kernel compares the candidate
  artifact's fingerprint with the target environment's declared and observed
  fingerprint before a deploy, and a scheduled drift check compares the
  observed environment with its declaration (§7). A missing fingerprint is not
  a pass: production deploy is blocked with reason `unknown`.

### 3. One artifact, promoted through the pipeline

- **Build once, promote the same digest.** A build produces one immutable
  artifact; its digest is recorded. A deploy to preview, staging or production
  moves that same digest. Rebuilding per environment is a defect: it makes
  "what was tested is what is deployed" unprovable.
- Environment-specific configuration and secret handles are injected at deploy
  or run time from the environment's config source; secrets come through the
  broker and keychain ([009](009-local-storage.md) §3), never from the
  repository, the image or a log line.
- **One deploy path.** Every deploy goes through the same pipeline and runner
  for every environment; there is no manual copy, no ad-hoc command on a
  server, and no second script for "quick fixes". The production-runner
  contract of [058](058-destructive-shortcuts.md) §2 binds the operation to its
  principal and denies any mismatch. The agent never holds production write
  credentials or raw DDL/DML credentials ([058](058-destructive-shortcuts.md)
  §2, [102](102-full-permission.md) §2, §4). Every deploy, runner and
  server-side service runs under the environment's declared unprivileged
  service account — never root, never a container default-root user — and
  deploy over SSH uses that account, not `root@`
  ([105](105-operating-privilege.md) §4).
- **Every deploy is recorded** in the event log: commit and artifact digest,
  environment, environment fingerprint, the release gate record it was approved
  under (§5), rollback target, principal; intent before the effect and outcome
  after ([014](014-logging-and-weekly-review.md) §1–§2,
  [031](031-audit-trail.md) §3). A deploy is idempotent and addressed by one
  operation id, so an ambiguous timeout is reconciled by read-back, never
  blindly repeated ([075](075-tool-failures.md) §2–§3).

### 4. Every change is verified early in a deployed environment

- **The cheap verification happens per change.** When a project declares an
  environment, a candidate change (branch or pull request) deploys
  automatically to a preview or staging environment, and the smoke checks run
  there. The result is a required check in the merge-gate manifest
  ([033](033-merge-gate.md) §1) with the evidence fidelity of
  [071](071-test-environment-mismatch.md) §2, bound to the artifact digest and
  the environment fingerprint it ran in. A green in `dev` is never a
  deployed-environment green.
- The preview environment is disposable and built from the same artifact as the
  release; staging is persistent and production-like. A small project uses an
  ephemeral container from the production image as its preview: it holds the
  declared parity dimensions and is not a second hand-built server.
- The candidate preview or staging deploy is a declared item in the approved
  plan manifest ([013](013-permissions-and-approvals.md) §2) and a required
  check of the merge gate ([033](033-merge-gate.md) §1); it is not a production
  deploy. Production and release deployment stay user-only, exact per instance
  ([057](057-decision-authority.md) §4,
  [102](102-full-permission.md) §3), and an unattended run parks.
- **Production is a marked elevation.** Production deploy happens only after
  the merge gate is green for the exact revision, the release gate of §5
  passes, and the user approves the exact instance
  ([033](033-merge-gate.md) §1, [057](057-decision-authority.md) §4,
  [102](102-full-permission.md) §3). Staging being green is the default path;
  production is never automatic.
- Early verification is what removes the big-bang failure: each difference
  between environments is found per change, while it is cheap, instead of all
  of them at the end.

### 5. The release gate

- A release candidate is the exact merged revision and its artifact digest.
  Its gate uses the same manifest model as [033](033-merge-gate.md) §1, with the
  release checks:
  1. the merge gate of the candidate is green for the exact revision;
  2. preview (when the project declares it) and staging deployed the same
     digest and their smoke checks passed;
  3. migrations were tested up and down on a copy of real data
     ([049](049-migration-safety.md) §2, §5) and the applied schema is
     introspected and compared after deploy
     ([049](049-migration-safety.md) §5);
  4. a verified backup and restore point exists for the affected data, with
     recovery evidence for the exact resources
     ([041](041-backup-restore.md) §4);
  5. a rollback target exists and the rollback path has been exercised (§6);
  6. launch-blocking readiness items are `found`, not `missing` or `unknown`
     ([090](090-production-readiness-audit.md) §2–§3);
  7. for a local-first product, every supported platform cell is green (§8).
- Every blocker state of [033](033-merge-gate.md) §1 applies unchanged:
  `pending`, `failed`, `unknown` and `unavailable` block; a waiver counts only
  when it is live and approved ([050](050-stop-conditions.md) §1,
  [090](090-production-readiness-audit.md) §2). Production is never green by
  omission.
- The **launch decision record** of [090](090-production-readiness-audit.md) §1
  names the deployed revision and environment — with the artifact digest and
  environment fingerprint of §1–§2 as amended there — and the open items; a
  failed control or expired waiver re-opens the launch authorization
  ([090](090-production-readiness-audit.md) §5).

### 6. Rollback is part of the deploy

- **Every deploy names its rollback target**: the last known-good artifact
  digest in that environment, retained and pinned so the new deploy does not
  overwrite it, with a configuration and schema that are compatible or
  revertible. A deploy without a rollback target is denied unless it is
  declared irreversible.
- Rollback is a deploy of the previous artifact through the same path,
  recorded as its own deployment record. It is covered by the release approval
  that named the rollback target; a rollback triggered by a failed post-deploy
  verification runs without a second round and is fully logged.
- A rollback that has never been exercised is a claim, not a capability: the
  rollback path is exercised in staging before it counts, like the restore
  drill of [041](041-backup-restore.md) §4.
- A **genuinely irreversible** deploy (no previous artifact, a forward-only
  schema change, a destructive migration) is allowed only when declared
  irreversible, a verified restore point exists and the user approves it
  explicitly ([049](049-migration-safety.md) §2,
  [058](058-destructive-shortcuts.md) §1).
- **Failed post-deploy verification**: roll back according to the recorded
  plan or halt and alert; no forward-fix without a new approval, no silent
  retry loop ([001](001-evidence-and-stopping.md) §3,
  [075](075-tool-failures.md) §2–§3).

### 7. Post-deploy verification makes a deploy complete

- After a deploy, smoke checks run against that environment: the critical user
  paths of the contract, the dependencies that carry them, the applied schema
  revision, the loaded config and the visible logs and metrics
  ([090](090-production-readiness-audit.md) §2,
  [049](049-migration-safety.md) §5, [078](078-observability.md) §5). A health
  endpoint returning 200 is not evidence of behaviour
  ([090](090-production-readiness-audit.md) §2).
- A deploy has three recorded states: `started`, `deployed` (the effect ran)
  and `verified` (the smoke checks passed). Only `verified` counts as complete
  in the board and the report; a failed smoke is a failed deploy and an
  incident ([014](014-logging-and-weekly-review.md) §4,
  [078](078-observability.md) §6).
- Verification is read-only ([013](013-permissions-and-approvals.md) §2); the
  agent never writes to production. The deploy, the checks and the result share
  one correlation id with the task and the merge that produced them
  ([078](078-observability.md) §1).
- **Drift check.** A kernel job compares the observed environment fingerprint
  with its declaration before each deploy and on a schedule; a mismatch is
  recorded, alerted and blocks the next production deploy until the environment
  is reconciled through its declaration and redeploy. A hand change on a
  server is drift, not a fix.

### 8. Local-first products: user machines are production

- yebumula ships to user machines ([018](018-implementation-language.md) §7);
  for it the **supported host matrix** — OS, architecture, runtime and
  dependency combinations ([018](018-implementation-language.md) §5) — is the
  declared production environment set. Each cell is a production environment
  with the same rules: a release candidate passes the suite and the
  compiled-binary smoke test on every supported cell before it is released
  ([018](018-implementation-language.md) §7), and `yebumula doctor` probes the
  installed environment on the user's machine (runtime check, native adapters,
  executable bits) ([018](018-implementation-language.md) §4, §7).
- A Linux preview or staging environment proves the Linux cell only; an
  unverified cell is `unknown`, never green
  ([090](090-production-readiness-audit.md) §2). The matrix is declared in the
  environment manifest like any other environment (§1).
- This is not [086](086-distribution-drift.md): that document governs drift of
  the installed rule files, this one governs the runtime environment the
  product runs in.

### 9. Measurement

- Per period, from the event log ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md) §1): escaped environment defects by
  environment of first detection (staging, production), parity mismatches
  caught before a deploy, config drift incidents, deploys without an exercised
  rollback target, rollbacks, failed smoke checks, time from merge to
  preview/staging feedback, and platform-cell coverage for released versions.

### 10. Failure behaviour

| Situation | Behaviour |
| --- | --- |
| Deploy target declared as `none` | No deploy and no parity claim; release checks are not applicable with a live waiver, never green. |
| Undeclared environment or invalid/unreadable manifest | Fail closed: no deploy; report the defect. |
| Fingerprint mismatch | Block the deploy and list the differing dimensions; fix the declaration or the build and redeploy — never patch the running environment by hand. |
| Fingerprint unavailable | `unknown`: no parity claim; production deploy is blocked. |
| Artifact digest differs from the approved one | Deny: the production-runner contract mismatch rejects the operation. |
| Staging or preview unavailable | The release is blocked, not skipped ([071](071-test-environment-mismatch.md) §5). |
| Smoke check fails after deploy | Roll back per the recorded plan or halt and alert; record the incident; no forward-fix without approval. |
| Rollback target missing | Production deploy denied unless declared irreversible with a verified restore point and explicit user approval. |
| Migration `down` fails | Incident; the restore point is the recovery path; the migration is not done ([049](049-migration-safety.md) §6). |
| Rollback fails | Incident, halt and escalate to the user; no blind retry. |
| Deploy outcome ambiguous (timeout) | Reconcile by read-back under the operation id; never repeat blindly ([075](075-tool-failures.md) §2–§3). |
| Drift detected | Record, alert and block the next production deploy until reconciled. |

### 11. Boundary

- v1: the environment manifest, the fingerprint parity contract and drift
  check, one artifact promoted by one path, per-change preview/staging
  verification, the release gate additions, the rollback requirement and
  exercise, post-deploy smoke verification and its three states, the platform
  matrix for local-first products, and the measurement list.
- Not v1: a full production clone, multi-region orchestration, blue-green or
  canary fleet management (a progressive rollout is only a gate condition when
  the deployment platform provides it and the manifest names it), auto-scaling,
  infrastructure provisioning, a learned environment model and automatic parity
  repair ([071](071-test-environment-mismatch.md) §6).

## Rationale

- The root cause of "works on my machine" is a difference between environments,
  and a release is where the difference is largest and most expensive. Verifying
  every change in the environment that runs the release artifact finds each
  difference early, per change, instead of collecting all of them in one
  big-bang deploy.
- A declared environment record and a checked fingerprint turn "staging is
  similar to production" into a list that can be compared and a mismatch that
  blocks — not a hope.
- One artifact digest makes "what was tested is what was deployed" testable;
  rebuilding per environment breaks that claim before any check runs.
- Rollback is a property of the deploy, not a plan written after it fails; an
  unexercised rollback is a claim, just as an unrestored backup is.
- Production stays a user-only, gated elevation with a principled runner
  contract, while the platform matrix makes the local-first product's real
  production — the user's machine — part of the same contract.
