# Problem 033 — Merging AI code without review: who understands it?

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — opening a merge request: account/repo preflight, body written to a file and re-read, checks awaited before claiming green, at most two fix attempts before escalating (§7)
Amended: 2026-12-15 — the release gate over the release candidate adds the release checks of [104](104-deploy-and-environment-parity.md) §5 to the same manifest schema (§1)

## Problem

When AI-written code reaches the default branch without an independent review,
the repository accumulates code nobody understands and nobody owns. Green tests
are not comprehension: a test can pass while the design, the failure behaviour
or the operational cost is wrong. The same agent that wrote the change can also
be the one that approves it, which makes the review a formality. Over time the
team cannot safely change, debug or delete what it does not understand — the
code becomes a liability that looks like an asset.

[025](025-review-burden.md) defines how a reviewable change is built (small
diffs, automation first, bounded rounds), [023](023-error-compounding.md) makes
the verifier independent, and [030](030-test-gaming.md) protects the tests. But
none of them is a **merge gate**: a rule that a change cannot enter the protected
branch without an independent approval, an owner and recorded evidence.

## Solution

### 1. Merge is a gate, not a push

- A protected branch accepts a change only through a merge request with:
  required checks passing, an independent approval, an owner and an evidence
  packet.
- The author cannot approve their own change. An agent can author; approval comes
  from a different actor — a human reviewer, or a verifier for mechanical work,
  with a human required for high-risk work (§4).
- The agent cannot push directly to a protected branch and cannot change branch
  protection, CI configuration or CODEOWNERS without an explicit approval
  ([013](013-permissions-and-approvals.md), [027](027-mcp-trust.md) §2).
- **The gate is one machine-readable manifest for the exact candidate.** The
  kernel emits a gate manifest for the merge candidate — exact head commit and
  tree hash, base revision, task id, approved contract revision, evidence
  envelope ids ([002](002-proof-of-work.md) §3) — and the repository host
  enforces its checks as required status checks. The manifest states:
  - **affected scope** — files, modules and touched areas; the docs-affecting
    flag ([048](048-docs-sync.md) §1); performance-critical paths
    ([074](074-performance.md) §4); Protected Path and risk class
    ([013](013-permissions-and-approvals.md),
    [070](070-tool-selection.md) §2); readiness profile and flags
    ([090](090-production-readiness-audit.md) §1); the security classset
    ([093](093-security-audit-coverage.md) §4);
  - **required checks** — derived deterministically from the scope: each check
    id, check definition version, the gate document that owns it (review and
    evidence packet [025](025-review-burden.md) §1, diff budget
    [040](040-surgical-scope.md) §3, docs sync [048](048-docs-sync.md) §2–3,
    architecture and regression [056](056-architecture-integrity.md) §3–4,
    performance [074](074-performance.md) §4, readiness
    [090](090-production-readiness-audit.md) §1, security findings and
    coverage [092](092-security-finding-gate.md) §2,
    [093](093-security-audit-coverage.md) §3), its required evidence fidelity
    ([071](071-test-environment-mismatch.md) §2: `real-env` or `mock-only`),
    and its evidence envelope id;
  - **blocker states** — `pending`, `failed`, `unknown` and `unavailable`
    block the merge; `passed` counts only with an applicable envelope;
    `waived` counts only with a live waiver id;
  - **permitted exceptions** — only a named waiver (reason, approver, expiry —
    [050](050-stop-conditions.md) §1, [090](090-production-readiness-audit.md)
    §2) or the §5 bypass; waivers are evaluated at gate time and an expired
    waiver reopens the check; omitting a required check or marking it N/A
    without a waiver is not allowed; unknown scope takes the stricter set.
- **A generic CI pass is not the gate.** The host accepts the change only when
  every manifest check has an acceptable state for the candidate. A new commit
  or a changed base invalidates the manifest, the approval and the affected
  envelopes (§2, [002](002-proof-of-work.md) §3,
  [050](050-stop-conditions.md) §2). A release gate uses the same manifest
  schema over the release candidate, including the launch-blocking flags
  ([090](090-production-readiness-audit.md) §3) and the release checks of
  [104](104-deploy-and-environment-parity.md) §5.

