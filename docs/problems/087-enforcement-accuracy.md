# Problem 087 — Enforcement accuracy: a rule that blocks the wrong thing

Status: accepted
Date: 2026-12-11
Amended: 2026-12-16 — a privilege-escalation request is a Deny class whatever its inner command; wrapper parsing keeps the inner command visible for the record but never makes the escalation allowed (§1–§2, with [105](105-operating-privilege.md) §2)
Amended: 2026-12-11 — a commit-stage hint names a touched security-sensitive area; advisory, deduped, never an outcome (§1)
Amended: 2026-12-15 — full permission never changes the three-outcome table; an unanswered Ask parks, a Deny stays denied (§1, §4; [102](102-full-permission.md))

## Problem

Every rule in this design is a sentence; enforcement is a check. The rule says
"never delete the backup"; the check matches a command string. The two are not
the same thing, and the gap runs in both directions.

A **false negative** is the failure the rule exists for. The same command has
many textual forms: quotes, escapes, concatenation, variables, wrappers
(`env`, `sudo`, `timeout`, `xargs`), pipelines, redirection, heredocs, inline
interpreters (`python -c`, `node -e`, `bash -c`), globs, a directory component
that expands, deep wrapper nesting. A matching rule sees some forms and misses
others; the miss is silent.

A **false positive** is the failure nobody writes a rule for. The check blocks
a legitimate command, the user cannot see why, approves "always", or disables
the rule — and the protection is gone. The path from a noisy rule to no rule is
short and looks reasonable each step of the way.

Both directions end the same. The plugin's evidence shows both sides of the
work: 3037 behavioural assertions, an allowed/blocked corpus per hook,
precedence tests between rules and a declared bypass list. What it does not
show is real-world precision: the tests prove that the implementation matches
the author's intent on cases the author wrote, false positives are not
measured, the corpus is not part of the product, and the declared bypasses
(interpreter-opened files, runtime-computed paths, a glob in a directory
component, `HUSKY=0`, `rebase --exec`) are lists in a document, not cases in a
test.

[013](013-permissions-and-approvals.md) §8 already says an unclassifiable action
is denied; [058](058-destructive-shortcuts.md) §1 gates destruction;
[060](060-capability-envelope.md) is the OS boundary;
[075](075-tool-failures.md) gives every call an outcome state;
[085](085-guarded-config.md) protects the guards themselves;
[030](030-test-gaming.md) says a test may not be weakened. What is missing is
the rule for the **check itself**: how it decides, how it is proven against
both directions, and how its accuracy is measured after release.

## Solution

### 1. Three outcomes, one decision table

Every rule resolves a parsed command to one of three outcomes before the action:

- **Allow — inside what was already granted.** The free scope of
  [013](013-permissions-and-approvals.md) §2 (read-only work, workspace writes
  with a checkpoint, branch/test/build/format, network within the project
  policy) or an effect class and target listed in the plan grant of
  [013](013-permissions-and-approvals.md) §3. Irreversible items approved at
  plan time run without a new question — that is the deliberate trade of §3.
- **Ask — outside the grant, not destructive.** The task stops and raises one
  consolidated question with the effect, targets and risk
  ([013](013-permissions-and-approvals.md) §4). The answer is an explicit
  approval that amends the plan grant; it is not a per-command prompt and it
  does not persist beyond the task.
- **Deny — no answer available to execution makes it safe.** A destructive
  action on the blast radius of [058](058-destructive-shortcuts.md) §2, egress
  outside the envelope ([060](060-capability-envelope.md) §4), disarming a
  guard ([085](085-guarded-config.md) §3), a privilege-escalation request —
  `sudo`, `su`, `doas`, `pkexec`, Windows `runas`/RunAs, macOS authorization,
  UAC ([105](105-operating-privilege.md) §2) — or an unclassifiable command
  ([013](013-permissions-and-approvals.md) §8, fail closed).

Deny is not liftable by a permission mode. The only way a denied command runs
is an out-of-band change to the policy or grant, made by the user, audited and
attached to the record ([085](085-guarded-config.md) §3); the deny itself never
turns into an in-session override.

**Full permission changes consent only.** A standing grant
([102](102-full-permission.md) §3) supplies pre-authorization, so an effect
inside it and inside the fixed ceiling resolves to Allow instead of Ask; it
never turns a Deny into Allow, never changes an invariant check and never
widens the ceiling. In an unattended run an unanswered Ask parks the task
([102](102-full-permission.md) §5).

**A hint is not an outcome.** Before a commit, when the staged files touch a
security-sensitive path — the shared protected-path matcher of
[085](085-guarded-config.md) §2, the secret filename and content rules of
[016](016-secret-safe-commits.md) §2, or the guard files of
[085](085-guarded-config.md) §1 — the kernel adds one line to the commit
output naming the area ("touches protected path: authentication"). It is an
info-level notification ([032](032-severity-ui.md) §1) with the `INFO` marker
(§2), not a warning that needs acknowledgement: deduped per commit invocation
and area (one line per area), computed over the staged snapshot the commit gate
inspects ([016](016-secret-safe-commits.md) §1), and printed whether the commit
proceeds or is blocked. It never blocks, and it adds no block of its own: the
commit gate's blocking checks stay the secret scan of
[016](016-secret-safe-commits.md) §1 and the attribution gate of
[063](063-git-and-log.md) §2.

