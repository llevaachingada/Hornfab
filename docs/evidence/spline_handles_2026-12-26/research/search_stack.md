# search_stack (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

Re-optimizing locally is supportable today, but use least squares on the polar vector, not CMA on the scalar score. The 633722 host is also the wrong start for 12.7 kHz.

- **Score:** use `search.fitness: home_w1_12k7_v1` with brief `home_two_way_80x50_xo900_w500_hf12k7_2026-12-14`. `home_w1_v1` stops at 8 kHz. The throat-loading policy is not promoted.
- **Host:** parent 04d3561b8b20 scores 0.685 to 8 kHz but about 2.61 to 12.7 kHz (H 73 deg at 8 kHz, 48 at 12.7). 633722 is slightly worse than its parent on this fitness (0.714). An already solved 36 mm Crowe-X scores 1.476 and passes the 6 deg HF hold.
- **Linearity:** in the stored fold study, a +/-3 mm Jacobian predicts +/-6 mm beamwidth changes with R2 0.91-0.98. It fails at 12 mm (0.55-0.81 for joint H/V edits).
- **Sample economy:** on six stored searches, a linear model of the beamwidth vector from 20 solves ranks the next 60 at 0.89-0.97. A scalar GP manages -0.10 to 0.38.
- **Cost:** about 31 s at 8 kHz, 55-70 s at 12.7 kHz, and an estimated 2-2.5 min at 16 kHz. VRAM is not limiting.
- **Budget:** at 60 solves use about 8-12 handles with least squares, or 7-8 or fewer with CMA. BO needs a 100-row cohort first.
- **Missing pieces:** no acoustic Gauss-Newton path exists. BEAT has no shape derivatives, so adjoint stays deferred.
- **Main risk:** the linearity evidence stops at 8 kHz, and the 36 mm exit itself limits H near 12.7 kHz.

## Report

## Lane D: optimizer, scorer, mesher, solver

Labels: [M] measured (stored solves, or my CPU readout of them), [I] inferred, [U] unknown. No GPU used and no repo file changed. My helper scripts are in `C:/Users/hunte/AppData/Local/Temp/claude/s/828795270808/scratchpad/` (`fold_lin.py`, `fold_spl.py`, `lin2.py`, `gn3.py`, `hf04.py`, `scan.py`).

### Corrections to the background
- `runs/20261211T002017Z-screen-ad8ae2` is not an 11-knob search. It is a seed-only probe (`s4_probe_04d3`) with 2 rows [M]. The real 11-knob F searches on this lineage are `n420_d5f6_fit` and `hyb_ba_fit`.
- **633722def7dc is not an improvement on the current fitness.** Under `home_w1_v1` it scores 0.714 against 0.685 for parent 04d3561b8b20. Worst RMS is 2.31 vs 2.14 deg. Only v11 J improved (1.989 to 1.953). `docs/evidence/fold_study_2026-12-10/README.md:41` says "no promotion" [M].
- A better 8 kHz host exists: `e914a2d42736` (`runs/20261211T144842Z-screen-f95f7c`, same brief), F 0.590, H 76.4/1.79, V 50.3/1.70 [M].

### (a) What to score with
- **ID:** `search.fitness: home_w1_12k7_v1` (`search/home_fitness.py:39-52`; allowlist `config.py:1772`).
- **Brief:** `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_hf12k7_2026-12-14.yaml`. It has the same size5 policy, 80x50 windows and constancy as the steady brief, with `band_hi_hz: 12699.21`.
- **Grid:** `solve.screen_grid.freqs_hz` must reach 12699.21. Copy the 28-point list in `docs/evidence/hf_narrowing_candidate_designs_2026-12-14/configs/be_cx36_hv3_angles.yaml`.
- `home_w1_v1` stops at 8 kHz. An 8 kHz response scored under the 12k7 id returns 700, "unsupported" [M].
- Never rank 12k7 F against 8 kHz F, J or L_spk (`home_fitness.py:36-38`).
- **Throat loading: not promoted.** `docs/knowledge/SCORING_REFERENCE.md:5` says planned research. The experiment ids `home_nest_load_12699_*` are in-process patches, "not adopted" (`docs/evidence/reference_speaker_2026-12-14/LOADING_SCORE_2026-12-16.md`), and the config loader refuses them.
- The current load term is exactly zero for this host (min Re z 0.86 above the 0.5 threshold), so F gives no loading signal. Report R, X and mismatch beside it.

