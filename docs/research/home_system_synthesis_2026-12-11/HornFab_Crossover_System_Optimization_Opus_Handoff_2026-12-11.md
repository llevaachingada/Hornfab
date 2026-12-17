# HornFab | Crossover-aware home hi-fi optimization
**Senior implementation + five-day queue handoff | 2026-12-11**  
**Audience:** Opus orchestrator / senior acoustic and applied-math agents. **Status:** research proposal supported by archived BEM and CPU screening; not an approved production objective or queue mutation.  
**Repository at audit:** `C:/Users/hunte/Hrns/hornlab-search`, HEAD `1118023c`, Explorer generation `20261211T140811Z-95790024b1`.

## 0. Executive decision brief

Integrate the horn/woofer crossover work into the existing system-evaluation, objective-replay, and adaptive queue architecture rather than creating another optimizer. The primary home product is still a compact, smooth, constant-directivity two-way horn system, not an MEH. Do not weaken the owner's constant-angle rule. The new priority is **complete-system radiation quality and physical integration**, alongside intrinsic horn quality.

- **Protect existing strong CD lineages and in-flight implementation fixes.** The archived audit does not justify canceling productive searches or changing global J weights. Reuse existing W1/home fitness and replay infrastructure. Add versioned system-aware diagnostics first.
- **Prioritize 12-inch + 1.4-inch HF1440 at 800–900 Hz**, with 10-inch as the spacing-favorable alternative and 15-inch as a comparison. A lower crossover is not automatically better: loading, distortion, cone behavior and center spacing determine feasibility.
- **The critical new geometry variable is vertical packaging**, not just width or volume. Shorter 220–280 mm horns, especially compact Klangfilm variants, can outperform taller standalone CD winners in crossover integration. Preserve 300–390 mm controls and test the trade, do not hard-delete them.
- **Retain constant 80° H / 50° V above their specified knees**; optimize controlled LF widening to the actual installed woofer. Separate loading onset, H/V pattern-control onset, and safe electrical/acoustic crossover.
- **First GPU spend: a small calibrated installed-system matrix, then adaptive geometry continuation.** CPU replay can cheaply rank and screen existing horns; use GPU only where geometry/installation changes require it. Do not perform a new BEM solve for each DSP crossover choice.
- **A separate shallow LF waveguide or flared/recessed woofer baffle is credible** (JBL PD6212/95, Crowe 1798). But matching the isolated polar does not remove the separation-induced interference. Begin with geometry and spacing, then compare LF shaping; MEH is not required.

## 1. Binding goals and integration constraints

Existing owner rules (see `AGENTS.md`, `docs/evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md` and registered brief) supersede earlier chat suggestions. Do not interpret a coverage corridor as permission to wander within it.

| Requirement | Retain / proposed study |
|---|---|
| H directivity | One steady angle within 75–85°, nominal 80°, 900–8000 Hz |
| V directivity | One steady angle within 45–55°, nominal 50°, 1600–8000 Hz |
| Below V knee | Smooth widening toward chosen woofer's installed radiation; not an arbitrary free corridor |
| H vs V weighting | Equal per-plane importance; quantify mean and RMS wobble separately |
| Current envelope | Preferred 500 × 390 × 300 mm; evaluate shorter height classes without silently modifying existing envelope policy |
| Crossover | Existing 900 Hz reference; 800–1100 Hz primary comparison; 700 Hz conditional HF1440 exploration, higher frequencies diagnostic |
| HF interface | Separate 1-, 1.4-, 2-inch driver cohorts; HF1440 nominal 18 mm throat radius in repo, manufacturer min 700 Hz under specified conditions |
| Fidelity | Screen and verify remain distinct; retain solver, mesh, source, mount, grid and response identity; compare J only within objective/brief identity |
| Execution | One checkout; frozen contracts; no installed-package edits; no new solver/mesher; use pinned stack, existing queue gates and parent integrator |

Existing `home_w1_v1` (opt-in, W1-based fitness) and v11 J have separate semantics. The new system evaluator must not be disguised as an existing objective version, nor rank W1, J and a system metric on the same numerical leaderboard. Prioritize using the existing architecture; where a field/identity contract is missing, raise a contract gap rather than inventing a production key.

## 2. Actual HornFab evidence, not literature conjecture

### 2.1 Existing installed BEM evidence (higher relevance than piston screen)

`docs/evidence/home_next_2026-12-09/SNAPSHOT.md`: 11 starred horns × 10/12-inch cone = 22 installed cases; normalized complex fields, ideal phase-aligned LR4, port omitted. At near-900-Hz bin, worst ±10° vertical losses are 1.26–2.63 dB (10-inch) and 1.34–2.28 dB (12-inch). Deep dips still occur farther off-axis.

| Favorite | Installed C-C 10/12 (mm) | Worst ±10° at ~900 Hz, 10/12 (dB) | Deepest V dip near 900 Hz, 12-inch |
|---|---:|---:|---|
| FAV-001 | 376 / 415 | -1.95 / -2.16 | -29.5 dB at +27.5° |
| FAV-006 | 358 / 397 | -1.80 / -1.80 | -32.4 dB at +25° |
| FAV-007 | 327 / 366 | -1.50 / -1.70 | -30.0 dB at +30° |
| FAV-008 | 372 / 411 | -2.63 / -2.00 | -17.0 dB at +30° |
| FAV-009 | 310 / 349 | -1.26 / -1.34 | -25.3 dB at +35° |
| FAV-010 | 369 / 408 | -1.74 / -1.61 | -15.7 dB at +30° |
| FAV-011 | 323 / 362 | -1.29 / -1.45 | -24.1 dB at +32.5° |

