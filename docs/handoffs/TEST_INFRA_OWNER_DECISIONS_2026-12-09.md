# Test-infrastructure owner decisions — 2026-12-09

**Status:** decision record + implementation notes for the collaborator handoff. HEAD at the time
of writing: `a0d75877`. A live GPU night (`runs/nights/reseed_home_2026-12-08.yaml`) and the GUI
were running; every check below is CPU-only and focused, with the five thread caps.

**Evidence base**

- `runs/junit/final_2026-12-02.xml` — pre-remediation inventory: 6928 cases, 73 bad, 39 skipped,
  6816 passed.
- `runs/junit/integrated_2026-12-02.xml` — first integrated run on the sanctioned `bayes-venv`:
  507.3 s, 7043 cases, 5 bad, 45 skipped, 6993 passed, exit 1. All 73 original IDs removed;
  the five new IDs were `tests/test_rolled_family_workers.py`, failing only because that
  interpreter lacks `ribs`.
- `runs/junit/rolled_failure_traces.txt` — `ModuleNotFoundError: No module named 'ribs'`.
- `runs/junit/ribs_dryrun_report.json` — `pip install --dry-run ribs==0.12.0` inside `bayes-venv`.
- `runs/junit/failure_traces.txt` — serial reproduction of the 20 non-BoTorch failures.
- `docs/archive/2026-12/TEST_FAILURES_HANDOFF_2026-12-02.md` — the corrected 73-case inventory
  (62 BoTorch-capability + 11 other; `test_studies_metric_recovery` = 5, not 6), closed
  2026-12-09.

## Decisions

### D1 — Interpreter matrix (owner decision required)

**Finding.** The two existing interpreters are complementary: the production `.venv` has
`ribs 0.12.0`/`numba 0.68.0` but no BoTorch; `oc-wt/bo-study/bayes-venv` has
`torch 2.14.1+cpu`, `botorch 0.18.1`, `gpytorch 1.15.2`, but no `ribs`.

**Research.** `ribs 0.12.0` is a pure-Python wheel (`py3-none-any`, Python >= 3.10). Its `numba`
dependency (0.68.x) supports Python 3.10-3.15 and NumPy 2.0-2.6; `numba 0.67.0` added NumPy 2.5
support (numba release notes). The `bayes-venv` dry-run (`pip --dry-run`, no install) reported
only additive packages — `ribs`, `numba 0.68.1`, `llvmlite 0.50`, `pandas 3.1.2`,
`numpy-groupies`, `array-api-compat`, `sortedcontainers` — with **no numpy/scipy/torch change**.

**Recommendation.** Keep `.venv` as the production/GUI/CMA interpreter and `bayes-venv` as the
BoTorch interpreter. For a single full-suite interpreter, either:

```powershell
# owner action, additive and reversible; no core upgrade per the dry-run
C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe -m pip install ribs==0.12.0
# or rebuild a validation env from the canonical checkout with both existing extras
py -3.12 -m venv .venv-validate
.venv-validate\Scripts\python.exe -m pip install -e ".[bayes,qd,dev]"
```

Do **not** add a third dependency architecture: `[bayes]` and `[qd]` already exist and are the
sanctioned extras. Until the owner provisions one interpreter, report two complementary lanes:
main `.venv` for qd/mesher coverage, `bayes-venv` for real BoTorch coverage. A green suite is not
claimed from either lane alone.

**Test-side hardening applied:** `tests/test_rolled_family_workers.py` now uses the repository's
standard `pytest.importorskip("ribs")` gate for the QD branches only (the plain CMA case still
runs without `[qd]`). This is an environment gate, not a hidden failure: the QD tests still run in
the main `.venv`, and the module no longer fails on a bayes-only interpreter.

### D2 — UTF-8 BOM in `hornlab_search/search/evaluate.py` (fixed)

The file carried a UTF-8 BOM. `ast.parse` over plain UTF-8 silently dropped the whole module from
`tools/analysis/cache_producer_audit.py`, which is why `search/evaluate.py::_compute` was missing
from the producer inventory; `tools/agent/git_gate.py::bom_problems` also refuses a BOM'd `.py` on
push. Removed only the three BOM bytes; code unchanged. Cache-audit tests re-run.

