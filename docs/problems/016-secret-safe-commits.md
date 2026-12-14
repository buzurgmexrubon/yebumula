# Problem 016 — Secrets must never enter a commit

Status: accepted
Date: 2026-12-10

## Problem

A secret written into a commit is effectively published: it stays in the object
database, in every clone, in forks and in caches even after a later commit
removes it. Rotating the key is the only real remedy; history rewriting is
expensive, disruptive and incomplete once the commit has been shared. The agent
commits on its own initiative in many projects — often repositories it did not
create, with different layouts and conventions — so "be careful" is not a
control. The common leaks are boring: a `.env` file added by habit, a private
key pasted into a fixture, a token in a config example, a database URL with a
password in a README, a key copied into a test. The problem: how does the agent
guarantee, in every project it works on, that a commit does not contain keys,
tokens, `.env` files or credentials — without depending on the model's attention
or on a hook the project may not have installed?

## Solution

### 1. The gate belongs to the kernel, not the model

- Every commit the agent performs passes one check in the kernel before the
  commit object is created. The check runs on the exact staged snapshot that
  would be committed, not on the working tree and not on a summary the model
  provides.
- The model cannot skip, weaken or reorder the check; it can only request a
  commit, and receives either a pass or a structured block.
- The gate is part of the effect pipeline
  ([013](013-permissions-and-approvals.md)): a commit is a state-changing action
  through the shell tool, so the permission layer routes it through the same
  shared check in every project. A repository hook is a convenience for humans,
  never the control the agent relies on.
- The shell-tool route is a convenience path, not the control: a build script,
  test runner or interpreter can create a commit object without being parsed.
  Binding controls: `.git` is read-only to agent processes and history-changing
  git operations go through the kernel git service
  ([060](060-capability-envelope.md) §1), which runs this scan before the
  commit object exists. Every push the agent performs passes the same scan
  over the exact objects being pushed; no environment override or hook setting
  can disable it, and an unverified commit object is refused before push. The
  push scan covers the exact final tree/objects being pushed, after all
  transformations; the same final-artifact validation applies to commit
  messages and PR/MR bodies (§6).

### 2. What is inspected

- **Filenames:** `.env` and `.env.*` (except committed examples), private keys
  and certificates, keystores, `.netrc`, `credentials.*` and `secrets.*` files.
- **Content of the staged blob:** private-key headers; provider tokens (cloud
  access keys and secrets, GitHub, Slack, Anthropic, OpenAI, Google); database
  and broker connection strings that carry a password; bearer tokens (JWT);
  and assignments of a secret-looking name to a long literal value.
- Binary blobs are scanned as bytes; an unreadable or missing staged blob is a
  failure, not a pass (see §4).
- The scan covers what is being committed, so a file excluded by `.gitignore`
  but force-added (`git add -f`) is still caught.

### 3. Placeholders are allowed, real values are not

- Committed examples (`.env.example`, `.sample`, `.template`) are expected to
  exist and are allowed to contain obvious placeholders; heuristic rules that
  cannot tell a placeholder from a value are skipped there, while
  high-confidence token and key rules still apply.
- A project may declare allowlist entries (a path plus a reason) for legitimate
  fixtures such as a generated test key. Allowlisting is an explicit, logged
  decision by the user, never a blanket "skip this commit" switch and never a
  model decision. The allowlist is scoped to the project and visible in the
  permission manifest.
- A false positive costs one interrupted commit and a look; a false negative
  costs a rotated credential and a disclosure. The defaults are tuned toward
  blocking, with the allowlist as the deliberate escape hatch.

### 4. Fail closed

- If the check cannot complete — git error, unreadable staged blob, rule engine
  failure, timeout — the commit is refused with the reason. "Could not verify"
  never means "probably fine".
- The block names the path and the rule, never the matched value. **The gate's
  block output and audit-log entry** do not emit or repeat the matched value;
  logs record the path, the rule and the decision
  ([014](014-logging-and-weekly-review.md)). If the value entered the model
  context earlier — written by an edit tool or read by a shell tool — the
  commit gate cannot undo that: the transcript and log redaction of
  [009](009-local-storage.md) §3 and [014](014-logging-and-weekly-review.md)
  handle what already entered context, and this gate is a last checkpoint, not
  a claim of containment.
- The agent reports the block to the user and stops. It does not delete the
  file, rewrite the value, unstage silently, or commit a "cleaned" variant
  without telling the user what it did.

### 5. A block after a leak is a rotation event

- If the blocked secret was already committed earlier, the block escalates:
  the secret is treated as exposed. Prior exposure is decided by searching
  reachable history for the **matched value or its fingerprint** (for example
  `git log -S` on the fingerprint), across local refs and remote-tracking refs,
  not by whether the file path existed before — a new secret pasted into an
  old file is new exposure. Offline or the search cannot complete: treat as
  possibly exposed. The kernel revokes any local token or handle for it, stops
  work on that repository, and raises an urgent rotation alert to the user; the
  kernel cannot rotate a third-party credential and does not claim to. Work
  resumes after the user confirms the credential was rotated
  ([009](009-local-storage.md) §3).
- The agent never rewrites history automatically. Squashing, filter-repo and
  force-push are irreversible, shared-state actions and require explicit user
  approval ([013](013-permissions-and-approvals.md)).
- Removing the value from the working tree is not a fix; the message says so.

### 6. The check is visible and testable

- The block message states the rule, the path and the next action: rotate if
  real, move the value to an environment variable or the OS keychain
  ([009](009-local-storage.md)), add the file to `.gitignore`, or request an
  allowlist entry with a reason.
- The rule set is data, not prose: one shared list of filename and content
  rules used by the kernel gate, the repository hook and the tests, so the three
  cannot drift.
- The gate ships with fixtures and tests: a clean file passes; a staged `.env`,
  private key, provider token, connection string and unquoted assignment are
  blocked; an example file with placeholders passes; an example file with a real
  token is blocked; an unreadable staged path blocks. The repository hook in
  this project (`.githooks/pre-commit`, with `scripts/test-pre-commit.sh`) is
  the reference implementation and test harness for the rule semantics.

### 7. Boundary

v1: staged filename and content scanning for the categories above, fail-closed
behaviour, value-free reporting, event-log entry, project allowlist with user
approval, rotation alerts, and the same rules used by the kernel gate and the
repository hook. No automatic history rewriting, no secret-manager integration,
no scanning of the whole filesystem, and no claim that a clean scan makes a
repository secret-free — a CI scan on push remains the backstop for commits made
by humans or by other tools.

## Rationale

- A commit is the last cheap checkpoint: after it, the secret is in the history
  and the fix is rotation plus disclosure, not an edit. The gate belongs where
  the commit is created.
- The agent works in many repositories, most without a hook and some without a
  CI scan. A control that depends on per-repository installation protects the
  repositories that need it least; a kernel gate travels with the agent.
- Model attention is not an enforcement mechanism. The kernel already owns
  permissions, budgets and evidence ([001](001-evidence-and-stopping.md),
  [013](013-permissions-and-approvals.md)); secret scanning is the same kind of
  decision — mechanical, testable, and too expensive to get wrong.
- Fail-closed is the only honest default for a check whose purpose is to prevent
  irreversible disclosure, and value-free reporting keeps the check from becoming
  a second leak channel.
