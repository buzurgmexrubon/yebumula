# Problem 071 — Green in a different environment: mock DB, wrong runtime, mocked API

Status: accepted
Date: 2026-12-11
Amended: 2026-12-15 — the fingerprint is also the baseline for deployed-environment parity, promotion and the release gate (§3; [104](104-deploy-and-environment-parity.md) §1–§6)

## Problem

An agent runs the tests with a mock database instead of the real engine, on a
different runtime version, with a configuration unlike production, and with
hand-written responses where a real external API exists. The suite is green; the
same code fails in the real environment. The failure is not in the code the
tests exercise — it is in the difference between the environment the tests
describe and the environment the product runs in.

[050](050-stop-conditions.md) §2 records an environment fingerprint and
invalidates checks when the environment changes;
[030](030-test-gaming.md) §2 runs the verifier from a clean checkout;
[011](011-learning-from-failures.md) classifies environment failures;
[033](033-merge-gate.md) gates the merge and
[049](049-migration-safety.md) covers schema changes. What is missing is the
**test fidelity contract**: which layers must be real, what a green proves, and
how a mock is allowed.

## Solution

### 1. Fidelity classes

- **Must be real**: the database engine and version, the runtime and OS matrix,
  the configuration and secrets shape, and the migrations.
- **External services**: a real sandbox or a contract test generated from the
  provider's interface; not a hand-written mock that can drift.
- **Pure logic**: mocks and fakes are allowed; they test the logic, not the
  integration.
- **Data fidelity**: a copy of production data used for testing is sanitized or
  synthetic — PII/secret values removed while schema, cardinality and
  distributions are preserved; a production fingerprint export checks parity
  without carrying values ([049](049-migration-safety.md) §5).

### 2. A green carries its class

- Every check result is labeled `real-env` or `mock-only`
  ([050](050-stop-conditions.md) §2).
- A `mock-only` green cannot satisfy an integration-critical acceptance check
  ([028](028-acceptance-criteria.md)); it is evidence about logic, not about
  the integration.
- The label travels with the evidence into the review and the report, and is
  the **evidence fidelity** field of the gate manifest
  ([033](033-merge-gate.md) §1): each required check states whether `real-env`
  or `mock-only` suffices, and a lower fidelity cannot satisfy a required check.

### 3. Parity is checked, not assumed

- The environment fingerprint — runtime, OS, database version, configuration
  keys and lockfile — is recorded for the test run and compared with the target
  environment.
- A mismatch invalidates the check ([050](050-stop-conditions.md) §2); the
  result is re-run in the matching environment or explicitly downgraded to
  `mock-only`.
- The same fingerprint format compares **deployed environments** for the
  release gate; the full parity dimensions that extend these five baseline
  fields, declared environment records, one-artifact promotion and rollback are
  owned by [104](104-deploy-and-environment-parity.md) §1–§6.

### 4. Mocks are constrained

- A mock may replace only a dependency outside the path under test; a mock that
  replaces the very path being tested is a red flag
  ([030](030-test-gaming.md) §3).
- **The hand-written-mock ban applies to tests claiming `real-env` or an
  external service boundary**, not to `mock-only` unit tests: hand-written
  mocks and fakes for internal dependencies are allowed there. A mock of an
  external service is generated from the real interface or contract (OpenAPI,
  schema, recorded protocol), not written by hand; drift is caught by a
  contract test.
- An external API that cannot be reached is reported as blocked or
  contract-tested, never simulated silently as success.

### 5. Measurement and failure behaviour

- Track `mock-only` greens, environment mismatches caught, escaped defects by
  environment and contract drift; report them in the weekly review
  ([014](014-logging-and-weekly-review.md)).
- Unknown environment: no `real-env` claim.
- No contract for a mock: it stays `mock-only`.
- Parity mismatch: invalid, re-run or downgrade.
- The target environment is unavailable: the check is blocked, not green.

### 6. Boundary

v1: fidelity classes, evidence labels, environment fingerprints, mock
constraints and contract tests. No full production clone, no learned
environment model and no automatic parity fix.

## Rationale

- A green is a claim about an environment; naming the environment is the
  difference between evidence and a coincidence.
- The expensive failures live at the seams the mocks remove; contract tests
  keep the seam without the cost of the full system.
- Labels and fingerprints reuse the evidence model the verifier already
  enforces, so no second truth system appears.
