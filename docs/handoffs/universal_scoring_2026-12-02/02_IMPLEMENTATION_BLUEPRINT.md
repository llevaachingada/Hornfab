# HornFab: Common acoustic measurements, flexible briefs and archive decision layer

**Proposed implementation blueprint | 2026-12-02 | research/design gate first**

## 0. Executive decision

One archive, common measurement contracts, multiple explicit preference profiles, separate search policies. Preserve original objectives and results. Do not turn Explorer preference ranking into production objective v12 (or any new version) by default. Do not mistake a universal measurement language for a universal preference function. Re-scoring from stored data is legitimate; re-solving is necessary only when physics or evidence support changes. Interactive evaluation of lightweight derived features is not expensive raw-response replay.

Primary deliverable: a trustworthy, reproducible shortlist of previously evaluated horns that fit a user's stated application. Secondary deliverable: a validated way to use that shortlist to plan additional solves where the archive is insufficient. No ranking can guarantee that the best unexplored geometry has been found. Optimizer-generated archives are biased samples, not population distributions.

### Verified local documentation baseline

Read via Remote Desktop Commander, canonical checkout, Dec 2: `AGENTS.md` (181 lines), `docs/knowledge/README.md` (75 lines), `docs/plan/HORN_EXPLORER_ADR_2026-12-01.md` (423 lines, including superseding sections 10–11). This is a documentation reconciliation, not an independent code/test or git status audit. ADR lists HEAD `511fa22f` at WP2 start and concurrent integration; do not assume that is today's HEAD. Its earlier sections are historical. Recheck current sources first.

| Existing documented result | Implication for this work |
|---|---|
| Explorer reads 65,405 occurrences, 1,486 tiers at recorded census, with occurrence cache and 22 dense frequency-grid groups; all run families and recorded BO policies covered | Extend the existing read model rather than add another store |
| Snapshot JSON.gz + NPZ curves; pinned generation, atomic CURRENT, exhaustive queries, three-valued filters, stable ranking and manifest export | Reuse existing API and test invariants |
| 49,222/49,222 representative responses extracted using `acoustic_v2` in 324 s once; 300/300 sampled run responses persist balloon grid | Build-time feature extraction exists; do not repeat per user query |
| Earlier dataset census: 56,815 records, 48,745 ok, 97% on 12 or 18 bins, dataset sample had absent phase arrays and incomplete grid provenance | Run artifacts and dataset shards are not interchangeable; quantify phase/grid coverage rather than assume |
| 281 variant groups and 1,966 scalar-drift groups; same physical ID can contain different curves coincident with changed solver SHAs | Preserve response variants and provenance; do not dedup by design hash alone |
| Canonical V11 ledger overlay; legacy J shown separately; augmented Chebyshev `rank=pref`; explicit target/lower/higher for DI | Retain working preference method and verify semantics; avoid new objective |
| Main-lobe/censored width, detached lobe, full-sphere DI, loading threshold/dwell; pattern distance and source-motion warnings | Test these with real counterexamples; make strict comparison profiles possible |
| Legacy vs main-lobe width differs >1° in 0.51% of reported bins; detached lobes in 0.46%; censoring in 5.66%; one specific tested corridor admitted same 1,053 horns | A real failure mode, not proof that every historic ranking was wrong |
| Recorded 2 m/10 m/8 m fields, not automatically asymptotic far field; source motion default inferred for old data | Separate browsing from apples-to-apples comparisons |
| Dataset-only records absent; ~147 s warm rebuild, ~447 MB RSS; zero-match relaxation up to 0.5 s; WP4 plan export not started | Specific remaining gaps; profile before new dependency |
| Explorer package/tests were uncommitted in ADR; shared index under integration ownership | Verify current checkout completeness and coordinate, do not stage concurrent changes |

