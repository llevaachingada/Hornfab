# V2 RUNLOG — corrective wave commands/results (CPU-only)

Working root: `C:/Users/hunte/Hrns/hornlab-search`; `.venv\Scripts\python.exe`; BLAS/OMP
threads 1; no GPU, queue, lock or git mutation performed by this lane.

## 1. Expanded census (v2)
```powershell
.venv\Scripts\python.exe scratch\run_v2_census.py
```
Result: pinned live.db revision **3491**, content_sha `a5b48451…1a719`; 40,087 scorable clean
rows; profiles `{other: 12394, 80x50: 24237, 80x60: 3456}`; 63 contexts, 14 with
acoustic-qualified rows. Historical 18-bin grid addf: 509/12048 (80x50) and 42/2472 (80x60)
qualified. `V2_CENSUS.json`.

## 2. Raw exact screen
```powershell
.venv\Scripts\python.exe scratch\run_v2_raw.py
```
Result: 2,909 rows, ok 2,909, failed 0; parity max |Δmean|/|Δrms| = 0.0 at 4 dp (≤1.4e-14
actual); seconds 33.26. `V2_RAW_SCREEN_PARITY.json`.

## 3. Geometry descriptors (production v2)
```powershell
.venv\Scripts\python.exe scratch\run_v2_desc_fast.py       # 6 workers; incremental partial
.venv\Scripts\python.exe scratch\run_v2_desc_missing.py    # recovered 107 80x60 rows
```
Result: 2,932 unique descriptor entries; status **ok 2,858**, refused 7, error 67 (74
non-ok total). Typed reasons: RecordRefusal nonmonotone_azimuth 7; generator recipe digest
mismatch 32; config-load fitness allowlist refusals (`home_handoff_12k7_r1` 14,
`home_nest_pair_12699_w10_v50_v1` 10, `home_nest_hf_12699_w10_v60_v1` 11, plus V5g 30 etc).
Descriptor digest final `205ae30c…`. No config/generator code patched; excluded rows stay
typed. `V2_DESCRIPTORS.json`.

## 4. Tests
```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"
.venv\Scripts\python.exe -m pytest tests\test_di_qd_portfolio.py -p no:cacheprovider --tb=short
```
Result: **36 passed** (v2 adds common-band, source identity, mechanism soft caps,
compact/loading, production geometry boundary/source/exact tests). Existing
`tests/test_di_neighborhoods.py tests/test_geometry_record.py` previously 17 passed (no
existing production file changed except qd_* additive modules). Full-suite not claimed.

## 5. Production geometry calibration
```powershell
.venv\Scripts\python.exe scratch\qd_archive_2026-12-16_v2\geometry_calibration\run_calibration.py --real
```
Result: production fixtures **17/17 pass** (non-vacuous terminal-rim fixture added); real
pairs are a **consistency/coverage check** (not human calibration): 1,586 pairs,
424 endpoints of 2,812 ok descriptors, 12 contexts, run-disjoint split with 0 endpoint
overlap (988 calibration / 598 holdout); labels 839 hard-distinct acoustic veto, 45
identity-mismatch (all vetoed), 65 near-geometry P0-defined, 637 indeterminate; structural
zeros documented, no Wilson/false-rate claims. G2 remains BLOCKED/provisional.

## 6. Portfolios, variants, sensitivity, common band, replay, price
```powershell
.venv\Scripts\python.exe scratch\run_v2_pipeline.py
```
Result (final):
- portfolios built: acoustic_performance 26, diverse_mechanisms 26,
  compact_loading_woofer_ready 26 in **76.2 s** (final pipeline run).
- mechanism attention variants: 20pct/30pct/40pct/unrestricted all 26 selected; FAV-010
  11/11/11/17; max lineage share 0.423/0.423/0.423/0.654; mechanisms 8/9/9/9; median worst
  RMS 3.72/3.69/3.71/3.69.
- acoustic leaderboard: 12 contexts; unchanged quality leaderboard exported.
- common band: 60/63 selected ok; max |Δmean| 0.0, max |Δrms| 2.66e-15; 3 unavailable.
- sensitivity: 27 variants, 697 candidates considered, 9 consensus (≥0.70), 45 sensitive
  (≤0.30).
- replay v2: 232 rows, selected_unique 63, selected_ok 63, selected_failed 0; max |Δ|
  1.421e-14; per-row replay fields attached to all 78 portfolio rows after repair.
- verification (updated stratified proposal): 12 targets across 5 contexts + 3 repeatability
  anchors, 15 solves, 22 frequencies, estimated **9.355 GPU-min** (lower bound from 8 kHz
  historical proxy) and **0.02538 GB** disk. Prepared only; NOT AUTHORIZED.

## 7. Atlas v2
```powershell
& "$env:LOCALAPPDATA\hornlab\vizenv\Scripts\python.exe" scratch\qd_archive_2026-12-16_v2\atlas\render_iso_v2.py
.venv\Scripts\python.exe scratch\qd_archive_2026-12-16_v2\atlas\compose_atlas_v2.py
```
Result: render manifest 78 portfolio rows ok 78 (63 unique keys); atlas files 173, phone JPEG
18 sheets max 713,393 bytes <735 KB, 0 render failures; `V2_ATLAS_MANIFEST.json` pins all
portfolio JSON hashes.

## 8. Evidence copies
`V2_REPORT.md`, `V2_RUNLOG.md`, `V2_IMPLEMENTATION_PLAN.md`, `GEOMETRY_CALIBRATION_V2.md`,
`VERIFICATION_PROPOSAL.md`, `V2_HANDOFF_CONTEXT_2026-12-16.md`, `V2_*` JSON/CSV copies in this
folder; large machine data remain in `scratch/qd_archive_2026-12-16_v2/`.
