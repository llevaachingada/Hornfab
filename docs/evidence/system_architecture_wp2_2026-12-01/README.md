# System architecture implementation checkpoint — WP0/WP2 first slice
2026-12-01 | HEAD 07c3027f | branch hornfab-all-2026-11-18 | local Remote Desktop implementation.
Controlling plan: docs/handoffs/HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01.md.
Preflight: checked git status, AGENTS hard rules/concurrency, ACTIVE_STATE, START_HERE, frozen 01_CONTRACTS, relevant Le Cleac'h, OS-SE and directional-sculpt family cards, SIZE_POLICY, local literature query. Research index stale and route system_crossover_phase_centre partial/metadata-only; no new source or real-driver claim made. Many existing system/GUI files dirty and multiple agent processes present; selected clean optimize.py, portfolio.py and associated tests; no agent spawning, git mutation, job/lock manipulation, mesh or acoustic solve. No change to existing raw artifacts or production standalone objective.

## Implemented (WP2.1 screening; WP0 partial identity)
- optimize.horn_balloon_beamwidth_screen now evaluates each frequency's own peak; legacy balloon statistic explicitly angular radius, not H/V included width. Missing/nonfinite patterns withheld. Bounded log interpolation requires a finite in-band bracket, never extrapolates or bridges a missing neighbor.
- Existing pilot now records per-XO radius warnings/hypotheses, no global FAIL for an actual asset-backed pair based on an uncalibrated radius heuristic. Legacy mismatch_flag still indicates any warning, and LF-only no-horn warning semantics remain for existing callers. SCREEN means exploratory, not PASS, a protection decision or a recommendation.
- Existing compatibility.extract_horn_fingerprints + screen_xo_bands used for signed H/V shape screen, both planes required; frequency minimum unchanged, no extrapolation or fabricated shape. Symmetric envelope of specified listening angles documented. E_shape remains advisory.
- optimize.horn_cut_widths_by_xo uses actual stored angles and frozen polar.beamwidth_deg definition, on-axis half-pressure included width per plane. Invalid or censored edges withheld; piston total width = 2 x legacy half-angle when known. Portfolio alternate half-width now derives from actual H/V cuts, refuses missing data and describes difference from minimum balloon radius as diagnostic rather than two identical estimators.
- New report policy xo_local_radius_and_hv_shape_v1 included in pilot score/study and portfolio study identity and metadata; old records untouched. This is NOT completion of WP0 physical design/build/request/analysis identity and exact stage manifest joins.
- Added regression tests for out-of-band/missing-bracket interpolation, moving lobe peak, per-XO retained candidate despite other warning, actual nonuniform signed H/V angles and censored plane. No old tests loosened or removed.

## Actual CPU-only verification
Command: .venv/Scripts/python.exe -m pytest -o addopts='' tests/system/test_horn_import.py tests/system/test_portfolio.py tests/system/test_compatibility.py tests/system/test_piston.py -p no:cacheprovider -q
Terminal:
```
......................................                                   [100%]
38 passed in 1.58s
PYTEST_EXIT=0
```
git diff --check scoped files exit 0 (Windows CRLF warning only). Earlier intermediate slice 37 tests passed; final 38. Full system suite not rerun due concurrent work.

## Real saved-data replay
screen_replay.json contains all 16 actual v04/v04w/v07/v07w x Faital 10PR300/320 and 12PR300/320 pairings, each 8 LF box samples, prior report SHA, exact response SHA, IDs, all source frequency lists and H/V shape refusal details. Old pilot FAIL -> SCREEN for 16/16; zero accepted H/V shape crossover bands (all three centers 700/1000/1300 per pairing have only two samples in the +/-1/3-octave band, need >=3). No claim that any pair is viable yet.
For V07 at 1300Hz: H 69.2394deg total, V 73.2165deg total; ideal piston total 10PR300 123.8832, 10PR320 124.1935, 12PR300 90.9686, 12PR320 90.3200. These are interpolated estimates from stored samples (1065.04,1370.35 Hz for horn), not exact 1300Hz solves, nor installed acoustic performance. Earlier 35.8/45.2/61.9deg values were radius/half-angle diagnostics, NOT total widths. The 12-inch LF models deserve follow-up but do not have a verified crossover or ranking. Next low-cost hypothesis: additional frequency coverage at actual crossover centers and adjacent points, subject to model/load and owner-approved compute. Do not lower the existing minimum to force an accepted shape.
Replay recipe from repo root: load docs/evidence/v11_horn_woofer_2026-12-01/system_screen_finalists.json; parse d['spec'] with yaml.safe_load and C.parse_system_spec_dict; iterate d['horns'], resolve horn_import.find_asset(h['asset_id'], h['run'], scan_limit=10000); iterate d['drivers']; optimize.run_pilot(spec,asset=asset,driver_stem=driver,limit_boxes=8) with no out_dir; inspect rows[0]['crossover_screen'] and meta. Use separate output; do not overwrite either historical report or this checkpoint.

## Remaining and handoff
WP0 exact physical identity and manifest promotion still open; WP1 real driver calibration, WP2 cabinet generation and physical design exploration, WP3 raw metrics/inner DSP, WP4 complete workflow, WP5 verification campaign, WP6 outer optimization remain open. Shared dirty code not changed. The next independent clean slice is bass_reference.feasible_boxes: make W/H/D real design variables without turning product size preference into a validity gate; preserve net-vs-gross volume, physical port and driver clearance; validate via existing bassbox and actual staged cabinet. Then parent obtains handback of shared files to correct calibration and crossover metrics. Do not authorize new solves from this checkpoint. Parent should reconcile INDEX/CODE_MAP/CONTINUITY/ISSUES/evidence catalog in scoped integration; existing dirty documents left untouched.
