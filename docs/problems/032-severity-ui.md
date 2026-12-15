# Problem 032 — Severity in the interface: one style for everything, and a gate for danger

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — web-first theme naming: the desktop app is the web UI (§2; [100](100-control-surface.md))
Amended: 2026-12-15 — non-interactive pre-authorization is the standing grant of 102; an unanswered danger gate parks (§6; [102](102-full-permission.md))

## Problem

When an ordinary status message, a warning and a destructive approval all look
the same, the user learns to skim all of them. The one message that mattered —
"this deletes the database", "this sends the secret", "this spends the monthly
budget" — scrolls past with the rest. The opposite failure is equally real: a
prompt on every step produces approval fatigue, and the user confirms without
reading. Both end in the same place: consent that is not informed and resources
spent on the wrong action.

yebumula has a permission model ([013](013-permissions-and-approvals.md)) and an
audit trail ([031](031-audit-trail.md)), but no presentation contract: nothing
says how severity is assigned, how it is shown, or how a dangerous confirmation
is made hard to dismiss reflexively. Colour is often the only signal, which
fails for colour-blind users and in plain terminals.

## Solution

### 1. Three levels, assigned by the kernel

- **info** — status and progress. No gate.
- **warning** — a notable risk the user should see: a deprecated dependency, a
  skipped test, an unexpected scope. One explicit acknowledgement.
- **danger / blocking** — irreversible or high-cost: delete, publish, spend
  above a ceiling, secret access combined with egress, production change,
  security-relevant config. The action cannot proceed without an explicit
  confirmation.

Severity is derived by the kernel from the effect class, reversibility, spend
ceiling, security and scope ([013](013-permissions-and-approvals.md) §1,
[020](020-cost-control.md), [031](031-audit-trail.md)). The model may request an
escalation but cannot downgrade a kernel-assigned level. User configuration may
raise a level; it cannot lower one below the kernel minimum.

### 2. Presentation: never colour alone

- Each level has a semantic token, not a raw colour: token `info`, `warning`,
  `danger`, mapped per theme (terminal/TUI, web UI).
- Every message carries at least three signals: colour, an icon or label, and a
  text marker (`INFO`, `WARNING`, `DANGER`). Colour-blind users and plain
  terminals still get the meaning.
- Danger is placed where it cannot be missed: the top of the output, a dedicated
  panel, or a modal in the web UI — not inline after a wall of logs.
- **Kernel facts and model prose are separated.** What will happen — action,
  target, reversibility, cost, effect class — is rendered by the kernel from
  the effect record, never from model text. Any model-supplied rationale,
  alternative or recommendation is shown in a separate, visibly labelled
  "model-supplied" block, never inside the trusted DANGER header.
- The text answers, in plain language: what will happen, why, the risk, the
  alternatives, the recommendation and what happens on confirm
  ([010](010-recommendation-and-decision.md) §2).
- Contrast and font size follow the platform's accessibility settings; no
  colour-only encoding, no flashing, no sound-only alert.

### 3. The confirmation gate

- **danger** opens a dedicated confirmation with a countdown: the confirm action
  is disabled for 5-10 seconds (configurable), shown as a visible timer. The
  user may read, scroll and type while it counts down; the confirm button stays
  disabled until the timer ends.
- The reason for the countdown is to prevent a reflexive "yes" on an
  irreversible action, not to trap the user. A full input lock is not used: it
  does not force reading (the user can look away), it breaks automation and
  keyboard flows, and it habituates the user to waiting rather than reading.
- **warning** needs one explicit acknowledgement (a key or click). It pauses
  the warned step — the risky operation does not run before the
  acknowledgement — while unrelated safe work and the session continue; if the
  task has no other step before the risky action, the task waits there.
- **info** needs nothing.
- **No buffered confirmation.** When the countdown expires, the terminal input
  buffer is flushed before the confirmation is read, and a GUI confirm button
  ignores queued key-repeat events, so keys typed during the countdown cannot
  satisfy the gate.
- The gate is text-based and works without a GUI; in a headless run the same
  confirmation is a typed code phrase, and a missing confirmation denies the
  action (fail closed).

### 4. Acknowledgment is evidence

- A danger acknowledgment is recorded in the audit log with actor, time,
  decision, correlation id, the level and the timer duration
  ([031](031-audit-trail.md)).
- A warning acknowledgment is recorded at lower detail; info is not gated.
- "The user approved it" is therefore a fact with a timestamp, not a
  recollection.

### 5. Anti-fatigue rules

- Danger is reserved for the categories in §1. If danger appears often, the
  source is fixed (smaller scope, clearer plan) or the threshold is reviewed —
  never "show more warnings".
- Repeated identical warnings are deduplicated and batched per task.
- A warning that the user has already acknowledged is not repeated only when
  the deduplication key is identical: task, target, warning identity and the
  material risk details. A change in any of them is a new warning, so the
  same-target rule never suppresses a materially different risk.
- Info messages are aggregated, not streamed one per line.

### 6. Failure behaviour

- If the interface cannot render the level or the countdown, danger falls back
  to a plain-text confirmation and cannot be auto-approved; a missing
  confirmation denies the action.
- An unrecognised severity is treated as danger, not info (fail closed).
- A non-interactive run cannot satisfy a danger gate without an explicit
  pre-authorisation in the plan grant
  ([013](013-permissions-and-approvals.md) §3) or an exact item in an approved
  plan manifest; absent that, it parks the task with a checkpoint and the
  pending question ([102](102-full-permission.md) §5), never auto-approves. A
  user-only danger item is never pre-approved as a class
  ([057](057-decision-authority.md) §4).

### 7. Boundary

v1: three levels, kernel assignment, semantic tokens with icon and text, the
countdown-disabled confirmation for danger, the text fallback, audited
acknowledgments and the anti-fatigue rules. No learned severity model, no
sound-only or animation-only alerts, and no full input lock.

## Rationale

- Attention is the scarce resource; if every message looks urgent, none is.
  Severity has to be scarce to mean anything.
- The kernel assigns severity because the model benefits from a lower level and
  untrusted input can argue for one
  ([013](013-permissions-and-approvals.md) §1).
- A countdown on the confirm action keeps the dangerous dialog in front of the
  user long enough to read, without blocking unrelated work or training the user
  to wait out a timer.
- Three signals (colour, icon, text) are the minimum for accessibility; colour
  alone is not a severity channel.
- Recording the acknowledgment turns consent into auditable evidence, which is
  what makes the gate worth having.
