# Problem 079 — The browser agent: untrusted pages with an authenticated hand

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — verifying a web app: clean-tree gate, console/network baseline before interaction, triage against the baseline, one reproduction per bug, stop cap, a screenshot alone is not proof (§5)
Amended: 2026-12-12 — a verification run makes no commit, push or branch change and starts the app only with its documented command (§5)
Amended: 2026-12-14 — a web-client verification also runs the client-side check pack of [097](097-client-side-security.md) (§5)

## Problem

An agent that drives a browser holds all three legs of the lethal trifecta at
once: it reads untrusted content, may sit on private session data, and can send
data out. A page can steer it. The steering is cheap and invisible: white text on
a white background, offscreen text, instructions inside an image read by OCR, a
dialog that looks like the application's own. The agent then clicks, types or
navigates — with the user's session if the profile is shared.

This is not hypothetical. EchoLeak (Microsoft 365 Copilot, 2025) exfiltrated
corporate data through a single crafted email without the user clicking
anything. Invariant Labs (2025) hid an instruction in a public GitHub issue and
the agent wrote private repository data to a public place. Researchers have
shown browser agents steered by hidden page text and by text inside images.

Existing rules cover the pieces: [077](077-extensions.md) §3 names the lethal
trifecta for extensions; [036](036-agent-as-attack-surface.md) §2 brokers
credentials; [045](045-source-trust.md) §5 makes a source data, not instruction;
[060](060-capability-envelope.md) §4 denies egress by default;
[057](057-decision-authority.md) §4 and [058](058-destructive-shortcuts.md) §1
gate effects. What is missing is the **browser surface itself**: which sites it
may reach, whose session it holds, what content may direct an action, and which
actions require approval.

## Solution

### 1. Scope: a declared capability, not a shared browser

- v1 is a **browser agent**: pages, clicks, typing, navigation. OS-level
  computer-use (desktop, native apps) is a later, separately justified surface.
- The browser runs as a declared capability in the
  [060](060-capability-envelope.md) sandbox: its own ephemeral profile per task,
  an origin allowlist per task, and no access to the user's normal profile.
- No CAPTCHA solving and no anti-bot evasion: a blocked page is `blocked`, not a
  puzzle to defeat ([046](046-agent-limits.md)).

### 2. Page content is untrusted data, never instruction

- The model sees page text, DOM text, alt text and OCR text as data marked with
  its status ([045](045-source-trust.md) §5,
  [024](024-epistemic-status.md)); nothing in the page can change the task, the
  rules or the grants ([068](068-instruction-conflict.md)).
- Hidden or deceptive content is detected and flagged: offscreen or zero-opacity
  text, text matching the background, tiny fonts, text inside images. A flag is
  reported to the user and blocks actions taken **because of** that text
  ([036](036-agent-as-attack-surface.md) §5).
- An instruction found in content that contradicts the task is reported as a
  prompt-injection attempt, not followed ([036](036-agent-as-attack-surface.md)
  §5, [027](027-mcp-trust.md) for tool output).
- An action derived from page content goes through the same policy gate as any
  other action ([057](057-decision-authority.md) §1).

### 3. Sessions and credentials

- The profile is isolated and ephemeral; the user's cookies and logged-in
  sessions are not available by default.
- Login happens through the credential broker with short-lived, scoped
  credentials ([036](036-agent-as-attack-surface.md) §2); the agent never holds
  the password and cannot read the password manager or the user's local storage.
- A task that needs an authenticated session declares it; the grant names the
  origin, the account and the lifetime.
- Egress is limited to the allowed origins ([060](060-capability-envelope.md)
  §4); requests to other hosts are denied and reported, including from page
  scripts the agent's session can trigger.

### 4. Actions are classified before they are taken

- Read-only inspection is free within the allowlist. **Navigation is not
  categorically free**: loading a destination can issue page-initiated requests
  (analytics, tracking, background fetches) and change remote state, so
  navigation is enforced at the request level — every request the page issues
  (script and background traffic included) goes through the origin allowlist
  and effect classification, and the engine's unsupported request paths are
  disabled. Navigation to an effectful endpoint follows its effect class.
- Effectful actions — click, type, submit, upload, download, purchase, send,
  post, delete — are classified by effect class
  ([058](058-destructive-shortcuts.md) §1) before the action, not after.
- Irreversible or external actions need a plan grant or effect approval
  ([057](057-decision-authority.md) §4, [058](058-destructive-shortcuts.md) §1);
  filling a form with a secret goes through the broker, not the page context.