FAV-009 and FAV-011 are valuable compact integration controls even if they miss the current standalone target. FAV-006 is a useful pattern-match comparator. `docs/evidence/home_goal_2026-12-08/woofer_secant.txt`: installed 12-inch V coverage across 11 cases, approximately 117–135° at 900 Hz and 70–80° at 1600 Hz; secant slopes -52.3 to -66.4°/oct (median -56.7). This is **case-specific installed-cone evidence**, not a universal fixed profile. Existing example FAV-001 cone approximately 100° H / 118° V at 900 Hz.

### 2.2 New 60-horn archive screen (CPU only)

70,057 observations in current snapshot; 27,067 passed broad data/shape/angle prefilter; 991 best-per-run candidates. Stratified sample of 60 distinct design hashes, 54 screen / 6 verify, 13 configuration-name buckets: freeform/folded 20; Crowe-X, rollback, OSSE, beak, apex, sculpt, hybrid, Keele/biradial, Klangfilm 4 each; R-OSSE 2; dimple and OSSE–tractrix blend 1 each. This is a selected cohort, not an unbiased estimate of the whole library. Two pairs have identical printed results. JMLC/Iwata not separately represented; add targeted controls later, not by claiming these were already evaluated.

720 horn/woofer/XO cases: 60 × 3 cone models × 4 crossovers (800, 900, 1000, 1100 Hz). Actual saved complex H/V fields, beamwidth, dimensions and normalized throat resistance. Export contains 900-Hz baseline and lowest heuristic-cost crossover for each pairing (360 rows).

| Metric at 900 Hz | 10-inch | 12-inch | 15-inch |
|---|---:|---:|---:|
| H and V pattern mismatch ≤3 dB, count /60 | 42 | 60 | 59 |
| Worst ±10° V ≥-3 dB, count /60 | 60 | 60 | 57 |
| Worst ±25° V ≥-10 dB, count /60 | 6 | 2 | 0 |
| All exploratory pairing gates, count /60 | 4 | 1 | 0 |
| Median H mismatch, dB | 2.5 | 1.0 | 1.2 |
| Median V mismatch, dB | 0.8 | 0.3 | 0.2 |
| Median worst ±10° V, dB | -1.6 | -1.9 | -2.2 |
| Median worst ±25° V, dB | -14.2 | -15.8 | -22.0 |
| Median ideal point-source first null, deg | 39.0 | 35.3 | 31.3 |

20/60 satisfy H/V mean windows, each ≤4° RMS wobble and width ≤500 mm (exploratory selection; not a complete envelope or acoustic pass). None of these 20 passed every pairing screen at 900 Hz or at the heuristic-selected crossover. **Do not claim no crossover is feasible:** the heuristic minimum is not an exhaustive feasible-set check, the thresholds are proposals, and −10 dB at ±25° is not a true 50° −6 dB coverage spec. The 800 Hz screen generally reduces spacing interference but often loses loading; 55/60 12-inch cases had lowest heuristic cost at 800 Hz, only 17/60 of selected crossover cases met the loading threshold. Four Klangfilm variants were the only designs passing all preliminary gates for at least one selected woofer/crossover combination. They miss upper-band steadiness. This motivates research, not immediate selection of a production horn.

**Method and caveats to carry forward:** H/V mismatch = RMS of normalized SPL difference over an octave centered at XO, H ±10–40°, V ±10–25°, equal sampled weights; not a full-sphere match. Summation used normalized saved complex fields, ideal acoustic LR4 weights and both vertical translation signs (worst retained), piston cones, on-axis alignment, 10 mm physical gap. Frame OD / Sd = 261 mm / 320 cm² (10); 315 / 522 (12); 390 / 850 (15). The 12-inch effective radius was scaled using `quick_two_way.TWELVE_INCH_FACTOR` (~0.684 frequency factor from three independent tests); 15-inch is illustrative. Censored/invalid angles, field phase-reference conventions, coarse-grid interpolation and source-reference alignment require validation before production use. Complex interpolation may artificially reduce amplitude if phase varies quickly. The screen uses solve-domain bounds, not verified cabinet fit. Missing port, cabinet diffraction, depth setback, mutual scattering, driver response, nonlinear distortion and bass constraints. Near-window results are indicative; wide-angle predictions are unverified. The 3 dB, -3 dB, -10 dB and Re z ≥0.70 cutoffs are exploratory, not standards or safety certification. Re z sampled at XO is not a band-wide load or CD-protection test. Avoid false precision from rounded exports.

### 2.3 Candidate bank: use exact hashes and independent controls

H/V columns = mean ± RMS degrees over H 900–8000 / V 1600–8000. Size = saved W × H × D mm. Re z normalized at 900 Hz. Wide = worst modeled V level within ±25° across overlap octave with representative 12-inch. Rows are hypotheses for installed re-evaluation, not a production ranking.

