# HornFab — retrospective throat expansion learning, 2026-12-16

Status: CPU-only executed retrospective; not a validated geometry law, optimizer policy, or authorization for additional solves. Owner explicitly asked to learn from existing solved database only. Canonical checkout HEAD ba564625 at initial inspection. No new geometry generation, meshing, BEM, GPU, queue edits, production scoring, or archive mutation. New files isolated in scratch plus this handoff. Parent integrator must review/index and publish; shared checkout contains other agents' changes.

## 1. Primary result

Separating H/V expansion length is supported by stored BEM results. For the sampled Home 80x50 36 mm exit designs, a longer V expansion region is associated with lower complex mismatch at 700–1000 Hz and more H radiation at 8 kHz. A longer H expansion region is associated with lower mismatch but narrower H radiation. This finding transfers to Roll V2 and sculpted R-OSSE V2P for V; H evidence is mostly Roll V2. Do not claim the same for all typologies, 1-inch, 2-inch, pinched slots or 16 kHz.

| Matched contrast | H longer | V longer |
|---|---:|---:|
| Pairs (no repeated row within arm/run) | 33 | 79 |
| Runs | 5 | 20 |
| Median short / long distance to 1.5r0, mm | 37.58 / 48.63 | 46.45 / 58.06 |
| Median change in M | -0.033 | -0.036 |
| Median change in R900 | +0.168 | +0.108 |
| Median change H at 8k, deg | -8.692 | +4.492 |
| Median change V at 8k, deg | -1.722 | +0.315 |
| Median H/V mean shift | -1.283 / +0.251 | +1.489 / -1.729 |
| Median H/V RMS change | +0.166 / -0.372 | +0.160 / +0.081 |
| Pair fraction M improves | 94% | 87% |
| Run-median M improves | 4/5 | 18/20 |
| Run-median H8 increases | 0/5 | 18/20 |

57/79 V pairs jointly improve mismatch and increase H8. This does not necessarily improve both target mean angles or wobble. In particular, an already wide H may overshoot. Equal H/V importance and owner one-constant-angle rule remain. Match dimensions within 5% and other plane expansion length within 15%, exposure difference at least 20%, same run, exit, grid, tier, family. Pairs are observational and other shape dimensions may differ. Width/height are terminal inner-rim descriptor values, not manufacturing outer envelope. Sensitivity by filtering original matches, not reoptimizing pair selection:

| Stricter tolerance W/H/D; other plane | Arm | Pairs/runs | median dM | dR900 | dH8 |
|---|---|---:|---:|---:|---:|
| 3%; 10% | H | 26/5 | -.028 | +.155 | -7.618 |
| 3%; 10% | V | 33/12 | -.034 | +.108 | +4.686 |
| 2.5%; 7.5% | H | 23/5 | -.031 | +.147 | -7.870 |
| 2.5%; 7.5% | V | 21/10 | -.031 | +.101 | +4.686 |

Equal-weight run median dM/H8 = -.036/-5.596 H, -.037/+4.397 V. V: 50 pairs V2P median dM -.036/H8 +5.037, 24 Roll V2 -.031/+3.504, 3 V2 -.106/-4.737 (contrary case), 1 V2F -.038/+4.686, 1 V2P-wall +.023/+13.135 (contrary loading case). H: 32 Roll V2 -.038/-8.916, one wall-v1 +.031/-.861. Family is recovered from first design.json per run, not a verified per-row identity; within-run grouping remains primary.

## 2. Dataset and method