Local policy: one consolidated checkout; at most three concurrent writers; parent-only git; no frozen contract changes; `objective/versions.py` authoritative; one GPU solve at a time; existing size policy mandatory for new v11+ campaigns (soft, `enforce: false`, `max_utilization: 1.30`, `sanity_max_mm: 1200`, `soft_penalty: {weight: 1.0, tolerance: 0.05}`; exceptions need owner reason). User-facing archive size filtering is not a change to search geometry validity or that size policy. Read current AGENTS before taking action. No new schema keys authorized by this proposal.

## 1. Architecture and identity contracts

Logical layers (names illustrative; map to actual repo contracts):

```
Geometry identity + physical setup + mesh + solver + sampling
                         |
                  Immutable response
                         |
        Versioned target-independent measurement features
                         |
       User profile: constraints, targets, tolerances, priority
                         |
    Exact archive query -> eligible / rejected / unknown + scores
                         |
         Comparison / Pareto / export / solve-gap planning
                         |
              Approved optimizer campaign (optional)
```

Separate four version axes: response schema/physical identity, metric definitions, preference schema, and historical objective version. A change in one must not silently mutate the others. Use current hash conventions where correct and additive derived identity where necessary.

| Entity | Required semantics |
|---|---|
| Design | Physical shape identity, family and generator revision, original knobs and actual geometry artifact, units; generator-dependent warm start eligibility |
| Occurrence | Run/study/tier/artifact location, recorded brief/override and optimizer provenance; many occurrences can link to one response |
| Response | Existing physical ID plus raw content digest and solver/toolchain provenance; source boundary condition, mounting, air properties, mesh identity, angular/frequency grid, reference axis, observation distance, normalization and phase convention |
| Feature | Input digest, metric ID + version, units, grid/mask, method/assumptions, quality status and values; reproducible from evidence |
| Profile | Explicit use case, band, target curves, hard filters, preferences, tolerance, missing-data and evidence policy; version and digest |
| Query result | Snapshot generation, profile digest, metric version, candidate IDs/variant IDs, ranking contributions, evidence flags and exclusion counts |
| Search plan | Explicit selected seeds, compatible param mapping, resolved config, proposed additional solves/budget, feasibility constraints and ownership; not execution |

Identity rules: preserve original `design_hash`, `mesh_hash`, `solve_hash` and IDs for historical parity. Do not rewrite caches. For derived response dedup, compare canonical content including arrays, grids, units and conventions; same legacy physical ID + different response bytes/semantic context => separate variant or conflict, never silently pick newest/best. Distinguish identical metric curves from identical full responses (phase, impedance, grid can differ despite same beamwidth). Content and algorithm changes must invalidate dependent features. A changed file with same size/mtime is a regression test, especially restored/copied archives. Cache signatures may be fast prefilters, not sole proof of equivalence. Atomic publication, failed build rollback and pinned old generations remain requirements.

Evidence states: valid observed samples; censored bound; estimated/interpolated; absent; invalid; conflicting; predicted; not applicable. Missing is not zero, passing or poor. Predicted and measured/simulated rows must remain separate. Unavailable artifacts cannot be rendered or exported as if present. Keep detailed reason codes and valid masks, not just one global quality grade.

## 2. Measurement registry and acoustic validity

For each metric record: definition, input fields, dimensional units, physical applicability, reference axis, sign convention, angular quadrature, frequency support, normalization, output direction (min/max/target/none), version, tests, literature, known confounders, uncertainty and whether currently implemented. Use `hornlab_search/metrics/acoustic_v2.py`, existing response/loaders, `objective/versions.py`, existing knowledge registry and replay contracts. Do not fork metric equations in GUI, BO and CLI. Below is the target checklist, not a list of new production weights.

