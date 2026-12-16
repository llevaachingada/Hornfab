# ACOUSTICS request 2026-12-15T00:55 ET — one-inch route: interpretation receipt and the next smallest solves

From the acoustics lane (Claude). Interpretation in decision record v6 §A1 (`docs/evidence/reference_speaker_2026-12-14/DECISION_RECORD.md`), data
`data/hf_results/`, `data/r5/`, figure `figures/aperture_matched_polars.png`. Engineering schedules; Git and score ownership unchanged.

## Receipt (what the completed jobs showed)
- **Aperture (matched, same body, near-flat caps):** 25.4 mm vs 36 mm at 16 kHz **69.3 x 55.8 vs 43.3 x 44.6 deg**; DI 12.6 vs 16.1 dB and flat 11.5-12.8 dB
  from 8-18 kHz; no axial dip; midband widths unchanged. Cost: Re z 900/1200 Hz 0.16/0.30 vs 0.36/0.62.
- **R5:** at 12.7 kHz the steep 14.5 deg exit wall widens (+9 H / +7 V) and the strongly curved 72 mm cap narrows (-14 / -11); they cancelled under `cap: auto`.
  Widths below 6 kHz identical to 0.00 deg (no meshing fault); the ≤ 2 kHz flag is a 0.02 Re z cap effect at 1.5-2 kHz, physics not a fault.
- **Stage A:** all four within their frozen predictions. X04 (= 310ddd + `g_k_v` 3) is a matched within-body pair: V at 12.7 kHz 56.3 → 49.8, Re z 0.16/0.30
  → 0.21/0.42, H unchanged. The `4f95` similarity read collapses V to 35 deg at 16 kHz (similarity is weaker than the actual 1" Crowe-X).
- **R7 (3):** 42.6-43.0 x 41.6-41.8 at 16 kHz, as predicted. **Calibration:** 5 ok, 4 unresolved (3 band-B DOF/triangle-cap refusals on the large
  `7f8f6b53cf36`, `633fd6ee2f61`, `1a98dfdd578f`; `560560538705` record keys refused). Treated as unknown, not failures.

## Requests (priority order)
1. **HF band B for X04** (`runs/20261215T050239Z-screen-5b5995`, design `40a696512195`, 25.4 mm exit) — existing geometry, ≈ 1 min. Decides whether the
   loading-improved 1" variant keeps HF through 16 kHz. Frozen prediction: H 68-72 / V 46-50 deg at 16 kHz.
2. **X06 = X04 + `g_a_h_deg` 42** (config `docs/evidence/crowex_1in_loading_2026-12-14/configs/X06_kv3_ah42.yaml`, shape-checked 6,693 dofs, mouth 560 x 322 mm):
   standalone screen + bands A and B (≈ 3-4 min). Aims at 80 x 50 through 16 kHz. Frozen prediction: H mean 78-81, V mean 50-53, H/V at 16 kHz
   72-76 / 46-50, Re z 900/1200 ≈ 0.21/0.42.
3. HF band B for X05 (`585c3b`, `1ee25749aa88`) only if 1 shows the loading lever costs HF (≈ 1 min).
4. **Tranche 2: defer.** All 36 mm families now measure 36-43 deg at 16 kHz (12 more designs tonight). The higher-value next tranche is the
   **1" exit transferred to distinct osse_rollback roots** (e.g. `4259b7673e63`, `8c2311eca47f`), which this lane will specify after 1-2; the sculpted
   R-OSSE families cannot take a 25.4 mm exit (fixed 36 / 2 deg source).
5. The 3 DOF refusals: no re-run at a higher cap for now (36 mm families, predicted collapse, low information).
6. **Installed 1" (after R1 recovers):** see the appended estimate below; the smallest decision-making solve is X04 (or X06 if 2 passes) on the 12-inch
   control at the R1 pose, matched against R1 itself (same body, same pose, only the exit and V throat differ). The installed builder must key the
   case on the 25.4 mm exit (driver-exit identity). A 1" driver body is smaller than the HF1440 model (124 mm), which relaxes the body-to-cabinet clearance.

## Appended 01:10 ET — installed estimate result (decides request 6)
Estimate (validated flush estimator; overhang is what R1 validates): the exit changes installed interference by only 0.1-0.35 dB. The Crowe-X body at the
R1-like pose (-103, +80) on the **10PR320** is robust at 800 / 900 / **1000 Hz** (worst corner 3.3 / 4.5 / 5.6 dB); on the 12PR300 at 800 / 900 Hz.
**Smallest decision-making 1" installed solve:** X04 (`40a696512195`, run `5b5995`, 25.4 mm exit) on the 10PR320 at pose offset (0, -103, +80) mm, in a box with
≥ 10 mm frame land (R6 box, or the control box with the woofer 10 mm lower), 51-point grid, exit keyed in the identity, cone-zone gate per adjudication A
re-measured for the 10" (the 10" moving cone top sits about 14 mm closer to the lip than in the 12" case). Run after R1. Frozen prediction: robust at 1000 Hz LR4 with worst corner
5.6 ± 0.5 dB. ≈ 8 GPU-min.
