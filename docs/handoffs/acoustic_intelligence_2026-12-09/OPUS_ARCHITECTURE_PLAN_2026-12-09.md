# HornFab acoustic intelligence: senior architecture and implementation plan

**Status:** REVIEW OUTPUT, 2026-12-09 ET. This is an architecture decision and work plan, not an authorization. It grants no
permission to dispatch, edit live runtime, change briefs or configs, rewrite scores, backfill, publish or commit. Each wave
below needs the owner's separate approval.

**Inputs:** [Rev 2 dossier](HornFab_Integrated_Opus_Architecture_Review_Rev2_2026-12-09.md) (all sections and Appendices A–C,
read in bounded sections), [regression oracle](hornfab_placement_regression_oracle.py), `AGENTS.md`, `docs/ACTIVE_STATE.md`,
[Home goal](../../evidence/home_goal_2026-12-08/README.md),
[SCORING_REVIEW](../../evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md),
[math audit](../../evidence/math_audit_2026-12-08/README.md), and the live source named below. WP7a was designed by a
dedicated specialist; its full plan is [WP7A_PLACEMENT_REGRESSION_PLAN.md](WP7A_PLACEMENT_REGRESSION_PLAN.md) and §6 here is
the integrated summary.

**Live state at review (21:30 ET, HEAD `23ccca8b`).** `tools/night_status.py`: the GPU lock is HELD by pid 15152 running
`turbo_fav010_dir_finish` of night `reseed_home_2026-12-08` (bayes-venv). The night's previous job `verify_fav009_beak` exited 1.
So the reseed night is **still live**, the extension waits behind it, and `home_next` has no controller. The dossier's
"no shared-runtime edits during active imports" rule is in force tonight. Evidence label for these facts: LIVE.

---

## 0. Decision record (one page)

| # | Decision | Why | What would falsify it |
|---|---|---|---|
| D1 | **Architecture A first** (one typed measurement kernel, V11 unchanged, V12-A as a research profile on immutable artifacts). B (new scalar version) and C (constrained/multiobjective search) are **gated experiments**, not defaults. D (QD) reuses the existing `search/cma_me.py`. | Lowest risk; the repo already contains most seams (below). The dossier's own evidence says V11 finds good horns; its defects are measurement-definition defects first. | A grouped replay (G2) where V12-A's raw measurements reorder nothing that matters, or where V12-A's winners are worse on the independent outcomes (§3.6). Then keep V11 plus the Home ranking and drop V12-A. |
| D2 | **The measurement kernel lives in `hornlab_search/metrics/`, not in `explorer/`.** | SCORING_REVIEW proposes `explorer/home_measurement.py`. That would make `objective/` and `search/` import Explorer to reuse it, the dependency direction the dossier forbids. `metrics/` is already imported by objective and search and by Explorer. | None technical; a naming decision. |
| D3 | **Home selection is lexicographic, not a weight.** Admission (support, angle windows, size box, fidelity) → sort by max(σH,σV) → symmetric RMS → stable ID, with a paired tie margin. V12-A never replaces it. | Owner rule. Proven in §2.3 that a 50/50 max+RMS scalar can reverse the lexicographic order. | Owner changes the rule. |
| D4 | **Failure ordering via a rank-preserving bounded transform, not a bigger sentinel.** | pycma is rank-based, so a strictly monotone bounded map of valid J below a typed failure band loses no information. Fixes R10 for every unbounded new term without clipping raw values. BO must not see failures as objective values at all (feasibility is modeled separately, as `bo/metric_constraints.py` already does). | A test where any valid design ranks at or below a failed one, or where two valid J values swap order. |
| D5 | **Search guidance for the strict Home campaign: Deb feasibility rules with an ε schedule, compared against the dossier's quadratic penalties.** Both are rank keys over the same raw vector. | Quadratic angle penalty (weight 2 at 5° miss = 2 J) is of the same size as screen–verify J noise (0.13–0.49), so it cannot reliably separate in-window from out-of-window. A lexicographic key can. | G5: the ε-feasibility arm finds fewer eligible designs per valid solve than the penalty arm at matched budget. |
| D6 | **A4 shape term: replace the island-power fraction in search with a continuous radial-monotonicity defect; keep the topological island count and −6/−9/−12 dB contours as verified defect flags.** | The island fraction jumps when an island merges with the main lobe as a level crosses −6 dB; it is sampling- and threshold-discontinuous (R03–R05). Monotonicity defect is continuous, captures both detached lobes and interior holes, and needs no flood fill. | G1: rotation or coarsening moves it more than the island fraction, or it misses a defect the island flag catches. |
| D7 | **A2 reference: listening-window mean power, not on-axis.** | With D = L(Ω) − L(0), an on-axis notch appears as a bump in every direction and is charged to "seat consistency" as well as to A5. A LW-power reference charges it once. | G2 ablation: no rank difference between references on matched cohorts. |
| D8 | **Placement is a system policy with its own identity and gate, never a V12 weight** (WP7a, §6). | Owner mandate. Standalone horn J does not know the installed pose. | — (owner rule) |
| D9 | **CMA-ME behaviour space = achieved (mean H, mean V) inside the window, objective = steadiness.** | The owner rule is literally "any one angle inside the window, held constant". The existing CMA-ME already supports `mean_bw_h_deg`/`mean_bw_v_deg` descriptors; it fills one elite per angle cell instead of collapsing onto one angle, so the owner sees the steadiest horn at every admissible angle. | QD coverage of the 10×10° window stays below what CMA's archive already contains at matched cost. |
| D10 | **Astra/home-next recovery and V12 are separate tracks.** Nothing in V12 holds the campaign; nothing in the campaign ships V12. | Dossier §7 and the live reseed night. | — |

