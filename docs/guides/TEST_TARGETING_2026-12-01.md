# Test targeting, one full-suite lock, and hermeticity findings (2026-12-01)

**Status:** guidance + DRAFT owner amendment. Nothing under `tests/`, `.github/` or the git hooks was
changed. `tools/agent/test_runner.py` is new; this document is its contract.
**Scope:** how an ordinary change is validated, how the complete offline suite is serialised,
which changed paths still force the complete suite, which work belongs to the separate `native`
category, and what the tests silently depend on today (gitignored data, machine-local checkouts,
external installs).
**Owner direction 2026-12-01:** meshing / native-build / CAD / real-solve work is a separate test
category selected by the `native` marker. It is deselected from the standard offline suite, never
deleted or skipped, and still runs separately before checkpoints/releases (section 2).

Related: `docs/research/TEST_SUITE_EFFICIENCY_2026-11-12.md`,
`docs/research/TEST_SUITE_OPTIMIZATION_2026-11-13.md` (both carry a 2026-12-01 reconciliation
appendix), `AGENTS.md` "Tests", `CONTRIBUTING.md` "Tests".

---

## 1. The runner

One stdlib-only entry point. It wraps the canonical pytest selection; it does not change markers,
paths or timeouts.

```powershell
.venv\Scripts\python.exe tools/agent/test_runner.py --help
.venv\Scripts\python.exe tools/agent/test_runner.py --target list
.venv\Scripts\python.exe tools/agent/test_runner.py --target core --dry-run
.venv\Scripts\python.exe tools/agent/test_runner.py --target native --dry-run
.venv\Scripts\python.exe tools/agent/test_runner.py --full --dry-run
.venv\Scripts\python.exe tools/agent/test_runner.py --full
git diff --name-only | .venv\Scripts\python.exe tools/agent/test_runner.py --mapped
.venv\Scripts\python.exe tools/agent/test_runner.py --lock-status
```

Every mode sets the thread caps (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`,
`MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `VECLIB_MAXIMUM_THREADS=1`). Dropping them inflates
the parallel suite ~1.8x (measured 2026-11-13). `--dry-run` prints the exact argv and env, runs
nothing, creates nothing, and still refuses a held `--full` lock.

| Mode | pytest shape | When |
|---|---|---|
| `--target NAME` | offline selection `not slow and not gpu and not crosscheck and not native`, serial by default; explicit `--workers 2..4` adds `-n N --dist loadscope`, `--durations=10`, named files | every edit, every ordinary commit |
| `--target native` | `-m "native"`, **no `-n`**, `--durations=10`, marker-selected | meshing/CAD/real-solve diagnosis and checkpoints (separate category) |
| `--full` | offline selection, `-n 6 --dist loadscope`, `--durations=25`, JUnit XML in `runs/junit/`, exclusive lock | once per merge batch, before `main`; before checkpoints |
| `--mapped` | no pytest; prints test files, `NATIVE` or `FULL`, and the exact command | deciding which of the above applies |

Offline targeted and mapped selections accept `--workers 1..4`; native remains serial. A parallel
target refuses a live full-suite holder (dry-run reports it without running). Mapped FULL prints the
locking runner command, with six workers by default or the explicitly requested full worker count.

`--full` takes `runs/.locks/test_runner_full.lock` (gitignored). A second `--full`, including a
`--dry-run` refusal check, exits **3** while the holder PID is alive. A lock whose PID is gone (or
older than 8 h) is stale and is reclaimed with a printed note. `--force` overrides a live lock and
is owner-only: use it only after verifying the other process is dead.