Used the QD team's existing canonical descriptor export scratch/qd_archive_2026-12-16/descriptors.jsonl.gz (2,311 requested, 2,267 successful), joined by exact run/design path to scratch/qd_archive_2026-12-16_v2/census_ledger.jsonl.gz. All 2,267 joined; 50 excluded for other angle profile, 2,217 eligible response records (2,214 distinct design hashes, 126 runs; physical-ID dedup retained). Primary exact comparable context: 2,207 screen records, 117 runs, radius 18 mm, 10 m, freestanding, recorded normal excitation, grid 500093b8cb6508f2, 80x50. Other records (6 x 12.7 mm, 4 x 25.4 mm) insufficient for main comparisons; no pooled exit analysis. Scope flags, conflict/quarantine/duplicate flags, exit mismatch, negative R and unsupported geometry/grid excluded by script; no such additional exclusions realized in this preselected bank. Dec16 thick 6/8 mm shell candidates excluded by policy; none retained from that flagged set. QD bank is heavily selected for in-window acoustics (not full archive), dominated by sculpted_rosse_dir_v2p (1,611 across all eligible records) and fav008_roll_v2 (229). Do not infer whole-archive prevalence or universal mechanism. QD report flags imperfect descriptor span/rollback implementation; use the early forward-branch meridian measurements only, and label terminal dimensions as descriptor approximations, not actual mesh bounds. No raw mesh comparison was attempted.

M = log-frequency mean of |(z-1)/(z+1)|² over 700–1000 Hz, interpolate complex normalized specific z from stored response.npz, integrate on 65 log-spaced points with endpoints. Native bins 827.75 and 900 Hz inside interval; 643.33 and 1065.04 bracket it. Largest intersecting native gap .3636 octave. Dense quadrature does NOT create more acoustic samples. R900 is directly stored. X900 in CSV is native imaginary component, not engineering-sign reactance (exp(-iwt)); use absolute value for interpretation, and sign-correct for driver coupling. M is plane-mode reference mismatch, not verified reflection coefficient for arbitrary port, radiation efficiency, actual driver impedance, voltage sensitivity or SPL. No new hard gates. H/V mean/RMS from existing indexed HOME_POLICY_V1 (H 900–8000, V 1600–8000), QD team demonstrated exact raw replay in its original cohort. H8/V8 endpoint; report all target deviations. h15/v15 = first axial crossing of radius 1.5r0 from sampled meridian; h2/v2 = first 2r0. This is a realized expansion length, not literal straight-tube length. Area_proxy20/40 = (H halfwidth*V halfheight)/r0², ellipse-equivalent area ratio proxy, not true section area. No extrapolated unsupported station. H/V angle conventions degrees included beamwidth, local wall angle half-angle. The near-throat descriptor is not the solver mesh.

The main context median M=.352, R700=.345, R900=.775, R1000=.957. Median h15=33.77 mm, v15=52.75 mm. Not a suggested universal optimum.

## 3. Within-run and across-run findings

Spearman median across 27 runs with >=15 eligible rows and sufficient feature variation:

| feature | rho(M) | rho(R900) | rho(H8) | rho(V8) |
|---|---:|---:|---:|---:|
| h15 | -.512 | .543 | -.385 | .326 |
| v15 | -.485 | .508 | .556 | .148 |
| H angle at 10 mm | .436 | -.449 | .345 | -.176 |
| V angle at 10 mm | .376 | -.435 | -.327 | -.134 |
| H angle at 30 mm | .506 | -.566 | .400 | -.317 |
| V angle at 30 mm | .498 | -.491 | -.561 | -.181 |
| ellipse-equivalent area ratio at 20 mm | .572 | -.705 | .167 | -.279 |

These support the local-area-gradient hypothesis, but geometry correlations are not causation. The pooled correlation of depth with M is -.642 (size is a major confound), pooled v15 vs M -.529 and H8 +.648. The paired analysis partly controls dimensions. It does not establish that every early flare should be slowed, and a longer throat could create resonance or beaming. Asymmetric contraction and true slot are untested in this main bank.

Exploratory CPU predictor: HistGradientBoostingRegressor, 100 iterations, 12 leaves, min leaf 15, L2=1; five GroupKFold splits by run, identical folds, compare three size variables (W,H,D) vs those plus fixed-z angles, meridian radii ratios, expansion lengths and aspect/area proxies. Weighted held-out MAE:
| target | train median | size-only | shape+size |
|---|---:|---:|---:|
| M | .0313 | .0166 | .0094 |
| H8 (deg) | 2.616 | 2.436 | 1.080 |
| V8 (deg) | 1.622 | 1.100 | .769 |