**The host fails the owner's 12.7 kHz goal** [M, stored 8 kHz response joined to cached HF solves]:

| Horn | F 12k7 | H mean/RMS | V mean/RMS | HF hold H/V (limit 6) |
|---|---:|---|---|---|
| 04d3 (36 mm) | 2.61 (19-point HF) | 74.1/8.3 | 48.4/5.3 | 21.1/11.6 fail |
| e914 (36 mm) | 2.93 | 72.7/8.4 | 48.1/4.6 | 21.5/10.2 fail |
| Crowe-X 36 mm, 2 deg (`20261214T174608Z-screen-e27674`) | **1.476** | 73.6/3.1 | 55.4/1.8 | 5.6/1.9 pass |
| Crowe-X 25.4 mm (`20261214T175112Z`) | 1.466 | 75.3/1.9 | 56.7/1.9 | 0.4/2.7 pass |

- 04d3 H runs 73.4 (8k), 54.7 (10.1k), 47.7 deg (12.7k).
- A bare 36 mm piston is only 63.9 deg wide at 12.7 kHz; 25.4 mm is 97 deg [M, computed].
- The 2026-12-24 audit concludes the 36 mm Home family cannot hold 80 deg above about 8 kHz (`docs/evidence/campaign_rev6_2026-12-12/science/HF_METRIC_AUDIT_2026-12-24.md`).
- 633722 itself: I found no solve above 8 kHz [U]. Expect it to follow its parent [I].

### (b) Solve cost, RTX 4060, freestanding quarter horns [M unless marked]

| Screen | DOF | Solve | `peak_vram_mb` |
|---|---:|---:|---:|
| 8 kHz, EPW 8, 24 freqs (148 runs, 952 designs) | median 4,484 | median 31.6 s (run medians 11.6-89.4) | about 206-270 |
| 633722 itself | 4,492 | 30.9 s | 238 |
| 12.7 kHz, EPW 6, 28 freqs (43 runs) | median 5,323 | median 55 s (16.8-104) | 398-430 at 6.4-6.8k DOF |
| 16 kHz, EPW 6, 31 freqs, large horns (6 runs) | 10.8-12.9k | 176-269 s | 1,421 at 12.9k |

- Fit for 12.7 kHz: t = 0.00138 N^1.23, so 54 s at 5,244 DOF and 68 s at 6,282.
- I meshed the 633722 grid for 12.7 kHz on CPU: 6,282 DOF as stored, 5,244 with the owner mesh policy (5 mm wall, rear factor 3) [M].
- 16 kHz for this host: about 8-10k DOF and 2-2.5 min [I].
- Highest measured dedicated VRAM on the HF ladder was 4,362 MiB with zero spill (`docs/evidence/hf_speed_2026-12-11/laneA/A7_STATUS.md`). VRAM does not constrain this work.
- EPW 6 vs the reference in the 8-12.7 kHz band: max beamwidth change 0.079 deg (same file). That is far below a 3 mm step's roughly 1.3 deg RMS effect.
- 60 solves at 12.7 kHz is about 1-1.25 GPU-h [I].

### (c) How many variables at 60 solves
Share of each run's own final gain reached by valid solve 60, December CMA runs [M; budgets differ and final bests are censored]:
- 7-8 knobs (11 runs): median 0.96, worst 0.58.
- 9-12 knobs (18 runs): median 0.70, worst 0.14.

So CMA at 60 solves suits about 7-8 knobs or fewer. The repo's own rule is about 25 solves per knob (`docs/knowledge/typologies/lean_parameters.md`).

**Closest precedent, G4** (`sculpted_rosse_dir_v2p_wall_v1`, same parent): 8 smooth H/V wall amplitudes plus 13 body knobs, sigma0 0.075, +/-6 mm. After 27 of 260 solves the untouched seed was still best (0.685 vs 0.774). It was stopped, so this is not a verdict (`science/G4_WALL_SEGMENT.md`). It is also what a 21-D scalar search from a converged start should look like [I].

**BO:** `prepare_study.py:76` and `bo/cohort.py:188` need 100 rows of one identity, so it cannot start inside a 60-solve cap. Metric-composite and Pareto refuse size5 (`campaign_size_policy.py:50`).

