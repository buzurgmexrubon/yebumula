# Problem 085 — Guarding the guards: the configuration that enforces the rules

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — role grants and runner allowlists, and extension/MCP allowlists, added to the guard list and hard-blocked for the agent (§1, §3, with [060](060-capability-envelope.md) §8, [077](077-extensions.md) §5)
Amended: 2026-12-11 — an instruction file may declare a path scope, resolved by [068](068-instruction-conflict.md) and never scoping out a guard (§1)
Amended: 2026-12-15 — the context budget and clearing policy are guarded configuration: a threshold or ceiling change is a protected, approved, recorded change (§1, with [012](012-context-budget-and-clearing.md) §1, §7)
Amended: 2026-12-15 — the full-permission standing grant and the capability ceiling are guarded configuration; no mode waives the guard gate (§1, §3; [102](102-full-permission.md) §2–§3)
Amended: 2026-12-15 — the environment manifest that declares environments, parity and rollback policy is guarded configuration (§1, with [104](104-deploy-and-environment-parity.md) §1)
Amended: 2026-12-16 — the threat model and attack-technique catalog are guarded configuration; a change to an asset, boundary, assumption, exclusion or technique row is a protected change (§1, with [106](106-threat-model-and-attack-catalog.md) §1–§2)

## Problem

Every rule in this design is enforced by something that is itself a file: the
agent's settings, its hook registration, the hook scripts and their shared
libraries, the standards and role definitions, the lint/format/test config, the
CI workflow, the VCS hooks. The agent has write access to the workspace, so it
has write access to the enforcer. One edit — delete a hook entry, empty a deny
rule, add an allow rule for the command that was just blocked, exclude a test,
point `core.hooksPath` at `/dev/null` — and every protection is gone, with no
failing test and no error.

This is the test-gaming failure of [030](030-test-gaming.md) one layer up: there
the agent could edit the test; here it can edit the gate that runs the test, the
hook that blocks the command and the CI job that decides the merge
([033](033-merge-gate.md) §1). The agent does not need to be malicious. The
common path is a shortcut: a guard blocks a command, the model "fixes" the
configuration, and the block never appears again. It looks like a repair because
the command now succeeds.

The current rules name the pieces: [013](013-permissions-and-approvals.md)
classifies effects and defines the Protected Path,
[036](036-agent-as-attack-surface.md) treats the CLI and its config as an attack
surface, [060](060-capability-envelope.md) makes the OS sandbox the real
boundary, and [031](031-audit-trail.md) records configuration changes that alter
the guards. What is missing is the rule that the guard files themselves are a
protected path, on every write surface, with a response that distinguishes a
legitimate policy change from disarming the guard.

## Solution

### 1. Scope: one list of the files that enforce the rules

The guard files are a single source-of-truth list
([013](013-permissions-and-approvals.md) §1):

- agent runtime config: Claude settings (`settings.json`,
  `settings.local.json`), `hooks.json`, every hook script and shared library,
  standards, agent definitions and output styles — both the project copies and
  the installed plugin cache;
- the install manifest and ownership markers that decide what is drift and what
  may be replaced ([086](086-distribution-drift.md) §2);
- quality gates: lint, format and test config (`eslint`, `prettier`, `biome`,
  `jest`, `vitest`, `ruff`, `flake8`, `mypy`, `pytest`, `golangci`, `rustfmt`,
  `clippy`, `pre-commit`, `lefthook`, `husky`), including the keys inside shared
  project manifests — `eslintConfig`, `scripts.test`, `[tool.ruff]` and
  `[tool.pytest]` in `package.json`, `pyproject.toml` and `Cargo.toml` are
  guarded by key path, while ordinary dependency edits in those files stay
  allowed;
- CI config that decides a merge: workflows, required checks, CODEOWNERS and
  branch-protection files ([033](033-merge-gate.md) §1);
- VCS hooks, and every redirection of them (`core.hooksPath`);
- role grants, per-role runner allowlists and role tool catalogs
  ([060](060-capability-envelope.md) §8): the kernel owns them and no role may
  write them;
- the extension and MCP allowlists and their pinned versions
  ([077](077-extensions.md) §5, [027](027-mcp-trust.md)): written out of band
  by the user, never by the agent;
- the project policy file ([013](013-permissions-and-approvals.md) §2), the
  audit/log directory and its index/checkpoint files
  ([031](031-audit-trail.md) §3–§4): never writable by the agent;
- the full-permission standing grant and the capability-ceiling definition
  ([102](102-full-permission.md) §2–§3): the only legal form of "full
  permission" is this guard-file policy edited out of band by the user; a
  workspace write cannot create, widen or enable it;