### 2. Parse, do not regex

- A quote-aware tokenizer splits the line into simple commands. Quotes,
  escapes, concatenation and line continuations are resolved first: the
  classifier sees the command the shell will run, not the characters typed.
- Wrappers are unwrapped up to a fixed depth; beyond it the command is opaque
  and denied as unknown. `env`, `sudo`, `timeout`, `xargs`, `sh -c` and
  equivalents keep their inner command visible for the record; an escalation
  wrapper is still denied as privilege escalation whatever the inner command
  ([105](105-operating-privilege.md) §2).
- Heredocs and here-strings are data passed to a command, not commands to run —
  **unless** the target is a shell, interpreter or command-executing wrapper:
  then the body is unwrapped and parsed under that target's rules, or
  immediately classified unknown and denied. Command substitution and backticks
  make the inner text a command too; if it cannot be resolved statically, the
  line is unknown.
- **General-purpose interpreters are unknown unless constrained.** Dedicated
  AST analyzers exist only for a strict allowlist of interpreter forms (a
  fixed, parsed subset) and anything outside the allowlist — dynamic attribute
  access, `eval`, obfuscated code — is unknown and denied. All other
  general-purpose interpreter invocations (`python -c`, `node -e`, `bash -c`)
  are unknown/deny for semantic reach, bounded only by the OS capability
  envelope of [060](060-capability-envelope.md) §1; the parser never claims to
  know what an arbitrary interpreter program will open.
- An opaque path — built from a variable, or with a glob in a directory
  component — is unknown, not allowed. Path comparison itself is the shared
  protected-path module of [085](085-guarded-config.md) §2, which the parser
  feeds; this document adds the parser and does not re-implement the matcher.
- No rule is written as a substring match on the raw command line. A rule is a
  predicate over the parsed structure; if a case cannot be expressed that way,
  it is an unknown case that denies.

### 3. A shared corpus per rule, shipped and run in CI

- Every rule owns a corpus with four case classes: **allowed** forms,
  **denied** forms, **bypass** attempts (quoting, escapes, concatenation,
  wrappers, interpreter one-liners, pipelines, redirection, environment tricks,
  globs, newlines and heredocs) that must be denied, and **unknown** forms that
  must also be denied. A rule without bypass and unknown cases fails the corpus
  check — a structural failure, not a coverage number.
- The corpus runs on every rule change, every parser change and every
  language/runtime upgrade, in CI, and is itself versioned and shipped. A user
  can run it against their own configuration and see which rules are active and
  how they decide.
- The bypass classes include commands executed indirectly — a build script, a
  test runner, a make target or an interpreter spawning a child process — so a
  rule is never proven only against commands typed directly.
- A new bypass becomes a case **before** the fix: reported, reproduced red,
  fixed, green ([030](030-test-gaming.md) §2, [011](011-learning-from-failures.md)).
  Deleting or weakening a case is a test-gaming failure and is itself blocked
  ([030](030-test-gaming.md) §1).
- Adversarial review is merge evidence, not advice: a rule change carries at
  least one bypass case added by the reviewer, who is not the author, and a
  held-out corpus in CI ([030](030-test-gaming.md) §3) that the author does not
  edit. Author-only cases do not prove the rule
  ([033](033-merge-gate.md) §2).

### 4. Fail closed; no fail-open row permits an effect

The table is explicit and each row is tested:

| Condition | Outcome |
| --- | --- |
| Parser or its dependency missing, crashes, or config unreadable | effectful action denied, reported; never "allowed because the check could not run" ([013](013-permissions-and-approvals.md) §8) |
| Command unparseable, wrapper depth exceeded, runtime-computed path | denied as unknown, with the raw line shown |
| Required hook or guard not installed or broken | effectful work stops ([085](085-guarded-config.md) §4) |
| Corpus check fails at startup | the ruleset is degraded; effectful work stops, the failing case is named |
| Read-only query cannot be classified | the whole operation is denied by default; a degraded read runs only on an independently enforced read-only, no-egress interface, which names exactly what runs and what is reported |
| Unattended run reaches an Ask with no standing pre-authorization | task parks with a checkpoint; never auto-allowed ([102](102-full-permission.md) §5) |
| Two rules disagree | the stricter outcome wins; the conflict is recorded as a bug |

There is no fail-open row that permits an effect. "Fail open" is allowed only
when no effect, no egress and no guard write is possible — and then the
degradation is reported, not hidden.

### 5. False positives and overrides are measured, not tolerated

- Per rule and period: asks (divergences), denies, approved divergences,
  repeated approvals of the same normalized command, time spent on questions,
  and unknown-rate.
