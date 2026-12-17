# RUNLOG — QD archive elite selection (CPU-only, 2026-12-16)

All commands run from `C:/Users/hunte/Hrns/hornlab-search` with BLAS/OMP threads 1 and the
project `.venv` unless noted. No GPU solve, no queue/lock/cache/index write, no git commit/push
performed by LRTH. Note: another active integration lane landed commits `02bfac15` (preserve
Dec 16 collaborator development snapshot) and `4639af7f` (recover HF research) during this work,
which snapshot-tracked the new QD files; LRTH did not run git add/commit/push. Other lanes'
dirty files were left untouched; only new additive modules, tests, evidence files and scratch
artifacts were written.

## 1. Focused tests

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"
.venv\Scripts\python.exe -m pytest tests\test_di_qd_portfolio.py -p no:cacheprovider --tb=short
```
Actual tail after audit repairs: `29 passed`; exit 0 (initial run 22 passed; seven
audit-regression tests added for partial geometry, mirror votes, known controls, symmetry
mismatch, exact-record symmetry guard, policy epsilon hash and loading/high-Re preference).

```powershell
.venv\Scripts\python.exe -m pytest tests\test_di_neighborhoods.py tests\test_geometry_record.py -p no:cacheprovider --tb=short
```
Actual tail: `17 passed in 2.90s`; exit 0.

No tolerance was loosened, no test skipped, no `pytest.mark.skip` added. Full-suite pass is
NOT claimed from these focused targets.

## 2. Census / raw screen / geometry / selection / replay

```powershell
.venv\Scripts\python.exe -m hornlab_search.design_intelligence.qd_portfolio --root . --out scratch/qd_archive_2026-12-16 census
```
Read-only consistent transaction on `runs/explorer/live.db`: revision 3210, content_sha
`cd7ce98a061dc810439591134c0d38ff178c79cc8171527c607673677e2e9e14`; 7,198 ledger rows;
`CENSUS.json` final sha256 `dacee29f30c4f6fb1559324a4f27b71a702537af21eadd30400c784027da322b`
(pre-refresh file was `17b40d9b…c9e`; policy hash refreshed from frozen ledger under final
policy, revision/content/ledger hashes unchanged).
Cohort denominators (context rows / acoustic-qualified): primary 36mm 80x50 g500 5,216 / 2,237;
25.4mm 80x50 g526f 150 / 18; g3d4a 31 / 2; g1a42 18 / 0; 36mm 80x60 g8886 75 / 50; g110dc 527 /
0 (research-only relabel flag); g856d 127 / 0; ge2bc 28 / 0; gdd18 5 / 0; 2-inch control 1,021 / 4.

```powershell
.venv\Scripts\python.exe -m hornlab_search.design_intelligence.qd_portfolio --root . --out scratch/qd_archive_2026-12-16 raw-screen
```
`RAW_SCREEN_PARITY.json`: rows 2,311; ok 2,311; failed 0; indexed-vs-raw W1 parity
max |Δmean| ≤1.4e-14, max |Δrms| ≤1.4e-14 (0.0 at 4 dp), within_tol 2,311, outside_tol 0;
seconds 0.7 (reused cached raw measurements; first full pass ~31 s). CENSUS policy hash was
refreshed from the frozen ledger under the final policy (`6b5ab955…1b4b5`; revision 3210 and
content/ledger hashes unchanged), after adding the selection envelope field.

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"
.venv\Scripts\python.exe -m hornlab_search.design_intelligence.qd_portfolio --root . --out scratch/qd_archive_2026-12-16 descriptors --workers 2
```
`DESCRIPTORS.json`: entries 2,311; status ok 2,267, error 44; reasons: 30
`record_error:GeneratorError:V5g saved recipe implementation/schema mismatch`, 14
`config_load: ConfigError: search.fitness ... got 'home_handoff_12k7_r1'` (x526f 2026-12-16
handoff1500 run `89bcef` siblings; recorded as typed refusal, not patched around);
descriptor_digest `209712c376a4ec9d53537f88167f8c946ecceade4c97e6bba944eb0ad19b1ce9`;
seconds 129.03 with reuse of earlier identical descriptors.

