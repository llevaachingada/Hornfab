# HornFab | Integrated acoustic intelligence, V12 and campaign continuation

**Senior architecture-review dossier for Opus — revision 2** · 2026-12-09 ET · Includes owner-mandated geometry-first placement and release-blocking regression requirements · Review draft, not an implementation authorization

## 0. How to use this document

This is the single consolidated input to a senior design review. It reconciles (A) the supplied *Acoustic objective V12 research and design proposal*, (B) the Astra continuation and senior handoff, (C) the original Astra transcript and (D) a new read-only inspection of HAL plus additional external research. Sections 1–12 are the integrated decision and architecture layer; appendices preserve both complete substantive source handoffs so that the reviewer can challenge the synthesis rather than rely on a summary. Earlier executable instructions inside appendices are historical proposals, **not current authorization**. The current assignment is to review, expand, reason and produce a deeper architecture/implementation plan; do not execute the plan merely because an appendix says implement or dispatch.

**Review outcome sought:** make a defensible decision about how HornFab should measure, select, optimize, verify and eventually manufacture high-quality compact horns and two-way loudspeakers, while salvaging the existing campaigns and archive. The key deliverable is a concrete, adversarially reviewed architecture with evidence, alternatives, data contracts, phased migration, exact code anchors and validation criteria. Not a new arbitrary weighted objective, another broad GPU campaign, or a wholesale rewrite.

Evidence labels used throughout:

- **LIVE**: source/process/config directly inspected in this review on HAL; a point-in-time observation, not a promise about later state.
- **RECORDED**: prior source handoff, archived simulation or transcript result; not independently re-solved or recomputed in this review.
- **EXTERNAL**: publication or documentation checked at public page/abstract level, unless stated otherwise.
- **DERIVED**: mathematical consequence or arithmetic based on specified assumptions.
- **PROPOSAL / OPEN**: a design choice or unresolved research question, not an implemented feature or owner approval.

