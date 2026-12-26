# param_practice (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

Yes to smooth delta handles on a frozen parent, which is standard aerospace practice. But this project already built most of it, and the example horn is a poor place to look for a gain.

**Three local facts**
1. The G4 family `sculpted_rosse_dir_v2p_wall_v1` already adds 8 smooth wall handles to parent 04d3561b8b20, and zero reproduces it exactly. Its 21-variable CMA run stopped at 27 of 260 solves with the seed still best. That is about 2 generations, so it is not a verdict.
2. 633722def7dc is worse than its parent on `home_w1_v1` (A1 0.714 vs 0.685).
3. Below 8 kHz the parent is near a local optimum for broad bumps. My hand fit predicts about 0.02 deg worst-plane gain, below the 0.11 deg gate. At 12.7 kHz its H beam is 47.6 deg against a 77.5 deg mean, so the owner's real target is far from converged.

**Recommendation**
- **Handles:** 8 (4 wall stations x H/V), at most 12.
- **Basis:** cubic B-spline delta, pinned at throat and lip.
- **Amplitude:** 2-3 mm probe steps, 6 mm limit.
- **Optimizer:** trust region on a linear model of the full polar/beamwidth vector, with Broyden updates. TuRBO is the fallback; avoid CMA at 60 solves.
- **Objective:** `home_w1_12k7_v1`.
- **Go/no-go first:** about 20 solves for both Jacobians (handles and original knobs). Continue only if handles reach responses the knobs cannot.
- **Proof:** equal-budget knob arm with the same optimizer, held-out frequencies, and verify-mesh re-solves of parent and finalists.

## Report

# Lane G: best practice from aero/hull shape optimization, applied to HornFab

**Access.** This lane had no shell, so no Python was run. Numbers marked *hand fit* are my arithmetic on `audit.json` and should be recomputed. PDFs marked [R] I read page by page. Sources marked [S] came through a web summarizer.

## 1. Local evidence that changes the question

**The candidate architecture mostly exists.** [measured]
- `hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py:22-35` adds C2 radial bumps at u = 0.2/0.4/0.6/0.8, separately for H (cos²φ) and V (sin²φ). Throat ring and lip are untouched, and all-zero returns the parent bit for bit.
- The host is 04d3561b8b20, the parent of the example horn (`docs/evidence/campaign_rev6_2026-12-12/science/G4_PREREG.md:45-49`).
- It ran as 13 body + 8 wall variables under CMA. It stopped at 27 of 260 solves with the seed best: F 0.685, next best 0.774 (`G4_WALL_SEGMENT.md:9-28`).
- With the default population (4 + 3 ln 21, about 13) that is about 2 generations. It shows random 21-D steps from a good point get worse, not that handles fail. [inferred]
- The validator only needs lo <= seed <= hi (lines 195-202), so pinning the body knobs with lo = hi should give a wall-only search without new code. [inferred, not run]
- `record_body.py` is still needed for hosts outside this family. `FAMILY_MAP.md:66` says that kind has no knobs, but `record_body.py:161-163` defines four; the doc looks stale.

**The example horn is not the best start.** [measured; A1 computed by hand] From the `audit.json` arms native and v_out3, with the formula in `home_fitness.py:13`:

| Horn | H mean / rms | V mean / rms | A1 |
|---|---|---|---|
| 04d3561b8b20 | 77.47 / 1.77 | 50.84 / 2.14 | 0.685 |
| 633722def7dc | 76.91 / 1.57 | 50.32 / 2.31 | 0.714 |

The +3 mm bump improved legacy J (1.989 to 1.953) but worsened the W1 score. The study README says so too (line 41).

