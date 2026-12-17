# HORNFAB — SENIOR ARCHITECTURE ADDENDUM
## Woofer-Conditioned Horn Geometry Optimization and Rev 5.5 Integration

### 1. Assignment and authority

Act as the senior acoustic engineering, applied mathematics and software architecture lead. Integrate the following research direction into the current HornFab master implementation plan, including Rev 5.5, the scientific intelligence program, existing optimization infrastructure, home hi-fi geometry campaigns and ongoing horn/woofer integration work.

This is an architectural amendment for independent review and adjudication, not an instruction to blindly implement another subsystem.

Determine which existing work packages should be amended, which infrastructure should be shared, and which activities deserve an independent implementation lane. Challenge the recommendations below where existing code, scientific evidence or computational economics support a better approach.

Design the architecture holistically before dispatching parallel implementation orchestrators. Avoid duplicating infrastructure, unnecessarily expanding scope, interrupting productive GPU campaigns or introducing competing implementations of the same mathematics.

The ultimate objective remains discovering exceptional, physically realizable loudspeakers, not developing increasingly sophisticated optimization machinery for its own sake.

---

## 2. Strategic change: optimize loudspeakers through horn geometry

HornFab currently addresses three distinct problems, only two of which are substantially implemented:

1. **Standalone horn optimization:** Change horn geometry and score its individual acoustic characteristics.
2. **System matching:** Select existing horns and optimize their woofer, cabinet, placement and crossover configurations.
3. **Woofer-conditioned geometry optimization (WCGO):** Fix a woofer and reference cabinet, then evolve horn geometry using the combined loudspeaker's acoustic response as the optimization feedback.

The third capability is the proposed research and implementation direction.

For product-oriented home hi-fi development, the best standalone horn is not necessarily the horn that produces the best complete loudspeaker.

An optimizer that rewards increasingly narrow vertical dispersion at low frequencies may inadvertently produce taller horns, increase driver-center spacing and worsen vertical crossover interference. Similarly, enforcing early constant directivity can penalize horns whose naturally widening low-frequency patterns would integrate more effectively with a conventional woofer.

The optimizer should be capable of discovering these trade-offs directly rather than relying exclusively on predefined standalone horn coverage targets.

Retain standalone optimization for general-purpose acoustic discovery, typology research, reusable horn libraries and comparative geometry studies. Add system-conditioned optimization as a complementary capability rather than replacing the existing program.

---

## 3. Verified repository evidence and existing infrastructure

A read-only local audit was conducted against commit `1118023c`, branch `task/rev55-sci-2026-12-11`. Revalidate these findings against current HEAD and active worktrees before implementation.

| Existing component | Relevance |
|---|---|
| `hornlab_search/search/evaluate.py:1782–1802` | Canonical conventional horn evaluation currently scores the standalone horn response. |
| `hornlab_search/search/cma.py:1042,1216` | CMA consumes the objective returned by the canonical evaluator. |
| `hornlab_search/system/optimize.py:200–429` | Fixed-horn CPU screening; explicitly refuses unsupported coherent-system claims. |
| `hornlab_search/system/combine.py:78–165` | Existing coherent complex-pressure summation and DSP recombination. |
| `hornlab_search/system/crossover_study.py` | Existing crossover studies, system response analysis and DSP evaluation. |
| `hornlab_search/system/angular_match.py` | Angular level mismatch, spectral slope mismatch and main-lobe transition measurements. |
| `hornlab_search/system/score.py` | System feasibility, independent performance axes and Pareto reporting. |
| `hornlab_search/explorer/target_profile.py` | Woofer-informed horn coverage target compilation. |
| `hornlab_search/system/placement/` | Physical placement, clearance and feasibility infrastructure. |
| `hornlab_search/system/calibration.py` | Source-basis calibration and compatibility. |
| `tools/system/two_way_library.py` | Installed assembly generation and independent horn, cone and port excitation fields. |
| `hornlab_search/search/evaluate.py:1568–1673` | Existing MEH solve, acoustic-network synthesis and combined-response scoring precedent. |