Non-goals: no new solver, mesher or Green's function; no edit to `docs/plan/01_CONTRACTS.md`; no new config keys without a
logged contract gap; no global backfill; no synthetic subjective score; no 0–100 "sound quality" number.

---

## 1. Reuse map: what already exists (several items the dossier missed)

The dossier lists `acoustic_v2`, `pattern_quality`, `cd`, `spectral`, `spinorama`, `loading`, `reflection`, `replay`,
`size_penalty`, `angular_match`, `system/score`. These also exist and change the plan:

| Existing module (LIVE) | What it already gives | Consequence |
|---|---|---|
| `search/outcomes.py` | Frozen typed outcome classes (`complete_score`, `measured_gate`, `geometry_refusal`, …) used by studies and Design Intelligence | R10 is half-solved: reuse these classes as the first key of the rank transform (D4). Do not invent a second taxonomy. |
| `metrics/evidence.py` | Canonical JSON (sorted, NaN-refusing), domain-separated SHA-256 `artifact_id`, atomic sidecars | Use for measurement-profile and score-profile IDs; fixes the relative/absolute path hash bug SCORING_REVIEW found. |
| `metrics/dense_grid.py` | PCHIP-in-log-f dense score grid, explicitly a NEW score identity, no extrapolation | The answer to R06 on the comparison side: discrete trapezoid on stored bins is the canonical screen definition; dense-grid is a separate, named fidelity identity for G4. |
| `objective/replay.py` | Three identities never collapsed: `physical_id`, metric, score | The score ledger key. Do not create a fourth identity scheme. |
| `search/cma_me.py` | Grid archive with `mean_bw_h_deg`/`mean_bw_v_deg` descriptors, strict identity, resume refusal | D9. Gap: descriptors use the brief band mean, not the per-plane Home onset or log weights. Fix via the kernel. |
| `bo/metric_constraints.py`, `bo/physical_composite.py` | Research-only constrained qLogNEI over physical-metric GPs | The right BO shape for Home (model σH, σV, misses, size as outputs; J is a composite). Already research-only; keep it so. |
| `bo/turbo.py`, `bo/policy.py` | Declared `turbo_pool_v1`; frozen policy dispatcher | `refine.py`'s benchmark TuRBO is a second, unregistered route (R11). Route through `bo/policy.py` instead. |
| `bo/cohort.py` | Strict cohort/evidence gate before training | Use for every BO and calibration corpus. |
| `system/combine.py` | Coherent sum with a binding **phase-once** rule | The installed-system complex sum (dossier §9) already exists. WP7a's delay fit consumes it. |
| `system/dsp.py` (+`meh/dsp.py`) | Pinned convention `exp(+jωt)`, `delay = exp(−j2πfτ)`, LR 2/4/8, polarity | Settles the dossier's open sign-convention question for the system layer; WP7a verifies the solver side. |
| `system/optimize.py` | Stage-2 CPU pilot, explicitly fixes relative delay at 0 and claims nothing coherent | Must be labeled non-placement in WP7a's entrypoint inventory. |
| `design_intelligence/` | Census, lineage (reads `search/outcomes`), mechanisms, precedents, service | WP4 surface for score history and mechanism evidence; do not build another. |

