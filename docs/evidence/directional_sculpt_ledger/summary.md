# Directional-sculpt ledger summary (generated; do not hand-edit)

Rows 367 by source: parent 9, lane 41, cma 317.

Lane screen ok 27; production CMA evals ok 317; gated sweeps 23; CANDIDATEs 0: []
CMA rows joined to a lane gate result: 16/317: cma/20261129T061809Z-screen-47791b/n0, cma/20261129T062217Z-screen-d5ea9e/n0, cma/20261129T062217Z-screen-d5ea9e/n30, cma/20261129T062217Z-screen-d5ea9e/n32, cma/20261129T062217Z-screen-d5ea9e/n39, cma/20261129T062217Z-screen-d5ea9e/n45, cma/20261129T064621Z-screen-f5621c/n6, cma/20261129T064621Z-screen-f5621c/n24, cma/20261129T064621Z-screen-f5621c/n27, cma/20261129T064621Z-screen-f5621c/n36, cma/20261129T070953Z-screen-c438ae/n15, cma/20261129T070953Z-screen-c438ae/n28, cma/20261129T070953Z-screen-c438ae/n31, cma/20261129T070953Z-screen-c438ae/n32, cma/20261129T181638Z-screen-0027ed/n0, cma/20261129T210530Z-screen-ff3acb/n0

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

Rebuild: `.venv\Scripts\python.exe -B -m tools.analysis.directional_ledger build` (and `plots`). While a night is solving, a rebuild adds that run's new rows; re-run it once the night settles.
