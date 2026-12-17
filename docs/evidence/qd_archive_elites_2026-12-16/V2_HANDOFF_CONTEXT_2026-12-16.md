# QD archive elite selection — v2 corrective wave handoff / context

Dated 2026-12-16 (ET). Parent: LRTH orchestrator. This file is the durable context/evidence
handoff for completing the owner's corrective request after v1 provisional acceptance. It
records what was done, what is currently running, where every artifact lives, and the exact
next commands. v1 evidence remains preserved; v2 writes new artifacts under
`scratch/qd_archive_2026-12-16_v2/` and new files in this evidence folder.

## Owner corrective objectives (current request)

1. Expand candidate discovery across all usable archive cohorts — notably the historical
   18-frequency grid (`addf0f077f2f2e8f`, ~20k+ scorable 36 mm observations) and other relevant
   cohorts; rank incompatible contexts separately; investigate validated common-band comparison;
   retain historical candidates with appropriately labelled uncertainty.
2. Fix FAV-010 dominance: distinguish geometric diversity, construction lineage, acoustic
   mechanism and acoustic behaviour; implement hierarchical mechanism-aware portfolio selection
   using realized geometry + provenance; test soft broad-lineage attention 20%/30%/40%/
   unrestricted without modifying the underlying acoustic leaderboard.
3. Selection sensitivity is too high: compute candidate selection frequency across geometry
   policies, regret allowances and acoustic preferences; identify consensus and policy-sensitive
   picks.
4. G2 remains blocked: fixtures must test production `qd_geometry.py`, not a separate calibration
   implementation; reconcile symmetry, source identity, terminal-rim semantics, rollback forward
   branch and distance-boundary semantics; complete real-pair calibration + independent validation.
5. Produce three separate portfolios: acoustic performance; diverse mechanisms for further
   research/optimization; compact/loading-capable/woofer-ready. Retain exact source evidence,
   confidence, rationale, competitors, missing evidence. No artificial fill.
6. Regenerate comparison atlas from revised manifests. No GPU solves. Update plan, decisions,
   work-package status, continuity log, evidence manifest. Coordinate commit/push without
   unrelated dirty files. Return priced verification proposal.

**SUPERSEDED STATUS NOTE (final):** the background pipeline completed; final results are in
`V2_REPORT.md`, `V2_RUNLOG.md`, `VERIFICATION_PROPOSAL.md` and `V2_IMPLEMENTATION_PLAN.md`.
The handoff below remains as historical context for the corrective work; follow the final
report for current numbers. No GPU work was authorized.

- **Background pipeline is running** (started after lineage-cap expansion fix):
  - Script: `scratch/run_v2_pipeline.py`
  - Log: `scratch/qd_archive_2026-12-16_v2/pipeline_run.log`
  - Background shell ID in session: `sh_281e883d3001VxoJJ2OgXy2XxK` (PID 1124 wrapper).
  - It will rebuild: three portfolios, mechanism attention variants, acoustic leaderboard,
    common-band validation, sensitivity consensus, raw replay v2, verification proposal.
  - Wait for completion notification; do not rerun concurrently.
- Previous completed run (before final lineage expansion improvement) produced:
  - 26 rows per portfolio (context caps sum 30; 4 slots in small contexts unfilled due no
    admissible/descriptor errors; no weak fill)
  - 62 unique selected; replay 62/62 ok across 237 rows; common-band 62 rows checked,
    max deltas 0.0 / 2.66e-15; sensitivity 696 candidates, 8 consensus, 44 sensitive;
    verification 12 targets / 15 solves, estimated 7.94 GPU-min, 0.021 GB disk.
  - **Known issue being fixed by current background run:** global broad-lineage cap was not
    effective enough (diverse portfolio still had 13/26 FAV-010) because per-context ordered
    candidate lists did not contain enough non-FAV-010 alternatives; added lineage-balanced
    expansion tail in `order_context_candidates` (`expand_for_cap=True`) and global merge caps.
    Re-check lineage shares after current run completes.