**sigma0/bounds:** refinement 0.05-0.12; never 0.25 or more with over 8 free keys (AGENTS.md; search-economy skill). For displacement handles use +/-6 mm bounds and a 3 mm first trust radius, per the linearity test below.

### (d) Vector least squares: nothing built, strong evidence for it
What exists:
- `geometry/sensitivity.py`: surface Jacobian only (mm, not acoustic).
- `geometry/translate.py`: damped Gauss-Newton, but on geometric descriptors.
- `search.surrogate: lq` (pycma, scalar), `bo/turbo.py` (scalar GP trust region), `warmstart.py` (mean, spread sigma, opt-in covariance).
- `knob_value.py` and `archive_learn.py`: offline random-forest readouts.

I found no acoustic Jacobian or least-squares optimizer.

**Test 1: fold study as a ready-made finite-difference set** (5 parents, 32 beamwidth bins, 0.9-8 kHz) [M]. Central Jacobian from +/-3 mm arms:

| Predicted arm | R2 range over 5 parents |
|---|---|
| single plane, +/-6 mm | 0.91-0.98 |
| H+V superposed, +/-3 mm | 0.97-0.98 |
| H+V superposed, +/-6 mm | 0.89-0.94 |
| H+V superposed, +/-12 mm | 0.55-0.81 (breaks down) |

- One-sided differences: 0.98-0.99 on the same side, 0.80-0.95 on the opposite side.
- Throat impedance is even more linear (0.98-1.00 at 6 mm); polar dB within +/-50/35 deg gives 0.88-0.97.
- Authority: about 0.35-0.7 deg RMS per mm, peak about 1-1.6.

**Test 2: stored CMA histories, global knobs, six runs** [M]. Train on the first k solves, rank the next 60 by F:

| k | linear beamwidth-vector model | scalar GP on F |
|---:|---|---|
| 12 | 0.70-0.94 | -0.09 to 0.23 |
| 20 | 0.89-0.97 | -0.10 to 0.38 |
| 30 | 0.92-0.97 | -0.14 to 0.54 |

At k=20 the vector model's top pick was the true best of the next 60 in 3 of 6 runs and within 0.002 in 2 more. The sixth pick was worse than the incumbent. This is retrospective, inside CMA's own sampling cloud.

**Headroom warning:** the three fold modes (H, V, diagonal) predict only 0.685 to 0.655 on 04d3 [I, not solved]. The 8 kHz band is nearly used up; the available gain is above 8 kHz.

**Above 8 kHz:** no fold data. A throat-side V-angle study on another parent found the response odd and close to linear, with about +/-20 deg authority at 8-9 kHz and strong coupling into H. At 11.3-12 kHz the sign depended on source phase (`docs/evidence/hf16k_entry_2026-12-01/README.md`). Handles must therefore include the throat region.

**Suggested loop** [I]: 1 host + n forward steps of 3 mm (n = 8-12), then a bounded least-squares step on log-frequency-weighted beamwidth residuals about each plane's own mean, plus angle-window and loading residuals. Solve, Broyden update, shrink or grow the radius, re-difference once. About 25-45 solves. Accept on the real F, never on the prediction. Keep lq-CMA with equal solves as the control.

### (e) Adjoint
- The installed `hornlab_beat_bem` Julia source has no Zygote, ForwardDiff, Enzyme or shape-derivative code. "Adjoint" there is the adjoint double-layer operator, plus reduced-order-model code [M, grep].
- Deferred because it needs BEAT shape derivatives with singular terms, fixed-topology morphing in every generator, and a smooth W1 stand-in (`docs/plan/HORNFAB_HF18K_ACCELERATION_PLAN_2026-12-11.md:116, 719`). It would also mean fork work under hard rule 1.
- With 8-12 handles, finite differences cost about 10 minutes, so adjoint is not needed for this proof of concept [I].

