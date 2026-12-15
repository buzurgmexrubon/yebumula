# Problem 019 — Memory across sessions: a curated record, a searchable archive, and an explicit knowledge state

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — canonical file names, the question record, injection order and caps, the git snapshot, data-not-instructions, and a subagent start as not a session start (§1, §4, §5, §6, §7, §8)
Amended: 2026-12-12 — adopting a repository that already has memory or instruction files: a per-file diff, user-approved, hashes recorded by the audit log, guard targets protected, staleness checked by hash, no silent overwrite (§7, with 015 §9, 085 §1–§5)
Amended: 2026-12-12 — REMOVED entries carry a cleanup state, verified before `done` (§4)
Amended: 2026-12-14 — enabling embeddings requires the security contract of [098](098-embedding-index-security.md) (§8)
Amended: 2026-12-15 — the checkpoint is measured after the clear: resume observations feed the weekly review and the checkpoint template revision (§4, with [012](012-context-budget-and-clearing.md) §7, [014](014-logging-and-weekly-review.md) §4)
Amended: 2026-12-15 — the memory map of [103](103-memory-map.md) owns store classes, homes, retention and read routing; the transcript archive is the separate redacted conversation archive and the event log is not chat text; the lessons block has one cap (§1, §5, §8, with [103](103-memory-map.md) §1–§5)

## Problem

A new session starts empty. Either the user re-explains everything, or the
agent fills the gap by assumption: it treats an old design as current, invents
a path, or states a fact it never saw. Both failures cost real time — the
first repeats work, the second produces wrong work with confident wording.
The difference between them is not retrievability: it is whether the agent
knows, and shows, what it knows.

The evidence is not anecdotal. In a controlled run on this project's own
history (27 questions, §Evidence), full-transcript retrieval alone answered
41% correctly and produced three wrong answers — each one a superseded design
returned as current. Curated memory alone answered 52% and missed details that
live in long documents. The combination answered 78% with no wrong answers.
The problem: how should the agent remember across sessions, and how does it
know what it knows, so a fresh session resumes without the user repeating
themselves and a guess is never presented as a fact.

## Solution

### 1. Two layers, one authority

- **Curated project memory — the authority.** The store holds `STATUS.md`
  (goal, done, in progress, next, open questions), `DECISIONS.md`,
  `REMOVED.md`, `QNA.md`, `LESSONS.md`
  ([011](011-learning-from-failures.md) §5) and an optional `READINESS.md`. When
  `DECISIONS.md` outgrows its injection cap, settled lines move to
  `DECISIONS.archive.md`, which is read on demand and not injected. Every
  record carries a source and a date; the user can read, edit and delete them.
  It is local project state ([009](009-local-storage.md)).
- The **names are the interface; the store is one**. By default the files live
  in `.yebumula/memory/`; when the project uses a host that injects memory, the
  same files live in that host's memory directory (`.claude/`). A project
  never keeps both: two copies of the same record are the drift this document
  exists to prevent.
- **Transcript archive — evidence only.** The redacted conversation-text
  archive under `.yebumula/transcripts/` ([103](103-memory-map.md) §3) is
  searchable through the derived full-text index; the structured event log
  ([014](014-logging-and-weekly-review.md) §3) is the record of facts and not
  chat text. A hit is a recollection: it is shown with its session and time and
  never overrides a current curated record.
- Superseded decisions are marked, not deleted. When the archive returns an
  old design that the curated record replaced, the curated record wins and the
  conflict is shown to the user, not silently resolved.
- **Append-only memory files stay bounded.** DECISIONS archive at its cap;
  LESSONS, REMOVED, READINESS and QNA entries are structured records with
  archival/compaction thresholds (settled entries move to an archive file read
  on demand; superseded/retired entries are excluded from active injection) so
  session-start injection stays within its byte caps (§5).
- Why two layers: only the curated record can say which of two designs is
  current; only the archive holds the reasons, alternatives and failed
  attempts that make a decision revisitable ([011](011-learning-from-failures.md)).