- Not yet done after pipeline completion:
  - Inspect new portfolio/variant/sensitivity/verification outputs and confirm caps.
  - Run `scratch/qd_archive_2026-12-16_v2/geometry_calibration/run_calibration.py --real`
    again only if descriptors/selection changed (calibration already ran against descriptors;
    no selection dependence — 17/17 fixtures + 1575 real pairs already recorded).
  - Render v2 atlas: `& "$env:LOCALAPPDATA\hornlab\vizenv\Scripts\python.exe"
    scratch\qd_archive_2026-12-16_v2\atlas\render_iso_v2.py` then
    `.venv\Scripts\python.exe scratch\qd_archive_2026-12-16_v2\atlas\compose_atlas_v2.py`
    (scripts written, not yet executed after final portfolios).
  - Copy small v2 artifacts into this evidence folder; write `V2_REPORT.md`,
    `V2_RUNLOG.md`, `GEOMETRY_CALIBRATION_V2.md`, `VERIFICATION_PROPOSAL.md`,
    update `DECISIONS.md` (v2 section already added), `WORKPACKAGES.md`,
    `QD_ALGORITHM_AND_EXPERIMENT_PLAN.md`/plan pointer, `MANIFEST.json`.
  - Append `docs/CONTINUITY.md` + `docs/ISSUES.md` entries; add CODE_MAP/INDEX line if
    needed; stage/commit/push ONLY QD paths + continuity/issues (see below).
  - Independent re-audit with `horn-verifier` after final artifacts/manifests.

## Implemented v2 code (uncommitted working tree changes / new files)

- `hornlab_search/design_intelligence/qd_acoustics.py`
  - added `COMMON_BAND_ID` / `COMMON_BAND_FREQS` / `common_band_w1` exact shared-bin W1 view;
    `raw_measure_common_band`; indexed metrics include `common_band`.
- `hornlab_search/design_intelligence/qd_geometry.py`
  - schema `qd-geometry-v2`; terminal-rim width/height/area/aspect/shape; strict forward
    prefix rollback; span/symmetry/source exit radius+angle hard identity; source/span/asym
    groups; exact duplicate requires identity match; distance uses terminal metrics; CVT uses
    terminal metrics; boundary eps constant; extraction reads mesh_meta/config/design brief
    for scope/source/construction/parent/recipe metadata; non-quarter/unknown symmetry marks
    `unsupported_scope`.
- `hornlab_search/design_intelligence/qd_selection.py`
  - `_relation` requires comparable + symmetry_ok + source_ok + span_ok; exact branch guarded;
    redundancy strict `< threshold - boundary_eps`; indeterminate boundary never collapses;
    `_prep_reps` identity key includes record/span/symmetry/source; `compact_loading`
    preference variant; `profile == "other"` rejected reason.
- `hornlab_search/design_intelligence/qd_portfolio.py`
  - `_profile_view` falls back safely; existing v1 functions preserved (v1 evidence intact).
- **New** `hornlab_search/design_intelligence/qd_portfolio_v2.py`
  - `corrective_policy()` (`qd-portfolio-policy-2026-12-16-v2`; context caps total 30:
    primary g500 11, historical addf 80x50 9, g8886 80x60 2, addf 80x60 2, 526f 1, verify
    f790 1, 3df44 80x60 1, 3df44 80x50 1, f0777d 1, addf 2-inch 1).
  - `read_expanded_census` (all scorable clean archive rows; target profile classification;
    flags research-only/incompatible contexts; context key).
  - `load_v2_pools`; provenance: `classify_lineage`, `classify_mechanism`,
    `acoustic_behavior`; `_admissible_context` + fast vectorized epsilon extremes.
  - `select_quality_first`, `select_mechanism_hierarchical` (per-context mechanism coverage +
    greedy novelty + soft cap), `order_context_candidates(expand_for_cap=True)` with
    lineage-balanced non-redundant tail, `merge_context_orders` global soft lineage cap and
    per-context caps.
  - `build_portfolios_v2` (three portfolios), `_missing_evidence`, `_confidence`,
    `_make_portfolio_row`, `_competitors_for_selected`.
  - `mechanism_attention_variants` (20/30/40/unrestricted from cached orders),
    `acoustic_leaderboard` (unchanged quality leaderboard per context),
    `sensitivity_consensus` (27 variants: P0/P1/P2 x regret 0.5/1/2 x quality/loading/
    compact_loading on declared reduced pools, global merge),
    `common_band_validation` (raw parity + leaders native vs common band),
    `replay_portfolios_v2`, `verification_proposal` (historical timings price estimate).
