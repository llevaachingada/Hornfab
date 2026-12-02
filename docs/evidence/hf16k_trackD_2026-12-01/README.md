# HF16K Track D - driver interface F1 (entry tangent) (2026-12-01)

Configs `examples/typologies/hf16k_trackD_2026-12-01/` built by `tools/geometry/trackb_configs.py --family trackD`:
Track B neutral body (no pinch), entry tangent theta_d = native start angle a0 (wall continuous, no imposed mismatch),
**source cap held at 515.8 mm** (= the 2 deg auto cap, sag 0.31 mm) so only geometry changes. Generic 36 mm - NOT a
named driver (HF1440 has no published exit angle; HF146 "29 deg" half/full unverified). Confound: depth 189 -> 144 mm
as theta grows (R fixed). Compare `compare.txt`. [measured-here]

| theta_d | run | 8-12.7 missH / missV | 12.7-16 missH | DI 8-12.7 | axdip 8-12.7 |
|---|---|---|---|---|---|
| 2 | runs/20261201T213453Z-screen-6bd8b6 | 11.8 / 0.0 | 26.6 | 14.3 | 0.4 |
| 8 | runs/20261201T213747Z-screen-3b003a | 13.7 / 0.0 | 24.3 | 14.4 | - |
| 15 | runs/20261201T214037Z-screen-eb6b45 | 9.4 / 0.9 | 20.2 | 13.6 | - |
| 22 | runs/20261201T214324Z-screen-2edf87 | 2.8 / 6.7 | 19.2 | 11.9 | **3.2** |
| 29 | runs/20261201T214628Z-screen-3c7dab | 1.9 / 17.2 | 21.5 | 9.8 | - |

Findings:
1. Entry tangent has large authority at 8-12.7 kHz, but the t22/t29 "gain" is an **all-plane widening bump at
   10.7-12.7 kHz with an on-axis dip** (t22: H 84 / V 78 / D 80 deg at 11.3-12 kHz, axis -2.8 dB, DI 9.5) - an
   axial cancellation, not constant directivity. 12.7-16 kHz collapses as before.
2. [inferred] cause: flat (515.8 mm) source cap in a 15-29 deg cone = wavefront mismatch. Test queued
   (`runs/nights/hf16k_D_f2_2026-12-01.yaml`): same geometry with the matched spherical cap (auto = 18/sin theta;
   ATH spherical-wave-forming analogue).
3. Lesson for all tracks: read width gains together with the on-axis dip (compare tool `axdip`).

## F2 - matched spherical cap at the same two geometries (2026-12-01 evening)

Night `runs/nights/hf16k_D_f2_2026-12-01.yaml`; cap curvature auto = 18 / sin(theta_d) mm (ATH spherical
waveformer analogue); body, wall tangent and mouth unchanged from F1. Compare `compare_f2_t22.json`,
`compare_f2_t15.json`. [measured-here]

| arm | run | 8-12.7 missH / missV | 11.3-12 H / V / D45 | axis at 12 | DI 8-12.7 | DI max step | axdip 8-12.7 |
|---|---|---|---|---|---|---|---|
| t22 flat cap | runs/20261201T214324Z-screen-2edf87 | 2.8 / 6.7 | 83.7 / 76.7 / 79.7 | -2.8 dB | 9.46 | 1.71 | 3.2 |
| **t22 matched** | runs/20261201T221428Z-screen-c78282 | **10.1 / 0.0** | **58.0 / 55.6 / 57.5** | **+1.9 dB** | **13.52** | **0.27** | **0.7** |
| t15 flat cap | runs/20261201T214037Z-screen-eb6b45 | 9.4 / 0.9 | - | - | 13.6 | 1.03 | 2.1 |
| t15 matched | runs/20261201T221750Z-screen-fbedb0 | 13.9 / 0.0 | - | - | 14.14 | 0.36 | 0.5 |

1. **The F1 "entry-tangent gain" was the flat source, not the geometry.** With the matched cap the 10.7-12.7 kHz
   all-plane bump disappears (H/V/D45 83.7/76.7/79.7 -> 58.0/55.6/57.5 at 11.3 kHz), the on-axis dip becomes a monotone
   roll-in (+1.9 dB at 12 kHz instead of -2.8), and DI rises 9.46 -> 13.52 with the band step down 1.71 -> 0.27 dB.
   t22 matched is then no better than t15 matched (8-12.7 missH 10.1 vs 13.9; both far worse than the flat-cap readings).
2. A flat cap in a 15-29 deg cone injects its own ripple: even at t15 the matched cap removes axdip 2.1 -> 0.5 and the
   DI step 1.03 -> 0.36 dB. Any future entry-angle claim must be made with the matched cap **and** the Psi01 bracket.
3. **Track D verdict: no entry-tangent authority on CD.** The 8-12.7 kHz H problem is not a source/wall mismatch problem;
   it needs a waist (Track B/C). Track D is closed unless the owner supplies a verified driver exit angle.