| Metric group | Retained sufficient features / evidence | Treatment |
|---|---|---|
| Geometry and size | Actual W/H/D, depth, mouth dimensions, area, scope, throat, optional volume/mass; mesh vs product shell distinguished | physical descriptor; user constraint or soft trade-off |
| Coverage | H/V main-lobe first crossings, signed left/right edges, threshold and censor flags, legacy outermost widths separately; diagonal cuts where supported | target-dependent corridor; -6 dB is an engineering convention, not perceptual optimum |
| Pattern quality | normalized directional spectra, cross-frequency pattern similarity, detached lobes, outside-main-lobe power and peak, off-axis notches, angular spectral deviation | physical/engineering diagnostics; calibrate before veto/weight |
| Directivity | full-sphere power/DI, mean/slope/detrended roughness; cut estimate separate; reference definition explicit | slope/level are targets, roughness may be minimized under declared band |
| Spectral shape | on-axis and listening-window curves, local ripple/tilt, raw and declared EQ residual, notch severity and bandwidth | listening research supports smooth spectral behavior of complete loudspeakers; horn transfer ≠ full system |
| Loading | complex impedance when available; real/imaginary normalized specific impedance, onset threshold/dwell, deficit and narrowband structure, source power if definable | physically grounded measurement; onset threshold/dwell engineering choice |
| Efficiency & headroom | source-normalized transfer/power and real-driver coupled model, EQ gain, displacement, thermal/distortion evidence | separate model capability; do not infer max SPL from linear BEM |
| Crossover | horn-only directivity/loading support around desired XO; assembled phase-correct radiation, angular mismatch and summation | horn proxy vs true crossover metric distinct |
| System radiation | CTA-style on-axis, LW, ER, SP, SPDI, ERDI, PIR; room-specific geometry/absorption separate | full-system evaluation with adequate sampled radiation; not horn-only preference prediction |
| Internal wave physics | mouth/throat complex field, mode content, reflection estimates and time/phase features if stored and identifiable | conditional research only; use existing acoustic-integrity work; not infer internal causes from magnitude polars alone |
| Numerical evidence | mesh and frequency convergence, angular coverage, source provenance, distance, observed gaps | comparable cohort / uncertainty, not acoustic beauty penalty |

### Required mathematical definitions and cautions

1. Beamwidth is the contiguous on-axis main-lobe interval between first threshold crossings (define threshold relative to reference and treatment if reference is a null). If crossing absent, report lower bound on width rather than replacing with measured 180°. Separate asymmetry and detached lobes. For censored lower bound b≥B, a corridor [L,U] is disproved if B>U, otherwise not demonstrated unless bounds logically establish membership. Validate exact boundary equality conventions and cases where axis is not the peak. Reuse current censor handling; compare legacy and new methods under distinct metric IDs.
2. Far-field axial-reference DI: `10 log10(4*pi*|p_ref|² / integral_sphere |p(Ω)|² dΩ)`. Integrate power with correct solid-angle quadrature; for theta/phi latitude grid use cell area or sin(theta)-consistent weights; avoid duplicate poles and seam. Validate isotropic 0 dB and ideal dipole/cardioid 10log10(3)≈4.771 dB, orientation invariance and incomplete sphere refusal. LW-referenced sound-power DI is different. Fixed-radius pressure is not automatically far field; report and optionally restrict comparable source/mounting/distance. No inference of 3D DI from two cuts unless a declared symmetry model is valid.
3. For band profiles, define x=log2(f/f_ref) and integration weights on declared native support. Corridor loss `e(f)=max(L(f)-b(f),0,b(f)-U(f))`. Store signed deviations/violations, observed sampled fraction and weighted fraction, worst error and support flags. Existing corridor-v2 `wfrac_band` is a conservative evidence proxy for edge coverage under the declared integration convention, not mathematically guaranteed compliance across unsampled interior; even endpoint agreement cannot prove no narrow notch. Do not label it continuous-band proof. A user policy sets max internal/edge gap and optional endpoints. No extrapolation; interpolated plots labeled. If new band has no supported grid, return unknown/request missing samples. Test unequal spacing and sharp unseen resonances; use matched frequency grids for strict comparison.
4. DI slope fit on log frequency with declared dB/oct or dB/dec conversion (1 dB/oct ≈3.3219 dB/dec). Detrended RMS and slope distinct; intentional narrowing must not be penalized simply because DI rises. Pattern correlation alone can hide broadening/attenuation or deep nulls; compare with coverage and off-axis spectral shape. Angular ripple window must represent actual angular listening region, not corridor interval width. Check historical v9 suspected mismatch against current code; do not silently alter replay semantics.
5. Loading: distinguish specific impedance p/v (Pa·s/m) from acoustic impedance p/U (Pa·s/m³). If stored z already equals Z_specific/(rho*c), use Re(z) directly, do not divide twice. ADR describes normalized z and `exp(-iωt)` yet its onset notation appears to divide again; inspect actual array and code, fixtures and metadata before declaring defect. For peak phasors, radiated/input acoustic power via `0.5 Re∫p v* dS` with sign/orientation convention; for uniform specific impedance and velocity it reduces to the corresponding area-weighted expression. Source normalized impedance is not driver electrical impedance. Reflection coefficient `(z-1)/(z+1)` only under appropriate plane-wave/reference impedance assumptions. Loading onset, pattern-control onset and allowable system crossover are separate. Dwell in bins is grid-dependent; assess octave-duration alternatives without retroactively changing existing metric.
6. For phase-correct system summation use complex responses in common coordinates and phase/reference convention: `p_total(f,Ω)=Σ H_j(f,Ω) u_j(f)` (plus consistent positional phase if not already modeled). Do not double-count translation; independent isolated responses do not capture new mutual scattering. Missing phase cannot be recovered merely from magnitude; minimum-phase reconstruction is conditional and not a substitute for verified actual phase. Real-driver behavior, enclosure, filters, SPL, distortion and room reflections have separate model scope. Refer to existing system/MEH code and Boundary Lab as comparison.
7. CTA/IEC/AES are measurement frameworks, not prescriptions for arbitrary coverage and slope weights. Validate exact licensed standard angular weighting and averaging before claiming compliance. Olive's model on complete loudspeakers uses spectral smoothness and LF extension; never apply full-range coefficients to an isolated horn or use the result to claim predicted listening preference without validating the population and band. A fixed listening window and per-angle normalized spectral residual are useful horn metrics but not themselves a psychoacoustic score.

