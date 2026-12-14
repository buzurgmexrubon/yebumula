# Problem 082 — Cloud by default: local models as a second-class citizen

Status: accepted
Date: 2026-12-11

## Problem

An agent assumes a cloud model. That assumption fails in four ordinary
situations: the code or data may not leave the machine, the environment is
offline or air-gapped, the task is cheap and routine but the API cost is not,
and the network is slow or unavailable. Local models are the answer to all
four, but treating them as an afterthought produces a quieter failure: a small
local model is used for a task class it cannot handle, with no eval, no hardware
check and no fallback policy, and the result looks like a working agent until
someone reads the output.

Local models are not a smaller cloud model. They differ in context window,
tool-calling reliability, structured-output validity, quantisation effects and
hardware requirements, and those differences vary by machine. "It runs" is not
"it is good enough for this task".

[044](044-provider-diversity.md) defines providers and data classes,
[076](076-model-upgrades.md) defines per-class eval and rollback,
[060](060-capability-envelope.md) bounds resources and egress, and
[020](020-cost-control.md)/[026](026-quota-windows.md) bound spend. What is
missing is the local provider itself: how it is run, when it may serve a task,
what hardware it needs, and what happens when it is not good enough.

## Solution

### 1. Local is a provider, not a fallback

- The provider abstraction covers local and cloud equally: identity, context
  window, tool-calling and structured-output capability, cost, locality and
  version. A local model is selected like any other provider, not through a
  special code path ([044](044-provider-diversity.md)).
- The abstraction carries a model class — chat, embedding, speech-to-text,
  text-to-speech. A speech model is routed and gated like a text model, with
  its own metrics; it is not a special case bolted onto the chat path.
- A task declares the data class and the required capability; the router
  chooses from providers approved for that class. Local is the default for
  classes that may not leave the machine.
- Cost is zero for the local model, but the compute is not free: CPU/GPU time,
  memory and wall-clock count against the task budget
  ([060](060-capability-envelope.md) §4).

### 2. A maintained runtime behind the adapter

- The local runtime is a maintained inference engine used through an adapter
  (llama.cpp, or an Ollama-compatible endpoint), not an inference engine
  written by this project. The maintenance burden and the hardware backends
  stay with the upstream project.
- The runtime is a declared dependency: pinned, inventoried and patched like
  any other ([034](034-update-policy.md)). The agent can start, stop and
  health-check it, but cannot silently replace its binary.
- A model artifact is downloaded only as an explicit action, with its size,
  hash and licence shown; no multi-gigabyte download happens as a side effect
  of routing ([021](021-slopsquatting.md)).

### 3. Routing only after eval

- A local model serves a task class ([070](070-tool-selection.md) §2) only
  after passing that class's eval set
  ([076](076-model-upgrades.md) §2). The eval covers acceptance rate,
  correction rate, tool-call validity and structured-output validity, not a
  generic benchmark.
- Below the threshold: use the approved cloud provider if the data class
  allows it, otherwise stop and ask. A silent quality downgrade is the defect
  this section exists to prevent.
- High-risk verification defaults to a different, stronger provider
  ([044](044-provider-diversity.md) §2); a local verifier is used only when
  the eval and independence conditions are both met, and is labelled as local.
- The eval environment and the task environment are compared
  ([071](071-test-environment-mismatch.md) §3): a model evaluated on a
  different quantisation or runtime version is `unverified`, not passed.
- Speech models pass a speech-specific eval before serving: word error rate
  and identifier accuracy per locale for ASR, intelligibility for TTS. The
  voice path in [080](080-input-modality.md) §2 is enabled only for a locale
  that passes.

### 4. Hardware and resource gates

- Each model declares its weights size and memory model; the kernel computes
  the requirement for the **actual** request: `model_weights + kv_cache_per_token
  × requested_context_length × parallel_slots`, probed against the currently
  available allocatable RAM/VRAM (accounting for unified-memory limits on
  Apple Silicon) before loading, and refuses with a clear reason when it is not
  met — it does not load and swap until the machine stalls.
- A context window shorter than the task needs is a refusal, not silent
  truncation ([012](012-context-budget-and-clearing.md) §1); the task is
  re-scoped or routed elsewhere.
- GPU and memory use are quota-limited per task and lane
  ([060](060-capability-envelope.md) §4); sustained use beyond the grant
  degrades or stops the task.

### 5. Data locality and offline mode

- Local inference is the default for data classes that may not leave the
  machine; no prompt, file or embedding goes to a cloud provider without the
  approval required by [044](044-provider-diversity.md) §4. Locality is
  verified, not assumed: the outbound payload and destination of every call —
  including eval, shadow and audio inputs — are checked at the broker/proxy
  against the task's data class and the provider's approved endpoint.
- The audit record names the provider, the model and the locality for every
  call ([031](031-audit-trail.md) §1–2), so "where did this data go" is a query,
  not a guess.
- An explicit offline mode disables cloud providers. A task that requires a
  cloud model is `blocked` with that reason; it is not silently attempted or
  queued without telling the user.
- Telemetry and crash reports from the local runtime follow the same egress
  rules ([060](060-capability-envelope.md) §4); a local model that phones home
  is not local. Runtime egress is enforced at the sandbox/proxy boundary: for
  restricted or offline tasks the runtime process has no outbound network
  access; an independently managed endpoint whose egress cannot be controlled
  is ineligible for those tasks.

### 6. Measurement

- Per task class: acceptance pass rate, correction rate, tool-call validity,
  structured-output validity, latency, memory and compute cost; compared with
  the cloud baseline on the same eval set ([076](076-model-upgrades.md) §2).
- Quantisation variants are measured separately; a 4-bit model that passes
  prose but fails code is routed accordingly, not treated as one model.
- For speech: word error rate, identifier and term accuracy, and correction
  rate per locale; a locale below the threshold keeps voice disabled
  ([080](080-input-modality.md) §2).
- A regression after a runtime, driver or model update reverts the routing
  ([076](076-model-upgrades.md) §4), not the eval.

### 7. Failure behaviour

- Runtime missing, unhealthy or below the pinned version: the local provider
  is `unavailable`; use an approved fallback or stop — never start an
  unverified runtime.
- Model output invalid (malformed tool call, truncated structure): bounded
  retry, then stop ([075](075-tool-failures.md)); no unbounded "try again"
  loop.
- Insufficient hardware: refuse before loading and name the shortfall.
- Model file hash mismatch: refuse to load it.
- A cloud fallback would violate the data class: stop and ask; do not downgrade
  silently.

### 8. Boundary

v1: local provider adapter, per-class eval gate, hardware probe, offline mode,
locality in the audit record and measured routing. No inference engine written
by this project, no automatic model download, no local model for high-risk
verification without eval evidence, and no learned router.

## Rationale

- Privacy, offline work and cost are requirements, not preferences; a cloud-only
  design excludes whole environments.
- Local quality varies with model, quantisation, runtime and hardware, so an
  eval gate per class is the only honest way to claim a local model is good
  enough.
- A maintained runtime keeps the hard part — kernels, backends, hardware
  support — with people who already maintain it; the agent supplies the
  policy, not the engine.
- Explicit downloads, hashes and offline mode keep "local" from becoming a
  euphemism for an undisclosed upload.
- Refusing before loading is cheaper than an out-of-memory crash and gives the
  user a reason instead of a stall.