```powershell
.venv\Scripts\python.exe -m hornlab_search.design_intelligence.qd_portfolio --root . --out scratch/qd_archive_2026-12-16 select --limit 30
```
Selected 27 (25 primary 36mm/80x50 + 2 36mm/80x60 g8886; 3 slots unfilled; no weak fill).
`selection.json` sha256 after census-metadata patch
`49cea79edeb1538e8772340603767b808d2ea5b91424a4dc831441e42f82b840` (pre-patch select output
was `0243452234…bf4a`); policy sha256 `6b5ab9554bcf05de441db9373596b9cbbda62f644aa943dd5559387f92f1b4b5`.
Primary eval: median worst RMS 2.70°, best 1.82°, worst 4.65°, 0 redundant pairs, min pairwise
Dg 1.93, CVT-60 coverage 19/60. Raw top-25 baseline: median 1.88°, 231 redundant pairs, min
Dg 0.21. All 7,171 non-selected ledger rows carry a typed reason in `rejected_controls.json`;
`nearest_competitors.csv` has 162 competitor rows.

```powershell
.venv\Scripts\python.exe -m hornlab_search.design_intelligence.qd_portfolio --root . --out scratch/qd_archive_2026-12-16 replay
```
`raw_replay_parity.json` (after audit repair replaying all listed competitors): rows 111
(27 selected + 84 unique nearest competitors); selected 27, selected_ok 27, selected_failed
0; all raw W1 parities vs indexed match ≤1.4e-14; seconds 1.83. `selection.json` sha after
census-metadata patch `49cea79edeb1538e8772340603767b808d2ea5b91424a4dc831441e42f82b840`;
`selection.csv` unchanged sha `13825486…8687`.

```powershell
.venv\Scripts\python.exe -m hornlab_search.design_intelligence.qd_portfolio --root . --out scratch/qd_archive_2026-12-16 niches
```
Wrote `centroids_k60.npy`, `centroids_k60.json` (digest `f30d5ea6fd3408b506d3f87e3226fb57a870139a21db5ce2b9df0260d88a7fad`,
matches selection.cvt; `n_pool_items=2207`, `n_representatives=2200`), `niche_members.jsonl.gz`
(2,200 deduplicated representatives), `niche_fronts.json` (60 occupied cells; display cap 5,
full backing lists retained).

## 3. Atlas rendering / composition / visual inspection

```powershell
& "$env:LOCALAPPDATA\hornlab\vizenv\Scripts\python.exe" scratch\qd_archive_2026-12-16\atlas\render_iso.py
```
Result: `done 27 ok 27`; `render_manifest.json` 27 rows, 0 failures; each row has 3/4 iso,
front view and H/V center-section npz; existing `tools/render/render_views.py` used (off-screen
viewer only, no BEM solve).

```powershell
.venv\Scripts\python.exe scratch\qd_archive_2026-12-16\atlas\compose_atlas.py
```
Outputs: `00_overview.png`, `qd_portfolio_01..03_10horns.png` (4940x8151, 5.1–7.1 MB),
`qd_portfolio_01..06_5horns.png` (4940x4303, 1.6–3.7 MB), `qd_portfolio_01..06_5horns.jpg`
(3600x3136, 517–696 KB, all <735 KB), `ATLAS_MANIFEST.json` with `selection_sha256` = actual
selection.json bytes (`49cea79e…b840`) and separate `policy_sha256`. Uses stored `response.npz`
and `hornlab_plots._heatmap`; no re-mesh/solve.
Independent vision inspection (observer subagent): footer/metadata overlap after margin fix
**PASS**; overview labels **PASS**; sheet 06 padding fix applied (last regeneration) so
unfilled slots share row height and no slot-number contradiction. Throat inset text/metadata
are small by design; full values are in JSON/CSV.

## 4. Evidence files copied/updated

- `policy_v1.json` (frozen policy), `CENSUS.json`, `DESCRIPTORS.json`,
  `RAW_SCREEN_PARITY.json`, `raw_replay_parity.json`, `benchmark.json`, `selection.csv`,
  `nearest_competitors.csv`, `lineage_summary.json` (scratch source hashes in `MANIFEST.json`).
- Large machine data remain in `scratch/qd_archive_2026-12-16/` (census ledger, descriptors,
  raw screen, full selection.json with metrics/geometry, rejected_controls 3.36 MB, atlas).
- No old render/run/result was deleted or overwritten; `scratch/portfolio30_2026-12-16`
  remains untouched as the rejected-method baseline.
