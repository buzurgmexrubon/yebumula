# Problem 097 — Client-side and mobile blind spots: the review never looks there

Status: accepted
Date: 2026-12-14

## Problem

The finding gate ([092](092-security-finding-gate.md)) and the audit ledger
([093](093-security-audit-coverage.md)) cover server-side code classes, but a
web client or mobile app can pass every test while leaking an API key in a
bundle, storing a token in local storage, loading an unpinned third-party
script, shipping source maps, or deciding access in client code the server
trusts. [079](079-browser-agents.md) verifies a running page's baseline and
reproductions; it is not a check of the client's security posture. The OWASP
Top 10 Client-Side Security Risks and the client-facing items of the Web, API
and Mobile Top 10 lists ([095](095-security-framework-coverage.md) §4) have no
owner, no check pack and no finding class.

[061](061-grounding-generated-code.md) supplies grounding and convention
checks, [089](089-domain-knowledge-packs.md) defines a pack whose checklist
maps to executable or recorded checks, [030](030-test-gaming.md) protects the
tests, and [009](009-local-storage.md) §3 owns the redaction boundary. What is
missing is the **client-side check pack** and its classes.

## Solution

### 1. Scope and trigger

- Client surfaces are declared: a **web client** (HTML, JavaScript,
  TypeScript, frontend framework or static build output) for a `WEB` or
  `STATIC` profile, and a **mobile app** for an `APP` target. The kernel
  computes the surface from the project profile and changed paths
  ([090](090-production-readiness-audit.md) §1); it does not guess from a
  file extension.
- A task touching a client surface carries the client-side pack as a required
  check in the gate manifest ([033](033-merge-gate.md) §1). A full security
  audit ([093](093-security-audit-coverage.md) §1) builds ledger units over
  the client scope; a client surface with no check is not examined, never
  "probably fine".
- A project with a client surface but no declared profile is asked
  ([039](039-clarification-protocol.md), [088](088-question-interface.md)).

### 2. One versioned check pack, every item mapped to a check

- The pack is a data-only domain pack under [089](089-domain-knowledge-packs.md)
  §1–§3, versioned per framework edition. References never execute, install
  or grant a capability; third-party content is audited and rewritten, never
  installed ([077](077-extensions.md) §4).
- Every checklist item names an accepted check kind: **executable** (test,
  analyzer rule, build-artifact scan, command) or **recorded** (a review
  question with a [092](092-security-finding-gate.md) gate record). An item
  with no check of an accepted kind is advisory, excluded from coverage and
  cannot satisfy a gate. Coverage is cross-checked in CI, as in
  [089](089-domain-knowledge-packs.md) §3.
- Each check records evidence in the [093](093-security-audit-coverage.md) §3
  types — `location`, `command`, `test`, `repro` — and a finding is a
  [092](092-security-finding-gate.md) five-part record. A pattern hit without
  a controlled input and path is NEEDS_VALIDATION or hardening, never a
  finding.
- The pack owns the check recipes; [093](093-security-audit-coverage.md) §4
  owns the class list. The classes added by this document are classset v2
  (§3–§4 below).

### 3. Web client checks

| OWASP client-side risk | Required check | Class or gate |
| --- | --- | --- |
| CS1 Broken client-side access control | Prove a server-side authorization check for every action a client guard hides; client-side hiding is not a boundary | `client-side-access-control` |
| CS2 DOM-based XSS | Sink inventory (HTML insertion, URL, `eval`-like and framework HTML props) with source-to-sink path and sanitizer; CSP is a backstop | `dom-based-xss`, `cross-site-scripting` |
| CS3 Sensitive data leakage | Scan built bundle, source maps, HTML and inline scripts for secrets, tokens, PII, internal endpoints | `client-side-data-exposure` |
| CS4 Vulnerable and outdated components | Dependency inventory and version check against advisory data; lockfile pinned | `vulnerable-component`; [034](034-update-policy.md) |
| CS5 Lack of third-party origin control | Allowlist of script/frame/connect origins; CSP `script-src` / `frame-src`; provenance of every third-party asset | `third-party-script-integrity` |
| CS6 JavaScript drift | Pin served asset hashes; compare built manifest with served bytes in CI or the browser run | `third-party-script-integrity`; [034](034-update-policy.md) |
| CS7 Sensitive data stored client-side | Scan storage APIs and cookies for secrets/PII; prefer server-side session; cookie flags | `client-side-data-exposure` |
| CS8 Client-side logging and monitoring failures | Error reporter payload scan: no token/PII; logging and alerting configuration checked | `security-logging-failure` |
| CS9 Not using standard browser controls | CSP, SRI, HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, cookie flags, iframe sandbox — observed headers and markup, not presence in a config | `security-misconfiguration` |
| CS10 Proprietary information on the client | Release build is minified; no source maps, private comments, internal routes or business rules unless justified and recorded | `proprietary-client-information` |
| Web A02, A08, A09, A10; API3, API4, API10 (client boundary) | Configuration and header evidence; SRI and final-asset validation; error-path check; response schema and resource-limit checks where the client consumes an API | `security-misconfiguration`, `third-party-script-integrity`, `security-logging-failure`, `exceptional-condition-handling`, `over-exposure`, `resource-exhaustion`, `unsafe-api-consumption` |

The browser run of [079](079-browser-agents.md) §5 supplies the dynamic
evidence — observed headers, loaded asset origins and hashes, console/network
baseline, one reproduction per bug — while static scans and build inspection
cover what the browser cannot see. The pack's findings enter the same
[093](093-security-audit-coverage.md) ledger; a screenshot alone is not proof
([079](079-browser-agents.md) §5).

### 4. Mobile client checks