## 3. Brief consolidation without destroying historical provenance

Inventory all sources including config includes, CLI overrides, study packages, run snapshots, embedded briefs, objective dispatch/version registry and defaults. Use a parser/resolver, not only grep filenames. Record both declared and effective values, raw hash and normalized semantic hash, source commit, version and run counts. Categorize: exact duplicate effective contract; aliases; parameter-only variants; distinct physical contexts; distinct metric semantics. Never infer missing resolved config from latest YAML. Verify actual v1..v11 and any newer registered versions; historical status may include experimental unregistered scorers.

Proposed logical separation (not new YAML schema):

- Physical solve specification: source, driver/throat, mounting, solver, mesh and sampling. Changing physics may require new solves.
- Evaluation profile: metrics, comparison band, support rules, reference definitions, tolerances, targets and constraints. Changing preferences need not change physics.
- Search policy: bounds, optimizer, budget, feasibility/resource rules, versioned production objective. Preserve resolved configs for resume.
- User presets: editable starting values, not new objective versions. Existing Explorer preset machinery is the first candidate adapter.

Initial profile categories to audit, not mandates: compact home CD (e.g. W≤500,H≤300 mm and example H80×V50 with explicit band/onset); larger low crossover Home700; smooth narrowing/loading-oriented; HF16K; MEH and horn+woofer system (separate capabilities); ATH and canonical Home700 reference (benchmark only). Keep Home400A/B and other historic aliases via migration table. Separate native legacy J, same-profile canonical replay, raw metrics and preference score in GUI. New profile can be saved without generating a new objective module. Genuine new measurement method or algorithm change gets a metric identity, not automatic new global score. Distinguish migration (additive view/aliases) from changing objective weights. A canonical yardstick is valid only for its defined cohort and question, never universally best.

## 4. Decision layer: preference ranking, normalization, many briefs

