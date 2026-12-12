# J8 readout — fixed-pose control cases (CPU)

Method: `docs/evidence/sys_block_2026-12-11/library_overlay.py`; rules frozen in `PREREGISTRATION.md` section 1.3.

**Every row below is labelled `fixed_pose_control`, `absolute_spl=false`, D-20 diagnostic only.** No row is a system merit, an absolute SPL, a sensitivity or a winner. E_level vs piston uses the analytic rigid-piston reference, not a driver model.

## 0. Case identity

| case | entry | design hash | box | horn EPW | cabinet EPW | mixed EPW | mesh sha256 (16) | labels |
|---|---|---|---|---|---|---|---|---|
| `LEAD-500__12in` | LEAD-500 | 04d3561b8b20 | 12in | 8.0 | 6.0 | True | 2eb5f2e6f447183c | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__10in` | LEAD-500 | 04d3561b8b20 | 10in | 8.0 | 6.0 | True | 1f4a179028f9fa2e | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__12in` | LEAD-420 | d5f665f17c37 | 12in | 8.0 | 6.0 | True | d4934e2d7d8a8e2c | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__10in` | LEAD-420 | d5f665f17c37 | 10in | 8.0 | 6.0 | True | f9cbe538dcc7dc37 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-2__12in` | W1-2 | d22f9a6d46cd | 12in | 8.0 | 6.0 | True | b3f57b4d6367dd1a | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-3__12in` | W1-3 | cd7f1fa3199c | 12in | 8.0 | 6.0 | True | 59f467be30bfa665 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x25_y0` | LEAD-500 | 04d3561b8b20 | 12in | 8.0 | 6.0 | True | 8c8bdef360d65a48 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y0` | LEAD-500 | 04d3561b8b20 | 12in | 8.0 | 6.0 | True | 1024297eb3ffff64 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x100_y0` | LEAD-500 | 04d3561b8b20 | 12in | 8.0 | 6.0 | True | 3918ed629c953d78 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x0_y50` | LEAD-500 | 04d3561b8b20 | 12in | 8.0 | 6.0 | True | 2a1ec94c2b3e6526 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y50` | LEAD-500 | 04d3561b8b20 | 12in | 8.0 | 6.0 | True | 75a5349d60112f0e | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 1. J8 per case

Raw ripple and vertical p90 use the existing LR4 900 Hz declaration; polarity +1 and -1 are both reported as a declared pair, not an optimisation. First-null is the first vertical-sum local minimum (<= -6 dB, rises >= 3 dB) at the stored frequency nearest 900 Hz; the oracle is `asin(c/(2 d f))`.

| case | pol | raw ripple dB | vert p90 dB | null angle deg | null depth dB | oracle deg | diff deg | diff steps | d m | d source | status | labels |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `LEAD-500__12in` | 1 | 25.776 | 4.043 | — | — | 33.23 | — | — | 0.3485 | horn_mesh_mouth_plane | NOT_RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in` | -1 | 4.066 | 5.664 | -32.50 | -25.41 | 33.23 | -0.73 | -0.29 | 0.3485 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__10in` | 1 | 20.427 | 4.508 | 2.50 | -16.07 | 38.10 | -35.60 | -14.24 | 0.3095 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__10in` | -1 | 4.967 | 4.592 | -35.00 | -20.74 | 38.10 | -3.10 | -1.24 | 0.3095 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__12in` | 1 | 21.397 | 3.632 | 2.50 | -24.62 | 31.92 | -29.42 | -11.77 | 0.3612 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__12in` | -1 | 3.520 | 6.035 | -30.00 | -19.99 | 31.92 | -1.92 | -0.77 | 0.3612 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__10in` | 1 | 19.966 | 4.268 | 2.50 | -10.73 | 36.35 | -33.85 | -13.54 | 0.3222 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__10in` | -1 | 4.177 | 5.197 | -32.50 | -19.08 | 36.35 | -3.85 | -1.54 | 0.3222 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-2__12in` | 1 | 33.422 | 3.880 | — | — | 33.41 | — | — | 0.3469 | horn_mesh_mouth_plane | NOT_RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-2__12in` | -1 | 4.158 | 5.704 | -32.50 | -23.05 | 33.41 | -0.91 | -0.36 | 0.3469 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-3__12in` | 1 | 19.510 | 4.169 | 5.00 | -11.71 | 33.66 | -28.66 | -11.47 | 0.3445 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-3__12in` | -1 | 3.657 | 5.161 | -30.00 | -26.29 | 33.66 | -3.66 | -1.47 | 0.3445 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x25_y0` | 1 | 25.749 | 4.039 | — | — | 33.23 | — | — | 0.3485 | horn_mesh_mouth_plane | NOT_RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x25_y0` | -1 | 4.066 | 5.665 | -32.50 | -25.22 | 33.23 | -0.73 | -0.29 | 0.3485 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y0` | 1 | 25.658 | 4.029 | — | — | 33.23 | — | — | 0.3485 | horn_mesh_mouth_plane | NOT_RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y0` | -1 | 4.065 | 5.661 | -32.50 | -24.70 | 33.23 | -0.73 | -0.29 | 0.3485 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x100_y0` | 1 | 25.235 | 3.995 | — | — | 33.23 | — | — | 0.3485 | horn_mesh_mouth_plane | NOT_RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x100_y0` | -1 | 4.079 | 5.880 | -32.50 | -23.17 | 33.23 | -0.73 | -0.29 | 0.3485 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x0_y50` | 1 | 28.027 | 3.269 | — | — | 28.63 | — | — | 0.3985 | horn_mesh_mouth_plane | NOT_RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x0_y50` | -1 | 4.136 | 6.825 | -27.50 | -23.62 | 28.63 | -1.13 | -0.45 | 0.3985 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y50` | 1 | 27.692 | 3.276 | 80.00 | -6.19 | 28.63 | 51.37 | 20.55 | 0.3985 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y50` | -1 | 4.148 | 6.832 | -27.50 | -23.29 | 28.63 | -1.13 | -0.45 | 0.3985 | horn_mesh_mouth_plane | RESOLVED | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 2. E_level vs ideal piston

| case | plane | E_level dB | radius m | accepted | n freqs | null fraction | labels |
|---|---|---|---|---|---|---|---|
| `LEAD-500__12in` | H | 3.214 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in` | V | 3.214 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__10in` | H | 2.911 | 0.10510 | True | 15 | 0.0000 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__10in` | V | 2.865 | 0.10510 | True | 15 | 0.0000 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__12in` | H | 3.119 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__12in` | V | 3.067 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__10in` | H | 2.873 | 0.10510 | True | 15 | 0.0000 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-420__10in` | V | 2.477 | 0.10510 | True | 15 | 0.0000 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-2__12in` | H | 3.200 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-2__12in` | V | 3.220 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-3__12in` | H | 3.214 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `W1-3__12in` | V | 3.197 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x25_y0` | H | 3.203 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x25_y0` | V | 3.209 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y0` | H | 3.171 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y0` | V | 3.196 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x100_y0` | H | 3.076 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x100_y0` | V | 3.152 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x0_y50` | H | 3.150 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x0_y50` | V | 3.164 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y50` | H | 3.127 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| `LEAD-500__12in__pose_x50_y50` | V | 3.159 | 0.13025 | True | 15 | 0.0055 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 3. Matched 10in/12in diagnostic