### 2. Approval is tied to exact evidence

- The merge request records: author (user or agent role, model, task id),
  plan/approval id, the exact diff hash, the evidence packet
  ([025](025-review-burden.md) §1), and the checks that ran.
- The approval records the reviewer, the time and the diff hash it approved.
  Any new commit after approval invalidates it, except a **patch-equivalent
  rebase** onto an advanced base: the tree/diff hash is identical, so the
  approval survives and CI reruns on the new commit SHA. A merge queue tests
  the combined result (base HEAD + candidate) against that diff; a non-patch-
  equivalent change re-opens the approval. The reviewer re-approves the new
  hash, not the memory of the old one.
- The whole record goes to the audit log ([031](031-audit-trail.md)): who
  authored, who approved, when, and under which grant.

### 3. Comprehension and ownership

- The change has a named owner — the person or role responsible for maintaining
  it after merge. If no one can own it, it does not merge.
- The reviewer must be able to explain, in the review record, what the change
  does, why it is safe, and how to roll it back. "LGTM" alone is not a review.
- The evidence packet and the PR description answer: what, why, risk, rollback,
  how it was verified ([025](025-review-burden.md) §1).
- Small diffs are what make comprehension possible; a change too large to
  explain is split ([025](025-review-burden.md) §1), not approved faster.

### 4. Risk-based review depth

- **Comprehension is not a canned summary.** The reviewer's explanation must be
  grounded in the actual diff and answer specific questions about it; an
  LLM-authored plausible summary is not comprehension evidence
  ([015](015-plan-approval.md) §4).
- **The final payload is validated after every transformation.** Commit tree,
  commit message and PR/MR title and body are checked on their exact final
  immutable bytes, not on the input file that produced them
  ([016](016-secret-safe-commits.md) §6).
- **Low-risk, mechanical** changes (formatting, generated code, a dependency
  bump with green checks) still need a per-change independent approval — the
  verifier from §1. Sampling selects only which of them also get human review;
  unsampled changes are approved by the verifier and recorded as
  `sampled-verifier-only`, not as unreviewed; sampled human review runs after
  merge within the declared window and its result is counted separately.
  The sampling rule and rate are declared in advance
  ([025](025-review-burden.md) §2).
- **High-risk** changes — auth, payments, data/migrations, infrastructure,
  security, secrets, public API — require a human expert approval. No agent-only
  approval, whatever the tests say.
- Dependency and tool changes follow [021](021-slopsquatting.md) and
  [027](027-mcp-trust.md); the merge gate does not replace those gates.

### 5. Bypass is explicit and audited

- An emergency bypass needs an explicit user approval, a stated reason and an
  audit record; a re-review happens within a fixed window (default 24 hours)
  and the bypass is visible in the report. The author cannot approve their own
  bypass. A missed re-review escalates and opens a tracked defect; a rejected
  re-review triggers a revert.
- A bypass is not available when the gate or its evidence store is unavailable:
  that case is fail closed (§8), not a bypass.
- A branch-protection or CI-config change is itself a high-risk change and is
  audited.
- Repeated bypass usage is a policy defect, reviewed like any other process
  failure ([011](011-learning-from-failures.md)), not a normal workflow.

### 6. After merge

- The change is monitored during a revert window; an incident ties back to the
  merge record and triggers a review of the gate, not only of the code.
- Metrics per period: unreviewed merges (target zero), stale approvals, review
  coverage, bypass count, changes without an owner, reverts and incidents
  linked to merges ([014](014-logging-and-weekly-review.md) §4,
  [022](022-measuring-real-benefit.md)).

### 7. Opening a merge request: preflight, honest status, bounded retries

- **The preflight is a kernel check, and its result is recorded.** Before a
  request is opened, the kernel checks the credential's account against the
  task's recorded author and actor chain
  ([031](031-audit-trail.md) §2, §2 of this problem), and the project identity
  — root, remote and path — by the rule of
  [069](069-wrong-working-directory.md) §1–§2, then that the base branch is the
  protected one (§1). A mismatch blocks the request and asks with options
  ([039](039-clarification-protocol.md)); the outcome goes to the merge record.