**Below 8 kHz the parent is nearly stationary for broad bumps.** [hand fit]
- Fitting rms² as a quadratic in amplitude gives matching curvature at ±3 and ±6 mm: V along v 0.170 vs 0.160; H along v 0.201 vs 0.204; H along h 0.259 vs 0.260; V along h 0.053 vs 0.050.
- So beamwidth is close to linear in displacement over that range, which is what a Gauss-Newton method needs.
- For the joint H+V bump, V curvature at ±12 mm is about 15% below the ±6 mm value, and the slope changes sign between 3 and 6 mm. Trust radius should start near 3 mm and cap near 6 mm.
- The fitted H/V optimum is about h = -0.2, v = +1.1 mm. Predicted A1 is 0.665, a gain of 0.02. Worst-plane rms goes 2.14 to 2.12; H rms goes 1.77 to about 1.57.
- For scale: this horn's own screen-to-verify shift in V rms is +0.04 deg (2.143 to 2.184; `hf16k_existing.csv:4`), and the G4 checkpoint used a 0.11 deg gate.

**At 12.7 kHz the parent is far from converged.** [measured, one frequency] The same CSV row gives H 47.6 and V 42.1 deg at 12,699 Hz, against means of 77.5 and 50.8.
- ±3 mm bumps move the H mean by under 0.7 deg below 8 kHz. A 30 deg collapse may be out of reach for mid-wall handles and may need throat or exit changes. [inferred]
- The PoC should therefore score `home_w1_12k7_v1` (`home_fitness.py:36-45`).

**Local optimizer evidence.** [measured] With 20 shared starts and 80 solves in total, TuRBO beat CMA 3/3 on two families. Median J differences were -0.87 and -0.27, with J noise sd 0.003-0.005 (`runs/optimizer_benchmark_home_goal_2026-12-08/report.json`). Those runs started from spread-out samples, not from an optimum.

## 2. What the published work says

**Parameterize the change, not the shape.** Samareh (NASA, 2000) [R]: optimized wings differ little from the baseline, and far fewer variables are needed for the perturbation than for the shape. He also notes that FFD box points lack physical meaning, which favours wall-attached handles. https://fun3d.larc.nasa.gov/AIAA-2000-4911-MASSOUD.pdf

**Start coarse, then refine.** Anderson & Aftosmis [R], adjoint gradients, Case I drag:

| Variables | Drag (counts) |
|---|---|
| baseline | 471 |
| 7 | 274 |
| 15 | 133 |
| 31 | 41 |

- Refining to 63 variables gave no further gain, and a fixed 63-variable run stalled early.
- Progressive 7-15-31 beat every fixed set for the same wall time.
- In Case II, going from 14 to 30 variables gave no further improvement.
- They warn that over-optimizing the coarse level wastes effort. https://ntrs.nasa.gov/citations/20190001784

**Too many variables per operating point produces bumps.** Drela [R] saw one bump per sampled condition and worse behaviour between samples. His rule is that sampled operating points should scale with design parameters. Here, 24-40 frequencies x 2 cuts supports 8-12 handles; 20-30 is marginal. https://web.mit.edu/drela/OldFiles/Public/papers/Pros_Cons_Airfoil_Optimization.pdf

**Horns specifically.**
- Noreland et al. 2010 [R]: 231 variables, namely the second derivative of the offset from a reference cone, with a small Tikhonov penalty, a least-squares solver and adjoint gradients at 31 frequencies. They report that directivity control by flare changes in axisymmetric horns cost a lot of transmission efficiency. ±0.2 mm errors changed the impedance spectrum by under 2% to 6.5 kHz but up to 8% near 8 kHz. https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf
- Schmidt et al. 2016 [R]: 1,762 nodes, throat and mouth fixed, Laplace-Beltrami smoothing partly to avoid poor local optima. It took 1,789 adjoint steps and optimized impedance only. https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf
- COMSOL horn tutorial [S]: 8th-order Bernstein displacement optimized near 5 kHz gained about 1 dB on axis but created deep nulls elsewhere.

**Expensive simulator with vector output (closest match).** Koziel & Pietrenko-Dabrowska 2019 [R], a linear response model in a trust region, 10 random starts per case:

| Variables | Full finite differences | About 90% Broyden | Quality loss |
|---|---|---|---|
| 6 | 72.6 solves | 37.9 | 0.5 dB |
| 11 | 111.2 | 47.9 | 1.1 dB |
| 13 | 139.7 | 51.3 | 2.5 dB |

