# CLAUDE.md — hornlab-search

## Publication checkpoint (owner amendment 2026-12-16)

Follow [AGENTS.md](AGENTS.md#owner-publication-amendment-2026-12-16): every plan names the parent integrator and includes commit, push, remote-SHA verification and final dirty-file reconciliation before handback. WIP may be published on the development branch with explicit validation status; main still requires its release gates.

**Scoring/optimization:** read the [owner throat-loading transition](AGENTS.md#owner-amendment-2026-12-16-throat-loading-scoring-transition) and [implementation handoff](docs/handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) before choosing a scoring policy. Current scoring remains in force until validated promotion; afterward use the adopted policy for applicable new work, with explicit legacy exceptions only.


Project instructions live in [`AGENTS.md`](AGENTS.md); where this file conflicts, `AGENTS.md` wins.

For new v11+ campaigns, the mandatory [size policy](docs/knowledge/SIZE_POLICY.md) in AGENTS.md supersedes historical hard-envelope guidance.

**OWNER RULE:** a horn holds ONE constant angle; "within 5 degrees" is where that angle may sit, not a range to wander in. See AGENTS.md.

## Acoustic scope (keep: `tests/agent_bench/cases/case_16.yaml` reads this file)

Before acoustic, geometry, scoring or optimization decisions, read
[`docs/knowledge/README.md`](docs/knowledge/README.md) and the relevant family card; use
`hornlab-acoustic-grounding` and `hornlab-typology-research`. A UI/copy-only change needs no acoustic
review. To understand, change or create a horn type, start at
[`docs/knowledge/FAMILY_MAP.md`](docs/knowledge/FAMILY_MAP.md).

## Start here

- Find anything: `docs/START_HERE.md` → `docs/INDEX.md` (docs; search it) and `docs/CODE_MAP.md`
  (modules). Current state: `docs/ACTIVE_STATE.md`, then the newest `docs/CONTINUITY.md` entry —
  never the whole log.
- Interpreter: always `.venv\Scripts\python.exe`, never bare `python`.
- One canonical checkout: `C:/Users/hunte/Hrns/hornlab-search`; no new worktrees unless the owner
  asks; only the parent integrator performs git mutations.

## Push rule

Every pushed commit updates `docs/CONTINUITY.md` and `docs/ISSUES.md` in the same commit. Logs rotate
monthly into `docs/history/` (see `docs/history/manifest.json`).

GPU hygiene, the 8 hard rules, tests and file ownership: see `AGENTS.md`.
