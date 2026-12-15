# Problem 088 — The question interface: a control point nobody can use

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — the question grammar is text and rendered by every surface (web UI, TUI, CLI, STATUS); no GUI-only or voice surface (§7; [100](100-control-surface.md))
Amended: 2026-12-15 — the kernel question record is the ask and answer events in the event log and a derived projection; STATUS and QNA are its projections (§3, with [103](103-memory-map.md) §3 B1, D4)

## Problem

Every rule that keeps a decision with the user is exercised through one
surface: the question. The agent stops, asks, and waits. Whether that control
works depends on how the question is written, how the answer is read, and
whether both survive a cleared session. Today none of the three is defined.

The questions arrive as prose. A paragraph asks for a decision, the options are
scattered through it, the recommendation is implied, and "yes" could mean any
of them. The user answers with a sentence; the agent interprets it. When the
interpretation is wrong, nothing says so — the user sees the work proceed in a
direction they did not choose. The same question comes back next session,
because the answer lived only in the chat. After `/clear`, a bare `1a` means
nothing, and the agent either re-asks or guesses.

Both failures are expensive. A vague question produces a wrong answer, and a
guessed answer is worse than no question: it spends the control point without
the user noticing. A question that is asked twice trains the user to skim.
Together they turn [057](057-decision-authority.md) §5's consolidated question
and [039](039-clarification-protocol.md) §2's "few, targeted" round into
ceremony.

The existing rules name the pieces: [010](010-recommendation-and-decision.md)
§2 says every recommendation carries a basis, the recommended option first, the
risk and the falsifier; [039](039-clarification-protocol.md) §2 caps a round at
three questions and requires a draft contract after one round;
[057](057-decision-authority.md) §5 keeps user-only decisions with the user;
[019](019-cross-session-memory.md) §5 loads a small curated memory rather than
the archive. What is missing is the **interface contract**: the shape of a
question, the grammar of an answer, where both are stored, and what the agent
does when a reply matches nothing.

## Solution

### 1. The shape of a question

- Questions are numbered `1, 2, 3`; options are lowercase letters `a, b, c`.
  Numbers and letters are never mixed: never "option 2".
- The recommended option is first and marked, with one line on why it is
  recommended. Every option states its consequence in one line.
- Each question carries what it needs from [010](010-recommendation-and-decision.md)
  §2: the basis, the main risk of the recommendation, and what would change it.
- At most three questions per round ([039](039-clarification-protocol.md) §2).
  The round ends with a draft contract or plan, with the remaining open
  questions listed — not with an open-ended paragraph.
- No nested questions and no compound question ("should we migrate and when?")
  — compound questions get compound, unreadable answers.
- An irreversible item is never hidden among trivial ones: it is raised as its
  own consolidated question ([057](057-decision-authority.md) §5,
  [013](013-permissions-and-approvals.md) §4).
- **A round that breaks this shape is not opened.** The kernel parses the
  question block before it is recorded: numbering, lowercase options, the
  recommendation first and marked, at most three questions. A non-conforming
  round is refused and rewritten; more than three questions is a rejected
  round, not a signal.

### 2. The grammar of an answer

- `1a 2b` answers question 1 with option a and question 2 with option b.
  Case-insensitive: `1A` is valid. A bulk answer is bound to the exact
  displayed list revision and option identities; if the list changed after
  display, the stale acceptance is rejected and the current list is shown.
- `ok` means **every recommended option among the questions shown in the
  current round**, nothing more, and matches only when `ok` is the entire
  trimmed message. With no open questions, `ok` consents to nothing that was
  not asked. **Irreversible questions are excluded from bulk `ok`** — they
  require an explicit `<number><letter>` answer even when recommended.
- A partial answer is partial: `1a` answers question 1 and leaves 2 and 3
  open; the unanswered questions are not defaulted.
- Free text is bound to a question explicitly: `1: <text>`. This holds for one
  open question as well as for several: unbound text is not an answer — the
  open list is printed and the text is handled as a normal message, so a new
  request, a clarifying question or "check it yourself" while one question is
  open is never consumed as the answer.
- Only the answer forms are consumed. Any other text in the same message is
  handled as a normal message; questions answered by the reply are answered,
  and the rest stay open.
- A reply that does not match an open question is **never consumed as an
  answer**. The agent lists the open questions again and handles the message as
  a normal request; it does not pick the closest option, the first option, or
  the recommendation as the answer. Guessing what the user meant is the failure
  this rule exists to prevent.
- Free text is recorded verbatim and is not semantically compared with the
  options: no contradiction check, no mapping to "the nearest option". The
  derived decision is restated in one line; a correction is a new answer that
  supersedes the old one.

### 3. Questions live in STATUS, not in the chat

- The kernel records the parsed question round when it is asked as ask and
  answer events in the event log ([014](014-logging-and-weekly-review.md) §1;
  [103](103-memory-map.md) §3 B1: the log is written by the kernel and the
  model cannot omit or edit it); the open and closed state is the derived
  question projection ([103](103-memory-map.md) §3 D4). STATUS shows a
  projection of that record under "Open questions"; `QNA.md` is the answer-log
  projection ([019](019-cross-session-memory.md) §6); the chat copy is a view,
  not the record.
