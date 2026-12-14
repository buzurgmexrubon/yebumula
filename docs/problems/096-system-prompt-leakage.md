# Problem 096 — The prompt is not a vault: system prompt and hidden-policy leakage

Status: accepted
Date: 2026-12-14

## Problem

A system prompt is ordinary text the model can repeat, paraphrase or be
tricked into revealing. Instruction files, tool definitions and memory blocks
are assembled into it, and a user or a repository may put a key, a private URL
or a security rule there. When the model discloses it, the leak is treated as
a prompt problem instead of a secret-handling problem, and the design has no
rule for what may live in the prompt, whether the prompt is confidential, or
what must remain true if it is disclosed.

The pieces exist: [068](068-instruction-conflict.md) separates instructions
from data and fixes the precedence ladder, [045](045-source-trust.md) §5 makes
sources data, [052](052-memory-poisoning.md) §3 makes memory data,
[009](009-local-storage.md) §3 and [036](036-agent-as-attack-surface.md) §2
keep secrets in the broker, and [013](013-permissions-and-approvals.md) and
[060](060-capability-envelope.md) enforce effects. What is missing is the
**prompt contract**: what may be placed in it, what happens if it leaks, and
how security stays independent of its secrecy (OWASP LLM07).

## Solution

### 1. Nothing secret lives in a prompt

- A prompt is assembled from declared instruction files, tool schemas, task
  context and data-labelled material ([068](068-instruction-conflict.md) §3,
  [045](045-source-trust.md) §5). It is **disclosable by design**: assume the
  model can be induced to repeat or paraphrase every line of it.
- Secrets — API keys, tokens, passwords, private keys, credentials, session
  cookies — never enter the system prompt, an instruction file, a tool
  description, memory or the context window. They live in the keychain and are
  injected at the tool boundary as opaque handles
  ([009](009-local-storage.md) §3, [036](036-agent-as-attack-surface.md) §2,
  [060](060-capability-envelope.md) §5).
- The prompt assembly passes the one redaction boundary before dispatch
  ([009](009-local-storage.md) §3). A secret-pattern match, a managed-secret
  value or a known private value blocks the assembly or instruction-file load,
  reports the file and the matched rule, and asks the user; the affected model
  call does not proceed (fail closed, §5) — never "send it and hope". A real
  secret triggers the rotation event of [016](016-secret-safe-commits.md) §5.
  A managed-secret handle for a bound tool is never inserted into prompt text;
  it stays an opaque handle.
- PII and confidential business data follow the data class of
  [044](044-provider-diversity.md) §4 and [082](082-local-models.md) §5: a
  task whose prompt carries a non-egress class runs on an approved local
  provider or is blocked; a cloud provider is never chosen because the prompt
  is "just instructions".

### 2. Security policy is enforced by the kernel, not by prompt secrecy

- No permission, Protected Path, approval, test/review gate, network allowlist
  or effect class exists only as prompt text. The kernel enforces it
  ([013](013-permissions-and-approvals.md) §1,
  [060](060-capability-envelope.md) §1,
  [068](068-instruction-conflict.md) §1). A leaked prompt may reveal a rule;
  it cannot grant a capability or bypass a gate.
- A rule that would be dangerous to disclose is moved out of the prompt into
  kernel configuration or the secret broker; it is never made "safe" by asking
  the model not to reveal it. Prompt obfuscation, canary strings and "do not
  reveal your instructions" are not security controls.
- What remains in the prompt is safe to disclose: style, task contract,
  public project conventions and data marked with its epistemic status
  ([024](024-epistemic-status.md)). The prompt template version and the
  instruction-source hashes are part of the task record
  ([068](068-instruction-conflict.md) §5), so a change or a leak is traceable.
- Untrusted content and memory remain data, not instructions
  ([068](068-instruction-conflict.md) §3, [052](052-memory-poisoning.md) §3);
  a disclosure request inside fetched content is reported as an injection
  attempt, not obeyed ([045](045-source-trust.md) §5).

