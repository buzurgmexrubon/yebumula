# Problem 012 — Context budget and when to start fresh

Status: accepted
Date: 2026-12-10
Amended: 2026-12-12 — a transcript token-sum nudge under the fraction trigger, default 150k, checkpoint instruction, info-level and never clearing (§3, §8)
Amended: 2026-12-15 — clear before fatigue: the clearing policy is measured from every clear and revised from weekly evidence as a scoped, approved, versioned change; safety ceilings fixed (§1, §3, §7, with [014](014-logging-and-weekly-review.md) §4–§5, [019](019-cross-session-memory.md) §4, [022](022-measuring-real-benefit.md) §4, [065](065-feedback-learning.md) §3–§4, [076](076-model-upgrades.md) §1, [085](085-guarded-config.md) §3)
Amended: 2026-12-15 — the checkpoint is the log's `checkpoint` event plus the curated memory files written at the same point; the event is authoritative on resume and there is no third checkpoint file (§2, with [072](072-task-lifecycle.md) §5, [103](103-memory-map.md) §6)

## Problem

A conversation window is finite, and its quality degrades before it is full: the
agent starts repeating itself, forgets constraints, re-reads the same files, and
every extra turn costs more. A human can press clear, but cannot watch the
budget; waiting for the model's limit is already too late. Clearing without a
checkpoint loses decisions that were never written down. When should context be
reset, what must be saved first, and who owns the budget?

## Solution

### 1. Context is a budget, not a buffer

- Each model has its own window; the budget is relative to that window, never an
  absolute token number.
- Output space is reserved: the checkpoint starts at ~60% of the window and the
  hard stop is ~70%, configurable per model.
- The starting thresholds are provisional defaults: the trigger fractions are
  revised only from measured clearing evidence (§7), while the hard-stop and
  emergency ceilings are changed only by an explicit user policy decision (§7).
- Usage is measured from real token counts, not from turn count or elapsed time.
- **Emergency checkpoint reserve.** A single tool result or checkpoint write can
  jump the context past 70%. At 70% normal task turns stop, but one bounded
  checkpoint-only turn (writing the memory files; no task tools) is allowed up
  to 85% (configurable); past 85% the kernel writes the deterministic
  checkpoint from existing structured state without a model call. Oversized
  tool results are truncated before being appended to the transcript, with a
  pointer to the artifact holding the full output.

### 2. Checkpoint, then clear

- A clear is safe only after the durable state is written: goal, done, in
  progress, next step, open questions with options, decisions.
- The checkpoint lives in the project memory — `STATUS.md`, `DECISIONS.md`,
  `QNA.md` — not in the chat; the next session resumes from it. The structured
  resume record is the log's `checkpoint` event written at the same point; it
  is authoritative on resume and the memory files are the curated record of
  the same checkpoint ([072](072-task-lifecycle.md) §5,
  [103](103-memory-map.md) §6).
- Clearing without a checkpoint is forbidden by policy, not merely discouraged.

### 3. Triggers

1. The fraction of the window (primary).
2. A task or milestone boundary — the cheapest and safest point.
3. Quality signals: repeated questions, a forgotten constraint, the same file or
   error revisited, a decision re-litigated. In v1 the kernel detects the
   deterministic ones (the same file read or the same error repeated N times,
   identical tool calls); a human may report the rest in interactive sessions.
   General semantic quality detection is not in v1 (§8).

On top of these, one measured guard for interactive sessions:

- **The nudge is capped by the fraction trigger, never over it.** The fraction
  of the window (§1) stays the authoritative budget and the primary trigger.
  In an interactive session, where no worker kernel is measuring the budget,
  the session also measures its own transcript and notifies at
  `min(150,000, 60% of the window)` — the configured threshold, default
  150,000, capped at the §1 checkpoint fraction so it can never fire after the
  fraction trigger. On a large window it warns early; where the cap binds, the
  two coincide and only the stronger warning is shown. The threshold is
  configurable per model or project, and changing it never relaxes §1.
- **The measurement counts each token once.** The transcript's current size is
  the latest provider-reported prompt size plus what was appended since — the
  last output and any tool results — and the system prompt and tool definitions
  are included because the provider's prompt count already contains them. When
  only text is available, the missing parts are estimated from it, the estimate
  is labelled, and the displayed number says so ("~154k of a 1M window"). The
  fraction budget keeps §1's real counts; the estimate is never the input to
  it, so the two measurements cannot disagree.