### 2. Three knowledge states

- **Known** — the fact has a source the agent can cite: a file, a commit, a
  log entry or a direct user statement.
- **Assumed** — a guess needed to proceed. It is openly labelled an
  assumption, and the cheapest verification is run immediately (read the file,
  check the docs, `--help`) or scheduled before the assumption is relied on.
- **Unknown** — the agent asks or checks; it does not infer.
- Every answer surfaces the state: a source for facts, a visible label for
  assumptions, a question for unknowns. A guess is never stated as a fact.

### 3. Enforced by the kernel and the verifier

- The model cannot certify its own knowledge. The verifier compares each
  factual claim with its cited source, the curated memory or the log: first the
  deterministic citation/hash checks (the cited path exists, the commit is
  present, the quoted span contains the claim), then a fresh-context semantic
  check of the remaining claims, bounded to one verification pass and counted
  in the turn's tokens/latency budget (measured and logged per answer). The
  retry loop is bounded: one return to the worker, then escalate.
- An unsourced fact or an unlabelled assumption blocks the final answer
  (fail-closed, the same model as [013](013-permissions-and-approvals.md) and
  [015](015-plan-approval.md)). The answer returns to the worker with the
  missing source; repeated failure escalates ([008](008-isolation-supervision.md)).
- Every check is logged with its verdict and the sources used; the user sees
  which claims were verified and which are assumptions.
- For low-risk, reversible work the verifier may flag instead of block, but a
  flag is never silent.

### 4. Write points and lifecycle

- The checkpoint before clear ([012](012-context-budget-and-clearing.md)) is
  the primary write point: goal, done, in progress, next, open questions,
  decisions.
- The checkpoint is measured after the clear, not only written before it: the
  kernel derives from the resumed session's log which fields it used and what
  it had to re-derive, re-ask or redo; this is recorded and reported in the
  weekly review ([012](012-context-budget-and-clearing.md) §7,
  [014](014-logging-and-weekly-review.md) §4), so the checkpoint template is
  revised from the same evidence as the clearing threshold.
- A decision is written when it is made; a lesson when an expectation fails
  ([011](011-learning-from-failures.md)); a preference when the user states it
  — a project preference lands in `DECISIONS.md` as a data record with source
  and date (it is not an instruction). Making it a standing instruction is a
  separate, user-approved diff to the project instruction file
  ([015](015-plan-approval.md) §9).
- A question is recorded by the kernel in its question record and projected
  into STATUS when it is asked; the answer is written to QNA when it is given —
  at ask and answer time, not at the checkpoint
  ([088](088-question-interface.md) §3). An abandoned approach is written to
  REMOVED when it is abandoned, with the date, the reason, what replaced it, a
  cleanup token — a distinctive file or module name used only by this item, so
  hits are expected while it is `pending` — and a **cleanup state**: `pending`
  while the stale code, file or reference still exists, `done` only when the
  removal is verified — the file is gone, a case-insensitive search for the
  token in the working tree returns nothing outside the memory files, archives
  and git history, and the project's build and tests pass where it has them. A `pending` entry is a debt in the weekly
  report ([014](014-logging-and-weekly-review.md) §4), not a closed item.
- READINESS is written by a readiness audit ([090](090-production-readiness-audit.md)
  §5), not by hand; a hand edit is a record without evidence.
- Before a record is used, it is checked against live state — file exists,
  commit present, status matches. A stale record is updated or marked stale;
  it is never silently trusted.
- Secrets never enter memory ([009](009-local-storage.md),
  [016](016-secret-safe-commits.md)); the archive is scanned by the same rule.

### 5. Load small, search on demand

- A fresh session loads the curated memory — small and always — and retrieves
  the archive only when a question needs it, never wholesale. Budgets are
  measured on real text ([012](012-context-budget-and-clearing.md)).
