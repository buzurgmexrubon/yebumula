# Problem 029 — Too many tools: context bloat and wrong tool selection

Status: accepted
Date: 2026-12-11
Amended: 2026-12-12 — an index entry is added for a repeated need, never a one-off (§1)

## Problem

Every tool costs context: its name, description and schema are tokens in the
window before any task work begins. When many tools are connected — built-ins,
skills and several MCP servers — the catalog crowds out the task, the cost of
every turn rises, and the model starts choosing the wrong tool: two similar
names, an overlapping capability, a server tool that looks like a built-in. The
more tools are visible, the worse the selection, and the less context remains
for the work itself.

[012](012-context-budget-and-clearing.md) gives the context budget and
[020](020-cost-control.md) the spend budget; [006](006-agent-organization.md)
introduces knowledge on demand; [027](027-mcp-trust.md) approves tools
individually. But nothing bounds the **tool catalog itself**: which definitions
are loaded, when, and how the set is chosen for a task. D10 named "progressive
tool catalog" as a v1 pattern, but it has no problem document and no policy.

## Solution

### 1. The tool catalog is a budget, not a dump

- The always-loaded part is a short **index**: tool name, one-line purpose,
  effect class and server prefix. No full schema.
- Full descriptions and schemas are loaded **on demand**, when the model asks to
  inspect a tool or a tool search returns it.
- The index has its own token cap, owned by the kernel. When it grows past the
  cap, entries are grouped or summarised; a full schema is never silently
  truncated.
- An entry is added for a repeated need, never a one-off; the rule and its
  count are [077](077-extensions.md) §1's.

### 2. A minimal tool set per task

- The planner selects the tools the task needs and states why; the task contract
  lists them ([001](001-evidence-and-stopping.md) §1).
- The kernel enables only that set for the task. Adding a tool mid-task is a
  re-plan or an explicit request, not a silent widening
  ([013](013-permissions-and-approvals.md) §4).
- The default set is the small one the task needs — read/search, edit,
  test/build, and the approved domain tool — not "everything installed".

### 3. Selection quality is engineered, not hoped for

- Names are unique and server-prefixed; built-in names are reserved
  ([027](027-mcp-trust.md) §2). Deprecated and duplicate tools are removed, not
  left as synonyms.
- A **tool search** meta-tool returns the top-k tools for a capability query,
  with their descriptions, instead of exposing every tool at once.
- The kernel logs tool-selection signals: wrong-tool calls, calls rejected for
  missing effect, schema lookups, and context tokens spent on tool definitions.
  The weekly review treats a rising wrong-tool rate as a defect
  ([014](014-logging-and-weekly-review.md)).

### 4. Budget and eviction

- Tool definitions have a context budget as a fraction of the window (default:
  ten percent), with a warning at 80% — the same shape as the context budget
  ([012](012-context-budget-and-clearing.md) §1).
- When the budget is reached, least-recently-used schemas are evicted; their
  index entries remain, so the capability is discoverable again in one lookup.
- Eviction is never silent to the model: a tool whose schema was evicted must be
  re-inspected before use, which also re-checks that it is still approved.

### 5. MCP lifecycle

- Servers connect lazily on the first approved tool use and disconnect after an
  idle period; a server that is installed but unused costs no context and no
  process.
- Tool inspection and search are served from the local approved inventory
  snapshot ([027](027-mcp-trust.md) §6) without spawning the MCP process; the
  live drift check runs when the lazy connection is made at first execution.
- Only approved tools appear in the index; the inventory snapshot and drift check
  from [027](027-mcp-trust.md) §6 apply.
- A slow or hung server cannot block the catalog: connection attempts time out
  and the tool is marked unavailable, not "still loading".

### 6. Failure behaviour

- Ambiguous or duplicate tool name: stop and ask, never guess.
- Index and server inventory disagree: re-sync; if it still disagrees, deny the
  tool and log it.
- Budget exceeded and no evictable schema: the task stops with a report, rather
  than loading one more definition and degrading the whole session.

### 7. Boundary

v1: the index + on-demand schema, per-task tool sets, the description budget and
LRU eviction, lazy MCP connections, and selection metrics. No learned tool
ranker and no embedding-based selection in the first version; they are added
only if the measured wrong-tool rate justifies them.

## Rationale

- Context is the scarce resource and every tool definition competes with the
  task; progressive disclosure keeps capability without paying for all of it on
  every turn.
- Selection accuracy falls as the option set grows; a per-task minimal set is the
  cheapest way to remove ambiguity before the model has to choose.
- A tool budget with eviction makes the cost visible and bounded, instead of
  discovered when the window is already full.
- Fewer exposed tools also shrink the attack surface: an unapproved or unused
  tool cannot be called at all ([027](027-mcp-trust.md)).
