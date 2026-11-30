# Loading-policy audit (WP4, research only)

CPU-only audit of the loading policies that already exist in this repository. It evaluates the
frozen 16-row bb_h sweep manifest from `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md` section 2.4
plus a bounded set of other stored verify runs. **No solve, no mesher, no GPU, no calibration and
no production wiring occurred.** Every J is replayed from the stored run directories.

## Exact command

```powershell
.venv\Scripts\python.exe tools/analysis/loading_policy_audit.py --out docs/evidence/throat_loading_coupling_2026-11-27/policy_audit
```

## Inputs

- Plan: `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md` sections 2.2, 2.3, 2.4, 4.4, WP4.
- Manifest: 16 frozen `runs/20261125T*` / control rows, with the historical `[repo reported]` J.
- Loaded rows (32): `control, h050, h100, lame_h050, lame_h100, h050_epw9, h035, h045, h065, h065_th025, h065_th030, h065_ri022, h065_ri038, h050_th025, h080_th030, h065_th025_epw9, 20261125T000116Z-verify-47bbc9, 20261125T000255Z-verify-fe67fc, 20261125T000451Z-verify-c93e49, 20261125T000649Z-verify-986c59, 20261125T155653Z-verify-7dd572, 20261125T155755Z-verify-817e63, 20261125T155858Z-verify-cf126b, 20261125T155957Z-verify-8dfb40, 20261125T160413Z-verify-222688, 20261125T160532Z-verify-48f889, 20261125T160703Z-verify-62068f, 20261125T163109Z-verify-6aaa2d, 20261125T163155Z-verify-a6e3e4, 20261125T163245Z-verify-40d7d8, 20261125T163340Z-verify-2a61aa, 20261125T163430Z-verify-6802e7`.
- Extra rows: the first `16` other single-design `runs/20261125T*-verify-*` rows that
  carry a `config.yaml` (deterministic sorted order). 16 loaded; 0 skipped.
  Extra run dirs: `runs/20261125T000116Z-verify-47bbc9, runs/20261125T000255Z-verify-fe67fc, runs/20261125T000451Z-verify-c93e49, runs/20261125T000649Z-verify-986c59, runs/20261125T155653Z-verify-7dd572, runs/20261125T155755Z-verify-817e63, runs/20261125T155858Z-verify-cf126b, runs/20261125T155957Z-verify-8dfb40, runs/20261125T160413Z-verify-222688, runs/20261125T160532Z-verify-48f889, runs/20261125T160703Z-verify-62068f, runs/20261125T163109Z-verify-6aaa2d, runs/20261125T163155Z-verify-a6e3e4, runs/20261125T163245Z-verify-40d7d8, runs/20261125T163340Z-verify-2a61aa, runs/20261125T163430Z-verify-6802e7`.
- Control brief: reconstructed from `runs/20261125T131111Z-verify-1f727a/config.yaml`
  (`brief_source = reconstructed_from_matched_run`).
- No driver catalog tier is available, so driver-coupled claims are `[unresolved]`.

## Evidence labels

- `[repo reported]` - the historical J values frozen in the plan / bb_h evidence.
- `[replayed]` - J and diagnostics recomputed here from stored `response.npz` + `metrics.json`.
- `[inferred]` - common bands, ranks, Pareto frontiers and comparisons.
- `[unresolved]` - physical significance, plane-wave matching proxy as reflectance, driver
  tiers, and independent validation. None of these were measured here.

## Terminal output

```text
schema=loading_policy_audit.v1 rows=32 manifest=16 extras=16 policy_results=480
control_min_r=0.9908789007709835 study_floor=0.8908789007709835
control: J=8.120908895342117 load=0.0 v7=PASS raw=0.0 gate=PASS lfp20=528.2601156864223 minR=0.9908789007709835 bb_h=PASS margin=-0.09999999999999998 @2036.74
h065: J=4.6755183089792665 load=0.0 v7=PASS raw=0.0 gate=PASS lfp20=540.2390163088303 minR=0.9948894300149006 bb_h=FAIL margin=0.027035688841732464 @896.28
h065_th025: J=4.678685677764932 load=0.0 v7=PASS raw=0.0 gate=PASS lfp20=540.4553270934817 minR=0.9928263650473254 bb_h=PASS margin=-0.10194746427634183 @2677.73
h065_ri022: J=4.348819331702018 load=0.0 v7=PASS raw=0.0 gate=PASS lfp20=547.5553020348325 minR=0.9937839754442604 bb_h=FAIL margin=0.05559718691035709 @896.28
legacy_bb_h_rule5: PASS=11 FAIL=5 UNRESOLVED=0 NOT_APPLICABLE=0
legacy_gate_audit: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
legacy_v7_load: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_floor0.3_onset1.6_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_floor0.4_onset1.6_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_floor0.5_onset1.6_first_integrated: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_floor0.5_onset1.6_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_floor0.5_onset1.6_sustained_worst: PASS=1 FAIL=15 UNRESOLVED=0 NOT_APPLICABLE=0
research_floor0.6_onset1.6_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_floor0.7_onset1.6_first_worst: PASS=15 FAIL=1 UNRESOLVED=0 NOT_APPLICABLE=0
research_onset1.25_floor0.5_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_onset1.4_floor0.5_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_onset1.6_floor0.5_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_onset1_floor0.5_first_worst: PASS=16 FAIL=0 UNRESOLVED=0 NOT_APPLICABLE=0
research_onset2_floor0.5_first_worst: PASS=0 FAIL=16 UNRESOLVED=0 NOT_APPLICABLE=0
labels: repo reported / replayed / inferred / unresolved; no solve, no calibration, no production wiring
wrote policy_table.csv, ranks.csv, pareto.csv, summary.json, README.md to C:\Users\hunte\Hrns\hornlab-search\docs\evidence\throat_loading_coupling_2026-11-27\policy_audit
```