The MEH architecture is especially relevant as an existing example of system synthesis participating directly in geometry optimization. Investigate whether its architectural pattern can be generalized without importing MEH-specific acoustic assumptions.

Mandatory internal research references:

- `docs/evidence/sys_block_2026-12-11/PLAN.md`
- `docs/evidence/sys_block_2026-12-11/PREREGISTRATION.md`
- `docs/evidence/sys_block_2026-12-11/CONTRADICTIONS.md`
- `docs/evidence/woofer_matched_directivity_2026-12-02/08_SENIOR_ADJUDICATION.md`
- `docs/evidence/home_next_2026-12-09/SNAPSHOT.md`
- `docs/handoffs/HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01.md`
- Existing Rev 5.5 architecture, scientific intelligence plans, acoustic integrity contracts, broadband solver research and current campaign manifests.

The December 11 system research plan explicitly identifies the absence of an authorized system objective, validated merit function and complete motor/box termination model.

Do not interpret the existence of system analysis modules as proof that system-conditioned geometry optimization is already operational.

---

## 4. Scientific and mathematical foundation

### 4.1 Coherent system evaluation

The relevant acoustic quantity is the complex sum of the independently excited source fields:

\[
P_{\mathrm{sys}}(f,\Omega;\mathbf{x},\mathbf{q})
=
\sum_i H_i(f,\Omega;\mathbf{x})G_i(f;\mathbf{q})
\]

Where:

- \(H_i\) is the physical acoustic transfer function of a source.
- \(\mathbf{x}\) contains geometry and placement parameters.
- \(\mathbf{q}\) contains crossover, gain, delay and EQ parameters.
- \(\Omega\) represents observation direction.

The proposed nested optimization is:

\[
\min_{\mathbf{x}}\left[
\min_{\mathbf{q}\in Q}
J_{\mathrm{system}}(\mathbf{x},\mathbf{q})
\right]
\]

The outer loop evaluates physical geometry. The inner loop optimizes permitted electrical/DSP settings using stored complex fields without invoking BEM again.

Investigate deterministic bounded optimization, vectorized crossover sweeps, least-squares initialization and other efficient inner-loop methods before choosing another optimization dependency.

CMA-ES, BoTorch, TuRBO and quality-diversity methods should consume the same validated evaluator contract rather than implementing independent acoustic calculations.

### 4.2 A fixed woofer is not necessarily a fixed installed radiation field

Changing the horn changes exterior scattering, cabinet diffraction, relative source placement and potentially mutual acoustic impedance.

A cached woofer response is acceptable as a declared screening approximation. It is not automatically a physically invariant high-fidelity installed response.

Preserve distinctions between:

- Magnitude-only angular matching.
- Approximate coherent synthesis of independently modeled sources.
- Installed exterior multi-excitation BEM.
- Coupled real-driver and enclosure modeling.
- Physical measurement.

Require compatible phase convention, source units, frequency grid, coordinate system, observation distance and calibration basis.

Never sum SPL magnitudes as a substitute for coherent pressure summation. Never apply propagation phase twice.

### 4.3 Driver spacing and directivity

For ideal equal-amplitude, phase-aligned point sources, the first cancellation angle satisfies:

\[
\sin\theta_{\mathrm{null}}=\frac{c}{2df}
\]

This is a useful geometry-screening oracle, not a substitute for installed acoustic fields.

At 900 Hz, 350 mm center spacing produces an ideal first null around 33°. Increasing horn height to improve standalone vertical control may bring interference closer to the intended listening region.

Permit the optimizer to discover whether compact vertical geometry, asymmetric lower-mouth shaping, progressive directivity and alternative crossover slopes improve actual system radiation.

Do not impose an artificial hard preference for the lowest possible crossover. Loading onset, pattern-control onset and viable system crossover remain separate physical quantities.

