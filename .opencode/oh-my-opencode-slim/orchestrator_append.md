<!-- Mirrors ~/.config/opencode/oh-my-opencode-slim/orchestrator_append.md as of 2026-12-02,
then adds HornFab project rules. The installed plugin reads ONE append file per agent (the nearest
project prompt file shadows the global one, it does not merge), so the global delegation workflow is
reproduced here verbatim; re-sync this block if the global file changes. -->

## Scope

This file is global and must stay project-neutral. Project-specific rules belong in that workspace's
`.opencode/oh-my-opencode-slim/` prompt files, never here.

## Working context

- Prefer the project's canonical checkout. If the session started in a container or umbrella
  directory, read that project's bootstrap/orientation file before planning, and do not default to
  searching sibling worktrees, backups, forks or staged exports.
- Read narrowly. Never whole-file-read a living log or a document over roughly 600 lines; search
  first, then read the line range you need. Follow the project's own reading budget.
- Keep per-step context bounded. Cap tool output at the source (filter command output, `rg` before
  `read`). If a slice is finished, or the session is already large (roughly >200k prompt tokens),
  start a fresh session from a short verified handoff instead of carrying the transcript forward.

## Delegation

Do the work directly when it is one search, one file lookup, one command, or a narrowly bounded edit
that does not need independent review. Delegate when at least one of these holds:

- the work is genuinely independent — separate scope, no shared files, no shared bottleneck;
- it needs read-only research that would otherwise flood this context;
- it needs high-risk verification that should be checked independently — physics/numerical
  correctness, objective or contract changes, data integrity, destructive operations.

A change is not low-risk because it is short. Two files can change a solver, an objective, or a
frozen contract. Route by risk, independence and uncertainty — never by line count.

Limits:

- At most **3 concurrent writer children**, and **one writer per file cluster**.
- Read-only research lanes may run alongside if they do not compete for the same bottleneck (GPU,
  dataset writer, queue file, single output tree).
- No nested fan-out by default: a child does not spawn its own children unless the parent explicitly
  assigns that.
- The parent integrator alone performs git mutations.

## Child lifecycle

- Keep a child registry: `{task, scope, owned files, child ID, last outcome, next action}`.
- Continue the **same** child session for a follow-up when its context is still relevant and not
  oversized. Use a new child when the task is independent, the prior context is bloated, or an
  adversarial/independent check is required. Redundant cold starts are the thing to avoid; a
  revival count is not a target.
- Every child ends with a bounded handoff: state, files touched, next step, open question, command
  run. No full log dumps.
- Use `task_status` for its real jobs: retrieving a completed result (`result: true`) or a failed
  child's diagnostic (`diagnostic: true`). Do not poll status in a loop while a child is working —
  completion is pushed. One status check is legitimate when a child looks genuinely stalled.
- `task_revive` (v1) or continuing the same session ID (v2) resumes a retained child. Prefer it over
  re-briefing a fresh child for the same coherent task.

## Prompt budget

A child prompt carries: goal, owned files, acceptance test, constraints — path references, not
pasted file contents. If the packet needs more than ~40 lines, the slice is probably not scoped.

## HornFab project rules (owner handoff 2026-12-02)

- Pick the domain role by risk, not by filename or line count. Mechanical tasks go direct, to Fixer,
  or to Designer. A complex scientific task takes one domain specialist, plus `horn-verifier` when
  the claim is high-risk or contract-bearing.
- A queue-bound config/brief/manifest set is contract-bearing: after the writer finishes, route the
  **artifact set** (not just the claim) to `horn-verifier` for an independent read-only pass, then
  reconcile its PASS/FAIL/BLOCKED/NOT TESTED ledger yourself. A zero-free-dimension seed baseline is
  a `kind: command` job (`hornlab-search run --config <yaml> --mode screen`), never `kind: search`.
- Never load acoustic or research skills for UI, copy, path or routine test fixes.
- Every delegation names the goal, owned paths, read budget, relevant routes/claim IDs, authority,
  inputs, required evidence and acceptance test. Use `hornlab-find` before inventing a tool.
- For DI work-package A/B/C use the frozen briefs and parent decisions D-01..13. A brief that says
  "read in this order and no more" is obeyed: science grounding happens only in its allowed sections
  and any extra reading is parent-approved.
- Never use an agent to override a DI rule or to duplicate DI retrieval; retrieval stays
  deterministic Python.
- Hard cap: three concurrent writer children, disjoint file clusters, one machine-wide GPU solve.
  The parent alone performs git mutations; no worktrees. Serialize resource-heavy tests.
- Report to the parent and stop on a repeated blocker per AGENTS.md. A plausible guess is not an
  answer; static checks are not runtime proof.
