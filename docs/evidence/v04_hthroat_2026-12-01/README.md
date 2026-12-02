# H-only throat waist on the compact R-OSSE v04 (2026-12-01)

Owner direction (00:5x-01:10): stop spending GPU on horns without a design/research basis; prioritise horns we would print
for home hi-fi (research-B box 400 x 340 x 250, parts split for printing), fix known defects (midrange narrowing; good
horns narrowing at the top), and stop the optimizer trading horizontal dispersion away.

## 1. Objective fix (brief, not scorer)

Observed: the V11 corridor (H 60-90) charges nothing inside the window and only `2 (60 - bw)^2 / 100` below it, and
`preferred_deg` is never read (SCORING_REFERENCE sec 2.1), so CMA bought DI-slope/DI-std gains with H coverage (fold run
`runs/20261201T055647Z-screen-34a6eb`: start H 70-75 -> "best" 53-66 deg while V11 J improved 3.43 -> 3.31).

New brief `examples/briefs/cd_v11_2026-11-20/room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml` (copy of home400A,
documented `pm5const` pattern): H corridor 75-85 from 900 Hz (Keele 80 deg in 400 mm ~ 790 Hz), V 45-55 from 1.5 kHz,
strict constancy (tol 0.25), cov_profile weight 2. Replay check before GPU: the fold "best" now scores 19.20 vs its
start 10.75 (the trade is punished); on the brief-B v2p rows the top designs are the steadiest-H ones. New score identity.

## 2. Body CMA under the new brief: no headroom

`rd2c_B_v07__hconst_s1` (sigma 0.08, 13 v2p knobs, run `runs/20261201T061614Z-screen-b6d293`): 30 valid, no improvement
over the seed (watchdog no-gain stop). The remaining defects (1.37 kHz H dip, 6-8 kHz H droop, DI slope) are not reachable
with the v2p body knobs locally -> v04/v03 body CMAs dropped, structural mechanism instead.

## 3. Mechanism: H-only throat waist (family `sculpted_rosse_dir_v2p_throat_v1`, new)

Research/local basis: directional-sculpt lane `H_only_r10p5` +3.5 deg H at 5.3-7.5 kHz, node-free, while a V channel at the
waist couples an ~8.5 kHz neck mode (docs/knowledge/typologies/directional_sculpt_rx.md); FAV-010 owner note "add the
AudioHorn throat". Family = exact `_directional_throat_v1` H-waist law on a frozen v2p recipe; source, 45-90 deg half and
return asserted byte-identical; neutral parity bitwise (tests/test_v2p_throat_family.py, 12 tests). The waist must start
after the third meridian sample (14 mm) or the outer source ring moves (guard). Size unchanged (371 x 330 x 250).
Sections: `sections_throat.png`.

### Set 1 (strong, waist at z 30-35 mm to 75 mm; cut 6-10.5 mm) - overshoot

| arm | H deg 2.9 / 3.3 / 3.8 / 4.3 / 4.8 / 6.2 / 8 kHz | DI slope | J (80x50 H-prio) |
|---|---|---:|---:|
| v04 | 79 79 76 77 75 71 71 | 1.62 | 6.356 |
| r17.5 | 80 82 85 90 94 86 77 | 0.77 | 8.910 |
| r16 | 80 82 86 91 95 87 80 | 0.64 | 9.235 |
| r14.5 | 80 83 87 92 96 89 82 | 0.54 | 9.639 |
| r13 | 80 83 88 93 98 90 84 | 0.45 | 10.113 |

4-16 kHz (EPW8; same grid as v04's P2 run): mean H 8-16 kHz 53.6 (v04) -> 54.7 / 57.0 / 61.2 (r17.5 / r16 / r13); at 16 kHz
40 -> 33 / 32 / 43; r13 adds V irregularity (12.7 kHz V 63, 16 kHz V 32), H and V side lobes and a 1.3 dB on-axis notch
(the neck-mode signature). **The waist does not cleanly fix 10-16 kHz.**

### Set 2 (gentle: waist z 20-26 mm, span end 40-60 mm, r 17-17.5; cut 1.8-4.4 mm) - the useful version

| arm | H deg 2.3 ... 8 kHz | DI slope | offaxis | J |
|---|---|---:|---:|---:|
| v04 | 77 76 79 79 76 77 75 71 71 | 1.62 | 0.68 | 6.356 |
| **z22 / end 50 / r17.5** | 77 76 79 78 75 76 75 **80 81** | 1.21 | 0.57 | 6.249 |
| z20 / end 40 / r17.5 | 77 76 79 79 76 76 74 71 81 | 1.33 | 0.59 | **6.192** |
| z22 / end 50 / r17 | 77 76 79 78 75 75 75 81 82 | 1.17 | 0.56 | 6.306 |
| z24-26 or end 60 | overshoot returns at 4-6 kHz (82-88) | 1.0-1.2 | | 6.46-7.10 |

Gentle and early removes the 6-8 kHz droop (71 -> 80-81) without overshoot, V unchanged, DI slope and off-axis better.
The 1.37 kHz H dip (66) and 1.76 kHz (70) are untouched: a mid-body wall-angle effect, not a throat one.

## 4. Top-octave (10-16 kHz) narrowing: a source question

All converged compact and large R-OSSE horns narrow to H ~40 deg at 16 kHz (P2). The H waist cannot fix it without
overshoot/lobes. The repo records that the HF1440 2 deg exit angle is a **simulation assumption**, not manufacturer data
(FaitalPRO publishes a 35.8 mm "combined exit", radial phase plug; docs/knowledge/imported/HornFab_Research_Knowledge_Base
_2026-11-16.md:455), and the BEM drives the throat as an ideal uniform piston. JBL's waveguide patent (US6059069) ties the
top-end coverage limit to where the horn couples to the phase-plug summation plane. Decision for the owner: real driver
exit data / a driver-specific source model (or a 1-inch exit) before optimizing above 10 kHz.

## 5. Verification (night `runs/nights/hthroat_verify_2026-12-01.yaml`, 4/4 exit 0)

4-16 kHz, EPW8, H deg at 5.0 / 6.3 / 8.0 / 10.1 / 12.7 / 16 kHz:

| arm | H | V | mean H 8-16k | on-axis notch |
|---|---|---|---:|---:|
| v04 | 74 70 71 55 48 40 | 54 51 48 36 41 39 | 53.6 | 0.10 dB |
| **v04 + z22/e50/r17.5** | 76 81 81 60 50 39 | 54 51 47 33 44 36 | 57.2 | 0.07 dB |
| v04 + z20/e40/r17.5 | 73 71 81 59 48 43 | 54 52 49 33 40 37 | 57.5 | 0.24 dB |
| **v07 + z22/e50/r17.5** | 75 81 80 60 50 39 | 55 51 47 34 44 36 | 57.0 | - |

z22/e50/r17.5 lifts both 6.3 and 8 kHz (z20/e40 only 8 kHz) -> finalist arm. The v04+waist "second H maximum" is the 12-15
deg response sitting 0.4-0.5 dB above on-axis at 6.7-7.1 kHz (a slight on-axis dip), not a side lobe. Finalists: v04 +
waist `fe4c45e1dbcc` (`runs/20261201T065511Z-screen-89f7e9`, in box) and v07 + waist `6bb9fa649900`
(`runs/20261201T070202Z-screen-8ff202`, u 1.023).
