# HF16K Track B screen 1 - native continuous signed-a0 R-OSSE (2026-12-01)

Construction: `rx_inspired_continuous_v1` = directional-sculpt v2 kernel through `directional_parent_v1`
(configs `examples/typologies/hf16k_trackb_2026-12-01/`, builder `tools/geometry/trackb_configs.py`, realised
geometry in `*.geometry.json`). a0(psi) = anchors[8,8,8,8,8+dV] - A |cos psi|^n (psi 0 = H, half-angle; KH-020).
Body a_H 40 / a_V 25, k 2.5, q 3, R 200 x 155, 36 mm / 2 deg / 6 mm entry; all ~370-384 x 328-335 x 167-189 mm.
Brief: HF16K diagnostic (`...__xband16k_diag`, envelope 400 x 340 x 300); 4-16 kHz, 25 freqs, EPW 8, balloon 1024.
Diagnostic identity (J not reported, not comparable across tracks). Analysis `tools/analysis/hf16k_compare.py`
(`compare.txt`, `compare.json`). Goal corridor ~80 x 50 (H 70-90, V 40-60). [measured-here]

| run | label | realised w/d @ z | other |
|---|---|---|---|
| runs/20261201T205748Z-screen-d05e90 | n (neutral) | 1.00 | |
| runs/20261201T210839Z-screen-f70003 | s85 | 0.85 @ 17 mm | |
| runs/20261201T210041Z-screen-06b89a | m70 | 0.70 @ 23.5 mm | alpha +1: runs/20261201T211642Z-screen-91f39f |
| runs/20261201T210319Z-screen-ca0a1c | m70vm6 | 0.70 | V slowed dV -6 (free) |
| runs/20261201T210602Z-screen-2fe822 | m70coord | 0.70 | V opened dV +13.3 (old "A_min/A0 = 1" solve) |
| runs/20261201T211117Z-screen-ed8ac3 | d55 | 0.55 @ 28 mm | |
| runs/20261201T211355Z-screen-aa1797 | n alpha +1 | | |
| control | v04+waist | | runs/20261201T070243Z-screen-227625 |

## Findings
1. **The aperture law holds: H corridor miss at 12.7-16 kHz falls monotonically with realised waist width:**
   24.1 (n) -> 22.7 (0.85) -> 10.0 (0.70) -> **3.9 deg (0.55)**; v04+waist 23.6. d55 holds H 72-81 deg at 12.7-14.3 kHz.
   16 kHz still drops (d55 54.5 deg).
2. **The deep pinch creates a cross-plane event at 9.5-12 kHz**: V collapses (d55 28.6 deg at 10.1 kHz), then balloons
   (88 deg at 12 kHz); on-axis -2.6 dB and DI -3.5 dB at 12 kHz; Re(Z) dips to 0.87 at 12.7 kHz. It sits lower when V
   is opened (m70coord: 9.5-11.3 kHz, V to 82 deg) and is unchanged in position with dV -6. Interpretation [inferred]:
   a V-transverse mode of the V-wide waist (V/H aspect 1.8-2.4, waist V opening 46-56 mm) - the neck-mode family seen
   in the directional lane (8.48 kHz). 8-12.7 kHz H is not improved by any arm (miss 11-15).
3. **Source sensitivity (Psi01 bracket alpha +1, m70)**: event onset 9.5-11.3 kHz moves <= 3.5 deg (geometric); at
   12 kHz H +43 / V -16 deg and at 14-16 kHz H -9 to -12.5 deg: part of the pinch's >= 12 kHz H gain is
   excitation-dependent. Claims >= 11.6 kHz carry the bracket (as WP2a).
4. **Coupling**: dV -6 on m70 raises H min 42 -> 48 and cuts the 4-16 kHz H miss 6.3 -> 5.0; V opening (coord) gives
   the best V floor at 8-12.7 (43 deg) but over-widens V (to 82) and narrows H at 8-11 kHz.
5. Loading: Re(Z) means 1.02-1.04 at 4-16 kHz (no loading penalty here; full-band loading check pending for survivors).
6. Builder limits met: owner D-1 (no reverse V-side flare, enforced at psi >= 45 deg) caps the pinch at ~32 deg (n 4)
   with a0 base 8 and forbids n <= 3; screen 2 raises the base start angle (a0c 12-14) to stay within D-1.
   Recorded tension: D-1 also blocks diagonal contraction, which the X-section direction wants -> owner question.

