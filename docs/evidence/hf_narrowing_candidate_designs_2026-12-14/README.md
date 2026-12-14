# HF narrowing design review — candidate designs and CPU mesh proof (2026-12-14)

Scope: CPU review of stored solves + CPU-only mesh checks. **No GPU solves, queue changes, commits or pushes.**
Configs: `configs/` (12 fixed single-evaluation configs). Meshes: `meshes/` (epw 6, screen grid to 12.699 kHz, saved by `tools/shape_check.py`).
Numbers: `data/shape_check.txt`, `data/mesh_summary.md`, `data/wall_profiles.txt`.

## Duplicate-work check

The Crowe-X 25.4 mm (1-inch) exit loading study is already held and actively running by the senior acoustic
research lane (Claude) under `docs/evidence/crowex_1in_loading_2026-12-14/` (scripts `archive_scan.py`,
`validate.py`, `similarity_scan.py`, `emulator.py`, `explore.py`, `xo_sweep.py`; work data in
`runs/analysis/crowex_1in_2026-12-14/`). It was launched at 14:13 ET on 2026-12-14. This review does **not**
duplicate idea A (length / near-throat expansion / mouth-height retuning of the 1-inch body); it covers the
two controls, C, D, B and E and leaves A to that lane for reconciliation by the parent.

## Verification of the handoff findings against raw solves

All widths are first-connected −6 dB from stored `response.npz`; loading is `Re(z_throat)` (specific acoustic
impedance normalised by `rho*c`, see `hornlab_search/solve/beat.py`).

- **A — Agree within scope (one body, ideal piston, screen epw 6).** Clean runs only: 36 mm/2° `T174608Z`
  H 72/73/70/63 at 5/8/10/12.7 kHz (mean 73.6°, RMS 3.11°), V 54/57/54/59 (55.4°, 1.81°), F 1.297,
  Re z 900/1200 = 0.36/0.62; 25.4 mm/2° `T175112Z` H 74/75/76/75 (75.3°, 1.92°), V 55/59/59/56 (56.7°, 1.93°),
  F 1.334, Re z 0.16/0.30. Exit angle 2→7° is minor (25.4: H RMS 1.92→1.90, F 1.334→1.292, Re z 0.16/0.30→0.16/0.28);
  14.5° is worse on 36 mm (H RMS 3.55, F 1.711). Changing the exit changes r0 in the OS profile as well as the
  source cap: cap area halves (1019→507 mm²); H wall radius at z=10 is 20.0 vs 15.2 mm and at z=55 47.9 vs
  45.9 mm (converging by z=200). Analytic flat-piston estimate: an 80° width is reached on axis at ~10.44 kHz
  for r=18 mm and ~14.79 kHz for r=12.7 mm [inferred]. Caveat: ideal piston, screen fidelity, no measured driver;
  36 mm crosses its first radial mode near 11.6 kHz.
- **B — Agree as a geometry pattern; cause unproven.** Reproduced wall profiles: e914 H local half-angle
  2/6/25/33° over 5-10/10-20/20-30/30-40 mm; Crowe-X 25.4 mm 20/27/32/38°; Crowe-X 36 mm 16/24/30/31°;
  FAV-001 11/21/28/28°; Track B neutral 13/21/28/33→56° (keeps flaring; H 76/67/55/53 at 5/8/10/12.7 kHz).
  Seven shapes differ in driver exit (36 vs 25.4), family law, mouth and termination; no controlled test yet.
- **C — Agree.** Re z 900/1200: e914 0.88/1.31, Roll V2 1.27/2.14, Crowe-X 36 0.36/0.62, Crowe-X 25.4
  0.16/0.30, Waist p65 0.71/1.94. The 1-inch exit is 0.456× and 0.490× the 36 mm resistance at 900/1200 Hz.
  FAV-001 has no low-band solve here. Precedent that the trade is not fixed: FAV-001 V-only slower throat
  (`favL1__kv3_single`, 36 mm, ideal piston) kept H 8 kHz at 70° and V 8 kHz 57→51° while Re z 900/1200 rose
  to 0.544/0.894.