Use deterministic hard filters first (physical compatibility, explicit product fit if requested, required evidence). Three-way pass/fail/unknown, reason counts. Rank all eligible records exactly, not a surrogate shortlist. Preserve distinct response variants and show design-grouped view without hiding provenance. Provide single metric sort, side-by-side common profile comparison and Pareto front. Score across different original briefs only after applying the SAME current profile and comparable evidence. Across different user profiles, use a vector of independently labeled attainment results or compare both horns under both profiles, not raw J/R magnitudes. Percentiles are cohort dependent; label cohort ID and never mix fidelity.

For criterion i, define fixed tolerance τ_i>0 in its natural unit, aspiration r_i, and orientation. For minimization `d_i=(f_i-r_i)/τ_i`, maximization `(r_i-f_i)/τ_i`, target `|f_i-r_i|/τ_i`, corridor distance similarly. Decide explicitly if exceeding a goal is rewarded (signed) or capped at zero (satisficing), and test. Target loss changes dominance definition; monotonicity is in the declared loss space, not raw DI slope. Existing Explorer uses `R=max_i(w_i*d_i)+rho*Σ(w_i*d_i)`, lower better, `rho=0.01` default; positive weights. With finite values and positive rho it is strictly monotone under strict loss-vector dominance (max nondecreasing, sum strictly increasing); no guarantee of universal acoustic optimality. Version and normalize any weights policy; adding redundant/correlated criteria changes influence. Keep missing required criteria unranked; no per-row reweighting.

Example illustrative not calibrated: H coverage error tolerance 10°, DI roughness tolerance 1 dB, weight each one. A has losses (0.2,1.8); B (1.0,1.0). Weighted sums tie at 2; augmented Chebyshev R_A=1.82, R_B=1.02. B is preferred when the worst normalized shortfall matters. Neither dominates; choosing A might make sense under another preference. A raw score of 1 from Home700 and 1 from HF16K is not evidence of equal quality. No general conversion between degrees and dB of subjective annoyance.

| Method | Recommendation |
|---|---|
| Natural-unit targets + tolerances | Primary, fixed reference; avoid archive-dependent scales |
| Augmented Chebyshev / ASF | Keep existing exact rank; provide contribution and binding worst criterion |
| Weighted sum | Optional transparent comparator/baseline; compensatory, can miss nonconvex supported Pareto regions in optimization |
| Pareto dominance | Filtered comparable loss space, include size/acoustic tradeoff; existing 2D exact skyline, add higher-dimensional only if useful and benchmarked |
| Goal attainment | Useful explanatory worst normalized unmet target, zero-match relaxation suggestions; no automatic constraint relaxation |
| Derringer-Suich desirability | Optional alternative if thresholds explicitly justified; zeros collapse all candidates, subjective curve shapes |
| TOPSIS / cohort minmax / utopia-nadir | Comparative diagnostic, not default; reference-dependent rank reversal and outlier sensitivity; freeze cohort when used |
| Percentiles | Descriptive only; historic sampling bias and changing membership |
| Pairwise preference learning | Later opt-in experiment, not an acoustic truth model; use held-out preferences and explicit user consent |

Do not duplicate similar directivity penalties without checking correlation and impact. Test rank stability under small changes in targets, weights, tolerance, missing-data policy and fidelity. Report top-k overlap, Kendall/Spearman rank agreement, per-family bias, Pareto membership, binding constraints, and whether differences exceed numerical uncertainty. For near-ties show uncertainty/no robust ordering where supported rather than false precision. Treat physical validity and hardware limits as separate from preferences.

## 5. Archive data path and performance

Keep existing gzip-JSON snapshot + per-grid arrays, current query APIs and generation pinning until profiling supports an incremental improvement. The current design already supports exact scanning. No vector DB or ANN; geometry/metadata filters and numeric objective calculation are deterministic. A surrogate is inappropriate for scoring already observed compatible responses; it may propose unobserved candidates later.

