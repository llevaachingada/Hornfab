# Small defects (plan §G) — worker G, 2026-12-08

Worktree `C:/Users/hunte/Hrns/hornfab-build-lane`. No GPU, no Julia, no solver, no mesher.
The worktree has no `.venv`; every command below ran with the canonical checkout's interpreter
(`C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe`, Python 3.12) from the worktree
root, with `OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=NUMEXPR_NUM_THREADS=VECLIB_MAXIMUM_THREADS=1`.
Changes are uncommitted for the orchestrator.

Summary: 5/5 confirmed, 5/5 fixed with focused tests. Only item 2 touches numerics, and only the
opt-in `search.surrogate: lq` path; the default CMA is bit-identical (hash below).

---

## 1. Evidence runs keyed on the config name only

**Confirmed: yes, with a correction to the wording.** There is no run *lookup* by config name in
`space_card.py`/`links.py`: `--run` is an explicit path. The defect is that nothing keyed the
evidence at all, and `_common.run_meta()` reported `brief` as `run.json`'s `config_name`. So a run
under another brief with the same config name looked like the card's own task and its walls/links
were attached to that card (`tools/analysis/optimizer_evidence.py::_space_card_section` also hands
`run_paths[0]` to every `--config`).

**Files:** `tools/analysis/_common.py` (`run_meta` now records `brief` = `config.brief.name`,
plus `config_name`/`brief_name`; new `run_identity()`), `tools/analysis/links.py` (payload carries
`identity = {config_name, brief, objective_version}`), `tools/analysis/space_card.py`
(`_card_identity`, `_identity_mismatch`, `_evidence_mismatch`; `card_for` refuses a mismatched run
with `data.note` instead of reusing it).

**Test:** `tests/test_tools_analysis_space_card_identity.py`
(`test_run_identity_carries_the_brief_not_the_config_name`,
`test_space_card_refuses_evidence_from_another_brief`,
`test_card_for_skips_a_run_under_another_brief`): two runs, same config name, briefs `brief_a` /
`brief_b`; identities differ, the card for `brief_a` refuses `brief_b`'s run.
A legacy run that recorded no brief keeps the pre-existing config-name fallback (documented, not
inferred); a known name/brief/objective-version difference is a refusal.

**Command / exit:**
`pytest tests/test_tools_analysis_space_card_identity.py tests/test_tools_analysis_links.py tests/test_tools_analysis_space_card_data_agrees.py tests/test_space_card_data_agreement.py -q` → **0** (39 passed).

**Reader-visible change:** `run_meta()["brief"]` is now the real brief name where recorded (it used
to be the config name). `ab_compare`/`convergence`/`fidelity` therefore compare/print the brief, not
the config.

## 2. A refused shape enters the quadratic model as J = 1000 (`surrogate: lq`)

**Confirmed: yes.** `_eval_one` returned `run_one(...).objective`, and pycma's
`SurrogatePopulation` feeds every true value to `model.add_data_row`, including the flat
`PENALTY_FAILED`/`PENALTY_INVALID` = 1000. Probe on the smoke config with an always-refusing box,
14 draws: 14 rows, all objective `1000.0`, `run.json` `surrogate.model_size = 10` (every true
evaluation was a penalty). The model-seeding loop already skipped `obj >= PENALTY_FAILED`; the
in-loop path did not.

**Files:** `hornlab_search/search/cma.py` (`_penalty_free_model()`: an `LQModel` whose
`add_data_row` drops non-finite/`>= PENALTY_FAILED` values; used only by the lq branch). The flat
penalty still reaches `es.tell` (B.4 termination semantics unchanged).

**Test:** `tests/test_search_surrogate_lq.py::test_lq_model_never_learns_a_refusal_penalty` and
`::test_lq_search_excludes_refused_candidates_from_the_model` (all-refusing box: all rows 1000,
`true_evaluations >= 1`, `model_size == 0`). The integration test **fails on the pre-change code**
(`assert 10 == 0`) and passes after.