---

## 2. Workstream 1: V12 scoring and mathematical validity

### 2.1 Defects in V11 confirmed in source

- `objective/scalar_v9.py:583 _plane_constancy_cost` (used by v11): arithmetic `np.mean` over stored bins (sampling-biased:
  a densely solved region gains weight), **squared** deviation in deg²/100 (so wobble cost is quadratic: 1° RMS costs 1/9 of
  3° RMS, which is why the Home goal measured "random inside the window = 0.17 J"), and the centre is **clamped into the
  corridor**, so a steady out-of-window beam pays in constancy and in coverage. All three are confirmed; SCORING_REVIEW's
  description matches the code.
- `acoustic_v2.balloon_lobes:185` `outside_power_fraction` is all-outside power (R03 confirmed).
- Math audit finding 6: `beamwidth_deg` returns the gap between two same-side crossings. Frozen; the new kernel must not reuse
  it for connected widths.

### 2.2 The canonical measurement kernel (new, pure)

Proposed module `hornlab_search/metrics/home_measurement.py` (name is a proposal; CODE_MAP line in the same commit). Pure
functions, numpy only, no I/O, no ranking. Every output is a record `{value, unit, status ∈ {valid, censored, missing,
unsupported, failed}, reason, support}`; never a fill value.

**Frequency support.** f finite, positive, strictly increasing; duplicates are a `failed` input unless the caller passes an
explicit identical-observation dedup (R06). x = log2 f. Band [a,b] is supported iff ≥3 in-band bins, both endpoints bracketed
by real bins, and every full gap (including the bracket around a clipped endpoint) ≤ 0.5 octave (screening policy; G4 tests
it). Endpoint values come from linear interpolation in x between the bracket bins, recorded as interpolated. Weights:
trapezoid on the clipped grid, normalized. **Single definition:** discrete trapezoid quadrature of the sampled values, not
the integral of a piecewise-linear interpolant (the two give RMS 5.0 vs 2.887 on [45,55,45]; the dossier is right that they
must not mix). Golden vectors are SCORING_REVIEW §A's.

**Beamwidth.** Connected main lobe per signed cut: walk outward from 0° on each side to the first −6.0206 dB crossing
(half pressure, matching `metrics/polar.py`; the threshold constant is part of the profile ID), linear in dB vs angle.
Missing side or open tail → `censored` with the lower bound kept. Islands beyond the first crossing are counted and flagged,
never merged.

**Per-plane statistics.** μ = Σ w b, σ = √Σ w (b−μ)², miss = max(lo−μ, 0, μ−hi). No clamp. H 900–8000, V 1600–8000 (the
Home brief). `explorer/query.py HOME_PLANES` (880/1568) stays as the recorded legacy policy; a versioned profile records
which one was used (R02 resolved: both kept, never silently migrated, differences reported side by side in G2).

### 2.3 Challenge to A1 and to "one scalar enforces steady-first"

C_BW = ½·max(σH,σV)/3 + ½·√((σH²+σV²)/2)/3. Counterexample to using it for selection: (σH,σV) = (2.6, 0.5) gives
max 2.6, RMS 1.87, C = 0.745; (2.5, 2.4) gives max 2.5, RMS 2.45, C = 0.825. Lexicographic Home order prefers the second
(2.5 < 2.6); A1 prefers the first. So A1 can rank a horn with a worse weakest plane ahead. Keep A1 as a search-guidance term
only; D3 stands.

