# Problem 101 — Interface quality: the half of the product that is felt

Status: accepted
Date: 2026-12-15

## Problem

The result of the work is half the product; the other half is how it feels to
see, control and trust that work. [100](100-control-surface.md) defines what
the interface can see and do. But "perfect UI/UX" is not a requirement anyone
can verify: without a written standard, every screen is judged by taste, dead
ends and slow feedback are found after release, accessibility and language are
afterthoughts, and "it feels good" cannot be tested or regressed.

Existing rules cover parts: [032](032-severity-ui.md) owns severity
presentation and danger confirmation, [083](083-lossless-interruption.md)
accidental input, [017](017-language-contract.md) language,
[088](088-question-interface.md) and [003](003-progress-board.md) §5 the
question and report shape, [078](078-observability.md) explainability and
[074](074-performance.md) measured budgets. What is missing is the
cross-cutting **experience contract**: the quality bar, one design-system
source of truth, and how the bar is verified per release.

## Solution

### 1. Five user promises, each written as a verifiable requirement

1. **I know what is happening.** Every state the kernel knows is visible and
   truthful ([100](100-control-surface.md) §2); the screen never shows a state
   the records do not support.
2. **I know what to do next.** There is no dead end; every blocked, error and
   empty state names its cause and offers the action that resolves it — or,
   for an external dependency, the exact condition and a way to inspect it.
3. **It responds immediately.** Every input is acknowledged within the
   interaction budget, and no screen waits on a model or a tool to become
   usable (§4).
4. **Nothing is lost by accident.** No single unmodified key causes loss;
   destructive actions are confirmed; reversible ones can be undone
   ([083](083-lossless-interruption.md), [032](032-severity-ui.md) §3).
5. **It works for me.** My language, my keyboard or screen reader, my window
   size (§6).

Each promise maps to conformance cases in §8; a screen that violates one is a
defect, not a style opinion.

### 2. One design system, one source of truth

- One versioned design-system package (tokens and components) is the source of
  truth for every visual surface: colour (semantic tokens `info`, `warning`,
  `danger` from [032](032-severity-ui.md) §2, surfaces, text), typography,
  spacing, focus ring, motion and layer order. A screen does not invent a
  colour, spacing or component; a missing pattern is a one-time addition to the
  system, reviewed once, not local styling.
- Every component ships with its full state set: default, hover, focus,
  active, disabled, loading, empty, error, success, stale, read-only and
  dangerous. A component without those states is incomplete.
- The same concept has one word and one icon everywhere (task, check, grant,
  question, evidence). Interface copy follows the language contract
  ([017](017-language-contract.md) §3): the user's language for the interface,
  English for identifiers.
- Themes: light and dark from the system preference, plus a higher-contrast
  option; contrast is verified automatically (§8). Motion is short and honest;
  reduced motion is respected ([032](032-severity-ui.md) §2: no flashing).
- Visual changes have snapshot tests; a token change records why, with the
  measured effect when it touches contrast or size.

### 3. No dead ends

- Every screen answers three questions without a separate help page: where am
  I (workspace, project, task, step), what is happening (state, progress,
  blocker) and what can I do next (primary action, alternatives).
- A blocked state shows its blocker and the condition that unblocks it
  ([072](072-task-lifecycle.md) §2), with an action that opens the exact place
  — answer the question ([088](088-question-interface.md)), approve the grant
  ([013](013-permissions-and-approvals.md) §3), fix the environment
  ([071](071-test-environment-mismatch.md) §5), wait on a named dependency.
  A bare "blocked" is a defect.
- An error states what failed (kernel fact, plain words), what was not changed
  (atomic, [100](100-control-surface.md) §3) and the next action; a raw record
  id is offered for detail. A short code alone is not an error message.
- A restricted view says why it is restricted and how its owner may open it
  ([100](100-control-surface.md) §2); never a blank panel.
- Empty and loading states explain what will appear and how to start. Loading
  shows real state from records; invented progress bars are forbidden
  ([078](078-observability.md) §2, §4, [003](003-progress-board.md) §1). When
  progress cannot be measured, the UI says so.
- Fail-closed clarity: when the state is unknown, the UI says unknown or stale,
  never "done" ([024](024-epistemic-status.md) §1).

### 4. Responsiveness: budgets instead of "feels fast"

Owned by [074](074-performance.md) as a measured requirement; these are the
interface budgets against a local supervisor:

- **Input acknowledgement ≤ 100 ms p95** for focus, hover, click and key state
  changes; an action that cannot complete immediately shows a pending state
  that is distinct from success.