- **D — Agree on the existing waist bodies; unproven on Crowe-X.** Waist p65 (36 mm) H 82/85/85/76 and
  V 52/67/67/59 at 5/8/10/12.7 kHz, F 3.48, Re z 0.71/1.94; its V width is 37.1° at 6.73 kHz → 67.2° at 8 kHz.
  KH-024/042/025/029/043 are on different constructions; V swing remains an unreviewed hypothesis/unsolved trade.
  For `osse_rollback` there is no true axial-waist knob: `directional_throat_v5g` refuses the Crowe-X parent
  (parent section falls monotonically from H to V; its shoulder/lobe and transition-crest guards fail by CPU
  build). No F design is claimed mesh-proven.
- Cohort checks: Dec 13 A10 has 21 design dirs, mean H 70.8° at 8 kHz → 47.6° at 12.7 kHz; of the 8 F1 horns only
  Crowe-X `7432` and `9d499` hold (8–12.7 kHz H deviation 5.6°/6.0°, still H 63° at 12.7 kHz and Re z 0.36).

## Twelve designs (2 controls + 4 C + 1 D-pair straight + B + 2 E + E dose + B+E composition)

All configs are in `configs/`; exact knobs are in the YAML. Common Crowe-X body = `2e92fec2ee09` knobs
(`g_L_mm 210.8600378841`, `g_a_h_deg 38.0336424791`, `g_a_v_deg 27.6439542703`, `g_k 1.0`,
`g_n 2.9175221833`, `g_q 0.996`, `g_r_lip_mm 20.3901381825`, `g_s 0.3548030707`, `g_sf_ab 0.7095067976`,
`g_sf_amt 0.1504137657`, `g_sf_m 4`, `g_sf_n1 1.8`, `g_sf_n2 7`, `g_sf_start 0.25`,
`g_wrap_deg 157.1211036944`; `n_phi 49`, `n_s 96`, wall 3 mm). Native OSSE body for C/D:
`r0_mm 18`, `a0_deg 2`, `a_deg 27.6439542703`, `az_a_cos_amp 13.8560457297` (H 41.5°, V 27.64°), `az_a_cos_pow 2`,
`L_mm 210.8600378841`, `n 2.9175221833`, `s 0.3548030707`, `q 0.996`, `k 1`, `exponent 2`, `aspect_ratio 1`,
no morph, wall 3 mm.

