# Problem 003 — Progress visibility

Status: accepted
Date: 2026-12-10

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

### 5. Boundaries

- A one-step task still appears as a single card; the board does not add detail.
- The board reads the log only; it never executes actions.

## Rationale

- The user sees the stage and the evidence on demand; chat stays for dialogue.
- The board cannot drift from reality because it is derived, not maintained.
- Detail stays where it is useful: in the log.