- **Command round-trip:** the kernel's record for an accepted local command is
  appended and returned within p95 ≤ 300 ms for commands that do not run a
  verification or parse check; a command that runs a check or a longer
  operation returns an operation id immediately and streams progress
  ([075](075-tool-failures.md) §3). No UI action waits for a model call; model
  work is asynchronous and visible as state.
- **Log event to visible update ≤ 1 s p95 and ≤ 2 s p99** on the same machine
  for the normal board; when the budget is exceeded, the stale indicator
  appears instead of silent lag.
- **First meaningful view** for a project with 10 000 log events: ≤ 1 s p95,
  using the incremental projection ([003](003-progress-board.md) §1) and
  virtualised lists; a larger archive opens progressively and never freezes.
- Budgets are measured in automated performance tests with a fixed dataset and
  a recorded environment ([074](074-performance.md) §2); a breach blocks the
  merge like any failing check ([074](074-performance.md) §4). The numbers
  change only by a recorded decision, not by per-screen hacks.
- Heavy content (large diff, long log, image) is streamed and virtualised and
  never blocks input. The UI degrades visibly: pagination, "load more" from
  real records, or "too large to show here — open the record"; never a blank
  screen and never a silent truncation that looks complete.

### 5. Safe interaction

- [083](083-lossless-interruption.md) owns the accidental-input contract and
  [032](032-severity-ui.md) owns the danger and warning gate; this document
  applies them everywhere: no destructive action is bound to a single
  unmodified key; the default focused control is the safe choice; a destructive
  control is visually and spatially separated from the primary action and its
  label names the real effect ([032](032-severity-ui.md) §2).
- Escape is layered and focus in a text field never parks the task: in a
  text, diff or composer field Escape cancels or blurs the edit first; in an
  overlay or menu it closes the topmost one; only on a non-editing surface
  does Escape park the task as [083](083-lossless-interruption.md) §2 defines.
  A menu, dialog or terminal pane never sends
  ([083](083-lossless-interruption.md) §3).
- Every action is either reversible from the interface with an explicit undo
  ([100](100-control-surface.md) §3) or passes the danger or warning gate; a
  reversible action never silently becomes permanent, and an undo is visible,
  not hidden.
- Structured form edits auto-save with conflict detection (compare-and-swap,
  [067](067-stale-context.md) §5); a conflicting edit shows both versions and
  asks, never overwrites the other writer. Drafts survive quit and crash
  ([083](083-lossless-interruption.md) §5).
- No surprise: focus moves predictably, a dialog traps focus and returns it to
  the trigger, notifications are never used for consent, and nothing changes
  under the user's cursor without a visible record
  ([014](014-logging-and-weekly-review.md) §1).

### 6. Accessible, localised and device-fit

- **WCAG 2.2 AA is the floor** for the web UI: full keyboard operation, visible
  focus, logical order, no keyboard traps, screen-reader names and live-region
  announcements for state changes that matter, contrast, target size,
  reflow, reduced motion, no colour-only encoding
  ([032](032-severity-ui.md) §2). Automated checks run in CI; a manual
  keyboard pass and screen-reader pass are part of the release checklist.
- The interface is usable with a keyboard alone
  ([081](081-self-contained-workspace.md) §3); shortcuts are remappable and
  listed in one place, and destructive ones are marked
  ([083](083-lossless-interruption.md) §3).
- **Language:** every visible string is localised to the user's language
  ([017](017-language-contract.md) §3), with the plain-language rule — a
  non-expert can understand each sentence; jargon is explained once and the
  same term is used consistently ([017](017-language-contract.md) §4). No
  hard-coded strings in the UI.
- **Responsive:** one layout system from a narrow phone width (360 px) to a
  large desktop; primary controls meet the touch target minimum; no interaction
  depends on hover, drag or double-click alone. On small screens the layout
  prioritises observe, approve, answer and stop
  ([100](100-control-surface.md) §7); editing stays reachable rather than
  existing only at one size.
- TUI and CLI are not exempt from the promises in §1: state, next action and
  error text follow the same clarity rules; a TUI has a text form for anything
  a GUI shows ([081](081-self-contained-workspace.md) §7,
  [032](032-severity-ui.md) §6).

### 7. Honesty is the feeling: signals the user can trust

- Status words mean one thing and match the record: verified, unverified and
  model-claimed are distinct ([002](002-proof-of-work.md) §1,
  [024](024-epistemic-status.md) §1, [050](050-stop-conditions.md) §1);
  `approved`, `prepared`, `applied` and `verified` are not collapsed
  ([013](013-permissions-and-approvals.md) §3).
- Kernel facts are rendered from the record; model-supplied text is a
  separate, labelled block ([032](032-severity-ui.md) §2); an explanation
  walks records, never narrative ([078](078-observability.md) §3).