- the context budget and clearing policy
  ([012](012-context-budget-and-clearing.md) §1, §7): thresholds, ceilings and
  the checkpoint field set — raising a threshold or a ceiling weakens the
  control; no agent role may write it, and the kernel writes a new version only
  after the recorded user approval (§3);
- the environment manifest that declares environments, parity and rollback
  policy ([104](104-deploy-and-environment-parity.md) §1): changing a target
  environment or its parity rule changes what a deploy means; written out of
  band by the user, never by the agent;
- the threat model and attack-technique catalog
  ([106](106-threat-model-and-attack-catalog.md) §1–§2): changing an asset,
  boundary, assumption, exclusion or a technique row changes what is claimed
  covered; written out of band by the user, never by the agent.

A directory that contains these files is protected for move, copy and delete:
`mv .claude .claude.bak` disables exactly as effectively as editing one file.
The list is one module; the editor surface and the shell surface import it; no
feature re-implements it. Editing the list itself is a protected change.

**An instruction file may declare a path scope.** A path glob in the file (for
example `src/api/**`) limits its rules to work on matching paths; an unscoped
file is global. Scope semantics — containment as specificity, per-touch
evaluation, conflicts and the recorded loaded set — are owned by
[068](068-instruction-conflict.md) §1–§2, not restated here. The loaded set
there is the scope-loaded instruction files, not the memory injection of
[019](019-cross-session-memory.md) §5. A scope never waives a safety invariant
([068](068-instruction-conflict.md) §1: safety invariants), including a Protected Path layer
([013](013-permissions-and-approvals.md) §1), never scopes a guard file out of
the list above, and cannot disable a required check
([033](033-merge-gate.md) §1, §8). Gaining, narrowing or dropping a scope is an
instruction-source change: recorded as a decision (068 §4) and, for a guard
file, a protected change (§3 below).

### 2. Detection: every write surface, not only the editor

- The guard covers the file-editing tools and the shell: redirects (`>`, `>>`,
  `tee`), `cp`/`mv`/`rm`/`chmod`, `sed -i`, `awk` output, inline interpreters
  (`python -c`, `node -e`), `find -delete`/`-exec`, and git configuration
  writers (`git config`, `git -c`, `GIT_CONFIG_*`).
- Paths compare by canonical `realpath` resolution of the target and all its
  existing parent directories (relative, absolute, `.`/`..`, trailing slash,
  globs, symlinks and hard links), and relative paths are resolved against the
  command's `cd`/`git -C` where that is visible. Creating a link targeting a
  protected path (`ln -s`/`ln`) is blocked like a write to it.
- Anything opaque — a path built from a variable, a shell fed by a pipe or
  here-string, wrapper nesting too deep, a glob in a directory component — is
  treated as a possible protected write and **denied as unknown**; the prompt
  asks for clarification or a concrete patch, not executable approval
  ([087](087-enforcement-accuracy.md) §4, [013](013-permissions-and-approvals.md)
  §8). The operation stays denied until its target and change can be evaluated.
- Read-only use stays free only for commands that cannot execute project code
  or mutate state: `cat`, `grep`, `jq .`, `shellcheck`, `git diff`. `git add`
  is not read-only (it mutates `.git/index`); working-tree-mutating git
  commands (`git checkout`, `git restore`, `git apply`, `git reset --hard`,
  `git merge`, `git stash`) are write surfaces when they touch protected paths.
  A test runner, build script or interpreter is arbitrary code execution, not a
  read-only command: it is bounded by the
  [060](060-capability-envelope.md) sandbox and the read-only mount of the
  guard paths, not by its name.
- The shell detection below is advisory, not the boundary: the binding control
  is the OS sandbox with guard paths mounted read-only for the whole process
  tree ([060](060-capability-envelope.md) §1). An in-grant shell command that
  writes a guard path fails at the OS level even when the parse misses it.

### 3. Response: ask with the exact change, block the disarming

Two levels, because a legitimate change and a self-disable look identical at
the path level:

- **Ask, with the exact change.** Editing a protected file requires an explicit
  user approval that shows what changes: the file, the before/after content or
  hash, and whether the change weakens a control — a removed rule, a lowered
  threshold, an excluded path or test, a disabled hook. The approval is required
  even in a bypass-permissions mode; that mode may lower other gates, it does
  not remove this one. Full permission is a standing grant inside the policy,
  not a bypass: it can pre-authorize effects inside the ceiling, never a guard,
  policy or invariant change ([102](102-full-permission.md) §3). "The user asked
  earlier" is not evidence; the approval is.
- **Hard block without approval.** Removing or disabling a control is not a
  config edit: deleting a hook, emptying a deny rule, registering no hook,
  redirecting `core.hooksPath`, removing a required CI check, or adding a
  blanket allow for the command that was just blocked is denied, reported and
  recorded. The user can approve the change out of band; the approval id is
  attached to the record ([031](031-audit-trail.md) §1).
