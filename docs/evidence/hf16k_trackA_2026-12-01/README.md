# HF16K Track A - V-entry dose / support and H+V control (2026-12-01)

Configs `examples/typologies/hf16k_trackA_2026-12-01/` (QT-style entry family `sculpted_rosse_dir_v2p_entry_v1`,
gamma 0.8), 4-16 kHz piston, EPW 8. Compare tool output `compare.txt` / `compare.json`. [measured-here]

| label | run | construction |
|---|---|---|
| v04w (control) | runs/20261201T070243Z-screen-227625 | v04 + H waist z22/e50/r17.5 |
| vm6 / vm12 | runs/20261201T193449Z-screen-3d949b / ...194236Z-screen-9952a3 | dV -6 / -12, z 14-180 (sign test) |
| vm9 | runs/20261201T213058Z-screen-76777d | dV -9, z 14-180 |
| vm12near | runs/20261201T212706Z-screen-cdf8fe | dV -12, z 14-90 |
| vm12far | runs/20261201T212315Z-screen-41980d | dV -12, z 60-180 |
| v04 (control) | runs/20261201T053351Z-screen-de360f | plain v04 (p2_v04__hf16_e8) |
| v04_hvm6 | runs/20261201T211923Z-screen-7ad33d | plain v04, dH = dV = -6, z 14-110 |

Band means (miss = deg outside H 70-90 / V 40-60; axdip = on-axis dip below 1-oct smooth):
| arm | 8-12.7 missH | 8-12.7 missV | 8-12.7 Vspread | 12.7-16 missH | axdip 8-12.7 |
|---|---|---|---|---|---|
| v04w | 11.3 | 3.5 | 12.0 | 23.6 | - |
| vm6 / vm9 / vm12 | 7.5 / 5.7 / 4.7 | 2.2 / 1.7 / 1.1 | 18.8 / 21.8 / 23.7 | 21.9 / 20.8 / 19.9 | vm12 2.1 |
| **vm12near** | 6.6 | **0.1** | **8.7** | 24.3 | **1.0** |
| vm12far | 8.1 | 3.8 | 10.9 | 24.7 | - |
| v04 -> v04_hvm6 | 13.2 -> 11.5 | 1.9 -> 0.4 | 11.7 -> 13.7 | 27.2 -> 28.0 | - |

Findings:
1. Dose is monotone (vm6 < vm9 < vm12) for 8-12.7 kHz H; none moves 12.7-16 kHz H (that band needs the aperture,
   KH-024).
2. **Support location matters**: the near-throat support (z 14-90) keeps V flat and in corridor at 8-12.7 kHz
   (V spread 8.7 vs 23.7 for full support) with a small axis dip (1.0 dB) while keeping most of the H gain - the cleanest
   Track A arm. Far support (z 60-180) gives little.
3. **H+V matched slowing gives almost no H gain** (plain v04 8-12.7 H miss 13.2 -> 11.5, 12.7-16 unchanged), unlike
   V-only (v04w 11.3 -> 4.7 at dV -12). The H widening comes from the plane ASYMMETRY of the entry (astigmatic origin
   offset), not the opening rate itself -> design H and V entry rates as a difference, not a common mode.
Next: vm12near on the best Track B body; a near-support dose sweep (dV -12/-16, z 14-60/90).
