# Home campaign queue audit - findings for senior review

Date: 2026-12-11. Scope: every night in the successor controller
(`r2 -> system8 -> v12diag -> r3 -> freeform_hybrid_2026-12-11`) plus the held `r4`.
Every number below is read from the stored summaries, read-outs or `search.ndjson` named next to it.
This is an audit and a brief for research/system/geometry follow-up, not a launch authorization.

## 0. Identity and comparison rules

- Home brief content `d5f27c726b67...` (`home_two_way_80x50_xo900_w500_steady`), objective v11,
  `search.fitness: home_w1_v1` (F) for most arms; `terms.J_v11` is the native J.
- F, J and W1 are separate columns. Never rank F against J; never rank a `home_w1_v1` run against a
  native-J run as one leaderboard. Verify and screen are separate cohorts.
- All horn solves are ideal-source, 10 m, `beat_cuda`, 23x45 balloon unless the read-out says verify
  (29 frequencies) or dense 45x91. A2/A4 are `COARSE_GRID` on the 23x45 cohort.
- Every number is a model observation, not a measured driver or a built speaker.

## 1. Queue timeline and outcome

| Night | Result | Elapsed / jobs | Key artifact |
|---|---|---|---|
| `r2` | exit 0; 656 screen / 465 W1-eligible; 15 verify / 15 eligible | 5 h 04; 13 jobs | `docs/evidence/campaign_home_2026-12-11/READOUT_campaign_home_2026-12-11_r2.md` |
| `system8` | exit 0; 11 jobs; fixed-pose/system diagnostics only | 1 h 28 | `docs/evidence/sys_block_2026-12-11/readout.md/readout.md` |
| `v12diag` | exit 0; frozen 963 responses / 947 designs; no promotion | 78 s + 5 s | `docs/evidence/v12_diag_2026-12-11/readout.md` |
| `r3` | exit 0 after STOP; Crowe-X + verify, biradial + verify, hyb_ba + verify; `hyb_ab`/readout skipped | ~2 h | `docs/evidence/campaign_home_2026-12-11/READOUT_campaign_home_2026-12-11_r3.md` |
| `freeform_hybrid_2026-12-11` | exit 1; osse + biradial searches 0 W1-eligible, verifies refused, readout ok | 41 min | `docs/evidence/campaign_home_2026-12-11/READOUT_freeform_hybrid_2026-12-11.md` |
| `r4` | **HELD**, not in controller; three 249-eval n4xx extensions + TuRBO | 13 h timeout cap | `runs/nights/campaign_home_2026-12-11_r4.yaml` |

## 2. r2 - narrow resumes, verifies, control

Search results (`runs/<id>/search.ndjson`, `summary.jsonl`):

| Search | Rows | Best objective (F unless native) | Notes |
|---|---:|---:|---|
| `n420_d5f6_fit_c2` | 161 | 0.807869 F | best `31fa70323106` |
| `n420_d5f6_v11_c2` | 172 | 2.43704 J | native control |
| `n400_748a_fit_c2` | 161 | 0.940847 F | |
| `n420_2964_fit_c2` | 161 | 0.781749 F | best `d18619ed243c` |

Verified cohort (15 observations, 15 W1-eligible; read-out section "Verify"):

| Design | F | J | W1 worst | H mean/rms | V mean/rms | Width x height x depth mm |
|---|---:|---:|---:|---|---|---|
| `d18619ed243c` | 0.7774 | 2.0777 | **2.376** | 76.7/2.20 | 52.7/2.38 | 419.9 x 322.7 x 266.7 |
| `c0c68e441525` (control) | - | **1.8416** | 2.508 | 76.4/2.50 | 50.2/2.51 | 419.2 x 314.3 x 278.3 |
| `31fa70323106` | 0.8065 | 2.1286 | 2.499 | 77.3/2.17 | 52.5/2.50 | 419.4 x 337.2 x 275.9 |

Outcome: the F/W1 arm wins on W1 (2.376) but the matched v11 control wins on native J
(1.8416); no single winner. The control's verify J is the strongest J in the campaign.
TuRBO `turbo_narrow` failed (`AttributeError: BRIEF=None`; one-line tool guard fixed after the run).
CMA-ME `qd_n420_d5f6_w1` failed in seed logging (`TypeError: type str doesn't define __round__`;
`cma_me.py:1440`); partial run `runs/20261211T124014Z-screen-2f6350` retained; fix is still OPEN
and must land before a QD rerun.

## 3. system8 - installed fixed-pose diagnostics

Every row is `fixed_pose_control`, `absolute_spl=false`, D-20 diagnostic only; no winner and no
system merit. Key J8 numbers (`readout.md/readout.md`):

- Raw LR4 sum ripple: LEAD-500 12in **25.78 dB**, 10in 20.43; LEAD-420 12in 21.40, 10in 19.97;
  W1-2 12in 33.42; W1-3 12in 19.51. J8 computed **no masked ripple**; the 3.3-6.8 dB range is
  vertical cancellation p90, not a masked ripple. The raw LR4 sum is the phenomenon; the polarity/
  null-angle pair is the honest diagnostic.