### (f) Commands and gates
Steps 1, 2, 4 and 5 ran clean on a temp copy of the 633722 grid (step 5 without `--samples`). I did not run the others.
```
$PY = ".venv\Scripts\python.exe"
1 & $PY -m hornlab_search.mesh.policy C.yaml --out N.yaml
2 & $PY -m hornlab_search.search.campaign_size_policy --config N.yaml
3 & $PY tools/horn_sections.py N.yaml --png OUT.png      # look at it
4 & $PY tools/shape_check.py N.yaml
5 & $PY tools/search_preflight.py N.yaml --samples 64 [--from-runs RUN]
6 .venv\Scripts\hornlab-search run --config N.yaml --mode screen --dry-run
7 $env:HORNLAB_GPU_LOCK="refuse"; .venv\Scripts\hornlab-search gpu-clean; nvidia-smi --query-gpu=memory.used --format=csv,noheader
8 .venv\Scripts\hornlab-search search --config N.yaml --budget 60 --mode screen
9 .venv\Scripts\hornlab-search gpu-clean; then verify --run DIR --top 3
```
`search` itself enforces size5 and the constancy rule (`cli.py:753-760`). Exit 3 means GPU busy: stop, do not retry. Unattended work goes through `tools/run_campaign_night.py`, dry-run first. More than 60 solves needs the owner.

### (g) Tests for a new generator
Model them on `tests/test_v2p_wall_family.py` and `test_design_record_body_vt.py`:
- zero handles = host bit for bit, inner and outer
- basis smoothness; protected throat ring and lip
- tampered schema or digest refused
- knob-set and bound guards; host value inside the bounds
- existing family digests unchanged
- one in-box and one oversize case through dispatch, mesh and mocked scoring; geometry failure and ceiling failure tested separately
- knob round trip and resume

Also required: append to `family_registry._added()` (never edit `grid.py`), a `FAMILY_MAP.md` row (`tests/test_family_map.py` fails without it), a family card and a geometry-log entry. Run those plus `test_design_generators_grid`, `test_mesh_build_grid`, `test_param_catalog`, `test_home_fitness_12k7`, `test_campaign_size_policy` and `test_mesh_policy`.

### Traps
1. `canonical_record_v2` hashes only the host points, not `geometry/edits.py`. Editing that file would silently change saved edited horns. A new family must hash its own kernel.
2. `record_body` is absent from `generated_knobs_families()`, so a saved edited design's knobs look unrecoverable in a fresh process (`generated.py:373-400`) [I, code reading]. Test resume first.
3. The mesh policy changes the wall from 3 to 5 mm. Re-solve the host under the same policy as control.
4. Three 2026-12-14 configs with other exits came back in 0 s with the 25.4 mm response (`20261214T173611Z`, `T173647Z`, `T173717Z`). A cache fix is logged; use a fresh cache when changing the exit.
5. Record bodies refuse mountings and accept only quarter or half spans.
6. -6 dB width can jump when lobes detach. Keep polar dB as a backup residual.
7. The score does not see shape; slice the winner.

## Key claims

- (measured) The 633722/04d3 host does not hold its angle to 12.7 kHz: F(12k7) is about 2.61 against F(8k) 0.685, with H falling from 73 deg at 8 kHz to 48 deg at 12.7 kHz. 633722 itself was not found solved above 8 kHz.
  - CPU join of runs/20261210T081511Z-screen-cb8e6f/designs/04d3561b8b20/response.npz with cache/solve/p2-b4bfdad98ff1/04d3561b8b20-370a68f88eea-bd30cd61d134 (19 points, 8-12.7 kHz), scored by home_fitness.home_w1_fitness; HF hold 21.1/11.6 deg vs limit 6
- (measured) 633722def7dc is slightly worse than its parent on the sanctioned Home fitness (0.714 vs 0.685); it improved only v11 J.
  - Rescore of runs/20261210T152135Z-screen-619e73 response; docs/evidence/fold_study_2026-12-10/README.md:31 and :41
- (measured) An already solved 36 mm Crowe-X horn is a much better 12.7 kHz starting host: F 1.476, H 73.6/3.1, V 55.4/1.8, HF hold 5.6/1.9 (passes). Its H and V means sit about 1.5 and 0.4 deg outside the windows.
  - runs/20261214T174608Z-screen-e27674 search.ndjson, design 2e92fec2ee09, exit_crowex_r18_a2, 6,513 DOF, 67 s
- (measured) Beamwidth response to smooth radial body edits is close to linear up to about 6 mm and breaks down by 12 mm, so a finite-difference Jacobian with a 3 mm step and a 6 mm trust limit is justified below 8 kHz.
  - runs/fold_study_2026-12-10 arms on 5 parents: +/-3 mm central Jacobian predicts single-plane +/-6 mm at R2 0.91-0.98, joint H+V +/-6 mm at 0.89-0.94, joint +/-12 mm at 0.55-0.81 (scratchpad fold_lin.py)
