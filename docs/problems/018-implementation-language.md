# Problem 018 — One implementation language: TypeScript on Node LTS, native modules behind adapters

Status: accepted
Date: 2026-12-10
Amended: 2026-12-15 — `yebumula doctor` probes each declared parse checker (§4, with [001](001-evidence-and-stopping.md) §4)
Amended: 2026-12-15 — the supported platform matrix is a declared production environment set with parity and release-gate rules (§5, §7, with [104](104-deploy-and-environment-parity.md) §8)

## Problem

The kernel is the product's single decision point: task contracts, attempt
ledger, permission checks, budgets, board projection, supervision. Written in
more than one language, that logic forks: two implementations of the same
policy, two test suites, two review surfaces, and a boundary that drifts with
every change. JavaScript/TypeScript, Python, Go and shell were all considered;
Rust too. Each is defensible on its own, but v1 needs speed of iteration and a
typed contract surface ([001](001-evidence-and-stopping.md),
[013](013-permissions-and-approvals.md)) more than it needs a small static
binary, and no measurement yet demands one. At the same time, Node's ecosystem
includes native modules — PTY, SQLite, keychain — that can break by OS or ABI
and fail at install time on one platform, not in a design review. A
single-language rule that ignores this would trade a language fork for a
hidden deployment risk.

The problem: choose one core language and a runtime policy that (a) keeps v1
iterating fast, (b) makes native dependencies a narrow, verified boundary
rather than a hidden risk, and (c) leaves a measured escape hatch if Node turns
out to be the wrong runtime.

## Solution

### 1. One core: TypeScript on Node LTS

- All kernel, CLI and board code is TypeScript with `strict` enabled; core
  modules are not plain JavaScript.
- The runtime is the current Node LTS line (v22 at the spike), pinned by
  `engines` and a checked-in version file. Upgrades move one LTS major at a
  time and must pass the full suite; no floating `latest`.
- TypeScript is chosen for typed contracts at the kernel boundaries (tool
  effects, permission verdicts, ledger records), one language for kernel, CLI,
  local web UI, the official model SDK and the MCP client, and fast
  iteration within the existing toolchain.
- Rust and Go are not v1. They become candidates only when a measured failure
  exists — cold start, memory, a required single binary, or a platform where
  Node's native modules do not hold — and the switch is recorded as a decision
  with the measurement attached.

### 2. Platform-neutral core, narrow adapters

- Core logic (decision policy, budgets, board projection, memory) may use only
  Node standard APIs. No OS-specific code, no Bun-only API, no native module
  import in the core.
- OS and native access sit behind one interface each: PTY, keychain, file
  locking, process supervision, clock. Every adapter has one production
  implementation per platform and one in-memory fake used by the test suite.
- Swapping an adapter or the runtime changes one module, not the policy. This
  is the escape hatch that makes "Rust later" an option rather than a rewrite.

### 3. Built-ins first, minimal dependencies

- Prefer Node built-ins: `node:sqlite` covers storage ([009](009-local-storage.md))
  on LTS; `node:http`, `node:fs`, `node:child_process` cover the rest.
- **File locking is an adapter built from Node built-ins**: an atomic lockfile
  created with `O_CREAT | O_EXCL` plus stale-PID detection, or SQLite
  exclusive transactions where the store is SQLite; it is included in the
  adapter smoke tests and `doctor`.
- A runtime dependency is added only for a stated requirement (for example
  PTY, which Node does not provide). Each addition is pinned and justified in
  the change that introduces it; dev dependencies do not need the same bar.
- No CLI framework, no bundler, no monorepo tooling in v1; `tsc` output is
  shipped.

### 4. Native modules: allowed, verified, isolated

- Native modules are allowed only behind adapters and only with a prebuilt
  binary for supported platforms: `node-pty` for PTY, `better-sqlite3` only if
  `node:sqlite` falls short on a measured need.
- **Keychain secrets are never passed on argv.** On macOS the `security` tool
  receives the value interactively or via stdin, never `-w <secret>` (visible
  in the process table and audit logs). Linux uses the Secret Service D-Bus
  API (libsecret) with a documented fallback; Windows reads and writes
  Credential Manager through its API, not `cmdkey` (which cannot read back a
  secret). When no keychain backend is available (headless CI, no unlocked
  keyring), `doctor` requires an explicit, user-acknowledged alternative
  ([009](009-local-storage.md) §3) — never a silent plaintext fallback.
- `yebumula doctor` verifies the environment before work starts: PTY smoke
  test, SQLite read/write, keychain round-trip, file lock, Node version, and
  one probe of each declared parse checker ([001](001-evidence-and-stopping.md)
  §4). It reports the module, platform and exact fix, and exits non-zero; the
  agent does not silently degrade to a fake adapter in production. Native addon
  helper binaries (such as `spawn-helper`) are verified executable at install
  and in smoke tests.
- The macOS spike exposed exactly the class of failure this guards against:
  `npm install node-pty` left the prebuilt `spawn-helper` at mode 0644, and
  `pty.spawn` failed with `posix_spawnp failed` until the execute bit was
  restored. The fix belongs in install-time verification, not in a support
  note.

### 5. Platform matrix

- The supported host matrix (OS, architecture, runtime and dependency
  combinations) is declared in the distribution docs; CI runs the suite on the
  latest Node LTS for ubuntu, macos and windows. Each matrix entry is a
  declared production environment with the release and parity rules of
  [104](104-deploy-and-environment-parity.md) §8.