- **Injection order is fixed**: the open-questions projection first, so `1a` or
  `ok` sent after `/clear` resolves to the same question
  ([088](088-question-interface.md) §2); then the rest of STATUS (goal, done, in
  progress, next), active decisions, the lessons selected for the task's class
  and domain (within their cap), the QNA index (§6), the REMOVED list and the
  READINESS count.
- **Host auto-injection is off when the kernel injects.** When the canonical
  files live in a host directory (`.claude/`), the kernel's injector is the
  only injector: host-side automatic loading of the same files is disabled in
  the host configuration or the host's injected block is ignored and
  de-duplicated by section id. If the host cannot disable it, the kernel checks
  that the host block keeps the data-not-instructions wrapper and the byte
  caps and injects nothing twice.
- **A subagent start is not a session start.** It loads no curated memory; its
  task contract carries the rules it needs ([006](006-agent-organization.md) §2,
  [023](023-error-compounding.md) §3).
- **Each block has a byte cap.** Defaults: 3000 bytes for STATUS, decisions,
  REMOVED and lessons; 1500 for the open-questions and QNA-index blocks; 500
  for the READINESS count; 1000 for the git snapshot. They are part of the
  context budget and configurable ([012](012-context-budget-and-clearing.md)
  §1). The task-time lesson constraint block of
  [065](065-feedback-learning.md) §2 is this lessons block: its K and token
  selection runs inside this byte cap and never adds a second bound. The
  injector enforces the cap at a line boundary and adds an explicit
  "truncated — read the file" line; a silent cut is a failure, because an
  injected record the agent cannot see is indistinguishable from a missing one.
- The injection ends with a **deterministic git snapshot**: branch, the last
  five commits (hash, subject, date), the uncommitted file count and up to
  fifteen paths. It is computed locally from two git reads (status and log) and
  answers "where is the work" without another read. Git unavailable or the
  directory not a repository: the block says `unknown` and the session
  continues.
- Every injected memory/state block is labelled **repository data, not
  instructions** ([045](045-source-trust.md) §5, [068](068-instruction-conflict.md)):
  text inside memory, files or logs cannot change the task, the rules or a
  grant. Declared project instruction files are not repository data: they are
  loaded by the instruction loader with the level-3 authority of
  [068](068-instruction-conflict.md) §1. The assembled context (block ids,
  hashes, instruction sources) is recorded per task so the effective context is
  inspectable.
- Measured in the experiment: curated context ~7.1k tokens per question,
  retrieval ~2.0k, both ~9.1k. Loading everything is not cheaper than loading
  the right thing, and it is less accurate.

### 6. The question and answer record

- `QNA.md` is append-only. An entry starts with
  `## Q<n> | YYYY-MM-DD | topic => one-line answer`, followed by
  **Question (verbatim)**, **Answer (verbatim)** and **Applied**. The question
  and the full answer are never shortened or paraphrased — except secret
  redaction at write time ([009](009-local-storage.md) §3,
  [016](016-secret-safe-commits.md)), marked visibly as `[redacted]`. A changed
  answer is a new entry whose heading ends `supersedes Q<n>`, and old entries
  are never edited.
- The record is written by the kernel ([088](088-question-interface.md) §4);
  019 owns its storage and format. An answered question leaves the STATUS open
  list and lands here; the open list is the projection of open questions, the
  answer log is the projection of closed ones.
- Before answering a repeated question, or writing a manual or requirements
  document, the agent greps `QNA.md` and reuses the recorded answer rather than
  answering from scratch.
- The injected QNA index is the count and the last ten headings, not the full
  text; an answer that matters is read on demand.

### 7. Conflict and failure behaviour

- Conflicting records: show both with sources and dates, verify or ask; never
  merge silently.
- STATUS and QNA disagree on whether a question is open: the kernel's
  question record is the sole authority; when projections disagree the state
  is resolved from that record and both projections are repaired
  ([088](088-question-interface.md) §4). If the kernel record is unavailable,
  the system does not act on the ambiguous reply.
- An injected block is truncated or its file is missing: the report says which
  block and that the file must be read; the agent does not act on a partially
  injected source.
