# Problem 021 — Slopsquatting: dependency provenance and the install gate

Status: accepted
Date: 2026-12-10

## Problem

A model asked to build something can invent a package name that does not exist.
Research in 2025 found non-existent packages in a significant share of generated
code samples, especially with smaller open models. An attacker can register the
invented name with a malicious package and wait; the agent then runs
`npm install` or `pip install` and executes the attacker's lifecycle script. The
name is not a typo — it is plausible, so nothing looks wrong.

[013](013-permissions-and-approvals.md) already gates installs by registry and
host, requires packages to be named in the plan manifest, and blocks anything
outside the grant. But inside an allowed registry every name is trusted, and the
manifest item is only a string. Three holes remain:

1. **Existence is treated as trust.** An allowlisted registry answers for every
   name it hosts, including one registered yesterday by an attacker.
2. **The approval card has no provenance.** A non-expert sees an unfamiliar name
   and can only guess whether it is the real project.
3. **Install executes arbitrary code.** Lifecycle scripts (`postinstall` and
   equivalents) run with the user's permissions before any code is reviewed.

## Solution

### 1. A dependency is an effect, not a detail

- Installing a package is `network + write + execute untrusted code`. It goes
  through one kernel install gate — the single source of truth — with a
  package-manager adapter, never through a raw shell call the policy does not
  see. The boundary is the sandbox: the task sandbox has no package-registry
  egress; registry access exists only in the install-gate sandbox/proxy with
  the approved package set ([060](060-capability-envelope.md) §1, §4).
- The registry allowlist of [013](013-permissions-and-approvals.md) §2 is
  necessary but not sufficient: it decides *where* a package may come from, this
  policy decides *which* package, version and artifact.

### 2. Existence is not provenance

For every new dependency the planner or worker must state, as evidence:

- exact `name@version`;
- the registry page and the upstream repository URL;
- why the standard library or an existing dependency is not enough, and what was
  rejected.

The kernel verifies this mechanically before the card is shown:

- the exact name and version exist in the registry;
- **provenance is checked bidirectionally**: registry metadata links a
  repository whose owner and name match what the model claimed, and the
  upstream repository itself evidences the package — a provenance attestation
  (npm provenance / Sigstore / Trusted Publishers) or the package name in the
  upstream manifest/releases. Registry metadata is a user-supplied string and
  is not proof: a registry-declared link to an unrelated repository is flagged
  as unverified on the card and blocks auto-approval; a mismatch is a hard
  stop (§5);
- first-published date, maintainers, download count and deprecation status are
  collected and displayed;
- presence of lifecycle or install scripts is flagged;
- a name within edit distance of a popular package, while the claimed source
  points elsewhere, is flagged as a possible typosquat.

Signals such as downloads and age are evidence, not proof: they can be inflated
and gamed, so they inform the card and never auto-approve. A registry 404 means
the name was invented or wrong — hard stop. The model must not "find something
similar" and install it; a search result is a proposal that goes through the same
gate.

### 3. One approval card per new dependency

The card is written for a non-expert:

- `name@version`, size, publisher and maintainers, first published;
- repository link and whether it matches the name;
- lifecycle scripts present, and the count of transitive dependencies;
- why it is needed, what was rejected, and the option "no package".

Approving the card writes the dependency into the project **dependency ledger**
— an append-only, project-versioned record of name, version, integrity hash,
source, approver, date and reason. Reusing an approved exact version and
integrity is free: no new prompt. Any change of version, integrity or source is
a new approval.

All new dependencies of a plan are batched into one manifest section
([013](013-permissions-and-approvals.md) §3) — the policy must not reintroduce
approval fatigue — but the batch shows **one card per dependency**, each
individually rejectable; an item flagged for 404 history, lifecycle scripts or
unverified provenance needs a separate acknowledgement and is never covered by
a blanket "approve all".

### 4. Executing the install safely

- The install runs inside the install gate's own sandbox, separate from the
  task sandbox (which has no registry egress), with network egress limited to
  the registry hosts already in the project policy. No other host is reachable
  during install.
- Lifecycle and install scripts are disabled by default (`--ignore-scripts` or
  the ecosystem equivalent). The adapter interface abstracts "no arbitrary
  install-time execution", not a specific flag: the pip adapter enforces
  `--only-binary :all:` (wheels only), because pip has no `--ignore-scripts`
  and an sdist can execute arbitrary build code; an sdist is inspected only in
  isolation and built only under separate approval. If a package cannot work
  without lifecycle scripts, the script body is shown and approved separately,
  then run in the sandbox with no secrets, no network and no write access
  outside the dependency directory.
- The install environment receives no credentials from the secrets broker
  ([009](009-local-storage.md)); a registry auth token is mounted only for an
  explicitly allowed private registry.

### 5. Pin the artifact, not the range

- A new dependency is stored at an exact version with the lockfile integrity
  hash; no ranges for new dependencies.
- Installs that restore dependencies use the lockfile-exactly command
  (`npm ci` and equivalents) and never resolve a fresh version.
- The lockfile is committed. The approved artifact and the executed artifact are
  then byte-identical; a range breaks that link between approval and execution.
  Approval binds to the **complete executable dependency set** — exact version,
  integrity hash and resolved transitive closure from the lockfile — not the
  package name alone; adding or changing a transitive dependency is part of
  the approved artifact.
- Updating an approved dependency goes through the gate again when the version,
  integrity or script set changes: a new version has a new tarball and a new
  integrity hash, so no update is "identical". A weaker configurable exception
  (same publisher, same script set, verified provenance) may be reported rather
  than prompted only when the config enables it; it is off by default.
- Fail closed: registry unreachable, metadata incomplete, or repository/name
  mismatch means no install. A dependency without verified bidirectional
  provenance is flagged on the card and requires explicit user acknowledgement
  before install. The system reports the gap and stops.

### 6. Record and learn

- Every install is logged with the package, version, integrity, claimed source,
  approver and whether scripts ran ([014](014-logging-and-weekly-review.md)).
- A hallucinated name (404) is recorded as a failure with its signature
  ([011](011-learning-from-failures.md), [020](020-cost-control.md) §4), so the
  same invented name is caught before a retry.
- The weekly review aggregates new dependencies, script approvals and 404 rate;
  a recurring invented name becomes a lesson and enters project memory
  ([019](019-cross-session-memory.md)).

### 7. Boundary

v1: the gate, card, ledger, sandboxed install and lockfile rules, with an npm /
Node adapter first (D37) and an adapter interface for pip and other ecosystems
(the interface guarantees no arbitrary install-time execution; pip runs wheels
only unless an sdist is separately approved).
No reputation-scoring model, no trust-by-download-count, no learned classifier,
and no automatic substitution of a "close" name.

## Rationale

- A hallucinated name is indistinguishable from a real one by string alone; only
  external provenance plus controlled execution separates them.
- Downloads and age are weak signals an attacker can inflate, so they belong on
  the card, not in an automatic decision.
- One card per new dependency is affordable because reuse of an approved exact
  version is free; batching per plan keeps consent meaningful instead of
  reflexive ([013](013-permissions-and-approvals.md) §Rationale).
- Disabling lifecycle scripts removes the main arbitrary-code path, and the
  sandbox limits the blast radius of whatever still runs.
- Exact versions with integrity hashes keep the approved artifact and the
  executed artifact identical; ranges silently swap one for the other.
- The 404 hard stop matters most: the dangerous move in a loop is installing the
  closest match to a name that never existed.