Only pairs with one unique 10in and one unique 12in case for the same design hash are reported; the pair logic is shared with the free diagnostic.

| pair | variant | plane | requested Hz | evaluated Hz | width deg | status | labels |
|---|---|---|---|---|---|---|---|
| LEAD-420 | 10in | H | 700 | 712.719 | 130.107 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 10in | H | 900 | 897.97 | 105.252 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 10in | H | 1200 | 1198.65 | 148.286 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 10in | V | 700 | 712.719 | 133.684 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 10in | V | 900 | 897.97 | 147.813 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 10in | V | 1200 | 1198.65 | 146.086 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | H | 700 | 712.719 | 120.068 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | H | 900 | 897.97 | 102.373 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | H | 1200 | 1198.65 | 117.689 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | V | 700 | 712.719 | 134.577 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | V | 900 | 897.97 | 131.341 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | V | 1200 | 1198.65 | 115.674 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

| pair | channel | plane | E_level dB | n freqs | accepted | labels |
|---|---|---|---|---|---|---|
| LEAD-420 | woofer | H | 2.208 | 15 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | horn | H | 0.248 | 15 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | woofer | V | 2.206 | 15 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | horn | V | 0.288 | 15 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

| pair | plane | requested Hz | evaluated Hz | delta dB | labels |
|---|---|---|---|---|---|
| LEAD-420 | H | 700 | 712.719 | -3.2707 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | H | 900 | 897.97 | -2.7374 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | H | 1200 | 1198.65 | -3.3677 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

| pair | variant | pol | v_cone m/s | raw ripple dB | vert p90 dB | labels |
|---|---|---|---|---|---|---|
| LEAD-420 | 10in | +1 | 0.163315 | 19.966 | 4.268 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 10in | -1 | 0.163315 | 4.177 | 5.197 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | +1 | 0.121392 | 21.397 | 3.632 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| LEAD-420 | 12in | -1 | 0.121392 | 3.520 | 6.035 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 4. Refusals

| case | operation | error | token | detail | labels |
|---|---|---|---|---|---|
| `—` | matched_pair | CaseIdentityError | AMBIGUOUS_PAIR | design 04d3561b8b20: 10in=['LEAD-500__10in'], 12in=['LEAD-500__12in', 'LEAD-500__12in__pose_x25_y0', 'LEAD-500__12in__pose_x50_y0', 'LEAD-500__12in__pose_x100_y0', 'LEAD-500__12in__pose_x0_y50', 'LEAD-500__12in__pose_x50_y50']; no unique 10in/12in pair | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 5. Scope statement

No winner and no ranking are produced. The readout is a report-only J8 diagnostic on fixed-pose control cases; it cannot substitute for a system objective, a driver model, an absolute SPL measurement or a measured two-way system.