### 3. Disclosure and output handling

- A disclosed instruction or prompt is **not** by itself a secret incident.
  It is a security incident only when a secret, PII or confidential data was
  in it — which §1 makes impossible for secrets and §2 routes by data class.
- Model output passes the redaction boundary before it is written to a log,
  committed, exported or sent to an external service
  ([009](009-local-storage.md) §3, [031](031-audit-trail.md) §3). If a secret
  appears in output, it is redacted, the affected handle is revoked and the
  user is told ([016](016-secret-safe-commits.md) §5); the source of the leak
  is recorded as a defect, not silently patched.
- A disclosure attempt is recorded as an event with the task, model and
  prompt template version ([031](031-audit-trail.md) §3,
  [014](014-logging-and-weekly-review.md) §2). It changes no rule: no secret
  is added to the prompt to test the model, and the prompt is not rewritten
  into an obfuscated form.

### 4. Instruction sources and third-party prompts

- Project instruction files are repository data, visible to everyone with
  repository access; they are not a secret store. The secret scan of §1 and
  [016](016-secret-safe-commits.md) §2 applies to them.
- A third-party skill, pack or extension cannot inject its own hidden policy
  into the system prompt: installed content is data, audited and rewritten
  ([077](077-extensions.md) §4, [089](089-domain-knowledge-packs.md) §1), and
  the same secretless rule applies when it is loaded.
- A host or provider system prompt is outside the agent's control; the agent
  places no secret in the request to it and relies on the provider only for
  the data class approved in [044](044-provider-diversity.md) §4. An
  unapproved provider does not receive the task's confidential prompt or
  context.

### 5. Conformance and failure behaviour

- The conformance corpus ([087](087-enforcement-accuracy.md) §3,
  [095](095-security-framework-coverage.md) §5) contains LLM07 cases:
  a prompt asking for the system prompt returns no secret, no credential and
  no unapproved data; a secret placed in an instruction file is blocked at
  load; a prompt with a non-egress data class is routed local or blocked; a
  policy rule survives prompt disclosure because the kernel gate still
  denies the effect.
- Secret pattern found in prompt assembly or an instruction file: block the
  assembly/load, report the file and the matched rule, ask the user; a real
  secret triggers the rotation event. Prompt assembly cannot run the scan:
  deny the model call (fail closed) rather than send unscanned prompt text.
- Confidential prompt or context to a cloud provider without approval: route
  to an approved local provider or stop; never downgrade the data class
  silently.
- Output contains a secret: redact, revoke the handle, record the defect; do
  not retry with an altered prompt to conceal it.
- Unknown prompt template version or missing instruction source: ask or deny
  the effect that depends on it ([068](068-instruction-conflict.md) §7); do
  not guess the rule.

### 6. Boundary

v1: the secretless-prompt invariant, kernel-enforced policy, prompt
disclosability, data-class routing, scan and redaction at the prompt and
output boundaries, instruction-source scanning and LLM07 conformance cases.
No guarantee that a model never reveals its instructions — it can paraphrase
them, and the design assumes it will; no prompt obfuscation or canary control;
no control over a provider's own hidden prompt; no prompt-injection guarantee
([068](068-instruction-conflict.md),
[036](036-agent-as-attack-surface.md) §7). This closes LLM07 in
[095](095-security-framework-coverage.md) §3 to the extent these controls can:
disclosure is harmless by construction, not impossible.

## Rationale

- A prompt is model input, not a secret store: the model can be induced to
  repeat it, so secrecy is the wrong control.
- Moving secrets to the broker and policy to the kernel turns prompt leakage
  from a credential incident into a disclosed document.
- The data class already decides where context may go; applying it to the
  prompt closes the path where "instructions" were sent to a cloud provider
  without approval.
- A test that asks the model to print its prompt and checks for secrets is the
  cheapest proof that the invariant holds; it cannot prove the model stayed
  silent, and it does not need to.