This establishes useful within-bank predictive structure, not validated deployment on a novel family or lineage; related CMA restarts may cross folds. No hyperparameter tuning, uncertainty calibration, leave-family-out or held-out dense verify. Need group by actual parent lineage/family, check descriptor errors, use unbiased samples and compare simple models before scientific promotion.

## 4. Archived concrete comparisons and exemplars

Same-run example on Roll V2 optimizer_benchmark_home_goal_2026-12-08/fav008/rep1_cma:
0062e425e9d4 -> 1b93c67367d3; V15 50.27 -> 60.44 mm; H15 37.73 -> 33.11 mm (also changed); W/H approx 500/390 constant, D277.3 ->280.0; M .481->.410, R900 .430->.539, H8 77.89->84.82, V8 58.39->55.45. H/V RMS 4.75/3.78 -> 4.87/4.06. Improvement not a pure vertical ablation.

Same-run V2P 20261209T200205Z-screen-43e8c1:
37649d805132 ->106d65cce402; V15 47.58->59.13; H15 33.54->33.82; M .356->.325; R900 .792->.856; H8 67.79->74.68; V8 45.86->46.67; H/V RMS 3.70/2.81 ->4.04/2.23; mean H/V 76.26/53.89 ->79.54/52.01. Not identical shape elsewhere.

Same-run V2P 20261215T075608Z-screen-6247e2:
8f12fcd08b8f ->6421247b76be; V15 43.96->57.13, M .424->.324, R900 .566->.876, H8 69.91->70.25, RMS H 5.20->4.17. H mean narrows 80.34->77.79. Shows M improvement need not yield large HF improvement.

Display-only subset (184): H/V means in intended windows inherited from input; RMS both <=5 soft reference, H8/V8 also inside windows. Not gate or new objective. Leading by M:
| design | M | R700/900/1000 | mean H/V | RMS H/V | H8/V8 | H15/V15 mm |
|---|---:|---|---|---|---|---|
| d3b4bdf1b387 | .273 | .398/.885/.976 | 75.80/47.42 | 3.24/2.77 | 77.41/47.48 | 29.99/61.46 |
| ade2e7aa2043 | .295 | .374/.705/.897 | 76.43/47.07 | 3.88/1.93 | 76.97/46.21 | 32.99/61.09 |
| e4ca66b24549 | .299 | .389/.900/1.011 | 76.87/50.50 | 2.68/1.49 | 75.33/47.08 | 32.81/61.19 |
| c539a06311ea | .301 | .387/.915/1.002 | 79.57/47.53 | 2.10/2.27 | 75.24/45.76 | 33.54/59.31 |

Not build candidates. Terminal W/H/D are in CSV and may exceed packaging; real HF data missing. Archived control research: docs/research/favorites_2026-11-20/THROAT_LOADING_LEVERS.md matched FAV-001 global k1->k2 narrows H8 69->61, V57->52; V-only kH1/kV3 H8 70/V51 with load cost 2.645->1.951 under the SAME old objective. CD backbone KH-016 rolled fixed-parent throat fraction .15->.25 recovered min Re .864->.993, H8 70.9->68.5; failed transfer to Lame. These are stronger individual interventions than the observational archive pair.

## 5. Upper-band and 1-inch evidence: do not overstate

Only six eligible descriptor records have adequate HF8–12.7 bins (none in 2,207 main cohort). Separate stored HF results in docs/evidence/reference_speaker_2026-12-14/data/hf_results/hf_new_results.txt show three R7 designs H8 ~69–70 and H16 ~43, F1 7432736f593c and 9d499c9cbb71 H8 ~73/H16 ~43. Aperture 2e92fec2ee09 separately H12.7 74.9/H16 69.3, different exit/source context; not a matched comparison. Strong H8 does not predict 16 kHz constancy.