- **A false-positive signal is defined.** A false positive is (a) an Ask that
  the user approves as in-plan/legitimate, or (b) a Deny later lifted by an
  out-of-band policy or grant change, each confirmed in review by the rule
  owner or the user; the exact command, rule id and confirmation go in the
  record. The user or rule owner labels it; a silent give-up with no label is
  not counted as a false positive.
- **A false-positive budget per rule**: at most one confirmed false positive
  per 100 decisions per week, and the same normalized command approved in two
  or more tasks triggers a rule review. Exceeding it opens a rule review within
  one release cycle;
  if the rule cannot be fixed, it is narrowed or removed and
  [060](060-capability-envelope.md) carries the boundary. The rule is never
  widened silently to reduce prompts ([085](085-guarded-config.md) §5).
- A false positive is recorded with the exact command and the rule id; the
  release note names the rules whose behaviour changed, so users can re-run
  their own corpus.
- Targets: no rule without bypass and unknown cases; no permanent "always
  allow" for a command pattern (the grant is per plan and expires with it,
  [013](013-permissions-and-approvals.md) §3); a discovered bypass fixed within
  the release cycle and a case added ([011](011-learning-from-failures.md)).

### 6. Known limits, stated as limits

- A file reached through an interpreter with a runtime-computed path: the
  parser sees the interpreter, not the file it opens. A runtime-computed path
  is unknown and denied (consistent with §2 and §4); the OS sandbox of
  [060](060-capability-envelope.md) is the containment when the computation is
  not visible.
- A test runner or build script is arbitrary code execution; it is bounded by
  the [060](060-capability-envelope.md) sandbox, not by its command name.
- Code fetched and executed at runtime, and a hook disabled for one command by
  an environment or VCS override (`HUSKY=0`, `rebase --exec`): local hook
  disabling is a real bypass of the local check. The merge gate
  ([033](033-merge-gate.md) §1) and CI are what decide a merge, so the bypass
  does not pass the gate.
- A glob in a directory component and wrapper nesting beyond the limit: the
  parser reports the line as unknown and denies it — these are deny cases, not
  silent bypasses.
- VCS configuration writes (`git config`, `GIT_CONFIG_*`, `core.hooksPath`) are
  not listed here: [085](085-guarded-config.md) §2 detects them as protected
  writes.
- None of these is described as protected. The OS boundary
  ([060](060-capability-envelope.md)) remains the enforcement that holds when
  the analyzer is wrong.

### 7. Failure behaviour

- A bypass found in production: reported as a security finding with the exact
  line, the rule id and the observed outcome; the case is added, the fix is
  released, and the audit record names both ([031](031-audit-trail.md) §3).
- A rule that returns `allowed` where its corpus says `denied`: the release is
  stopped; a rule that cannot be proven is not shipped.
- A denied command "approved" in-session: it stays denied; the report names the
  rule and says that only an out-of-band policy or grant change can lift it.
- A rule changed without corpus cases, with author-only cases, or with a case
  deleted to make CI pass: rejected at review
  ([030](030-test-gaming.md) §1, [033](033-merge-gate.md) §2).
- An upgrade that changes parsing: the full corpus and the held-out corpus run
  before the upgrade is accepted; a regression is a blocking failure, not a
  known issue.

### 8. Measurement and boundary

- Metrics: bypasses found (corpus, adversarial review, incident), false
  positives and approved divergences, unknown-rate, parse failures, time from
  bypass discovery to fix, rules without bypass or unknown cases
  ([014](014-logging-and-weekly-review.md) §4).
- v1: the three-outcome table, the tokenizer with wrapper unwrapping, the
  commit-stage security hint, a shared
  allowed/denied/bypass/unknown corpus per rule run in CI and shipped, the
  all-deny fail table, the false-positive budget and metrics, and adversarial
  review with a reviewer-added case and a held-out corpus. No claim of semantic
  intent detection, no attempt at text-level completeness, and no substitution
  for the OS boundary of [060](060-capability-envelope.md): this check is a
  convenience gate with an honest limit list, not the security boundary.
- A rule that passes every case but is still wrong is a design error, not an
  enforcement error; the corpus proves the implementation matches the rule, and
  the rule is reviewed against [013](013-permissions-and-approvals.md) and
  [058](058-destructive-shortcuts.md) separately.

## Rationale

- A regex meets strings; the shell runs structure. A quote-aware parse is the
  cheapest way to close the gap between what the user typed and what will run.
- Three outcomes instead of one block-or-nothing choice keep a rule usable:
  allow what was already granted, ask once where the plan was incomplete, and
  deny only what no in-session answer can make safe.
- The corpus is to enforcement what tests are to code. A green suite made only
  of cases the author thought of proves nothing about the cases they did not;
  requiring bypass and unknown classes, a reviewer-added case and a held-out
  corpus makes the gap visible and hard to game
  ([030](030-test-gaming.md)).
- A budget turns the quiet erosion of a noisy rule into data with a threshold,
  and the fix stays in the rule instead of drifting into a blanket allow.
- An honest limit list plus an OS boundary is stronger than a claim of
  completeness: the user knows what is checked and what is contained, and a
  bypass becomes an incident with an owner rather than a surprise.