### D3 — v8 diagnostic `oa_excess_raw` (fixed)

v8 declared `V8_DIAGNOSTIC_KEYS = V7_DIAGNOSTIC_KEYS`, inheriting the H12 `oa_excess_raw` key from
v7 (commit `4db14538`, v7-only opt-in). v8 has no H12 knob, so the key was always
`NAN_TERM_FILL` — a diagnostic v8 cannot measure. v8 is not registered in
`SUPPORTED_OBJECTIVE_VERSIONS`, so no durable v8 rows exist. `oa_excess_raw` is excluded from the
v8 diagnostic block; the "v4 minus load plus extras" weighted invariant and the no-default-change
invariant are preserved and asserted. v7 is unchanged.

### D4 — Real metric package dependency pins (documented, not relaxed)

`prepare_real_metric_package` refuses any dependency pin that is not a 40-hex git SHA or 64-hex
sha256; `collect_lib_shas()` returns `"unknown"` for an absent optional package such as
`hornlab_bempp_bem` without `[crosscheck]`. **Do not** silently filter absent pins: a package must
not later execute on a lane whose library was unpinned. The refusal now names the offending
library and the remedy (install `[crosscheck]` or pass explicit `dependency_pins`). Real package
preparation is an owner-run workflow; the hermetic canary test injects deterministic pins through
the documented seam.

### D5 — Solve-design cancellation (wired)

`StudySolveDesignJobs.cancel()` already existed and is ledger-only (never signals the child; the
verify child owns the GPU lane). The server's study cancel branch routed every `job_id` to the CPU
bridge, so `solve_design` jobs were unreachable. The route now resolves the correct bridge and
keeps the CPU path unchanged; duplicate cancel is idempotent and unknown jobs are typed refusals.
No `terminate()`/kill is added for solve jobs.

### D6 — Cross-row distance memory (fixed)

`design/generators/grid.py::_cross_row_min_distance` built a full `N x N x 3` temporary
(~1.07 GB at N=6664) twice per `directional_parent_v1` config. It is report-only. The exact same
minimum is now computed blockwise over rows, bounding peak memory to O(chunk * N); no
approximation, tolerance or semantic change.

### D7 — Native test category / CI (policy retained)

Meshing/CAD/real-solve tests carry the `native` marker and are deselected from the standard
offline suite (`-m "... and not native"`), still runnable with `-m native`. No native CI job is
added: it needs dependency approval and would duplicate the existing install. The standard offline
suite does not pay `list_configs`'s cold seed gate because its repository-facing GUI tests use
temporary repos; the cost remains in the `native` category and is reported there.

### D8 — Hermeticity (resolved by committed fixtures)

The five modules previously flagged for unguarded `runs/` reads are covered by the committed
`tests/fixtures/runs_minimal` bundle installed by the root `conftest.py` (hash-locked
`MANIFEST.tsv`). No new gates were needed; a clean clone gets the minimal files without
overwriting a real run directory.

## Verification commands

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"
$env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
# focused (production interpreter)
.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q <focused files>
# integrated offline lane (choose the interpreter that has the extra you are validating)
<interpreter> -m pytest -m "not slow and not gpu and not crosscheck and not native" `
    -n 6 --dist loadscope -p no:cacheprovider --junitxml=runs/junit/<name>.xml -q
```

## Remaining owner actions

1. Choose D1: install `ribs==0.12.0` into `bayes-venv`, or keep two complementary validation lanes.
2. Keep `[crosscheck]` or explicit `dependency_pins` for any real metric-package preparation.
3. Do not merge on a green claim while the chosen lane is unprovisioned; paste the interpreter and
   counters next to every suite result.

## 2026-12-09 adjudication update (P0 + D1-D4)

