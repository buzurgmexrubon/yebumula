# Problem 083 — Interruption that loses work: accidental keys and stop-as-cancel

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — the draft store is `.yebumula/drafts/<task>/` and is deleted when the task reaches a terminal state and its checkpoint is recorded (§5, with [103](103-memory-map.md) §3 F1)

## Problem

An agent treats interruption as cancellation. Escape aborts the running task,
Enter sends whatever is in the composer, Cmd+Q exits the application, and a
stray keystroke destroys work the user did not mean to stop. The draft that was
never sent disappears, the streaming answer disappears, the tool call that was
mid-flight is neither completed nor recorded, and the task state no longer
matches what the user believes happened.

The keys are ordinary and adjacent: Escape, Enter, Ctrl+C, Cmd+Q. Nobody presses
them maliciously; they are pressed by habit, by a misplaced hand, or by a user
who meant to dismiss a menu. A design that maps them to irreversible actions
makes every user a source of loss.

[038](038-work-in-progress.md) defines parking and checkpoints when the user
switches tasks, and [072](072-task-lifecycle.md) requires a checkpoint on every
non-done exit. [075](075-tool-failures.md) defines the ambiguous tool outcome,
[058](058-destructive-shortcuts.md) gates irreversible effects, and
[063](063-git-and-log.md) defines undo per effect class. What is missing is the
**interruption contract** on the input channel: what stop means, what is
preserved, and which key can never cause loss.

## Solution

### 1. "Nothing lost" is defined

At the moment of any interruption — pause, cancel, quit, crash — the following
survives and is restorable:

- the user's unsent draft, with its timestamp and task id;
- the agent's streaming output up to the interruption point;
- the task checkpoint: what is done, what remains, the next step, the pending
  verification ([038](038-work-in-progress.md) §2);
- the in-flight tool call's intent record (operation id and reconciliation
  information, [075](075-tool-failures.md) §3), so after any interruption —
  including a hard crash — its outcome, or its `ambiguous` status and the
  evidence collected so far, is recoverable;
- partial artifacts and the workspace state.

**Persistence cadence is bounded, not per keystroke/token.** Drafts and
streaming output are persisted debounced (default every 500 ms) and flushed at
line/chunk boundaries and on clean pause/quit; clean exits and pauses lose
nothing. A hard crash can lose at most the last persistence window (default up
to 1 second of typing or streaming), and that bound is stated rather than
claiming zero loss up to the exact crash instant. The normal path preserves
every item; a storage failure follows §7, is reported, and never discards a
draft silently.

### 2. Stop means pause

- Escape parks the task (`parked`, [072](072-task-lifecycle.md) §2) at the
  next safe boundary, writes a checkpoint and leaves it resumable. It does not
  cancel.
- Cancel is a separate, explicit action — a menu item or a named command — and
  it asks for confirmation when work is running. An accidental second Escape
  does not cancel.
- Resume is one action and starts from the checkpoint with the pending
  verification first ([038](038-work-in-progress.md) §3); the agent does not
  resume as if the work were accepted.
- Parked and cancelled are different states with different promises: parked
  work continues, cancelled work is recorded as abandoned with what remains
  ([072](072-task-lifecycle.md) §3).

### 3. Accidental input is a design case

- Enter sends only when the composer has focus, the draft is non-empty, the
  input method is not composing (IME composition is finished), and the send
  guard has elapsed. The guard starts when the composer gains focus or an
  overlay/menu closes and lasts 300 ms (configured); it is not measured from
  the last keystroke, so fast typing then Enter works. A menu, an approval
  dialog or a terminal pane does not send.
- A send is reversible until the task enters `acting`: the draft remains
  editable and the agent has not executed anything before that. The UI makes
  the difference between "sent" and "acting" visible; after `acting`, edits
  create a new message, not a silent rewrite.
- Cmd+Q, window close and app quit ask once when work is running or a draft is
  unsaved. The safe default is to keep running and preserve the draft; quitting
  loses nothing but requires an explicit choice when an irreversible effect is
  in progress.
- Ctrl+C in the terminal pane terminates the pane's foreground process only;
  it does not cancel the task or close the app. A destructive shortcut is never
  a single unmodified key.