| Candidate / hash | Size | H / V | Re z | Wide 900 / 800 Hz | Role |
|---|---|---|---:|---|---|
| Klangfilm R5 `9398657f75fe` | 354×222×220 | 71.2±7.6 / 53.9±8.0 | 1.23 | -9.9 / -7.8 | shortest strong-load control |
| Klangfilm R1 `ea0fe07911c3` | 387×227×230 | 75.3±9.4 / 54.4±6.1 | 1.52 | -10.2 / -7.9 | improve constancy |
| Klangfilm beak `01d44b95d117` | 431×232×264 | 73.5±10.1 / 47.5±5.1 | 1.66 | -11.1 / -8.5 | alternative construction |
| Klangfilm PM5 `e3225da2241d` | 395×244×263 | 74.5±6.8 / 52.7±6.3 | 2.08 | -11.4 / -8.8 | balanced compact lineage |
| OSSE/Hypex hybrid `bc883f25e3f6` | 467×209×170 | 74.2±4.1 / 54.4±5.5 | 0.52 | -8.9 / not selected | especially short; loading needs work |
| Dimple `ed03d259dd8e` | 411×292×209 | 74.6±3.8 / 46.3±7.0 | 0.73 | -12.2 / not selected | shallow alternative |
| Apex `0523bad3409d` | 470×306×303 | 76.2±2.4 / 47.5±1.2 | 1.01 | -15.6 / -11.2 | best bridge of CD and lower XO loading (Re z ~0.70 at 800) |
| R-OSSE direction reseed `bd459bb8bc7b` | 455×305×278 | 77.2±2.0 / 49.6±1.3 | 0.89 | -15.0 / -10.9 | good compact CD baseline |
| Fold B `8cebebf89fe7` | 444×312×279 | 76.1±1.8 / 49.9±1.7 | 0.87 | -15.3 / -11.1 | existing strong CD lineage |
| Next A `d22f9a6d46cd` | 455×314×273 | 77.6±2.2 / 50.8±1.6 | 0.88 | -15.5 / -11.2 | verify-tier reference |
| Fold A / LEAD-500 `04d3561b8b20` | 479×317×275 | 77.5±1.8 / 50.5±1.7 | 0.86 | -15.7 / -11.3 | existing repeat-installed anchor |
| N420 `d18619ed243c` | 420×323×267 | 76.6±2.3 / 52.3±1.8 | 0.75 | -15.5 / not selected | narrower width comparator |
| Rollback `09fefc6e63da` | 500×390×286 | 81.0±3.0 / 55.0±2.9 | 1.18 | -20.5 / -14.7 | loading-rich tall control |
| Crowe-X verify `0b25ffdcfe4d` | 500×345×208 | 74.9±2.5 / 54.8±1.3 | 0.35 | -15.4 / -11.3 | low-loading but good constancy control |

The initial audit selected by common descriptor score, not W1/J. Before reusing a seed, resolve its exact saved artifact, generator contract, driver exit, family, fidelity and branch; some hashes have multiple observations. Dec 11 R3 W1 readout also reports a newer promising hybrid `5f97d52b0b2d` (457.5×310×272.9, H77.6±1.90, V51.1±1.82, W1 worst 1.901). It was **not evaluated in the 60-horn screen**; include as a current-leader control if compatible.

## 3. Physics and architecture decisions

### 3.1 Center-spacing constraint

For two vertically separated equal-amplitude, phase-aligned ideal point sources at crossover, relative amplitude is `|cos(pi * d * fc / c * sin(theta))|`, where `d` is C-C separation, `fc` crossover and `c=343 m/s`. First null at `asin(c/(2*d*fc))` if defined. Central −6 dB interference-only width approximately `2 asin(c/(3*d*fc))` (clamp to hemisphere). For a 50° width use `d <= c/(3*fc*sin(25°))`. With 10 mm flange gap and 315 mm frame, estimated allowable horn height is `2*(d_mm-10)-315`. This is a benchmark, **not a universal aperture law or a full-system bound**; individual directivity and phase can narrow, shift or reshape the result.

| XO | 10-inch height budget | 12-inch | 15-inch |
|---|---:|---:|---:|
| 700 Hz | 492 mm | 438 mm | 363 mm |
| 800 Hz | 395 mm | 341 mm | 266 mm |
| 900 Hz | 320 mm | 266 mm | 191 mm |
| 1000 Hz | 260 mm | 206 mm | 131 mm |
| 1100 Hz | 211 mm | 157 mm | 82 mm |

Real installed gaps differ: FAV-009 screen estimate 327 mm vs installed 349 mm (12-inch). Do not use nominal height to infer actual acoustic-center position or translate installed global fields a second time. Report actual C-C, setback, listening distance, phase/delay and uncertainty. At 900 Hz, 12-inch + 305-mm horn is ~320 mm C-C nominal, already beyond the simple 50° benchmark; a 222-mm horn is ~279 mm. The owner permits V widening below 1600 Hz: treat full ±25° crossover radiation as an optimization trade, not an unconditional requirement of the current brief.

### 3.2 Candidate system architectures (ordered by near-term value)