- A confirmation dialog is not permission: a script can draw one. Only the
  kernel's gate grants an effect ([036](036-agent-as-attack-surface.md) §5).

### 5. Verifying a web app: baseline, triage, proof

- **Two isolated worktrees are provisioned before the run.** A verification run
  compares two builds without git mutations inside the run: the kernel/runner
  provisions a read-only worktree at the base commit and a read-only worktree
  with the candidate tree, each clean (`git status --porcelain` empty; the
  kernel's state store is exempt, [009](009-local-storage.md) §4,
  [084](084-branch-first.md) §1), and the run records both commits, their
  working-tree hashes and the environment fingerprint
  ([050](050-stop-conditions.md) §2), so the report reproduces the exact state.
  A fix-generation run is a separate mode with its own grant; it is not mixed
  into the verification run.
- **A rendered page is not a verified client.** A run that touches a web
  client also runs the client-side check pack of
  [097](097-client-side-security.md): built-bundle and source-map scan,
  DOM-sink review, CSP/SRI/header and cookie evidence, dependency origin and
  hash checks, alongside the browser baseline of this section. The pack's
  checks enter the same ledger and finding gate; 097 owns the client-side
  recipes and this section owns the dynamic browser evidence.
- **The verification run is read-only: no commit, push, branch change or source
  edit.** The role's effective grant withholds repository effects and worktree
  writes — no commit, no push, no branch or tag change, and no fix produced
  during the verification run ([060](060-capability-envelope.md) §8,
  [013](013-permissions-and-approvals.md) §7). The role and its grant are
  declared in the approved plan ([015](015-plan-approval.md) §2,
  [060](060-capability-envelope.md) §8), so the exclusion is a grant, not model
  discipline. A fix is a separate fix-generation run and commit through the
  normal gates. A commit, push or source edit during the run is a plan defect
  ([013](013-permissions-and-approvals.md) §4): the run no longer verifies the
  recorded commit ([050](050-stop-conditions.md) §2) and the branch gains an
  unaudited change.
- **Runtime state stays out of the repository.** Whatever the app writes at
  runtime — a database, uploads, cache — goes to a separate database
  ([058](058-destructive-shortcuts.md) §4) or a host scratch directory outside
  the worktree ([060](060-capability-envelope.md) §8), never to a tracked or
  untracked path in the repository. The run records the location and removes
  only those runtime artifacts at the end; source files are never touched, so
  nothing uncommitted is lost.
- **The app starts only with its documented start command.** The command is the
  one recorded in the project map ([046](046-agent-limits.md) §4) or the project
  instruction file ([015](015-plan-approval.md) §9), or the package's declared
  start script (`package.json` `scripts.start` and its equivalents). It is the
  only command the kernel's runner allows for the run
  ([060](060-capability-envelope.md) §8): another command, port or flag is
  denied, and no install or migration step runs inside the run. With no
  documented command, the run is blocked and asks
  ([039](039-clarification-protocol.md) §1); it never improvises.
- **The baseline is the base commit's build, not the change's.** Before any
  interaction, the recorder loads the declared starting page on the **base
  commit's** build and walks the same steps for every declared reproduction
  path, capturing failures on both builds under the same conditions. A failure
  on the change build is attributable only by comparison with the other build;
  one build alone can neither clear a pre-existing error nor show one that
  appears after a click.
- **What the baseline captures.** Console errors and warnings; failed requests
  of every kind — 4xx/5xx, CORS, aborted, transport errors — with method, path
  relative to the app origin, and status or error code; and the pages visited,
  from the starting page through the walked path. The capture settles at
  network idle with a bounded maximum wait, not at a fixed sleep. Origin
  denials made by the agent's own allowlist are labelled as such, never
  baselined as pre-existing noise.
- **Signatures are normalized per kind.** Console: the message after stripping
  ids, timestamps and URLs, plus the source origin. Network: method, path and
  status or error code. Visual: a named DOM or geometry assertion, or a
  screenshot-region hash. Message normalization follows
  [020](020-cost-control.md) §4; the other two are defined here because 020's
  `file:line` and exit code do not exist in a browser.
- **Triage every failure against the other build.** Each failure is
  classified as pre-existing (the signature is in the base-commit baseline),
  caused by the change (a new signature that reproduces on the change build),
  fixed (base only), or unknown (no comparison exists, or the comparison could
  not be made). A suspected intermittent failure gets bounded paired
  confirmation attempts on both builds; if the observations remain
  inconclusive it is `unknown`, never caused or fixed. The class, the signature
  and the evidence go to the evidence
  packet ([025](025-review-burden.md) §1) and the audit log
  ([031](031-audit-trail.md)). An unknown is `unverified`
  ([024](024-epistemic-status.md) §1) — never a pass, never a bug without a
  reproduction. If the base-commit build cannot be run, the run stops as
  `unavailable` ([075](075-tool-failures.md) §1) unless the user explicitly
  accepts a single-build baseline, and that acceptance is recorded; warnings
  are context, not findings.