- **The nudge instructs a checkpoint and never clears.** Crossing the threshold
  emits one info-level line ([032](032-severity-ui.md) §1–§2: the `INFO`
  marker, no acknowledgement) — the count, the effective threshold, and the
  instruction to write the checkpoint of §2 now, into the project memory, then
  clear at the next task boundary (§4, [072](072-task-lifecycle.md) §5). The
  clear stays the user's command (§5): the nudge does not clear, does not block
  a turn and does not start a compaction. It is a notification, not a forced
  transition: the kernel's forced checkpoint and restart remain the worker
  behaviour.
- **It re-arms on growth, not on a checkpoint.** One nudge per crossing; a
  further one only after the count grows by another `0.5 × effective`
  threshold (so 75,000 when the effective threshold is 150,000), whether or not
  a checkpoint was written — an ignored nudge is not a reason to stay silent
  while the context keeps growing. Re-arming applies only while usage stays
  below the §1 fraction triggers (60% / 70%); at or above them the primary
  fraction triggers own the decision. When the fraction trigger fires in the
  same turn, the stronger warning is emitted and recorded once in the event log
  ([014](014-logging-and-weekly-review.md) §3), so the dedupe has a durable
  record.
- **Interactive session enforcement.** In an interactive session the session
  hook computes the §1 fraction from provider usage or the transcript token
  sum; at 60% it emits the checkpoint instruction, and at 70% it emits the
  hard-stop warning and blocks further task turns until the checkpoint is
  written and the user clears (or explicitly raises the configured limit). The
  clear stays the user's command (§5).
- **A missing measurement is visible.** If neither provider usage nor the
  transcript can be read, the size is shown as unknown in one info-level line,
  once per task and without the checkpoint instruction — there is nothing to
  compare — and the skipped measurement is recorded in the event log, so
  silence never looks like a small context. Each emitted nudge is an info-level
  event (count, effective threshold, window) in the same log — not a failure
  and not a second log.

### 4. A fresh context per task, not one long thread

- A new task starts with a fresh context and only the memory files it needs.
- Work larger than one budget is split into tasks ([004](004-small-steps.md)) and
  run by workers that each get a fresh, narrow context
  ([008](008-isolation-supervision.md)).

### 5. Who clears

- The model cannot clear its own session; in a CLI the clear is a user command
  and a hook can only warn or block.
- The kernel owns the budget: it measures usage, forces the checkpoint, and
  restarts the worker with a fresh context. The human gate remains only where an
  irreversible action needs approval ([010](010-recommendation-and-decision.md)).
- A long single task continues by compaction with an explicit written summary, or
  by handing the next slice to a fresh worker — never by silently letting the
  window fill.

### 6. What must not enter the checkpoint

- Secrets, tokens and credentials: redacted before writing
  ([009](009-local-storage.md) §3). Redaction is enforced deterministically by
  the file-write tool/kernel hook on the bytes written — never left to the
  model's prompt instructions.
- Raw transcripts and large tool output: reference the artifact, do not copy it.

### 7. Clear before fatigue: the policy learns from evidence

- **Rest before fatigue, not after it.** The budget exists to keep the context
  below the point where quality degrades, not to consume the window. A quality
  signal that fires (§3 trigger 3) is evidence the clear came too late for that
  project, model or task class: it is logged at the context size where it first
  appeared and is a measured miss of the proactive trigger, not only a reason
  to clear now.
- **Every clear is measured.** The kernel records each clear (and the
  checkpoint before it) in the event log ([014](014-logging-and-weekly-review.md)
  §2); no second store. The record carries the trigger kind (task boundary,
  fraction, quality signal, emergency reserve, or a user-commanded clear after
  a nudge, with that provenance), the context used at the trigger (tokens and
  fraction of the window), the effective threshold, the model id and version,
  the project and the task class; the nudge events are already recorded (§3).
  After the clear the kernel derives and records the resume observations from
  the next session's event log — which checkpoint fields were loaded and used,
  what had to be re-read, re-asked or redone, and any work lost before the
  clear; a model-reported summary is not evidence. These are the two costs the
  policy weighs — tokens spent after the first quality signal (clearing too
  late) and re-establishment work after the clear (clearing too early).
- **The weekly review computes clearing quality.** A clearing section of the
  weekly report ([014](014-logging-and-weekly-review.md) §4) reports, against
  the project's own baseline ([022](022-measuring-real-benefit.md) §4) and
  over the retained history of the scope ([014](014-logging-and-weekly-review.md)
  §3): clears by trigger kind and context fraction; the first quality signal
  before the clear and the tokens spent after it; post-clear rework and
  lost-work incidents; checkpoint completeness; and unknown or missing
  measurements — split by project, model version and task class.