1. **Stacked single cone + compact horn, tight fit:** baseline. Explore rear/flush mounting, shared cabinet baffle, lip blending, safe minimal clearances, cabinet step, acoustic setback and physical tilt. Reduce V dimension while keeping adequate H mouth and loading. Run installed system checks on representative short and tall controls.
2. **Separate shallow front-loaded woofer flare / mini-waveguide:** smooth transition from cone perimeter to larger/asymmetric mouth, sealed or reflex rear box. Optimize upper bass/midrange pattern near XO, not deep-bass horn loading. Use unflared, same-width baffle control and matched bass box. Initial research-only parameters: depth (0, 30, 60, 100 mm), horizontal/vertical mouth sizes, lip radius and shape; these are study variables, NOT proposed production config keys. Ensure surround travel, frame clearance, no occlusion or cavity resonance. Avoid increasing C-C more than the gain warrants. JBL PD6212/95 (12-inch, 850 Hz, 90×50 nominal, separate rotatable LF/HF waveguides) is proof of architecture, not proof of full-range home performance. Crowe 1798 shows a shallow front horn on a reflex cabinet; designer's claimed response is not independent proof of our target.
3. **Symmetric arrays of smaller woofers:** horizontal pair can narrow H, vertical pair can narrow V; two axes need additional degrees of freedom. Test symmetric W–H–W, horizontal flanks, 2.5-way shading/stepped XO and pair-wise symmetric filters analytically before meshing. Spacing creates new lobes; side-by-side does not solve vertical separation unless the acoustic layout changes. EAW QX shows four-woofer precedent; not a size-compatible template. Avoid expensive array campaigns until single-cone baseline passes.
4. **Slot/manifold/constriction / acoustic lens:** potential aperture shaping, but evaluate cavity modes, pressure, impedance, phase, compression and sensitivity to manufacture; smooth no-slot comparator mandatory. Do not treat linear BEM as distortion prediction. A woofer waveguide can improve matching but may also narrow V excessively and worsen the summed beam. Cardioid ports principally address rear/side radiation, not automatically 50° V control. MEH/coaxial/shared aperture remains a separate long-horizon control, not a dependency for the next five days.

## 4. Implementation architecture: one reusable evaluation pipeline

**Reuse first.** Inspect the narrow existing anchors in §7, not the entire repository. Implement a research evaluator with provenance and capability gating, then register a separate objective/fitness only after validation. Keep intrinsic scorecards and complete-system scorecards independently visible. Proposed data fields below are semantics, not authorized schema keys.

| Layer | Required metrics / operation |
|---|---|
| A. Intrinsic | Existing strict H/V mean/constancy, W1/CD metrics, first-crossing beamwidth + censoring, main-lobe connectivity, sidelobes, resonance/ripple, complex throat impedance, dimensions. Preserve J and W1. |
| B. Compatibility | Actual mounting and C-C, dimensionless `d*fc/c`, full overlap polar discrepancy H and V separately, directivity slope/level continuity, loading over active HF band, CD/woofer bandwidth and practical box/placement feasibility. Compare actual installed woofer, calibrated cone proxy and ideal piston sensitivity. |
| C. System | Coherent summed field, common-axis and multiple seat angles, worst + quantile losses over near/wide windows, lobe tilt, cancellation severity/extent, first/main beamwidth, spectral error after constrained common EQ; full-balloon LW/ER/SP/DI only when supported. |
| D. Real-driver feasibility | Driver/coupled acoustic impedance, driver transfer functions, electrical filters, required voltage/excursion, compression and distortion limits; bass extension/port/headroom; measured or validated model only. Unknown stays unknown. |

**Inner crossover optimization:** minimize `L_sys(h,w,x)` over feasible `x=(fc, acoustic slope, delay, polarity, gain, EQ, physical pose)` for each fixed horn/woofer. If using a maximize-fitness API, explicitly transform loss and preserve score direction. Use exact saved complex pressure at aligned reference; don't add dB curves. Actual transfer `P = F_L P_L + F_H P_H` with source reference/propagation accounted exactly once. Ideal acoustic LR4 as control, LR2/LR8 or asymmetrical/linear-phase alternatives only where safe and realizable. Bound filter count/Q/boost (0/+3/+6 dB experiments), delay and drive headroom. Avoid arbitrary per-frequency complex weights that cannot be implemented. Compare phase-aligned on-axis and multi-angle optimized designs. Geometry changes need new solves; filter sweeps do not. Cheap CPU screening first, installed BEM and real-driver validation later. Frequency grids must be common, phase-safe and explicitly supported; no extrapolation. Start with 1/12 octave around XO (or convergence-driven), finer near dips; check against independent solved bins.

**Suggested metric contracts:** normalize positive penalties by explicit tolerances and log-frequency weights; do not double-count beamwidth, DI and W1 as independent votes. Hold CD score above its specified knee; use woofer-matched radiation target near XO. Separate target mean offset vs RMS wobble, and mismatch level vs slope. Evaluate `e(f,theta)=20log10|P(f,theta)/P(f,0)|`; angle-dependent spectral error cannot be fixed by common EQ. For geometry, reward correctable spectral behavior over raw on-axis flatness only when EQ/headroom allowed. Use robust worst/quantile and integrated loss, not a single extreme sample. Distinguish 50° nominal target (−6 dB edge at ±25° when applicable) from near-window and wide-window severity flags. Store asymmetric upper/lower results and listening-height dependence. Keep H/V equal in intrinsic evaluation and explicitly report any different system application weighting.

**Optimization:** report Pareto candidates across intrinsic fidelity, integration, loading/headroom, size and uncertainty. For CMA use a preregistered normalized scalar on an eligible branch or staged/epsilon constraints; for BO use existing constrained/multiobjective framework only if validated. Never merge heterogeneous briefs into one objective history; continue exact compatible CMA state when available, otherwise clearly label warm-start (not reconstructed covariance). Do not tune thresholds to make archived winners pass. Proposed objective tolerances require sensitivity analysis; no evidence supports universal percentage weights. Keep current target as control. Additional experimental briefs: crossover-adaptive H/V, progressive narrowing/loading-first, symmetric DMT-style, but do not replace owner CD brief without explicit approval.