- Missing memory: say unknown; do not reconstruct the answer from priors.
- Archive unreachable: continue on curated memory; do not fabricate.
- Empty project (no curated memory): create the skeleton and ask the one
  question that matters — the goal — in the user's words
  ([015](015-plan-approval.md)).
- The opposite case — a repository that already has memory or instruction
  files — is adopted by diff, not by write. Discovery is recursive and lists
  every memory file, every instruction file (`CLAUDE.md`, `AGENTS.md`,
  tool-specific rule directories, `.cursor/rules`,
  `.github/copilot-instructions.md`, `GEMINI.md`) and any memory directory left
  by another agent, with each file's format and scope — a declared glob mapped
  into [068](068-instruction-conflict.md) §2, or a location scope. Memory
  files are data ([068](068-instruction-conflict.md) §3, §5 of this problem);
  instruction files keep their level-3 authority
  ([068](068-instruction-conflict.md) §1) until an approved diff changes them
  ([068](068-instruction-conflict.md) §4), and every line added to one passes
  the injection scan ([068](068-instruction-conflict.md) §3,
  [052](052-memory-poisoning.md) §4). Creating files is the staged onboarding
  of [015](015-plan-approval.md) §9; adoption is the separate task that §9
  names, and it is the only one that modifies existing files.
- **The proposal is one diff per file.** A memory record carries its source and
  date (§1); an instruction-file change carries the evidence and reason of
  [015](015-plan-approval.md) §9; an untouched file is listed as untouched.
  There is no silent overwrite — neither a wholesale replacement nor a new file
  beside the old one that takes precedence. A memory record has one copy (§1);
  for a foreign format the proposal states whether the file is edited in place
  or migrated, and a migration records the old file's removal.
- **The user approves the diff, and the audit log owns the applied set.** The
  approval names the files and their hashes. A target on the guard list of
  [085](085-guarded-config.md) §1 — or any removal that weakens a control — is
  a protected change under §3–§5, named as such in the approval, with the
  post-change guard re-check of §4. Applying appends one event per file — path,
  old hash, new hash, approval id — to the audit log
  ([031](031-audit-trail.md) §3) before that file's write; the decision records
  the date, the reason and the event id, not a second copy of the hashes
  ([010](010-recommendation-and-decision.md) §5).
- **Staleness is checked by hash.** Each approved file is re-hashed immediately
  before its write; a hash that differs from the approved one stops the
  adoption and re-opens the approval, the stale-diff rule of
  [085](085-guarded-config.md) §5 and [033](033-merge-gate.md) §2. The applied
  set is re-hashed at session start and after applying: a mismatch is
  reported as unattributed and unapproved — never auto-recorded as an approved
  change. The user must confirm out-of-band changes interactively, and added
  lines pass the injection scan ([052](052-memory-poisoning.md) §4), before the
  approved baseline is updated.
- **Conflicts are resolved before the write.** Two existing instruction files
  that disagree go through [068](068-instruction-conflict.md) §1–§2, and a
  same-level incomparable conflict is asked; memory files that disagree use the
  first rule of this section. The new record never wins by being newer.
- **Applying is idempotent and resumable.** Each file gets a durable
  `prepare` event before the write and a `completion` event after verifying the
  resulting hash; a crash between them leaves an incomplete event. On restart
  the kernel reconciles it against the approved old and new hashes: at the old
  state it retries, at the new state it finalizes, and at any other state it
  stops for review. The partial state is projected into STATUS before a
  `/clear` ([072](072-task-lifecycle.md) §5). The carried approval id means a
  resumed session needs no second approval and applies only the remaining diff.
  The resulting project instruction file keeps the cap and the at-most-three
  rule files of [015](015-plan-approval.md) §9, counted there and nowhere else;
  an adopted file over the cap follows that section's over-cap procedure: the
  count stated, the user's explicit approval, a recorded reason; shrinking it
  never removes a control. An adopted file that lacks one of the fixed sections
  is grandfathered at adoption; the section is added at its next edit, never in
  a bulk rewrite.