Two further issues the owner must rule on (Q1, Q2 in §11):
1. **Degrees or relative?** 3° of wobble is 3.75 % of an 80° H beam and 6 % of a 50° V beam. "H and V count equally" can mean
   equal degrees (matches the owner's ±5° wording; recommended default) or equal fractions (σ/μ). Report both; rank by
   degrees until the owner says otherwise.
2. **Linear vs squared.** V11 is quadratic in σ; A1 is linear. Linear keeps pressure on small wobble, which is what the owner
   wants. CMA is rank-invariant, so the choice only matters inside a weighted sum (how wobble trades against other terms) and
   for BO GP smoothness. Recommend linear in the composite; model σ directly in BO.

### 2.4 Term-by-term verdict on A2–A7

| Term | Verdict | Change before any replay |
|---|---|---|
| A2 seat | Keep, modified | Reference = listening-window **power** mean, not L(0) (D7). Define the ellipse in plane-angle coordinates (θH, θV) with membership (θH/30)²+(θV/10)² ≤ 1 and solid-angle weights cos θV on the balloon grid; cut-only data cannot support A2 (→ `unsupported`). Keep Princeton M2 alongside, never renamed. |
| A3 edge | Keep, modified | With 2.5° cuts, H 30–40° is 5 directions per side; P90 of ~10 values is essentially the max and jumps. Use a predeclared L4 mean of directional RMS (smooth, tail-sensitive) plus the worst notch and its frequency as a diagnostic and verified defect flag. Require ≥4 directions per region or `unsupported`. |
| A4 shape | Replace the scored sub-term (D6) | Radial-monotonicity defect: on each ray from boresight, s(r) = L(r) − min_{r'≤r} L(r'); penalize the solid-angle- and log-f-weighted RMS of s outside a tolerance (e.g. 1 dB, calibrated). It is continuous, charges a detached lobe by how far it rises after the dip, charges an interior hole by the recovery after it, and does not charge a monotone taper. Keep the "+0.5 dB above boresight" excess. Keep the existing `balloon_lobe_map` island count and a corrected detached-power fraction (mask `above & ~main`) as **flags** with ±rotation and coarsening tests (R03–R05). |
| A5 axial | Keep, rename the claim | Merge flat + CV as proposed. Add max |residual| with its −3 dB bandwidth (a narrow notch escapes P95). Record slope; flag tilt beyond a bounded realizable shelf. V12-B (realizable EQ fit) is later. |
| A6 load | Keep, re-anchor the band | Band as a multiple of the crossover (fc … ~6 fc, i.e. 900–5.4k at 900 Hz), not a fixed 5.6k, so it travels with the crossover. Driver-specific normalization required; keep legacy first-crossing and sustained onsets at 0.2/0.5 as diagnostics. If ≥ X % of a cohort saturates the deficit, the term is a constant offset for that cohort; report it. |
| A7 DI | Keep at low weight | Expect strong correlation with A1 (both see beamwidth change); G2 decides. Smooth intentional DI rise in non-CD families is out of scope (Home CD only). |

### 2.5 Failure ordering and search transform (D4, D5)

Key for every evaluation: `k = (class_rank, v)`, where `class_rank` comes from `search/outcomes.classify` (complete_score 0,
measured_gate 1, metric_error/unsupported 2, geometry_refusal 3, solver failure 4) and `v` is the class's own continuous value
(J for complete scores, violation magnitude for gates, 0 otherwise). Fitness handed to pycma:
`F = 1000·class_rank + 999·(2/π)·arctan(v / s)`, with s a fixed scale (e.g. median valid J of the calibration cohort, frozen
in the profile). F is strictly monotone in k, bounded inside each class, so no valid design can ever tie or lose to a failure
however bad its raw J, and raw J is stored unclipped. For strict Home search the complete-score class is further split by
Deb's rule: feasible (angle miss ≤ ε_t, size ≤ 1.30 hard, eligibility support) before infeasible-by-violation, with
ε_t shrinking from ε_0 (e.g. 2°) to 0 over the first third of the budget (ε-constraint, Takahama–Sakai). Compare against the
dossier's J + P_size + P_angle in G5 on identical starts. **Never feed F to a GP**: BO models physical outputs and a feasibility
classifier; failures enter only the classifier.

Tests: random valid J up to 10⁶ never ≥ any failure F; order preserved for 10⁴ random pairs; NaN/±inf input → typed failure;
V11 failure semantics untouched (`worst_valid_v11_j` still computed for V11 rows).

---

## 3. Workstream 2: shared measurements, archive reuse and score history

### 3.1 Data contracts (internal, not public keys)

Reuse `replay.py`'s three identities and `metrics/evidence.artifact_id`:

- `physical_id` (existing): response content digest + mesh digest + source/driver/mount/symmetry + solve grid + pins.
  **Gap to close:** confirm it changes when driver/source/mount changes on identical geometry (dossier §3 last paragraph). If
  `design_hash` is geometry-only, add the physical fields to `physical_id`, not to `design_hash`.
- `measurement_profile_id` (new): artifact_id("hf.measurement_profile", {kernel_version, bands, threshold_db, support
  policy, angular weights, reference}).
- `score_profile_id` (new for V12-A, existing `v11_score_identity` for V11): resolved weights/scales/transform, plus the
  measurement_profile_id it consumes.

### 3.2 Score history

Append-only table in the existing Explorer SQLite index: `measurement(physical_id, measurement_profile_id, payload_json,
status, created_at, code_digest)` and `score(physical_id, score_profile_id, terms_json, j_acoustic, guidance_json,
eligibility_json, status, created_at)`, unique on the identity pair, FK on, writes in a single transaction, published by
atomic generation swap (the Explorer generation pin already exists). Native J stays in the run record, never rewritten. A
replay that produces a different payload for the same identity pair is an error (non-determinism), not an update.

### 3.3 Pilot, not backfill

Smallest pilot that answers "does the archive support each term": the frozen 98-response manifest from the paused
SCORING_REVIEW pilot plus A, B, finish, FAV-008, Crowe-X and 20 random nonleaders, stratified by family. Output a denominator
waterfall per term (has cuts / has balloon / band supported / grid ≥ policy / valid). Expected outcome (inferred, to be
measured): cut terms supported widely; A2/A4/A7 only where a balloon exists; A6 only with impedance. Archive backfill stays
paused until this waterfall is reviewed.

### 3.4 Calibration and validation (G0–G6)

Adopt the dossier's G0–G6 with these specifics: holdout by **parent lineage** (`design_intelligence/lineage.py`), not by
run; manifest digest pinned before outcomes; scales from physical references where they exist (3° RMS, 1 dB) and from
frozen training-cohort quantiles otherwise, never from the live population; report I_i = w_i·IQR(C_i), leave-one-term-out
top-20 overlap, Kendall τ against the Home order, and rank-reversal counts inside the paired screen–verify tie margin.

### 3.5 Fidelity

Screen–verify J differences (0.13–0.49) are systematic grid effects (math audit finding 2), not noise. Model them as a
fidelity discrepancy (separate cohorts or a fidelity input to the GP), never as inflated iid observation noise. Tie margin
for Home ranking = paired screen–verify σ-difference quantile measured in G4, not a guessed 0.2°.

### 3.6 What would disprove V12-A

Any of: (a) at matched budget V12-A winners are not better than V11 winners on worst-plane σ, eligible-count per valid solve,
and spatial errors measured by the kernel (not by V12-A); (b) leave-one-term-out shows A2/A3/A4 never move the eligible top 10;
(c) screen–verify rank agreement is worse under V12-A. Outcome (b) means "keep V11 + Home ranking + diagnostics" (the simple
baseline).

---

## 4. Workstream 3: CMA-ES, CMA-ME, BoTorch and multiobjective

| Optimizer | Role | Required change | Gate |
|---|---|---|---|
| CMA-ES (`search/cma.py`) | Production workhorse | Accept the rank transform F (D4) behind a new objective/guidance identity; sigma0 rule unchanged | G5 matched experiment |
| CMA-ME (`search/cma_me.py`) | Steady-at-every-angle map (D9) | Descriptors from the kernel's μH, μV (log-weighted, per-plane onset), cells 1° over 75–85 × 45–55 plus an out-of-window margin, objective = max(σH,σV) then J | Needs `ribs` in the run interpreter (main `.venv` has it; bayes-venv does not, per the test-infra note) |
| BoTorch | Composite constrained BO | Model σH, σV, μH, μV, size u as independent GPs (`bo/physical_composite.py`), constrained qLogNEI (`bo/metric_constraints.py`); provider registration for point-grid via `family_registry.py` (R11) | Research-only until a held-out learning test beats Sobol and CMA at equal cost |
| TuRBO | Local refinement | Only through `bo/turbo.py` / `bo/policy.py`; retire the benchmark route in `refine.py` for production claims | Same |
| NSGA-II (`search/nsga.py`) | Not for BEM-in-the-loop (10k evals) | None now | Only with a validated surrogate |
| MOBO (qNEHVI) | System placement front (WP7a) is ≤3 objectives and CPU-cheap: exhaustive frontier is better there | None | — |

Composite BO is preferred to a GP on J because J is a known nonlinear function of physical outputs (composite BO,
Astudillo & Frazier 2019); size5 composite/Pareto BO stays blocked until objective parity is tested (AGENTS size policy).

---

## 5. Workstream 4: Astra campaign recovery and geometry development

**Now (LIVE):** reseed night running (pid 15152, turbo_fav010_dir_finish). Do nothing that touches its imports.
`verify_fav009_beak` exit 1 must be read from its log before the next report claims anything about FAV-009.

Adopt dossier §7 P0 sequence with these changes:

1. **Reorder home-next:** verify A and B first (2 × 500 s) at verify tier, then run the six installed cases as **flush
   controls** explicitly labeled `fixed_pose_control` (WP7a), then decide continuation. A/B CMA continuation in 60–100-valid
   checkpoint phases with a stop rule: continue only if best eligible worst-plane σ improved by more than the measured tie
   margin in the last phase.
2. **Neutral controls before mechanism claims:** `pair_x_neutral` (exists, not queued) and A/B neutral-vs-parent by digest; if
   byte-identical meshes, reuse the solve.
3. **BO held** until the route goes through `bo/policy.py` and the point-grid provider is registered.
4. **Watchdog:** read each job's recorded stop reason; `pin_ignore` only for documented hard bounds; new bounds = new run.
5. **Budget:** keep ≤ 8 h summed caps; the held 3300 s BO slice becomes verification or nothing.

**Geometry order (research hypotheses, not family law):** (1) V-only early flare on the A parent (cheapest, prior FAV-001
evidence of loading gain), (2) driver interface versioning at neutral 36 mm/2°, (3) rollover, (4) RX waist / X sections last,
each with a neutral transform proving parity, an 8–12 kHz sweep gate and a 16 kHz finalist check (RX H_round shifted a defect
to 8.5–9 kHz). Generator changes follow `hornlab-generator-family`; any new construction priority follows
`hornlab-typology-research`.

---

## 6. Workstream 5: geometry-first placement (WP7a summary)

See [WP7A_PLACEMENT_REGRESSION_PLAN.md](WP7A_PLACEMENT_REGRESSION_PLAN.md) for the verified root-cause table, the
numerical method, entrypoint routing and the full regression matrix. Integrated decisions:

**New defects found in review (verified by the parent against source):**
- `system/boundarylab/collision.py:362 triangle_surface_box_distance` is labeled "exact" but only tests the three triangle
  **edges** against the box. It misses a box edge or corner approaching a triangle's interior. The specialist's interior
  sampling on the real meshes gives dedea434 dz=0 ≤2.725 mm (reported 3.000), dz=−100 ≤3.156 (3.585), B dz=−50 ≤2.101 (3.044):
  **7 of the dossier's 9 "feasible" A/B/X frontier points fail the 3 mm requirement.** The §9.1.1/§9.1.2 clearance tables are
  therefore unreliable; spacings reproduce exactly.
- `system/crossover_study.py:1435 _phase_alignment_seed`: single wrapped nearest-bin sample, divided by requested fc instead of
  the stored f (2.8 % scale error at 700 vs 681 Hz), wraps at half a period, and returns the opposite sign to the system's own
  delay convention on the module's own fixture (+0.49…+0.52 ms for a true −0.5 ms).
- Pose identity (`assembly_pose.py:389`) omits woofer y, driver frame and clearance method; `_support` calls any pose with a
  vertex above the cabinet top "seated" (a horn floating 100 mm above counts); `score.dominates` maximizes an undeclared axis
  and a row with a missing value can never be dominated (a missing-delay row always survives); translations default silently
  to (0,0,0) in `reference.py`, `system/cli.py`, `assemble.py`; `two_way_library` fields are native `exp(−iωt)` unit-accel while
  Boundary Lab is `exp(+iωt)`.
- Test gates: all real-mesh placement tests skip in CI (`system_runs/` is gitignored); `test_runner.py:399` maps `system/`
  changes to GUI tests only; `ci.yml` runs only on PRs/pushes to main; `git_gate.py` runs no tests. Pushes to `hornfab-all-*`
  are untested.

**Contract (summary).** One package `hornlab_search/system/placement/` with `optimize_placement()`; variables signed dz
(bounds from real geometry), horn dy, woofer y (real driver frame); feasibility = new `exact_triangle_box_v2` (v1 kept for
replay) + frame cylinder, motor, compression-driver body, bracket, keep-outs in front of cone/port/mouth, and a modeled support;
deterministic per-(y_w, dz) bisection for minimum feasible dy with a monotonicity check (scan fallback) and boundary
refinement, full rejected-pose ledger, no BEM per trial. Delay: `exp(+jωt)` canonical, native fields conjugated once at import;
wrap-safe weighted grid search over τ and both polarities refined to 1 µs with ambiguity reporting, linear-phase fit as a
cross-check only on dense data; causal delay applied to the earlier channel. Missing phase → `phase_unsupported`, a labeled
proxy ranked only within the same horn/driver/cabinet, never a final winner. Selection: hard admission → acoustic gates within
a calibrated margin → ε-Pareto over (s_y, |τ|, residual, EQ burden) with declared directions → explicit owner tie-break
(proposed: |τ|, s_y, residual, projection, ID). Scalarization rejected as the selector. Everything else is routed through it or
labeled `fixed_pose_control` / `research_manual` / diagnostic; `require_optimized()` refuses a fixed pose labeled optimized.

**Regression gate.** P01–P14 mapped to node IDs plus P15–P30 (interior-piercing clearance, dedea434 dz=0 false PASS, delay >
half period, dispersive, forward optimum, near-tie, woofer-only delay, absolute-y trap, order independence, convention mix,
identity, undeclared-axis and missing-row dominance, required-node collection). Oracle vendored byte-for-byte to
`tests/system/oracles/placement_oracle_v1.py` with SHA check plus a v2; stdlib-only and no-production-import enforced by test.
22 named mutation seams patched into the real selector; any survivor fails. `placement_gate` marker turns skip/xfail into
failure; `check_required_nodes.py` checks the JUnit report; new `ci.yml` step; `test_runner.py` targets; `git_gate.py`
pre-push. Red-before is a tests-only commit failing on import; six implementation commits follow.

**Expected near-term outcome:** most stored cases (dedea434 has 7 frequencies) will be **refused** for verified low-DSP ranking.
That is correct behaviour, not a failure of the plan; the first real winners need the GPU frontier solves after campaigns.

---

## 7. Workstream 6: complete loudspeaker acoustic performance

- **CPU now:** coherent sum via `system/combine.py` (phase-once) with `system/dsp.py` filters over stored complex fields;
  CTA-2034-style LW/ER/SP via `metrics/spinorama.py` only where the balloon supports it; ±10° V listening region and lobing
  at 800/900/1000/1100 Hz. The ideal per-frequency-normalized LR4 in `readout.py::crossover` is relabeled "ideal upper-bound
  diagnostic" and never feeds selection.
- **Needs new solves (GPU, later):** installed fields at the WP7a frontier points, near-gap convergence, port.
- **Needs physical measurement:** driver transfer and impedance, polar set, AES75 max SPL, compression, THD/IMD, cabinet
  vibration, listening tests. BEM cannot predict these.
- **System decision = gates + Pareto,** not Appendix A's 25/20/20/15/15/5 weights. Missing nonlinear data is `unsupported`.

---

## 8. Workstream 7: Explorer and Design Intelligence

One API over the score ledger (§3.2): per design, three independent headlines (native J with identity; worst-plane σ with
μH/μV and misses; product eligibility), each term's raw value, scale, weight, contribution, band, evidence grade and support
status. Comparisons only within a cohort (driver class, source, mount, fidelity). Design Intelligence lineage and mechanisms
read the same ledger; no second store. System placement shows the WP7a frontier (spacing vs required delay) with fixed-pose
controls visibly labeled. No 0–100 score.

---

## 9. Workstream 8: regression protection and scientific validation

Three layers, for scoring and placement alike:
1. **Owner rule in text:** `AGENTS.md` (exists for the constant angle; WP7a adds the placement rule after owner approval).
2. **Runtime admission:** `hornlab-search search` already refuses a corridor without constancy; add the analogous refusal
   for product-mode placement without the placement policy ID (WP7a).
3. **Pinned CI:** golden vectors (SCORING_REVIEW §A, G0 list), rank-transform property tests, V11 byte parity on stored
   records, and the WP7a matrix with mutation testing. CI asserts the **exact node IDs ran and passed** (count and names),
   so deselection or skip fails the job (see WP7a plan for the mechanism). No skip/xfail in release gates.

---

## 10. Work-package DAG, ownership and gates

| WP | Kind | Owns (new or edited) | Depends | Gate |
|---|---|---|---|---|
| W0 recovery receipt | read-only | evidence note only | — | now |
| W1 measurement kernel + golden tests | CPU fixtures | `metrics/home_measurement.py`, `tests/metrics/test_home_measurement.py` | W0 | after reseed night ends (shared `metrics/` import) |
| W2 rank transform + typed key | CPU fixtures | new `search/fitness_transform.py` (proposal), tests | W1 | same |
| W3 score ledger | CPU | Explorer SQLite schema migration, replay adapter | W1 | owner OK for schema |
| W4 pilot waterfall + G1/G2 | archive pilot | `docs/evidence/v12_pilot_*/` | W1, W3 | owner OK for real replay |
| W5 V12-A research profile + calibration | CPU | research profile module, no `versions.py` entry | W4 | — |
| W6 Explorer/DI views | GUI | explorer/query, DI service | W3 | after W3 |
| W7a placement | CPU then GPU | see WP7a plan | W0 | owner OK for policy identity; GPU after campaigns |
| W8 controlled search (G5) | GPU | night YAML | W2, W5, W7a not required | owner dispatch |
| W9 geometry mechanisms | GPU | versioned generator families | W8 baseline | owner dispatch |
| W10 system/prototype | physical | — | W7a, W9 | owner |

Writers ≤ 3 concurrently, disjoint files, parent integrates and owns git. Every pushed commit updates CONTINUITY and ISSUES;
new files get INDEX/CODE_MAP lines in the same commit. Rollback: every new identity is additive; reverting a WP leaves V11,
historical records and existing tests unchanged.

---

## 11. Owner decisions (needed, not blocking the CPU work)

1. Equal wobble in **degrees** (recommended) or relative to beam width?
2. Confirm Home bands H 900 / V 1600–8000 as the new profile (legacy 880/1568 kept as recorded).
3. Approve the measurement kernel in `metrics/` (D2) instead of `explorer/`.
4. Approve the rank-transform failure ordering (D4) for new searches only.
5. WP7a: approve the placement policy identity, the product-mode admission refusal and the AGENTS.md placement rule text.
6. Home-next: approve reordering (verify A/B first, installed cases as labeled flush controls, BO held).
7. WP7a specifics: keep-out sizes and allowed forward mouth projection; support model and mass data source; commit ~3 MB of
   mesh fixtures so real-mesh tests run in CI; run CI on `hornfab-all-*` pushes; switch the woofer screen default policy.
8. Confirm the missing DI coefficients of the two non-baseline V12 profiles (R08), or drop those profiles.

## 12. Risk ledger resolution

| ID | Resolution |
|---|---|
| R01 | D1: research profile; no `versions.py` entry until G5 passes and the owner approves |
| R02 | Both band policies kept, profile-identified; side-by-side in G2 |
| R03 | Corrected detached mask as a flag; scored A4 uses monotonicity defect (D6) |
| R04 | Kernel uses `acoustic_v2.balloon_di` semantics (nonfinite invalidates); G1 cross-check vs `pattern_quality` |
| R05 | Rotation/seam/pole/coarsening fixtures in W1; island count is a flag only |
| R06 | Duplicates fail; discrete trapezoid is the single definition; dense grid is separate identity |
| R07 | D3 + §2.3 counterexample |
| R08 | OPEN, owner Q7 |
| R09 | Size recomputed from stored mesh extents vs selected box; acoustic J and guidance stored separately; never double-added |
| R10 | D4 |
| R11 | §4: route through `bo/policy.py`, register provider |
| R12 | §5 item 4 |
| R13 | §5 item 2 |
| R14 | Readout parameterized by resolved brief; ideal LR4 relabeled (§7) |
| R15 | `unsupported` status; time-domain only from dense complex sweeps |
| R16 | Parent overlap map; no edits under live imports tonight |