At build time: ingest occurrence metadata, join exact legacy score overlay, extract/reuse versioned target-independent features from native response, record conflicts/missing reasons, publish immutable snapshot. Add read-only dataset shard ingestion (only records without matched run occurrence), preserve unavailable run-artifact links; avoid `DatasetStore` or `StudyStore` paths that write/migrate. Join via verified identity plus response digest; prove no double counting, handle corrupted/incomplete records, live append boundaries and missing phase/angular grids. Compute per-grid masks, vectorize corridor and arbitrary bands, reuse features for target edits. Cache target-dependent ranks only by immutable generation/profile/metric identity if measurements justify it. For dense angular spectral metrics avoid loading every raw response on every slider update: cache appropriate per-angle/per-frequency sufficient statistics or lazy exact detail; arbitrary angular masks may need retained grids. Demonstrate exactness; if approximation is used label it, never silently replace exact ranking.

Benchmark recorded baseline vs candidate implementations on actual Windows host with bounded CPU/memory, same generation and queries. Suggested engineering targets (not owner-approved): common scalar p95≤100 ms warm, corridor/pref p95≤500 ms at existing fleet, zero-match p95≤1 s, no solver imports/invocations; warm refresh improve substantially from ~147 s only if user benefit measured. Report cold and warm p50/p95, RSS, build/refresh time, disk, I/O, incremental work, thread caps, exact results parity. If refresh is bottleneck, compare binary NPZ/memmap, existing formats, SQLite or DuckDB/Parquet on a read-only isolated sample; do not install dependencies or introduce migrations before evidence. DuckDB supports predicate pushdown, but does not automatically improve this already-vectorized numeric workload. New dependency requires measured benefit and compatibility/license review.

## 6. GUI workflow

Use existing Explorer rather than invent new app. Proposed interaction hierarchy: preset → adjust physical envelope/driver/mounting → adjust band and H/V coverage corridor → choose evidence/fidelity policy → select rank mode → inspect results. Basic users can use single-metric sort and predefined profile. Advanced users expose aspiration, tolerance, weight, target direction and explicit hard vs soft choices. Show counts across all matches (not just best run or QD elites), unknown reasons, source/solver/fidelity mix, actual size scope and data limitations; distinguish candidate count from unique geometry/response count. Show relaxed alternatives for no matches without silently changing query. Display both legacy score provenance and current contribution breakdown, curve support/censored gaps, normalized and absolute plots if valid. Side-by-side compare same-profile data with consistent axes; retain family gallery as browsing not ranking. Export current exact manifest including metric/schema/digests, profile, generation, result identities and provenance; replay and verify. Retain URL query state, generation pinning and stale response rejection. Add a plan-only 'find more like these / improve this shortlist' workflow after validation, no implicit compute launch.

## 7. Optimizers: when to use what

| Task | Appropriate method |
|---|---|
| Existing horn selection, any profile | Exhaustive exact Explorer query; no optimizer or BEM |
| Diverse map of unexplored tradeoffs | Existing CMA-ME/CMA-MAE, fixed behavior descriptors e.g. actual size and measured coverage/ onset, family-aware design spaces |
| Refine a promising compatible family | CMA-ES or existing scalar BO, benchmark matched physical solves and budget |
| Explore multiple competing outcomes | Existing multiobjective BO/Pareto adapters after metric/size policy parity; qLogNEHVI or qLogNParEGO where supported |
| Learn user preference | Optional pairwise preference model / BOPE-EUBO later; not required to rank a known archive |
| Decide whether to verify | Multi-fidelity study after paired evidence of predictable biases and cost; not a substitute for high-fidelity validation |

