# Horn improvement night 2026-12-01: CMA refinement, bound-pinned probes, then metric-aware BO

Owner (00:31/00:32): improve horns using the research, run the optimizer (CMA) on the best horns tonight, then the
Bayesian (metric-aware BO) queue another agent staged, then system solves with different woofers, then report.
Predeclared here BEFORE results (economy rule); results are appended below the line.

## Why these horns

From the P0 common V11 ledger (`docs/evidence/v11_common_ledger_2026-11-30/`): the metric-BO cohort horns are the best
horns that fit the 600 x 480 x 480 home box on the canonical Home700 V11 acoustic score, and they are the horns the staged
BO queue targets:

| horn | config (BO task) | runs / rows | best V11 J_ac | W x H x D mm | dominant V11 costs |
|---|---|---|---:|---|---|
| fold | `round3_2026-11-22/r3_v11_fold.yaml` | 6 / 296 | 3.4287 `606abb301970` | 522 x 445 x 423 | offaxis_smooth 1.11, di_std 0.67, dislope 0.53 |
| morph | `v11_bo_day_2026-11-23/home_morph_v11_port.yaml` | 4 / 192 | 3.4294 `57eb6cacd3dd` | 579 x 425 x 400 | offaxis_smooth 1.46, di_std 0.67, nacc 0.49 |
| petal | `home_core_petal_v11_open.yaml` | 3 / 182 | 3.7592 | 647 x 486 x 410 | offaxis_smooth 1.63 |
| twinray | `home_twinray_v11_open.yaml` | 3 / 182 | 3.9364 | 589 x 473 x 456 | offaxis_smooth 1.76 |
| compact v04 (product B) | `home400B_w08/rd2c_B_v04.yaml` | rd2c campaign | 5.5183 (B J_total 5.4725) | 371 x 330 x 250 | dislope 1.62, flat 1.14, di_std 1.14, load 0.93 |

All OSSE horns have zero loading cost; their J is dominated by 2.5-8 kHz off-axis smoothness and DI uniformity, which the
research ties to termination/mouth-corner diffraction and higher-order modes (Geddes 1989; Keele 1975). The compact R-OSSE
is the mirror image (throat-region loading/DI slope; doc 16, Holland/Fahy/Morfey 1991).

## Arms (night `runs/nights/cma_horns_2026-12-01.yaml`, after P2; BO released by watcher when it ends)

1. **Warm-started CMA refinement** (`examples/typologies/cma_bo_feed_2026-12-01/`): `extends` the BO task config unchanged
   (brief, box, mesh, solve), `search.warm_start` from all prior runs of that horn (mean = measured best), sigma from the
   top-10 spread capped at 0.08 (refinement range). fold and morph run as an A/B: `ws_s1` (mean only, control) vs
   `ws_s2cov` (+ transferred CMA covariance, P1b opt-in), same budget 45. petal/twinray 35, compact v04 40 (sigma 0.08,
   seed = v04, brief B). Size: legacy open identity kept by exception (owner instruction); compact keeps its B exception.
   **Prediction:** fold/morph are near-converged (4/6 fold runs never beat their seed); expect at most 0.02-0.08 J gain,
   first improvement (if any) within 15-25 evals; covariance arm may improve earlier. Compact: preflight 17 expected
   in-basin hits; expect 0.05-0.15 J_total gain.
2. **Bound-pinned knob probes** (`examples/typologies/cma_probes_2026-12-01/`, single evals on each measured best, one
   change each, bounds widened only for that key; report-only new identity, same brief so J compares). Pinned at the
   best: fold `morph_corner_mm` 10.5 (lo 10), `az_fold_v_width_deg` 6.2 (lo 6); morph `morph_corner_mm` 30.6 (lo 30),
   `n` 9.99 (hi 10), `az_a_cos_pow` 6 (hi 6); twinray `morph_corner_mm` 60 (hi 60, wants rounder). Probes: fold corner 6,
   fold V-fold width 4; morph corner 20 / 12, n 11.5 / 13, cos_pow 8, corner 20 + n 11.5; twinray corner 80 / 100; controls
   reproduce each best (hash-verified). petal `az_a_cos_pow` 0.7 FAILS geometry on CPU (mesh invalid) -> the petal lower
   bound is physical, not a search limit (recorded, not queued).
   **Prediction:** at least one morph probe (sharper corner or larger n) improves J by > 0.02; a winning probe earns a
   widened-box CMA continuation (new identity, recorded).
3. **Metric-aware BO** (`runs/nights/metric_bo_release_2026-12-01.yaml`, staged by another agent, released by the owner
   00:18): Fold adaptive 20 + 2 and four 8 + 2 canaries (morph, twinray, petal, photo twinray). Held with a PAUSE file at
   00:3x per owner ordering; `runs/nights/release_bo_after_cma_2026-12-01.ps1` removes the PAUSE when the CMA queue ends.
   The packages are frozen (code pins, fixed training data): tonight's CMA rows do not enter their GP; BO proposals are
   evaluated on the same identities, so their results compare directly with tonight's CMA.
4. **Verification + system screen** for the winners: EPW12 + 4-16 kHz on the P2 recipe (shared runs root, lock refuse),
   then `docs/evidence/v11_horn_woofer_2026-12-01/system_screen.py` with all four catalogue woofers.

---

## Results

(appended after the runs)
Owner stopped this campaign at 01:05-01:07: the OSSE fold/morph/twinray/petal horns have no design/research basis for an
80 x 50 home print (wrong-way ridges, size, no roll-over). Only `r3_v11_fold__ws_s1` ran (9 min, stopped): V11 J 3.43 ->
3.31 by growing the horn and collapsing H coverage (70-75 -> 53-66 deg) - the objective defect documented in doc 18 sec 2.
All other arms and the 12 probes were removed before starting; the metric-BO night stays paused. Superseded by doc 18.