- The +1 polarity has no resolved null on LEAD-500 12in or W1-2 12in (the 2.50 deg null belongs
  to LEAD-500 10in and LEAD-420 12in +1); the -1 polarity
  resolves near the `asin(c/2df)` oracle: -0.73/-0.91 deg on those cases, -1.92/-3.10/-3.66/-3.85
  on the others. The null-angle comparison is the honest system diagnostic.
- E_level vs the analytic rigid piston is 2.48-3.22 dB, accepted, 15 frequencies; this is a
  level-only proxy, not a driver model.
- Pose sweep (LEAD-500 12in): raw ripple, vertical cancellation p90 and null angle are nearly
  unchanged at x=25/50/100 mm and y=50 mm; the x=50/y=50 pose is the outlier (oracle 28.63 deg,
  raw 27.69/4.15). The repeat J4 run is within the same numbers; no repeatability failure was
  recorded.
- The read-out was written to a **directory** `readout.md/` because `--out` was given a `.md` path.
  Contents are valid; the path is a tooling defect.

## 4. v12diag - diagnostic only

Frozen 963 responses / 947 designs, 10 runs; no promotion. A1/A3/A5/A7 supported; A2/A4
`COARSE_GRID` (946 of 947); A6 stored. Composite coefficients 3/1.5/1/1.5/1.5/1/0.5. Top-10
overlap: 0/10 with V11, 5/10 with F, 5/10 with W1; Spearman V12-W1 0.952, V12-F 0.826,
V12-V11 0.0. Leave-one-term-out: removing A1 drops top-10 overlap to 2; A5 changes 10 members,
A3 4, A7 6; A4/A6 are inert. The V11=0 correlation is a cohort/data effect (F-run V11 terms are
not a comparable leaderboard), not evidence against V11. Treat V12 as a mechanism diagnostic, not a
score.

## 5. r3 - the real alternatives and the winning basin

| Arm | Rows | Best F | Best J | Best W1 | Verify |
|---|---:|---:|---:|---:|---|
| Crowe-X (`osse_rollback`) | 30 (watchdog) | 2.7381 | 9.2095 | 6.4706 | refused: no W1-eligible |
| biradial (Keele partial) | 120 | 2.7119 | 12.3233 | 6.5328 | refused: no W1-eligible |
| hyb_ba (`sculpted_rosse_dir_v2p`) | 151 | **0.627363** | 2.2521 | **1.9011** | **4/4 ok** |

Verified `hyb_ba` design `4086770a3c43`:

- **F 0.6289, J 1.9591, W1 1.8907**
- H mean 76.83, H rms 1.875; V mean 50.78, V rms 1.891; angle miss 0; load 0; size 0.
- Dimensions **456.8 x 313.8 x 278.6 mm** (<=500 width, <=390 height, <=300 depth).
- Screen best `5f97d52b0b2d` F 0.6274, J 2.2521, W1 1.9011, 457.5 x 310.0 x 272.9 mm.
- Best native J within the same verify set is `7b8c0a55d1f3` J 1.9538 (verify W1 1.912; the
  1.983 is a screen value); the r2 control
  1.8416 remains the campaign's best J.

Geometry comparison with the r2 leader `d18619ed243c` (same generator):

| Knob | r2 `d18619` | hyb_ba `4086` | Difference |
|---|---:|---:|---:|
| `g_width_mm` | 419.91 | **456.78** | +36.9 |
| `g_height_mm` | 322.71 | 313.78 | -8.9 |
| `g_angle_d_deg` | 24.25 | 23.86 | -0.39 |
| `g_angle_h_deg` | 37.16 | 36.98 | -0.18 |
| `g_angle_v_deg` | 25.80 | 24.75 | -1.05 |
| `g_apex_radius` | 0.41695 | 0.42512 | +0.0082 |
| `g_apex_radius_v` | 0.31364 | 0.31472 | +0.0011 |
| `g_apex_shift` | 0.76356 | 0.77939 | +0.0158 |
| `g_apex_shift_v` | 0.76562 | 0.79458 | +0.0290 |
| `g_k` | 3.2083 | 3.1976 | -0.0106 |
| `g_q` | 2.1597 | 2.1869 | +0.0272 |
| `g_exponent` | 4.8258 | 4.8258 | 0 |
| `g_tmax` | 0.97703 | 0.97703 | 0 |

The most visible difference is the **wider mouth**: r2's narrow arms had width bounds 350-420 mm
(compact seeds at 0.987/0.998/0.999 of the upper bound: n420/fit 414.55/420, n400 399.60/400,
2964 419.35/420), while `hyb_ba` allowed 410-510 mm and found
456.8 mm. Same exponent/tmax as r2; the gain is in the width/aspect/apex basin, not a new surface
law, but the controlled pair has not run. `hyb_ab` (exponent 4.2 / tmax 0.92998) was not run
because the STOP held it after `hyb_ba`.

## 6. freeform_hybrid - failed corridor admission