**Default CMA bit-identity:** fixed-seed smoke config + the analytic objective stub from
`tests/test_cma_covariance.py`, budget 25, hashed `{best, evaluations, non_cached, failures, stop,
cma_covariance.C, cma_seed}`. Before the change **and** after:
`best_hash de52e25c759f`, `sha256 d1d75bc73c0d990d669609630301dd4cd396000c382cbbba6fe3c8fdff9cb306`.
(The same script printed this twice before the edit, so it is deterministic.)

**Command / exit:** `pytest tests/test_cma_covariance.py tests/test_search_surrogate_lq.py -q` →
**0** (12 passed).

**Reader-visible change:** in a lq run, refusal/failure rows no longer shape the surrogate; a run
with many refusals may evaluate slightly more true candidates (the model has fewer rows), still
bounded by the same budget. Default CMA (`surrogate` absent) is untouched.

## 3. A 7.7 dB on-axis notch passes the 60 dB null guard

**Confirmed: yes.** `_normalized_directivity` refused only when an on-axis skirt sample was
`band_max - 60 dB`. Synthetic probe (61 samples, on-axis 1.0 with one sample 7.7 dB down, off-axis
flat 0.5): `status MEASURED`, `on_axis_null.detected False`, and at the notch the off-axis level is
divided by the notch, so it reads 7.7 dB louder than the true `-6.02 dB` directivity (a gain where
the design has none).

**Files:** `hornlab_search/system/crossover_study.py` (`ON_AXIS_NOTCH_DIP_DB = NULL_LOCAL_DIP_DB`
(6.0); `_on_axis_notches()` flags a skirt sample >= 6 dB below both stored neighbours, which is the
module's existing local-dip rule; the normalized transition is refused with
`DIRECTIVITY_ON_AXIS_NULL` and the notch frequencies/depths).

**Test:** `tests/system/test_crossover_metrics.py::
test_normalized_directivity_refuses_a_shallow_notch_as_the_axis_reference` (7.7 dB notch →
`UNAVAILABLE`, `DIRECTIVITY_ON_AXIS_NULL`, listed frequency and depth). Pre-change probe returned
`MEASURED` for the same case. The two recorded on-axis curves also contain a ~21 dB local dip at
632.5 Hz; their normalized directivity is now honestly refused (no test asserted it was measured).

**Command / exit:** `pytest tests/system/test_crossover_metrics.py tests/system/test_crossover_study.py -q` → **0**.

**Reader-visible change:** more `directivity_step_abs_db = UNAVAILABLE` / `DIRECTIVITY_ON_AXIS_NULL`
refusals; no ripple/ranking number is widened or loosened.

## 4. `pose.clearance_mm` is the required gap, not the achieved one

**Confirmed: yes.** `AssemblyPose.clearance_mm` was assigned the `clearance_mm` *argument* (the
policy requirement), while the measured distance lived only in `pose.clearance["min_distance_m"]`.
In the seated fixture both happened to be 3.0 mm, hiding the distinction.

**Files:** `hornlab_search/system/assembly_pose.py`: new
`achieved_clearance_mm: float | None` (= `collision report.min_distance_m * 1e3`, `None` when
unmeasured; a lower bound when `clearance["distance_exact"]` is false). `clearance_mm` keeps its
meaning for readers; `to_dict` writes both; `from_dict` tolerates old pose files without the new
field (it stays `None`). It is **not** added to `geometry_payload`, so `geometry_id` is unchanged.

**Test:** `tests/system/test_assembly_pose.py::test_required_and_achieved_clearance_are_distinct`:
derived minimum → required 3.0 / achieved 3.0; `dy=300` → required 3.0 / achieved 30.0; JSON
round-trip keeps both; a legacy dict without the field loads with `achieved_clearance_mm is None`.

