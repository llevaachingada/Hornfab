# HF16K Track C - flare-onset delay / narrow passage with native downstream law (2026-12-01)

Configs `examples/typologies/hf16k_trackC_2026-12-01/` (`trackb_configs.py --family trackC`): Track B body +
v2-kernel `slot` (flare-onset delay, corrected map `slot_map_v2`, recover 70 mm) +/- native signed-a0 pinch; the
downstream flare is the native R-OSSE law (no parent rejoin). 4-16 kHz piston. `compare.txt`. [measured-here]

| label | run | construction | realised |
|---|---|---|---|
| c1_h25 | runs/20261201T215011Z-screen-f2da7d | H delay 25 | passage (w <= 1.1 d) 39 mm |
| **c2_p75h25** | runs/20261201T215300Z-screen-28561b | pinch w/d 0.75 + H delay 25 | waist z 54.5 mm, passage 61 mm, V/H 2.4 |
| c3_p75h25_coord | runs/20261201T215537Z-screen-6d03dc | c2 + V opened dV 15 (area 0.77 of unpinched) | |
| c4_hv25 | runs/20261201T215818Z-screen-5a5b76 | H + V delay 25 (extension analogue) | |
Controls: Track B neutral n `runs/20261201T205748Z-screen-d05e90`, m70 `runs/20261201T210041Z-screen-06b89a`.

| arm | 4-16 missH | 8-12.7 missH / missV | 12.7-16 missH (Hmin) | axdip 8-12.7 |
|---|---|---|---|---|
| n | 8.4 | 13.5 / 0.0 | 24.1 (41) | 1.1 |
| m70 | 6.3 | 14.3 / 5.7 | 10.0 (45) | 2.7 |
| c1 | 9.0 | 7.2 / 1.1 | 24.0 (42) | 0.4 |
| **c2** | **3.0** | **1.3 / 2.7** | 15.8 (**52.6**) | 1.3 |
| c3 | 6.9 | 6.4 / 13.1 | 23.8 (39) | 2.9 |
| c4 | 6.4 | 0.9 / 8.9 | 20.0 (47) | 0.5 (V over-wide 4-8, DI 9.8) |

Findings:
1. **c2 (pinch + H delay) is the best arm of the program so far**: H 74-85 deg from 4 to 10.7 kHz, 62-68 at
   11.3-12 kHz, 52-56 at 13.5-16 kHz (neutral 41-47); no 9.5-12 kHz waist event (the waist is downstream, z 54.5 mm,
   inside a 61 mm near-d passage). Weak spots: V narrows to ~38 deg at 5.7-7 kHz; D45 narrows to ~38 at 14-16 kHz.
2. Delay alone (c1) helps 8-12.7 kHz H a little and nothing above. Both-plane delay (c4, extension analogue) fixes
   8-12.7 H but over-widens V at 4-8 kHz (V miss 15.9) - the ATH S/F "extension" gain does not transfer as-is.
3. Opening V on c2 (c3) is harmful (V over-wide 8-12.7, H back down) - consistent with KH-026: V opening narrows H.
Next (queued `runs/nights/hf16k_C_b2_2026-12-01.yaml`): c2 bracket arm (alpha +1), c2 + dV -8, deeper (w/d 0.65),
longer delay (35), small V delay (10).

## Refinement round b2 - depth, passage length, V rate, bracket (2026-12-01 evening)

Night `runs/nights/hf16k_C_b2_2026-12-01.yaml`, all 5 jobs solved. Compare `compare_b2.json` (control = c2). [measured-here]