- That is 10-12 solves per variable with full differences and 4-6 with mostly Broyden. Broyden-only was cheapest but its design quality was poor. https://www.journals.pan.pl//Content/114014/PDF/01_MMS_4_INTERNET.pdf
- Step size matters: across 80 runs (6 variables), results varied by 4.2 dB on average and up to 18 dB. Steps of 1.5-3% were the most reliable; smaller ones fitted numerical noise. https://arxiv.org/pdf/2503.13019v1 [R]

**Least-squares DFO.**
- DFO-LS [R, values read off Fig. 4]: on problems with 25-120 variables, about 70% reached 90% of the available reduction within 2(n+1) solves and about 90% within 5(n+1). Starting with fewer than n+1 points was slower at 1-3 gradients. https://arxiv.org/pdf/1804.00154
- POUNDERS on a nuclear model [S]: 12 parameters, 108 data points, started from an existing good fit. Near-final after 25-30 iterations; Nelder-Mead was still a factor of 2 away after 300. https://arxiv.org/abs/1005.5145
- Composite BO [S], which models the vector rather than the score, cut regret by orders of magnitude on 2-5 variable tests. https://arxiv.org/abs/1906.01537

**Generic optimizers.**
- CMA-ES [S]: 1,000-1,200 evaluations on a 10-D sphere, 5,000-6,000 on harder 10-D functions; sigma 0.001-0.1 for local improvement. https://cma-es.github.io/cmaes_sourcecode_page.html
- TuRBO [S]: published tests use 1,500-20,000 evaluations with an initial box of 0.8, so 60 solves is outside its published evidence.
- SAASBO [S]: works at 50-150 evaluations but assumes few active axes. Spline handles are correlated, so the fit is doubtful. [inferred]
- Active subspaces need gradients (`docs/research/fable_architecture_2026-11-16/EXTERNAL_EVIDENCE.md:48,100`). An SVD of the finite-difference Jacobian is the affordable substitute. [inferred]

**Evidence against.** A December 2026 preprint gave seven airfoil parameterizations an equal 700-evaluation budget. None was shown to beat picking the best database shape, and five were worse. An exploratory B-spline search started from the looked-up best did beat lookup (+0.176, interval 0.019 to 0.332), but used twice the evaluations. https://arxiv.org/pdf/2612.05269 [R]

## 3. Recommended design (inferred from the above)

| Choice | Recommendation | Reason |
|---|---|---|
| Handles | 8 first; add up to 4 where sensitivity is highest | 60 solves is 6.7(n+1) at 8, 4.6 at 12, 2.7 at 21 |
| Basis | Cubic B-spline along the wall, cos²φ and sin²φ around it; end control points fixed | G4 bumps sum to 0.84 midway between stations, so equal knobs leave a ~16% ripple; B-splines sum to 1 |
| Knot spacing | Closer toward the throat | Wavelength is 27 mm at 12.7 kHz; stations are now 20% of the wall apart |
| Diagonal mode | Second stage only | ±6 mm diagonal raised V rms from 2.14 to about 4 |
| Amplitude | Probe 2 mm (12.7 kHz) to 3 mm (8 kHz); bounds ±6 mm | Section 1 fit; above numerical noise |
| Smoothness | Small penalty on second differences of handle values | Noreland, Schmidt |
| Model | Linear model of normalized SPL at each angle and frequency; compute beamwidth and the real fitness from it | -6 dB crossings can jump; Koziel optimizes the true objective on the linear response |
| Optimizer | Trust region, n+1 start, Broyden updates, re-difference poorly aligned columns | Table above |
| Fallback | TuRBO on the same rows with a smaller first box | Local 3/3 result |

`dfols` is not installed in `.venv` or the Bayesian environment; both have scipy, which is enough to write this loop.

## 4. Proof-of-concept protocol