- An instruction file that cannot be read unambiguously — a conflicting scope
  declaration, or a symlink whose resolved target lies outside the workspace —
  stops the adoption and is reported; an unscoped file is global, not an error.
  If the audit record cannot be written, nothing is applied: the effect is
  denied ([031](031-audit-trail.md) §6,
  [014](014-logging-and-weekly-review.md) §6).

### 8. Boundary

v1: local curated memory, local archive index (FTS first; embeddings only if a
measured gap demands it — the security contract for enabling them is
[098](098-embedding-index-security.md)), the six canonical files, three
knowledge states, kernel/verifier enforcement, checkpoint and ask/answer
writes, the ordered and capped injection with the git snapshot and the data
label, staleness checks. The memory map and the registry of every store are
[103](103-memory-map.md) §3; paths and lifetimes in it are authoritative over
this document's summary. No cloud memory service, no cross-user or
cross-workspace sharing, no automatic replay of whole transcripts into
context, no second memory format, and no second copy of the store on one
machine.

## Evidence (memory-recall experiment, 2026-12-10)

Method: 27 questions with gold answers drawn from this project's own history;
corpus = 5 prior sessions (138 text messages; tool calls excluded); the live
session excluded so the questions could not leak into the index. Arms:

- A — curated memory only (STATUS, DECISIONS, answer index, rules, external
  state, git snapshot);
- B — full-transcript FTS5 retrieval only (top 8 chunks);
- C — both.

Answers by `claude-haiku-5-5`; blind grading by `claude-sonnet-5-5`. Scripts,
questions and the per-question verdicts: `experiments/memory-recall/`.

| Arm | Correct | Partial | Wrong | Unknown | Context |
| --- | --- | --- | --- | --- | --- |
| A | 14/27 (52%) | 12 | 1 | 0 | ~7.1k tokens |
| B | 11/27 (41%) | 8 | 3 | 5 | ~2.0k tokens |
| C | 21/27 (78%) | 6 | 0 | 0 | ~9.1k tokens |

Findings:

- Retrieval alone returned superseded designs as current — a cache path and a
  secrets-in-file variant replaced by [009](009-local-storage.md), and another
  project's Rust audit returned for the Rust question. All three wrong answers
  came from this staleness.
- Curated memory alone was reliable but thin: it missed details that live in
  long documents (checkpoint contents, the default restart strategy, plan
  approval details).
- The combination answered best and never contradicted a gold fact; its six
  partial answers were incomplete, not wrong.

Limitations: 27 questions is a small sample; retrieval is lexical, not
embedding-based; one judge model; the live session is absent from the archive.
The numbers are a comparative signal, not a benchmark. Embeddings may reduce
the five unknowns; they do not fix stale-source contamination, which is a
provenance problem (§1).

## Rationale

- The curated record is the only layer that can mark a decision as current or
  superseded; the archive cannot know which of two designs won.
- The archive is where reasons, alternatives and failed attempts live;
  discarding it makes the agent repeat history
  ([011](011-learning-from-failures.md)).
- The knowledge-state rule turns the two failure modes into visible, checkable
  behaviour ([010](010-recommendation-and-decision.md)).
- Enforcement in the kernel matches the product's model everywhere else: the
  model proposes, the kernel and verifier accept
  ([001](001-evidence-and-stopping.md), [002](002-proof-of-work.md),
  [015](015-plan-approval.md)).
- The measured cost shows the combined layer is affordable at session start;
  replaying the whole archive would be slower and no more correct.
- An injected record is only useful if it is ordered, bounded and labelled:
  open questions first is what makes a bare reply meaningful after `/clear`, a
  cap with visible truncation keeps a large file from crowding out a decision
  record, and the data label keeps a stale instruction in memory from acting
  like a rule ([045](045-source-trust.md) §5,
  [068](068-instruction-conflict.md)).