- `tests/test_di_qd_portfolio.py`: **36 passed** after v2 additions
  (`python -m pytest tests/test_di_qd_portfolio.py`); existing DI/geometry focused tests
  previously 17 passed. Mandatory-test gaps still documented honestly (half/full topology
  record handling, nonmonotonic rollback live fixture beyond synthetic, render smoke in pytest,
  holdout human labels).

## Data / artifacts already produced (scratch v2)

- `scratch/qd_archive_2026-12-16_v2/census_ledger.jsonl.gz`, `CENSUS.json`
  - pinned live.db revision **3491**, content_sha
    `a5b484519879c4aafddfed590f6154d22d04bb12fca8447d5d6b8424c5b1a719`; 40,087 scorable
    clean rows; profiles 24,237 80x50 / 3,456 80x60 / 12,394 other; 63 contexts; 14 contexts
    with acoustic-qualified rows.
  - Key qualified counts: primary g500 2237/4838; historical addf 80x50 509/12048; 80x60
    addf 42/2472; 80x60 g8886 50/73; verify f790 12/141; 25.4 grids 526f 18, 3df44 21, 3d4a 2,
    1a42 0; f0777d 9+4; 2in 3+1; relabel grids research-only.
- `raw_screen.jsonl.gz` + `RAW_SCREEN_PARITY.json`: 2,909/2,909 ok, indexed-vs-raw W1 exact
  (max |Δ| 0.0 at 4dp, ≤1.4e-14 actual).
- `descriptors.jsonl.gz` + `DESCRIPTORS.json`: 2,932 entries (2825 + 107 missing 80x60
  recovered), status ok 2,858, refused 7, error 67; descriptor digest
  final digest `205ae30c…`/file sha in DESCRIPTORS.json; refusals mostly generator/config allowlist
  (`V5g`, `v2p`, `home_handoff_12k7_r1`, `home_nest_*` fitness names), typed not patched.
- `policy.json` (v2 frozen policy), `geometry_calibration/fixtures_v2.json` (17/17 pass),
  `geometry_calibration/real_pairs_v2.json` (consistency check: 1,586 pairs, 424 endpoints,
  12 contexts, run-disjoint split; structural zeros; no human labels).
- `portfolio_acoustic_performance.json/.csv`, `portfolio_diverse_mechanisms.json/.csv`,
  `portfolio_compact_loading_woofer_ready.json/.csv`, `portfolios_v2.json`,
  `nearest_competitors_v2.csv`, `rejected_controls_*.jsonl.gz`,
  `acoustic_leaderboard.csv/.json`, `mechanism_attention_variants.json`,
  `sensitivity_consensus.json`, `common_band_validation.json`,
  `raw_replay_parity_v2.json`, `VERIFICATION_PROPOSAL.json`.
- `atlas/render_iso_v2.py`, `atlas/compose_atlas_v2.py` written; pending run.
- `scratch/run_v2_pipeline.py`, `scratch/run_v2_desc_fast.py`,
  `scratch/run_v2_desc_missing.py`, `scratch/run_v2_census.py`, `scratch/run_v2_raw.py`.

## Known issues / decisions still to verify after background run