**Music and distortion:** no scientific basis for universal lowest XO or arbitrary vocal-range weighting. Voice fundamentals often lie below XO but formants/harmonics straddle 500–3000 Hz; no single driver reproduces an entire voice at these crossovers. Lower XO can reduce woofer midrange IMD and spacing interference but increase CD displacement/stress. Use neutral log-frequency linear metrics, music-like spectra (AES75 Music-Noise, multitone, bass-heavy/vocal/dynamic cases) for driver headroom/nonlinear testing. Use two-port driver/horn coupling when data permits; no linear BEM claim of measured distortion, SPL or safe maximum output. Listening validation: level-matched randomized comparisons at moderate and elevated SPL after prototype.

## 5. Five-day queue proposal (integrate with existing orchestrator; do not launch from this memo)

This is an incremental schedule for the Dec 11–16 planning horizon, not authorization to replace an active queue. Use actual remaining GPU-hours, measured per-fidelity solve time and current protected-lane obligations. Reserve a stable validation/control budget; no concurrent GPU jobs unless existing scheduler explicitly supports them. CPU audits, geometry preflight, data preparation, test writing and planning can proceed in parallel while the GPU runs proven jobs. Parent integrator owns Git and queue mutation.

| Window | CPU / implementation lane | GPU lane (only after applicable gate) | Decision / deliverable |
|---|---|---|---|
| Day 1 | P0: reconcile Rev 5.5 / subsequent integration contracts, audit existing system fields and queue; reimplement 60-horn screen as deterministic research replay; compare exact bins, phase reference, geometry and loading; use full archive re-rank when eligible. | Keep authorized protected jobs running. Reuse existing repeat-installed LEAD-500 and 22 installed cases; no re-solves solely for DSP. | Known-case reproduction; baseline metrics and typed missing-data inventory; no production objective changes. |
| Day 2 | Calibrate low-cost estimator to installed cases, compare 10/12-inch actual frame/geometry data, choose 8–12 diverse finalists; preregister compact/low-XO lanes. | Small paired installed validation matrix: 12-inch primary, 10-inch on 2–3 discriminating designs. Reuse existing valid fields; solve missing only. Include Klangfilm, Apex, Fold/Next-A, current hybrid leader and compact favorite; one taller control. | Can screening reliably distinguish wide-angle and near-window performance? Do short horns really gain at equal setup? If not, fix model before search. |
| Day 3 | Use calibrated screen to select compatible seeds and narrow bounds; preflight fabrication, mouth, driver interfaces and source. | Matched-budget compact Klangfilm continuation + Apex loading-first + compact folded/hybrid arms; preserve control. Begin modest blocks (e.g. 20–40 evaluations per lineage) only with a credible continuation plan. | Compare wall-time-normalized Pareto improvement, loading, H/V steadiness, height, reproducibility; reject stalled or invalid arms. |
| Day 4 | Adaptive promotion; verify filter realizability, load across overlap, phase and spacing uncertainty. CPU explore woofer flare and dual-cone arrangements before allocating new mesh work. | Continue promising lineages from exact optimizer checkpoints, not repeated cold 20-solve runs. Small flare/flush-baffle A/B pilot if installed baseline and geometry lane ready; otherwise redirect to winning continuation. | Demonstrate improvement over matched baseline; preserve separate geometry families and diversity. |
| Day 5 | Re-rank full eligible portfolio; validate held-out candidates and report uncertainty. Prepare next queue from evidence. | Independent higher-fidelity checks for a small diverse Pareto set; compare installed responses with same physical setup. Reserve capacity for reruns of critical failed/unstable cases. | Produce traceable winner collection, unresolved issues, state/checkpoint receipts and proposed next campaign; no premature production promotion. |

### 5.1 Budget and queue rules

Illustrative allocation of **new discretionary GPU-hours after protected commitments**, not a claim about current capacity: 35% compact Klangfilm / related short-horn continuation; 25% Apex and loading-first work; 20% compact folded/OSSE/hybrid continuation; 15% installed verification and calibration; 5% novel LF geometry pilot. Day 1–2 validation must be funded first (temporarily use more than 15% if needed). Reduce arms if capacity is tight. If a gate fails, preserve productive legacy lanes rather than consume GPU time on an untrusted scorer.

- Distinguish one geometry solve, one multi-frequency solve, one installed system case and one verification job in budget accounting. GPU-hours, not raw evaluation counts, are the primary common resource. Estimate P50/P90 runtime from comparable jobs and include mesh/fidelity overhead, failure rate and available hours.
- Pilot blocks are screening checkpoints, not independent final campaigns. Promote a few arms to longer continuation (e.g. 80–150 additional evaluations if time permits); avoid fragmenting covariance/history across incompatible brief identities. Preserve full state/RNG/checkpoint and exact feature provenance.
- Matched controls: current home brief, existing tall winner, short candidate at same driver/pose, equivalent driver excitation and same mesh/grid quality. Use at least two independent seeds for serious comparisons where feasible. A single favorable solve is not a family result.
- Prioritize `0523bad3409d`, `9398657f75fe`, `e3225da2241d`, `d22f9a6d46cd`, `04d3561b8b20` and latest validated hybrid leader, subject to exact contract checks. `bc883f25e3f6` is valuable as a very short loading-deficient comparator; FAV-009/011 and rollback serve distinct controls.
- Stop/redirect on invalid mesh/geometry, unresolved phase/reference, failed replay, no feasible safe driver band, or sustained lack of validated improvement at a preregistered checkpoint. Don't optimize through a known numerical defect or keep spending on tiny changes below resolution. Avoid simultaneous uncontrolled changes to mesh, source, fitness, geometry and filter.