### P0 — generator identity (ACTUAL REGRESSION; REVERTED)
- `23ccca8b` changed `grid.py`'s report-only `_cross_row_min_distance`, which is one of the files hashed by `cd_backbone_rows_family.implementation_digest()`. The digest moved `3c0e0079…` → `e339ec0a…`; `accepted_digests()` no longer contained `3c0e…`.
- Inventory of `rows_bb_v1` designs in `runs/` (1117 total): 871 at `3ce85c42…` (parity-backed), 14 at `344c386e…` (parity-backed), **32 at `3c0e0079…` (orphaned by this change)**, and 200 at `d6fb8c3a…` (pre-existing `beak_v1` parent-rows gap, present before this pass).
- Action: restored `hornlab_search/design/generators/grid.py` from `a0d75877`; current digest is again `3c0e0079…` and accepted. No fingerprint was whitelisted and no provenance check was weakened. The 195 historical parity designs remain accepted.
- Re-application condition: a fresh `tools/geometry/rows_bb_replay_parity.py --write-allowlist` run on an idle queue proving every saved `3c0e…` design still rebuilds byte-identically under the optimised code. The running `home_extension` night makes that impossible now.

### D1 — interpreter architecture (NO INSTALL)
- Production `.venv` unchanged: numpy 2.5.4, scipy 1.18.1, torch 2.14.1+cpu, numba 0.68.0, llvmlite 0.50.0, ribs 0.12.0, cma 4.5.0.
- Sanctioned `bayes-venv`: Python 3.12.10, numpy 2.5.4, scipy 1.18.1, torch 2.14.1+cpu, botorch 0.18.1, gpytorch 1.15.2, linear_operator 0.6.1, cma 4.5.0; no numba/ribs. Import provenance verified to the canonical checkout.
- Dry-run default would add `numba 0.68.1`; production parity prefers **`numba 0.68.0`** (both support Python 3.12 / NumPy 2.5). Pinned additive set: ribs 0.12.0, numba 0.68.0, llvmlite 0.50.0, pandas 3.1.2, numpy-groupies 0.17.0, sortedcontainers 2.4.0, array-api-compat 1.16.0.
- Wheel SHA-256 captured in `runs/junit/wheels_2026-12-09/` (ribs `ed2b7d0a…`), numba 0.68.1 comparison wheel in `runs/junit/wheels_compare_2026-12-09/`. Pre-install freeze: `runs/junit/bayes_inventory_pre_2026-12-09.txt`; pre-verifier report: `runs/junit/validation_env_bayes_pre_2026-12-09.json`.
- Backend/thread capture: `runs/junit/backend_bayes_2026-12-09.txt` (numpy/scipy SciPy-OpenBLAS, torch CPU, one thread under the caps).
- Rollback: no install occurred, so rollback is no-op. If later approved, the recorded pre-install freeze plus a targeted uninstall of the seven additive packages restores the current environment; no core package is upgraded.
- No third environment, no backend selection change, no automatic optimizer switch.

### D2 — capability lanes (IMPLEMENTED)
- `tests/conftest.py::optional_capability` + `tests/test_capability_gate.py`: reduced lane (env unset) skips with the capability name; required lane (`HORNLAB_REQUIRE_CAPABILITIES=1`) **fails** with a typed message. The five QD tests use this helper.
- Measured: `bayes-venv` reduced lane = 5 skips, exit 0; required lane = 5 failures, exit 1; main `.venv` = all pass.

### D3 — scientific provenance (VERIFIED)
- `tests/test_metric_policy_provenance.py`: the 2026-11-12 evidence payloads self-verify from their own bytes; a frozen v4 policy with a stale `scalar_v8` digest still measures identically; tampered bytes with an old wrapper hash return typed `capability_missing` (not an exception).
- v8 diagnostic: `oa_excess_raw` removed from v8 (unregistered, no H12 knob); v7 unchanged; `tests/test_objective_v8.py` green.
- BOM: `search/evaluate.py` differs from `HEAD~` only by the three BOM bytes (`old[3:] == new`); cache audit and package pin tests green.

### D4 — integration (TARGETED VERIFIED; unified suite pending)
- Targeted set green (141 passed, exit 0): solve-design cancel + safety guard, corridor caption, metric-policy provenance, objective v8, cache audit, package pin refusal, capability gate, grid family, replay allowlist, rolled workers.
- Complete offline production-lane suite and native category are recorded in the next CONTINUITY entry; native execution remains separately authorised and queue-idle gated.