| # | Config / family | Exit | Change vs control | Tests (one thing) | Expected H/V (0.9–12.7 kHz) & Re z at 1.2 kHz [inferred unless measured] | Falsifier |
|---|---|---|---|---|---|---|
| 1 | `cx36_ctl` Crowe-X `osse_rollback` | 36 mm/2° | none | measured control | [measured] H 73.6°±3.1, V 55.4°±1.8; Re z 0.36 (900)/0.62 (1200); H drops 73→63° | — |
| 2 | `cx25_ctl` Crowe-X `osse_rollback` | 25.4 mm/2° | none | measured control | [measured] H 75.3°±1.9, V 56.7°±1.9; Re z 0.16/0.30; H holds 75–76° | — |
| 3 | `c_slot00` native OSSE | 36 mm/2° | slot 0 mm | C baseline (same body as D progressive) | H ~78–82°, V ~52–56°; falls above ~10–11 kHz; Re z ~0.4–0.6 | — |
| 4 | `c_slot05` native OSSE | 36 mm/2° | +5 mm straight cylinder | C: does a straight throat section collapse HF early? | H at 12.7° slightly lower than slot00, V similar; Re z slightly higher | H at 12.7 changes <3° or rises monotonically |
| 5 | `c_slot10` native OSSE | 36 mm/2° | +10 mm straight cylinder | dose response of C | H 12.7 lower again; Re z rising | monotonic drop absent / no dose response |
| 6 | `c_slot20` native OSSE | 36 mm/2° | +20 mm straight cylinder | upper dose of C | H 12.7 clearly collapsed; Re z highest; V may narrow | no collapse at 20 mm (kills finding B mechanism) |
| 7 | `d_straight` native OSSE | 36 mm/2° | straight conical wall (k=0,s=0), same inner mouth (to 0.02 mm), throat, depth, wall | D: wall curvature, separates opening early vs staying straight | wider H/V at HF than slot00 (walls 47.4°/36.1° constant vs 30–50°/16–40°); likely H>85, V>60 (overshoot windows); Re z lower than progressive [inferred] | if H stays 75–85 with loading ≥0.5, straight wall is a win; if it over-widens or beams, curvature alone is not the lever |
| 8 | `b_cx36_angles` Crowe-X | 36 mm/2° | `g_a_h_deg` 38.03→39.0, `g_a_v_deg` 27.64→25.5 | B: 36 mm angle retune | H mean ~75–76° (inside), V ~51–52° (inside); H at 12.7 still ~60–65°; Re z ~0.34/0.58 | H holds >72° at 12.7 kHz (unexpected win) or V <45° |
| 9 | `e_cx25_hv2` Crowe-X | 25.4 mm/2° | `g_k=√2`, `g_throat_hv_ratio=2` (k_H=1, k_V=2) | E dose: V-only slower throat | H unchanged ~75°±2; V 56.7→~53–54°; Re z ~0.19/0.36 | V <45° or H shifts >2° or Re z at 1200 not above 0.30 |
| 10 | `e_cx25_hv3` Crowe-X | 25.4 mm/2° | `g_k=√3`, `g_throat_hv_ratio=3` (k_H=1, k_V=3) | E main 1-inch loading + V fix | H unchanged 75.3°±1.9; V 56.7→~50–51°; Re z +~35–45% → ~0.22/0.40–0.44 (passes 0.35 floor, short of 0.5 target) | H RMS change >3° or V <45° or Re z 1200 ≤0.30 |
| 11 | `e_cx36_hv3` Crowe-X | 36 mm/2° | `g_k=√3`, `g_throat_hv_ratio=3` | E on 1.4-inch class | H unchanged 73.6°/3.1° (still 63° at 12.7); V 55.4→~49–50°; Re z ~0.50/0.86 | H HF hold improves enough to pass (surprise) or V <45° |
| 12 | `be_cx36_hv3_angles` Crowe-X | 36 mm/2° | B angles + E `g_k=√3`, `g_throat_hv_ratio=3` | composition of angle and V-throat levers | H ~75–76° mean but still falls at 12.7 (~60–65°); V ~46–48°; Re z ~0.46/0.80 | H holds through 12.7 in window (win) or V <45°/H wobble >3° |

## CPU mesh proof (all 12 build; exit 0)

Command (CPU only, no solver):
`.venv\Scripts\python.exe tools\shape_check.py docs\evidence\hf_narrowing_candidate_designs_2026-12-14\configs\*.yaml --save-mesh docs\evidence\hf_narrowing_candidate_designs_2026-12-14\meshes`
Output saved in `data/shape_check.txt`; exit 0. All report `round, matches the exit`, `fits (exploration)` and use
5,570–6,624 dofs of 24,000 at epw 6 on the 250–12,699 Hz screen grid.

| config | dofs | W x H x D mm | max box util | stacked spacing dY vs 36 ctl (mm) | H/V wall ranges (deg) |
|---|---:|---|---:|---:|---|
| cx36_ctl | 6513 | 510.6 x 356.3 x 214.2 | 1.021 | 0.0 | H 27/37/50, V 15/26/36 |
| cx25_ctl | 6397 | 509.1 x 354.4 x 214.2 | 1.018 | −1.0 | H 30/39/49, V 19/27/36 |
| c_slot00 | 5576 | 493.8 x 343.7 x 213.9 | 0.988 | −6.3 | H 30/41/50, V 16/26/40 |
| c_slot05 | 5576 | 493.8 x 343.7 x 218.9 | 0.988 | −6.3 | H 27/40/49, V 12/26/38 |
| c_slot10 | 5577 | 493.8 x 343.7 x 223.9 | 0.988 | −6.3 | H 20/40/49, V 9/25/37 |
| c_slot20 | 5570 | 493.8 x 343.7 x 233.9 | 0.988 | −6.3 | H 6/37/48, V 3/23/35 |
| d_straight | 6624 | 497.8 x 348.5 x 213.9 | 0.996 | −3.9 | H 47/48/47, V 37/36/37 |
| b_cx36_angles | 6498 | 522.4 x 339.2 x 214.2 | 1.045 | −8.6 | H 28/38/50, V 14/24/34 |
| e_cx25_hv2 | 6231 | 509.1 x 337.0 x 214.2 | 1.018 | −9.7 | H 30/39/49, V 13/24/36 |
| e_cx25_hv3 | 6072 | 509.1 x 321.8 x 214.2 | 1.018 | −17.3 | H 30/39/49, V 10/21/34 |
| e_cx36_hv3 | 6173 | 510.6 x 315.3 x 214.2 | 1.021 | −20.5 | H 27/37/50, V 8/18/34 |
| be_cx36_hv3_angles | 6222 | 522.3 x 302.1 x 214.2 | 1.045 | −27.1 | H 28/38/50, V 7/16/32 |