### 5.2 Proposed geometry lanes

| Lane | Initial scope (research envelope, not production keys) | Success condition |
|---|---|---|
| K compact Klangfilm | W ~350–440, H ~220–280, D ~200–300 mm; reference 12-inch, 800/900 Hz; keep actual throat/source matched | Improve H and V constancy while retaining loading and system window advantage. |
| A Apex / low-XO | W ~430–500, H ~270–320, D ~250–310; 800/900; assess 700 only after loading/CD gates | Improve 800-Hz loading across relevant band without degrading upper-band CD; widen useful system window. |
| F folded / hybrid CD | W ~400–500, H ~260–320; keep proven geometry as control; compare tighter V packaging and integrated baffle | Retain good steady H/V and improve installed crossover behavior. |
| R existing rollback / large control | Existing 500×390-ish envelope | Retain strong CD/loading benchmark; quantify cost of extra spacing. |
| LF shallow waveguide | One or two high-priority 12-inch systems, unflared vs mild flare, same rear alignment and safe cone clearance | Measurable improvement in both-plane overlap / system radiation with no worse lobing, loading or bass feasibility. |

These ranges are proposed engineering study envelopes. Respect existing family-specific geometry bounds and source/driver interfaces; do not force a typology into incompatible dimensions or impose CD on explicitly non-CD research. Use current family cards and construction contracts for admission.

## 6. Gates, independent verification, and required outputs

**G0 data/replay:** read the actual source NPZ, verify units, angle definitions, normalization, absolute vs relative phase, frequency coverage, mounting, source reference, geometry identity and response digest. Treat unavailable full sphere or impedance as unknown. Reproduce 60-horn results within explicit numerical tolerances; retain unrounded all 720 evaluations and all feasible candidates, not only heuristic minimum. Document differences from prior script.

**G1 analytical regression:** equal-source point null and beamwidth; co-located limit; swapped driver ordering and sign; propagation/delay sign; LR4 on-axis reconstruction; unequal magnitude/phase; cone piston reference; angular interpolation and censored beamwidth; no extrapolation; common-EQ invariance of normalized angular response; no double translation of installed fields. Add synthetic nonmonotonic and disconnected-lobe cases. Validate against existing `system/combine`, `dsp`, `angular_match` and `score` before extending.

**G2 calibration:** compare existing installed fields with cheap screen for each matched horn/woofer, especially FAV-009, FAV-006, FAV-001 and LEAD-500. Use held-out cases, report errors in dB, degrees and rank direction separately for 10/12-inch and near/wide windows. Set acceptance tolerances in advance from measured solver and model uncertainty; if inaccurate, use proxy for triage only and do not promote to optimizer objective. Test actual offsets, setback, realistic listening distance, alternate cone model and small placement variation.

**G3 geometry/search admission:** exact brief, source, driver, mounting, mesh and parameter identity; existing preflight/gate receipts; no collision or invalid lip/flare. Keep documented J/W1 and old brief unchanged. Independent reviewer checks file/line evidence and reproduction. Register new objective or fitness only with explicit approval and regression evidence; do not alter global contract to pass a test.

**G4 promotion:** show verified improvement in appropriate complete-system metrics at no unacceptable loss of intrinsic CD, loading/headroom, physical buildability or bass alignment. Do not call −10 dB at ±25° a 50° pass; report actual contiguous −6 dB beam, tilt and frequency-dependent coverage. Re z ≥0.70 at XO is only a screening flag; safe XO needs real-driver loading and high-pass constraints. Require useful effect above fidelity error and reproduce finalists at higher fidelity. Use installed system results where needed; screen-only winners remain provisional.

**Final outputs to demand from implementation agent:** integrated dependency/ownership map; gate and test logs with PASS/FAIL/NOT TESTED, exact command/exit code and file:line; versioned research scorecard and deterministic replay; full case grid and Pareto rankings; per-horn geometry, crossover, H/V polars and null/coverage plots; comparison of actual GPU-hours and improvement; queue manifest with protected jobs, budgets, conditional promotions and checkpoint lineage; remaining blockers. No fabricated data or silent missing-data imputation. No claim of physical listening superiority until prototypes are measured and listened to.

## 7. Targeted repo navigation and existing assets (avoid broad ingest)