- **The body is a file, not a shell argument.** Long text passed inline through
  a shell is mangled by quoting and truncated silently. The body is written to
  a file in the gitignored state store ([009](009-local-storage.md) §4) and
  read back before submission; the kernel submits that file (`--body-file`) and
  records its hash, so the text reviewed is the text sent. The kernel's commit
  and PR text gate scans the same file ([063](063-git-and-log.md) §2); there is
  no second scan.
- **Green means every required check passed at the approved commit.** Checks
  are awaited within the task budget ([020](020-cost-control.md)), against the
  approved commit SHA, and each run's id, URL and SHA go to the check-result
  record ([050](050-stop-conditions.md) §2). A required check that is skipped,
  neutral, cancelled, missing or still pending is not green; a result that is
  unavailable or ambiguous is recorded as `unverified`
  ([024](024-epistemic-status.md) §1, [075](075-tool-failures.md) §1), and
  "request opened" is never reported as "green" or "merged".
- **Opening the request is an external effect.** It is non-idempotent, so it
  carries an idempotency key and an effect-ledger entry
  ([075](075-tool-failures.md) §3). An ambiguous result — a timeout after the
  request was sent — is verified by querying the provider for the head branch
  and key before any retry ([075](075-tool-failures.md) §2); an unverifiable
  outcome stops and asks, and is never re-sent blind.
- **Fix attempts: at most two per change, counted by the kernel.** The kernel
  keeps the count in the attempt ledger
  ([001](001-evidence-and-stopping.md) §2) and blocks a third attempt; the cap
  is counted per change, not per failing check, and is separate from the two
  review rounds of [025](025-review-burden.md) §3. An attempt must change the
  layer, not the parameters ([001](001-evidence-and-stopping.md) §3; a repeated
  action is loop detection, [001](001-evidence-and-stopping.md) §5) and never
  edits the check,
  its expected result or the test to make it pass — each fix carries red-green
  evidence ([030](030-test-gaming.md) §1–§2). When the second attempt fails,
  the [001](001-evidence-and-stopping.md) §5 rules apply — re-plan, then stop —
  and the escalation carries the partial result, the unknowns and the options
  ([039](039-clarification-protocol.md) §2).
- **Failures are reported, never patched over.** A failed preflight, an expired
  credential, or a required tool that is missing with no configured alternative
  stops the step and is reported with its error text; the agent never
  fabricates a request number, URL or check status.

### 8. Failure behaviour

- Missing reviewer, owner, evidence or a required check: no merge.
- The gate manifest is unavailable or malformed, or the host cannot enforce a
  required check: no merge (fail closed).
- Approval for a different diff hash: rejected as stale.
- The gate or its evidence store is unavailable: fail closed — no merge.
- A required check whose final result cannot be confirmed is `unverified`
  ([024](024-epistemic-status.md) §1): no merge is performed and no green
  status is asserted (§7).
- A reviewer cannot be found for a high-risk change: the change waits or is
  re-scoped; it is never merged on the author's word.

### 9. Boundary

v1: protected-branch enforcement, the gate manifest and host enforcement of its
required checks, approval tied to a diff hash,
the ownership map, audit records, the bypass workflow, and the preflight,
body-file submission and two-attempt cap of §7. No learned reviewer and no
automatic approval of high-risk changes.

## Rationale

- Tests prove behaviour on the cases they cover; they do not prove that someone
  understands the design, the failure modes or the operational cost. The merge
  gate is where comprehension is required.
- Author and approver must differ, or the agent's own confidence becomes the
  only check — the exact failure the independent verifier exists to prevent
  ([023](023-error-compounding.md)).
- Approval tied to a diff hash prevents the classic drift: approve a small
  change, merge a larger one.
- Named ownership is what keeps the codebase maintainable after the author —
  human or agent — is gone.
- An audited, rare bypass keeps the gate meaningful without pretending that
  emergencies never happen.
- The gate is only as good as the evidence submitted to it: a status asserted
  without awaiting the check, a truncated body or a retry loop that hides a
  failure turns the record into fiction, and the approval then rests on
  fiction.