### 4.4 External research grounding

Review and reconcile the following established research directions with HornFab's implementation:

- Floyd Toole, *Loudspeakers and Rooms for Sound Reproduction: A Scientific Review*, AES, 2006. Comprehensive spatial radiation measurements and their relationship to perceived loudspeaker quality.
- Vanderkooy and Lipshitz, *Power Response of Loudspeakers with Noncoincident Drivers*, JAES. Driver separation, crossover topology and radiated acoustic power.
- QSC/Balistreri multiphysics loudspeaker development, 2015. Iterative waveguide, woofer placement, flange and crossover development.
- Shaiek and Boucher, 2010. Joint frequency-response and directional optimization through complex crossover weights.
- Catalá Iborra, AES, 2020. Listening-window-oriented crossover alignment.
- Sridhar, Tylka and Choueiri, *Generalized Metrics for Constant Directivity*, 2019. Complementary directivity measurements beyond beamwidth and DI variance.
- Dong, Doc and Félix, JASA, 2024. Finite-enclosure influence on horn radiation and directivity.
- Gu, You and Shen, *Multimodal-based shape optimization of rectangular horns for improved radiation efficiency and directivity control*, JASA, 2025. DOI: https://doi.org/10.1121/10.0039253
- Related 2026 Gu/You/Shen mounted-horn optimization research.
- JBL M2 and Image Control Waveguide engineering, QSC Directivity Matched Transition, Genelec Directivity Control Waveguide.
- VituixCAD and Boundary Lab methodologies for phase-correct multi-source loudspeaker evaluation.
- ANSI/CTA-2034-B, IEC 60268-21, AES56 and relevant Klippel large-signal measurement methods.

Useful reference locations:

- https://3d3a.princeton.edu/publications/generalized-metrics-constant-directivity
- https://github.com/JWSound/boundary-lab
- https://webstore.iec.ch/en/publication/28687
- https://aes.org/standards/AES75/
- https://botorch.org/docs/tutorials/multi_fidelity_bo

The preceding HornFab research also examined specialist diyAudio discussions supporting gradual low-frequency waveguide widening and directivity matching. Treat these as experimental hypotheses, not controlled scientific proof.

Verify bibliographic details and primary-source applicability before elevating these references into canonical knowledge contracts.

---

## 5. Proposed system evaluation architecture

Reuse the existing physical-response, metric, provenance, replay and optimization layers wherever possible.

Separate four identities:

1. Physical geometry and acoustic solve.
2. Source calibration and installation context.
3. DSP/crossover configuration.
4. System evaluation specification and objective identity.

A physical solve should be reusable under multiple compatible DSP settings and scoring briefs.

A system-conditioned score must not silently replace an existing horn J or enter a standalone BoTorch training cohort.

Start with independent, physically interpretable system performance axes:

- Listening-window spectral smoothness.
- Horizontal radiation continuity.
- Vertical crossover cancellation, including raw rather than exclusively masked responses.
- Off-axis spectral consistency.
- Main-lobe integrity and secondary radiation lobes.
- Full-sphere sound power and directivity continuity where supported.
- Early-reflections response and predicted in-room response where supported.
- Sensitivity and equalization requirements.
- Driver protection, acoustic loading and available headroom.
- Physical placement, clearance and manufacturing feasibility.

Avoid double-penalizing standalone horn characteristics that are successfully compensated by the woofer or combined system response.

Avoid an arbitrary new production J. Establish metric validity, tolerances, uncertainty and useful discrimination first. Where a scalar research merit function is necessary for CMA or another optimizer, explicitly version it and retain its constituent physical axes.

Prevent degenerate optimization solutions such as excessive EQ, effectively muting a source, unphysical delay compensation, unsafe crossover settings or narrow on-axis improvements that worsen the surrounding radiation field.

---

## 6. Computational strategy and fidelity hierarchy

