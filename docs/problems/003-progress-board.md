# Problem 003 — Progress visibility

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — a fixed report shape and the question protocol (§5)
Amended: 2026-12-15 — the local web UI is a control client through the kernel API; the board projection stays read-only (§3, §6; [100](100-control-surface.md))

## Problem

The user should not have to read every action in chat: the agent showing all its
work in the chat duplicates work and disappears into the scroll. The user needs
to see the current stage at a glance, open the relevant part when needed, and get
details only in logs.

## Solution

### 1. Board as a projection

- The board is a projection of the append-only session log, not separately
  maintained state. Restart and resume rebuild it from the log.
- One source of truth: the log. The board never becomes a second state store.
- **The log has a record schema and a damaged tail rule.** Every event carries a
  schema version, event id, timestamp, task id and the fields of
  [014](014-logging-and-weekly-review.md) §1. A truncated or malformed tail
  record on crash is reported as damaged and quarantined, never silently
  dropped or read as valid; the projection rebuilds from the last valid record
  and flags the gap. A task left `active` or `verifying` with no live worker
  after a restart is shown as interrupted/unverified until recovery
  ([072](072-task-lifecycle.md) §5, [075](075-tool-failures.md) §3); it does
  not stay "In progress" as if work were running.
- **Rebuild is incremental.** The projection advances by tailing new log events
  and falls back to a full replay when the tail is invalid or the index is
  missing; full replay is bounded and can run off a snapshot of the log, so a
  long session does not rebuild from zero on every change.

### 2. Columns and cards

- Columns: **To do / In progress / Blocked / Verify / Done**, a projection of
  the lifecycle states of [072](072-task-lifecycle.md) §2 (`planned`/`active`
  show as In progress, `blocked` as Blocked, `verifying` as Verify, `done` as
  Done; `parked`/`abandoned` are shown separately or filtered).
- A card shows the title, the state, and one line of evidence (for example
  "3/3 checks passed").
- Expanding a card shows the evidence records and log links.
- The board carries no detail; detail lives in the log.

### 3. UI

- The local web UI served by the supervisor on `127.0.0.1` is the primary
  visual client; the board is its home view and is refreshed automatically when
  the log changes.
- CLI fallback: `yebumula board` prints the same board as text.
- The web UI is never exposed beyond localhost by default; server hardening,
  session authentication and mutation checks are owned by
  [100](100-control-surface.md) §6.
- The board itself is a read-only projection; actions from the interface go
  through the kernel control API, never through the projection
  ([100](100-control-surface.md) §1, §3).

### 4. Chat is not a progress channel

- Chat carries questions, decisions and a short final summary.
- Progress lives on the board; the agent does not narrate every step in chat.
- The final summary links to the board and the evidence, instead of repeating it.

### 5. Report shape and the question protocol

- **One report per unit of work, three parts:** **Qilindi / Tekshirildi /
  Qoldi** — what changed, what was actually verified, what remains. A tier 0
  task is a single report line only when `Qoldi: yo'q`, e.g.
  `Tier 0: Qilindi — <change>; Tekshirildi — <command, result>; Qoldi: yo'q`;
  if anything remains, the normal three-part report is used, never one line.
- **The three parts and their grammar are invariant; the presentation is
  not.** Length and verbosity follow the user's personalization
  ([035](035-personalization.md) §4), and the displayed labels follow the
  language contract ([017](017-language-contract.md) §3): the Uzbek labels
  `Qilindi / Tekshirildi / Qoldi` (and `Qoldi: yo'q`) are the localized forms
  of the three invariant parts in other workspaces' language. Shortening the
  report never drops Tekshirildi.
- **Tekshirildi names the commands that actually ran** and their result, and
  says plainly when something was not verified. A command that did not actually
  run is never claimed ([001](001-evidence-and-stopping.md) §4: progress is an
  external signal, not the model's own assessment). Docs-only work names the
  checks it really performed — the file read, the structural checker — instead
  of inventing a test command.
- **Qoldi is a question list, never prose.** Every remaining task or decision is
  a numbered question with lowercase lettered options, the recommendation
  first and marked. At most three are shown per round
  ([088](088-question-interface.md) §1, [039](039-clarification-protocol.md)
  §2): blockers and irreversible items first, then oldest; the remainder is
  indicated in one line (`+N more, see the open-question list`) and is never
  dropped. The open list is capped at ten in the injected view
  ([088](088-question-interface.md) §3); beyond ten, the overflow is kept in
  STATUS.md with the same numbering and shown in the next round as capacity
  frees, so nothing is silently omitted. Each question states its basis, its
  main risk and what would change the recommendation
  ([010](010-recommendation-and-decision.md) §2). `ok` accepts every
  recommended option among the questions shown in the current round, except
  irreversible questions, which always need an explicit `1a`/`1b`; unshown
  questions stay open. `1a` or `2b` resolves; a reply that matches no open
  question prints the open list and is never guessed into an answer
  ([088](088-question-interface.md) §2). `Qoldi: yo'q` is written only when
  nothing remains.
- **A question is recorded when it is asked**, and the open-question list is
  injected first at the next session start
  ([019](019-cross-session-memory.md) §4–§5, [088](088-question-interface.md)
  §3). The chat copy is a view: a question that exists only in chat is a
  defect, because `/clear` erases it.
- **No narration between tool calls.** Work that changes files or runs commands
  opens with one line stating the task tier
  ([070](070-tool-selection.md) §2); the
  report is the closing block, so at tier 0 the opening line and the report are
  one line together. The only interruptions are a tier raise, a blocker or a
  question. If the work outgrows its tier, the agent stops, raises the tier and
  says so before continuing.
- **The report is a projection of the board and evidence**
  ([002](002-proof-of-work.md)), not a second progress source: a report that
  disagrees with the board is a defect, and a Tekshirildi that claims a command
  which did not actually run is a report defect.

### 6. Boundaries

- A one-step task still appears as a single card; the board does not add detail.
- The board projection reads the log only; the interface's actions are kernel
  commands, never writes to the projection
  ([100](100-control-surface.md) §1).
- A plain question or greeting gets a direct answer, not a report.

## Rationale

- The user sees the stage and the evidence on demand; chat stays for dialogue.
- The board cannot drift from reality because it is derived, not maintained.
- Detail stays where it is useful: in the log.
- A fixed report shape makes verification auditable at a glance: the user can
  see which command ran, and an unverified claim stands out instead of blending
  into prose.
- Recording questions where the next session will inject them keeps `1a`
  answerable after `/clear`; narration between tool calls is noise that the
  one report already covers.
