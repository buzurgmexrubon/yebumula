# Problem 080 — Input that executes itself: typing, voice and speech output

Status: accepted
Date: 2026-12-11

## Problem

An agent supports one input channel and treats it as a command channel. Typing
is precise but fatigues the hands and slows long dictation; voice is fast for a
first draft but expensive to correct, and it fails predictably on identifiers,
punctuation, code and mixed-language speech. The failures are not only
ergonomic. A misheard instruction becomes an executed effect. A sentence spoken
to someone else in the room becomes a command. A text-to-speech reply reads a
token, a private path or a customer record aloud in a shared space.

The opposite failure is just as real: an agent that makes voice the default, or
offers voice without a review step, turns every recognition error into an
action. The user cannot see what the agent heard, cannot edit it, and cannot
tell whether a pause, a cough or a background conversation changed the task.

[010](010-recommendation-and-decision.md) defines how a recommendation is
presented and [039](039-clarification-protocol.md) how ambiguity is resolved;
[032](032-severity-ui.md) covers how output is shown and
[045](045-source-trust.md) §5 how untrusted text is treated. What is missing is
an **input contract**: which modalities exist, what each may produce, where
speech is processed, and what is never sent automatically.

## Solution

### 1. Text is the authoritative channel

- Every modality — typing, voice, a dropped file, a paste — writes into the
  same editable draft. Only an explicit send action submits the draft; the send
  action creates an immutable message record (id, exact text, timestamp,
  language/draft metadata) that question parsing and execution read — a late
  recognition change is a new message, never a silent edit of the sent one.
- Voice never sends, submits or approves automatically. A transcript is an
  editable draft with the same status as typed text, not an instruction yet.
- The agent shows the draft it will act on. A user who cannot see the exact
  text has not given an instruction.

### 2. Voice input is an optional draft source

- Voice starts and stops explicitly (push-to-talk or an explicit start/stop
  control) with a visible listening indicator. No wake word and no continuous
  listening in v1.
- The microphone is a per-use permission, not an ambient grant
  ([060](060-capability-envelope.md) §1); voice is always user-initiated — an
  automated task never requires or requests the microphone; a task contract
  cannot declare voice as a need.
- The transcript shows the language and per-segment confidence. Low-confidence
  segments are highlighted, not silently "corrected". Identifiers, paths, code
  and numbers are preserved verbatim; the agent does not normalise them into
  something plausible.
- Mixed Uzbek and English speech is a measured capability, not an assumption:
  a recognition eval is keyed to the language pair **and** the specific ASR
  model, is re-run on any model change, and uses the threshold metric of word
  error rate plus identifier-preservation rate. Below the threshold the locale
  is disabled for voice by default (text still works); an explicit opt-in shows
  the unverified label.
- Voice is an alternative for fatigue, never the only way to use the agent
  (§5).

### 3. Speech output is bounded

- TTS is opt-in and used for short alerts, summaries and accessibility. Long
  code, diffs and logs are never read aloud by default.
- **Speech redaction is stricter than visual redaction.** Anything masked
  visually is never spoken, and additionally visually cleartext private paths,
  personal data and high-entropy identifiers are redacted or summarised in TTS
  output (for example "redacted path") because speech plays in a shared space;
  a value that may not be shown in the clear may not be spoken.
- A muted user still receives every message visually: no sound-only alert, and
  a critical alert is never delivered by speech alone
  ([032](032-severity-ui.md) §2).
- Speech output is a device grant (audio output, [060](060-capability-envelope.md)
  §1), not an ambient right; a task without the grant falls back to text.
- Speech follows the same severity tokens as the visual interface and is
  recorded like any other presentation.

### 4. Where speech is processed

- Local ASR/TTS is the default when a usable local runtime exists
  ([082](082-local-models.md)). Cloud speech is used only with per-use consent
  and a provider approved for the data class
  ([044](044-provider-diversity.md) §4, [060](060-capability-envelope.md) §4).
- **Raw audio upload and transcript upload are different.** Raw audio cannot be
  redacted before transcription, so cloud ASR sends unredacted audio: it is
  allowed only with an explicit per-use data-class warning and consent to an
  approved provider; the resulting transcript is redacted before any further
  storage or upstream model submission. Sending only a transcript to a cloud
  LLM follows the ordinary text egress rules after redaction. Audio is not
  retained by default; a transcript follows the retention and redaction rules
  of [009](009-local-storage.md) §3 and [031](031-audit-trail.md) §4.
- The provider and model used for a transcription are recorded; a silent swap
  is the failure [076](076-model-upgrades.md) forbids.

### 5. Whose speech is instruction

- Only the authenticated user's confirmed transcript is instruction. Ambient
  speech, a call, a video or another person in the room is untrusted data
  ([045](045-source-trust.md) §5, [068](068-instruction-conflict.md)).
- A transcript the user did not see and confirm never reaches the model as an
  instruction; the draft step in §1 is what makes the source explicit.
- A phrase inside the audio that contradicts the task is reported, not
  followed — the same rule as any other injected text.

### 6. Accessibility and ergonomics

- The interface is keyboard-first: every action has a keyboard path, shortcuts
  are remappable, and nothing requires a mouse.
- Voice exists because typing can be painful, not because speaking is
  inherently better. The user chooses whether to use voice; the UI preference
  is remembered per session, not forced globally. The per-use microphone
  permission (§2) is the kernel/OS grant per invocation and is not replaced by
  that remembered preference.
- Screen-reader labels, contrast and font size follow the accessibility rules
  already required by [032](032-severity-ui.md) §2.

### 7. Failure behaviour

- ASR unavailable or confidence below threshold: keep the draft, mark the
  uncertain segments and ask one question ([039](039-clarification-protocol.md));
  never guess and execute.
- Microphone permission denied: fall back to text, do not ask repeatedly in the
  same task.
- Cloud speech denied or unavailable: use local, otherwise keep the draft.
- TTS unavailable: render the message visually; the alert is not lost.
- Redaction cannot be verified (unknown sensitivity class, redactor
  unavailable): do not speak and do not upload; fall back to text without the
  sensitive segment and report the reason.
- Conflicting transcripts (e.g. a retry produced a different sentence): show
  both and ask; never pick the one that completes the task.

### 8. Boundary

v1: text as the authoritative channel, voice as an optional editable draft,
TTS for short alerts and accessibility, local-first speech processing with an
audited cloud path, and a measured mixed-language capability. No wake word, no
continuous listening, no speaker identification or voice authentication, no
voice-only mode and no automatic sending of any transcript.

## Rationale

- A transcript is a lossy measurement of what the user said; only the user can
  confirm it. The draft step costs one edit and removes a whole class of
  recognition errors from the effect path.
- Correction cost is the real comparison between typing and voice: voice wins
  for rough prose and loses for identifiers and code, so the modality follows
  the task rather than a global default.
- Mixed-language recognition quality varies by locale and model; an eval gate
  turns "it probably understands Uzbek" into a measured claim.
- Speech leaks in both directions — microphone capture and aloud playback — so
  both need an explicit permission, a redaction step and a visual fallback.
- Accessibility is the strongest argument for voice, and it is satisfied by an
  alternative path, not by making voice mandatory.