| OWASP mobile risk | Required check | Class or gate |
| --- | --- | --- |
| M1 Improper credential usage | No hardcoded keys/passwords in source, resources, binary strings or logs; use platform keystore or broker | `secrets-and-credentials`, `client-side-data-exposure` |
| M2 Inadequate supply chain security | Dependency inventory, lockfile, provenance and signature; updates through [034](034-update-policy.md) | `vulnerable-component`; [021](021-slopsquatting.md), [034](034-update-policy.md), [077](077-extensions.md) |
| M3 Insecure authentication/authorization | Server-enforced auth/authz; token storage, lifetime and refresh checked; client-side role checks are not a boundary | `authentication-and-session`, `authorization`, `client-side-access-control` |
| M4 Insufficient input/output validation | Input/output validation, URL/deep-link handling and serialization checks | `injection`, `dom-based-xss`, `deserialization` |
| M5 Insecure communication | TLS required, cleartext disabled, certificate validation on; pinning only when declared | `insecure-communication`, `cryptographic-misuse` |
| M6 Inadequate privacy controls | PII collection, permissions, storage, logs and analytics minimized; data class routed per [082](082-local-models.md) §5 | `privacy-data-flow` |
| M7 Insufficient binary protections | Release build flags: not debuggable, no debug symbols, minified/obfuscated where the toolchain supports it, release signing verified | `security-misconfiguration` or recorded build check |
| M8 Security misconfiguration | Manifest permissions, exported components, backup/debug flags, network security config | `security-misconfiguration` |
| M9 Insecure data storage | Platform secure storage (Keychain/Keystore); no plaintext database, preferences, cache or logs | `client-side-data-exposure` |
| M10 Insufficient cryptography | Approved algorithms, key sizes and secure random; no hardcoded keys | `cryptographic-misuse` |

M7 is a build-configuration check, not a penetration test; it verifies the
declared release flags and signing, not resistance to reverse engineering
(§8). A project that does not declare a mobile target marks the mobile pack
`not_applicable` with a live waiver under
[095](095-security-framework-coverage.md) §2.

### 5. Gate and ledger integration

- Client-surface checks are ledger units `surface × boundary × class` in the
  [093](093-security-audit-coverage.md) §2 ledger; a missing unit is not
  examined and blocks the merge as `unknown`
  ([033](033-merge-gate.md) §1). A skipped checklist item is an explicit
  waiver with reason and record, never a silent pass.
- A CONFIRMED client-side finding follows [092](092-security-finding-gate.md)
  §2–§3: blocking, rank set by demonstrated impact, independent verifier,
  fingerprint in [093](093-security-audit-coverage.md) §4.
- "Clean" is allowed only when every unit in the client ledger is examined or
  `not_applicable` under a live waiver; a blocked or deferred unit makes the
  audit partial coverage and the report says so
  ([093](093-security-audit-coverage.md) §7).

### 6. Verification and measurement

- The conformance corpus ([087](087-enforcement-accuracy.md) §3,
  [095](095-security-framework-coverage.md) §5) has allowed/denied/bypass/
  unknown cases for the pack: a DOM sink with a constant versus controlled
  input; a secret in a bundle or local storage; a missing CSP or SRI; a
  third-party script from a non-allowlisted origin; a served asset differing
  from the build hash; a source map in the release build; a release build with
  debugging enabled; a client-only authorization check.
- The pack has evals and a real-use state under
  [089](089-domain-knowledge-packs.md) §4 and
  [022](022-measuring-real-benefit.md) §5, §8; a pack with no eval and no
  real use is never presented as proven.
- Per period: client checks run, findings by class, false positives, escaped
  client defects and coverage state ([014](014-logging-and-weekly-review.md)
  §4, [095](095-security-framework-coverage.md) §7).

### 7. Failure behaviour

- Surface declared but the build output or release artifact is unavailable:
  the build-artifact checks are `blocked`; static checks may run; the report
  says partial coverage, never pass.
- Framework, toolchain or platform unsupported by the pack: `deferred` with
  the reason and owner, ask; do not invent a check.
- Headers or assets cannot be observed (for example a local development
  server): observe what is available; mark the rest `blocked`; no waiver
  without the owner's live waiver record.
- A third-party asset origin is outside the allowlist: deny it and record a
  finding or hardening item; never fetch it to inspect it.
- The browser verifier is unavailable: static/build checks may run; dynamic
  checks are `blocked`; no partial run is called clean.
- Validator or ledger failure: [093](093-security-audit-coverage.md) §8's
  fail-closed rule applies.

### 8. Boundary

v1: the client-side check pack for web clients and mobile targets, its
checklist-to-check mapping, the classset v2 classes of §3–§4, static and
build-artifact checks, the dynamic browser evidence of
[079](079-browser-agents.md) §5, and gate/ledger integration. No full
penetration test, no device farm, no reverse-engineering resistance guarantee,
no runtime exploitability claim beyond the evidence, and no "XSS-free" or
"secure" label. Third-party scanners are advisory; the gate is the finding
path and the accepted checks. Other OWASP Top-10 families remain outside this
pack under [095](095-security-framework-coverage.md) §1–§2.

## Rationale

- Server-side review cannot see a secret compiled into a browser bundle or a
  third-party script loaded from someone else's origin; the client is a
  separate trust boundary and deserves its own check list.
- OWASP's client-side and mobile lists already say what goes wrong; mapping
  each item to a check of an accepted kind removes the prose-only checklist
  failure of [089](089-domain-knowledge-packs.md) §3.
- Reusing [092](092-security-finding-gate.md), [093](093-security-audit-coverage.md)
  and [079](079-browser-agents.md) keeps one gate and one ledger instead of a
  second security process.
- A rendered page proves it rendered; it does not prove what it leaks, loads
  or stores.