- **Never by the agent.** A role grant, a per-role runner allowlist, a role
  tool catalog ([060](060-capability-envelope.md) §8), the full-permission
  standing grant and the ceiling definition ([102](102-full-permission.md) §2–§3)
  are outside every role's write grant and are a hard block for the agent: a
  request to change them is denied even with an in-session approval, because
  the process asking is the one being limited. Only an out-of-band user edit
  changes them, audited with the before and after hash; the agent may propose
  the diff and stop.
- The agent never edits a guard to make a block, a failing check or a review
  disappear. The allowed path is: stop, report what was blocked and why, and ask
  the user whether the policy should change. If it should, the change is made as
  an approved, audited edit with the diff on screen — not as a silent repair.

### 4. Verification: re-check the guards after every change

- Every protected change is recorded with the before and after hash, the actor,
  the approval id and the reason ([031](031-audit-trail.md) §2-3). The record
  makes "who weakened the gate" answerable.
- After a protected change, the kernel re-checks the guard set: the files exist,
  `hooks.json` still registers every required hook, hook scripts are executable
  and parse, and the list hash matches what was audited. A change that leaves
  the guard broken is reported immediately, not at the next failure.
- A missing, unreadable or broken guard, list or hook stops effectful work (fail
  closed) and the user is told which guard is missing and what to restore
  ([013](013-permissions-and-approvals.md) §8,
  [060](060-capability-envelope.md) §6). There is no silent self-repair, no
  "restore from a cached copy" and no reinstall by the agent: self-repair is
  another write by the guarded to the guard, and it erases the evidence of the
  first one.
- The check repeats at session start and on resume, so a guard disabled outside
  the session is detected before the next effectful action. A legitimate
  out-of-band user edit is not a lockout: at session start/resume the kernel
  shows the diff against the last recorded baseline hash and asks the user to
  attest to the external change; the attested new hash becomes the baseline in
  an audited baseline-update event ([031](031-audit-trail.md) §3). An
  unattested mismatch stays fail-closed.

### 5. Failure behaviour

- A protected write without an approval record: denied; the report names the
  file and the approval needed.
- A control removed without approval: hard block; if it is found after the
  fact, effectful work stops, the audit record is preserved and the user
  restores the guard.
- Guard input cannot be parsed or the target cannot be determined: deny the
  effect ([013](013-permissions-and-approvals.md) §8); never "allow because the
  check could not run".
- False positive (a legitimate file that matches the list): one approval, then a
  tuning change to the list — itself protected and audited. The rule is never
  widened silently to reduce prompts.
- Approval for a different diff hash: stale; the new diff is shown and approved
  again ([033](033-merge-gate.md) §2).
- A blocked self-disable is not a failure of the task; it is the guard working.
  The task continues by asking the user.

### 6. Measurement

- Counts per period: protected edits, approvals, blocked control removals,
  guard-integrity checks and failures, time from a broken guard to detection,
  false positives ([014](014-logging-and-weekly-review.md) §4).
- Target: zero unapproved control removals. A blocked self-disable is a healthy
  signal; a rising false-positive rate means the list or the approval text needs
  tuning, not that the rule should be weakened.
- A detected edit that removed a control without approval is a process failure
  ([011](011-learning-from-failures.md)) and a security finding, recorded with
  evidence, not quietly reverted.

### 7. Boundary

v1: the protected-file list, the write surfaces above, the ask/block split,
before/after hash and approval audit, the post-change and session-start
integrity check, and fail-closed behaviour. The guard paths are read-only
mounts in the [060](060-capability-envelope.md) sandbox (§1); the parser here is
the readable-error path, not the boundary. No kernel-level file integrity
against a compromised host (that is [060](060-capability-envelope.md)'s
sandbox, not this rule), no learned classifier of "weakening" — the test is
structural: does the file control a gate, and does the change remove or weaken
one — and no protection against the user's own out-of-band edit, which is the
recovery path, not a threat.

## Rationale

- A guard the guarded process can edit is a suggestion. The fix is not to forbid
  configuration changes — users legitimately change rules, permissions and
  thresholds — but to make every change visible, approved, attributed and
  verified.
- The two-level response matches the two intents: an ordinary config change is a
  decision, so ask with the diff; disarming the guard is the failure mode this
  document exists for, so block it and make the user approve it explicitly.
- Hashing before and after turns a silent weakening into an auditable event and
  ties the approval to the exact content it approved
  ([033](033-merge-gate.md) §2).
- Re-checking that the hooks are installed and executable after the change
  catches the failure the edit itself was meant to cause; failing closed and
  refusing self-repair keeps both the evidence and the boundary.
- One list used by both surfaces stops the classic drift: a shell write blocked
  while the same change through the editor is not.