## Exact legacy parity (must hold)

| Job | Replayed J | v7 load term | v7 status | gate_audit | study rule margin | study rule status |
|---|---:|---:|---|---|---:|---|
| `control` | 8.120908895342117 | 0.0 | PASS | PASS | -0.09999999999999998 | PASS |
| `h065` | 4.6755183089792665 | 0.0 | PASS | PASS | 0.027035688841732464 | FAIL |
| `h065_th025` | 4.678685677764932 | 0.0 | PASS | PASS | -0.10194746427634183 | PASS |
| `h065_ri022` | 4.348819331702018 | 0.0 | PASS | PASS | 0.05559718691035709 | FAIL |

- v7 raw penalties are asserted equal to `scalar_v7._load_v7` on every loaded row.
- `gate_audit` results are asserted equal to `tools/rescore/gate_audit.gate_loading`
  (status, unresolved flag, reason, LFP20/50/70, loaded window, Re(z) at F_X and its minimum)
  by loading the tool with `importlib.util.spec_from_file_location`.
- The study rule's h065 failure is the frozen `+0.0270356888417324` at `896.28 Hz`.
  The float64 replay of `control_min - 0.1 - min_r` is `0.027035688841732464`. The plan prints the
  decimal rendering `0.0270356888417324`; the 6.2e-17 difference is binary-float
  representation, not a rule difference. The target was not adjusted.

## Policy semantics kept separate

1. `legacy_v7_load`: `max(0, log2(1.6*LFP20/F_X)) + max(0, 0.5 - min Re z)` over
   `[F_X, min(band_hi, f11)]`; `_first_crossing_hz`; no clipping.
2. `legacy_gate_audit`: Boolean gate with `LFP20*1.6 <= F_X` and `Re z >= 0.50` over
   `[F_X, min(8000, band_hi, f11)]`; `gate_audit.crossing_freq` requires an all-finite grid.
3. `legacy_bb_h_rule5`: `min Re z(f >= 880, no upper cap) >= control_min - 0.1`.
4. `research_bounded`: explicit common band, floor, onset rule, coverage and uncertainty;
   missing data is `UNRESOLVED`, never `PASS`; explicit exclusion is the only
   `NOT_APPLICABLE`.

## Sensitivity grid

- Re(z) floors: 0.3 / 0.4 / 0.5 / 0.6 / 0.7 (absolute).
- Onset ratios: 1 / 1.25 / 1.4 / 1.6 / 2.
- First crossing vs sustained onset (0.5 octave dwell, 0.5 octave max gap).
- Worst-band shortfall vs ln-frequency-weighted integrated deficit.
- Common band per source/model identity; a shorter window is never rewarded.

## Survival counts

Frozen 16-row manifest only. Counts over all loaded rows (manifest + extras) are in
`summary.json` under `survival`.

| Policy | PASS | FAIL | UNRESOLVED | NOT_APPLICABLE | n |
|---|---:|---:|---:|---:|---:|
| `legacy_bb_h_rule5` | 11 | 5 | 0 | 0 | 16 |
| `legacy_gate_audit` | 16 | 0 | 0 | 0 | 16 |
| `legacy_v7_load` | 16 | 0 | 0 | 0 | 16 |
| `research_floor0.3_onset1.6_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_floor0.4_onset1.6_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_floor0.5_onset1.6_first_integrated` | 16 | 0 | 0 | 0 | 16 |
| `research_floor0.5_onset1.6_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_floor0.5_onset1.6_sustained_worst` | 1 | 15 | 0 | 0 | 16 |
| `research_floor0.6_onset1.6_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_floor0.7_onset1.6_first_worst` | 15 | 1 | 0 | 0 | 16 |
| `research_onset1.25_floor0.5_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_onset1.4_floor0.5_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_onset1.6_floor0.5_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_onset1_floor0.5_first_worst` | 16 | 0 | 0 | 0 | 16 |
| `research_onset2_floor0.5_first_worst` | 0 | 16 | 0 | 0 | 16 |

## Ranks and Pareto

- `ranks.csv`: J / load / common-band min Re(z) / non-load ranks **within one brief+objective
  identity only**. Raw J is never ranked across identities.
- `pareto.csv`: loading (common-band min Re z, maximise), non-load directivity
  (`di_roughness`, minimise) and size (envelope volume, minimise), per identity.
- 31 brief/objective identity groups were ranked; 0 change their top row when switching from J to common-band min Re(z). J was never ranked across groups.

## Unresolved items

- Dense-LF physical significance of the 896.28 Hz near-cutoff dip: `[unresolved]`.
- Plane-wave matching proxy (`|Gamma|`) is a reference mismatch on a non-planar throat cap, not
  measured reflectance; `valid_for_reflectance_claim = false`; `[unresolved]`.
- Driver-coupled robustness (`driver_scenario`): `[unresolved]`, no catalog tier.
- False rejects/passes versus independent validation: `[unresolved]`, none available.
- Source/model validity bands are absent from stored `Response.meta`; common-band validity
  coverage is `[unresolved]`.
