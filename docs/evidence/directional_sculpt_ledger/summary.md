# Directional-sculpt ledger summary (generated; do not hand-edit)

Rows 476 by source: parent 9, lane 49, cma 418.

Lane screen ok 45; production CMA evals ok 418; gated sweeps 38; CANDIDATEs 11: ['directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_8d3da4_e25', 'directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_8d3da4_e35', 'directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_8d3da4_e38', 'directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_8d3da4_e40', 'directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_b5869a_e12', 'directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_b5869a_e39', 'directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_b5869a_e42', 'directional_sculpt_throat_bank_2026-11-29_cmaA2v2/cma_b5869a_e44', 'directional_sculpt_throat_bank_2026-11-29_wave_vocab/vw_aw60', 'directional_sculpt_throat_bank_2026-11-29_wave_vocab/vw_ff_m0p6_r45', 'directional_sculpt_throat_bank_2026-11-29_wave_vocab/vw_ff_p0p6_r0']
CMA rows joined to a lane gate result: 17/418: cma/20261129T061809Z-screen-47791b/n0, cma/20261129T062217Z-screen-d5ea9e/n0, cma/20261129T062217Z-screen-d5ea9e/n30, cma/20261129T062217Z-screen-d5ea9e/n32, cma/20261129T062217Z-screen-d5ea9e/n39, cma/20261129T062217Z-screen-d5ea9e/n45, cma/20261129T064621Z-screen-f5621c/n6, cma/20261129T064621Z-screen-f5621c/n24, cma/20261129T064621Z-screen-f5621c/n27, cma/20261129T064621Z-screen-f5621c/n36, cma/20261129T070953Z-screen-c438ae/n15, cma/20261129T070953Z-screen-c438ae/n28, cma/20261129T070953Z-screen-c438ae/n31, cma/20261129T070953Z-screen-c438ae/n32, cma/20261129T181638Z-screen-0027ed/n0, cma/20261129T210530Z-screen-ff3acb/n0, cma/20261129T225550Z-screen-8492ae/n0

Production CMA J is an EPW-8 screen and is never on the lane screen's scale; only gate 2 defines a CANDIDATE.

## CMA runs

| run | config | campaign | seed | budget | rows | best J |
|---|---|---|---|---:|---:|---:|
| `runs/20261129T061809Z-screen-47791b` | dt_A_honly_s1 | dt_A_honly | 1 | 40 | 4 | 7.5868 |
| `runs/20261129T062217Z-screen-d5ea9e` | dt_A_honly_s1 | dt_A_honly | 1 | 40 | 124 | 7.5101 |
| `runs/20261129T064621Z-screen-f5621c` | dt_A_honly_s2 | dt_A_honly | 2 | 40 | 40 | 7.5091 |
| `runs/20261129T070953Z-screen-c438ae` | dt_A_honly_s3 | dt_A_honly | 3 | 40 | 35 | 7.4953 |
| `runs/20261129T181638Z-screen-0027ed` | dt_A_honly_s4 | dt_A_honly | 4 | 40 | 30 | 7.5163 |
| `runs/20261129T184617Z-screen-be9206` | dt_A_honly_s5 | dt_A_honly | 5 | 40 | 41 | 7.5148 |
| `runs/20261129T210530Z-screen-ff3acb` | dt_A_honly_s6 | dt_A_honly | 6 | 40 | 22 | 7.5123 |
| `runs/20261129T212838Z-screen-0d998c` | dt_A_honly_s7 | dt_A_honly | 7 | 40 | 21 | 7.5036 |
| `runs/20261129T214713Z-screen-d0f1c6` | dt_A_honly_diag_s8 | dt_A_honly_diag | 8 | 40 | 36 | 7.1383 |
| `runs/20261129T225550Z-screen-8492ae` | dt_A_honly_s12 | dt_A_honly | 12 | 40 | 21 | 7.5209 |
| `runs/20261129T231325Z-screen-381d56` | dt_A_honly_s13 | dt_A_honly | 13 | 40 | 21 | 7.5055 |
| `runs/20261129T233100Z-screen-874d6b` | dt_A_honly_diag_s14 | dt_A_honly_diag | 14 | 40 | 23 | 7.1460 |

Rebuild: `.venv\Scripts\python.exe -B -m tools.analysis.directional_ledger build` (and `plots`). While a night is solving, a rebuild adds that run's new rows; re-run it once the night settles.
