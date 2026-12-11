# Problem 003 — Progress visibility

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — a fixed report shape and the question protocol (§5)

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

### 2. Columns and cards

- Columns: **To do / In progress / Blocked / Verify / Done**.
- A card shows the title, the state, and one line of evidence (for example
  "3/3 checks passed").
- Expanding a card shows the evidence records and log links.
- The board carries no detail; detail lives in the log.

### 3. UI

- A local web dashboard bound to `127.0.0.1`, read-only, refreshed automatically
  when the log changes.
- CLI fallback: `yebumula board` prints the same board as text.
- The dashboard is never exposed beyond localhost by default.

### 4. Chat is not a progress channel

- Chat carries questions, decisions and a short final summary.
- Progress lives on the board; the agent does not narrate every step in chat.
- The final summary links to the board and the evidence, instead of repeating it.

### 5. Report shape and the question protocol

- **One report per unit of work, three parts:** **Qilindi / Tekshirildi /
  Qoldi** — what changed, what was actually verified, what remains. A tier 0
  task (a typo, a one-line fix) is a single report line.
- **The three parts and their grammar are invariant; the presentation is
  not.** Length and verbosity follow the user's personalization
  ([035](035-personalization.md) §4), and the labels are user-facing text in
  the user's language ([017](017-language-contract.md) §3). Shortening the
  report never drops Tekshirildi.
- **Tekshirildi names the commands that actually ran** and their result, and
  says plainly when something was not verified. A command that did not actually
  run is never claimed ([001](001-evidence-and-stopping.md) §4: progress is an
  external signal, not the model's own assessment). Docs-only work names the
  checks it really performed — the file read, the structural checker — instead
  of inventing a test command.
- **Qoldi is a question list, never prose.** Every remaining task or decision,
  up to the open list's ten-item cap ([088](088-question-interface.md) §3), is
  a numbered question with lowercase lettered options, the recommendation
  first and marked, at most three per round
  ([088](088-question-interface.md) §1, [039](039-clarification-protocol.md)
  §2). Each question states its basis, its main risk and what would change the
  recommendation ([010](010-recommendation-and-decision.md) §2). `ok` accepts
  every recommended option in the open list; `1a` or `2b` resolves; a reply
  that matches no open question prints the open list and is never guessed into
  an answer ([088](088-question-interface.md) §2). `Qoldi: yo'q` is written
  only when nothing remains.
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
- The board reads the log only; it never executes actions.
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
