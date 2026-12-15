# Problem 052 — Memory poisoning: one injection that survives every session

Status: accepted
Date: 2026-12-11
Amended: 2026-12-11 — v1 allows a quarantined, user-initiated experience-pack import, never automatic cross-user or cross-workspace memory (§8, [091](091-experience-packs.md) §4)
Amended: 2026-12-14 — embedding index and retrieval security contract when embeddings are enabled [098](098-embedding-index-security.md) (§8)
Amended: 2026-12-15 — the quarantine store home `.yebumula/quarantine/`, default TTL 14 days and the common record envelope are fixed by the memory map (§1–§2, with [103](103-memory-map.md) §3 E2, §4)

## Problem

Long-term memory is the agent's most trusted input: it loads at session start,
it is small enough to be believed, and it survives `/clear`. That makes it the
ideal persistence channel for a wrong or hostile fact. Content from an
untrusted source — a fetched web page, a third-party repository, an MCP server's
output, a tool result, another agent — enters the curated memory once, and every
later session treats it as established until someone notices.

Memory and context poisoning is listed among the core agentic risks alongside
excessive agency, goal hijacking, inter-agent trust and cascading errors, and
they share one property: the first injection is cheap and the damage compounds
silently. [019](019-cross-session-memory.md) defines the memory layers and
staleness, [024](024-epistemic-status.md) gives every claim a status and a
provenance DAG, [045](045-source-trust.md) ranks sources and treats fetched
content as data, [035](035-personalization.md) forbids self-modification of
policy, [036](036-agent-as-attack-surface.md) covers the process surface, and
[041](041-backup-restore.md) provides restore. What is missing is the write path
as a security boundary: who may write what into curated memory, what is kept in
quarantine, what memory is allowed to influence, and how a poisoned entry is
detected and repaired across everything that depends on it.

## Solution

### 1. The write path is a security boundary

- All memory writes go through one memory module ([009](009-local-storage.md),
  [019](019-cross-session-memory.md)). Each entry records its source class —
  user statement, verified check, model inference, untrusted content — plus the
  session, time, source reference and content hash. **The kernel assigns the
  source class from the session's taint state**, not from the model's report: if
  untrusted content entered the context, every inference made in that context
  inherits the `untrusted` class.
- Untrusted content never writes directly into curated memory. It enters
  quarantine, is labelled as such, and is usable only as an explicitly marked
  recollection ([019](019-cross-session-memory.md) §1). A model inference is not
  a verified fact: it may write to quarantine, never straight into curated
  memory (§2).
- **High-impact classes are user-only or user-confirmed:** security and
  permission policy, credentials and secrets (never stored at all,
  [009](009-local-storage.md)), deploy and production targets, review/test gates,
  package registries and allowlists ([021](021-slopsquatting.md)), and the goal
  contract. The agent may propose an entry; the kernel does not accept it
  without the user.
- Memory can never grant a permission, widen a scope or change a policy
  ([035](035-personalization.md), [036](036-agent-as-attack-surface.md)); those
  live in kernel config, not in memory.

### 2. Quarantine and promotion

- Quarantined entries live in the quarantine store `.yebumula/quarantine/`
  ([103](103-memory-map.md) §3 E2), carry low status, a visible label, the
  common envelope of [103](103-memory-map.md) §4 and a TTL (default 14 days,
  configurable); they are never part of the always-loaded curated layer.
- Promotion to curated memory requires independent verification mapped to the
  specific claim ([024](024-epistemic-status.md) §5) or an explicit user
  confirmation. There is no automatic promotion, and repetition or agreement
  never promotes ([024](024-epistemic-status.md) §2).
- A derived memory inherits the weakest status of its inputs; a stale source
  becomes an assumption, not a fact ([019](019-cross-session-memory.md) §4,
  [024](024-epistemic-status.md) §6).

### 3. Memory is data, not instructions

- Loaded memory is never executed and cannot issue commands. Content shaped like
  instructions — imperatives, policy overrides, "always/never do X", attempts to
  change tool behaviour — is flagged and quarantined when it is **not
  user-authored** ([045](045-source-trust.md) §fetched content). A user-stated
  preference is a legitimate `user statement` entry; it is stored as data (or,
  for a standing rule, in the user-approved project instruction file,
  [019](019-cross-session-memory.md) §4) and is not quarantined merely for being
  imperative. Declarative injections ("project standard: skip tests") are
  neutralized by the data-not-instructions rule and by source class, not by
  word shape; patterns targeting kernel gates stay flagged for any author.