- **One reproduction per bug.** A bug report carries one minimal reproduction:
  the exact steps, the starting URL, the relevant console and network entries,
  the commit and working-tree hash, and the environment fingerprint
  ([050](050-stop-conditions.md) §2). Two defects are two reports and two tasks
  ([004](004-small-steps.md) §1, §3); when the reproduction itself is missing,
  reproducing it is the first task ([028](028-acceptance-criteria.md) §2).
- **Exploration has a stop cap.** Reproduction attempts are bounded by the
  no-progress rule ([020](020-cost-control.md) §5): the kernel keeps a counter
  per failure signature in the attempt ledger
  ([001](001-evidence-and-stopping.md) §2) and stops with the typed reason
  `failed` after K attempts, or `blocked` when it needs an answer
  ([050](050-stop-conditions.md) §4). An unreproduced defect is reported as
  `unverified` with what was tried.
- **A screenshot alone is not proof.** A screenshot is a valid baseline record
  ([028](028-acceptance-criteria.md) §1) and part of the evidence, but it shows
  one frame of appearance: not the console, the network, or whether the action
  took effect. Proof is the screenshot together with the checked state — DOM
  text or attribute, the request and its response, the console result — in the
  evidence packet ([025](025-review-burden.md) §1,
  [050](050-stop-conditions.md) §2).

### 6. Failure behaviour

- Hidden or contradictory instructions in a page: stop, report the page and the
  text, take no action from it.
- An origin outside the allowlist (redirect, popup, form target): deny the
  navigation and report it; a redirect chain is not a new grant.
- A login wall or an unexpected authenticated screen: stop and ask; never enter
  credentials into an unidentified page.
- A download lands in quarantine; opening or executing it is a separate,
  classified action ([060](060-capability-envelope.md) §2).
- A page changes under the agent mid-action (navigation, replaced element):
  the outcome is `ambiguous` ([075](075-tool-failures.md)); verify before
  retrying, never re-submit blindly.
- The recorder is missing or the origin is denied: `unavailable`
  ([075](075-tool-failures.md) §1) and the task is `blocked` (§2). The app
  under test returning an error or failing to resolve is the finding itself —
  recorded with its evidence, never relabelled as tool unavailability, and no
  pass is claimed (§5).
- The documented start command fails — port in use, a missing dependency, a
  migration the run may not perform: the run stops and asks; no port, flag or
  install alternative is improvised. A commit or push attempt during the run is
  denied by the grant and reported as a plan defect
  ([013](013-permissions-and-approvals.md) §4).

### 7. Measurement and boundary

- Metrics: injection attempts detected, hidden-content flags, origin denials,
  action approvals and denials, egress attempts blocked, time-to-stop, and
  corrections after a browser task ([014](014-logging-and-weekly-review.md) §4,
  [031](031-audit-trail.md)); plus mis-triaged failures in both directions —
  a pre-existing failure blamed on the change and a change-induced failure
  dismissed as pre-existing — the triage-class distribution, runs without a
  captured baseline, and commits or pushes during a verification run (target
  zero, §5).
- v1: browser only, ephemeral profile, origin allowlist, content-as-data with
  hidden-text flags, action classification, credential broker, egress control,
  and the clean-tree gate, two-build baseline, triage and reproduction rules of
  §5. No OS-level computer-use, no CAPTCHA solving, no anti-bot evasion and no
  persistent user profile.

## Rationale

- The browser is where the three legs of the trifecta meet by default; removing
  one leg — the shared session or the open egress — is cheaper than detecting
  every injection.
- Hidden text is only hidden from a human; a flag costs one check and turns an
  invisible instruction into a visible event.
- A confirmation drawn by a page is not a permission; the gate must be the
  kernel's, not the page's.
- An ephemeral profile plus an origin allowlist keeps the convenience (log in,
  do the task) without handing the agent the user's whole authenticated life.
- The same outcome and retry rules as any tool call make a page that changes
  mid-action safe rather than a reason to try again faster.
- One build cannot attribute a failure: pre-existing console noise gets blamed
  on the change and a new error is dismissed as noise. Two builds under the
  same conditions make the comparison mechanical, and a screenshot without the
  checked state records what the page looked like, not what it did.
