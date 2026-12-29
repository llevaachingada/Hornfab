# GPU results against the predictions

Written by `report.py`. Home score without size penalty. Lower is better for all scores.

## Horn alone

| Horn | Home score | predicted | Side to side | Up and down | 12.7 kHz | R at 826 Hz | predicted | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `wr_long_throat` | 0.977 | 0.983 | 76.2 ± 1.3 | 54.1 ± 3.2 | 69 | 0.40 | 0.39 | as predicted |
| `wr_long_throat` fine check | 0.946 | 0.983 | 76.3 ± 1.3 | 54.2 ± 3.2 | 69 | 0.41 | 0.39 | as predicted |
| `wr_short` | 1.609 | 1.599 | 76.6 ± 0.9 | 54.7 ± 3.8 | 78 | 0.12 | 0.12 | as predicted |
| `wr_short` fine check | 1.591 | 1.599 | 76.6 ± 1.1 | 54.6 ± 3.9 | 78 | 0.12 | 0.12 | as predicted |
| `lt_vert` | 0.858 | 0.866 | 76.4 ± 1.2 | 54.2 ± 2.7 | 71 | 0.41 | 0.39 | as predicted |
| `lt_big` | 0.909 | 0.914 | 76.2 ± 1.0 | 54.1 ± 2.9 | 73 | 0.45 | 0.43 | as predicted |
| `lt_load` | 0.982 | 1.002 | 76.2 ± 0.7 | 54.1 ± 3.3 | 74 | 0.51 | 0.48 | as predicted |
| `lt_xo` | 1.022 | 1.026 | 75.8 ± 1.1 | 53.9 ± 3.4 | 73 | 0.41 | 0.40 | as predicted |
| `lt_round` | 0.977 | 0.987 | 76.3 ± 1.0 | 54.0 ± 3.2 | 72 | 0.41 | 0.39 | as predicted |
| `sh_score` | 1.555 | 1.565 | 76.2 ± 0.8 | 54.6 ± 3.7 | 77 | 0.12 | 0.12 | as predicted |
| `sh_beam` | 1.454 | 1.460 | 76.5 ± 0.6 | 54.5 ± 3.4 | 77 | 0.12 | 0.12 | as predicted |
| `len_m15` | 1.244 |  | 77.9 ± 2.3 | 54.3 ± 3.2 | 67 | 0.23 |  | no prediction |
| `len_p15` | 1.031 |  | 74.5 ± 2.1 | 54.0 ± 3.2 | 71 | 0.88 |  | no prediction |
| `len_p30` | 1.401 |  | 72.8 ± 3.7 | 53.8 ± 3.4 | 68 | 2.40 |  | no prediction |
| `top_p15` | 1.511 |  | 76.5 ± 2.1 | 57.0 ± 3.5 | 71 | 0.41 |  | no prediction |
| `top_p30` | 3.251 |  | 76.9 ± 3.4 | 59.3 ± 5.1 | 70 | 0.42 |  | no prediction |
| `fa_beam` | 0.393 | 0.372 | 76.2 ± 0.7 | 53.7 ± 1.1 | 72 | 0.52 | 0.51 | as predicted |
| `fa_load` | 0.524 | 0.476 | 75.9 ± 1.3 | 52.5 ± 1.2 | 68 | 0.65 | 0.62 | as predicted |

## Complete speaker

| Run | December score | predicted | Horn on its own EQ | predicted | Spacing, mm | Front edge before the box, mm |
|---|---:|---:|---:|---:|---:|---:|
| `spk_long_throat` | 2.498 | 2.48 | 1.919 | 1.92 | 220 | 80 |
| `spk_short` | 1.806 | 1.80 | 1.992 | 1.98 | 220 | 73 |
| `spk_lt_vert` | 2.565 | 2.52 | 1.943 | 1.90 | 220 | 81 |
| `spk_lt_big` | 2.648 | 2.59 | 1.895 | 1.90 | 220 | 82 |
| `spk_lt_load` | 2.733 | 2.71 | 1.939 | 1.95 | 220 | 83 |
| `spk_lt_xo` | 2.497 | 2.45 | 1.841 | 1.88 | 220 | 79 |
| `spk_sh_score` | 1.716 | 1.73 | 1.912 | 1.92 | 220 | 72 |
| `spk_long_S230` | 2.412 |  | 1.940 |  | 230 | 80 |
| `spk_long_S240` | 2.388 |  | 1.978 |  | 240 | 80 |
| `spk_long_back10` | 2.424 |  | 1.918 |  | 220 | 70 |
| `spk_long_fwd15` | 2.631 |  | 2.138 |  | 220 | 95 |

## Wall map on the GPU: PASS

11 solves, 1031 s.

- below 2.5 kHz: {'difference_pct': 1.0, 'correlation': 1.0}
- 2.5 to 7 kHz: {'difference_pct': 3.2, 'correlation': 0.9996}
- 8 to 12.7 kHz: {'difference_pct': 4.0, 'correlation': 0.9992}
- loading slope below 4 kHz: {'difference_pct': 3.1}

Missing: nothing