- The core and its fakes run everywhere; each native adapter has one real
  smoke test per platform, and release artifacts are smoke-tested in a clean
  consumer environment for each matrix entry ([033](033-merge-gate.md) §1).
- Windows uses ConPTY through `node-pty`'s prebuilds. If the native stack does
  not hold on Windows, the fallback is a decision with evidence — for example
  a Go or Rust kernel behind the same adapter interfaces — not an unstated
  platform exclusion and not a silent feature gap.

### 6. Processes, cancellation, supervision

- **Each unit has its own deadline and cancellation scope.** A PTY session, a
  model request/stream, an individual MCP call, and an MCP server process are
  distinct units: cancelling an MCP call aborts only that call, not the shared
  server; a server process has its own deadline and shutdown; a model stream
  cancels via its SDK abort signal. Transport-specific tests show what stops
  when each deadline expires.
- Every child process — shell under the PTY, model request, MCP server — gets
  an `AbortController` and a timeout; no fire-and-forget promise and no
  unbounded wait.
- **Kill the whole process tree, not just the child PID.** On POSIX the
  supervisor starts workers detached and signals the process group
  (negative PID); on Windows it uses a Job Object or closes the ConPTY
  pseudo-console and terminates the tree (`taskkill /T`). A bare `SIGTERM` to
  the immediate child leaves grandchildren running.
- The supervisor tree ([008](008-isolation-supervision.md)) is built on
  `child_process` and `AbortController`; v1 adds no queue or runtime
  supervisor.
- Shutdown is graceful: cancel work, flush the ledger, terminate children,
  exit non-zero on an unclean stop. No orphan processes and no swallowed
  errors.

### 7. Packaging and distribution

- Primary distribution is the npm package with a `bin` entry; the spike
  verified `npm pack`, consumer install and `npx <tarball>` end to end.
- **The standalone path keeps the Node runtime**: Node SEA (single executable
  application) is the shipped standalone build, because `bun build --compile`
  embeds Bun's JavaScriptCore runtime and violates §1's Node LTS rule. Bun stays
  a spike/alternative only; shipping it would require declaring Bun a supported
  runtime with its own CI lane and is a separate recorded decision.
- CI smoke-tests the compiled binary per platform (PTY, SQLite, keychain, file
  lock) and verifies how native addons and helper binaries are shipped beside
  it (for example the `spawn-helper` execute bit). The binary is packaging, not
  a second runtime for the core.
- `yebumula version` reports kernel version, Node version and OS, so a bug
  report names the exact combination. The supported platform matrix is a
  declared production environment set with one-artifact release and parity
  rules ([104](104-deploy-and-environment-parity.md) §8).

### 8. Failure behaviour

- Missing or broken native module: refuse to start with an actionable message;
  never fall back silently.
- **Node version check runs before core modules load.** The `bin` entry is a
  small, syntax-compatible script that reads `process.versions.node` first, so
  an old Node fails with a clear message instead of a syntax error importing
  core. Node below the supported LTS line refuses to start; a newer LTS line
  is allowed with a visible warning unless a required native ABI prebuild is
  missing, in which case it is a hard refusal naming the supported matrix.
- Adapter failure mid-task: the task moves to blocked ([002](002-proof-of-work.md))
  with evidence; the worker is escalated, not killed silently
  ([008](008-isolation-supervision.md)).

### 9. Boundary

v1: TypeScript `strict`, Node LTS pinned, built-ins first, native modules only
behind verified adapters, `yebumula doctor`, CI on three platforms, npm and
standalone-binary distribution. No second core language, no Rust/Go kernel, no
WASM, no plugin language, no bundler, no multi-runtime abstraction layer.

## Evidence (macOS spike, 2026-12-10)

Environment: macOS 27.0.1 arm64, Node v22.23.1 LTS, npm 10.9.8, bun 1.3.14,
Xcode Command Line Tools present.

| Check | Result |
| --- | --- |
| `node-pty` 1.1.0 spawn/write/read | OK after `chmod +x spawn-helper` (installed 0644) |
| `node:sqlite` built-in | present and working |
| `better-sqlite3` 13.2.0 | working |
| macOS keychain add/find/delete | working |
| `@anthropic-ai/sdk` 1.19.0 import, streaming, tool use | working with live calls |
| `@modelcontextprotocol/sdk` 1.32.2 client import | working |
| local HTTP 127.0.0.1 round-trip | working |
| `npm pack`, consumer install, `npx` tarball bin | working |
| `bun build --compile` standalone binary | working |
| Linux, Windows, Node SEA, long PTY sessions | not tested |

## Rationale

- One language keeps the decision policy in one place; the Protected Path
  ([013](013-permissions-and-approvals.md)) and the ledger cannot fork.
- Node LTS now covers the storage and HTTP layers with built-ins, and the
  model SDK and MCP client are first-class TypeScript.
- The spike verified every core building block on macOS; the single failure
  was an install-time permission defect, which argues for verification and an
  adapter boundary, not a language change.
- The adapter boundary is cheap now and makes the Rust/Go question a measured
  swap later; choosing Rust now would pay its iteration cost before any
  measurement asks for it.
- Tests are the contract's proof ([001](001-evidence-and-stopping.md)): one
  suite, one language, run on three platforms.