1. **Fix the objective first.** Use `home_w1_12k7_v1`, start from 04d3561b8b20, and use one mesh policy throughout.
2. **Go/no-go, about 20 solves.** Baseline, 8 wall columns, 9-11 knob columns. Compute (a) each arm's predicted best gain inside the trust region and (b) how much of the wall response lies outside the span of the knob responses. If (b) is small, handles are redundant. Stop if the predicted gain is below the gate.
3. **Two arms, 60 solves each, counting step 2's columns.** Arm W is wall handles only; arm K is the original knobs. Same start, optimizer, score and frequencies. Without this, a gain could come from replacing CMA rather than from handles. Arm W+K is optional.
4. **Held-out checks.** Score frequencies midway between the training ones, plus the diagonal cut. Keep 8-12.7 kHz in training because it is an owner requirement.
5. **Winner's curse.** The best of 60 is biased optimistic (Smith & Winkler 2006, abstract only). Re-solve the parent and top 3 of each arm on the verify mesh and compare paired differences.
6. **Accept** if held-out worst-plane rms improves by more than max(0.25 deg, measured mesh drift), both mean angles stay in window, and throat loading does not fall. The 0.25 deg figure is proposed, not adopted (`fold_study_2026-12-10/RESEARCH_AND_NEXT.md:70`).
7. **Generalize** only after 2-3 different parents.

**Cost.** G4 averaged about 46 s per solve to 8 kHz (27 in 20.8 min). Mesh size grows from 4,462 to 10,919 unknowns at EPW 8 for 12.7 kHz; solve time there is unknown to me.

## 5. Challenges to the leading candidate

- Do not write a second handle system before trying G4 with the body pinned.
- A frozen host is normal in aerospace, but `PROTOCOL.md:106` deliberately preferred searching corrections together with the body. The W+K arm covers that.
- Expect small gains to 8 kHz. Any larger gain should come from 8-12.7 kHz, probably from handles near the throat, which G4's first station (20% of the wall) may miss.

## Key claims

- (measured) The proposed architecture largely exists: G4 family sculpted_rosse_dir_v2p_wall_v1 puts 8 smooth H/V wall handles on the same parent, with zero equal to the exact parent.
  - C:/Users/hunte/Hrns/hornlab-search/hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py:22-35,56-60,133-134; docs/evidence/campaign_rev6_2026-12-12/science/G4_PREREG.md:45-49
- (measured) The only G4 search (21 variables, CMA) stopped at 27 of 260 solves with the unmodified parent still best (F 0.685 vs next 0.774). It is inconclusive, not a verdict against handles.
  - docs/evidence/campaign_rev6_2026-12-12/science/G4_WALL_SEGMENT.md:9-28; run runs/20261212T170210Z-screen-b615db
- (measured) Example horn 633722def7dc is worse than its parent 04d3561b8b20 on the W1 score: A1 0.714 vs 0.685, V rms 2.31 vs 2.14 deg. Only legacy J improved.
  - docs/evidence/fold_study_2026-12-10/audit.json arms fold_a native and v_out3; README.md:41; A1 formula in hornlab_search/search/home_fitness.py:13, computed by hand
- (inferred) Below 8 kHz the parent is nearly stationary for broad H/V bumps: predicted best A1 gain about 0.02 and worst-plane gain about 0.02 deg, below the 0.11 deg gate.
  - Hand quadratic fit of rms^2 to the +/-3 and +/-6 mm h, v and hv arms in audit.json; not checked in Python. Gate: queue check-ins, g4_v2p_wall_seed STOP delta 0.11
- (inferred) Beamwidth response is close to linear in displacement up to about 6 mm (curvature at 3 and 6 mm agrees within about 5% in each single plane) and degrades by 12 mm, which supports a vector linear model and a 3 mm start / 6 mm cap.
  - Hand fit on docs/evidence/fold_study_2026-12-10/audit.json, parent a arms
- (measured) The parent is far from converged on the owner's 12.7 kHz target: at 12,699 Hz H is 47.6 deg and V 42.1 deg, against means of 77.5 and 50.8.
  - docs/evidence/reference_speaker_2026-12-14/data/hf16k/hf16k_existing.csv:4 (columns H12699, V12699, h_plat, v_plat)