- Every decision surface carries what
  [010](010-recommendation-and-decision.md) §2 requires: the basis type
  (verified fact, reasoned inference or assumption), the recommended option
  first, the alternatives, the main risk and what would change the
  recommendation; the user's choice is recorded
  ([057](057-decision-authority.md) §3).
- Failures, retries and ambiguous outcomes are visible with count and reason
  ([075](075-tool-failures.md) §3, §5); nothing is retried behind the user's
  back and nothing shows a green state before the evidence exists.
- Defaults are safe and stated: the recommended option is first and marked
  ([088](088-question-interface.md) §1), but `ok` never accepts an irreversible
  item ([088](088-question-interface.md) §2, [032](032-severity-ui.md) §3).

### 8. Verification: the bar is tested, not reviewed by taste

- **Conformance cases.** Each requirement in §1–§7 gets a testable case in the
  UI test suite; once the code lands, the UI suite runs in CI alongside the
  docs checks (the docs workflow owns docs checks today):
  - *automated:* accessibility scan (axe or equivalent), contrast and token
    checks, visual-regression snapshots, localisation completeness (no missing
    keys, no hard-coded strings), latency and first-view budget benchmarks,
    empty/error/blocked/stale state snapshots generated from fixtures;
  - *scenario:* the core journeys run in a real browser — start a task,
    approve a plan, answer a question, edit a file, stop-all, resume after a
    crash, inspect "why", open an evidence record, handle an ambiguous outcome,
    reconnect from stale — each asserts the visible state and the next action;
  - *manual, per release:* a keyboard-only pass, a screen-reader pass and a
    plain-language read of new strings.
- **Dead-end scan:** a fixture (or a recorded sample of real states) renders
  every blocked, error, empty and restricted state and asserts at least one
  next action per state; a state with none fails the suite.
- **Usability evidence.** "Feels good" is measured, not assumed: a configured
  minimum N of users across a stated rolling window — including non-experts —
  run the same core journeys; record task success, time to complete, errors
  and recovery, and a short clarity and trust rating after the session; track
  per release. Below the minimum the result is `inconclusive`, following
  [022](022-measuring-real-benefit.md) §4; perception is recorded, never
  trusted as the only signal ([022](022-measuring-real-benefit.md) §3, §5). A
  score drop beyond the sample threshold, or alongside a measured task-metric
  drop, is a defect to diagnose, not noise.
- **Defect classes, counted in the weekly report**
  ([014](014-logging-and-weekly-review.md) §4): dead end, misleading or
  contradictory state, silent failure, lost input, latency-budget breach,
  accessibility failure, missing localisation. A defect gets a conformance case
  before the fix, the same rule as a regression test
  ([056](056-architecture-integrity.md) §8).
- A quality claim without a passing suite or a measured session is `unverified`
  ([024](024-epistemic-status.md) §1), like any other claim.

### 9. Failure behaviour and boundary

- A budget is exceeded: the UI shows stale or degraded state and the breach is
  recorded; it never hides lag or drops records silently.
- The design system or a component fails to load: the UI degrades to a plain,
  usable text form; gates and confirmations still work
  ([032](032-severity-ui.md) §6).
- An accessibility check or a state snapshot fails in CI: the change does not
  merge until fixed; a waiver carries the owner, approver and expiry of
  [050](050-stop-conditions.md) §1 and
  [010](010-recommendation-and-decision.md) §5 and is shown as a live waiver.
- A missing translation key: the fallback text is shown and the gap is
  recorded, never an empty label.
- A usability session contradicts a design assumption: the finding is recorded
  with its scenario and the next change tests it; taste is not an argument
  against measured failure.
- v1: one design-system package, the component state set, the no-dead-end
  rules, latency budgets, the WCAG 2.2 AA baseline, the responsive web UI,
  localised strings, the conformance suite and the usability-evidence loop.
  *Not in v1:* native desktop or mobile UI codebases
  ([100](100-control-surface.md) §7), a theme marketplace, UI plugins
  ([077](077-extensions.md) §7), animated mascots or gamification, and
  personalisation beyond [035](035-personalization.md).

## Rationale

- The work result is half the product and the experience is the other half: an
  interface the user cannot see through, trust or operate is a failed product
  even when the agent's work is right.
- A promise written as a testable requirement can be verified and regressed;
  "beautiful and intuitive" cannot. The five promises turn feeling into cases
  the suite and the usability sessions can judge.
- One design system and one word per concept make the interface predictable;
  a dead end is where trust ends, so it is a defect class.
- Budgets and honesty protect confidence in the numbers on screen: a green
  check that can be wrong is worse than a slow screen.
- Accessibility, localisation and responsiveness are not extras; the user's
  language, body and device are the conditions under which the product exists.