The existing 22 installed exterior BEM cases required approximately 10,203.5 seconds total at the recorded EPW=6 configuration, or 7.7 minutes per case.

A naive 1,000-evaluation installed-system search would therefore require approximately 129 GPU hours before additional geometry construction, convergence testing and verification. Higher-fidelity cases may be substantially more expensive.

Do not start there.

Investigate the following hierarchy:

| Tier | Evaluation | Intended role |
|---|---|---|
| T0 | Geometry, driver-spacing and piston-pattern screening | Cheap feasibility and diagnostic screening |
| T1 | Standalone complex horn response plus cached compatible woofer response, placement and CPU crossover synthesis | Approximate system-conditioned geometry exploration |
| T2 | Validated installed-response corrections, reduced-order modeling or targeted crossover-band assembly solves | Intermediate-fidelity discrimination |
| T3 | Installed multi-excitation BEM and coherent recombination | Calibration and finalist verification |
| T4 | Coupled driver/cabinet modeling and physical measurement | Product validation |

Investigate shared-matrix multiple-RHS solves, existing fused-CUDA infrastructure, adaptive frequency grids, crossover-band mesh specialization, modal/reduced-order modeling and acoustic-response caching.

Do not build a new surrogate simply because one could theoretically be useful. Establish whether the cheaper model preserves actionable installed-system rankings first.

The existing 22 cases provide an initial paired evidence set, not a sufficient dataset to train and validate a broadly generalized correction model without further investigation.

Evaluate leave-one-horn-family-out performance, ranking agreement, finalist recall, crossover-null prediction and uncertainty. Prevent training leakage from related geometry descendants or the same horn appearing with multiple woofers.

This program should become a practical use case for the broader Rev 5.5 scientific intelligence architecture, particularly multi-fidelity modeling, sensitivity analysis, active learning and persistent optimization lineage.

---

## 7. Existing evidence and critical unresolved issues

The December 2 archive adjudication established that only approximately 325 unique horns were eligible for its particular 900 Hz angular-matching study. Dominant historical frequency grids were too coarse for reliable fine-grained crossover discrimination.

Do not equate total archived evaluations with phase-compatible, crossover-ready system training observations.

The 22 installed cases provide evidence that several apparently strong standalone horns produce substantial off-axis cancellation around 900 Hz.

Relevant examples with 12-inch woofer configurations:

| Horn | Installed spacing | Reported deepest vertical dip |
|---|---:|---:|
| FAV-009 | 349 mm | −25.3 dB |
| FAV-011 | 362 mm | −24.1 dB |
| FAV-007 | 366 mm | −30.0 dB |
| FAV-006 | 397 mm | −32.4 dB |
| FAV-001 | 415 mm | −29.5 dB |

These are idealized installed-response results, not physical loudspeaker measurements.

Additional unresolved issues include:

- Mixed-EPW horn/cabinet meshes and deferred same-geometry convergence checks.
- Lack of complete motor termination, cone breakup and interior cabinet physics in the exterior library.
- Source-basis compatibility and absolute SPL limitations.
- Physical placement and clearance admissibility.
- Sparse-frequency crossover refusals.
- Insufficient validation of magnitude-only matching as a predictor of coherent system quality.
- Potentially misleading masked cancellation metrics.
- No established admissible system winner under the previously documented contracts.

Reconcile subsequent work before creating duplicate tasks. Maintain existing refusal policies and confidence boundaries.

---

## 8. Recommended experimental design

Begin with a constrained two-way home hi-fi experiment rather than attempting universal system optimization.

Initial proposed reference:

- FaitalPRO HF1440 compression driver.
- FaitalPRO 12PR320 woofer, subject to actual model-data eligibility.
- Secondary 10-inch comparison; later 15-inch comparison.
- Preferred horn envelope approximately 500 × 390 × 300 mm, or current approved Home500 equivalent.
- Nominal high-band coverage approximately 80° H × 50° V.
- Crossover exploration approximately 700–1,200 Hz, with actual driver protection and loading constraints.
- LR4 baseline and LR8 comparison.
- Primary listening region approximately ±30° H and ±10° V.
- Extended coverage and reflection-region evaluation.
- Full intended horn passband verification, not just the crossover band.

Do not silently overwrite current approved home briefs with these proposed experimental values.

Compare four matched experimental arms:

A. Existing standalone horn objective.

B. Existing woofer-informed adaptive coverage objective.

C. Fixed woofer and fixed crossover, with geometry optimized against coherent combined response.

D. Fixed woofer, with nested crossover optimization inside geometry optimization.

This comparison is essential to establish whether full system-conditioned optimization adds meaningful value beyond the simpler adaptive coverage approach already available.

Initially use a few diverse, well-documented parents from OSSE/R-OSSE, CROWE, Klangfilm, Le Cléac'h and hybrid families. Avoid immediately multiplying every experimental arm across every typology.

Consider re-ranking historically rejected or lower-scoring horns that exhibit:

- Progressive low-frequency pattern widening.
- Compact vertical dimensions.
- Strong loading but imperfect standalone CD behavior.
- Unusual mouth termination or asymmetric geometry.
- Potentially favorable acoustic-center placement.

Include our existing preferred geometries and diverse quality-discovery archive, not merely current minimum-J winners.

Preserve geometry lineage, source evidence and comparable physical metrics.

---

## 9. Integration with the master program and parallel orchestrators

Recommended architecture: one senior design authority, two coordinated implementation orchestrators and one GPU scheduling authority.

### Senior architect: Opus extended thinking

Own the integrated architecture and mathematical contracts.

Review Rev 5.5 in full, adjudicate this addendum against current plans and establish the interface boundaries, evidence gates, implementation ownership and scheduling dependencies.

Resolve shared design decisions once, particularly evaluation contracts, response storage, fidelity identities, scoring, training eligibility and replay.

Do not require Opus to perform routine implementation, repository inventory or every regression test. Delegate bounded execution to appropriately capable agents.

### Orchestrator A: Acoustic and product-system development

Suggested ownership:

- Existing home hi-fi and compact horn programs.
- Woofer-conditioned geometry optimization.
- System synthesis, calibration and placement.
- Crossover optimization and system metrics.
- Installed-response verification.
- Product-oriented acoustic experiments.

### Orchestrator B: Scientific intelligence and optimization infrastructure

Suggested ownership:

- Existing Rev 5.5 scientific intelligence implementation.
- CMA, BoTorch, TuRBO and quality-diversity improvements.
- Persistent search lineage and historical-data reuse.
- Sensitivity analysis and equation discovery.
- Surrogate and multi-fidelity evaluation.
- Solver acceleration and computational economics.
- Geometry-discovery infrastructure and hybrid parameterization.

These ownership assignments are proposals. Reconcile them with the actual current orchestrator responsibilities rather than mechanically reorganizing active work.

### Shared integration rules

- One canonical physical evaluator and shared response contracts.
- Explicit ownership of shared modules.
- Isolated worktrees or equivalent concurrency protection.
- Shared research and evidence registry.
- No competing changes to canonical objective dispatch or cache identity.
- No parallel GPU queues competing for the same hardware.
- Independent integration and scientific verification.
- Preserve current active campaigns unless an established correctness issue requires intervention.

Allow both orchestrators to proceed concurrently on CPU-only work, analytical tests, archive replay and isolated implementation.

Use a single GPU scheduler to allocate expensive solves according to scientific value, readiness and measured computational cost.

Woofer-conditioned optimization should be a **separate gated research and implementation lane inside the unified master architecture**, not a separate software platform.

---

## 10. Implementation sequencing

### WCGO-0: Reconciliation and evidence census

