# Problem 002 — Proof of work

Status: accepted
Date: 2026-12-10
Amended: 2026-12-15 — the interface is a control-surface client through the kernel API; the board projection stays read-only (§6; [100](100-control-surface.md))

## Problem

When the agent says "done", the claim proves nothing. Two questions follow:

1. What proves the work was done at all?
2. What proves it was done correctly?

## Solution

### 1. The kernel decides, not the model

- The model is an untrusted proposer; the core is the kernel.
- A task can enter `done` only when the kernel has accepted evidence for every
  success criterion.
- The model cannot write evidence records or change task state directly; only the
  trusted tool runner and the core do that.

### 2. Three evidence questions

1. **Did it happen?** An artifact exists: a git diff, a file, command output —
   recorded with a content hash.
2. **Is it correct?** An independent check against the pre-registered success
   criterion: a test, an exit code, a measurement. What makes a check
   independent is defined in [023](023-error-compounding.md) §5 and
   [044](044-provider-diversity.md) §3.
3. **Does the claim match the evidence?** Evidence is written by the tool runner
   at execution time, with the command, timestamp and hash; commands are
   reproducible.

### 3. The evidence envelope

This document is the source of truth for the evidence envelope: the record that
says what a verification result was produced against and what it proves.

Per success criterion, the envelope carries:

- envelope id — an immutable identity; invalidation and supersession reference
  it, never edit the record;
- task id and the attempt id that produced the artifact and ran the check;
- approved contract revision — the hash of the approved acceptance criteria
  and plan ([015](015-plan-approval.md), [028](028-acceptance-criteria.md));
- checked input manifest — each input file fed to the check, by path and
  content hash (or a content-addressed tree hash);
- output manifest — each artifact the check verified or produced, by path and
  content hash;
- environment fingerprint — OS, runtime, toolchain, services and dependency
  lockfile hashes ([014](014-logging-and-weekly-review.md));
- verification purpose — which gate or check produced it (acceptance,
  integration, review, security finding, audit);
- check definition version — the approved check, its expected result and the
  definition hash ([030](030-test-gaming.md));
- criterion id and text;
- check type (command / test / measurement / artifact);
- the exact command, exit code and output digest;
- verifier identity ([023](023-error-compounding.md) §5);
- timestamp.

Rules:

- Only the kernel or the trusted tool runner writes an envelope; the model
  cannot create, edit or renew one.
- Envelopes go into the append-only log ([014](014-logging-and-weekly-review.md),
  [031](031-audit-trail.md)). Status changes — `invalidated`, `superseded` —
  are new events keyed by envelope id, never an edit of the record.
- **Applicability at acceptance.** An envelope counts only when its task and
  attempt ids match the current attempt, its approved contract revision equals
  the current approved contract, its input and output manifests match the
  current working tree and artifacts, and its environment fingerprint and check
  definition version match the current environment and check
  ([050](050-stop-conditions.md) §2).
- **Invalidation.** When a bound dependency changes — an input file in the
  manifest, an output artifact, the contract revision, the check definition,
  the environment, or the integration revision — the kernel appends an
  `invalidated` event for each affected envelope id. An invalidated envelope is
  not evidence for `done`, merge or downstream trust
  ([050](050-stop-conditions.md) §2, [038](038-work-in-progress.md) §4).
- `done` requires accepted evidence for every criterion; missing or inapplicable
  evidence means `failed` or `blocked`, never `done`.

### 4. Task state machine

Superseded by [072](072-task-lifecycle.md) §1: the lifecycle, its states and its
transition gates now live there. The states below are kept only for the
evidence rules in §3 and are no longer a second state list.

### 5. Boundaries

- A one-step task gets one success criterion with the full §3 evidence fields
  for that criterion; it does not get a bundle of several criteria.
- A hard task or a retry gets the full evidence per criterion.
- The kernel stays small and trusted; acceptance checks are deterministic code,
  not model judgments. A model-based independent verifier or security finding
  verifier is a separate semantic check under [023](023-error-compounding.md)
  §5 and [092](092-security-finding-gate.md), never a deterministic acceptance
  checker and never the sole evidence for a deterministic criterion.

### 6. Security

- Verifier commands run through the policy gate and sandbox with timeouts
  (see [001](001-evidence-and-stopping.md)).
- The interface is a client of the kernel control API; every action passes the
  kernel gates, and the board projection only reads the log
  ([100](100-control-surface.md) §1).

## Rationale

- Lean analogy: a proof is accepted by the kernel, not by the prover's claim;
  the result is checked, the steps do not matter.
- Reliability: state transitions and evidence are mechanical, so a model error
  or a dishonest claim cannot mark work as done.
- A progress view can then show the checked result without duplicating the work
  (see [003](003-progress-board.md)).
