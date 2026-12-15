# Problem 017 — One language contract: the user's language for the conversation, English for the artifacts

Status: accepted
Date: 2026-12-10
Amended: 2026-12-15 — the web UI is localised from versioned string catalogues; artifacts stay English (§8; [101](101-interface-quality.md))

## Problem

The user writes in Uzbek, while the repositories the agent works in are written
in English — code, identifiers, docs and commit messages. Without an explicit
rule, every session re-infers the language from the first message: the
conversation drifts to English mid-task, the same technical term is translated
differently each time, and artifacts come out mixed-language and harder to
search and review. The cost is not language detection: the model does not run a
separate detection pass, and the prompt's tokens are paid once either way. The
cost is quality and rework — a goal restated in a language other than the
user's can lose nuance ([015](015-plan-approval.md)), terminology drifts across
sessions and roles ([006](006-agent-organization.md)), and every new session
spends attention re-deciding instead of working. Different projects also have
different conventions — some English-only, some with user-facing Uzbek text —
so one global default is wrong for at least one of them. The problem: how to
make language a stated, stable property of each workspace, so the user's intent
is understood in their own words and the durable artifacts stay consistent —
without a detection step, per-message language instructions, or silent
translation.

## Solution

### 1. A language contract per workspace

- Each workspace stores three fields: conversation language (default: the
  language of the user's first message), artifact language (default: English
  for code, docs, commit messages and log field names), and terminology source
  (the glossary; §4).
- **Shared and personal fields are separate.** Artifact language and glossary
  live in the committed workspace configuration; conversation language is a
  personal setting in the user-scoped local override
  ([009](009-local-storage.md) §2), so two teammates with different languages
  sharing a repository do not overwrite each other's conversation contract.
- The contract is confirmed once, stored in the workspace configuration
  ([007](007-workspace-hierarchy.md)) and reused by every task, role and session
  in that workspace. The stored contract is not re-inferred per message and
  not retyped into each prompt.
- A workspace may override the defaults (for example an Uzbek-only
  documentation project); the override is explicit and visible in the workspace
  settings, not hidden in one session.

### 2. Understand in the user's words, restate in both

- The goal contract ([015](015-plan-approval.md)) and acceptance criteria
  ([001](001-evidence-and-stopping.md)) are captured in the user's own words; an
  English restatement is added next to them as a separate structured field when
  precision matters, never instead of them. This bilingual goal record is a
  stored task field, not conversation output: the English restatement is shown
  on the plan card, and it is never a second prose wall in a report (§7).
- The agent does not silently translate the user's words. If it paraphrases or
  translates, the original stays visible.
- When the two disagree, the user's words win; the English restatement is
  corrected, not the intent.

### 3. Artifacts are English, reports are the user's language

- Code, identifiers, comments, API names, configuration keys, commit messages,
  log event fields ([014](014-logging-and-weekly-review.md)) and files under
  `docs/` are English, regardless of the conversation language, because the
  repository is shared with tools, diffs and future contributors.
- **What "mixed" means.** The single-language rule applies to prose authored by
  the agent: commit messages, doc prose, comments. It exempts string literals,
  i18n/localization resource files, test fixtures and quoted user text — a
  project with Uzbek user-facing strings is not a defect, and the agent must
  not "correct" required content.
- User-facing output — the plan card, progress reports, explanations, questions
  — is in the user's language. Errors and blockers are reported in the user's
  language with the English technical detail attached.
- A mixed agent-authored artifact is a defect: a commit message or a doc
  written in two languages is corrected before it is committed.

### 4. A glossary instead of repeated translation

- Each workspace keeps a small glossary of canonical English terms and their
  agreed user-language equivalents (a domain term, a product name, an error
  category).
- The agent uses the glossary for output and for the goal restatement; when a
  new term has no entry, it proposes one and the user confirms it once.
- Terms with an official English form (API names, model names, protocol names)
  are never translated; they are copied verbatim.

### 5. No detection pass, and no language cost hidden in the budget

- Language is inferred during the same model pass as everything else; there is
  no separate detection request, model or latency. Saying "the user writes in
  Uzbek" does not save detection work, because none exists; it saves drift and
  repeated clarification.
- Token budgets ([012](012-context-budget-and-clearing.md)) are measured on real
  text in the user's language. Non-English text can tokenize into more tokens
  for the same content; the budget is not scaled by an English assumption and
  not padded by a guessed ratio.
- The contract itself is a few dozen tokens of workspace configuration, not a
  per-message preamble.

### 6. Switching is explicit

- Conversation replies follow the language of the current user message (a
  pasted English log or stack trace does not change the stored contract); the
  **stored contract** changes only on an explicit user command or a confirmed
  prompt ("Keep using English for this workspace?"). §1's "not re-inferred"
  applies to the stored contract, not to a reply mirroring the message it
  answers.
- Artifacts keep the project's artifact language; a switch in conversation does
  not rewrite existing docs or commit messages.
- Switching language does not reset the glossary or the goal contract.

### 7. Failure behaviour

- If the intended output language is ambiguous (a new workspace, no contract),
  the agent asks once, in the user's language, and stores the answer.
- The agent never produces a bilingual wall of text by default; it answers once,
  in the contract's language, and keeps the English detail where it belongs.
- A missing glossary entry is not an excuse to invent a translation; the agent
  uses the English term and asks for the preferred equivalent.

### 8. Boundary

v1: per-workspace language contract, user-word goal capture with an English
restatement, English artifacts, a small glossary, token accounting on real text,
and explicit switching. No runtime language-detection model, no automatic
translation service, no per-message language instruction, no multi-language
content inside one screen (the web UI is localised from versioned string
catalogues while artifacts remain English), and no retroactive rewriting of
existing artifacts.

## Rationale

- Intent is decided in the user's language; restating it only in English trades
  fidelity for fluency and is the cheaper-looking, more expensive choice
  ([001](001-evidence-and-stopping.md), [015](015-plan-approval.md)).
- Repositories outlive conversations: English artifacts stay consistent for
  tools, diffs and future contributors, while the conversation stays comfortable
  for the person doing the thinking.
- The expensive failure is not the token count; it is a misunderstood
  requirement or a drifting term that forces rework across a whole task
  ([011](011-learning-from-failures.md)).
- The contract removes a decision from every session and puts it where it
  belongs — the workspace ([007](007-workspace-hierarchy.md)) — and the glossary
  turns repeated translation into a lookup.
- No detection step exists to optimize; the honest claim is quality and
  consistency, not speed.