**Command / exit:** `pytest tests/system/test_assembly_pose.py -q` → **0** (13 passed, 2 skipped:
the real full-domain mesh is not in this checkout; pre-existing `skipif`).

## 5. Byte-order marks

**Confirmed: yes.** Both named Python sources began with `EF BB BF` (and still do in `HEAD`).
That BOM is the historical blind spot documented in
`tools/analysis/cache_producer_audit.py:195-199` (a plain-UTF-8 `ast.parse` drops the file). The
JSON writers were already plain UTF-8, but several readers used plain `utf-8`, so a legacy BOM'd
file failed: `read_ndjson()` silently dropped the first row (`U+FEFF` before `{`), and `package.py`
demoted a BOM'd proposal/manifest to the default policy or raised.

**Files:** `hornlab_search/search/evaluate.py` and `hornlab_search/studies/package.py` — leading
BOM removed (sources now `"""`), JSON reads use `utf-8-sig` (`read_ndjson`, four `mesh_meta.json`
reads, the failure marker; `package._json_bytes()` for every artifact/manifest read). Writers are
unchanged: `json.dumps(...).encode("utf-8")` / `write_text(..., encoding="utf-8")`, no BOM.
**`hornlab_search/design/generators/_rolled_rect_terminal_v1.py` is untouched** (BOM still present):
its bytes are hashed into `rolled_terminal_family.implementation_digest()` and carried in stored
recipes, so stripping it would change every recipe digest. `package.py`'s own bytes are also in
`EXECUTION_CODE_FILES` code pins: packages prepared before this change pin the old hash and will
correctly refuse at `verify_package` ("execution code changed or is unpinned").

**Test:** `tests/test_json_utf8_bom.py`: no BOM on the two named sources; the digest-pinned
generator keeps its BOM; `read_ndjson` keeps the first row behind a BOM; `_grid_info` reads a
BOM'd `mesh_meta.json`; `_json_bytes` accepts a BOM; `canonical(...)` writes no BOM. Pre-change, the
source-byte and legacy-read assertions fail by construction (probe: `json.loads(b'\xef\xbb\xbf{...}'.
decode('utf-8'))` raises; `read_ndjson` lost row 1).

**Command / exit:** `pytest tests/test_json_utf8_bom.py -q` → **0** (7 passed).

---

## Validation runs (same thread caps; interpreter as above)

| command | result | exit |
|---|---|---|
| focused set: `tests/test_cma_covariance.py tests/test_search_surrogate_lq.py tests/test_json_utf8_bom.py tests/test_tools_analysis_space_card_identity.py tests/test_tools_analysis_links.py tests/test_tools_analysis_space_card_data_agrees.py tests/test_space_card_data_agreement.py tests/system/test_crossover_metrics.py tests/system/test_crossover_study.py tests/system/test_assembly_pose.py -m "not slow and not gpu and not crosscheck and not native"` | 123 tests, 0 failed, 2 skipped (real mesh absent) | 0 |
| `tests/test_cma_covariance.py` (the only `tests/test_cma*.py`) | 2 passed | 0 |
| `tests/test_tools_analysis*.py` (42 files) | 400 tests, 0 failed, 2 skipped (env-gated) | 0 |
| `tests/system/` (there is no `tests/test_system*.py`; system tests live here) | 807 tests, 0 failed, 29 skipped (gitignored stores / real-BL gates) | 0 |

Additional check, reported honestly: `tests/test_studies_package_metric_real.py` fails **11/11** in
this interpreter with `ModuleNotFoundError: No module named 'gpytorch'` before any package logic is
reached (`build_metric_model` → `fit_metric_model`); that optional BoTorch stack is not installed
here and the failure is independent of these edits. `tests/test_studies_package_b2.py` and
`tests/test_search_evaluate.py` pass.

Stop conditions encountered: none. No `objective/`, `bo/`, frozen contract or schema was changed.
