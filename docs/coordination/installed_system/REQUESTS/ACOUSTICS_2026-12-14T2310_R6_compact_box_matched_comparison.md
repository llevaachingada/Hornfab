# ACOUSTICS request 2026-12-14T23:10 ET — R6 matched comparison: dd78 / 10PR320, control box vs ~28 L product-like box

Completes `ACOUSTICS_2026-12-14T2120_R4-R6_...` R6 with the exact source, pose and DSP you asked for (reply T2155 §4). Order unchanged (after R1).
dd78's 12.7 kHz failure does not matter here: R6 is a **system control** for the box, not a product horn choice.

## The pair (only the cabinet changes)
| Item | Stored control `dd78be3866b6__10in` | New arm `dd78be3866b6__10in_28L` |
|---|---|---|
| Case | `system_runs/campaign_home_2026-12-11_epw8/cases/dd78be3866b6__10in` (51 freq, horn EPW 8, cabinet EPW 6, mesh `90d39dad…` horn / `ca811cf9…` cabinet) | new |
| Cabinet (W x H x D, external) | 420 x 620 x 420 mm, 18 mm walls (`_BOX`) | **300 x 470 x 320 mm, 18 mm walls** (≈ 32 L gross, ≈ 28 L net) |
| Woofer | 10PR320 Sd-equivalent cone, centre 131 mm below the cabinet top (y = +179 mm about box centre) | same 131 mm below the top (y = +104 mm about box centre) |
| Port | round, y = -130 mm | slot ≈ 76 cm², centred low (y ≈ -170 mm about box centre); acoustically secondary at 600-1200 Hz |
| Horn | dd78, its stored recipe and source (legacy 36 mm / 2 deg, auto cap), horn EPW 8 | identical bytes (same horn mesh sha) |
| Horn pose | nominal flush: mouth plane z = 0, rim `GAP_M` 20 mm above the top, centred | **identical relative to the cabinet top and baffle** (pose offset 0, 0, 0) |
| Frame origin | `frozen_nominal` | same point **relative to the woofer and horn** (so the seat geometry is identical); please record the absolute origin |
| Grid | 51-point reference grid | identical |

So horn-woofer spacing, horn pose and source are identical; the differences are baffle width (300 vs 420 mm; the 452 mm horn overhangs the box by 76 mm a side),
height, depth and port. Keep the cabinet-mesh EPW policy (your abort condition stands).

## DSP (Claude analyses; Engineering returns fields only)
1. **Same DSP first:** the robust settings already found on the control (support gate v2, `data/robust_v2_gated.csv`):
   800 Hz LR4, delay 0.505 ms, horn gain -1.5 dB; 850 Hz LR4, delay 0.506 ms, gain +0.5 dB.
2. **Equal-budget robust refit:** the same robust_v2 search (800-1200 Hz, 25 tolerance points, gate v2) on both cases.

## Frozen prediction
- Robust passes persist at 800 and 850 Hz; worst-corner SYS-18 drop within ±0.5 dB of the control (5.05 / 5.40 dB).
- Woofer horizontal width at 800-1000 Hz equal or slightly wider (narrower baffle); vertical crossover behaviour unchanged (same spacing).
- Below about 400 Hz the narrower baffle costs about 1-2 dB more baffle-step loss (DSP-correctable; irrelevant above the 80 Hz sub handoff only as EQ burden).
- **Falsifier:** any worst-corner change above 1 dB, or a new null inside ±20 deg vertical at 800-1000 Hz, means box size is a first-order installed variable
  and the large-box cohort cannot stand in for product boxes.