| arm | run | realised | 4-16 missH | 8-12.7 missH / missV | 12.7-16 missH (Hmin) | axdip 4-16 |
|---|---|---|---|---|---|---|
| c2 | runs/20261201T215300Z-screen-28561b | 0.75 @ 54.5 mm, H delay 25 | 3.0 | 1.3 / 2.7 | 15.8 (52.6) | 1.3 |
| **c5_p65h25** | runs/20261201T222615Z-screen-4e3f3e | **0.65 @ 55.5, A_pinch 32.7** | **2.5** | **0.2 / 1.8** | 14.7 (53.2) | 1.8 |
| c5_p75h35 | runs/20261201T222853Z-screen-de7806 | 0.75 @ 58.75, passage 63 | 3.0 | 2.2 / 2.9 | **11.8** (52.0) | 2.0 |
| c5_p75h25_a | runs/20261201T222051Z-screen-abc46f | c2 + alpha +1 (bracket pair) | 4.9 | 2.6 / 2.4 | **25.1 (37.4)** | 2.3 |
| c5_p75h25_vm8 | runs/20261201T222330Z-screen-2f5474 | c2 + dV -8, V waist 52.3, depth 192.6 | 4.9 | 6.2 / 3.1 | 18.2 (41.9) | 1.7 |
| c5_p75h25v10 | runs/20261201T223212Z-screen-dd74a8 | c2 + V delay 10 | 3.1 | 4.4 / **10.2** | 10.3 (56.2) | 2.2 |

1. **c5_p65h25 is the new lead**: deepest H pinch that still clears D-1 with H delay 25. 8-12.7 kHz H miss 1.3 -> **0.2**
   (Hmin 62.1 -> 68.6, H 84.8 / 84.7 / 69.6 / 68.6 at 8.0 / 10.7 / 11.3 / 12 kHz), top band 15.8 -> 14.7 (Hmin 53.2).
   Costs: 5-7.1 kHz H -2 to -5.6 deg (the V-dip band) and axdip 1.3 -> 1.8. No band event (max DI step 3.18 dB).
2. **h35 lifts 13.5-15.1 kHz (H +7.9 / +6.8 / +2.4 deg) but creates a 7.1 kHz all-plane widening** (H +17.8, V +30.1,
   D45 +25.5, on-axis -2.0 dB) - a passage resonance of the 63 mm near-d section, not usable as-is.
3. **V slowdown is wrong on this body**: dV -8 breaks 8-12.7 (missH 1.3 -> 6.2, H spread 49.6) and the top band
   (Hmin 52.6 -> 41.9). Note the confound: dV lengthens the horn 178.4 -> 192.6 mm. This is the opposite sign to Track A
   on v04+waist, so the coupling is body-specific, not a general knob.
4. **Small V delay is wrong too**: v10 over-widens V (min 55.8, missV 10.2) and D45 reaches 78 deg at 8-12.7 kHz.
5. **Bracket (c2 + alpha +1) - the top-band claim does not survive.** 4-10.7 kHz H is unchanged (<= 1.5 deg, e.g. 78.4 vs
   78.3 at 9 kHz, 83.8 vs 83.1 at 10.1), but 11.3-12 kHz moves by up to +25 deg (H 93.2 vs 67.8 at 11.3) and 12.7-16
   collapses to H 52.0 / 43.8 / **37.4** / 46.9 / 51.5 at 12.7 / 13.45 / 14.25 / 15.1 / 16 kHz (piston 69.5 / 52.6 / 55.0 /
   55.9 / 53.3). **Robust claim: H 74-85 deg through 10.7 kHz.** Everything >= 11.3 kHz is excitation-limited and is
   reported only as a bracket pair (KH-017/KH-018).

Next: `hf16k_C_b3_2026-12-01` - c6 = p65 + h35 (does the top-band lift survive the 7.1 kHz event), the bracket arm for
c5_p65h25, and a 0.65 + shorter-delay arm to keep the 5-7 kHz H hold.

## Round b3 - depth vs waist position, and the lead's bracket (2026-12-01, late)

Night `runs/nights/hf16k_C_b3_2026-12-01.yaml`, 3/3 solved (peak 2010 / 1978 / 1976 MiB, VRAM baseline 880 MiB).
p65+h35 was not buildable (see 1). Compare `compare_b3.json` / `compare_b2_b3.txt` (all C arms vs c2),
`compare_b3_bracket.json` / `compare_b3_bracket.txt`. [measured-here]