- (measured) A linear model of the full beamwidth vector is far more sample-efficient than a scalar model: from 20 solves it ranks the next 60 designs at Spearman 0.89-0.97, against -0.10 to 0.38 for a scalar GP on F.
  - Retrospective readout of six stored CMA runs (20261210T081511Z, 20261210T110453Z, 20261211T003653Z, T015220Z, T022459Z, T144842Z), 9-11 global knobs, scratchpad lin2.py
- (measured) No acoustic Jacobian, Gauss-Newton or least-squares search path exists in the repo; the existing pieces are geometric or scalar.
  - grep over hornlab_search, tools, tests; geometry/sensitivity.py (surface mm), geometry/translate.py (descriptor Gauss-Newton), bo/turbo.py (scalar GP), search/cma.py lq surrogate (scalar)
- (measured) Use search.fitness home_w1_12k7_v1 with the hf12k7_2026-12-14 brief; the throat-loading policy has not been promoted and its experiment ids are refused by the config loader.
  - hornlab_search/search/home_fitness.py:36-52; config.py:1772; docs/knowledge/SCORING_REFERENCE.md:5; docs/evidence/reference_speaker_2026-12-14/LOADING_SCORE_2026-12-16.md (status: experiment, not adopted)
- (measured) A 12.7 kHz quarter-horn screen costs about 55-70 s and well under 1 GB of solver VRAM, so 60 solves is about 1-1.25 GPU-h.
  - 43 stored 28-frequency EPW 6 runs, median 5,323 DOF and 55 s; 398-430 MB peak_vram_mb at 6.4-6.8k DOF; 633722 grid meshed on CPU at 5,244 DOF (owner mesh policy) and 6,282 DOF (as stored). The 60-solve total is extrapolated.
- (measured) At 60 solves, scalar CMA is comfortable only up to about 7-8 knobs: median 96% of final gain, against 70% for 9-12 knobs with a worst case of 14%.
  - 29 December CMA histories from runs/*/search.ndjson (11 runs with 7-8 knobs, 18 with 9-12); budgets differ and final bests are censored
- (measured) The closest precedent, 8 smooth wall amplitudes searched with 13 body knobs on the same parent, had not beaten the untouched seed after 27 of 260 solves; it was stopped, so it is not a verdict.
  - docs/evidence/campaign_rev6_2026-12-12/science/G4_WALL_SEGMENT.md; runs/20261212T170210Z-screen-b615db
- (inferred) Broad mid-body bumps alone offer little below 8 kHz on this host: the three-mode linear model predicts only F 0.685 to 0.655.
  - scratchpad gn3.py, optimum of the fold-study Jacobian for parent A within +/-6 mm; not solved
- (measured) A 36 mm exit itself limits H near 12.7 kHz: a flat 36 mm source is about 64 deg wide there, a 25.4 mm source about 97 deg, and a one-body exit control moved H from 63 to 75 deg.
  - Piston formula (computed); docs/evidence/acoustic_audit_senior_review_2026-12-14/ADJUDICATION.md:240-247

## Gaps

- Linearity of small wall edits above 8 kHz is not measured on this host. The fold study stops at 8 kHz, and the only HF evidence is a V entry-angle study on a different parent.
- I found no solve of 633722def7dc above 8 kHz; its 12.7 kHz behaviour is inferred from its parent.
- The least-squares loop is untested. All vector-model evidence is retrospective, on global knobs or three broad bumps, not on local spline handles.
- 16 kHz solve time and DOF for this host are interpolated from other horns and mesh ladders, not measured.
- The 12.7 kHz scores for 04d3 join two meshes at 8 kHz; I did not compute the seam mismatch for that join.
- The resume problem for edited record bodies comes from reading the code; I did not run a resume.
- I did not run horn_sections, the run --dry-run command, search_preflight with --samples, the night runner or any pytest target.
- SEARCH_MATH_DOSSIER and the BROADBAND_SOLVER plan were only searched for gradient and adjoint passages, not read in full. cma.py, cma_me.py and evaluate.py were searched, not read end to end.
- The CMA convergence shares are relative to each run's own final best with different budgets, so they overstate convergence for short runs.
- No web sources were opened in this lane; literature mentions are as cited in repo documents.