- (published) A trust-region linear response model with mostly Broyden updates needs about 4-6 solves per variable (37.9, 47.9, 51.3 solves for 6, 11, 13 variables) versus 10-12 with full finite differences, losing 0.5-2.5 dB of quality. So 60 solves supports about 8-12 handles.
  - Koziel & Pietrenko-Dabrowska 2019, Tables 1-2, https://www.journals.pan.pl//Content/114014/PDF/01_MMS_4_INTERNET.pdf
- (published) Coarse-to-fine shape control beats a fine fixed set: drag 471 to 274, 133 and 41 counts at 7, 15 and 31 variables; refining to 63 added nothing and a fixed 63-variable run stalled.
  - Anderson & Aftosmis, Table 1, Figs 8 and 10, pp. 7-9, https://ntrs.nasa.gov/citations/20190001784 (adjoint gradients, airfoil)
- (published) Sampled operating points must scale with the number of design parameters, or the optimizer builds a bump per sampled point and gets worse in between. This is the case for held-out frequencies and few handles.
  - Drela, pp. 8-9 and 16-17, https://web.mit.edu/drela/OldFiles/Public/papers/Pros_Cons_Airfoil_Optimization.pdf
- (measured) CMA-ES is a poor fit for 60 solves: about 1,000-1,200 evaluations are expected on a 10-D sphere. Locally TuRBO beat CMA 3/3 on two families at 80 total solves (median J -0.87 and -0.27).
  - https://cma-es.github.io/cmaes_sourcecode_page.html (read via summarizer); runs/optimizer_benchmark_home_goal_2026-12-08/report.json
- (published) Changing parameterization alone may not help: at an equal 700-evaluation budget none of seven airfoil parameterizations was shown to beat picking the best database shape, and five were worse.
  - arXiv 2612.05269v1, Fig. 2, https://arxiv.org/pdf/2612.05269 (preprint, 2-D airfoils)
- (unknown) Whether wall handles reach responses the original knobs cannot is untested. Comparing the two finite-difference Jacobians (about 20 solves) would settle it before two 60-solve arms are spent.
  - No local run found that compares them; the test is proposed in section 4 of the report

## Gaps

- No shell in this lane: the quadratic fits and A1 values were done by hand from audit.json and need a Python recheck.
- Masters et al. 2017 and the companion optimization paper: full text refused (HTTP 403 at core.ac.uk and Bristol). Only search-result abstracts seen: 20-25 variables to cover the aerofoil space with SVD most efficient; the companion tested 4-40 variables.
- Duvigneau multilevel FFD (HAL returned an access-denied page), Lyu/Kenway/Martins CRM study (403), and two Koziel Scientific Reports papers (503) were not read. The 60-70% savings, 90-solve and 120-solve figures in their abstracts were seen only in search results and are not relied on.
- Not opened: Sederberg & Parry, Hicks & Henne, Kulfan CST, Vassberg & Jameson, Samareh's 1999 survey, RBF morphing originals, Bandler space mapping, He/Martins 2019 (file too large). No hull-form optimization source was read.
- TuRBO, SAASBO, composite BO, POUNDERS nuclear fit, COMSOL and CMA-ES facts came through a web summarizer, not direct reading. The POUNDERS figure is in iterations; its solve count was not confirmed.
- The John White Q&A was not located or checked; it is taken from the task brief.
- No source found gives handle counts or gains for broadband directivity optimization of a 3-D horn from a converged start. All transfer from airfoils and antennas is inference.
- Unknown: sensitivity of the 8-12.7 kHz beamwidth to wall handles, 12.7 kHz solve time per design, and whether mm-scale handles can recover a 30 deg H collapse.
- The fold study is marked non-poolable, so its rows can guide step size but should not be mixed into a new optimizer's training data.
- Pinning G4 body knobs with lo = hi was judged from the validator code only; no config was built or run. I found no evidence the G4 run was resumed past 27 solves, but searched only selected logs.