| arm | run | realised | 4-16 missH | 4-8 missH | 8-12.7 missH (Hmin) | 12.7-16 missH (Hmin) | axdip 4-16 | DI step |
|---|---|---|---|---|---|---|---|---|
| c2 | runs/20261201T215300Z-screen-28561b | 0.75 @ 54.5 | 3.0 | 0.0 | 1.3 (62.1) | 15.8 (52.6) | 1.3 | 2.74 |
| **p65** (lead) | runs/20261201T222615Z-screen-4e3f3e | 0.65 @ 55.5 | 2.5 | 0.2 | 0.2 (68.6) | 14.7 (53.2) | 1.8 | 3.18 |
| p60h25 | runs/20261201T234231Z-screen-a2f35d | 0.60 @ 55.75 | 2.5 | 0.6 | **0.0 (70.5)** | **13.7** (51.8) | 1.9 | 3.20 |
| p55h10 | runs/20261201T234514Z-screen-ab6151 | 0.55 @ 39.75 | **4.9** | 0.4 | 6.2 (53.1) | 17.1 (**36.7**) | **4.2** | **4.60** |

1. **Depth saturates at w/d ~0.60-0.65, and only when the waist is downstream.** p60h25 matches p65 overall (2.5) and is
   better in 8-12.7 (miss 0.0, Hmin 70.5) at a small 4-8 kHz cost; p55h10 - the deepest pinch that clears D-1 with a
   10 mm delay - puts the waist back at z 39.75 and **reintroduces structure** (axdip 4.2, DI step 4.6, H spread 49.3,
   axis ripple 1.13 dB, 12.7-16 Hmin 36.7). Combined with d55 (waist z 28.25, event, row 21) and c2/p65/p60h25 (waist
   z 50-56, clean), the **waist-position reading is consistent across five arms** - though depth and position move
   together through D-1, so this is [inferred], not a clean two-factor result: an early waist produces the 9.5-12 kHz
   cross-plane structure, a waist past ~50 mm does not.
2. p65 + h35 is **geometrically infeasible**: `grid self-approach: min non-adjacent gap 4.134 mm is below 2t + 2 mm =
   8.000 mm`. p65 + h28 builds; w/d 0.55 + delay >= 15 mm is refused by D-1 (`reverse V-side flare`). The two levers
   cannot be pushed together - another D-1/Q2 limit, not a tuning miss.
3. **The lead's bracket (p65 + alpha +1) confirms the top-band limit**: 4-10.7 kHz is unchanged (<= 0.7 deg), then
   11.3 kHz H +22.8, 11.99 +14.8 / V -9.1, 12.7 H -13.2, 14.25 **H -17.4 / V -28.3**, 15.1 H -13.1, 16 -1.7. Band
   misses: 8-12.7 0.2 -> 1.2 (Hmin 68.6 -> 62.5, still robust); 12.7-16 14.7 -> 23.2 (Hmin 53.2 -> **35.8**).
4. So the program has two separable facts: **the 4-10.7 kHz CD shape is now solved and source-robust** (H 74-85, 8-12.7
   kHz V spread 15-16, DI step ~3 dB), and **everything at 11.3-16 kHz moves by 13-28 deg with the source model**. The top
   band is not a geometry-tuning problem in its present form; it is where the throat wavefront (Psi01) dominates. Any
   promotion claim above 11.3 kHz must be a bracket pair, and a real answer likely needs the source boundary handled
   explicitly rather than another waist.

Next: (a) full-band check of p65 / p60h25 (native 18-freq screen + dense 300-8000 Hz) to protect the midband before any
promotion; (b) decide whether to spend the next GPU night on the top band at all, given (4) - that is an owner question,
not a config question.
