# Problem 048 — Documentation that drifts: code changes, the docs do not

Status: accepted
Date: 2026-12-11

## Problem

The code changes; the README, API reference, configuration guide and runbook
stay as they were. At first the difference is small, then the docs become a
confident description of a system that no longer exists. New users follow the
quickstart and fail; an experienced user trusts an API signature that was
renamed; an operator follows a runbook for a migration that now runs
differently. The documentation is worse than absent, because it is believed.

[017](017-language-contract.md) fixes the language, [028](028-acceptance-criteria.md)
the definition of done, [040](040-surgical-scope.md) requires that a change be
understood, and [045](045-source-trust.md) governs sources outside the repo. The
global rules say "no new `.md` unless asked" and ask for module header comments.
What is missing is the **sync rule**: which changes require which documents, how
the update is enforced in the same change, what is generated instead of written,
and who owns a document when it goes stale.

## Solution

### 1. Define docs-affecting changes

A change is docs-affecting when it alters:

- a public API, CLI flag, config key, environment variable or schema;
- user-visible behaviour, error messages or defaults;
- installation, upgrade or migration steps;
- a runbook, alert or operational procedure;
- a supported version or compatibility promise.

Internal refactors that preserve all of the above need no prose update; the
module header comment (global rules) is enough if it changes. This keeps the
rule proportional: not every line produces a document.

### 2. The update travels with the change

- A docs-affecting change updates the affected documents in the **same** change
  ([025](025-review-burden.md) §1): one logical change, one review, docs
  included. The global "no new `.md` unless asked" rule applies to unrequested
  documents: a docs-affecting code change may create the document its contract
  requires as part of the change (with the same review); where a suitable
  existing document exists, that one is updated instead.
- The diff carries a `docs-affecting` flag, computed by a rule-based classifier,
  not by the model's opinion. **Its coverage is stated, not assumed**: path
  rules cover API/schema/config/CLI files, migration directories and alert
  definitions; diffs to string/error catalogs and defaults are detected by
  targeted rules where the project declares their location. For behaviour
  changes a path rule cannot see, the author's and the reviewer's attestation
  is mandatory ("did this change behaviour or error text?") and recorded with
  the change. The classifier's false-negative rate is measured against
  stale-doc findings from the weekly review
  ([014](014-logging-and-weekly-review.md) §4).
- The reviewer checks that flag: a flagged change without a docs update is a
  blocking finding unless a waiver with a reason and expiry is recorded
  ([025](025-review-burden.md) §3).

### 3. Automated checks, not trust

- Link check: internal links block on failure. External links are checked with
  bounded retries; a transient network/outage failure is reported, not blocking
  the merge, and a persistent failure is routed to the document owner for repair.
- Code samples in docs are executed in CI (or marked untested).
- The API reference is diffed against the generated spec; the CLI reference is
  diffed against `--help`.
- The docs build fails on a broken include, a missing anchor or a schema
  mismatch.
- These checks run before the human gate, like every other automated check
  ([025](025-review-burden.md) §2). A red docs check returns the change to the
  worker.

### 4. Generated where possible, prose where not

- API and CLI reference pages are generated from the source/spec: OpenAPI,
  typed schema, `--help`. A hand-written duplicate is a second source of truth
  and drifts.
- Prose covers what cannot be generated: why, when to use it, trade-offs,
  runbooks, examples that require judgement.
- One fact lives in one place (global rules); other documents link to it
  instead of copying it.
- Generated docs are versioned with the release they describe
  ([034](034-update-policy.md)); a docs page states the version it applies to.

### 5. Ownership and staleness

- Every document has an owner and a last-verified version/date. A document with
  no owner is an orphan: it is adopted or marked deprecated
  ([033](033-merge-gate.md) §3).
- When the code version changes, the documents that describe it are re-checked
  by a release verification checklist that maps changed public interfaces and
  operational procedures to their docs; unaffected pages carry their previous
  verification forward, and `last-verified` advances only when the applicable
  checks or review are completed. Stale documents are flagged in the weekly
  review ([014](014-logging-and-weekly-review.md) §4).
- A deprecated document says so at the top and links to its replacement; it is
  never silently left current-looking.
- A user-visible change produces a changelog entry; the entry is part of the
  change, not a later cleanup.

### 6. Failure behaviour

- A docs-affecting change with no update and no waiver: merge blocked
  ([033](033-merge-gate.md)).
- **Waiver expiry is enforced.** A weekly-review and CI check scans recorded
  docs waivers; at expiry the waiver no longer suppresses the check — merges
  touching the affected module are blocked until the docs are updated or the
  waiver is renewed with a reason and approver
  ([050](050-stop-conditions.md) §1).
- A broken sample, link or generated diff: the docs check fails; the change
  returns to the worker.
- A stale document discovered later: fix it or mark it deprecated in the same
  task; do not leave it describing the old behaviour
  ([011](011-learning-from-failures.md)).
- The classifier is unavailable: treat the change as docs-affecting (fail
  closed) and let the reviewer decide.
- The docs-affecting flag and the docs check are required entries in the gate
  manifest ([033](033-merge-gate.md) §1); a missing or `unknown` entry blocks
  the merge.

### 7. Boundary

v1: the docs-affecting classifier, the same-change rule, automated link/sample/
spec/CLI checks, generated references, ownership and staleness. No LLM-written
documentation as the only gate; prose is still reviewed by a person.

## Rationale

- A document that is believed but wrong is more expensive than a missing one; the
  same-change rule is the cheapest way to keep belief aligned with code.
- The classifier makes "docs-affecting" checkable instead of a matter of taste;
  the waiver keeps a legitimate exception visible instead of silent.
- Generated references remove the most common drift: two hand-maintained copies
  of a signature.
- Ownership is what makes staleness actionable; an orphan document has nobody to
  fix it.
- Automated checks catch the mechanical errors cheaply, leaving the human review
  for meaning, examples and trade-offs.
