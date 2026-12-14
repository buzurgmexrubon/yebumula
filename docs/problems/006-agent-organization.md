# Problem 006 — How to organize agents and choose models

Status: accepted
Date: 2026-12-10
Amended: 2026-12-11 — the task contract also carries the rules a fresh context runs under, and the explorer has a bounded output contract (§2)

## Problem

Should agents be a fixed profession tree — programming → backend → golang → gin —
with a separate agent and instructions at every level? Should higher levels use
expensive models and deeper levels cheaper ones? Should every agent have its own
knowledge base?

## Background: workflow, agent, subagent

- **Workflow** — a predetermined deterministic orchestration (a sequence or DAG).
  The model does not choose the route; debugging and cost are predictable.
- **Agent** — an autonomous loop with tools and its own context; it chooses the
  next step.
- **Subagent** — an instance spawned by another agent for a narrow task with a
  fresh context; it returns a short report. Claude Code combines a main agent,
  subagents, workflows and skills this way.
- Production systems mostly use workflows/DAGs and planner → executor patterns.
  Deeply self-spawning agent trees are rare because debugging, cost and control
  are hard.

## Solution

### 1. Functional roles, not a profession tree

- Roles: **planner, worker, verifier, researcher**.
- A fixed profession tree is not used: every level adds context, cost and delay,
  duplicates knowledge, and grows with every new field.
- Specialization comes from **knowledge packs** (skills such as Go, Gin, backend,
  frontend) that a worker loads on demand, not from permanent agent nodes.

### 2. Every agent instance has a contract

- role contract: responsibilities, boundaries, output format; the **explorer**
  is an instance of the researcher role under a read-only, no-egress grant
  ([060](060-capability-envelope.md) §8), with a bounded output: at most 300
  words with `path:line` references and, when nothing is found, what was
  searched (patterns, paths, exclusions) — the conclusion, never file dumps;
- task contract: goal, success criteria, budget ([001](001-evidence-and-stopping.md)),
  and the rules the instance runs under — the quality rubric
  ([010](010-recommendation-and-decision.md) §3), the report shape
  ([003](003-progress-board.md) §5) and the Protected Path
  ([013](013-permissions-and-approvals.md) §1) — because a fresh context carries
  no session memory ([019](019-cross-session-memory.md) §5);
- tool set scoped by the policy gate;
- knowledge pack relevant to the task.

### 3. Knowledge is shared, not copied

- Instructions and knowledge live in one source of truth and are loaded by
  relevance.
- A per-agent copy of the same knowledge base is forbidden: it drifts and
  multiplies cost.

### 4. Model choice follows risk, not depth

- The planner uses a strong model: broad context, irreversible decisions.
- A well-specified, verifiable leaf may use a cheap model.
- The verifier is independent; subtle work uses a stronger model.
- **The model is assigned by policy, recorded in the task contract.** The
  planner (or the routing config where one exists) assigns the model; the
  assignment is a field of the task contract, not a runtime choice of the child.
  Risk signals are observable: reversibility, Protected Path involvement
  ([013](013-permissions-and-approvals.md) §1), and whether an automated
  verification exists for the leaf. With no risk signal the default is the
  configured standard model, never the strongest; high-risk or unverifiable
  work gets the strong model ([076](076-model-upgrades.md) §1).
- A deep chain of cheap models is usually more expensive and worse than one
  capable agent: each level adds its own error. A new level is added only when a
  real need is shown.

### 5. v1 boundary

Two levels are enough: planner plus leaf instances. The planner may dispatch
all four roles as leaves — worker, verifier, researcher and its explorer
instance — each with its own contract and context; no leaf spawns another
subagent in v1. Deeper hierarchy is added only with evidence that the task
needs it.

## Rationale

- Roles describe what an agent does; knowledge packs describe what it knows.
  Mixing them into one tree couples the org chart to the domain and does not
  scale.
- Risk-based model choice keeps cost proportional to the decision, not to the
  drawing of the tree.
- One knowledge source keeps behavior consistent across agents.