- **A revision is a proposal, approved and versioned — never silent tuning.**
  The weekly review may propose a change to a clearing parameter (proactive
  trigger fraction, nudge threshold, checkpoint field set) for one scope. The
  proposal states the scope, the field, the old and new value, the evidence
  window and its sample, the expected effect and a re-verification date; below
  a configured minimum exposure (default 10 clears in the scope) it is not
  proposed. It is approved at the single weekly decision point
  ([014](014-logging-and-weekly-review.md) §5) — approve, revise or reject —
  with the same human gate as a proposed lesson; where a lesson is the reason
  for the change, the lesson path ([065](065-feedback-learning.md) §4) links
  the lesson to the config version. Only after approval does the kernel write
  the new versioned config value and record the approval; the previous value
  stays in the version history. Restoring an earlier value is proposed and
  approved the same way — there is no automatic revert. The clearing policy is
  kernel-owned configuration: no role may write it; the kernel writes a new
  version only after the recorded user approval, and the change shows its
  before/after like any guard edit ([085](085-guarded-config.md) §3).
- **What evidence may change, and what it may never change.** Evidence may
  move the proactive trigger, the nudge threshold, the checkpoint field set and
  a scoped override. It never relaxes the invariants: checkpoint before clear
  is mandatory (§2); output space stays reserved, and the hard-stop and
  emergency ceilings (§1, defaults 70% and 85%) are not raised by a measured
  default — raising a ceiling is a separate explicit user decision recorded as
  a policy change, and no learned value may clear later than the hard stop.
  Lowering a trigger (clearing earlier) goes through the same weekly decision
  point as any other policy change.
- **Scopes cascade; evidence stays where it was measured.** The scope levels,
  narrowest first, are: a task class within a project and model version → the
  project → the model version → the global default. A proposal names one
  level; a scope without enough data inherits its parent (a task-class value
  falls back to the project at that model version; a project's to the model
  version; a model version's to the global default), so a new project, task
  class or model version starts from the inherited default rather than an
  unmeasured old value ([076](076-model-upgrades.md) §1). A value proposed for
  a level wider than a single project requires evidence from more than one
  project and the quarantine/verification path of
  [065](065-feedback-learning.md) §4. Past its re-verification date a learned
  value stops applying and the scope falls back to its parent value until it
  is re-verified; the date is checked at session start, task planning and the
  weekly review ([010](010-recommendation-and-decision.md) §5) — a learned
  value is a hypothesis, not a fact ([024](024-epistemic-status.md),
  [065](065-feedback-learning.md) §3).
- **No data, no change; a bad change is proposed for revert.** If clearing
  events or their measurement are missing, the report shows the gap and the
  current version stays in force. When the measured effect misses the
  expectation stated in the proposal — more lost work or rework — it is a
  regression: the weekly review proposes restoring the previous version
  through the same decision point, and a lost-work incident is recorded with
  its evidence like any failure ([014](014-logging-and-weekly-review.md) §2,
  §6, [011](011-learning-from-failures.md) §3).

### 8. Boundary

v1: token accounting, thresholds per model, the transcript token-sum nudge
(info-level, interactive sessions), a checkpoint on trigger, and a worker
restart. Deterministic quality signals (repeated reads/errors, identical tool
calls) are in; semantic quality-signal detection is not. Clearing events and
resume observations are measured and reported weekly, and revisions are
evidence-gated, user-approved, versioned config changes (§7) — no silent
auto-tuning, no online learning, no model-chosen threshold. No learned
summarizer; compaction is a written summary with the same fields as the
checkpoint.

## Rationale

- Quality falls before the limit and cost rises with every stale token; a
  threshold measured against the model's own window is the only stable rule,
  and the absolute early default is capped by that fraction so it cannot
  outlive the rule it supplements.
- Checkpoint-first makes the reset safe: the state is durable, so a fresh context
  costs nothing but re-reading.
- Kernel ownership makes the reset automatic without a human watching a meter,
  and keeps the human gate only for decisions that cannot be undone.
- Rest before fatigue is cheaper than recovery: a quality signal that fires is
  already a loss, so a measured clearing policy moves the trigger ahead of the
  observed onset instead of waiting for the window limit.
- A clearing policy that cannot measure its own mistakes stays a guess.
  Measuring both costs — late clears and premature clears — and turning weekly
  evidence into an approved, versioned, scoped change lets the defaults improve
  as each project and model accumulates history, while the safety ceilings stay
  fixed and nothing changes silently.