Wall ranges are mean local half-angle over 10–30 / 30–120 / 120–200 mm from the throat (`data/wall_profiles.txt`
has the full r(z) table at 5/10/20/30/40/55/70/90/120/160/200 mm). Straight slot radii at z=5 are 18.0 mm for
slot 5/10/20 vs 18.57/18.30 mm in slot00. `d_straight` matches the slot00 inner mouth dimensions (<0.02 mm) and
depth; its 3 mm outer shell adds ~4 mm width/height because its wall meets the mouth at a less normal angle.
Spacing column: `derive_min_center_spacing_mm` for `separate_above`/flush changes by half the horn height
change at fixed cabinet/clearance; indicative 368 mm + dY only if the same assembly frame is reused
(368 mm is the known `7432` 36 mm installed spacing).

## GPU cost and stop rule (for owner approval)

- Reuse the two clean controls (`T174608Z` 36 mm, `T175112Z` 25.4 mm): no new GPU solve for #1/#2.
- Stage 1: 10 new single screen solves (250–12,699 Hz, epw 6, 6.0–6.6k dofs), one at a time, `HORNLAB_GPU_LOCK=refuse`.
  Measured comparable clean exit-factorial solves: 66.9–72.8 s solve + 1.7–1.9 s mesh each → **~12–15 min GPU total**
  (cap 20 min incl. overhead; no search/CMA launched).
- **Stop rule (adopt handoff): STOP the line if no Stage-1 design reaches Re z ≥ 0.35 at 1.2 kHz while holding H
  within 3° RMS over 8–12.7 kHz about its own <8 kHz steady angle (and H/V inside 75–85°/45–55° with wobble reported).**
  A passing leader (target Re z ≥ 0.5 at 1.0–1.2 kHz and no window/wobble fail) may proceed only to a separately priced
  epw 8 / 51-frequency verify (fresh quote; indicative 5–10 min per leader) before any search.
- No queue edits, commits or pushes; no new typology/generator code.

## Two owner questions

1. **1-inch or 1.4-inch driver? Recommendation: 25.4 mm (1-inch) as the primary research arm, conditional on the
   loading gate; keep 36 mm as the 900 Hz reference.** Only the 25.4 mm exit holds H to 12.7 kHz in the stored ideal-piston
   evidence (75° vs 63° at 12.7 kHz; H RMS 1.9° vs 3.1°); a 36 mm flat source narrows below 80° above ~10.4 kHz by itself.
   The 25.4 mm costs roughly half the throat resistance (0.16/0.30 vs 0.36/0.62 at 900/1200 Hz) and sits V-wide (56.7°).
   If no 25.4 mm design reaches Re z ≥ 0.35 at 1.2 kHz with H held, the 1.4-inch remains the only 900 Hz-class option
   and a super-tweeter/3-way or lower HF gate is the honest alternative.
2. **May the crossover move up from 900 Hz? Recommendation: yes, conditionally allow 1.1–1.2 kHz for the 1-inch arm
   only, with 900 Hz retained as the matched control.** At 1.2 kHz the 25.4 mm control reaches Re z 0.30 (vs 0.16 at
   900 Hz); a V-only slower throat is expected to lift that toward 0.40–0.44, while 0.5 at 900 Hz would need a >3× gain.
   Cost to show explicitly in any installed check: at ~0.37 m vertical spacing the first geometric interference null
   `sin θ = c/(2fd)` moves from ~31° at 900 Hz to ~23° at 1.2 kHz, closer to the listening window; the smaller 25.4 mm
   V-slow mouth (height 354→322 mm) recovers some spacing but not all of that angle. Do not move the baseline product
   crossover on standalone horn data alone.