| Path relative to repo root | Purpose / action |
|---|---|
| `AGENTS.md`; `docs/START_HERE.md`; `docs/ACTIVE_STATE.md` | Owner rules and active routing; verify current status before planning. |
| `docs/evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md` | Canonical home target, equal H/V constancy, below-knee rationale, size policy. |
| `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml` | Registered reference brief, do not mutate in place. |
| `docs/evidence/home_goal_2026-12-08/steady_first.py`, `results.json`, `woofer_secant.txt` | Historical archive ranking and installed woofer slopes. |
| `docs/evidence/home_next_2026-12-09/SNAPSHOT.md` | 22 existing installed cases, crossover loss/mismatch/dip baselines. |
| `docs/evidence/explorer_alignment_2026-12-08/common.py`; `hornlab_search/explorer/query.py` | Existing snapshot/replay and log-frequency descriptor utilities. |
| `hornlab_search/system/quick_two_way.py`, `piston.py`, `angular_match.py`, `combine.py`, `dsp.py`, `score.py`, `crossover_study.py`, `optimize.py` | Reuse system layer; check real contracts and existing tests rather than reimplementing. Quick two-way is explicitly not a summed-response prediction. Its current suggested-XO logic gates H edge difference, not equal H/V system quality. |
| `hornlab_search/system/assembly_pose.py`, `geometry/`, `placement/`, `boundarylab/`, `horn_assets.py`, `screen_calibration.py`, `portfolio.py`, `funnel.py`, `stage_plan.py` | Existing installed geometry/pose, evidence grading and promotion architecture. |
| `tools/system/audit_saved_horns.py`, `two_way_library.py`, `placement_compare.py`, `mesh_sensitivity.py`, `real_bl_lane.py` | Existing audit and installed tooling; inspect CLI contracts before invoking. |
| `hornlab_search/objective/replay.py`, `search/home_fitness.py` (within package) | Replay, objective provenance and current W1 fitness; avoid parallel scorer. |
| `examples/systems/driver_ts/`, `driver_measurements/`, `driver_geometry/`; `drivers/catalog/` | Sourced cone and CD records, independent beam checks, physical geometry; don't assume every driver has measured complex polars. |
| `docs/favorites/FAVORITES.yaml` | Owner-selected designs; exact IDs and driver interfaces. |
| `docs/evidence/campaign_home_2026-12-11/READOUT_campaign_home_2026-12-11_r3.md`, `SUCCESSOR_MANIFEST_2026-12-11.md`, `protected_lanes_successor_2026-12-11.yaml` | Latest audited W1 candidates and successor/protected lanes, reconcile rather than duplicate. |
| `docs/evidence/home_integrated_2026-12-10/`, `docs/evidence/woofer_matched_directivity_2026-12-02/` | Existing mounting and woofer-match work; reuse WP evidence and validation. |
| `system_runs/sys_block_2026-12-11/repeat/cases/LEAD-500__12in/` | `case.json`, `fields.npz`, mesh/metadata repeat anchor; inspect exact field semantics. |
| `docs/knowledge/README.md`, `FAMILY_LAWS.md`, `SIZE_POLICY.md`, relevant `typologies/` and `contracts/` | Required scoped acoustic grounding and construction constraints. |

**New audit evidence already saved on HAL** (untracked scratch; no branch or production modifications):
- `scratch/crossover_audit_2026-12-11.txt`: raw 60-horn JSON lines with baseline and heuristic-selected pairings.
- `scratch/crossover_audit_60horns_2026-12-11.csv`: 360 data records, validated 60 unique hashes; each of 3 woofer pairings × 2 reported crossover modes. Use for analysis and checks, not as a complete 720-case grid.
- `scratch/crossover_audit_dashboard_2026-12-11.html`: local interactive comparison and scatterplot; JavaScript syntax checked, browser render not tested.
- `scratch/crossover_audit_rows_2026-12-11.json`: separate preliminary 65-horn screen, dominated by related modern CD variants. Do not combine with the 60-horn cohort without dedup/identity analysis. The 60-horn cohort is the primary evidence in this memo.

Prior audit used an inline PowerShell/Python script rather than a saved reviewed implementation. The orchestrator should preserve the raw results and create a reproducible canonical research replay as P0, not silently treat the exploratory script as production-quality. Use `.venv\Scripts\python.exe`, OMP/BLAS thread count 1 for CPU analysis. Inspect current HEAD/branch and protected lanes before any modification. No new BEM solve was run for this audit.

## 8. Research references: implementer takeaway and evidence strength

These sources were used in the prior research and key links rechecked for this handoff. Some AES/JASA publications were available at abstract level; do not represent abstract-derived claims as full-method reproduction. Manufacturer engineering publications establish architectural precedent, not independent comparative listening evidence. Forum discussion is secondary evidence, not an objective calibration source.