CMA-ES is largely rank-based, but changing score meaning changes search; do not resume old state under new objective. CMA-ME archive elites are selected by a fixed quality function and behavior cell; reranking only the elite archive can miss old losers that become new winners. Existing full occurrence archive is better for re-selection. QD grid dimensions grow exponentially; choose 2–3 interpretable descriptors per experiment with fixed bins and evidence support, not a universal 15D map. Rebuild an exploratory archive offline from compatible measured observations only if useful, keeping the original archive intact; label any coverage/quality metrics with descriptor schema and reference objective. A prior campaign's bounds and optimizer state are not interchangeable across families; use actual physical parameters and verified mapping, normalize under new bounds only. Do not reuse scalar surrogate trained on historical J for a different target; compare component models with scalar baseline, hold out entire geometries/runs/families as appropriate and avoid duplicate leakage. Distinguish surrogate predictions from BEM observations. Reuse canonical evaluator and campaign preflight; no new solver.

WP4 plan export must specify candidate provenance, actual family and generator, parameters, source/mounting, compatible objective/config, requested band/angular support, fidelity, unresolved needs, expected evaluations and cost, owner-approved size policy or exception, seed mapping, reasons for new solve and safety preflight. If profile cannot be represented by registered objective, export a gap/diagnostic rather than invent config keys. A changed preference does not authorize a new search. New physical frequency samples or changed boundary condition/geometry/mesh may need new calculations; reuse stored boundary traces only if actual solver supports postprocessing with validated identity. No scaling geometry under fixed throat assumption as an exact response reuse.

## 8. Dependency-ordered implementation work packages

All packages are proposals pending orchestrator's report and owner authorization. Status from ADR is not proof of latest code; retire tasks already complete. Parent assigns disjoint file ownership, coordinates active integrator, follows actual AGENTS and tests, no changes to frozen contract. No blanket refactor or new packages.

| WP | Scope and likely existing anchors | Exit evidence |
|---|---|---|
| 0 | Read-only baseline and three-agent reports; `docs/plan/HORN_EXPLORER_ADR_2026-12-01.md`, AGENTS, knowledge skills, `objective/versions.py`, `explorer/{archive,build,query,features}.py`, tests, `tools/analysis/catalog.py` | Actual HEAD, code+artifact anchors, complete brief/feature census, decisions, blockers; parent verifies checkout integration status |
| 1 | Measurement semantics and replay parity; reuse `metrics/acoustic_v2.py`, existing objective replay and feature routines | Analytic tests, exact original scorer parity by version where evidence permits, explicit unavailable counts, independent reference comparisons; no weights change |
| 2 | Complete read-model coverage, dedup and provenance; existing archive/cache + read-only shard adapter if needed | Dataset-only coverage accounting, duplicate/variant fixtures, stable snapshot identity and reproducible manifest; legacy artifact links intact |
| 3 | Brief registry/adapter and profiles; use existing resolved config and GUI preference machinery | Exact effective brief mapping, migration/alias report, preserve native J and canonical overlays, old links continue working, new profiles don't require BEM |
| 4 | Exact decision-layer validation and UI integration; existing query/gui/server/static | Hard filters, loss directions, support policies, monotonicity, rank stability and explainability, profile compare, performance report, browser QA |
| 5 | Scientific ranking study and fidelity/evidence policies (CPU replay and reference measured datasets) | Rank disagreement casebook, held-out screen/verify comparison, source/distance stratification; recommend metrics/gates only where validated |
| 6 | Plan-only optimizer handoff WP4 of existing ADR, optional QD archive reconstruction | Reproducible config/seed export, compatibility/size-policy checks, unknowns, explicit compute request; no automatic execution |
| 7 | Owner-approved bounded physical verification and future objective promotion | Controlled paired meshes/frequencies/source study, print/measurement evidence, independently reviewed decision; preserve production defaults unless approved |

Parallelism after authorization: A owns metric semantics/tests; B archive/provenance/brief adapter; C decision layer/test design, GUI after contracts are agreed. Parent owns integration, shared schemas, documentation and git. Avoid simultaneous edits to the same shared modules; coordinate via notes and serial integration. Follow repository route names; do not blindly create paths named in this blueprint. Standard offline test command from current AGENTS, native/GPU separate categories only when authorized; do not weaken tests. No `gpu-clean` or process kills while another lane is active. New contract gap => report and stop that line, not improvised key. Update continuity/issues/index/code map per repo rules in approved commits only.

