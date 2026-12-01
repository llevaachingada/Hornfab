# WP2b — v11 J comparison with term breakdowns

CPU only, stored artefacts. The scorer dispatch is `gui/data_breakdown.score_breakdown` — the same
function the run page uses — never a hand-written sum. Raw: `cohort/cohort.json`;
audit: `cohort/cohort_audit.json`; table: `tools/ath_benchmark/cohort_table.py`.

## Identity and audit

All ten rows: objective **v11**, brief `room_landscape_80x50_700_hf1440_v11cd`, screen grid
**18 frequencies**, 8 kHz identity. Audited per row:

- stored `terms.total` == stored `objective` (J): **10/10**
- weighted term contributions + `unattributed` == J: **10/10**, no `unattributed` row

Replay from the stored `response.npz` (`objective/replay.py::replay_run_dir`, no solver):

| run : design | replay status | replay J | stored J |
|---|---|---|---|
| `20261120T084006Z-screen-fc4e18 : 4140768780f0` | `exact_complete` | 4.996463749003073 | 4.996463749003073 |
| `20261120T081227Z-screen-05f20b : e0afacc68811` | `exact_complete` | 7.327793999538116 | 7.327793999538116 |

So the stored J is reproducible from the stored response, not merely re-summed.

## Ranked cohort (lower is better) — weighted contributions

```
design                        J      load  dislope   cd_lw  cd_di_std  cd_nacc  offaxis  cov_prof   flat
cd11c__crowe_x_osse_cd     4.996     2.645    0.111   0.346      0.319    0.153    0.543     0.005  0.444
cd11c__ath_tritonia_v9     7.328     0.173    1.405   0.801      1.097    0.298    1.942     0.678  0.263
cd11__ath_tritonia_v9      7.414     2.950    0.138   0.696      0.707    0.406    1.319     0.198  0.224
cd11__ath_core_petal       7.652     0.000    2.060   0.706      1.412    0.794    1.698     0.210  0.176
cd11c__ath_core_petal      7.685     0.000    1.790   0.913      1.275    0.621    1.744     0.524  0.214
cd11__osse_morph           7.925     0.000    1.765   1.017      1.244    0.714    2.341     0.250  0.191
dt_parent_E6               7.975     0.809    2.240   0.383      1.395    0.874    0.987     0.174  0.466
cd11c__ext_throat_hvlaw    9.052     0.000    2.326   1.182      1.608    0.968    0.704     0.936  0.440
cd11__ext_throat_hvlaw     9.618     0.000    2.699   0.529      1.473    1.092    2.533     0.247  0.365
cd11c__osse_morph         11.965     0.000    2.912   1.410      1.724    1.384    2.855     0.521  0.369
```

Remaining weighted terms (`rip`, `flat_cv`, `di_roughness`, and any `size_penalty`) are in
`cohort/cohort.csv` and sum into the same audited total; none exceeds 0.6 in this cohort and
`size_penalty` is absent (weight 0 / not recorded on these rows).

## Reading the table without overclaiming

- This ranks **native HornFab reconstructions and two native references** on one objective. It
  does **not** rank ATH designs: none of these rows is the author's CORE or the 2021 Tritonia
  surface. `ath_core_petal`, `ath_tritonia_v9` are our own native families carrying ATH-derived
  parameter ideas (petal, landscape search variants), not reproductions.
- FAV-001 (`crowe_x_osse_cd`) wins the cohort almost entirely on `load` (2.645 of 4.996): its
  throat impedance is far from the v11 target. The ATH-family rows trade that away: `ath_core_petal`
  and `ext_throat_hvlaw` score `load = 0` (they are loading-compatible) and lose instead on
  `dislope`, `cd_lw`, `cd_di_std` and `offaxis`.
- The `cd11c__ath_tritonia_v9` row is the interesting shape: it is the only row that keeps a low
  `load` (0.173) while paying for directivity (`offaxis 1.942`, `cd_di_std 1.097`). That is the
  signature of a design with a fast flare and strong H/V asymmetry — the exact feature the
  mechanism matrix is meant to isolate.
- The E6 row is the directional V4 parent: its `load 0.809` is real and its `cd_di_std 1.395`
  shows the price of the V-channel construction at 8 kHz.
- Differences below ~0.2 J between rows that share a brief are within the run-to-run mesh/brief
  variation this study has not yet measured; do not read rank 4 vs rank 5 as a distinction. The
  ordering used for selection should be coarse bands, not decimals.

## Explicit non-claims

- No cross-version comparison: v7/v9/v10/v11 J values are not comparable and none is mixed here.
- No claim that an ATH design would score better or worse than FAV-001. That requires solving the
  author surface under the same brief and source — a P1/P2 decision, not a stored-data result.
- No HF (>8 kHz) claim: the screen grid ends at 8 kHz; the V-channel node near 8.5 kHz is outside
  this identity.
- No size-policy effect is present in this cohort; the rows predate or do not carry the size5
  penalty.

## Follow-ups this cohort enables without new solves

1. Term-level attribution of the Tritonia low-load/high-offaxis trade against the V5 true-waist
   family (same brief rows exist).
2. A paired comparison of `cd11` vs `cd11c` for the same family, which is a seed/continuation
   effect, not a geometry effect — useful to quantify the noise floor for P1 selection.
3. Exact-cache reuse for FAV-001 and `ath_core_petal 2683984c802c` in P1, avoiding two solves.