- The open-question list is injected **first** at session start (the planned
  019 amendment, below), so `1a` sent after `/clear` resolves to the same
  question it did before.
- **Numbers are assigned once and never reused.** A new question gets the next
  integer after the highest ever used in this project's question record; it
  keeps that number until it is closed. No round ever renumbers, and two
  questions can never share a number.
- An answered question moves out of the open list into an append-only answer
  log: the question verbatim, the answer verbatim, and what was applied. A
  changed answer is a new entry that supersedes the old one; old entries are
  never edited.
- The open list is capped at ten items in the injected view; beyond ten, the
  overflow is kept in STATUS.md with the same numbers and shown in the next
  round as capacity frees — never silently omitted. A round end that leaves
  more open than that is consolidated before further work.
- **Ownership split with 019:** 088 defines the question shape, the reply
  grammar and the parser; 019 §4–§6 defines storage and injection order
  (curated memory, open questions first, the answer-log format). If the two
  ever differ, 088 owns the interface and 019 owns the layout.

### 4. Enforcement: the kernel reads the answer

- A reply parser maps the user's message to the open list by number and letter.
  Unmatched input produces the open list and no action
  ([013](013-permissions-and-approvals.md) §8: unknown is not allowed).
- The kernel's question record is authoritative. At the end of a round the
  kernel diffs STATUS against it: a question removed from the open list without
  a matching answer is refused, not silently absent; a question closed without
  a user message that matched it is refused.
- At the end of a round the kernel checks that every question is either
  answered or still listed open. A silent default is a failure, not a
  convenience.
- A Stop-time check is a backstop only: if the previous round had open
  questions, it verifies that each one is answered or still listed open, and
  that STATUS reflects both. It does not require the last user message to be an
  answer — a new request while questions are open is legitimate. The backstop
  is a heuristic and does not replace the parser; a heuristic that misses is
  reported, not trusted.

### 5. Failure behaviour

- Unmatched reply: print the open list; take no answer from it; the message is
  handled as a normal request through the usual gates.
- Duplicate numbering: impossible by assignment; a malformed record with a
  duplicate number is reported as state corruption and rebuilt from the kernel
  log, never "fixed" by renumbering a pending question.
- Answer to a question that is already closed: reported as stale, with the
  current open list shown.
- Free text bound to a question: recorded verbatim and restated as the derived
  decision; no contradiction judgment is applied.
- `ok` with no open questions: acknowledged; no consent is inferred.
- Session cleared with open questions: they are injected first on resume;
  nothing is lost and nothing is re-asked.
- A question the user cannot answer (a fact the agent can check): the question
  is withdrawn and the check is run
  ([039](039-clarification-protocol.md) §2).

### 6. Measurement

- Metrics per period: questions per task, rounds per task, refused
  non-conforming rounds, unmatched replies, re-asks of a question already
  answered (target zero), open questions left at session end, answers that
  changed scope, and guessed answers (target zero)
  ([014](014-logging-and-weekly-review.md) §4).
- Targets: at most three questions per round; zero guessed answers; zero
  repeated questions while the answer log holds the answer; an empty open list
  whenever work is not blocked on the user.
- A rise in unmatched replies is a shape problem (ambiguous numbering or
  options), not user error; the round is rewritten.

### 7. Boundary

- v1: the question shape and its round check, the reply grammar, the kernel
  reply parser and authoritative question record, the STATUS projection with
  stable numbering, fail-closed behaviour on unmatched input, the Stop-time
  backstop, and the metrics. The storage layout and injection order are the
  planned 019 amendment's, not this document's.
- No natural-language intent classification: free text is accepted only when
  explicitly bound and is recorded, not parsed into options. No voice surface;
  the question grammar stays text and is rendered by every surface (web UI,
  TUI, CLI, STATUS); the parser is unchanged. No multi-user questions: one open
  list per project.

## Rationale

- A question is a transfer of control. [057](057-decision-authority.md) keeps
  some decisions with the user; if the question is unreadable or the answer is
  guessed, the control leaks while the form is preserved.
- A fixed grammar makes answers cheap (`1a 2b`, `ok`) and unambiguous, and it
  gives the kernel something it can check instead of an interpretation. Binding
  free text explicitly is the same rule: what cannot be bound is not an answer.
- Writing questions to STATUS at ask time is the only version that survives
  `/clear` and a new session, which is exactly when a decision point is most
  likely to be lost ([019](019-cross-session-memory.md) §5).
- Stable, never-reused numbers are what make an old answer still mean the same
  question after a partial round; renumbering would silently change the target
  of a pending reply.
- "Never guess" is the difference between asking and pretending to ask: an
  unmatched reply that is interpreted spends the control point without the user
  noticing, and the user cannot tell it happened.
- The kernel parser plus the Stop backstop is deliberately asymmetric: the
  check that decides is deterministic, and the heuristic only reports what it
  could not confirm.