Today's existing geometry log reports N15/16/17 on P1: 17 mm waist; progressively +25/+45 mm throat, R830 .24/.60/2.03, H12.7 67/61/56, H16 46/56/44; last resonant. N19/20 reduced H angle 32.3/28.3, R830 .76/.92 with H12.7 60/59. These are repo-reported values, not independent raw replays here; check physical scale and source before joining. The owner's current constriction card explicitly requires continuous contraction from driver face, not a straight tube ahead of pinch. Earlier Manta-Ray/ATH ideas remain separately scoped. Do not assume 36 mm results transfer to scaled x18 or 25.4 mm geometry. See handoff THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md for frequency conversion provenance. No new acoustic hard gate.

## 6. Next CPU-only steps for existing scientific/DI lanes

1. Reuse this exact study and QD sidecars. Do not create another geometry or metric implementation. Expand using existing descriptors across nonqualified rows and older/different families, with lineage-aware sampling independent of J or angle qualification; use archived geometry/response provenance and explicit unavailable labels. No new horn generation requested.
2. Add directional expansion descriptors to the existing Design Intelligence data view (h15,v15,h2,v2; fixed-z angles, radial min, area ratio and derivative from aligned cross-sections if available). Measure per-plane independence and geometric coupling with actual descriptors. Maintain distinct units, source classes, grid and mounting. Consider true physical axial cross-sections instead of equal-arc station area; validate descriptor vs archived mesh.
3. Evaluate continuous broadband complex mismatch as the ongoing opt-in scoring work directs; not this exploratory M700–1000 substituted into production. Compare effects using exact saved fields and no GPU. Fix physical frequency relabeling. No R/X gate. Compare within same context; preserve scores, use Pareto rather than universal cutoff.
4. Replay known matched controls for 1-inch, slots/waists and extended-throat variants if saved, separately from 36 mm context. Use existing HF data, do not fill missing band by extrapolation. Distinguish longer tube, slower H/V expansion and directional contraction.
5. Evaluate size-only, physically motivated low-dimensional model and nonlinear model on parent-lineage grouped heldout data, then leave-family-out. Assess rank, MAE and uncertainty before using for optimization or seed selection. Capture contradictory results. No new simulations, mesh generation or GPU authorizations in this scope.

## 7. Reproduction and publication

From canonical checkout:
```powershell
.venv\Scripts\python.exe scratch/throat_archive_learning_2026-12-16/study.py
.venv\Scripts\python.exe scratch/throat_archive_learning_2026-12-16/postprocess.py
```
Artifacts: archive_rows.csv, archive_rows_with_kind.csv, matched_pairs.csv, summary.json, sensitivity.json, scripts. Original QD snapshot files are local sidecars and may be refreshed by their owner; hashes should be retained for exact reproduction. This analysis is intentionally separate from QD implementation and existing scoring studies; no modifications to them. Integrator: current parent coordinating Rev5.5/QD/acoustics must review the handoff, register the report and scripts/evidence in approved artifact storage, then commit and push scoped files per AGENTS.md. Do not stage other work or publish raw solve archives indiscriminately. This assistant is acting as a research lane, not shared Git integrator.

References: docs/knowledge/README.md; FAMILY_LAWS.md; typologies/throat_constriction.md; GEOMETRY_LOG.md; docs/evidence/qd_archive_elites_2026-12-16/{REPORT,GEOMETRY_DESCRIPTOR_POLICY}.md; KH-003/KH-016; docs/evidence/throat_loading_coupling_2026-11-27/README.md; docs/research/favorites_2026-11-20/THROAT_LOADING_LEVERS.md; docs/handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md; prior research on Keele, Batik EXAR, Dong 2021 and Noreland 2010. No external literature re-fetch in this execution pass.