Next (queued `hf16k_trackb_b2_2026-12-01`): d55 with dV -8 / n 8 / n 3 / k 3.5 / both, and w/d 0.45 - does lowering
the waist aspect or moving the waist suppress the 9.5-12 kHz event while keeping the 12.7-16 kHz H gain.

## Screen 2 (`hf16k_trackb_b2_2026-12-01`) - aspect, n, position, V rate (2026-12-01 evening)

Night: `runs/nights/hf16k_trackb_b2_2026-12-01.yaml`; **3 of 6 jobs failed at mesh build** (see 3 below), so two of the
four questions are still unanswered. Compare `compare_b2.json` (control = screen-1 d55). [measured-here]

| arm | run | realised | 4-16 missH | 8-12.7 missH / missV | 12.7-16 missH (Hmin) | axdip 4-16 | DI max step |
|---|---|---|---|---|---|---|---|
| d55 (screen 1) | runs/20261201T211117Z-screen-ed8ac3 | 0.55 @ 28.25 mm, V/H 2.43 | 5.1 | 13.7 / 7.6 | 3.9 (54.5) | 4.1 | 3.78 |
| d55_vm8 | runs/20261201T220311Z-screen-d9913e | 0.55 @ 28.25, V/H 2.04, V waist 40.4 | 4.5 | 12.6 / 6.3 | 2.9 (62.9) | 2.8 | 3.37 |
| d55_p3 | runs/20261201T220556Z-screen-05888e | 0.55 @ 28.25, V/H 2.72, A_pinch 39.8 | 5.3 | 12.8 / **14.7** | 5.6 (52.0) | **7.1** | **8.66** |
| d45 | runs/20261201T221038Z-screen-58a831 | 0.45 @ 30.75, V/H **3.31**, A_pinch 39.9 | 5.9 | 13.2 / 13.2 | **8.4 (45.3)** | **7.3** | **6.87** |
| d55_vm8_p3 | runs/20261201T220833Z-screen-df428b | - | failed | | | | |
| d55_k35 | runs/20261201T220912Z-screen-662408 | - | failed | | | | |
| d55_p8 | runs/20261201T220951Z-screen-d9f549 | - | failed | | | | |

1. **Nothing tested removes the 9.5-12 kHz cross-plane event.** d55_vm8 keeps it: V 28.9 deg at 10.1 kHz, then 86.2 deg at
   12 kHz, on-axis 4.5 -> -0.9 dB across it, Re(Z) 0.87 at 12.7 kHz (screen-1 d55: V 28.6 at 10.1). V slowing dV -8 buys
   only the band averages (8-12.7 H miss 13.7 -> 12.6, 12.7-16 Hmin 54.5 -> 62.9, axdip 4.1 -> 2.8).
2. **A smaller realised w/d does not lower the waist aspect** unless V is pinched too: w/d 0.45 gives V/H 3.31 (d55 2.43,
   vm8 2.04) because only H contracts, the a0 pinch needed rises to 39.9 deg (`--a0c 12-14` confound), and the top band
   regresses (12.7-16 Hmin 54.5 -> 45.3, miss 3.9 -> 8.4). The aperture-law trend of screen 1 is **exhausted** at the
   D-1/start-angle limit, not extended by going deeper.
3. **n = 3 is worse on V** (missV 14.7, V spread 66.4, DI step 8.66 dB) - the azimuth exponent does not buy the event.
4. **Mesh failures (3/6), exact bytes** (`runs/nights/hf16k_trackb_b2_2026-12-01_runner_stdout.log`):
   `run FAILED: invalid_geometry: mesh build failed: 1 non-sliver triangle(s) lie entirely in the y=0 symmetry plane;`
   `the geometry is defective` (vm8_p3, k35; p8 says 2 triangles). These never reached the solver (peak 1073 MiB). The
   failed set is not a clean knob split: `p3` alone builds, `vm8_p3` fails (its realised dV is -14, not -8). Diagnosis
   in `docs/evidence/hf16k_symplane_mesh_2026-12-01/README.md`.
5. **Position is still untested.** The one screen-2 arm that varied waist position (`k35`) is in the failed set, and that
   is the lever that matters most: Track C's c2 puts a *similar* pinch at z 54.5 mm inside a 61 mm near-d passage and
   has **no** event (see `hf16k_trackC_2026-12-01`), while every near-throat B waist (z 28-31 mm) does. Screen 3 must
   vary position, not depth.

Next: `hf16k_trackb_b3_2026-12-01` - d55 with the waist pushed downstream (k 3.0 / 3.5 / 4.0, plus d55_vm8 at the best k),
every config mesh-checked before queueing.