| Source | Actionable takeaway |
|---|---|
| [Toole (2006), Loudspeakers and Rooms for Sound Reproduction](https://aes.org/publications/elibrary/elibrary-page/?id=13686) | Comprehensive radiation data predict sound quality better than on-axis alone; prioritize smooth listening and reflected spectra. |
| [Smolen & Halley (2020), An Approach for the Optimization of 3D Loudspeaker Horns](https://aes.org/publications/elibrary/elibrary-page/?id=21009) | QSC parametric CAD + FEM/BEM optimization precedent; supports existing HornFab architecture. |
| [Shaiek & Boucher (2010), Optimizing the Directivity of Multiway Loudspeaker Systems](https://link.springer.com/article/10.1155/2010/928439) | Full open-access article: optimize complex filter weights across overlap for response, DI and radiation, not only time alignment. Their example is coaxial; validate transfer to separated horns. |
| [Hughes (2017), Optimizing Loudspeaker Directivity Through the Crossover Region](https://audioxpress.com/article/optimizing-loudspeaker-directivity-through-the-crossover-region) | Saved LF/HF radiation plus filter modeling permits rapid directivity optimization. Improved pattern may cost output/headroom. |
| [Feistel et al. (2007), Simulating Directivity Behavior with Crossover Filters](https://excelsior-audio.com/Publications.html) | Measurement/model combination and filter verification precedent. |
| [Catalá Iborra (2020), Crossover design based on median level and phase within a listening window](https://aes.org/publications/elibrary/elibrary-page/?id=20947) | Multi-angle alignment, not exclusively on-axis. |
| [Horbach & Keele (2007), Pair-wise symmetric multiway filters, Part 1](https://aes.org/publications/elibrary/elibrary-page/?id=14199), [Part 2](https://aes.org/publications/elibrary/elibrary-page/?id=14208) | Symmetric array and filter control of vertical response, beam shape and width. |
| [Sridhar, Tylka & Choueiri (2019), Generalized Metrics for Constant Directivity](https://3d3a.princeton.edu/publications/generalized-metrics-constant-directivity) | Complementary polar-shape, response distortion, DI spread and correlation metrics; don't reduce CD to beamwidth alone. |
| [Gelow (1996), Performance of Horn Systems](https://aes.org/publications/elibrary/elibrary-page/?id=7449) | Reported 8–10 dB second-harmonic reduction in rapid-flare hardware relative to traditional low-flare designs, at cost of LF pattern control; not a universal distortion prediction. |
| [Behler & Makarski (2003), Two-Port Representation of Horn Driver/Horn](https://aes.org/publications/elibrary/elibrary-page/?id=12202) | Couple physical driver and acoustic impedance to predict actual transfer; geometry alone insufficient. |
| [Dong et al. (2021), Multimodal horn shape optimization](https://pubmed.ncbi.nlm.nih.gov/33765791/) | Joint loading/directivity optimization and smooth contours; potential low-cost fidelity lane, not an immediate BEM replacement. |
| [Gu, You & Shen (2025), Rectangular horns, radiation efficiency and directivity](https://pubmed.ncbi.nlm.nih.gov/40928147/) | Joint differentiated H/V and efficiency objectives. |
| [Gu et al. (2026), Rectangular horns in finite enclosures](https://aes.org/publications/elibrary/elibrary-page/?id=23139) | Mounting enclosure belongs in shape optimization; installed effects matter. |
| [QSC, Directivity Matched Transition](https://blogs.qsc.com/live-sound/qsc-directivity-matched-transition-technology-explained/) | Round cones and asymmetric horns challenge matching; symmetrical 75×75 example at 1 kHz with 12-inch. Use as comparator, not mandate. |
| [EAW, Beamwidth Matched Crossovers](https://eaw.com/beamwidth-matched-crossovers/) | Avoid abrupt narrowing/expansion across crossover; match the actual pattern. |
| [JBL PD6212/95](https://jblpro.com/en-US/products/3922) | 12-inch separate LF/HF waveguides; nominal 90×50, 850 Hz and published 36 dB/oct acoustic-design crossover specification. No need for MEH to implement dual waveguides. |
| [JBL M2](https://jblpro.com/en-US/products/m2.html); [JBL 4367](https://www.jbl.com/4367BK.html) | Large 15-inch two-way low-XO architecture; useful references but not exact analogues to our compact home target. |
| [JBL Progressive Transition / Directivity](https://jblpro.com/en-US/innovation-directivity) | Smooth slot-free transition is a credible control against constriction/diffraction experiments. |
| [EAW QX500](https://eaw.com/products/qx500-series/) | Four phase-aligned LF sources arranged in H/V pairs extend pattern control. |
| [Crowe, front-horn-loaded reflex design study](https://josephcrowe.com/blogs/news/design-study-front-horn-loaded-reflex-cabinet); [1798 cabinet](https://josephcrowe.com/blogs/news/bass-cabinet-no-1798) | Shallow woofer flare + reflex enclosure is practical architecture. Claims require independent validation. |
| [Danley technology](https://www.danleysoundlabs.com/about/danley-technology/) | Shared aperture solves a different integration problem; keep as later comparison. |
| [FaitalPRO HF1440](https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020185) | Manufacturer minimum 700 Hz under reference conditions, not blanket permission for every horn. |
| [ANSI/CTA-2034-B](https://www.cta.tech/standards/ansicta-2034-b/) | Standardized whole-speaker angular measurement / derived response framework; don't label cut-only approximations as compliant spinoramas. |
| [AES75-2023](https://aes.org/standards/aes75/); [Klippel multitone](https://klippel.de/know-how/measurements/nonlinear-distortion/multi-tone-distortion.html) | Music-like headroom and nonlinear validation; separate from linear BEM geometry ranking. |
| [diyAudio: 12-inch & ≥90° horn crossover / Faital 12PR320](https://www.diyaudio.com/community/threads/12-90-horn-where-to-cross-over.391548/) | Builders disagree on best XO, cite broad 12PR320 radiation below ~1 kHz and examples at 900–1500 Hz. Driver-specific measurements trump anecdote. |

## 9. Required response from Opus orchestrator

Return an integrated plan, not another literature review. Explicitly identify: (1) what existing work already satisfies this handoff and can be reused, (2) P0 blockers and owner/contract conflicts, (3) concrete code and test ownership, (4) which protected jobs continue, which new arms enter the five-day queue, expected GPU-hour cost and promotion checkpoints, (5) which seeds and data identities are used, (6) which acoustic claims are not yet tested, and (7) what evidence must exist before any system-aware score becomes a production optimization target. Keep this memo subordinate to owner decisions and newer verified state. If trade-offs arise, favor fewer credible, long-running diverse lineages over many disjoint exploratory runs.

**Bottom line:** Find horns that make better loudspeakers, not just better standalone scores. The archive suggests compact Klangfilm and Apex/folded hybrid development are high-value next experiments; the current strong CD lineages remain essential controls and likely product candidates. The strongest evidence supports adding system evaluation and physical integration now; the exact best crossover, geometry and new objective weights remain hypotheses to test.