Exit codes: `0` pass/dry-run/mapping, `1` pytest failure (pytest's 1-5 is passed through), `3` lock
refused, `2` usage error.

Targets (files overlap; the sum exceeds the 610 test modules):

| Target | Files | Covers |
|---|---:|---|
| `core` | 56 | config, contracts, dataset, targets, metrics, objective, brief replay |
| `gui` | 98 | GUI server/data, reports, explorer, b8 bounded-GUI, `tests/system` GUI + hardware |
| `mesh` | 63 | **fast** mesh units: adapters, pins, design generators, mounting (not native meshing) |
| `search` | 126 | search pipeline, CMA/BO, solve workers, campaigns, studies, surrogate |
| `research` | 107 | analysis/geometry/bench tools, directional lanes, acoustic fields, agent tooling |
| `native` | marker | meshing / CAD / native-build / real solves; selected by `-m native`, never by path |

`tests/system` is split by file name (`test_gui_*` in `gui`); a change to
`hornlab_search/system/` maps to the `gui` target because the system store is consumed by the GUI
and hardware tests. Every file target applies the offline marker selection on top of the file list,
so tests inside those files that carry `native` (or `gpu`/`crosscheck`) are deselected — that is
what makes `mesh` the fast-unit slice rather than a meshing run.

### The `native` category (owner direction 2026-12-01)

Real meshing, CAD/native-build and real-solve tests carry the `native` marker in
`tests/conftest.py`. They are **deselected** from every offline mode above, never deleted, never
permanently skipped, and no assertion is relaxed. The automatic rule marks every test carrying a
`requires_mesher` / `requires_beat` / `requires_bempp` / `requires_build123d` / `requires_ribs` gate,
plus three ungated real-work modules listed in `tests/conftest.py::_NATIVE_MODULES`:
`test_gui_preview_shape.py`, `test_gui_bridge_preview.py` and `test_gui_sandbox_explore.py` (the
last one calls `list_configs(ROOT)`, whose honest seed gate materialises every generator seed).

Exact commands:

```powershell
# the standard complete offline suite (merge gate): native is excluded
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" `
    -n 6 --dist loadscope -p no:cacheprovider
# the native category: run separately, serial, same thread caps
.venv\Scripts\python.exe -m pytest -m "native" -p no:cacheprovider
```

`--target native` runs the second command with the caps and `--durations=10`. Run it when
diagnosing meshing/CAD/solve areas and **before any checkpoint or release**; paste its counts next
to the offline counts. This supersedes the 2026-11-13 "everything in one fast lane / no `slow`
profile" decision: 2026-12-01 owner direction is that native work is a separate category. The `slow`
marker remains legacy; `native` is the category, not a skip.

### Interpreter matrix (2026-12-09)

The suite is only green relative to an interpreter. Name the interpreter and its extras in every
report. The two sanctioned environments are complementary:

| Interpreter | Has | Lacks | Use |
|---|---|---|---|
| `.venv/Scripts/python.exe` | production deps, mesher/CAD, `ribs` (`[qd]`) | BoTorch/GPyTorch | standard offline + `native` |
| `oc-wt/bo-study/bayes-venv/Scripts/python.exe` | `torch 2.14.1+cpu`, `botorch 0.18.1`, `gpytorch 1.15.2` | `ribs` | real metric/BoTorch tests |

`tests/test_rolled_family_workers.py` uses `pytest.importorskip("ribs")` on its QD branches, so a
bayes-only interpreter skips those five cases instead of failing; the main `.venv` still runs them.
To use one interpreter for both, install `ribs==0.12.0` into the bayes environment (additive only
per the recorded dry-run) or create a `.[bayes,qd,dev]` validation env. Exact commands and the
owner decision: `docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`.

`--mapped` prints `NATIVE` when the changed paths are native-only (`hornlab_search/mesh/**`,
`tools/cad/**`), and prints the native command plus the offline pipeline tests for real-solve code
(`hornlab_search/solve/**`). It still prints `FULL` for shared core and the other fallback paths.

---

## 2. Changed-path mapping (`--mapped`)

The mapping is deliberately conservative: a rule may return more tests than strictly needed, but
anything uncertain returns the **full suite**. It never returns a smaller set than the change's
subsystem. Rules are ordered; the first match wins. A changed *test* file is selected as itself,
but the offline marker selection still applies: if that file's tests are native-marked, the
targeted command collects none of them, so also run `--target native`.

| Changed path | Selected tests | Why |
|---|---|---|
| `tests/test_x.py` | that file | changed test file |
| `tests/conftest.py`, `tests/fixtures/**`, other helper under `tests/` | **FULL** | shared harness |
| `docs/**` except `docs/reference/` and the frozen plan | none | documentation only |
| `docs/reference/**`, `tools/gen_param_catalog.py` | `tests/test_param_catalog.py` | generated docs are byte-checked |
| `docs/plan/01_CONTRACTS.md` | **FULL** | frozen contract |
| `AGENTS.md`, `CONTRIBUTING.md`, `CLAUDE.md`, `README.md` | `tests/test_agent_tooling.py` | docs/skills checks |
| `pyproject.toml`, `TOOLCHAIN.md`, `.github/**` | **FULL** | selection/tooling config |
| `examples/**` | **FULL** | configs and briefs are shared fixtures for many modules |
| `hornlab_search/mesh/**`, `tools/cad/**` | **NATIVE** | meshing/native-build work; the offline gate cannot validate it |
| `hornlab_search/solve/**` | `search` target **+ NATIVE** | real solves live in the native category; offline fake-backend tests still run |
| `hornlab_search/geometry/**`, `design/**` | `mesh` target | fast geometry/generator units |
| `hornlab_search/search/**`, `bo/**`, `studies/**` | `search` target | search pipeline |
| `hornlab_search/gui/**`, `system/**` | `gui` target | GUI/hardware store |
| `hornlab_search/targets/**`, `metrics/**`, `dataset/**` (except `record.py`), `acoustic/**` | `core` target | leaf metric/config code |
| `tools/analysis/**`, `tools/bench/**`, `tools/geometry/**`, `tools/evidence/**` | `research` target | offline analysis lanes |
| `tools/agent/**` | `tests/test_agent_*.py` | agent tooling |
| `runs/**`, `dataset/**`, `dataset_cpu/**` | **FULL** (and these are uncommittable) | gitignored local data |
| anything else, unknown `tools/` or `hornlab_search/` path, path outside the checkout | **FULL** | conservative fallback |

### Full-suite fallback rule (normative)

`--full` is **required** when any changed path is:

1. `hornlab_search/types.py`, `hornlab_search/config.py`, `hornlab_search/dataset/record.py`,
   `hornlab_search/search/evaluate.py`, or any `hornlab_search/search/cma*.py` — the shared core
   named in the 2026-11-13 optimization plan;
2. anywhere under `hornlab_search/objective/**`;
3. `pyproject.toml`, `TOOLCHAIN.md`, `.github/**`, `tests/conftest.py`, `tests/fixtures/**`;
4. anywhere under `examples/**` or `docs/plan/01_CONTRACTS.md`;
5. unmapped by the table above, outside the checkout, or a path the runner prints as `FULL`.

Rule 1-2 also apply when the change looks trivial: those files are imported by nearly every module,
so a targeted set is not evidence of no regression. The mapping is a convenience for leaf changes,
never a replacement for the merge gate.

`--full` is the **standard complete offline suite** and excludes the native category. Native work is
validated by the separate `--target native` run (or `pytest -m "native"`), which remains mandatory
before a checkpoint or release and is run alongside the full suite for a merge batch that touches
native areas. Deselection is by marker; no test in the native category is deleted, permanently
skipped or weakened.

---

## 3. Hermeticity audit (2026-12-01, read-only)

Question: which tests depend on things a fresh clone does not have — gitignored `runs/`,
`system_runs/`, `dataset/`, other worktrees, absolute owner paths, or optional installs — and do
they skip cleanly? Findings below were read statically; no suite was launched in this pass because
two full suites were already running on the box.

### 3.1 Hard dependencies on gitignored `runs/` (fail, not skip, in a clean clone)

| Location | Dependency | Effect |
|---|---|---|
| `tests/test_driver_catalog.py:35-39`, `:323` | `runs/20261125T131111Z-verify-1f727a/designs/aaccb6c1b730/response.npz` | `assert H065_RESPONSE.is_file()` fails on any checkout without the owner's run |
| `tests/test_metrics_loading.py:41-44`, `:449-450` | same h065 response | same hard assertion; module docstring says nothing is skipped |
| `tests/test_loading_policy.py:54`, `:99-104` | `runs/20261125T131111Z-verify-1f727a/config.yaml` plus run rows | module-scope `rows` fixture reads runs/ before any test can skip |
| `tests/test_mesh_source_cap.py:36-40`, `:155-215`, `:304-310` | `runs/20261119T090559Z-screen-9b8767`, `runs/source_sensitivity/ss_crowex_auto` | several tests read `config.yaml`/`search.ndjson`/`mesh.msh` unconditionally |
| `tests/test_mesh_source_cap_native.py:58-60`, `:141-160`, `:227-245` | `runs/20261119T081214Z-screen-8470bd`, `runs/source_sensitivity2/*` | same |

These are the only *unconditional* gitignored-data reads found. They are a genuine hermeticity gap:
CI (or a fresh clone) cannot run the modules, and nothing marks them. The fix is a
`requires_local_path(...)` gate (the helper already exists at `tests/conftest.py:72`), but that
edits another lane's files, so it is reported here for the orchestrator, not applied.

### 3.2 Gitignored data that skips cleanly (fine, but coverage is local-only)

Skip-gated and therefore safe to run anywhere:
`tests/test_brief_truth_replay.py:41-55`, `tests/test_directional_multiparent.py:30-32,81-144`,
`tests/test_directional_throat_v2.py:25-26,86,303-349`,
`tests/test_directional_sculpt_throat_bank.py:15,91`,
`tests/test_mesh_throat_check.py:58-61`, `tests/test_metrics_loudness.py:72-75`,
`tests/test_metrics_pattern_quality.py:385-390,440`, `tests/test_studies_metric_worker.py:46-62`,
`tests/system/test_stage_plan.py:37-41,167,441`, `tests/system/test_gui_hw_stage.py:252,342`,
`tests/system/test_reference_cli.py:41,514-540`, `tests/system/test_assemble.py:61-62`.
Nothing is weakened: on the owner's machine the full assertion runs; elsewhere the fact is absent.

### 3.3 Machine-specific paths baked into tests and tools

| Location | Finding |
|---|---|
| `tests/system/test_assemble.py:19` | `Path(r"C:/Users/hunte/Hrns/hornlab-search/runs/...")` — absolute owner checkout; skip guard at `:61` keeps it green, but the test cannot obey a moved checkout |
| `tests/system/test_bl_stage.py:25`, `test_boundarylab_geometry.py:218`, `test_boundarylab_probe.py:122`, `test_motor_map.py:25`, `test_reference_cli.py:40` | `C:/Users/hunte/Github/boundary-lab` as the real BL root (env-gated or skip-on-missing) |
| `tests/test_bo_metric_model.py:8-9`, `tests/test_bo_metric_propose.py:7-8`, `tests/test_bo_model.py:7` | run instructions hardcode `oc-wt/bo-study/bayes-venv` and `hornfab-metric-bo-wt`; the modules themselves `importorskip`, but the documented command is stale in the canonical tree |
| `tests/system/test_gui_hw_new.py:59`, `tests/system/test_gui_hw_screen.py:44-45` | `REPO.parent / "hornlab-woofer-system-wt" / "system_runs"` — sibling-worktree store; skip-safe, cross-tree dependency |
| `hornlab_search/system/boundarylab/probe.py:446` | probes `C:/Program Files` and `C:/Program Files (x86)` for a Boundary Lab install (guarded by `is_dir`; Windows-specific discovery, sample data is found on other OSes by the other roots) |
| `tools/agent/repo_health.py:32` | `CANONICAL = Path("C:/Users/hunte/Hrns/hornlab-search")` — the "canonical checkout" check can never pass on any other machine; advisory only |
| `tools/gui/browser_check.py:16` | absolute `Python313\python.exe` in the documented invocation of a manual script |

False positives worth recording so they are not "fixed" later: `tests/test_solve_worker.py:309`,
`tests/test_search_hygiene.py:23,36` and `tests/test_cli_pin_urls.py:23` contain `/home/...` and
`C:/Users/x/...` only as parser/matcher literals; they touch no local data.

### 3.4 External installs

- `tests/conftest.py:47-60` gates `hornlab_mesher`, `hornlab_beat_bem`, `hornlab_bempp_bem`,
  `build123d`, `ribs`; `:62-68` gates Windows-only pinned geometry. The gates are environment
  facts, not weakened asserts, but they mean "local full suite" and "CI suite" do not run the same
  tests (the 2026-11-13 review measured 34 % of local test time behind these gates). Under the
  2026-12-01 amendment these tests also carry the `native` marker, so the standard offline suite
  deselects them on every machine; the dependency gate still skips when the install is absent.
- `tests/test_bo_metric_model.py`, `test_bo_metric_propose.py`, `test_bo_model.py` skip without the
  isolated bayes venv (`importorskip` torch/gpytorch/botorch/linear_operator). The bayes coverage
  gap noted in the 2026-11-13 plan (section 7 item 5) is still open.
- No test was found that imports an installed HornLab/BEAT package at module import without a gate.

### 3.5 What this audit does *not* cover

Runtime confirmation of the hard cases above (not launched: two full suites were running). The
recommended follow-up is a throwaway environment without `runs/`, `system_runs/` and the optional
installs, then `--target core`, `--target mesh`, `--target research` to collect the actual fail/skip
counts per module. That run is another lane's call because resolving 3.1 edits files this pass does
not own.

---

## 4. Owner amendment (DRAFT — not in force)

The `native` category itself is already recorded in `AGENTS.md` (owner amendment 2026-12-01). The
draft below is the broader targeted-vs-complete workflow amendment and is not yet in force; it
incorporates the native category separation. Proposed text for `AGENTS.md` / `CONTRIBUTING.md`,
ready to paste after owner sign-off:

> **Owner amendment 2026-12-01 — targeted tests for ordinary work, complete validation before
> `main`.**
>
> Targeted tests are a sufficient gate for ordinary commits and development-branch pushes. A full
> local test suite is not required per commit, per push or per lane merge. Targeted and offline
> validation use the standard offline selection, `-m "not slow and not gpu and not crosscheck and
> not native"`; the `native` category (meshing / CAD / native-build / real solves) is excluded from
> that selection by marker, not deleted or skipped.
>
> Complete validation remains mandatory, once per merge batch, before a branch is merged into
> `main` (or into `hornfab-all-*`), and before any checkpoint or release claim: the standard full
> offline suite — `tools/agent/test_runner.py --full`, i.e. the selection above with
> `-n 6 --dist loadscope` and the thread caps — green on the final tree, **plus** the native
> category run separately (`tools/agent/test_runner.py --target native`, i.e. `pytest -m "native"`)
> for any merge batch that touches meshing/CAD/solve work and before every checkpoint or release.
> Both sets of counts are pasted.
>
> This amendment does not weaken any test, marker, tolerance or assertion, does not delete or
> permanently skip any native test, does not change the push rule (`docs/CONTINUITY.md` and
> `docs/ISSUES.md` on every push), and does not make CI optional. It separates test categories and
> stops ordinary commits and development pushes from paying for a full local suite that CI already
> runs.

Until the owner signs it, `CONTRIBUTING.md` labels the practice as pending; the runner and the
mapping are usable either way.

---

## 5. Validation of this pass

Commands and outcomes are recorded in the handoff for this pass. In short: `--help` exits 0;
`--target list` shows five file targets plus the marker-selected `native`; `--target core
--dry-run`, `--target native --dry-run` and `--full --dry-run` print the exact argv without running
pytest; a held lock made a second `--full --dry-run` exit 3; `--mapped` returned NATIVE for
mesh/CAD-only changes, search tests + NATIVE for solve code, FULL for shared core/tooling/contract/
outside paths, and file lists for leaf paths. No pytest process was started by this pass, by design
(two full suites were running).