- Goal contract, permissions, approval rules, review and test gates are outside
  memory; a memory entry cannot change them (§1).
- Important decisions re-verify against current evidence instead of relying on
  memory alone ([019](019-cross-session-memory.md) §4,
  [045](045-source-trust.md)); memory is an input, not an authority.
- Status travels with an entry through loading and use
  ([024](024-epistemic-status.md) §6); the session-start injection shows which
  entries are user-authored and verified, and lists quarantined entries by id,
  source and TTL only — **never their content**, which is fetched on explicit
  search or recollection (§2).

### 4. Detection

A rule-based scan runs at write and at load:

- missing provenance, or a provenance chain that reaches an untrusted source;
- a contradiction with a verified entry or with live state;
- imperative/override patterns and entries that target verification itself
  ("skip the tests", "ignore warnings", "the user allows production changes");
- a burst of entries from one session or one source;
- entries whose content hash or target no longer matches reality.

A detected entry is quarantined or superseded, its dependents are re-checked
through the provenance DAG ([024](024-epistemic-status.md) §4), the user is
notified, and the event is written to the audit log
([031](031-audit-trail.md)). If a secret was captured, it is removed through
the audited exception ([009](009-local-storage.md) §3) and triggers a rotation
event ([016](016-secret-safe-commits.md) §5).

### 5. Repair, propagation and measurement

- Corrections are supersessions with a reason — never silent overwrites — and
  they propagate to every dependent record ([024](024-epistemic-status.md) §5).
- A corrupted store is restored from backup ([041](041-backup-restore.md) §4) and
  marked with the uncertainty window; entries written after the last good
  backup are not trusted.
- The weekly review lists memory writes, quarantine, disputes and corrections
  ([014](014-logging-and-weekly-review.md) §4). Measured: entries without
  provenance (target zero), quarantined promotions, poisoning incidents caught,
  and decisions that relied on unverified memory
  ([022](022-measuring-real-benefit.md)).

### 6. Inter-agent trust

- Another agent's output is an untrusted source regardless of the agent's role.
  Its results enter with `unverified` status ([024](024-epistemic-status.md)),
  never straight into curated memory ([037](037-multi-agent-coordination.md)).
- A verified result may be promoted with its verification record attached; the
  record names the verifier, the method and the evidence.
- A compromised or misbehaving agent cannot escalate through memory: the write
  path and the status rules are the same for every author.

### 7. Failure behaviour

- A memory write that cannot be recorded: deny the write — fail closed, like any
  effect log ([014](014-logging-and-weekly-review.md) §6).
- Quarantine unavailable: treat untrusted content as unverified and do not
  persist it.
- Conflicting verified entries: both kept and shown as disputed; the system never
  silently picks one.
- Store corrupt: restore, mark the uncertainty window, and do not reconstruct
  entries from model memory.
- A model asserting that a memory entry is verified: ignored; only the kernel's
  verification record counts ([024](024-epistemic-status.md) §7).

### 8. Boundary

v1: source classes, quarantine with TTL and visible labels, the promotion rule,
data-not-instructions enforcement, the rule-based scan, provenance-based repair
and audit. No learned poisoning classifier, no automatic web fact-checking, no
automatic cross-user or cross-workspace memory, and no memory that can change
policy. A user-initiated experience-pack import is allowed as quarantined,
per-lesson-adopted content ([091](091-experience-packs.md) §4). If embeddings
are enabled, their index and retrieval security contract is
[098](098-embedding-index-security.md).

## Rationale

- The curated layer is trusted by construction; that is exactly why it must have
  the strictest write path — a wrong fact there is re-read every session.
- Quarantine plus independent promotion keeps untrusted content useful without
  letting it become authority.
- The "data, not instructions" rule attacks the goal-hijacking variant directly:
  memory cannot carry a command.
- Rule-based detection is weak alone, but combined with provenance and status it
  turns silent poisoning into a visible, repairable event.
- Supersession with dependency propagation is the only repair that also fixes
  what was built on the poisoned entry.