- Shortcuts are remappable and the destructive ones are listed in one place;
  no feature invents a new global key that acts without focus.

### 4. Interrupting a tool call

- Pause interrupts at a safe boundary: the current tool call is allowed to
  reach a state that can be checkpointed. If stopping mid-call would corrupt
  state, the kernel waits up to the tool's timeout
  ([018](018-implementation-language.md) §6), records why and, if the outcome
  is still unknown, records `ambiguous` ([075](075-tool-failures.md)) and
  reports it.
- If the outcome is unknown, it is recorded as `ambiguous`
  ([075](075-tool-failures.md)); the agent verifies with a read-back or the
  effect ledger before any retry. It never re-submits blindly.
- An irreversible effect that has started is completed or compensated
  ([058](058-destructive-shortcuts.md) §5, [063](063-git-and-log.md) §3); it is
  not torn in half by a key press.
- A tool that ignores the interrupt is reported and the task can still be
  cancelled; the kernel does not claim a clean stop it did not achieve.

### 5. Drafts and crash recovery

- Drafts are persisted per task in the restricted local draft store
  `.yebumula/drafts/<task>/` ([103](103-memory-map.md) §3 F1,
  [009](009-local-storage.md) §4); secrets never enter a draft, and a secret
  that does is removed through the audited exception and triggers a rotation
  event ([009](009-local-storage.md) §3, [016](016-secret-safe-commits.md)
  §5). Drafts survive quit and crash and are deleted when the task reaches a
  terminal state and its checkpoint is recorded.
- On restart after an unclean shutdown, the agent detects the missing clean
  exit, shows the last checkpoint and any unverified effects — every unmatched
  operation intent ([075](075-tool-failures.md) §3) — and resumes only after
  the pending verification ([072](072-task-lifecycle.md) §3). It does not claim
  the task succeeded.
- A restored draft is never auto-sent; the user reviews and sends it.
- The restore view answers three questions: what was running, what was
  preserved, and what is the next safe action.

### 6. Audit and visibility

- Every pause, cancel and quit records actor, time, reason, task id and
  checkpoint id ([031](031-audit-trail.md)).
- The user sees what was preserved and where the resume point is; a loss is
  never silent.
- The weekly review reports interrupted tasks, restores, ambiguous outcomes
  and any case where preservation failed
  ([014](014-logging-and-weekly-review.md) §4).

### 7. Failure behaviour

- Checkpoint write fails: stop before any further effect and report; do not
  continue with an unrecorded state.
- Draft store unavailable: keep the draft in memory, warn, and block quit
  until the user explicitly confirms the loss; the loss and its reason are
  recorded, never silent. When the local store itself cannot accept the record,
  the loss is written to stderr/OS system log or held in an in-memory queue
  that flushes if storage recovers before exit — and a hard crash during a
  storage outage is acknowledged as unrecordable on disk, not claimed recorded.
- Ambiguous tool outcome: no retry until verified (§4).
- Quit during an irreversible effect: warn with the exact effect and require an
  explicit choice; the safe default is to wait.
- A restored checkpoint is stale or inconsistent: re-read the task and ask one
  question ([039](039-clarification-protocol.md)); never resume silently.

### 8. Boundary

v1: pause/cancel semantics, accidental-input guards, draft persistence, crash
recovery, safe interruption of tool calls and audited checkpoints. No
time-travel undo, no automatic resumption without confirmation and no
guarantee that a killed external process finished — an unknown outcome is
recorded as ambiguous, not invented.

## Rationale

- Accidental keys are normal behaviour, not user error; a design that makes them
  destructive will lose work, and the loss will be blamed on the user.
- Pause and cancel look similar only from a distance: one must preserve, the
  other must record an ending. Conflating them is what turns Escape into a data
  loss event.
- Persisting a draft and a checkpoint is cheap compared with the work it
  protects, and it is the only way "nothing is lost" can be verified.
- A mid-flight tool call is the hardest case; recording `ambiguous` and
  verifying before retry is the same discipline as
  [075](075-tool-failures.md), applied at the moment of interruption.
- Auditing the interruption makes preservation testable instead of a promise.