## 9. Acceptance matrix and experiments

| Test | Required evidence |
|---|---|
| Physical identity collision | Same design/physical ID but changed phase, grid, impedance, solver or curves preserves variants; same response aliases dedup safely |
| Legacy parity | Original registered objective and exact resolved config replay matches stored terms within existing approved numerical tolerance; incomplete/refused rows not labeled exact |
| No solver on query | Instrument or subprocess test: profile edits and rank/filter calls invoke no solve, mesh, native runtime or dataset writes |
| Analytic radiation | Isotropic, dipole, cardioid, asymmetric and detached-lobe patterns, missing crossings, rotated axes, seam/poles, nonuniform quadrature |
| Frequency coverage | Missing endpoints, interior gaps, duplicate/invalid f, unequal log spacing, censored width, threshold equality, no extrapolation |
| Loading | Known normalized z fixture; sign/unit mismatch refusal; sustained onset threshold/dwell; absent/not-reached distinct |
| Preference invariants | Dominance in declared losses, stable scores when adding irrelevant records, fixed tolerance, target vs min/max, correlated metric case, missing unranked, tie ordering |
| Comparability | Same-profile compare across original briefs; reject or visibly qualify different physical setup/fidelity/sampling; no unsupported phase/system score |
| Archive lifecycle | Source byte preservation, append/incomplete writes, invalidation after same-size edit, atomic failure/rollback, generation paging and export replay |
| Dataset-only ingest | Reconcile every source record as linked/new/excluded/conflict; no mutation, missing links honest, idempotence |
| GUI | Preset edit, deep link, back/refresh, unknown bucket, zero-match suggestions, compare plot support, manifest, slow/stale responses |
| Performance | Compare exact results and timing at fleet scale, baseline and memory, no new dependency absent benchmark |
| Optimizer handoff | Resolve actual config; verify family and knob mapping, objective/metric/size policy parity, no warm resume across changed objectives, explicit no-launch test |

Scientific validation protocol: sample stratified families (OSSE/R-OSSE, loading-oriented non-CD, compact/large, other supported forms, MEH separately), source/mounting, mesh/frequency tier, success/failure. Start with saved paired screen/verify records; report exact overlap and uncertainty rather than forcing grids equal by interpolation. Group by design to prevent leakage. Use fixed common profile comparisons and historically distinct use cases. Compare legacy J, corrected metrics, fixed profile rank and Pareto. Examine highest-disagreement and near-tie pairs, with actual curves. Validate off-axis spectral metrics against Princeton measured data or comparable public measured datasets, loading against analytic/known models, standard curves against reference implementations. External measured full speakers test calculation behavior, not prove HornFab horn preference. If new solves are required, submit a costed request, e.g. 6–12 representative geometries as a pilot with explicitly listed frequencies, angular grids, same-frequency mesh refinements and fixed-mesh frequency densification; number is proposed, not permission. Select designs before seeing results, declare tolerances from convergence evidence, repeat matched comparison and report failures. No production gate or weight change without demonstrated benefit and review. For acoustic superiority claims, eventual measured prototypes and appropriate controlled listening tests are necessary.

## 10. Report structure and sign-off

Return: one-page verdict; current implementation vs proposed delta; exhaustive brief inventory (CSV); version/usage map; evidence-graded metric registry; public source register with scope and opposing evidence; raw-data capabilities by cohort; identity and migration plan; method alternatives; exact file-level tickets with dependencies, ownership, tests, estimated resource needs and risk; reproducible CPU study; GUI acceptance; unresolved owner decisions; proposed next smallest commit. Include raw command output where repo requires it. For every statement distinguish observed (local bytes/code), documented (not rerun), inferred, proposed, unavailable. Label abstracts versus full papers, standards previews versus clauses. Do not manufacture numbers or repeat historical verification as new results. Stop if work overlaps active integration, requires contract edits or new compute authorization. Final recommendation should say what NOT to build and why.