- Verify current repository capabilities, active lanes and implementation ownership.
- Inventory compatible historical complex responses and installed cases.
- Audit source calibration, frequency support and geometry identity.
- Reuse the existing December system research program.
- Establish what is actually missing.

### WCGO-1: CPU-only physics and replay

- Reproduce existing coherent system studies.
- Establish analytical pressure-summation and interference oracles.
- Evaluate approximate standalone-plus-woofer synthesis against installed evidence.
- Quantify rank agreement and failure modes.
- Test whether previously rejected standalone horns become promising system candidates.

### WCGO-2: Research evaluator and inner-loop DSP

- Implement the smallest compatible system-conditioned evaluator.
- Reuse existing calibration, placement, crossover and metric functions.
- Add deterministic bounded crossover optimization.
- Establish explicit score, response and training-cohort identities.
- Demonstrate replay and cache correctness without production objective changes.

### WCGO-3: Controlled geometry optimization

- Connect the validated research evaluator to the existing geometry proposal and evaluation loop.
- Compare standalone, adaptive-target and true system-conditioned optimization.
- Use matched initial conditions, seeds, solve budgets and wall-clock reporting.
- Establish whether the system-aware approach discovers materially different and better geometries.

### WCGO-4: Installed validation and broader discovery

- Verify selected finalists and failure cases with installed BEM.
- Investigate robust performance under placement, driver and crossover variation.
- Expand to additional horn families and woofer configurations only after useful discrimination is established.
- Prepare physical prototype and measurement recommendations.

Work packages should have explicit readiness, stop, promotion and rejection criteria.

---

## 11. Required acceptance criteria

At minimum, demonstrate that:

1. Existing standalone horn scores, historical results and solver identities remain intact.
2. Compatible saved complex responses can be reused without unnecessary acoustic solves.
3. DSP changes do not invoke BEM when the physical configuration remains unchanged.
4. Changing the fixed woofer or installation context produces physically explainable differences in candidate geometry rankings.
5. Combined-system optimization rejects pathological DSP solutions and unsupported acoustic claims.
6. Approximate system evaluations predict installed-system performance sufficiently well for their intended search role.
7. System-conditioned optimization provides incremental value over existing woofer-informed coverage profiles.
8. Improvements survive independent, higher-fidelity verification and exceed relevant numerical uncertainty.
9. Improvements are reported per verified acoustic result, GPU solve and compute-hour.
10. New research knowledge is captured in existing Design Intelligence, lineage and evidence infrastructure.

Do not promote the method simply because the optimizer converges, produces visually attractive horns or reports improved research J.

---

## 12. Required senior-agent deliverable

Produce an integrated amendment or successor to the existing master plan, not another disconnected architecture document.

The deliverable should include:

- Independent architectural verdict and alternatives considered.
- Reconciliation of existing capabilities and active work.
- Specific amendments to current Rev 5.5 work packages.
- Shared interfaces, mathematical contracts and data identities.
- Explicit orchestrator ownership and concurrency boundaries.
- Dependency graph and prioritized implementation assignments.
- CPU-only work that can proceed immediately.
- Minimal discriminating GPU experiments and authorization gates.
- Acceptance criteria, benchmark protocols and regression tests.
- Proposed GPU campaign changes, if justified by readiness and expected scientific value.
- Remaining uncertainties and decisions requiring owner approval.

Identify which recommendations in this addendum are redundant, incorrect, premature or superseded by newer implementation work. Prefer existing infrastructure and simpler scientifically adequate solutions.

The proposed experimental parameters, fidelity hierarchy and orchestrator assignments are recommendations, not verified optimal decisions. The underlying repository audit was static, and the attached scientific research does not establish that the proposed system-conditioned method will outperform current optimization.

The central research question is whether HornFab can discover materially better horn geometries by optimizing the complete loudspeaker's radiation rather than the standalone horn's acoustic characteristics.

Design the integrated program to answer that question efficiently, rigorously and with minimal disruption to existing progress.