1. Confirm global soft lineage cap now effective in `diverse_mechanisms` and
   `compact_loading_woofer_ready` (target: 20/30/40/unrestricted variants measurably change
   broad-lineage share; underlying `acoustic_leaderboard` unchanged). If still over target,
   inspect `orders_cache` ordered-tail lineage coverage and increase expansion target or
   broaden admissible band only inside diversity portfolio.
2. Portfolio compact rows have worst RMS ~4.3-5.0° (quality envelope); label compact tradeoff
   honestly; do not promote as acoustic leaders. Loading is 2-bin sparse; installed system
   evidence missing.
3. `diverse_mechanisms` median worst RMS ~3.72° vs acoustic 2.34° (tradeoff from 2° regret band
   + lineage/mechanism attention). Report both.
4. 26 selected per portfolio (not 30): 4 slots unfilled due missing descriptor/error contexts
   (3df44 config fitness refusal, 526f/2in no admissible); do not fill with weak candidates.
5. Common-band validation checked 62 selected rows ok, 0.0 mean / ≤2.66e-15 rms delta vs raw
   common-bin `measure_home`; some 12.7k/16k grids unavailable (no shared 18 bins).
6. Verification price is estimate from historical `status.json` timings; 12 targets (4 per
   portfolio, dedup) + 3 repeatability = 15 solves; proposed frequency plan 22 bins (dense
   700–1100 + HF 8/10/11.3/12.7/14.2/16k + midband checks). Estimated ~7.94 GPU-min,
   0.021 GB disk; **not authorized**, refresh with measured t_solve before dispatch.

## Exact remaining commands (after pipeline completes)

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"
# inspect outputs
.venv\Scripts\python.exe -c "import json; ..."  # portfolio counts, lineage, variants, consensus
# tests
.venv\Scripts\python.exe -m pytest tests\test_di_qd_portfolio.py tests\test_di_neighborhoods.py tests\test_geometry_record.py -p no:cacheprovider --tb=short
# calibration already run; re-run only if needed
.venv\Scripts\python.exe scratch\qd_archive_2026-12-16_v2\geometry_calibration\run_calibration.py --real
# render + compose v2 atlas (vizenv then project venv)
& "$env:LOCALAPPDATA\hornlab\vizenv\Scripts\python.exe" scratch\qd_archive_2026-12-16_v2\atlas\render_iso_v2.py
.venv\Scripts\python.exe scratch\qd_archive_2026-12-16_v2\atlas\compose_atlas_v2.py
```

Then copy durable reports/artifacts into `docs/evidence/qd_archive_elites_2026-12-16/`
(`V2_REPORT.md`, `V2_RUNLOG.md`, `GEOMETRY_CALIBRATION_V2.md`, `VERIFICATION_PROPOSAL.md`,
`V2_IMPLEMENTATION_PLAN.md`, portfolio JSON/CSV, common-band/sensitivity/leaderboard summaries),
update `WORKPACKAGES.md` + `DECISIONS.md` + `MANIFEST.json`, append `docs/CONTINUITY.md` and
`docs/ISSUES.md`, run horn-verifier independent audit, then commit/push only:
- `hornlab_search/design_intelligence/qd_acoustics.py`, `qd_geometry.py`, `qd_selection.py`,
  `qd_portfolio.py`, `qd_portfolio_v2.py`
- `tests/test_di_qd_portfolio.py`
- `docs/evidence/qd_archive_elites_2026-12-16/` QD files
- `docs/CONTINUITY.md`, `docs/ISSUES.md`, `docs/CODE_MAP.md`, `docs/INDEX.md` (QD lines only)
Do NOT stage unrelated dirty files (`PR_BODY.md`, reference_speaker data, system/GUI files,
tools/system files, handoff addendum, etc.). Current branch `task/rev55-sci-2026-12-11`,
remote `origin`; other lanes have recently committed on this branch, so re-check HEAD/status
before staging and never touch their files. No GPU solve/queue/lock changes authorized.
