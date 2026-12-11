# Problem 079 — The browser agent: untrusted pages with an authenticated hand

Status: accepted
Date: 2026-12-11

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

- Read and navigation are free within the allowlist.
- Effectful actions — click, type, submit, upload, download, purchase, send,
  post, delete — are classified by effect class
  ([058](058-destructive-shortcuts.md) §1) before the action, not after.
- Irreversible or external actions need a plan grant or effect approval
  ([057](057-decision-authority.md) §4, [058](058-destructive-shortcuts.md) §1);
  filling a form with a secret goes through the broker, not the page context.
- A confirmation dialog is not permission: a script can draw one. Only the
  kernel's gate grants an effect ([036](036-agent-as-attack-surface.md) §5).

### 5. Failure behaviour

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

### 6. Measurement and boundary

- Metrics: injection attempts detected, hidden-content flags, origin denials,
  action approvals and denials, egress attempts blocked, time-to-stop, and
  corrections after a browser task ([014](014-logging-and-weekly-review.md) §4,
  [031](031-audit-trail.md)).
- v1: browser only, ephemeral profile, origin allowlist, content-as-data with
  hidden-text flags, action classification, credential broker and egress control.
  No OS-level computer-use, no CAPTCHA solving, no anti-bot evasion and no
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
