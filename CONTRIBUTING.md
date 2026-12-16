# Contributing to hornlab-search

## Publication checkpoint (owner amendment 2026-12-16)

Follow [AGENTS.md](AGENTS.md#owner-publication-amendment-2026-12-16): every plan names the parent integrator and includes commit, push, remote-SHA verification and final dirty-file reconciliation before handback. WIP may be published on the development branch with explicit validation status; main still requires its release gates.

Read `CLAUDE.md` first, then `docs/CONTINUITY.md`. The plan in `docs/plan/` is the spec;
`docs/plan/01_CONTRACTS.md` is **frozen**.

## Workflow

- **One branch per task**, named `task/<NN>-<slug>`, e.g. `task/04-design-mesh`, `task/05-solve`,
  `task/06-metrics`, `task/07-dataset`, `task/08-pipeline`. Bug fixes: `fix/<slug>`.
- **Conventional commits**: `feat(solve): ...`, `fix(mesh): ...`, `test(metrics): ...`,
  `docs: ...`, `chore: ...`, `ci: ...`. Scope = subpackage name.
- **PRs into `main`** only. Fill in `.github/pull_request_template.md`.
- **Checkpoint output pasted in the PR body**: complete and unedited terminal output of every
  checkpoint command your task file lists. A summary is not a checkpoint.
- **Every push updates `docs/CONTINUITY.md` and `docs/ISSUES.md` in the same commit.** No exceptions.
- CI runs offline tests only (tests needing a real solver/GPU are marked and deselected). Solver
  checkpoints are run on the real machine and pasted.
- **New loose artifacts** (pytest XML, probes, campaign manifests, one-off logs) go to
  `scratch/<YYYY-MM-DD>_<topic>/`, never into `runs/` or the repo root.
- **Config generations**: a `_vN` generation supersedes `_vN-1`. Once tests stop referencing an old
  `examples/{briefs,typologies}/<gen>/`, move it to `examples/_archive/` — runs keep their own
  `config.yaml` snapshot, so reproducibility survives. Do not copy an unchanged config into a new
  generation just to keep the directories parallel.

## Tests

- **Ordinary commits and development-branch pushes:** run the targeted slice for what you changed.
  `.venv\Scripts\python.exe tools/agent/test_runner.py --target <core|gui|mesh|search|research>`
  runs serially by default with the BLAS thread caps; add `--workers 2` or `3` for a substantial
  offline slice when resources permit. Parallel targets refuse a live full-suite holder; native
  remains serial. `git diff --name-only | .venv\Scripts\python.exe
  tools/agent/test_runner.py --mapped` prints the conservative test-file list for the change,
  `NATIVE` for native-only work, or `FULL` when the change reaches shared code. `--target list`
  lists the slices.
- **Before merging to `main` (once per merge batch):** the standard complete offline suite,
  `.venv\Scripts\python.exe tools/agent/test_runner.py --full`. It runs
  `-m "not slow and not gpu and not crosscheck and not native"` at `-n 6 --dist loadscope`, sets the
  thread caps, writes JUnit XML under `runs/junit/` and refuses (exit 3) while another full suite
  holds `runs/.locks/test_runner_full.lock`. Paste its counts in the PR/checkpoint. The merge gate
  also includes the native category run separately (see below) before the checkpoint/release.
- **Native work is its own category, not a skip.** Meshing, CAD/native-build and real-solve tests
  carry the `native` marker (set in `tests/conftest.py`); they are deselected from the offline modes
  above, never deleted or permanently skipped. Run them with
  `.venv\Scripts\python.exe tools/agent/test_runner.py --target native` (serial, same thread caps)
  when diagnosing meshing/CAD/solve areas and before checkpoints or releases, and paste its counts
  next to the offline ones. Owner direction 2026-12-01 supersedes the 2026-11-13 "one fast lane"
  decision: this is a category separation; no assertion is weakened.
- **Capability lanes (owner adjudication 2026-12-09).** A reduced-capability lane may skip an
  absent optional dependency. A fully provisioned integrated validation lane must set
  `HORNLAB_REQUIRE_CAPABILITIES=1`; missing `ribs`/BoTorch then FAILS the gate
  (`tests/conftest.py::optional_capability`, pinned by `tests/test_capability_gate.py`). Verify the
  interpreter first with `tools/agent/verify_validation_env.py`, and report the interpreter,
  imported checkout, versions and thread caps with every suite result. Do not create a third
  dependency architecture; the matrix is production `.venv` and the sanctioned `bayes-venv`.
- **Generator replay identity.** `design/generators/grid.py` and its hashed siblings feed the
  `rows_bb_v1` implementation digest. Do not edit them for performance or style without a fresh
  `tools/geometry/rows_bb_replay_parity.py --write-allowlist` run on an idle queue. Never manually
  whitelist a digest or bypass `_check_recipe`; the 2026-12-09 adjudication reverted a report-only
  grid change that had orphaned 32 saved designs.
- **Never** use `-n auto`, drop the thread caps, or run two full suites at once. Only one full
  suite runs machine-wide, regardless of how many agents are active.
- GPU/mesher checkpoints are unchanged and stay out of both offline modes: `pytest -m "gpu"` runs
  in its own terminal, and every unattended GPU job keeps `HORNLAB_GPU_LOCK=refuse`.
- A change to shared core (`hornlab_search/types.py`, `config.py`, `search/evaluate.py`,
  `search/cma*`, `dataset/record.py`, `objective/**`), `examples/**`, `pyproject.toml`,
  `TOOLCHAIN.md`, CI config, `tests/conftest.py` or `tests/fixtures/**` always needs `--full`;
  `--mapped` prints `FULL` for those.
- Mapping, targets and the full-suite fallback rule:
  `docs/guides/TEST_TARGETING_2026-12-01.md`. **Pending owner sign-off:** the 2026-12-01 amendment
  in that guide would make targeted tests the sufficient gate for ordinary commits and
  development-branch pushes, with complete validation still mandatory before `main`. Until it is
  signed, treat it as guidance, not policy.

## The 8 hard rules (verbatim from `docs/plan/00_ORCHESTRATOR.md`)

> **Owner amendment 2026-10-24 to rule 1:** never hand-edit the installed copies in `.venv`; changes to Magnus's packages (Python or Julia) are allowed through our pinned forks, following `docs/guides/FORKS.md` (branch, commit, install by SHA, pin in `pyproject.toml` + `TOOLCHAIN.md`, validate before data counts). Rule 2 still means no new solver/mesher from scratch.

1. **Never modify any installed HornLab, Boundary Lab, BEAT or Julia file** (see the 2026-10-24 amendment above: change packages through our forks, never `.venv`). If one looks broken, write it into `NOTES_FOR_SENIOR.md` and stop that line of work.
2. **Never write a BEM solver, FEM solver, mesher, gmsh writer, Green's function, or plotting library.** All five exist in the stack. If you are writing one, you are off plan.
3. **Never invent a parameter name, a config key, a tag number, or a unit.** They come from the mesher's and solver's own schemas, reproduced in `01_CONTRACTS.md`. If you need one that is not there, it is a contract gap: `NOTES_FOR_SENIOR.md`, then stop.
4. **Never change a frozen contract.** `01_CONTRACTS.md` is frozen.
5. **Only create or edit files your task file says you own.**
6. **Paste real terminal output.** Not a summary. A checkpoint without pasted bytes is not done.
7. **Never loosen a tolerance, skip a test, add `pytest.mark.skip`, or widen an assertion to make something pass.** A reported failure is useful. A weakened passing test is a trap that costs days.
8. **Blocked twice on the same error: stop.** Append a dated block to `NOTES_FOR_SENIOR.md` and report. Do not improvise an architecture.