| Arm | Rows | Best F | Best J | Best W1 | H/V mean | Verify |
|---|---:|---:|---:|---:|---|---|
| `freeform_osse_home_fit` | 40 | 3.2374 | 6.6479 | 4.9509 | 70.7 / 56.7 | refused: no W1-eligible |
| `biradial_home_fit` | 40 | 4.4541 | 17.7751 | 9.7592 | 71.3 / 55.4 | refused: no W1-eligible |

Both seeds were physically built (513 x 388 x 223 mm osse; 373 x 326 x 203 mm biradial) and passed
size/mesh/preflight 64/64, but the realized W1 means sit outside 75-85 H / 45-55 V. More budget on
these seeds is not the answer; the seed/bounds need a corridor-targeted geometry.

## 7. Tooling findings (real defects, not excuses)

- `pin-plan` exits 1 on all four r2 runs: `run.json has no cma_covariance`; cannot recommend pins.
- `narrow` exits 0 but **0 bound changes** on all four; the box is not the limiter for those runs.
- `report` warns `cov_profile`, `di_roughness`, `flat_cv` are unknown to the scalar and ignored;
  the v1-v4 breakdown drops `cov_profile` and `flat_cv`. Stored v11 J is unaffected.
- Design Intelligence ran on generation `20261211T140811Z-95790024b1`; 640 scoped rows, 640
  descriptors. `improve` found only one observed finding per target; all plans are P3,
  `draft_unapproved`, 3 solves. Strongest: `c0c68 g_height` 306.909/321.699 mm (5 toward
  precedents); `d18619 g_height` 314.917/330.511 (miss 0.24-0.66 deg vs >=1.0 acceptance,
  `noise_floor:null` — underpowered). `f9e06` V-wide has no registered V operator.
- Census has no controlled pairs (4517 P3 candidates fail `brief_sha`); verify siblings are inline
  `runs/<run>/verify/designs` and are not discovered by Explorer/DI. The “verify first” DI advice
  is stale for this cohort.
- system8 J8 wrote `readout.md/` as a directory; valid content, bad path.

## 8. What the queue achieved against its design intent

- **r2:** the narrow/verify/control pass did its job. The F/W1 and native-J tracks improved to a
  verified 2.376 W1 and 1.8416 J, but they are different designs.
- **system8:** produced the honest installed-system diagnostic (raw cancellation, polarity, null
  angle, pose) and no winner; it did not become a false product claim.
- **v12diag:** produced a bounded diagnostic, not a score; A2/A4 cannot be trusted at 23x45.
- **r3:** the true alternative compact seeds (Crowe-X, biradial) failed the corridor; the winning
  result came from the **hyb_ba basin**, not from a new typology. That is a geometry result, not an
  optimizer-budget result.
- **freeform:** the first true-freeform attempt failed corridor admission; needs re-seeding.
- **r4:** correctly held. The 3 x 249 n4xx block would repeat the narrow-width boxes that the
  winning design already escaped.

## 9. Open questions for research / systems / geometry

1. Does mouth width 456-460 mm at 80x50 remain a constant-angle, low-wobble solution across the
   band, or is it a local optimum of the 23x45 W1 measure? Need dense/verify and a controlled
   420 vs 457 width pair at identical other knobs.
2. What termination/rollback or `finish_start` feature should be added to the winner? The code
   parses `finish_start` but passes a zero-amplitude `Finish()`; the doc/implementation mismatch
   must be resolved before claiming a termination study.
3. What freeform seed/bounds put H 75-85 and V 45-55? The current osse/biradial seeds are 70-73 H
   / 55-57 V; the next freeform attempt needs a corridor-centered seed, not more budget.
4. What is the minimum credible two-way system? The system block has no admissible system winner,
   a piston woofer model, and raw crossover nulls; what measurements (driver impedance/frequency
   response, phase, cabinet/port, polar) are required before a build claim?
5. Which white-paper claims about horn optimization, mouth termination, directivity and
   woofer/horn matching actually apply to a 500 x 390 x 300 mm home horn at 900 Hz, and which are
   non-CD/PA-scale extrapolations?

## 10. Artifact index

- r2: `READOUT_campaign_home_2026-12-11_r2.md`; `runs/nights/campaign_home_2026-12-11_r2/summary.jsonl`.
- system8: `docs/evidence/sys_block_2026-12-11/readout.md/readout.md` and `readout.json`.
- v12diag: `docs/evidence/v12_diag_2026-12-11/readout.md`, `readout.json`, `PREREGISTRATION.md`.
- r3: `READOUT_campaign_home_2026-12-11_r3.md`; `runs/20261211T144842Z-screen-f95f7c/verify/search.ndjson`.
- freeform: `READOUT_freeform_hybrid_2026-12-11.md`; `runs/20261211T160728Z-screen-b0a825`,
  `runs/20261211T162622Z-screen-d7304f`.
- geometry: `docs/research/typologies/freeform_hybrid_portfolio_2026-12-11.md`.
- DI: `docs/evidence/design_intelligence_r2_2026-12-11/READOUT_design_intelligence_r2_2026-12-11.md`.
- queue: `SUCCESSOR_MANIFEST_2026-12-11.md`.