Navigation: [Integrated review](#0-how-to-use-this-document) · [Risk ledger](#3-senior-discrepancy-and-risk-ledger-read-before-implementation) · [Geometry-first placement and regression](#91-owner-clarification-2026-12-09-subsequent-review-geometry-first-system-placement-is-mandatory) · [Opus assignment](#12-deliverables-requested-from-opus-not-from-an-implementation-worker) · [Appendix A: V12 proposal](#appendix-a-source-v12-acoustic-objective-proposal) · [Appendix B: Astra continuation](#appendix-b-source-astra-continuation-and-senior-handoff) · [Appendix C: research register](#appendix-c-additional-external-research-and-applicability-register).

Read the integrated sections before using Appendix A or B. Appendix C is the additional research/verification register. The source prose is retained, with mechanical cleanup of copied UI debris. Do not resolve conflicts by copying the last source blindly.

## 1. Executive judgment and owner intent

V11 is useful, not broken beyond repair. The strict Home campaign found the first apparent compact, steady-beam candidates near the desired threshold. Its loss also double-counts some correlated behavior, does not fully characterize a three-dimensional pattern, has inadequate high-frequency support for certain geometry mechanisms, and is not a finished-system or perceptual quality metric. The right next architecture is **one measurement foundation, multiple explicitly versioned decisions**: native historical J, strict Home eligibility and steadiness ranking, experimental V12 acoustic loss, and a separate installed-system assessment. This avoids implementing three competing definitions of the same acoustic quantity.

| Binding design intent / existing policy | Implication |
|---|---|
| One constant H angle in 75–85°, one constant V angle in 45–55°; H/V equally important | Flat 46° V and flat 50° V tie on steadiness; a wandering beam inside the allowed interval is worse. Do not replace this with a per-frequency dead zone. |
| Home two-way, nominal 80×50°, 10- or 12-inch woofer, nominal 900 Hz crossover | Compare 800–1100 Hz; below the vertical knee, seek a sensible woofer transition rather than force 50° at 900 Hz. |
| Assessment bands proposed H 900–8000, V 1600–8000 Hz | Screen and full-band claims must be separate. Existing Explorer constants differ; see R02. Eventual 16 kHz behavior remains important. |
| 500 mm target width; current Home selection box 500×390×300 mm W/H/D | Height/depth are design trade-offs and current selection policy, not fundamental geometry limits. Keep width-only exploration views. |
| Mandatory Size5: enforce false, max utilization 1.30, sanity max 1200 mm, soft weight 1/tolerance .05 | Actual solved extents; valid oversized geometries retain acoustic evidence. Hard resource/geometry guards remain. No new size policy without approval. |
| Geometry-first installed system placement: minimize relative vertical spacing and required acoustic time alignment via signed depth optimization, subject to collision, support and acoustic quality | Mandatory independent system policy and regression gate; see §9.1–9.2. Do not silently substitute fixed flush placement or standalone horn J. |
| Driver classes separate; intentionally non-CD designs retain own intent | A 75×55 Crowe-X study is separate and experimental; no silent generalization of CD loss to JMLC/loading-led or other non-CD objectives. |
| One checkout; current live jobs; frozen `docs/plan/01_CONTRACTS.md` | No worktrees, new keys, changes to installed HornLab packages, production replay publication, GPU jobs or git mutations from this review assignment. |

**Recommended review decision:** stage V12 as a research-only measurement and replay profile first (not yet a registered production objective version), then decide whether a new scalar version, explicit constrained ranking, or a combination is justified. The source V12-A coefficients/formulas are an excellent candidate for a falsifiable experiment. They are not the final engineering specification. Preserve the owner's steady-first shortlist independently even if another exploratory objective finds better tonal/spatial alternatives.

## 2. Live state, recovered evidence, and changes since the earlier handoff

### 2.1 Read-only checkpoint

LIVE: canonical checkout `C:/Users/hunte/Hrns/hornlab-search`, branch `hornfab-all-2026-11-18`, HEAD `a0d75877` tracking origin; previous reseed branch `task/08-home-reseed-2026-12-08` at `5d8831ba` per earlier inspection. No new commit observed during this integration pass. Reseed controller 39520 and extension controller 36288 still existed and the latter was waiting on the former at inspection. `runs/nights/home_next_2026-12-09.yaml` exists (last write 18:46:31 ET); no home-next launch log/controller found. These PIDs are historical evidence, never dispatch inputs. The last two completed rows in reseed summary still showed beak and native watchdog stops. Recheck via `tools/night_status.py --since-hours 48`, actual process command lines, GPU lock, logs, file digests and run summaries before any later action.

**New concurrent work:** the live worktree now also has modifications to `hornlab_search/design/generators/grid.py`, `gui/server.py`, `gui/study_jobs.py`, `objective/scalar_v8.py`, `search/evaluate.py`, `studies/package.py`, `pyproject.toml`, associated tests and test/BO guides, plus new `docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`. Do not attribute these to Astra or fold them into the scoring lane. The evaluate diff inspected is removal of a UTF-8 BOM, not a changed evaluator algorithm. Other diffs were inventoried but not fully reviewed; another agent appears to be doing test-infrastructure remediation. Earlier 59 failures/4 errors and 77 focused passes remain historical, not today's full-suite result. New owner-decision note reports main `.venv` has QD but not BO, sanctioned bayes-venv has BO but not ribs; proposed dependency and test gating decisions require separate review. No blanket green claim and no new dependency install in this task.

LIVE: `objective/versions.py` currently lists `(1,2,3,4,5,6,7,9,10,11)`. V12 is **not registered**; do not assume a v8 file is a supported score version. New production version requires dispatch, records, configuration, replay, BO, caches, comparison and GUI identity parity; preserve frozen historical methods.

### 2.2 What we have learned from the archive and current run

RECORDED from V12 proposal: 400 unique designs across seven recent same-brief runs, 246 fit current product box; recorded sum-of-weighted-terms reconstruction max error 7.1e-15. A second snapshot had 401 unique, 246 fit, 118 fit+mean windows. These are separate snapshots, not an independent validation of formulas from raw pressure. The prior 33,760 archive survey (including near-duplicates) reported zero eligible under its legacy 3° both-plane/500 mm filter; not directly comparable until bands and measurements align. Archive backfill remains paused; 15,000 historical draft-profile replays are not current Home J; 86 paired responses of 98 in the isolated pilot, 12 insufficient. Earlier count of 85 complete in reseed evidence is a distinct replay/checkpoint; reconcile manifests rather than merge counts.

| Snapshot design | W×H×D mm | H mean / RMS ° | V mean / RMS ° | V900 / H8k ° | Min loaded-band normalized Re z | Evidence |
|---|---|---|---|---|---|---|
| A d22f9a6d46cd | 454.9×313.7×272.6 | 77.67 / 2.30 | 50.80 / 1.58 | 101.3 / 72.6 | .882 | screen |
| B 292200a5570a | 429.3×340.5×273.3 | 77.89 / 2.57 | 53.77 / 2.42 | 94.2 / 67.7 | .746 | screen |
| finish f9f50032c50d | 491.6×360.5×276.8 | 75.51 / 3.08 | 54.51 / 2.82 | 84.7 / 73.8 | .637 | partial screen snapshot |
| FAV-008 ffe776cb18ff | 500×390×272.9 | 80.54 / 3.31 | 53.47 / 3.12 | missing / 74.4 | .705 | verify tier only |
| Crowe-X d40424a4ed28 | 479.9×323.5×209.3 | 73.97 / 4.39 | 55.89 / 2.28 | missing / 73.9 | .474 | diagnostic 80×50, verify tier only |

Crowe-X installed case uses **different parent 5e4e2c19caca**. Do not link its installed result to d40424a4ed28. The A and B runs `20261209T200205Z-screen-43e8c1` and `20261209T204746Z-screen-fad467` had 90 and 100 valid rows respectively (B two refusals), 2739.953 and 3214.203 seconds wall time. The cumulative best eligible RMS trends A 3.08→2.68→2.30°, B 3.98→3.67→2.57° suggest promise, not convergence. The V12 proposal's separately computed A V mean 51.0° differs from 50.80° in the snapshot. **Do not average them**; R02 explains a likely difference in band integration, which must be reconciled from raw samples. Neither ranking uses newly verified connected-main-lobe widths.

V12 source evidence on existing J: top 20 median weighted contributions (constancy .879, off-axis .582, flat .354, DI std .328, flat CV .306, LW .123, NACC .074, ripple .031, coverage .003, loading 0). High Pearson correlations on 246 fitting designs: constancy/coverage .988, flat/CV .928, ripple/NACC .923, ripple/LW .921, LW/NACC .901, constancy/offaxis .854; coverage/flat CV −.838 and constancy/flat CV −.792. Removing constancy retained 14/20, loading 16/20, offaxis and DI std 17/20. See complete tables in Appendix A. Correlation is not proof of redundant causal gradients; zero median is not zero safety value. Use within-family and within-run analysis, block bootstrap, and out-of-family validation; examine rare pathologies and tail cases as well as leaders. No blanket removal of loading or other terms yet.

## 3. Senior discrepancy and risk ledger (read before implementation)

| ID | Observation and source | Consequence / required resolution | Gate |
|---|---|---|---|
| R01 | LIVE: `versions.py` ends at 11; archive handoff says comparison layer first; V12 proposal says new objective. | Research-only immutable profile first, not production dispatch or config schema changes. Opus must define version transition and parity separately. | Architecture |
| R02 | LIVE: `explorer/query.py::HOME_PLANES = ((h,880,75,85),(v,1568,45,55))`; `follow_on.py::measure` imports these, checks f.max≥7500 and uses stored bins. Home brief says 900/1600 and 8000. V12 proposal assumes latter. | Explicit versioned exact band policy; legacy snapshot stays as recorded. Recompute from raw signed cuts with support including endpoints; no silent migration. Different V means are not necessarily errors. | Measurement + campaign report |
| R03 | LIVE: `acoustic_v2.balloon_lobes` returns `outside_power_fraction` across *all* cells outside main region, not detached above-threshold power. `pattern_quality.balloon_lobe_map` delegates to it. | Do not plug this field into V12's 1% detached-lobe term. Add scoped new output with mask `above & ~main`, numerator/denominator and threshold identity; retain all-outside power as diagnostic. | A4 |
| R04 | LIVE: `pattern_quality.balloon_directivity` uses legacy sin-theta weighting and may accept partially finite rows; `acoustic_v2.balloon_di` explicitly invalidates any nonfinite sample and uses pole-row mean reference. Grid shape alone does not prove actual coordinates/order. | Compare reference, quadrature and NaN semantics; validate finite rows, unit vectors, grid ordering, pole consistency, coverage and seam topology. Choose one new canonical adapter; retain historic outputs. | A2/A4/A7 |
| R05 | LIVE: `balloon_lobe_map` labels resolution coarse; `_flood_main` wraps phi, seeds boresight row; `_islands` uses four-neighbor graph. | Test polar cap connectivity (including south pole), seam wrap, disconnected islands, rotation/grid sensitivity, threshold jitter and angular convergence. An unresolved narrow lobe is not absent. | A4 |
| R06 | V12 source uses trapezoidal frequency weights and a duplicate-sample invariance test, while strict support needs unique increasing f. | Reject duplicates unless an explicit identical-observation dedup policy is applied first; distinguish discrete quadrature and continuous interpolant. Do not promise arbitrary insertion invariance for squared residuals. | A1–A7 |
| R07 | V12 A1 combines max RMS and combined RMS in 50/50 sum. Owner's Home ordering uses lexicographic worst then symmetric RMS. Weighted sum can reverse these. | Keep separate Home ordering; study scalar, constrained, lexicographic/epsilon alternatives and verify owner intent. No claim scalar alone enforces steady-first. | Decision |
| R08 | V12 profiles copied out of a chart omit final DI coefficient for some variants. Six visible numbers sum to 97/95/97; balanced seven weights confirmed in text 30/15/10/15/15/10/5. | Preserve visible numbers as source; residual 3/5/3 is only inference assuming sum 100. Confirm before registering profiles. Other weights are experiments, never defaults. | Profile |
| R09 | LIVE: Size5 `size_penalty_terms` uses measured max utilization with unknown fill, evaluator adds after acoustic loss. Historical replay reuses saved utilization per internal audit. | Recalculate against selected box from actual mesh extents, unknown not feasible; store acoustic J and search guidance separately. Avoid double-add; 1.30 cap can yield size cost 36, include in worst-valid proof. | Replay / optimizer |
| R10 | V12 terms nonnegative but e.g. deep dB notches/impedance deficits can exceed legacy finite penalty. LIVE `PENALTY_FAILED=1000`, `NAN_TERM_FILL=30`. | Typed outcome ordering or proven bounded valid search transform with explicit caps and policy; no missing→zero or good score on failures; do not alter V11 failure semantics. | Production admission |
| R11 | Prior handoff: BO probe unsupported for point-grid kind; benchmark adapter avoids production pool and uses J not RMS; changed searched keys A/B cause history refusal. | Treat as distinct experimental route with explicit authorization, or register canonical provider and test full lifecycle. Rebuild vectors from complete physical params, not old normalized coordinates. Separate screen/verify/source. | Campaign |
| R12 | Six of seven reseed jobs watchdog; `watchdog_verdict` bound pin independent of stagnation config; exact reason per job not yet read. | Diagnose actual stdout before asserting all six pinned. Never weaken globally; justified pin_ignore only for hard/prescribed limits; new versioned bounds if exploratory. | Campaign |
| R13 | Missing `pair_x_neutral`; `x_short/long` vary aperture and depth; `x_exit50` different ideal source. | Neutral geometry/acoustic identity and matched mechanism comparisons; label confounding; never claim specific real-driver response. | Campaign |
| R14 | `readout.py` name-prefix X exception, exact loading-bin assumption, nearest installed frequency, perfect per-frequency phase/equalization. | Resolve brief explicitly, support exact desired bands, label ideal upper-bound diagnostic; validate staged mesh digest and actual source. Avoid pretending ideal acoustic LR4 is electrical crossover. | Campaign/system |
| R15 | Source recommends early reflections and time-domain metrics; archive often has partial cuts or sparse complex grid. | Unsupported is not poor or good: separate complete-system standards-style, dense verification and physical tests. No reconstructed waterfall from sparse log grid. | Product |
| R16 | New concurrent changes and unresolved interpreter/test matrix. | Parent owns overlap map; no production edits during dependent active imports; use sanctioned environments, actual test evidence and frozen contracts. | Release |

Additional concerns Opus should resolve: whether archived raw pressure is sufficient for each requested term; which symmetry maps are legitimately applied; source-dependent maximum modal band; actual observation distance vs far-field; whether a candidate's `design_hash` identifies physics or just geometry and whether response/content digest must distinguish identical geometry with different driver or mount; measurement profile canonicalization without path-dependent IDs; handling non-CD profiles. Review must state which conclusions are confirmed by source and which need new tests.

## 4. Architecture alternatives and recommended seams

```
immutable geometry + response + solve provenance
                    |
        typed, versioned measurement kernel
     (raw physical values, masks, support, uncertainty)
            /             |               \
       Home rank      objective adapters    diagnostics
      + eligibility   legacy v11 / V12-A    + verification
            \             |               /
             immutable score/measurement ledger
                    |                 |
                 Explorer       search admission + optimizer
                    |                 |
         installed fields + actual driver + DSP
                    |
             separate system decision and prototype
```

**Architecture A (preferred first):** independent measurement/comparison layer, legacy native score unchanged, V12-A research evaluation on immutable artifacts only. High reusability; minimal risk; proves whether new data supports the intended comparisons. Builds directly on `SCORING_REVIEW.md`. It does not yet give live CMA or BO a new loss.

**Architecture B (conditional):** register a new scalar production objective with the same measurement kernel; expose explicit constraint terms, typed failures and matching replay. Easier for existing optimizer interfaces, but difficult failure ordering and possible hidden trade-offs. Only after offline and dense evidence; objective registry, config validation, objective terms, dataset identity, cache semantics, study exports, reports and resume must change atomically under authorization.

**Architecture C (conditional):** constrained/multiobjective or lexicographic search using steady-first, spatial fidelity, loading and size as distinct outputs. More aligned with owner priorities and exposes Pareto trade-offs, but difficult learning with sparse/noisy observations and discontinuities; existing BO size5 composite/Pareto restriction must remain until parity tested. Compare rather than mandate. Use an epsilon/feasibility gate or smooth surrogate guidance, not a giant refusal plateau. Keep finite failure records for optimizer and refuse physical invalidity, not merely unattractive product dimensions.

**Architecture D (later):** quality-diversity archive and separate installed-system selection. Use CMA-ME or existing QD path to illuminate useful dimensions (size/height, achieved steady H/V, loading and verified compatibility) not a new competing scalar. Behavior descriptors fixed, interpretable and supported; include duplicate/near-copy policy. Do not assume global multi-family GP learned from incompatible geometry parameters. Current QD/BO interpreters differ; do not add dependency architecture by fiat.

Opus: compare these explicitly with a simple keep-V11-plus-diagnostics baseline. Write an ADR explaining why chosen seams are minimal and what would falsify the preference. Identify which code owns each metric, which inputs, and which consumers cannot independently reimplement it. Reuse existing `metrics/acoustic_v2.py`, `pattern_quality.py`, `cd.py`, `spectral.py`, `spinorama.py`, `loading.py`, `reflection.py`, `objective/replay.py`, `objective/size_penalty.py`, `system/angular_match.py`, `system/score.py`, `explorer/query.py`, and current evidence tooling. The suggested `explorer/home_measurement.py` and `explorer/score_evidence.py` in repo's scoring handoff are design proposals, not assumed existing code. Compare shared metrics package vs Explorer adapter dependency direction; optimizer must not depend on GUI or a mutable database. Do not write new mesher/solver or bypass existing pinned package workflow.

### 4.1 Contract candidates (internal design sketch; not new public keys)

| Record | Mandatory semantics |
|---|---|
| Response evidence | content digest, geometry/recipe hash, physical params, mesh digest/extents, driver/source/normalization, mounting, symmetry and actual quadrature, backend/pins, observation convention, solved frequencies/angles, fidelity, validity and failure reason |
| Measurement profile | immutable algorithm version/digest, frequency bands and boundary policy, angular coordinate/weight policy, threshold definition, source/fidelity support, explicit reference convention |
| Measurement result | quantity, unit, raw array or summary, support by frequency/direction, status (`valid`, `censored`, `missing`, `unsupported`, `failed` candidates), flags, interpolation boundaries, evidence tier, uncertainty/margin and provenance |
| Objective profile | immutable resolved canonical content + code identity; weights, tolerances, constraint policy and required terms, source cohort; separate from search bounds and from native archived record |
| Score evidence | response + measurement/profile identity, raw measurement references, normalized terms, weighted contributions, acoustic J, guidance penalties, eligibility status and explicit reason, score result version |
| Search observation | exact normalized↔physical roundtrip and geometry hash, resolved config/brief, exact loss identity, fidelity/cost, seed/lineage, valid/refusal/failed outcome, unique physical eval and cache state |
| Installed system evidence | original parent(s), actual cabinet and mesh/field digests, source channels and coordinate origin, complex reference, driver transfer, electrical/acoustic filters, placement, delay, EQ/headroom and applicability |

No native J rewrites. A digest must exclude mere path aliases but include content-affecting data; specify canonical serialization, finite value rules, units and ordering. Idempotent replay and append-only history. Store partial diagnostics independently from comparable aggregate scores; keep measurement support and product eligibility distinct. Before adding schema fields, use existing contracts or log contract gaps. Explore SQLite integrity/FK, append-only transactional writes, interruption recovery, atomic snapshot publication, stable pagination and explicit generation identity. No broad archive replay or new publication authorized here.

## 5. V12-A candidate mathematics: retain, challenge, calibrate

Appendix A gives full formulas, initial normalized scales and coefficients. Do not interpret the following audit as changing those formulas in production. Baseline coefficients sum to ten: BW 3, seat 1.5, edge 1, shape 1.5, axial 1.5, load 1, DI .5. Baseline proportions 30/15/10/15/15/10/5%; relative coefficients after normalization, **not actual contribution share or psychoacoustic importance**.

### 5.1 Common measurement support

Define x=log2(f), require finite positive strictly increasing f, no silent sentinel, full requested bands with supported actual brackets. Compute normalized trapezoidal weights w; for a weighted mean μ=Σwb and RMS σ=√Σw(b−μ)². A clipped boundary may be interpolated in log f only if bracket gap is supported, not extrapolated. The existing archive handoff proposes at least three in-band bins and 0.5 octave maximum full gap for screening, whereas `follow_on.py` uses ≥5 bins without complete endpoint support. This is a testable policy proposal, not evidence of sufficient resolution. Track max full gap, censored crossing and actual angular sampling; require denser evidence for promotion. Fix duplicate behavior explicitly. For [45,55,45] at three equally log-spaced nodes trapezoid weights [.25,.5,.25] produce mean 50 and RMS 5. If instead you integrate a piecewise-linear interpolant exactly, squared residual integral differs (RMS 2.887 about mean 50); don't mix definitions. Inserting samples into a sloped segment changes discrete trapezoidal squared-error approximation. Define one version and test it; exact constants and insertion within an originally constant segment should remain invariant.

At −6 dB nominal threshold decide whether the repo's half-pressure convention (20 log10 .5 ≈ −6.0206) or literal −6.000 is used, record it. Main lobe is the connected forward interval at each signed H/V cut, requiring both sides and valid outside tails. Censored widths retain lower bound, disconnected lobes separate. Directional cells and cut widths cannot substitute for each other without support. Full-balloon quadrature uses linear power and actual directions; validate coordinate mapping, poles, seams, symmetry, distances and angle steps. For 10 m simulations and large apertures, verify far-field convergence separately, not simply assume distance sufficient. Keep practical listening-distance fields separate.

### 5.2 Metric decision table

| V12 candidate | Source specification | Senior questions and provisional action |
|---|---|---|
| A1 BW | 0.5 max(σH,σV)/3° + 0.5 symmetric RMS/3°; own mean, H900–8k V1600–8k | Keep candidate; Home eligibility + ordering lexicographic outside J. Check actual lower bands and dense pairs. A stable wrong angle must pay only angle miss, not stability error. |
| A2 Seat | D=L(f,Ω)−L(f,0), remove each direction's mean D; RMS 1 dB, ellipse ±30° H ±10° V, 1.6–8k | Exact angle coordinate and ellipse membership required; choose angular weights/partial-cell treatment. Fixed mask, not candidate-defined mask; common frequency gain cancels; null on axis makes reference unsupported. Compare M2 without renaming. |
| A3 Edge | 30–40° H, 10–25° V, corresponding band; 0.5 mean + 0.5 P90 directional RMS over 1 dB | Define weighted quantile, sign/plane combination, endpoints, minimum directions. With sparse 2.5° cuts P90 is unstable; keep worst actual notch and frequency diagnostic. Avoid overlap with seat/interior mask; compare two cuts vs true annular/3D edge. |
| A4 Shape | 30% excess over +0.5 dB / 1 dB RMS, 35% detached lobe power /1%, 35% interior below −6 dB /1 dB RMS; inner 80% ellipse, 1.6–8k | R03–R05: existing outside power differs. Declare solid-angle, log-frequency RMS/aggregation for each (source not fully explicit), graph topology, threshold and interior taper. Do not penalize normal sidelobe-free energy outside target by labeling it detached. Use continuous surrogate for search and hard verified defect flag if supported; study stability across grid/threshold. Report −3/−6/−9/−12 contours, M1, island count. |
| A5 Axial | 0.45 R_all/1.5dB + .35 R_low/1.5dB + .2 P95/3dB after single log trend, 900–8k and 900–3k | Merges flat/CV; fit weighting and weighted quantile specified. Detrending can hide large tilt or unachievable correction; retain slope and peak, realizable bounded EQ/gain/headroom later. Narrow notch may escape percentile; evaluate max plus bandwidth. |
| A6 Load | .6 RMS positive deficit below Re z=.5 /.15 + .4 maximum deficit /.15, 900–5.6k | Keep candidate; compare legacy first crossing/onset, sustained onset at .2/.5, complex Re/Im and 800–1100 band. Driver/source-specific normalization and cap/loaded_hi; 2-inch first cross-mode around 3.96k for ideal duct, not universal actual modal excitation. Qualify driver only with actual driver evidence; zero loss means no deficit, not unlimited efficiency. |
| A7 DI | full-sphere log-weighted σDI/1dB, 1.6–8k | On-axis and LW-referenced DI separate; cannot infer beam shape. Compare against spatial and shape terms on grouped holdout; smooth intentional DI rise in non-CD not inherently bad. NACC/DI slope/roughness diagnostic initially. |

**Critical A4 implementation clarification (PROPOSAL for Opus):** let q_i=10^(D_i/10), a_i be actual quadrature weights, M be connected boresight region at the threshold. Detached power fraction = Σ_{i ∈ (above threshold \ M)} a_i q_i / Σ_all a_i q_i. Outside power uses all i ∉ M and is a different diagnostic. A uniform omni pattern should have no detached islands, but obviously fails Home angles. A tapered beam with no detached lobes can legitimately radiate substantial power below the threshold. For V12 shape penalty compare per-frequency detached fraction RMS, integrated fraction, and continuous excess outside a fixed mask; report sensitivity rather than choose an arbitrary 1% cutoff as fact. Require finite valid denominator and no missing cells. Rotation tests should reveal aliasing not hide it. Verify interior mask doesn't penalize intended taper; note boresight may not be the max, and a +0.5 dB lobe threshold is a hypothesis. Keep explicit topological diagnostic and uncertainty; smooth search proxy may reduce ranking discontinuity but must not replace final defect reporting.

**Mean-angle and size guidance:** source proposes J_search=J_acoustic + Size5 + 2[(mH/5°)^2+(mV/5°)^2]. Keep as one experiment. Product selection separately requires measured complete eligible conditions; compare feasibility-first or epsilon constraint handling. Do not redefine `max_utilization`, add cost twice, or change old brief IDs. Test continuous worst-valid ordering, very poor valid vs failure, missing status vs feasible, invalid geometry vs size misses, and optimizer-specific behavior. An unbounded positive loss cannot be guaranteed below a finite sentinel without a bound or a typed ordering. Derive mathematical bound per term including size and angle; if clipping, preserve raw unclipped diagnostics and show saturation effect. Production code changes require fresh ADR.

## 6. Empirical replay, calibration and validation architecture

### 6.1 Corpus and comparability

Start with deterministic fixtures and exact historical V11 replay, then sample 500–1000 unique geometries as proposed. Separate by source, exact exit geometry/angle/cap, symmetry, mount, backend/pins, mesh and solved grids, distance, response identity and objective; comparable measurement bands alone are not comparable physics. Include multiple families, random/nonleader, near bounds, poor loading, negative controls and pathological patterns, current A/B/finish candidates and screen/verify pairs. Preserve all occurrences; canonical group by geometry plus physical response identity. Group train/calibration/holdout by run, family and parent lineage; cross-run duplicates and near-copies cannot leak. Pin manifest and digest before seeing outcomes. Stratify missing/unsupported rather than cherry-pick supported leaders; report denominator waterfall and per-term support. Compare legacy cutoff 880/1568, exact 900/1600 policy, legacy outermost vs connected, finite-radius vs far field, and new loss separately to attribute changes. Keep archive rescore paused until scope and authorization.

### 6.2 Experiments and outcomes

| Gate | Experiment | Required evidence |
|---|---|---|
| G0 | Frozen fixtures, analytic oracles and historical replay | Original V11 byte/tolerance parity, synthetic constant 45/46/50/55 tie, 56 zero wobble/positive miss, [45,55,45], swapped planes, [0,4] vs [3,3], signed/missing crossing, censoring, negative/zero normalization, no unsupported aggregate. Isotropic DI 0, cardioid/dipole appropriate reference 4.771 dB; validate half-power vs half-pressure convention. |
| G1 | Raw metric parity and robustness | Cross-check canonical and new adapter on same pressure; linear power vs dB average, pole/seam rotation, axis reference, nonfinite cells, coarsened grid, sharp excursion, duplicate/frequency gap, exact boundary, common EQ cancellation, unknown size. Keep expected-failure cases. |
| G2 | Paired archived replay and ablation | Raw values, J and support, per-family/within-run correlations, IQR × weight, leave-one-term-out, rank reversals, bootstrap by lineage, top-k overlap, Spearman/Kendall, Pareto, weight perturbations and pathological detection. A high correlation on a narrow cohort is not enough to eliminate a safety gate. |
| G3 | Profile calibration | Predeclare physical scales or calibrate using frozen training set and holdout. Evaluate 7-term candidate, minimal ablation and legacy V11, alternate owner-priority scalar, feasibility-first and Pareto. No dynamic population normalization. Use raw independent outcomes, not winner J alone. |
| G4 | Paired fidelity | Same mesh/different solved frequencies, same frequencies/different mesh, same pressure/different angular quadrature, near/far field and actual source variants separately. Compare rank reversal, absolute metric differences, tie margin and outliers, check 8–12 and 12–16k. No assumption of independent random noise for systematic grid differences. |
| G5 | Controlled optimizer experiment | Only authorized, identical starts, free keys, bounds, budget and fidelity, replicated seeds, matched cost, account for refusals/cache hits/wall clock and unique valid counts. Compare V11/V12-A vs simpler alternatives. Report distribution not only best run; independent outcome metrics and Pareto front. |
| G6 | Installed/system and prototype | Phase-aware driver/cabinet crossover and realizable DSP, full supported radiation metrics, robust position tolerances, physical prototype measurements. No claim sound quality preference from scalar alone. |

Acceptance values must be predeclared from paired evidence; 3° RMS remains a useful engineering target, not audibility threshold. Screen/verify historical score differences ~0.13–0.49 J were reported, not directly a 0.2° beam uncertainty. Measure actual degrees and each metric before defining minimum gain. Use holdout and independent criteria to avoid tuning the loss to produce a favored family. Test parameter perturbation and manufacturing sensitivity on finalists; uncertainty intervals should be empirical and scoped, not falsely precise confidence guarantees.

## 7. Recover Astra's campaign without turning it into a V12 deployment

Current queue recovery and new objective architecture are separate tracks. Do not hold valid ongoing V11 experiments hostage to a speculative V12; do not queue an unverified eight-hour plan simply because V12 sounds promising. Existing staged plan has 29 jobs, 29,090 s total timeout cap (8h 04m 50s), already waiting extension has five jobs, 54,000 s cap (15h). These are configured maxima, not expected duration or new authorization. Preserve old queue/controller and no GPU overlap.

| Existing home-next allocation | Cap | Review decision |
|---|---:|---|
| 15 loading single screens | 3000 s | Add/prove neutral X; match A/B neutral vs parent; separate source variants and coupled aperture/depth changes. |
| 6 installed A/B/X ×10/12 | 6600 s | Confirm case identities, mesh/fields, normalization. Early tests useful before large continuation, not full real driver validation. |
| A 185 valid / B 165 / finish 105 configured | 14600 s | Verify seed/finalist early; split into measured checkpoint phases; new keys require sigma/activity preflight. |
| Experimental TuRBO | 3300 s | Hold unless explicit route and admission pass. Can propose reallocation within cap, not silently launch. |
| Verify A/B/finish and report | 1590 s | Move some verification ahead of long searches; compute real frequency/mesh cost before allocating. |

P0 sequence: check fresh git and process state → compare evidence/live YAML digests → inspect actual watchdog reasons → prove neutral controls and exact geometry/source identities → repair campaign-only readout and support, with fixtures → verify BO route, exact environment and config identities → dry run, resource checks and no duplicate controllers → produce explicit dispatch proposal/receipt, authorization separately → post-run ledger. Existing `refine.py` uses `bench.run_turbo` with raw proposal candidates through evaluator rather than production provider; direct benchmark route is distinct from provider-supported BO. Warm gate 100 unique and 0.2° gain not calibrated; optimize J while ranking report by wobble. Verify all valid cohort rows and fit basis, duplicate handling, attempt caps, return code and missing results. Do not promote unsupported provider result or claim BO is blocked in all possible paths. `economy_a/b.log` shows 64/64 geometry samples valid but old history unusable due changed searched keys; no mesh/acoustic readiness or expected hits established. Need actual sigma/knob activity sweep, not use unsupported history to choose confident covariance. `finish` 59/64 valid geometry-only; inspect refusals.

The watchdog bound pin may stop even when `no_gain_valid=0`, `stall_valid=0`. Inspect exact recorded cause and bound category; distinguish prescribed/hard vs arbitrary search bounds. Do not widen physical limits or ignore watchdog globally. New bound versions must be independent runs, physical provenance preserved. Observed A/B ~112–118 valid/hr wall-time; 8h budget cannot be spent twice. Count unique valid solves, refusals, retries, cache hits, actual wall/GPU seconds and verification separately. Compare marginal improvement and verified gain instead of continuing every arm to exhaustion. Queue commands, exact paths and details retained in Appendix B.

## 8. Geometry research: targeted mechanisms rather than a giant typology

The best candidate family is the leading compact R-OSSE-derived A/B pair, not a claim of absolute superiority. Keep native/finish, FAV-009 compact system option and Crowe-X 75×55 research separate. Use existing directional-sculpt, rolled and family-law research first. Compare alternatives through controlled interventions on the same parent and fidelity. Prior observed FAV-001 V-only k 1→3 improved loading penalty 2.645→1.951 with H8k 69→70 and V57→51; 2-inch exit improved penalty to .696 but H63; both H60/V43. Different driver brief means loading penalty not directly identical total objective. No assumption same effect on A/B. Test real/imag impedance near XO, supported onset and reflection proxy, high-frequency non-regression, main/secondary lobes and 3D shape.

| Mechanism | Controlled contrast / evidence | Danger or stop condition |
|---|---|---|
| V-only early flare | Same throat/H law, change V separately; hold other physical dimensions where possible or label coupling | HF narrowing in H/diagonal, altered vertical knee, resonance or shape changes |
| RX-inspired H waist/outward V relief | Neutral transform first, inward H waist, separate location/depth/recovery, actual area A(z) and section radii/derivatives | A radius dip not necessarily area contraction; wrong V inward shape not RX; source junction, wall intersections, dormant controls |
| X-shaped sections | Front-view X vs axial waist separate, same parent neutral and altered mechanism | 8k boundary exploitation, new lobes, coupled mouth change |
| Larger rollover | Independent termination/return radius and per-plane blend, verify generator vs meshed interior | Geometric fit approximations, area and shell clearance, oversized or incompatible cabinet; never generalize scoped family law |
| Driver interface | 36mm/2° neutral reproduction then versioned driver-specific radius/angle/cap/adapter, no global scaling | Ideal uniform source vs actual phase plug/modal behavior; no driver compatibility claim from generic 50.8mm source |
| Compact spacing | FAV-009, A/B and alternatives, separate height/depth trade-off and installed response | Standalone winner may fail real crossover/vertical lobing |

The RX H_round prior simulation improved H 5.3–7.5 kHz but shifted a narrowing defect to 8.5–9k (V 27° at 9k). An 8k screen hid it. **For new throat/termination mechanisms, 8–12k sweep and 16k finalist validation are gates**, not a reason to silently extend all production loss bands. Check source assumptions in modal regime, true mesh geometry (pinned mesher may approximate surface), convergence separately by grid/mesh and far-field observation, neutral parent geometry and acoustic replay. Preserve exact circular throat, tangent, C2 blends, positive passage, joint validity and shell clearance. Use versioned families if construction changes, no proprietary replica claim. Read `docs/knowledge/FAMILY_LAWS.md`, `typologies/directional_sculpt_rx.md`, relevant rolled/OSSE cards, `docs/research/favorites_2026-11-20/THROAT_LOADING_LEVERS.md`, `hornlab-typology-research`, `hornlab-acoustic-grounding`, `hornlab-shape-check`, `hornlab-generator-family`, `hornlab-search-economy`. Do not add dormant parameters or guess key names. Document exact geometry/sensitivity and actual bounds as an architecture output.

## 9. Installed loudspeaker and listening quality

The user ultimately wants natural tonality, consistent listening positions, predictable reflections, controlled radiation, useful coupling, transient cleanliness and dynamics. The last two cannot be established by current sparse ideal-source BEM. The 80×50 spec is a selected design goal, not a universal listening preference optimum. An independent system model should consume existing complex horn, woofer and port fields with common phase reference, source normalization and coordinate origin. If p_i already includes installed displacement, do not apply it twice. Use complex sum p_total(f,Ω)=Σ H_i(f) T_i(f) p_i(f,Ω), where H_i represents realizable filters/gain/delay/polarity and T_i the driver transfer referenced to the BEM channel. Establish channel units and avoid double-counting phase or radiation impedance. Optimize feasible filter/placement parameters on CPU before new expensive installed solves; verify top cases with full shared geometry/fields and measured driver data.

Six A/B/X ×10/12 staged cases in `system_runs/home_next_2026-12-09_epw8/cases`; EPW8 horn only, cabinet retains old grid; stage script checks SHA and bounding differences for nested X. Need actual case metadata, mesh digests, phase, source, cabinet parameters and status. Current `readout.py::crossover` divides each channel by its per-frequency on-axis complex value; ideal acoustic LR4 is a hypothetical shaped/phase-matched diagnostic, not physically realizable crossover or absolute output. It omits port and uses nearest bins. Never infer a real speaker preference from it alone. Existing FAV-009 10/12 spacings 310/349 mm and H/V level mismatch 2.42/2.09 and 1.71/1.33 dB vs FAV-008 372/411 mm and 4.59/6.06 and 3.90/5.02 dB; useful screening evidence. At 900 Hz λ≈381 mm, equal phase point sources first null arcsin(λ/(2d)), ~38° at 310 mm, ~28° at 411 mm; real individual polars, depths and crossover phase modify this. Compare frequency and position, 800/900/1000/1100, acoustic slopes, real driver safety, ±10° V listening region, wider off-axis lobing and spectral errors, crossover mismatch and smoothness. Prior December 2 adjudication found incremental slope matching indeterminate; do not turn slope into mandatory horn score.

For finished-system evaluation reuse properly supported CTA-2034-style listening window, early reflection, sound power and predicted room response, keeping reference and power averaging explicit (LW−SP and LW−ER for corresponding indices). Forward cuts do not provide full early reflection or power without known geometry and sampling. A standard-style prediction is not a specific room or formal standards compliance. Need driver headroom, excursion, distortion, thermal compression, wall vibration, output and actual acoustic measurement. Dense complex frequency sweep with defined window, spacing, bandwidth and phase/delay reference before impulse/group-delay/decay metrics; sparse log-frequency interpolation cannot create time evidence. For reflection proxy Γ=(z−1)/(z+1), only compatible plane-wave characteristic-impedance normalization/port reference; a curved cap or multimodal exit is not verified physical reflection coefficient. Preserve real driver modal/impedance evidence as separate tiers. Appendix A system priority vector 25/20/20/15/15/5 is a hypothesis; do not score missing nonlinear metrics zero or synthesize subjective rating. A system Pareto and evidence gates may be more useful than one weighted score. Prototype validation: measured impedance, free-field/appropriate extrapolated polar set, SPL/linearity (AES75 framework), compression/THD/IMD where feasible, sensitivity/driver load and tolerances, and controlled listening after level matching. No promise of lower distortion from normalized Re z alone.

### 9.1 Owner clarification (2026-12-09, subsequent review): geometry-first system placement is mandatory

**Owner decision:** optimize relative vertical horn/woofer spacing AND depth offset without physical collision; minimize the relative time-alignment/DSP burden by physical placement before using DSP for remaining correction. This is a mandatory invariant of the integrated system optimization, not an optional display diagnostic or a weight that can silently be dropped. This clarifies, rather than replaces, the standalone Home/V12 horn objective. A horn-only optimizer does not know the installed source position; its ranking must remain distinct from the assembly optimizer. A low delay is not permission to sacrifice listening-window response, crossover safety or mechanical feasibility. DSP is still needed for crossover filtering, protection and potentially response shaping. Do not equate small correction with subjective superiority or prohibit DSP when acoustically justified.

**Critical precedence:** this section and WP7a supersede any earlier wording in this dossier or appendices that treats an arbitrary fixed pose, front-face flushness, positive-only depth search, per-channel independent phase normalization, or collision PASS as sufficient placement optimization. Keep old runs as immutable controls, not automatically optimized product candidates. The regression gate applies to future system selection and all entrypoints; implementation remains owner-gated.

#### 9.1.1 Exact incident and new live evidence

LIVE checkpoint HAL, branch `hornfab-all-2026-11-18`, HEAD `23ccca8b` (later than the original dossier's `a0d75877`); original user screenshot `/hw/case/hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434?tab=geometry3d`. Case files under `system_runs/system/hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434/`. Inspect `manifest.json` (payload fields may themselves be encoded JSON), `adapter_spec.json`, `stage_report.json`, `run/project.snapshot.blab.json`, `run/compiled-system.json`, `run/request.json`, `run/domains.json` and actual mesh arrays. Case = original 1-inch Le Cleac'h rollback asset `9e02db06ecc3`, full-domain design `f04827bc5973`, SHA256 `9b4057c27ba72779dc07bbf4a50f910ea9223fb982f0071cb0fb3139cf49815d`, pose identity `e103801d9faca608`. Cabinet 420×620×420 mm, front z=0, top y=310; woofer y=98, moving diameter 260.51 mm, frame OD 315.2, rear depth 140.6. Source is ideal horn velocity and demo woofer voltage, not commercial measured response. Seven frequencies 700–1400 Hz. Local horn bounds x/y ±116.673 mm, z −3 to 139.874 mm. Saved translation (0,328.674157,13) mm; world horn bounds x ±116.673, y 212.001–445.347, z 10–152.874. Required clearance 3 mm, AABB lower bound 10 mm, exact triangle-to-box 10.440 mm. Support `unmodeled_cantilever`; the whole horn lies in front of the cabinet. Vertical axis separation 230.674 mm; it is not the y coordinate 328.674. The solve snapshot and compiled mesh agree with the manifest, and a live GET `/api/hw/mesh/...?...part=horn` returned exactly these world bounds and 5950 triangles; box 4616 triangles. Thus no evidence of translation sign/unit error for this case. Do not move the rendered mesh independently of the saved physical result.

`system_runs/stage_plans_2026-11-30/build_packets.py` explicitly reused P2b November offsets dy=328.674157, dz=13, and P3 dz=40. `tests/system/test_stage_plan.py::test_plan_reproduces_the_recorded_november_pose_on_the_d_cabinet` asserts P2b PASS and `unmodeled_cantilever`; this is valid historical reproduction, not a good new optimization contract. Preserve that test and add a promotion/optimization test that refuses unsupported layouts. Existing `tests/system/test_assembly_pose.py` tests legality of explicitly requested cantilever placement; do not delete its legacy research semantics. `docs/handoffs/HORN_WOOFER_REMAINING_2026-12-02.md` already notes 3D is a rendering, not a mount; five probes sit 9.33° below the horn axis and geometric offset ~−0.368 ms in prior analysis; sparse fields and synthetic driver remain inadequate for declaring alignment. `docs/evidence/horn_woofer_correction_2026-12-01/LANE_C_GEOMETRY_AUDIT.md` and scientific-correction handoff describe identities, demo source and confounded A/B cases.

New CPU-only experiment, actual stored meshes, existing `assembly_pose.resolve_pose`, five thread caps, no mesh generation or solve, 3 mm required clearance, exact box/frame proxy. Historical case with same cabinet/frame and fixed woofer y=98:

| dz mm | dy minus woofer y mm | exact clearance mm | resolver support | mouth z mm |
|---:|---:|---:|---|---:|
| +13 saved | 230.674 | 10.440 | unmodeled cantilever | 152.874 |
| +3 | 230.674 | 3.000 | seated label | 142.874 |
| 0 | 230.674 | 3.000 | seated label | 139.874 |
| −50 | 240.423 | 3.000 | seated label | 89.874 |
| −100 | 263.219 | 3.585 | seated label | 39.874 |

The seated label merely means some mesh points are over the cabinet top; it does not certify real support or an optimal acoustic arrangement. The table proves nontrivial tradeoff between depth and vertical spacing, not which is best. In particular, a zero throat offset still pushes the mouth far forward; it is NOT equivalent to acoustic alignment. Include supported driver body, attachment and radiation clearance before selecting a pose.

#### 9.1.2 Root causes, including the NEW campaign builder

| Code anchor inspected | Failure mode / correction needed |
|---|---|
| `hornlab_search/system/woofer_seed.py` DEFAULT_DZ_OFFSETS_MM=(0,25,50), `run_seed_screen` default `envelope_above`, CLI default same, `gui/data_hw_new.py::screen_argv` omits policy/full-domain/dz control | Positive-only depth range; GUI defaults to entire horn above box. Cannot explore rearward acoustic alignment, and excludes useful overhang poses. GUI and CLI must share one resolved explicit policy. |
| `woofer_seed.py::run_seed_screen` `numeric_axes['mounting_distance_mm']=float(dy_min)` | Optimizes absolute horn y in cabinet coordinate frame instead of `abs(y_h−y_w)` or physical/phase relationship. Does not include residual delay. Fix under versioned screen identity, not a silent reinterpretation. |
| `_bl_panel_fit_for_screen(point)` calls `bl_panel_fit_separation(point)` with default demo moving diameter | Audit exact source diameter, real frame, mount center and excursion/port fit for each driver; default demo circle not equivalent to physical frame. Optimize woofer height jointly or use frame-aware bounded feasible maximum with additional radiation checks. |
| `placement_legality`, `min_legal_dy_mm`, `_support`, `resolve_pose` | Broad phase AABB conservatism can reject a valid overhang; vertex-derived bound may miss triangle crossing, uses no cabinet rear bound, may be overconservative. Exact triangle check is required and currently raises rather than refining a legal frontier. `_support` only checks some points above top with z≤0 (no rear bound/attachment). Screen can call AABB overlap PASS pending exact check and labels any accepted pose seated; distinguish candidate/proven clearance/actual mount. Keep explicit research cantilevers but exclude from ordinary product eligibility unless support modeled. |
| `assembly_pose.py`, `stage_plan.py`, `reference.py`, `boundarylab/assemble.py`, `gui/data_hw_stage.py`, `gui/data_hw.py::hw_mesh`, `gui/static/hw3d.js` | Existing single-pose serialization is useful, but old routes allow manual legacy translations. Preserve read-only historical replay. New optimization output must carry one selected pose ID, actual mesh/driver/cabinet digests, clearance, policy, acoustic reference, source and buildability evidence through every consumer. No silent fallback. |
| `tools/system/two_way_library.py::build` and `merge`; `docs/evidence/home_next_2026-12-09/installed.py` | SECOND placement authority: uses fixed 20 mm vertical rim clearance and `dz=−max(z)`, mouth flush with baffle, fixed woofer y; merge checks individual closed meshes/tag roles but not full mechanical placement optimization. EPW8 A/B/X cases inherit this independently of assembly_pose. This is a controlled fixed-pose research baseline, not optimized placement. |
| `home_next.../readout.py::crossover` | Each channel independently complex-normalized on axis each frequency; hides the very phase/delay difference to optimize, omits port. Keep labeled ideal diagnostic, never use for residual physical delay or system promotion. |
| `system/crossover_study.py::_phase_alignment_seed`, `_refine_delay` | Nearest single-frequency wrapped phase seed (divides by requested fc, not stored f), not broadband physical delay estimate. Local fine scan diagnostic, not automatically admissible selection. Check sign/phase conventions, actual f, range and phase ambiguity; reuse real complex combination and corrected metrics. |

LIVE six new A/B/X case records all `built`, no `fields.npz`, checked `system_runs/home_next_2026-12-09_epw8/cases`. Their fixed geometry: A 10/12 vertical spacing 307.86/346.86 mm, dz −269.61; B 321.27/360.27, dz −270.27; X 327.71/366.71, dz −212.00. The staged cases are not worthless: keep as flush controls. The actual existing full-domain meshes give these additional *geometric-only* feasible points when resolved with same 420×620×420 box, 12-inch frame y=140, clearance 3 mm:

| Design | dz −100 mm spacing / mouth z | dz −50 mm spacing / mouth z | dz 0 mm spacing / mouth z |
|---|---|---|---|
| A d22f9a6d46cd | 220.05 / 169.61 | 202.21 / 219.61 | 194.00 / 269.61 |
| B 292200a5570a | 228.30 / 170.27 | 203.12 / 220.27 | 194.00 / 270.27 |
| X 5e4e2c19caca | 231.17 / 112.00 | 206.99 / 162.00 | 193.99 / 212.00 |

Clearances from resolver respectively A 3.8/3.757/3.0, B 3.651/3.044/3.0, X 3.082/3.0/3.0 mm; all seated proxy labels. These low-height points may place the large mouth in front of the woofer, introduce scattering, or need significant support. They are not recommendations until driver body, bracket, horn material and installed acoustics checked. Compare 20mm fixed gap to 3mm exploration carefully: solver near-gap convergence can force a larger gap; don't trade mechanical or numerical validity for a proxy win. At 900 Hz point-source vertical-only null estimate for A12 346.86 mm is ~33.3°; 194 mm ~79°; at dz offsets here depth matters, so these are only geometric warnings, not predictions of actual nulls. Do not dispatch the six staged cases as optimized designs without owner decision. Recheck queue and lock before any action. At inspection `home_next` staged YAML existed, no observed controller log; reseed and extension log state retained, no dispatch/edit from this review. Existing queued/active jobs must remain untouched. Owner may retain flush-control jobs, replace them in a new explicitly approved queue, or stage a new bounded comparison later.

#### 9.1.3 Proposed objective and search contract (review before implementation)

**A. Physical geometry.** Choose variables horn rigid pose (dx default 0, dy, signed dz), woofer y within real frame/cabinet/port/brace constraints; tilt or lateral displacement only if separate approved design intent. Signed depth bounds derived from actual mesh, driver depth, bracket attachment, envelope, clearance and allowable projection. Include rearward, nominal, and bounded forward positions; never confuse local throat origin with mouth or phase center. For each dz and woofer y, derive a conservative starting dy and find minimum feasible height with exact continuous triangle/solid clearance and support checks. Consider higher heights as needed for acoustics/manufacturing. Use coarse-to-fine deterministic feasible frontier (no BEM per geometric trial), preserve infeasible ledger and bracket boundary refinement; test that coarse grid does not exclude viable depth intervals. Exact check on actual horn, cabinet including chamfers/roundovers, compression-driver body/adaptor, woofer frame/excursion/grille, hardware/bracket and port; if unknown, explicit `geometry_proxy`/`support_unverified`, not product-qualified. Need access, mounting attachment, material thickness, support and stability, not merely collision. Prevent horn mouth or support blocking cone/port or usable horn aperture; evaluate acoustic scattering and actual near-clearance numerical convergence. Mechanical envelope for complete speaker is separate from standalone horn Size5.

Measure `s_y=abs(y_h−y_w)` using explicitly defined geometric axis references, `s_x`, signed `dz`, mouth plane relative to baffle, Euclidean geometric distance if useful, full bounds, gap witness and support. `s_y/λ(fc)` is a useful proxy but not acoustic phase center. With geometry-only data depth is a searched variable and phase burden UNKNOWN; never assign zero delay because baffle/mouth/throat aligns. Rank only proxy-compatible cohorts, retain diversity and uncertainty; full installed optimization requires complex phase data.

**B. Delay and phase.** At common physical observation point/grid use complex unfiltered per-channel responses with consistent source/voltage calibration and global time origin. If physical driver transfer not available, retain clearly synthetic scenario and uncertainty, not real-driver claim. Let `B_i(f,Ω)` be installed basis including propagation, `T_i(f)` source transfer per agreed unit, `F_i(f)` predeclared baseline *realizable* filters excluding additional relative alignment delay. Woofer voltage basis already includes port contribution if coupled; standalone separate port requires physically justified transfer. Avoid double propagation phase, double impedance or independent phase normalization. For convention `exp(+jωt)`, a delay multiplies by `exp(−jωτ)` (audit actual solver sign). `Q_i=B_i T_i F_i`. For polarity `p=±1`, relative horn delay τ, residual phase `wrap(arg(Q_h conj(Q_w)) + arg(p) −2πfτ)`. Fit across supported crossover overlap with fixed, documented weights (log f, listening-window/axis, nonzero branch overlap, no severe-null masking). Compare delay-free raw phase residual, robust required delay estimate, residual after fit, phase slope/delay spread, actual coherent summed polar, group delay excess if supported; an offset phase is not necessarily pure delay. A single wrapped sample cannot determine delay uniquely. Search physically reasonable signed τ interval at resolution justified by phase error; report endpoints/ambiguity and actual supported sample f. Implement causal relative delay via delaying earlier channel, record common latency separately. Fit zero-added-delay and small-delay budgets independently and test both polarities, real filter shapes/protection and gain/EQ bounds. Use fixed filter bank/driver scenarios across pose comparisons to avoid hiding geometry with arbitrary allpass/EQ, then optionally optimize realizable DSP per finalist. Report required relative delay magnitude, achievable acoustic residual, headroom/EQ and sensitivity to listening distance/height and source variation. Do not claim phase alignment means linear-phase system. A 0.1 ms mismatch corresponds to ~34.3 mm in air and 32.4° at 900 Hz; proposed pilot scale only, not a universal tolerance. A geometry with lower raw phase mismatch but bad post-alignment response is not automatically superior.

**C. Selection.** First hard geometry/data/driver safety admission, then independent acoustic crossover quality requirements (unmasked response, listening-window/directivity, lobe/null severity, branch slopes, output/headroom as supported). Compare feasible poses on vector `(s_y, abs(τ_required), uncorrected phase error, corrected acoustic losses, correction burden, projection/support tradeoffs)`; retain nondominated alternatives and an explicit owner policy for preferred point. At equal acoustic support and quality (within predeclared fidelity margins), a feasible pose dominated in vertical spacing AND required relative delay must not win. Improvement in either alone must matter when other attributes tie. Prefer no/low DSP when acoustically equivalent; do not hard-code dz=0 or minimize |dz|, do not select an infeasible compact pose, do not let a scalar loss silently trade bad crossover performance for low delay. For CMA/BO/QD outer exploration, apply separate feasibility-aware penalties if necessary and preserve raw vector; selection gates independently enforce rule. If no phase support, report proxy and refusal of verified low-DSP ranking, not fallback to geometry-only final winner. Calibrate thresholds on matched same-case mesh/refinement and source scenarios. Opus to compare epsilon constraints and Pareto vs normalized scalar; no unapproved fixed weights. The requirement is fundamental system policy, not an arbitrary additional V12 horn weight. Future system-aware horn searches can sample installed pose for shortlisted designs, use validated surrogates and publish separate score identities; no broad BEM grid until value shown.

**D. Validation experiment (not permission to launch).** Start CPU replay and exact mesh pose frontiers, two existing horns A/B and X only if separately compatible. Legacy dedea434 and new flush cases immutable controls. Compare same horn, woofer, cabinet, mesh policy, observation, excitation and filter policy, changing only pose; separately evaluate optimized whole variants and 10/12 tradeoffs. Predeclare center frequencies 800/900/1000/1100 and dense overlap samples, signed H/V including ±5/10/15/20/25/30, horn-axis and intended seated listener common origin, multiple distances. Near-gap convergence and port response, mesh refinement on same pose, phase reference and source calibration. First compare modest overhang, flush, rearward and best geometry proxy; never treat different pose/driver as controlled A/B. Budget GPU separately, after existing campaigns. Reuse pinned solver, no invented data. Compare fixed zero-delay, bounded low-DSP and full realistic DSP, record raw/corrected performance and actual delay. Aim less separation/delay without materially worse independent quality. If impossible, expose tradeoff to owner, not fabricated optimum. Physical validation: measured per-way complex response at same point with timing/voltage reference, actual mounted horn and woofer, impedance, polar/seat variation, source/headroom and mount checks.

#### 9.1.4 Non-removable regression requirement (owner request)

A release-blocking invariant suite must test the **real production candidate generation, evaluation and final selection**, not just helper mathematics or chart appearance. Maintain an independently calculated oracle, deterministic synthetic fixtures and actual saved-mesh regressions. Existing historical reproduction tests continue to pass. The accompanying `hornfab_placement_regression_oracle.py` is a portable proposed independent contract checker; its `--self-test` proves oracle behavior only. It cannot be marked as production coverage until an adapter runs the real pipeline, produces actual evaluated candidates and selection, and the required CI tests assert the outcomes. The final production test should import the real optimizer, not a mock ranker, and fail if the policy/phase path is absent. No skip/xfail for missing implementation in the release gate. Existing frozen contracts stay untouched; propose new versioned policy through owner review. Protect intent through three layers: owner rule in `AGENTS.md`/knowledge policy, actual runtime admission/versioned policy identity, mandatory offline CI and git gate. Deliberate future policy change requires owner signoff and new version/fixtures, not a quiet deletion of weights or tests.

| ID | Required regression (new production tests) | Independent expected result |
|---|---|---|
| P01 | Coordinate-origin translation metamorphic test, two different woofer heights with same horn y | Same relative spacing if both move together; different spacing if woofer alone moves; absolute dy cannot substitute. |
| P02 | Equal acoustics, legal pairs: 200 vs 300 mm vertical spacing, identical delay | Closer candidate dominates. |
| P03 | Equal acoustics, equal spacing, 0.05 vs 0.30 ms required relative delay; signed depths varied | Less delay dominates, regardless of smaller |dz| or flushness. |
| P04 | Both improved vs tradeoff: 200mm/0.30ms vs 300mm/0.05ms | Neither dominates; retain both on Pareto frontier, no hidden default. A candidate worse in both cannot be promoted. |
| P05 | Negative depth fixture optimum, forward alternative, explicit signed depth sweep | Candidate generator must visit feasible rearward value; real selector must choose known nondominated optimum; no positive-only grid. |
| P06 | Collision and clearance exact boundary: 2.9 vs 3.0 mm required; AABB overlap but triangle solids disjoint; triangle crossing missed by vertex-only | Colliding/insufficient excluded; valid overlap permitted; exact solid evidence required, no screen-PASS substitution. |
| P07 | Cantilever with no modeled support, seated-label proxy, actual support fixture and cone/port obstruction | Product gate refuses unsupported mount/obstruction; historical case remains reproducible. Missing mechanical data not a verified pass. |
| P08 | Synthetic complex channels known pure delay ±0.2ms over dense band, both polarities, common phase factor, known zero delay and non-delay dispersive case | Correct signed relative delay magnitude within independently predeclared numerical resolution; common phase cancels; dispersive residual not zero; no double propagation or independent normalization. |
| P09 | No phase, sparse band, masked null, zero branch magnitude, unknown calibration | Explicit unsupported/refused; no zero-delay credit or product winner. Zero delay only when supported. |
| P10 | Acoustically worse/unsafe candidate with less spacing and zero delay | Hard gates/declared acoustic tolerance prevail. No geometry-only optimization claiming finished-system quality. |
| P11 | Pose/digests through seed screen → optimizer → stage packet → solver snapshot → GUI mesh; manual route and `two_way_library` route | Identical pose transform and source refs; no second translation, no legacy offset fallback, stale artifact IDs rejected. Old fixed-pose cases explicitly labeled. |
| P12 | Real stored dedea434 and A/B/X meshes, deterministic CPU geometry replay | Historic bounds and support reproduced; known legal rearward cases not excluded by false AABB or default policy; preserve old IDs. No claim of acoustic superiority. Actual geometry fixtures if available; portable synthetic meshes committed for mandatory offline CI. |
| P13 | Mutation test: intentionally ignore spacing, ignore delay, force dz>=0, remove support/clearance gate, treat missing delay as zero, normalize each channel phase independently, choose GUI-only transform | Each mutant must fail at least one end-to-end test; report mutation matrix. A suite passing these mutants is inadequate. |
| P14 | Version/cache and cohort identity, geometry-only and synthetic vs real driver | New placement policy changes identity; no historical scores rewritten; no comparison of unsupported metrics; separate standalone horn V11/V12 results unchanged. |

Suggested test ownership: extend `tests/system/test_assembly_pose.py`, `test_woofer_seed.py`, `test_stage_plan.py`, `test_crossover_study.py`, `test_crossover_metrics.py`, `test_gui_hw_new.py`, `test_gui_hw_stage.py`; add proposed `tests/system/test_geometry_first_placement_contract.py` for end-to-end production route and independent oracle. Audit any native/GPU markers; synthetic fixture test is regular offline CPU, no real solver or external data. Use existing `.github/workflows/ci.yml`, `tools/agent/test_runner.py`, `tools/agent/git_gate.py` and actual hook routing; explicitly verify the required test node IDs run in CI and focused checks (not merely collected or silently skipped). Pin case count and report passed/failed/skip statuses; targeted suite + full offline comparison. Prefer a runtime admission check before launch so bypassed GUI or manual script cannot label unoptimized fixed pose as optimized. The owner rule must not be a soft score term that can be set to zero or disabled by default. Use gate on product-mode routes; retain research-only manual override with explicit policy/status and no product ranking. No changes to `01_CONTRACTS.md` without owner decision.

**Regression oracle artifact:** `hornfab_placement_regression_oracle.py` is a portable, stdlib-only starter. It checks independently computed dominance and refusal against an adapter's emitted real selected IDs and Pareto frontier, plus signed-depth coverage and measured spacing/delay fixture values. It contains a self-test demonstrating each core mutant is rejected; it does not run HornFab or assert the full P01–P14 suite. Opus must wire the real code, choose names consistent with repo contracts, add phase/geometry/provenance integration tests and demonstrate red-before/green-after in actual CI. Do not copy its synthetic cases into production records. If adapter is absent, no production test has run. This separation avoids a circular regression where the same buggy metric calculates the expected result.

#### 9.1.5 Focused research register and applicability

New public search pass plus internal sources above. The research establishes mechanisms and workflow, not a universal acceptable delay or spacing. Use the existing source catalog for full text before implementing published equations. Sources verified at HTML/abstract level unless stated; no new PDF analysis or physical measurements performed.

| Source | Use / caveat |
|---|---|
| [Linkwitz, Crossovers](https://www.linkwitzlab.com/crossovers.htm) | Driver characteristics, layout, acoustic filters and polar radiation jointly matter; no electrical LR4 guarantee. |
| [Rane, Linkwitz-Riley Crossovers: A Primer](https://www.ranecommercial.com/legacy/note160.html) | Noncoincident driver alignment and lobing; LR alignment not linear phase. Ideal examples not finite horn geometry. |
| [Purifi, Time/Phase Alignment, Acoustic Center, Lobing etc.](https://purifi-audio.com/blog/tech-notes-1/time-phase-alignment-acoustic-center-lobing-etc-14) | Physical latency equalization does not imply linear phase. Effective acoustic center/delay depends on response/reference. |
| [Feistel et al., AES 2007, Simulating Directivity Behavior with Crossover Filters](https://aes2.org/publications/elibrary-page/?id=14312) | Complex individual response and filters, gain/delay/IIR synthesis; preserve actual phase. |
| [Optimizing Directivity of Multiway Loudspeaker Systems, 2010](https://link.springer.com/article/10.1155/2010/928439) | Joint optimization of overlap-band response, radiation pattern and DI; off-axis deviations remain. |
| [AES Numerical Optimization of Crossover Filters, 1986](https://aes.org/publications/elibrary-page/?id=5282) | Measured pressure, power, impedance and power-handling constraints. |
| [AES Design of Loudspeaker Crossover Networks Using Genetic Algorithm, 2017](https://aes.org/publications/elibrary-page/?id=19306) | Optimization example includes response, DI and excursion constraints. Not proof of particular HornFab objective. |
| [VituixCAD 3 help](https://kimmosaunisto.net/Software/VituixCAD/VituixCAD_help_30.html) | Practical benchmark: actual complex response/locations, directivity and filters. Warns that fixed acoustic-center delay is not direction-independent for unlike radiators. |
| [Dong, Doc, Félix 2024 finite enclosure directivity](https://doi.org/10.1121/10.0025389) | Finite mounting changes beamwidth; axisymmetric enclosure study not a direct proof for overhang. |
| [Gu, You, Shen 2026 rectangular horns in finite enclosures](https://aes.org/publications/elibrary/elibrary-page/?id=23139) | Installed geometry optimization precedent; abstract-level verification. |
| [2023 finite enclosure impedance matching](https://doi.org/10.1016/j.apacoust.2023.109619) | Cabinet can influence horn loading as well as directivity. |
| [Gu et al. 2025 rectangular horn multimodal shape optimization](https://pubmed.ncbi.nlm.nih.gov/40928147/) | Multiple acoustic objective terms and shape tradeoffs; not a mount optimizer. |
| [Klippel radiation area](https://www.klippel.de/know-how/measurements/sound-radiation-and-propagation/area-of-radiation.html) | Sd-equivalent cone is low-frequency proxy; actual cone/breakup and mount need separate evidence. |
| [JBL M2](https://jblpro.com/en-US/products/m2.html) | Integrated waveguide/woofer/active crossover precedent; not evidence that any horn with 800 Hz crossover is safe. Prior register. |
| [Makarski RWTH thesis](https://publications.rwth-aachen.de/record/61507) | Horn/source characterization and two-port context; prior internal source register, verify actual model assumptions. |

### 9.2 Dedicated subagent assignment (WP7a, geometry-first system placement and regression)

Owner priority P0 architecture correction. Assign one geometry/system specialist; coordinate with measurement and DSP owners, not a parallel competing architecture. Read the exact evidence above and `AGENTS.md`, `docs/handoffs/HORN_WOOFER_{SCIENTIFIC_CORRECTION_2026-12-01,REMAINING_2026-12-02,SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01}.md` (expand literal paths), `docs/evidence/horn_woofer_correction_2026-12-01/LANE_C_GEOMETRY_AUDIT.md`, `docs/knowledge/claims/KH-038_crossover_raw_vs_masked_and_same_case_null.md`, `docs/evidence/woofer_matched_directivity_2026-12-02/08_SENIOR_ADJUDICATION.md`, prior overhang evidence and actual current source. Design one canonical signed pose/frontier and low-DSP alignment contract, verify all entrypoints and test seams; propose exact ownership, CPU baseline and case registry, controlled GPU plan, mechanical support/obstruction and phase evidence, and mandatory regression matrix including mutation failures. Do not simply change the screenshot or enforce flush mounting, throat coincidence or a fixed positive shift. Deliver proposed numerical method and reasons, file anchors and identity/migration, tests red-before/green-after plan, test gate coverage and owner approvals. Preserve fixed historical and Astra staged cases as baseline. No runtime changes or campaign dispatch from this assignment. Once implementation separately approved, first add failing production regression fixtures, then implementation, then verify candidate generator and ranker under mutation; parent owns integration and release checks. If no supported optimal case exists, refuse promotion and return alternatives.

## 10. Phased architecture and research work packages for the Opus review

These are planning assignments, not permission to execute. The parent should divide research among at most the existing concurrency limit (3 concurrent writers; use read-only specialists freely within resource limits). User wants Opus to *think and design*, not mechanically implement the old prompt. Reuse existing agent skills and documents, then request targeted investigation only where necessary.

| WP | Output for architecture plan | Dependency / execution gate |
|---|---|---|
| WP0 recovery | Frozen current inventory, campaign decision/receipt design, conflict map, exact live-state command checklist, owner-rule precedence | Read-only now; later dispatch requires current authorization |
| WP1 measurement | Typed contracts and canonical module ownership, mathematical definitions including support, geometry/radiation/source reference, synthetic fixtures and comparison oracle | No shared runtime edits during active dependent jobs |
| WP2 evidence/history | Immutable corpus, canonical profile identity, replay/storage migration and atomic publication, unsupported ledger, old J parity | Fixtures first; pilot/backfill and publication separately authorized |
| WP3 V12 experiments | Baseline + alternatives, normalized scales and failure ordering proof, grouped replay, ablation/sensitivity, Pareto and uncertainty | WP1/2; choose after observed results, not prior weights |
| WP4 Explorer / DI | One measurement API, independent native J/acoustic J, mean/wobble and eligibility; exact support/evidence chips, comparisons by cohort, score history and raw contribution drilldown | WP1/2 identities stable; don't turn into another GUI rearchitecture |
| WP5 geometry/BO | Canonical provider admission, source/versioned family mechanism experiments and neutral controls, watchdog/sigma and fidelity plan | WP0, existing family laws and active imports protected; later GPU approval |
| WP6 controlled search | Replicated comparable V11/V12/alternative experiment, matched cost, convergence and holdout success criteria | WP1–5 evidence and production integration gate |
| WP7a geometry-first placement and regression | Canonical feasible pose search, delay-aware Pareto/selection, production route invariant tests, mutation checks and CI gate (§9.1–9.2) | Read-only architecture now; owner-approved implementation after active jobs; required before claiming optimized assembly |
| WP7 installed/product | Real-driver phase/fields, cabinet/DSP optimization, prototype measurement and listening validation | Separate system objective/constraints, verify full-band finalists |

Suggested research roles: acoustic/math reviewer (WP1/3, literature and synthetic counterexamples), architecture/data reviewer (WP2/4, storage/cache/config/dispatch/replay), optimization/geometry/system reviewer (WP0/5/6/7, campaigns and physical applicability). Parent synthesizes, reviews disagreements, records evidence and owns all git/queue decisions. No concurrent writes by multiple agents to a shared file. Preserve `.opencode` and test-infrastructure work. Actual future testing uses `.venv\Scripts\python.exe` or sanctioned BO interpreter for BO-specific checks, five thread caps OMP_NUM_THREADS, OPENBLAS_NUM_THREADS, MKL_NUM_THREADS, NUMEXPR_NUM_THREADS, VECLIB_MAXIMUM_THREADS all 1, offline/native/GPU categories per AGENTS. No new dependency, weakened assertion, forced push, main merge or edits to frozen contract. If blocked twice record in `NOTES_FOR_SENIOR.md` and stop that lane. Parent integration updates INDEX/CODE_MAP/CONTINUITY/ISSUES/ACTIVE_STATE together when authorized. No new file paths are mandatory unless verified or intentionally proposed as architecture candidates.

## 11. Required questions for Opus (adversarial review)

1. What exactly is the minimal new shared measurement contract, and which existing primitives are correct, legacy-only or unsupported? Cite exact code and fixtures. Can new metrics be added without importing Explorer/GUI into solver paths?
2. Should Home selection be lexicographic worst-plane then symmetric RMS, epsilon-constrained, or use a composite? How can a scalar CMA loss guide exploration without violating user priorities? Prove the finite-valid ordering or propose a separate typed outcome contract. Compare old vs new ranks across real matched cases.
3. Which A1–A7 terms are independently informative, which overlap, and which depend on evidence we don't have? Are A2/A3 masks sensible in spherical coordinates? What is a defensible shape objective insensitive to angular sampling and topological discontinuity? Provide concrete counterexamples.
4. How will you resolve 880/1568 vs 900/1600, endpoint interpolation, duplicate frequencies, actual quadrature and censoring without silently rewriting old metrics? Define exact thresholds, versions, tests and source normalization.
5. Can historical responses support each metric term? What is the smallest pilot that answers this without wide backfill? Define frozen manifest, missing-data and lineage/holdout policy, identity and ledger invariants.
6. How should V12 calibration, independent ranking criteria, uncertainty margins and screen/dense pairs be designed? Where are we optimizing proxy rather than real acoustic quality? What outcomes would disprove V12-A or favor a simpler approach?
7. Which current campaign jobs can safely be recovered, which should remain held and why? Are A/B bounds, BO provider, neutral controls, watchdog behavior, source models and high-frequency gates scientifically justified? Give a proposed cap and actual acceptance gates, no launch.
8. Which mechanisms and family extensions should we investigate first? Distinguish research hypotheses from documented physical family law. Provide a minimal parameter/geometry identity design, matching controls and source-specific study plan. Avoid gratuitous new typologies.
9. How should we transition from ideal-source standalone horn to installed real-driver, crossover and full-system quality? Identify what current BEM cannot predict, what we can compute CPU-only, and what must be physically measured. How do constraints and headroom interact with room/seat preferences?
9a. How will the real optimizer enforce the owner geometry-first spacing/depth/low-DSP requirement even if a future developer changes weights, GUI, builder or optimizer? Resolve §9.1–9.2, give actual production regression entrypoints and mutation evidence; no scalar-only workaround.
10. What is the minimal migration/rollback plan spanning GUI, score history, records, BO/CMA/QD, cache provenance and tests? What can be implemented independently, and which changes must wait for quiescence or owner decision? Provide file ownership and dependency matrix.

## 12. Deliverables requested from Opus, not from an implementation worker

Produce a senior architecture plan with:

- Mandatory WP7a plan: a single collision-safe, support-aware pose search over signed depth and relative vertical spacing, calibrated broadband delay/phase evaluation, and a release-blocking regression suite wired to real production generation/selection and all staging routes. Include mutation tests and explicit owner approval for any change to the invariant. Review §9.1–9.2 before any system recommendation.

- Executive decision record and alternatives, non-goals and owner-controlled choices; explicitly resolve each ledger risk or mark it OPEN with a test/owner.
- Fresh repo state and source map: exact file/function/contract anchors, existing tools and skill routing; distinguish code from future names. Verify provenance and concurrent work. Read project source index rather than bulk-loading unrelated dossiers.
- Full mathematical and data contracts for selected metrics, score identities, missing/censored policy, qualification/order/constraint behavior, numerical tolerances, sampling support, covariance/fidelity handling, cache/replay, and immutable history.
- Experiment matrix, expected failure modes, test oracle table, pilot/holdout/uncertainty plan, predeclared independent success criteria and budget. Quantify resource costs only from evidence; document trade-offs. Propose alternative outcome if no candidates qualify.
- Campaign recovery plan and later geometry/system research plan with exact current blockers, neutral controls, verification order, controller handoff and stop criteria. Keep dispatch separate from architecture approval.
- Work-package DAG, owned file lists, interface boundaries, milestones, test matrix, commit/integration/rollback steps, and release gates. Explicitly label which tasks are read-only, CPU fixtures, archive pilot, GPU or physical measurements.
- Source register with applicability, contrary evidence, access level, primary citation, repository anchor and confidence. Reuse prior catalog; verify any material numerical assertion not already grounded. Do not turn literature into invented acoustic thresholds.
- A clear final recommendation and a list of questions requiring owner decision, not requests for clarification that prevent useful work. Do not claim new solves or implemented code unless actually performed under later authorization.

**Stop conditions for this assignment:** no dispatch, edits to live runtime, changes to shared config/brief, new dependencies, score rewrites, backfill, publication or commit/push. Deliver the deeper plan; owner approves implementation waves separately. Preserve all old evidence and explicitly mark unsupported measurements. Do not turn this review into an arbitrary eight-hour task or another research-only endless cycle: stop once architecture decisions, alternatives, blockers, verification and concrete tickets are sufficiently specified.

### Required repository entrypoints

`AGENTS.md`; `docs/START_HERE.md`; `docs/ACTIVE_STATE.md`; newest `docs/CONTINUITY.md`, `docs/ISSUES.md`; frozen `docs/plan/01_CONTRACTS.md`; `docs/knowledge/README.md`, `FAMILY_LAWS.md`, `SCORING_REFERENCE.md`, `SIZE_POLICY.md`, relevant family cards; `docs/evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md`; `docs/evidence/home_goal_2026-12-08/README.md`; `docs/evidence/math_audit_2026-12-08/README.md`; `docs/research/cd_metrics_2026-11-20/V11_CD_MATRIX.md`; `docs/research/ONAXIS_WEIGHTING_2026-11-14.md`; `docs/research/LOADING_OBJECTIVES_RECONCILED_2026-11.md`; `docs/research/TIME_DOMAIN_RINGING.md`; `docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md`; `docs/evidence/woofer_matched_directivity_2026-12-02/08_SENIOR_ADJUDICATION.md`; `docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`; campaign files in Appendix B. Verify these paths in current checkout before using them. Use `hornlab-research-routing`, `hornlab-acoustic-integrity`, `hornlab-brief-scoring`, `hornlab-archive-selection`, `hornlab-system-integration`, `hornlab-night-queue`, `hornlab-test-targeting` as appropriate.

### Copy-ready assignment (read and reason first)

> You are the senior Opus architect for HornFab. Read this integrated dossier, including both source appendices, and the targeted repository authority files. Reconcile source and runtime evidence; challenge the V12-A candidate, the Home ranking policy, the proposed geometry mechanisms and the Astra continuation. Treat the owner clarification and regression mandate in §9.1–9.2 as binding design intent. Assign a dedicated system-placement subagent and require production-route mutation and CI gates in the implementation plan. Compare architecture alternatives and use existing specialists for missing evidence, not redundant research. Produce a comprehensive, phased implementation/architecture plan with mathematical definitions, exact interfaces, data provenance, file-level work packages, testing, migration, acceptance gates, budgets, and owner decisions. Treat the current document as a research input, not a final specification. Preserve active V11 campaigns and historical artifacts. Do not implement, queue, commit, change runtime configuration or publish anything on the authority of this assignment. If new research supports a different approach, state why and what data would validate it. Do not merely summarize these handoffs.

---

# Appendix A. Source: V12 acoustic objective proposal

**Source preservation:** supplied `Pasted text(9).txt`, substantive text retained; copied UI/favicon fragments removed where recognized, Markdown escapes cleaned, headings nested. The numbers and candidate formulas are as supplied. The source's implementation instructions are historical and superseded by §12 for this architecture-review assignment.

## **HornFab | Acoustic objective V12 research and design proposal**

**Recommendation: develop a new, experimentally calibrated objective, provisionally called **`V12 Home Acoustic Quality`**, rather than continuing to add weights and terms to V11.**

The fundamental change should be to optimize the qualities that make a horn a better acoustic radiator, while independently establishing whether it satisfies the physical requirements and whether it will work well in an actual loudspeaker.

There is a substantial difference between optimizing for constant beamwidth, optimizing for constant directivity, and optimizing for excellent sound reproduction. Our current objective partially addresses all three, but does not distinguish them adequately.

This report is divided into two parts:

- **Part I:** A sound system designer's and hi-fi enthusiast's explanation of what we should be optimizing, why it matters, and what is missing.
- **Part II:** A technical scoring proposal, mathematical specifications, initial weights and implementation requirements for an orchestrator and engineering agents.

The proposed weights are engineering starting points, not purported psychoacoustic constants. They should be validated before becoming production defaults.

## **Part I. Designing a genuinely better-sounding horn**

### **1. What makes a great horn?**

A successful horn for your intended home system should achieve seven principal qualities.

**Natural tonal balance**

Music sounds balanced, without prominent resonances, honk or persistent coloration.

**Consistent listening area**

Moving around the room does not dramatically change the tonal character.

**Predictable room interaction**

Reflected sound retains a spectral balance compatible with the direct sound.

**Controlled radiation**

The horn covers the intended area without unexpected narrowing, lobing or acoustic hot spots.

**Efficient acoustic coupling**

The compression driver transfers useful acoustic energy into the room without unnecessary demands on excursion and power.

**Clean transient behavior**

The horn introduces minimal problematic resonances and delayed acoustic energy.

**Clean dynamics**

The actual driver and horn maintain their response when reproducing demanding musical peaks.

V11 measures several aspects of the first five qualities. It does considerably less to establish transient behavior, and its linear ideal-source simulation cannot independently establish clean dynamics at real operating levels.

The latter two categories should not be assigned invented scores merely because we want to optimize them.

### **2. Why constant beamwidth is not enough**

Consider two hypothetical horns. Both measure exactly 80° horizontal coverage across their entire operating range.

Conceptual directivity maps. Both horns have the same nominal coverage boundaries, but Horn B contains cancellations, irregular energy distribution and sidelobes.

A beamwidth-only optimizer might consider these horns equivalent. A listener would not necessarily experience them that way.

The 2019 Princeton study makes a similar distinction between invariance of the radiation pattern itself and invariance of aggregate directivity. Its five proposed measurements produce different rankings and are appropriate for different applications. 

**The target should therefore be a stable, well-shaped three-dimensional radiation pattern, not merely two stable beamwidth curves.**

For your home system, an approximately 80° × 50° beam remains a reasonable design specification. It is not, however, an established universal preference optimum. Research into subjective preferences for wide versus narrow loudspeaker directivity remains mixed. 

### **3. Research findings: what the current score is really optimizing**

I ran a new, read-only statistical analysis directly on HAL using seven recent searches governed by the same resolved Home V11 brief.

This is considerably more useful than looking at the weight coefficients in isolation.

Unique designs analyzed

## **400**

Seven recent optimization runs

Designs fitting product envelope

## **246**

61.5% of the sample

Objective reconstruction error

## **7.1 × 10⁻¹⁵**

Stored weighted terms match recorded J

Resolved brief identities

## **1**

Like-for-like comparison

This confirms the arithmetic integrity of the stored scores, though it does not independently validate every underlying acoustic measurement.

#### **3.1 Effective weighting of the current optimizer**

The following represents median weighted contributions among the 20 highest-ranked, dimensionally compliant horns.

Constancy

0.879

CD off-axis

0.582

On-axis flatness

0.354

CD DI std

0.328

Flatness CV

0.306

CD listening window

0.123

CD NACC

0.074

Polar ripple

0.031

Coverage profile

0.003

Loading

0.000

Measured median contributions, not nominal weights or measures of subjective importance.

The optimizer is primarily concerned with beamwidth stability, followed by off-axis spectral behavior. Loading and coverage become comparatively inexpensive once it finds a reasonably compliant design.

This is not inherently wrong. The problem is that multiple metrics are also rewarding or punishing similar underlying behavior.

#### **3.2 Significant redundancy confirmed in the archive**

Pearson correlation between weighted terms · 246 size-compliant designs

Constancy / Coverage

+0.988

Flatness / Flatness CV

+0.928

Polar ripple / NACC

+0.923

Polar ripple / Listening window

+0.921

Listening window / NACC

+0.901

Constancy / Off-axis

+0.854

Coverage / Flatness CV

-0.838

Constancy / Flatness CV

-0.792

Move together

Move in opposite directions

Three important findings:

**Constancy and coverage are almost perfectly correlated.** Some geometric defects are effectively being charged twice.

**Flatness CV is mostly another measurement of on-axis flatness.** The mathematical overlap identified in the first audit is now supported by actual archive data.

**There is a substantial trade-off between axial flatness and beamwidth control.** Improving one often worsens the other in this particular population. That is precisely the sort of acoustic compromise that deserves explicit Pareto analysis rather than hidden weighting.

These correlations are specific to the recent search population. The related geometries and common optimization histories mean they should not be treated as independent universal acoustic relationships.

#### **3.3 Which terms actually change the winners?**

I also recalculated the rankings after removing each individual term.

How many of the original top 20 remain after removing one term?

Constancy

14/20

Throat loading

16/20

CD off-axis

17/20

CD DI std

17/20

On-axis flatness

18/20

Flatness CV

19/20

Coverage profile

19/20

CD NACC

19/20

CD listening window

20/20

Polar ripple

20/20

Orange indicates replaced candidates. Removing a term without changing this shortlist does not prove that the term is useless elsewhere in the search.

Loading is particularly interesting. Its median contribution among the leading candidates is zero, yet removing it changes four of the top 20. This suggests it serves as a meaningful safeguard against inadequate designs rather than an important continuous discriminator between well-loaded horns.

This is a strong argument for treating loading partly as a qualification requirement.

### **4. What additional measurements should we introduce?**

These are the measurements I would prioritize beyond the current V11 weighted terms, ranked by their expected usefulness for the intended system.

| Measurement                                | Importance           | Current availability                             |
| ------------------------------------------ | -------------------- | ------------------------------------------------ |
| Connected main-beam integrity              | Very high            | Existing report-only code                        |
| Full-coverage spatial spectral error       | Very high            | Computable from stored balloons                  |
| Early-reflection spectral consistency      | Very high            | Partial data; needs proper directional support   |
| Horn-to-woofer crossover integration       | Very high            | Existing research implementation                 |
| Acoustic impedance and reflection behavior | High                 | Existing proxy implementation                    |
| Multi-level directivity contour stability  | High                 | Requires additional metric work                  |
| Driver-coupled EQ/headroom requirements    | High                 | Experimental driver model                        |
| High-frequency source robustness           | High                 | Existing research program                        |
| Time-domain resonances and ringing         | Medium-high          | Dense complex solves required                    |
| Harmonic/intermodulation distortion        | High at elevated SPL | Physical measurement or nonlinear model required |
| Manufacturing tolerance sensitivity        | Medium               | Requires controlled perturbation study           |

#### **4.1 Multi-level directivity control**

The horn should maintain consistent patterns not only at −6 dB, but also at −3, −9 and −12 dB.

Idealized normalized directivity map with stable contours at multiple attenuation levels.

A horn can maintain its nominal −6 dB coverage while its −3 dB inner region shrinks or its −12 dB outer radiation expands.

This changes both direct sound and room reflections.

Princeton's M1 contour-analysis metric directly addresses this broader interpretation of directivity. It was deferred in HornFab V11, but I would reinstate it as a research diagnostic. 

#### **4.2 Main-beam integrity and sidelobes**

The previous audit identified a weakness in the legacy beamwidth algorithm. Further repository inspection revealed that **we already have a more appropriate implementation.**

The following modules exist:

- `metrics/acoustic_v2.py`
- `metrics/pattern_quality.py`

They can identify the main beam connected to the forward axis, disconnected radiation islands, off-axis peaks, censored beamwidths and other defects.

V12 should reuse these rather than rewriting the mathematics or continuing to optimize exclusively against the old outermost-crossing measurement.

For a listening application, a contiguous, smoothly tapered radiation pattern is more useful than a nominal 80° beam containing holes.

#### **4.3 Reflected-sound spectral consistency**

This is one of the most important missing aspects of the current scoring system.

In a real listening room, the listener receives direct sound together with multiple reflected paths.

Olive's loudspeaker preference research, covering 70 loudspeakers evaluated across 19 listening tests, found that prediction improves when direct and early-reflected sound characteristics are included rather than relying on sound power alone. 

This suggests that a good home horn should be evaluated for:

- Smooth direct sound.
- Smooth average listening-window response.
- Smooth spectra toward the sidewalls, floor and ceiling.
- Reasonably smooth sound-power and directivity curves.

The objective is not to make sound power perfectly flat. It is to prevent undesirable spectral irregularities and abrupt changes in the relationship between direct and reflected sound.

HornFab already has a partial implementation in `metrics/spinorama.py`. It correctly acknowledges that the existing forward H/V cuts alone cannot produce a complete early-reflections or sound-power characterization.

The V12 design should preserve that distinction rather than claiming standards-compliant spinorama measurements from insufficient inputs.

#### **4.4 Acoustic reflections and impedance**

The current loading metric mainly asks whether there is enough real acoustic resistance near and above crossover.

But a horn can load well and still have undesirable internal reflections.

Outgoing acoustic energy

Reflected acoustic energy

Horn optimization research by Udawalpola and Berggren explicitly uses reflection behavior to assess transmission efficiency. More recent multimodal optimization studies similarly optimize efficiency alongside directivity and geometry smoothness. 

Your existing `metrics/reflection.py` and November 27 retrospective research already calculate a plane-wave reference mismatch from complex normalized throat impedance.

However, the repo correctly warns that this is **not yet a verified physical reflectance measurement**. The current curved source cap is not automatically equivalent to a planar acoustic port.

My recommendation is to expand the loading diagnostics immediately, but defer making the reflection coefficient a major production objective until the port reference and modal assumptions are validated.

#### **4.5 Time-domain behavior and transient quality**

This is relevant to the enthusiast's concern about horns sounding resonant, harsh, colored or having an identifiable horn character.

Potential measurements include energy decay, excess group delay, resonance duration, impulse response, and cumulative spectral decay.

Research by Toole and Olive confirms that resonance audibility depends on several factors, including its frequency, magnitude and bandwidth. Research by Liski and colleagues also demonstrates that group-delay audibility is context-dependent. 

That means neither a waterfall nor group delay should be blindly reduced to a universal sound-quality score.

Your internal `TIME_DOMAIN_RINGING.md` reaches an important conclusion: the complex frequency-domain data can contain useful information about reflections and higher-order modes, but the typical optimization frequency grid is far too sparse to support reliable impulse-response reconstruction.

**Recommendation:** use time-domain behavior as a second-stage finalist assessment, supported by properly sampled complex responses. Do not generate convincing-looking waterfalls by interpolating sparse optimization data.

#### **4.6 Dynamics, distortion and efficiency**

These are essential properties of a high-output horn system.

The ideal-source linear BEM simulation cannot directly predict:

- Harmonic and intermodulation distortion.
- Voice-coil heating and thermal compression.
- Diaphragm excursion limits.
- Compression-chamber nonlinearities.
- Maximum clean SPL.
- Resonances of the physical horn walls.

Klippel's IEC-based measurements and the AES75 maximum-linear-output standard provide substantially more appropriate frameworks for these properties. 

I would retain a separate driver and system verification process for these measurements. High efficiency is valuable, but it is not proof of low distortion, and neither should be claimed solely from normalized throat impedance.

## **Part II. Technical specification for V12**

### **5. Proposed architecture**

I recommend maintaining three separate evaluation layers, each with a defined purpose and its own evidence requirements.

Tier A · Geometry optimization

### **J12 acoustic**

Beamwidth stability, spatial spectral consistency, beam integrity, axial response and loading.

Fast enough to evaluate hundreds of horn geometries.

Tier B · Verified horn quality

### **Dense acoustic verification**

Higher-resolution radiation patterns, reflection analysis, time-domain behavior and source-mode sensitivity.

Applied to a shortlist of promising horns.

Tier C · Product verification

### **Complete loudspeaker performance**

Driver coupling, woofer integration, crossover, installed radiation, EQ, distortion and dynamic capability.

Determines which system is worth manufacturing.

The key principle is **do not penalize a geometry for an acoustic property that the available simulation cannot reliably measure.**

Equally, do not reward a geometry by substituting zero for an unavailable measurement.

### **6. V11 versus proposed V12**

| Current metric         | Recommended action                                       | Rationale                                            |
| ---------------------- | -------------------------------------------------------- | ---------------------------------------------------- |
| Constancy              | Replace definition                                       | Remove mean-angle clamp and sampling bias            |
| Coverage profile       | Move primarily to constraints                            | Separate target compliance from quality              |
| CD off-axis            | Expand and retain                                        | Strong practical relevance                           |
| CD listening window    | Retain M2 as diagnostic; introduce simpler spatial error | More interpretable EQ-invariant spectral consistency |
| On-axis flatness       | Merge with CV                                            | Eliminate redundant spectral scoring                 |
| Flatness CV            | Remove independent term                                  | Preserve intentional lower-band emphasis             |
| Polar ripple           | Replace primary role                                     | Explicit main-beam integrity is more meaningful      |
| CD DI std              | Retain with reduced influence                            | Useful aggregate control measurement                 |
| CD NACC                | Report only initially                                    | High redundancy in current population                |
| DI slope               | Report only                                              | Already represented substantially by DI variance     |
| DI roughness           | Report only                                              | Useful for diagnostic interpretation                 |
| Throat loading         | Revise                                                   | Emphasize usable and sustained loading               |
| Size penalty           | Separate from acoustic quality                           | Keep optimization guidance and physical admission    |
| Contour stability      | Add diagnostic                                           | Evaluate multiple attenuation levels                 |
| Disconnected lobes     | Add scored component                                     | Prevent misleading beamwidth improvements            |
| Reflection consistency | Develop for verified shortlist                           | Important for home listening                         |
| Ringing and distortion | Separate verification stages                             | Require better evidence                              |

### **7. Recommended initial weighting**

The following is my proposed **V12-A experimental baseline**, intended for the Home 80° × 50° DSP system.

Allocation of normalized acoustic objective coefficients

30%

15%

10%

15%

15%

10%

5%

Main-beam constancy

**30%**

Listening-area spectral consistency

**15%**

Coverage-edge spectral consistency

**10%**

Three-dimensional beam integrity

**15%**

Axial spectral quality

**15%**

Acoustic loading

**10%**

DI stability

**5%**

Size, mean-angle eligibility, data validity and manufacturing requirements are handled separately.

These percentages represent relative coefficients after normalization. They do not guarantee that each metric will contribute the stated percentage of the resulting score.

The optimizer's actual priorities will also depend on the tolerances, measured distributions, correlations and gradients of the individual terms.

### **8. Mathematical scoring specification**

#### **8.1 Common measurement conventions**

Every V12 term should use a common set of principles:

| Property                | Proposed policy                                |
| ----------------------- | ---------------------------------------------- |
| Frequency integration   | Trapezoidal integration in log₂ frequency      |
| Angular integration     | Appropriate angle or solid-angle quadrature    |
| Beamwidth               | Connected main-lobe first crossings            |
| Sound-power averaging   | Linear power, not dB averaging                 |
| Missing data            | Explicit unsupported status                    |
| Censored measurements   | Preserve bounds, never invent a measured width |
| Frequency interpolation | Supported boundary interpolation only          |
| Comparability           | Matched driver, source, mounting and fidelity  |
| Optimization direction  | Lower score is better                          |

For a frequency-dependent error \(e(f)\), the default RMS operator becomes:

\[ R(e)=\sqrt{ \frac{\int e(f)^2\,d\log_2 f} {\int d\log_2 f} } \]

This prevents arbitrarily dense sampling within one frequency region from giving that region additional influence.

#### **8.2 V12 acoustic loss**

\[ \begin{aligned} J\_{12,A}={}&3.0C\_{\mathrm{BW}}\\ &+1.5C\_{\mathrm{seat}}\\ &+1.0C\_{\mathrm{edge}}\\ &+1.5C\_{\mathrm{shape}}\\ &+1.5C\_{\mathrm{spectral}}\\ &+1.0C\_{\mathrm{load}}\\ &+0.5C\_{\mathrm{DI}} \end{aligned} \]

Each component is dimensionless and normalized against an explicit engineering reference scale.

The initial coefficients sum to 10 so that a design scoring one normalized unit on every component has an acoustic J of 10. This is a convenient numerical convention, not a claim of equivalence with historical V11 scores.

#### **Metric A1. Beamwidth constancy**

**Coefficient: 3.0**

Use boresight-connected −6 dB beamwidths, and compute the logarithmically weighted mean and RMS deviation independently for each plane.

- Horizontal: 900–8,000 Hz.
- Vertical: 1,600–8,000 Hz.
- No clamping the fitted mean into the coverage corridor.

Define:

\[ C\_{\mathrm{BW}}= 0.5\frac{\max(\sigma_H,\sigma_V)}{3^\circ} + 0.5\frac{\sqrt{(\sigma_H^2+\sigma_V^2)/2}}{3^\circ} \]

The worst-plane component ensures that the optimizer cannot completely sacrifice one plane to improve the other.

The combined RMS preserves an incentive to improve both.

**Initial reference scale: 3° RMS.** This is based on the performance observed in the current archive, not an experimentally established audibility threshold.

#### **Metric A2. Listening-area spectral consistency**

**Coefficient: 1.5**

Let:

\[ D(f,\Omega)=L(f,\Omega)-L(f,0) \]

For each listening direction, remove its mean attenuation across the frequency band:

\[ E(f,\Omega)=D(f,\Omega)- \langle D(f,\Omega)\rangle_f \]

The resulting error measures how the spectral shape changes with listening position, independent of overall sensitivity.

Evaluate over the elliptical ±30° H and ±10° V window, initially from 1,600–8,000 Hz.

\[ C\_{\mathrm{seat}}= \frac{\sqrt{\langle E^2\rangle\_{f,\Omega}}}{1\ \mathrm{dB}} \]

**Initial reference scale: 1 dB RMS.**

Unlike an ordinary flatness measurement, this term rewards characteristics that cannot simply be repaired using a common EQ filter.

Retain the original Princeton M2 calculation alongside this proposed metric, then compare their ranking behavior. Do not silently replace M2's established definition.

#### **Metric A3. Coverage-edge spectral consistency**

**Coefficient: 1.0**

Extend normalized off-axis error to the outer listening area and declared coverage edges.

Initial regions:

- H: 30–40° on either side, 900–8,000 Hz.
- V: 10–25° above and below, 1,600–8,000 Hz.

The central listening-window angles should not dominate this component.

Compute a frequency RMS for each direction, then combine the mean directional error with its upper-tail error:

\[ C\_{\mathrm{edge}}= \frac{0.5\,\operatorname{mean}(r\_\Omega) +0.5\,Q\_{90}(r\_\Omega)} {1\ \mathrm{dB}} \]

Here \(r\_\Omega\) is the spectral RMS at a direction, and \(Q\_{90}\) is its 90th percentile.

For the initial implementation, use separate H and V angular interval weights and give the two planes equal influence. Require sufficient actual directional samples.

The current worst-angle maximum should remain visible as a diagnostic. A single poorly sampled angle should not unnecessarily dominate the entire search, but a genuine severe null must still trigger a defect flag.

#### **Metric A4. Three-dimensional beam integrity**

**Coefficient: 1.5**

This is the most important genuinely new scoring category.

Use the existing connected-lobe and balloon analysis modules to define three subcomponents:

| Subcomponent                                        | Initial reference scale | Internal weight |
| --------------------------------------------------- | ----------------------- | --------------- |
| Off-axis excess above +0.5 dB relative to boresight | 1 dB RMS excess         | 30%             |
| Detached above-threshold lobe power fraction        | 1% of radiated power    | 35%             |
| Interior coverage depression below −6 dB            | 1 dB RMS deficit        | 35%             |

For the initial full-balloon version, assess 1,600–8,000 Hz.

Interior depressions are evaluated within the inner 80% of the nominal elliptical coverage region, approximately ±32° H and ±20° V at the principal axes.

Detached-lobe power is calculated over the components disconnected from the main beam on the sphere, using the specified −6 dB threshold and solid-angle weights.

Apply the hinge operator before taking the weighted RMS so that the intended smooth natural taper is not treated as a defect.

This specification is deliberately simple enough for synthetic test cases. The 1% island-power scale and other proposed limits require calibration against real archive examples.

Also report detached components at −9 and −12 dB to expose defects that the primary −6 dB threshold misses.

#### **Metric A5. Axial spectral quality**

**Coefficient: 1.5**

Merge the two existing flatness terms.

Fit a single logarithmic frequency trend to on-axis SPL from 900–8,000 Hz. Calculate residual errors over the whole band, with additional emphasis on the lower operating range.

\[ C\_{\mathrm{spectral}}= 0.45\frac{R\_{\mathrm{all}}}{1.5\ \mathrm{dB}} + 0.35\frac{R\_{\mathrm{low}}}{1.5\ \mathrm{dB}} + 0.20\frac{P\_{95}}{3\ \mathrm{dB}} \]

Where:

- \(R\_{\mathrm{all}}\): residual RMS, 900–8,000 Hz.
- \(R\_{\mathrm{low}}\): residual RMS, 900–3,000 Hz.
- \(P\_{95}\): 95th percentile absolute residual across the whole band, using frequency weights.

This preserves the intentional extra attention to the lower-midrange without pretending the constant-velocity scaling produces an independent detrended measurement.

The fitted slope and peak positive and negative deviations should be recorded separately.

For a more advanced V12-B implementation, test a realizable DSP filter fit against listening-window magnitude response. That can assess actual correction burden rather than assuming that every smooth trend is equally correctable.

#### **Metric A6. Acoustic loading**

**Coefficient: 1.0**

Retain a low-frequency loading guard and introduce a sustained-loading definition.

Initial requirements:

- Target crossover: 900 Hz.
- Initial normalized resistance threshold: 0.5.
- Evaluate the existing supported loading band, 900–5,600 Hz.
- Preserve the desired loading-onset relationship to crossover as a diagnostic.

A proposed continuous loading penalty is:

\[ C\_{\mathrm{load}}= 0.6\frac{R(\max(0,0.5-R_z))}{0.15} + 0.4\frac{\max(0,0.5-R\_{z,\min})}{0.15} \]

Where \(R_z=\operatorname{Re}(z)\).

In addition, report sustained resistance onset at 0.2 and 0.5, minimum resistance near crossover, normalized reactance, impedance variability and the existing reflection proxy.

Why remove the first-crossing term from the primary loss?

The recent FAV-010 run demonstrated that the first-crossing penalty can worsen while usable above-crossover loading improves. A sustained-loading criterion is less vulnerable to isolated early crossings.

The new version must compare both loading policies before deployment. It should not assume early low-frequency loading has no value for crossover design.

#### **Metric A7. Directivity-index stability**

**Coefficient: 0.5**

Retain the existing log-frequency-weighted full-sphere DI variance.

\[ C\_{\mathrm{DI}}= \frac{\sigma\_{\mathrm{DI}}}{1\ \mathrm{dB}} \]

Initially assess 1,600–8,000 Hz.

Maintain on-axis-referenced DI, listening-window-referenced sound-power DI, DI slope, DI roughness and NACC as separate diagnostics.

The full-sphere DI implementation is physically defensible, but a smooth DI does not uniquely determine a smooth radiation pattern. 

### **9. Product feasibility and optimizer guidance**

A strictly compliant design must satisfy the declared physical envelope and mean-angle corridor.

For this brief:

| Constraint        | Requirement                                       |
| ----------------- | ------------------------------------------------- |
| Width             | ≤500 mm                                           |
| Height            | ≤390 mm                                           |
| Depth             | ≤300 mm                                           |
| Mean H            | 75–85°                                            |
| Mean V            | 45–55°                                            |
| Acoustic evidence | Supported for all required terms                  |
| Geometry          | Valid topology, source coupling and solver status |

I would preserve the existing Size5 penalty for exploratory searches because it permits the optimizer to discover useful directions in geometry space.

The experimental scalar guiding CMA-ES could initially be:

\[ J\_{12,\mathrm{search}}= J\_{12,A}+P\_{\mathrm{size}}+P\_{\mathrm{angle}} \]

With:

\[ P\_{\mathrm{size}}= \left(\frac{\max(0,u-1)}{0.05}\right)^2 \]

And:

\[ P\_{\mathrm{angle}}= 2\left[ \left(\frac{m_H}{5^\circ}\right)^2+ \left(\frac{m_V}{5^\circ}\right)^2 \right] \]

Where \(m_H\) and \(m_V\) are distances of each mean angle outside its allowable interval.

Report the number and severity of individual excursions outside the corridor separately.

A production-ranking system must not promote an oversized horn or an out-of-corridor horn simply because its combined search loss is attractive.

#### **Why not make every requirement a hard optimizer constraint?**

A very strict binary penalty can make the search landscape uninformative. The optimizer may receive thousands of nearly identical rejection scores instead of information about how to improve a design.

Feasibility-aware evolutionary optimization addresses this by distinguishing objective quality from constraint violation. Research by Deb and subsequent multi-objective work supports this general strategy. 

Therefore:

- Use smooth constraint penalties to guide exploration.
- Preserve meaningful feasibility records.
- Rank final product candidates only after qualification.
- Retain separate Pareto frontiers for viable trade-offs.

### **10. What the optimizer will do differently**

CMA-ES primarily learns from the relative ranking of candidate geometries. It does not understand horn acoustics.

A better objective changes which geometric mutations survive selection and influence the subsequent search distribution.

| V11 tendency                                                       | Expected V12 behavior                                                             |
| ------------------------------------------------------------------ | --------------------------------------------------------------------------------- |
| Smaller horn wins despite acoustic degradation                     | Smaller horn can guide search progress, but acoustic degradation remains explicit |
| Correct-width horn with disconnected radiation                     | Beam-integrity penalty exposes the defect                                         |
| Lower-band irregularity charged through two related flatness terms | One declared spectral category with controlled band emphasis                      |
| Incorrect mean angle charged through coverage and constancy        | Separate constraint violation and actual stability                                |
| Perfectly steady DI rewarded despite inconsistent radiation shape  | Greater emphasis on spatial response                                              |
| Loading rewarded through first resistance crossing                 | Greater emphasis on useful supported loading                                      |
| Good principal-plane cuts hide diagonal defects                    | Full-balloon integrity participates in selection                                  |

These are expected behaviors, not yet measured outcomes of a new V12 optimization run.

#### **10.1 Use multiple objectives rather than trusting one set of weights**

Weighted sums are computationally convenient, but they can fail to discover useful solutions on nonconvex Pareto frontiers. 

doi.org

I recommend three experimental scoring profiles using the same underlying measurements.

> Integration note: copied chart contains only six visible values per profile; the DI coefficient is omitted by the paste. See R08. Do not register these incomplete variants without confirmation.

**Steady-first CD**

45

12

8

15

10

7

**Balanced home hi-fi**

30

15

10

15

15

10

**Tonal and spatial fidelity**

20

20

15

15

20

7

Constancy

Listening area

Coverage edge

Beam integrity

Axial spectral

Loading

DI stability

Rather than declaring one universally optimal profile, use these to test how different priorities drive different horn geometries.

Your intended steady-first Home design should also retain an explicit worst-plane RMS ranking independent of these composite objectives.

### **11. Additional archive experiment: separating quality from compliance**

During a second read of the recent searches, the running optimizer had added one additional unique design.

I recalculated mean-angle and beamwidth stability measurements using logarithmic frequency weighting, with the existing stored beamwidth arrays.

All designs

## **401**

Physical fit

## **246**

Fit + mean angles

## **118**

Less than one-third of the recent candidate population meets both dimensional and mean-angle requirements.

The current V11 winner remains the strongest design under the simple revised stability ranking, but the next four candidates change substantially.

| Revised rank | Design         | Mean H | Mean V | Worst-plane RMS | V11 J |
| ------------ | -------------- | ------ | ------ | --------------- | ----- |
| 1            | `d22f9a6d46cd` | 77.7°  | 51.0°  | 2.30°           | 2.236 |
| 2            | `6a8afac9bef6` | 81.4°  | 54.4°  | 2.44°           | 2.759 |
| 3            | `5c6f935e8083` | 77.4°  | 54.6°  | 2.46°           | 2.609 |
| 4            | `f91153080689` | 81.5°  | 54.2°  | 2.54°           | 3.090 |
| 5            | `c6b7b7ce2abe` | 78.6°  | 49.6°  | 2.63°           | 2.853 |

This is encouraging evidence that V11 has been finding genuinely promising geometries. The existing scorer is not fundamentally broken.

However, it also shows why the desired ranking policy matters.

**Caveat:** This experiment used stored legacy beamwidth arrays, not newly reconstructed connected-main-lobe measurements. It is a provisional ranking experiment, not a verified V12 leaderboard.

### **12. Separate finished-system score**

A horn that is excellent in isolation may not produce an excellent two-way loudspeaker.

For final system selection, I would eventually introduce an independently versioned `System Quality` objective.

| Category                                            | Proposed weight |
| --------------------------------------------------- | --------------- |
| Listening-window tonal balance after realizable DSP | 25%             |
| Early-reflection and in-room spectral smoothness    | 20%             |
| Crossover integration and vertical lobing           | 20%             |
| Spatial spectral consistency                        | 15%             |
| Headroom, compression and nonlinear distortion      | 15%             |
| Excess resonance and time-domain behavior           | 5%              |

These are starting research priorities for the finished loudspeaker, not weights to apply to current horn-only data.

Your existing December 2 woofer-matching research specifically concluded that the incremental predictive value of angular slope matching remains indeterminate. Consequently, I would not promote slope matching directly into the horn optimization objective yet.

There is much stronger justification for evaluating the phase-aligned, complex horn and woofer responses through their actual crossover filters. 

## **Part III. Orchestrator and AI implementation handoff**

### **13. Existing code to reuse**

A substantial amount of the necessary implementation already exists in the repository.

| Existing module              | V12 use                                                 |
| ---------------------------- | ------------------------------------------------------- |
| `metrics/acoustic_v2.py`     | Connected beamwidths, sphere weights, loading onset     |
| `metrics/pattern_quality.py` | Main-beam integrity, off-axis excess, radiation islands |
| `metrics/cd.py`              | CD diagnostics and log-frequency weighting              |
| `metrics/spectral.py`        | Fixed-angle spectral residuals                          |
| `metrics/spinorama.py`       | Supported listening-window and sound-power calculations |
| `metrics/loading.py`         | Impedance and accepted-power diagnostics                |
| `metrics/reflection.py`      | Explicitly labeled reflection proxy                     |
| `system/angular_match.py`    | Woofer overlap and angular mismatch research            |
| `system/score.py`            | Explicit Pareto and feasibility reporting               |
| `objective/replay.py`        | Versioned objective replay                              |
| `objective/size_penalty.py`  | Existing Size5 policy                                   |

**Do not create a second competing implementation of these measurement primitives.** Where a definition changes, create an explicitly versioned adapter and retain legacy behavior.

### **14. Proposed implementation work packages**

| WP  | Scope                                                        | GPU requirement             |
| --- | ------------------------------------------------------------ | --------------------------- |
| WP0 | Freeze source, brief, scoring contract and evidence manifest | None                        |
| WP1 | Implement and test V12 measurement primitives/adapters       | None                        |
| WP2 | Replay matched archive sample and compare objectives         | None                        |
| WP3 | Calibrate normalization scales, weights and constraints      | None                        |
| WP4 | Add versioned Explorer comparison views                      | None                        |
| WP5 | Verify screen-to-dense ranking stability                     | Limited                     |
| WP6 | Controlled comparison of V11 and V12 searches                | Yes                         |
| WP7 | Complete system-level verification                           | Yes / physical measurements |

#### **WP1: Required synthetic acceptance tests**

The implementation agent should create tests for the following acoustic scenarios before attempting an archive replay.

| Test scenario                                 | Required outcome                                             |
| --------------------------------------------- | ------------------------------------------------------------ |
| Perfect constant 46° versus 50° V beam        | Equal constancy cost                                         |
| Constant 56° V beam                           | Zero wobble but fails mean-angle eligibility                 |
| Oscillating 45–55° beam                       | Positive wobble cost                                         |
| Stable beam with disconnected sidelobe        | Main beam width remains correct; integrity penalty increases |
| Frequency-dependent gain common to all angles | Spatial consistency unchanged                                |
| Angle-dependent spectral notch                | Spatial consistency worsens                                  |
| Smooth spectral tilt                          | Low detrended roughness                                      |
| Deep localized axial resonance                | Increased spectral penalty                                   |
| Duplicated frequency samples                  | No artificial increase in frequency influence                |
| Missing required angle                        | Unsupported status                                           |
| Censored beamwidth                            | Bound/status retained                                        |
| Insufficient balloon resolution               | No unsupported integrity claim                               |
| Invalid solver response                       | Cannot outrank a valid design                                |
| Changed envelope                              | Size recalculated from measured dimensions                   |
| Replay of historical V11                      | Original score unchanged                                     |

The invalid-response case is particularly important. The existing objective uses finite failure penalties and explicit validity ordering. V12 must preserve that contract or define a new tested ordering.

A valid but acoustically poor candidate must not accidentally receive a score worse than the designated failure sentinel.

#### **WP2: Archive replay design**

Use a stratified sample of approximately 500–1,000 unique geometries covering:

- Successful historical families.
- Current Home leaders.
- Designs rejected by size or target coverage.
- Random nonleaders.
- Deliberately problematic radiation patterns.
- Matched screen/verify pairs.
- Multiple driver classes, evaluated in separate compatible cohorts.

Freeze training and holdout groups by run or family, not randomly by individual evaluation. Near-identical optimizer descendants must not leak across both groups.

For every result, record raw physical measurements, normalized terms, weighted contributions, support status, feasibility and provenance.

#### **WP3: Weight calibration**

The implementation agent should evaluate not just the average contribution of each term, but how its changes influence selection.

A practical diagnostic is:

\[ I_i=w_i\, \operatorname{IQR}(C_i) \]

Where \(I_i\) describes the contribution spread of term \(i\) over a matched population.

This is a measure of numerical influence, not psychoacoustic importance.

Combine it with:

- Spearman and Pearson term correlations.
- Leave-one-term-out shortlist changes.
- Ranking sensitivity to weight perturbations.
- Per-family ranking reversals.
- Performance on known pathological patterns.
- Feasibility and convergence rates.
- Screen-to-verify uncertainty.

Use physical reference scales wherever meaningful. Robust archive statistics can help calibrate them, but do not continuously normalize using each live optimizer population. Doing so makes the objective move during the search.

#### **WP4: Explorer presentation**

I would revise the GUI to show three independent headline results.

Example · acoustic score

## **2.24**

Horn radiation quality

Example · beam stability

## **2.30°**

Worst-plane RMS

**Product envelope satisfied**

Separate from acoustic quality

**Screen-level evidence**

Dense verification required for final selection

Illustrative interface using rounded existing research values, not an actual computed V12 score.

Each metric should expose:

| Field                   | Example                                |
| ----------------------- | -------------------------------------- |
| Raw measurement         | 2.30° RMS                              |
| Physical meaning        | Beamwidth stability                    |
| Normalization reference | 3° RMS                                 |
| Weight                  | 3.0                                    |
| Weighted contribution   | Explicit calculated value              |
| Frequency band          | 900–8,000 Hz                           |
| Evidence grade          | Screen / verified / measured           |
| Support flags           | Complete, censored, missing or refused |

Do not show a universal 0–100 sound-quality rating unless a meaningful validated calibration exists.

#### **WP5–6: Optimizer acceptance**

Before changing the production default, compare V11 and V12 using identical initial geometry, search bounds, solver fidelity, evaluation budget and replicated random seeds.

The success criterion should not be that V12 achieves a lower V12 score. That would merely prove that the optimizer can optimize its new objective.

The acceptance criterion should be improved independent acoustic measurements:

| Independent outcome                 | Desired result            |
| ----------------------------------- | ------------------------- |
| Mean-angle compliance               | Maintained or improved    |
| Worst-plane RMS                     | Lower                     |
| Spatial spectral errors             | Lower                     |
| Main-beam discontinuities           | Fewer                     |
| Loading near crossover              | Maintained or improved    |
| Dimensionally compliant discoveries | Maintained or improved    |
| Screen-to-verify ranking agreement  | Improved                  |
| Finished-system behavior            | No established regression |

Use a Pareto comparison when these requirements conflict.

### **15. Copy-ready instructions for the senior orchestrator**

## HornFab V12 Home Acoustic Quality — Orchestrator Assignment

### Mission

Develop and validate an experimental, versioned horn acoustic-quality objective that improves on V11 by separating acoustic performance, physical feasibility, measurement support, and finished-loudspeaker quality.

Do not modify V11, historical scores, active campaigns, or shared production defaults.

### Governing design intent

- Home DSP-based two-way loudspeaker.
- Nominal coverage 80° H × 50° V.
- Acceptable mean coverage H 75–85°, V 45–55°.
- H and V stability count equally.
- H control onset 900 Hz; V control onset 1600 Hz.
- Product box 500 × 390 × 300 mm.
- Preserve separate driver/source/mount/fidelity cohorts.
- Extend beyond 8 kHz only under a separately validated source-fidelity policy.

### Required repository reading

Read AGENTS.md and the current authority files before implementation. Review:

- docs/evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md
- docs/evidence/home_goal_2026-12-08/README.md
- docs/evidence/math_audit_2026-12-08/README.md
- docs/research/cd_metrics_2026-11-20/V11_CD_MATRIX.md
- docs/research/ONAXIS_WEIGHTING_2026-11-14.md
- docs/research/LOADING_OBJECTIVES_RECONCILED_2026-11.md
- docs/research/TIME_DOMAIN_RINGING.md
- docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md
- docs/evidence/woofer_matched_directivity_2026-12-02/08_SENIOR_ADJUDICATION.md

Reconcile these with the current checkout. Later verified source and owner decisions control.

### Experimental objective

Implement a separate V12-A research contract using the formulas and normalization scales in the associated research report.

Initial normalized coefficient allocation:

- Connected main-beam constancy: 30%
- Listening-area spectral consistency: 15%
- Coverage-edge spectral consistency: 10%
- Three-dimensional beam integrity: 15%
- Axial spectral quality: 15%
- Acoustic loading: 10%
- DI stability: 5%

Treat NACC, DI slope, DI roughness, multi-level contours, reflection proxies and additional loading descriptors as diagnostics initially.

Size and mean-angle compliance must be recorded independently from acoustic J. Preserve exploratory soft constraints and separate product-promotion gates.

### Agent lanes

**Lane A — Measurement mathematics:** Reuse existing acoustic_v2, pattern_quality, cd, spectral and sphere-quadrature primitives. Implement missing versioned calculations. Establish synthetic acoustic truth cases before archive access.

**Lane B — Objective and constraints:** Implement validated research-only V12 configuration, explicit normalized terms, weights, feasibility, missing-data policy, worst-valid ordering and reproducible score identity.

**Lane C — Archive evaluation:** Build a stratified immutable corpus, replay supported artifacts, report correlations, ablations, sensitivity, Pareto fronts and ranking reversals. Prevent leakage across related designs.

**Lane D — Evidence and fidelity:** Audit angular and frequency sampling, measurement support, screen/verify uncertainty, source-model assumptions and cross-solver parity.

**Lane E — Explorer:** After contracts stabilize, expose separate acoustic quality, directivity compliance, physical fit and evidence-grade views. Preserve historical score identities.

### Execution controls

Begin with offline fixtures and stored responses only.

No GPU dispatch, production replay publication, active configuration changes, repository integration or modification of running campaigns without explicit authorization.

Preserve dirty files and other agents' work. Do not edit live-imported production modules while searches are running.

### Final deliverables

1. Versioned V12-A specification and source register.
2. Measurement truth table and synthetic tests.
3. Matched archive evaluation with support/refusal ledger.
4. Weight sensitivity and redundancy report.
5. Pareto and feasibility analysis.
6. Proposed production acceptance criteria.
7. Controlled V11 versus V12 experiment design.
8. Unresolved issues, validation status and rollback procedure.

Do not claim subjective sound-quality superiority from a lower composite score. Distinguish simulated acoustic improvements, verified physical measurements and inferred perceptual benefits.

## **Part IV. Research register**

### **16. Principal external research**

The research behind this proposal spans more than 20 distinct relevant publications, standards and technical research documents, alongside the internal repository evidence. The most important sources are below.

| Source                                                                                                                                                                      | Relevance                                                      |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| [Sridhar, Tylka & Choueiri, 2019 — Generalized Metrics for Constant Directivity](https://doi.org/10.17743/jaes.2019.0022)                            | Primary framework for CD measurement                           |
| [Olive, 2004 — Predicting Loudspeaker Preference, Part II](https://aes.org/publications/elibrary/elibrary-page/?id=12847)                           | Relationship between measurements and listening preference     |
| [Toole, 2006 — Loudspeakers and Rooms](https://aes.org/publications/elibrary/elibrary-page/?id=13686)                                               | Direct and reflected sound in domestic environments            |
| [Toole & Olive, 1988 — Modification of Timbre by Resonances](https://aes.org/publications/elibrary-page/?id=5163)                                   | Perceptual importance of spectral irregularities               |
| [Devantier, 2002 — Characterizing the Amplitude Response of Loudspeaker Systems](https://aes.org/publications/elibrary-page/?id=11234)              | Spatial response characterization                              |
| [Evans et al., 2009 — Effects of Loudspeaker Directivity on Perceived Sound Quality](https://aes.org/publications/elibrary/elibrary-page/?id=14941) | Limitations of universal directivity preferences               |
| [Keele, 1975 — What's So Sacred About Exponential Horns?](https://aes.org/publications/elibrary/elibrary-page/?id=2394)                             | Classical CD horn design and physical trade-offs               |
| [Kolbrek, 2020 — Limitations of Single-Surface Horns](https://aes.org/publications/elibrary/elibrary-page/?id=20751)                                | Limits of broadband directivity control                        |
| [Udawalpola & Berggren, 2007 — Horn Optimization for Efficiency and Directivity](https://doi.org/10.1002/nme.2132)                                   | Joint optimization of transmission and radiation               |
| [2021 — Multimodal Horn Shape Optimization](https://pubmed.ncbi.nlm.nih.gov/33765791/)                                                               | Simultaneous efficiency, geometry and directivity optimization |
| [2025 — Rectangular Horn Shape Optimization](https://pubmed.ncbi.nlm.nih.gov/40928147/)                                                              | Optimization of distinct H/V coverage                          |
| [Dong et al., 2024 — Horns Mounted in Finite Enclosures](https://doi.org/10.1121/10.0025389)                                                         | Effects of cabinet integration                                 |
| [Gu et al., 2026 — Rectangular Horn Optimization in Finite Enclosures](https://aes.org/publications/elibrary/elibrary-page/?id=23139)               | Prototype-validated installed-horn modeling                    |
| [Feistel et al., 2007 — Directivity with Crossover Filters](https://aes2.org/publications/elibrary-page/?id=14312)                                  | Complex driver and crossover summation                         |
| [Liski et al., 2018 — Audibility of Loudspeaker Group Delay](https://aes.org/publications/elibrary-page/?id=19404)                                  | Temporal distortion and its perceptual limits                  |
| [ANSI/CTA-2034-B](https://www.cta.tech/standards/ansicta-2034-b/)                                                                                    | Standardized domestic loudspeaker characterization             |
| [AES75-2023](https://aes.org/standards/aes75/)                                                                                                       | Maximum linear sound output                                    |
| [Klippel — Maximum SPL](https://www.klippel.de/know-how/measurements/nonlinear-distortion/maximum-spl.html)                                          | Compression and nonlinear performance                          |
| [Deb, 2000 — Efficient Constraint Handling](https://www.sciencedirect.com/science/article/abs/pii/S0045782599003898)                                 | Feasibility-aware evolutionary optimization                    |
| [Kim & de Weck — Adaptive Weighted-Sum Optimization](https://doi.org/10.1007/S00158-004-0465-1)                                                      | Limitations of fixed weighted-sum objectives                   |
| [Hansen — CMA Evolution Strategy Tutorial](https://arxiv.org/abs/1604.00772)                                                                         | Understanding optimizer behavior and rank-based search         |

### **17. Scope, unresolved issues and limitations**

- I inspected the actual HAL checkout at commit `a0d75877` and performed two new read-only statistical passes over recent stored search records.
- The objective reconstruction verified stored-term arithmetic, not independently recomputed every metric from raw pressure fields.
- The correlation and ablation study used a relatively narrow recent population containing related horn geometries. Wider archive validation remains necessary.
- The proposed V12 coefficients, tolerances and thresholds are explicitly my engineering choices for initial experimentation.
- Some external publications were accessible only through abstracts or technical summaries. The Princeton paper's extracted text was available, but its PDF screenshot retrieval failed.
- No new V12 code, production archive rescore, GPU simulation or physical measurement was performed. No files or running campaigns were modified.

## **Final recommendation**

I would **not discard V11**. It has successfully discovered some genuinely promising designs, and much of its underlying acoustic mathematics is defensible.

The biggest opportunity is to improve the architecture of scoring:

1. Separate geometric compliance from acoustic excellence.
2. Eliminate substantially redundant weighted terms.
3. Introduce explicit three-dimensional beam integrity.
4. Increase attention to spatial spectral consistency.
5. Assess useful loading rather than merely early loading.
6. Evaluate room interaction and crossover behavior at the appropriate system level.
7. Validate the entire process against dense simulations and eventually physical prototypes.

The ultimate goal is not necessarily a horn with mathematically perfect 80° × 50° dispersion. It is a horn that produces natural, consistent, efficient and dynamically clean sound, while satisfying the practical requirements of the loudspeaker you are building.

**V12 should make that distinction explicit in both the optimizer and the user interface.**

---

# Appendix B. Source: Astra continuation and senior handoff

**Source preservation:** previous `HornFab_Astra_Continuation_2026-12-09.md`, substantive text retained; headings nested. Snapshot PIDs, statuses and execution directions are historical; check current state, review scope and owner approval in the integrated sections.

## HornFab | Astra continuation: senior review and execution handoff

2026-12-09, live checkout inspected around 18:52 ET. This is a read-only review, not dispatch authorization. Recheck live state before acting. Owner: one constant H/V angle per plane, equal treatment, 80×50 nominal ±5°, home two-way, 500 mm product width. Alternate 75×55 is a separately labeled experiment. Do not edit active imports, existing artifacts, frozen contracts or active queues. Follow AGENTS.md, knowledge hub, family cards and applicable skills.

### 0. Recovery and scope

Canonical checkout `C:/Users/hunte/Hrns/hornlab-search`, HEAD `a0d75877` on `hornfab-all-2026-11-18`, tracking origin. Separate reseed branch `task/08-home-reseed-2026-12-08` at `5d8831ba`. There are 11 tracked dirty paths plus untracked evidence/configs; no attribution of unrelated `.opencode` changes to Astra. No production source edits were made in this review. User-supplied transcript ends after queue dry-run. Recover `docs/evidence/home_next_2026-12-09/{night.yaml,refine.py,readout.py,installed.py,SNAPSHOT.md,*log}`; `examples/typologies/home_next_2026-12-09/`; and live YAML `runs/nights/home_next_2026-12-09.yaml`. `ACTIVE_STATE.md` still only records the previous extension. No home-next controller/log found at inspection. Reseed controller 39520, extension controller 36288 waiting on reseed; GPU holder 39392 on eighth CMA job. PIDs are historical, not commands. Do not dispatch against these stale PIDs. Read `tools/night_queue/queue.ps1` and `hornlab-night-queue`; verify current process identity, queue file digest, lock and disk. No concurrent GPU jobs. Keep current and waiting campaigns intact. Only upon explicit approval and after P0 gates, use existing detached launcher with wait match for actual extension controller; recheck child runner ownership separately if controller disappears. Save launch receipt and update active state. Never bypass lock or kill a live worker.

### 1. Evidence

Snapshot: A `d22f9a6d46cd` (455×314×273), H 77.67±2.30°, V 50.80±1.58°, V900 101.3°, H8k 72.6°, loaded-band min Re z 0.882. B `292200a5570a` (429×341×273), H 77.89±2.57°, V 53.77±2.42°, V900 94.2°, H8k 67.7°, min Re z 0.746. Both screen-only. FAV-010 finish `f9f50032c50d` snapshot 3.08° worst RMS, still running at inspection. FAV-008 verified `ffe776cb18ff` worst RMS 3.31°. Crowe-X snapshot 80×50 diagnostic `d40424a4ed28` mean 73.97×55.89, RMS 4.39/2.28°, min Re z 0.474; installed X uses DIFFERENT verified parent `5e4e2c19caca`. Do not conflate those rows. The transcript's 8/14 cases eligible under 75×55 is provisional until replay with corrected support. Six of first seven reseed CMA jobs stopped watchdog, not necessarily failures. A 90 valid/0 invalid; B 100 valid/2 invalid. A 2739.953 s, B 3214.203 s. A eligible RMS first-20/half/end 3.08/2.68/2.30, B 3.98/3.67/2.57. These are cumulative best eligible scores, not optimizer J or validated convergence. Original brief H 900–8000, V 1600–8000, band 350–8000, strict constancy weight 1 tol .165, equal H/V. Preserve v11. Archive review `docs/evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md` retains 86 paired of 98, 12 insufficient, separate from earlier replay; 15k historical draft profile rows not current brief. Archive paused.

### 2. P0: correct campaign-only logic before dispatch

- Review `tools/run_campaign_night.py::watchdog_verdict` and actual per-job stdout reason. Top six J rows, >=3 within 3% of bound, minimum 30 valid: bound-pinning can stop independently of `no_gain_valid: 0` and `stall_valid: 0`. Do not globally disable or widen guards. Distinguish product target from physical bounds; only use documented `pin_ignore` for justified hard/prescribed bounds. Record exact pin, feasibility and marginal gains; propose new config revision if soft bound genuinely constrains, not resume under changed bounds. Test existing watchdog cases. Product size remains soft with 1.30 ceiling, final selection separately 500×390×300; height/depth are product policy not fundamental physics.
- `x_neutral.yaml` exists and passed shape preflight but no pair_x_neutral job in the 29-job YAML. It is needed to establish transform identity before attributing pinch/recovery gains to v5gd. Verify its surface, dimensions, meshed and acoustic response against `x_control` at same settings. If proven identical, reuse exact matched result with digest evidence; else add a bounded neutral solve. Do likewise A/B neutral vs original. Pair x_short/long changes both aperture and depth (shape.log); treat as coupled changes or make controlled hold-mouth comparison, not isolated length effect. x_long 517 mm is useful discovery only. `x_exit50` is different source and separate cache/dataset; no claim of actual 2-inch driver without driver definition.
- `readout.py` uses base.measure hardcoded HOME_PLANES, then overrides angle miss for names starting pair_x only. Parameterize by resolved brief and support; ensure X verification and installed parent reporting are correct. `base.measure` accepts f.max >=7500 even for an 8000 endpoint, and checks count only, not interior gaps/crossing integrity; use the archive scoring handoff's support policy or label preliminary, not admission. Explicit log-frequency weights, finite unique sorted bins, exact boundary or supported interpolation, main-lobe crossings and detached lobe flags, no sentinel widths. Require same data-quality rules for both planes. Fix mismatched table row shapes for missing cases, report failure reason and unmeasured values; include installed mesh digest and phase assumptions. `readout.py` reports loading band min/max but not reactive impedance or full HF regressions; add separate supported diagnostics, no new production scorer. Verify actual availability of exact 25 Hz samples rather than interpolate unavailable physics.
- `refine.py` warm gate 100 unique plus >=0.2° gain (heuristic, below uncalibrated screen-verify uncertainty). It calls benchmark TuRBO, not production geometry provider; `bo_probe*.log` show point-grid provider unsupported. `tools/analysis/optimizer_benchmark.py::run_turbo` samples Sobol trust-region points, evaluates acquisition, sends top proposal directly through canonical evaluator, no registered pool geometry filter. This is a research-only bypass of production pool; do not represent as study readiness. Hold BO pending explicit campaign route acceptance and proper provider registration via `hornlab_search/design/generators/family_registry.py`. Require parent round-trip, same resolved source/mesh/frequency/objective/knobs, full mesh parity, valid pool and CPU model/acquisition dry test. Both A/B expanded config history warnings show changed searched knob list; do not concatenate old normalized vectors. Fixed former controls can be reconstructed only from complete physical params with exact replay and version policy; otherwise collect fresh cohort. GP selects by J, report selects by wobble: log both and don't assert optimized same loss. Test cold/warm duplicate handling, refusal and exact budget counts; prove seed and finalists verify identity. No external interpreter dependency changes while running; confirm old bayes-venv path and pins before use, use sanctioned environment.
- Dry-run checks queue schema and resolved size policies; command jobs not necessarily validated end-to-end. Confirm both copies of YAML match, each config/brief/script digest, all env thread caps, 4 GiB minimum disk from adapter plus project resource policy, no duplicate controller, installed.py staged six cases checks. Do not assume shape passes prove full acoustic correctness.

### 3. GPU budget: existing eight-hour proposal and revised decision

Original 29 jobs: 15 pair single screens ×200 s = 3000 s; 6 installed cases ×1100 = 6600 s; A 185/5600 s, B 165/5100 s, finish 105/3900 s =14600 s; BO 3300 s; verify A/B/finish ×500 =1500 s; report 90 s. Total 29090 s = 8 h 4 m 50 s summed caps, not guaranteed runtime. Earlier extension 5 jobs, 54,000 s =15 h, 1350 configured CMA evals. Do not automatically append another 8h on top.

Recommended revision, contingent on owner approval: retain loading pair and six installed comparisons; add/validate neutral control; reserve BO 3300 s as conditional, not unconditional; move some verification earlier to validate A/B before more expensive CMA. A/B initial continuations may be staged with 60–100 valid eval checkpoints; use marginal best eligible RMS/J per GPU hour, bound activity, and paired verified margin to decide continuation. Observed A/B around 30–32 s/valid, ~112–118/hour including observed overhead; verify and dense loading cost differently. Retain total cap close to 8 h by using held BO allocation for verification or continuation only if authorized. No fixed extra budget justified for stalled geometry yet. Do not relaunch prior completed jobs. A/B configs opened width and new knobs; both show history_unusable and sigma sweep unavailable. Re-run geometry-only sigma sweep and actual activity, including end bounds and physically meaningful perturbations. Keep FAV-009 smaller-height candidate, even if horn-only score less attractive. Crowe-X 75×55 remains separate fixed-angle brief; no optimizer dispatch before installed and loading evidence. Evaluate 80×50 and 75×55 on same stored physics where supported; 85×55 is a potential later system-dependent hypothesis only.

### 4. Geometry and loading lanes (future isolated versions, no active code changes)

Read `docs/research/favorites_2026-11-20/THROAT_LOADING_LEVERS.md`, `docs/knowledge/typologies/directional_sculpt_rx.md`, `FAMILY_LAWS.md`, relevant generator skills. FAV-001 V-only k (H k=1, V k=3) measured loading penalty 2.645→1.951, H8k 69→70°, V 57→51°. Larger 2-inch exit penalty 0.696 but H8k 63°, combined 2-inch + V restriction H60°/V43°. Not universal; replicate on exact parent. Full impedance (real and imaginary with declared normalization) and reflection, band min and area/log-frequency average, 800–1100 Hz dense sample and transition below; report LFP separately. Do not reward narrow loading peak; normalised Re z alone is not driver power or efficiency. For a plane-wave characteristic impedance reference, Gamma=(z-1)/(z+1), only applicable to compatible normalized plane-wave conditions; use multimodal formulation for real driver higher modes. Keep H/V wobble, mean, ripple, full-balloon DI, main/secondary lobes and HF response as non-regression checks, with screen/verify paired tolerances. No universal fixed tolerance invented.

RX mechanism: true contraction after initial expansion, recovery, horizontal inward and upper/lower outward relief per owner RX definition. Front-view X and axial waist are distinct; don't label V-inward study as RX. Preserve circular exact driver interface/tangent, C2 blending at feature endpoints, positive passage, shell clearance and no self-intersections; inspect physical area A(z), H/V/diagonal section radii and derivative sign changes, both generated and solved surface. A local radius dip need not be total area contraction. Neutral transform must reproduce parent; parameter activity finite differences at interior and ends, non-dormant knobs, joint validity. Rollover is per-plane termination and not just lip thickness; preserve true parametric returned geometry and C2 blend. Do not copy proprietary construction or generalize one family law. Existing H_round shifted HF narrowing from 9–10 kHz to 8.5–9 kHz, V27° at 9k; 8k score hid regression. Require 8–12k dense sweep before promoting pinch/X and full 16k finalist. Separate mesh convergence at same frequencies and frequency convergence at fixed mesh. Compare actual meshed inner surface to requested surface; use existing pinned mesher and verified geometry identity. Driver changes: current R-OSSE generator fixed 36 mm/2°, version new interface-aware family if needed, not old kind edit; neutral at 36 mm/2° reproduces geometry; same parent body, driver-specific exit/adapter and independently matched source. HF1440 35.8 mm combined exit, 0.7k minimum specified with test horn; HF146 has conical adaptation and 0.9k minimum. Neither gives universal safe XO. 2-inch ideal duct first non-axisymmetric cut-on ~3.96 kHz vs 5.6 kHz for 36 mm; not predicted onset of actual mode excitation. No extrapolated driver performance claims.

### 5. System integration

Use six staged A/B/X ×10/12 installed cases in `system_runs/home_next_2026-12-09_epw8/cases`, retain exact parent hashes. Existing ideal phase-aligned normalized LR4 diagnostic divides each complex field by its own on-axis per-frequency response, omits port, uses nearest bin and assumes perfect acoustic shaping; not implementable electrical filter or final efficiency result. Use driver-informed complex transfer, actual relative delay, polarity, gain, EQ and driver headroom, port if relevant, spacing/cabinet and full fields. Sweep acoustic LR4 around 800/900/1000/1100 Hz and candidate steeper slopes only with verified driver constraints; compare listening-window, ±10° V, wider V lobes, H/V mismatch and slope/DI transition, full-band response/room metrics. Record exact bins or validated interpolation. No blanket preference for larger mouths or lower crossover. Existing FAV-009 10/12 spacing 310/349 mm, mismatch H/V 2.42/2.09 and 1.71/1.33 dB; FAV-008 372/411 mm, mismatch 4.59/6.06 and 3.90/5.02 dB under diagnostic. Real design preference conditional. At 900 Hz λ≈381 mm, two equal phase-aligned point sources spacing d yield first null sin θ≈λ/(2d), ~38° at 310 mm and ~28° at 411 mm; real patterns differ. Optimize placement and system crossover, not standalone V900=50. Larger 12-inch can match horizontal directivity sooner but spacing trade-off. Select prototype only after verified full-band horn and phase-aware installed study, then physical impedance/polars and distortion/headroom.

### 6. Score history and acceptance

Follow existing SCORING_REVIEW.md, not a new competing design. Keep native v11 immutable; pure versioned measurements separate from score replay; log weighted mean and RMS about own mean, miss separately, equal H/V; rank eligible by worst RMS then symmetric RMS, tie margin from paired screen/verify. Keep archive paused pending fixture/pilot proof. Rebase size from stored actual mesh extents against selected brief; provenance content hash of response + canonical resolved profile + scorer identity, no absolute/relative path dependence. Preserve unsupported/censored/failed as statuses; append scores, no overwrite. Then controlled replay, SQLite integrity and Explorer/API display, never assume archive counts imply valid comparative evidence. No global backfill or source changes while current GPU process imports shared code. Read earlier scoring plan for exact test vectors.

### 7. Agent assignments and closure

Orchestrator owns queue/admission/git and final decision. Worker A (read-only evidence then scoped campaign script fixes): P0 neutral identity, readout, BO admission and watchdog evidence; CPU fixtures and dry-run only. Worker B (read-only geometry/system research then isolated approved generator versions after campaigns): loading and HF geometry, driver-specific compatibility; use existing providers/family cards and no new keys without contract approval. Worker C (if authorized, disjoint files) implements offline score history according to existing handoff, not shared runtime imports. Parent must verify branch diff and ownership. Respect existing 3-writer limit and single checkout. Do not touch `.opencode` unrelated diff. No new dependencies, no weakened tests, no main merge or force push. Use `.venv/Scripts/python.exe` and five thread caps OMP, OPENBLAS, MKL, NUMEXPR, VECLIB. If blocked twice, stop per AGENTS. Update INDEX/CODE_MAP/CONTINUITY/ISSUES/ACTIVE_STATE in same scoped commit when approved. Existing red offline suite reported 59 failures/4 errors and focused 77 passes in transcript; not a green release, distinguish baseline optional dependencies and GUI regression; rerun scoped tests, preserve output.

Post-run report: one row per job, status/refusal/actual time/unique solves; parent and best hash, matched brief/source/mesh identity; gain vs seed and previous archive, H/V mean and RMS, coverage onset, loading band complex diagnostics, high-frequency flags, size and bound pins, system crossover/spacing/delay, screen vs verify uncertainty and promotion/hold reason. Include exact queue log and run receipt. Explicitly report skipped/held/no result and unused budget. No winner by incompatible J. No changes to active queue or source were made by this review.

### External evidence (public pages/abstracts, no full licensed-paper claim)

- Gu et al., multimodal rectangular horns 2025: https://pubmed.ncbi.nlm.nih.gov/40928147/
- Gu et al., multimodal horn efficiency and directivity 2021: https://pubmed.ncbi.nlm.nih.gov/33765791/
- Multimodal horn shape optimization 2020: https://pubmed.ncbi.nlm.nih.gov/32359259/
- Rectangular horn enclosure impedance matching: https://www.sciencedirect.com/science/article/pii/S0003682X23004176
- Finite enclosure directivity 2024: https://pubmed.ncbi.nlm.nih.gov/38546169/
- Gu et al., finite enclosure rectangular horn optimization AES: https://aes.org/publications/elibrary/elibrary-page/?id=23139
- ATH OSSE formula: https://www.at-horns.eu/osse.html
- ATH Gen2: https://at-horns.eu/gen2.html
- ATH A460D: https://at-horns.eu/A460D.html
- ATH CORE 2026 actual script: https://www.at-horns.eu/core.html
- AudioHorn vendor X/RX: https://audiohorn.net/
- Behler/Makarski modal source: https://aes.org/publications/elibrary/elibrary-page/?id=12743
- Makarski higher order modes: https://aes.org/publications/elibrary/elibrary-page/?id=12845
- Sridhar et al. generalized constant directivity: https://3d3a.princeton.edu/publications/generalized-metrics-constant-directivity
- FaitalPRO HF1440: https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020185
- FaitalPRO HF146: https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020174
- JBL M2 system handoff: https://jblpro.com/en-US/products/m2.html
- Linkwitz system design: https://www.linkwitzlab.com/The_Magic/The_Magic.htm
- BoTorch TuRBO: https://botorch.org/docs/v0.17.0/tutorials/turbo_1
- BoTorch feasibility-driven trust regions: https://botorch.org/docs/next/notebooks_community/furbo

These sources motivate hypotheses and validation, not numeric guarantees for HornFab. No new BEM, mesh, tests, commits, dispatches or archive writes performed in this review.

---

# Appendix C. Additional external research and applicability register

The following public abstracts, documentation and publication records were checked in the integration pass. They supplement, rather than replace, the original research registers in A and B. No full licensed standard or new physical experiment was performed. References are deduplicated by underlying work, not number of search results. Where a PDF result was surfaced, only its publicly indexed abstract/description was used; this pass did not analyze its PDF pages. Treat the application statements as engineering synthesis. The exact proposed metric weights, RMS thresholds and coverage goals are not validated perceptual constants.

| ID | Source and direct link | What it supports | Limit / contrary evidence and action |
|---|---|---|---|
| E01 | Sridhar, Tylka, Choueiri (2019), [Generalized Metrics for Constant Directivity](https://3d3a.princeton.edu/publications/generalized-metrics-constant-directivity) | Five complementary measures, including contours, listening-window distortions, extent, DI and polar correlations. | Metrics differ by application; M1 favored in reflective/dynamic use in the authors' assessment, M2/M3 in treated/static use. Do not assume DI variance or beamwidth is a complete criterion. Preserve original metric definitions; compare custom A2/A4. |
| E02 | Tylka et al., [A Database of Loudspeaker Polar Radiation Measurements](https://3d3a.princeton.edu/publications/database-loudspeaker-polar-radiation-measurements) | Public measured polar reference and full/partial DI distinction. | Check actual measurement orbit and available files; not a universal full-balloon ground truth. Use compatible data and reference as cross-check. |
| E03 | Xiao, Gu, Li, Yang (2025), [Shape Optimization of Waveguides for Improving the Directivity of Soft Dome Tweeters](https://aes.org/publications/elibrary/elibrary-page/?id=22841) | Aligning off-axis spectral distributions and controlling radiation in a numerical waveguide study. | Dome-specific geometry and source, not HF1440 or deep horn proof; the paper supports the class of spatial objective, not HornFab weights. |
| E04 | Olive (2004), [Preference model, Part I](https://aes.org/publications/elibrary/elibrary-page/?id=12794) | Sound power alone cannot accurately predict perceived sound quality. | Whole loudspeaker measurements and listening tests, not horn-only ranking. |
| E05 | Olive (2004), [Preference model, Part II](https://aes.org/publications/elibrary/elibrary-page/?id=12847) | Model evaluated 70 loudspeakers, 19 tests; direct/room-related measurements useful. | No mandate to flatten sound power or optimize 80×50; empirical generalization depends on setup and population. Do not transpose coefficients. |
| E06 | AES, [Preferred Loudspeaker Directivity](https://aes.org/audio-topics/preferred-loudspeaker-directivity/) | Review of room/directivity preference research; spectral similarity of reflections can matter. | Reviews report inconclusive preference for width; no universal 80×50 optimum. Explicitly separate owner goal and psychoacoustic hypothesis. |
| E07 | Udawalpola & Berggren (2007/2008), [Optimization of an acoustic horn with respect to efficiency and directivity](https://doi.org/10.1002/nme.2132) | Joint treatment of transmission and directional quality. | Planar or cylindrical FEM assumptions; not a proof of normalized curved-cap Re z as efficiency or reflection. |
| E08 | Bängtsson, Noreland, Berggren, [Shape optimization of an acoustic horn](https://www.sciencedirect.com/science/article/abs/pii/S0045782502006564) | Shape optimization as a physically defined PDE problem. | Do not assume analytic results transfer to arbitrary 3D freeform geometry or a particular solver's discretization. |
| E09 | Udawalpola, Wadbro, Berggren, [Optimization of a variable mouth acoustic horn](https://doi.org/10.1002/nme.2982) | Mouth extent is an optimization choice and transmission trade-off. | No authorization to lift Size5 resource guard; study aperture vs acoustics separately. |
| E10 | Dong et al., [Multimodal shape optimization for directivity and radiation efficiency](https://pubmed.ncbi.nlm.nih.gov/33765791/) | Joint loading and directivity optimization in a multimodal formulation. | Numerical objective weights depend on problem and formulation; no universal k or H/V flare prescription. |
| E11 | Gu, You, Shen (2025), [Rectangular horns for improved radiation efficiency and directivity control](https://pubmed.ncbi.nlm.nih.gov/40928147/) | Independent horizontal and vertical coverage and multiobjective trade-offs in rectangular horns. | Moderate weights worked in that formulation, not numeric calibration for V12 or a claim of real-driver behavior. |
| E12 | [Rectangular horn mounted in an enclosure for optimum impedance matching](https://www.sciencedirect.com/science/article/pii/S0003682X23004176) | Mounting and finite enclosure influence impedance optimization. | Control baffle/mount when comparing parents and do not treat standalone and installed fields as same response identity. |
| E13 | [Directivity of horns mounted in finite enclosures: a multimodal formulation](https://pubmed.ncbi.nlm.nih.gov/38546169/) | Beamwidth depends on enclosure dimensions as well as horn geometry. | Axisymmetric finite cylindrical case; results not direct evidence for A/B rectangular systems. |
| E14 | [Shape Optimization of Rectangular Horns for Directivity Control in Finite Enclosures](https://aes.org/publications/elibrary/elibrary-page/?id=23139) | Recent research specifically targets installed geometry. | Public abstract/record only in this pass; assess full experiment applicability before importing a method. |
| E15 | Feistel, Ahnert, Hughes, Olson (2007), [Simulating Directivity Behavior of Loudspeakers with Crossover Filters](https://aes2.org/publications/elibrary-page/?id=14312) | Individual-driver measured fields with gain/delay and IIR transfer functions can predict installed radiation. | Reference phase, normalization and geometry essential. Per-frequency ideal phase alignment is diagnostic only. |
| E16 | [Linear-phase digital crossover filters for pair-wise symmetric multiway loudspeakers](https://aes.org/publications/elibrary/elibrary-page/?id=14199) | Crossover design can deliberately shape off-axis responses. | Symmetric multiway layout and specified filters differ from stacked Home two-way; compare practical designs and latency/headroom. |
| E17 | Liski et al. (2018), [Audibility of Loudspeaker Group-Delay Characteristics](https://aes.org/publications/elibrary-page/?id=19404) | Temporal behavior can matter; audibility depends on circumstances. | Do not set a universal group-delay threshold from a sparse simulated response. Dense data and perceptual validation required. |
| E18 | [IEC 60268-21:2018](https://webstore.iec.ch/en/publication/28687) | Physical transfer measurement of acoustic output in near and far fields. | Scope only; not full normative clause review or a universal objective. |
| E19 | [AES75-2023](https://aes.org/standards/aes75/) | Standard maximum linear sound-level measurement with Music-Noise. | Physical driver/system measurement, not linear BEM. |
| E20 | Deb (2000), [An efficient constraint handling method for genetic algorithms](https://www.sciencedirect.com/science/article/pii/S0045782599003898) | Feasibility-aware ordering can avoid tuning arbitrary penalties. | Not a plug-in proof for CMA or BO. Compare typed outcome ordering and scalar penalties empirically; do not lose data from soft product violations. |
| E21 | Eriksson et al. (2019), [TuRBO, Scalable Global Optimization via Local Bayesian Optimization](https://papers.nips.cc/paper_files/paper/2019/hash/6c990b7aca7bc7058f5e98ea909e924b-Abstract.html) | Local trust-region models rather than a single global GP. | Benchmark performance elsewhere not a guarantee for HornFab. Distinct exact cohort, normalized box and fidelity, held-out learning test. |
| E22 | [BoTorch constrained qLogEI/qLogNEI tutorial](https://botorch.org/docs/v0.14.0/tutorials/closed_loop_botorch_only) and [acquisition API](https://botorch.readthedocs.io/en/stable/acquisition.html) | Constrained acquisitions and numerically stable log EI variants. | Tutorial versions are reference examples; check actual pinned BoTorch 0.18.1 as reported by local note before implementing. Do not treat systematic screen/verify discrepancy as iid noise. |
| E23 | [BoTorch TuRBO tutorial](https://botorch.org/docs/v0.16.0/tutorials/turbo_1) | Local adaptive bounds, fixed budget, multiple starts. | Example differs from campaign benchmark and production candidate pools; report which actual route is used. |
| E24 | [BoTorch multiobjective documentation](https://archive.botorch.org/docs/multi_objective) | Hypervolume and scalarization alternatives including log acquisitions. | High-dimensional objective vector can be inefficient at small evaluation counts; compare grouped objectives and existing scalar baseline; no size5 composite/Pareto until repository policy permits. |
| E25 | [pycma API](https://cma-es.github.io/apidocs-pycma/index.html) | Derivative-free stochastic optimization and constraint-handling options. | Check installed version and rank behavior; no claim that changing handling automatically improves performance. |
| E26 | Fontaine et al. (2020), [CMA-ME](https://doi.org/10.1145/3377930.3390232) | Quality-diversity search can retain diverse high-performing solutions. | Benchmark outcomes not horn-specific; descriptors, cell resolution and compute budget must be validated. Reuse existing QD path only. |

### Further targeted research for the reviewer

Read complete primary texts where lawfully available for any equation to be implemented as a published metric. Check source catalog for Princeton M1–M5 implementation details; compare Dynaudio spectral objective and finite-enclosure papers to the proposed A2/A3 and installed-case designs. Look for negative results on horn/source matching, grid sensitivity, multimodal radiation, high-frequency shape trade-offs and subjective directivity preferences. Compare same-geometry paired fidelity before multi-fidelity BO; known deterministic bias should be modeled as fidelity discrepancy or kept in distinct cohorts, not simply inflated observation noise. Identify public measurement fixtures (e.g. Princeton polar data) only after checking their license, actual coverage and reference. A literature citation supports a mechanism, not a claim that the mechanism is present in a particular HornFab run. The 26 register rows include several documentation references and complementary papers, not 26 full-text independently validated experiments.

### Integration scope and audit limitations

This integration pass inspected live git status and HEAD, controller identities, queue evidence, score version registry, size penalty and selected acoustic/pattern-quality functions, current Home band constants, and the new test-infrastructure handoff. It reused the previous live audit and the user-supplied V12 statistical research as recorded evidence. No new statistical corpus replay, CPU tests, BEM, mesh construction, physical measurements, repository mutation, dispatch or git operation beyond reads was performed. The input V12 paste contains missing chart labels/values; only visible numerical values are retained, with the omitted DI coefficients explicitly unresolved except for the balanced baseline independently specified in prose. The integration intentionally elevates an architecture review before execution, preserves the existing owner rules, and proposes new experimental policies only for Opus to review. The final document is longer than an ordinary repo navigation file because it includes both source proposals in full substantive form; it is intended as an explicitly provided review dossier, not an automatic entrypoint to bulk-read on every coding task.


**Revision 2 audit scope:** The subsequent geometry-first review inspected the exact case manifest, project snapshot, compiled mesh transform, live mesh GET, stage packet builder, screening and campaign-private builder, current test/CI anchors, and ran CPU-only stored-mesh pose checks. It added the owner clarification, proposed regression oracle and mandatory production integration requirements. No new mesh, BEM, GPU job, code modification on HAL, queue edit, commit or production regression test execution was performed. See §9.1 for evidence and remaining blockers.

## Owner amendment — 2026-12-09 (enclosure geometry and release gate)

**Scope removal.** Remove every raked, slanted and parallelogram enclosure proposal from the
termination and packaging research program. The intended cabinet is a conventional orthogonal
rectangular loudspeaker enclosure; exterior edges may be rounded or chamfered only. The mesher
supports exactly one plan token (`plan_type 1`, rounded rectangle); `config.py` refuses other plan
tokens. Do not propose plan_type 2/3, sloped baffles or parallelogram plans.

**Three distinct mechanisms — never one parameter or one identity:**

1. Aperture-to-baffle blending: the horn mouth tangent to the planar front baffle; affects
   termination and loading.
2. Cabinet perimeter rounding/chamfer: `brief.mounting.edge_mm`; exterior diffraction, not loading.
3. Freestanding axial rollback: deep axial rollover with no baffle; a horn termination, not a
   cabinet edge.

**Two construction branches, standalone rectangular HF module first:**

1. Freestanding: deep axial rollover, independently thickened rim, sculpted rear shell. Extend the
   2026-12-08 printable-solid work (`mesh/export_solid.py`), not WP12.
2. Cabinet-integrated: smooth termination tangent to the planar baffle, independently adjustable
   aperture transition radii, cabinet dimensions and exterior edge treatment. Extend M6/WP12
   (`brief.mounting`, `design/families.enclosure_section`, `mesh/grid_build.py`), adding the
   aperture-blend radius as its own parameter.

Preserve quarter/half symmetry where physically appropriate. Do not promote fixed-pose assemblies
as optimized products without qualification. Every research, provenance, mesh-validation and
controlled-optimization requirement from the earlier amendment remains applicable.

**Release gate (P0).** Commit `23ccca8b` is not release-qualified. Its grid memory optimization
moved the `rows_bb_v1` implementation digest to `e339ec0ae9823048...`; the preceding
`3c0e0079b926fcf4...` is not in the replay allowlist. The 2026-11-29 parity evidence (195 designs:
181 `3ce85c...` + 14 `344c...`, all byte-identical) was established against `3c0e...`, and the
`reseed_fav009_beak` verification fails on exactly this refusal. Either restore `3c0e...` (the
staged revert in the working tree) or retain the optimization only after
`tools/geometry/rows_bb_replay_parity.py --write-allowlist` proves every saved design identical at
the current checkout, when the queue is idle and native execution is authorized. Do not hand-edit
the allowlist.

**Census (decision 4).** The `iwar_beak_pm5` strict cohort is zero-encodable today: 200 dataset
rows carry an older `d6fb8c3a...` parent digest never in the allowlist, 32 `reseed_fav009_beak`
rows carry `3c0e...`, and 690 rows carry the accepted `3ce85c...`. `study_cohort` selects the
largest (200-row) group and refuses; the pilot must not start until the legacy `d6fb` group is
reconstructed or an accepted group is explicitly selected. This is an unresolved historical
compatibility gap, not a reason to weaken the gate.
