# HornFab | Geometry refinement: targeted research note for Opus

> **Advice, not an instruction.** Status checked 2026-12-26: [register](README.md).

2026-12-16 · Advisory material for the existing horn-design session, not a new implementation plan.

## What I want you to take from this
Continue your current horn development. Use the evidence below to decide whether to adjust your current parameterization, add a small deformation freedom, or leave it alone. Prioritize better actual horns per solve. Do not create a new platform, rewrite all families, undertake another large audit, or start a separate optimization campaign on the strength of this note. You have the freshest working context; challenge these suggestions and use only the parts that advance your present work.

## 1. Highest-value change: preserve the good body; give the throat independent authority
The current issue may be a combination of objective weighting and lack of geometric authority over loading. Today's local evidence makes the latter particularly plausible.

- P1 (088231143735, one-inch-scale reference): 322 × 211 × 187 mm; H 75–78°, V 48–52° through much of the useful midband to 10 kHz; H 62° at 12.7 kHz and 52° at 16 kHz. Normalized Re(z) at 830 Hz is 0.22.
- N04, +30 mm throat: Re(z) at 830 Hz rises to 0.60 (~2.7×); angles within ~3° through 10 kHz, but H at 12.7 kHz falls from 62° to 56° and resonance appears. The 45 mm extension and some pinch/extension combinations are resonant. These are recorded ideal-source solves, not physical measurements or universal design rules.
- Consider independent extension length, local area growth and smooth curvature at the entrance/body transition. Preserve the successful downstream body as much as possible. A slowly opening curved transformer is more interesting than a straight tube or arbitrary axial stretching. Keep the driver interface and its modeled wavefront conditions consistent; changing effective throat diameter changes HF behavior.
- For loading, look at broadband resistance AND reactance, not a high resistance peak. Under a real, compatible plane-wave normalization, Gamma=(z-1)/(z+1) and band-averaged |Gamma|² is a useful diagnostic, not automatically the correct real-driver optimization objective. Check 700–1000 Hz and the actual crossover region with denser frequency samples around suspicious peaks.
- Native pinch is not automatically desirable: on the present one-inch P1 derivatives, it has not fixed the top octave; some configurations narrow it further. Confirm actual signed wall slope and minimum width instead of accepting a knob named "pinch" as proof of a constriction.

External precedent: Marcel Batík's [Extended-Throat Waveguides](https://at-horns.eu/exar-story.html), December 2023, reports a ~100 mm conical adapter from a 1-inch driver to a 1.4-inch ATHEX opening, much higher simulated resistance near 700 Hz and measured LF efficiency gain with substantially retained original pattern. He explicitly notes unresolved driver interaction. [EXAR400](https://at-horns.eu/exar400.html) uses a cubic Bézier extension instead. These are hypotheses for our much smaller horn, not prescribed lengths or proof of safe crossover.

## 2. Make existing knobs earn their place
Local study: 1,873 solved sculpted_rosse_dir_v2p horns from 16 runs, analyzed with held-out runs. Reported R²: width/H near 1.2 kHz 0.87; side angle/midband H 0.80; V and diagonal angle/V 0.76; side angle/HF 0.64; flare q/loading-HF 0.62; flare timing/midband 0.59. Loading near 900 Hz barely moves under the historical body controls. These associations are not causal derivatives or transferable laws. Inspect the fit and units if acting on them.

The experimental rosse_lean_v3 already reduces this lineage to 10 knobs: w, h, a_h, a_v, flare_h, flare_v, q, waist, throat, front. It reproduces P1 to a reported maximum wall difference of 0.09 mm; 120 random geometry candidates reportedly passed. Do not build a competing lean family just because this note suggests simplification.

Important counterexample: front=1, which axially pulls corners back, caused H coverage ~92–138° in parts of 3–6 kHz. The desired top/bottom lead is not disproven; that implementation couples rim location to wall angles in a damaging way. Try changing diagonal meridian development or compensating angle/curvature while moving the rim, instead of squeezing the entire wall axially. A 755-horn archive study found working mouth height and top/bottom lead more informative than outer height for certain vertical metrics; that remains observational and family-limited.

Prioritize existing geometry Jacobian checks and a few matched perturbations near the current best parent. Lock inactive or redundant knobs locally; keep an escape route when switching parents or objectives. No universal "25 solves per knob" rule. If changing only one thing, add a demonstrably missing acoustic control rather than ten speculative shape controls.

## 3. Point-grid refinement: a useful option, already partly implemented
A point grid is the surface representation, NOT necessarily the optimizer's decision vector. Do not expose thousands of vertices to CMA or BO. Existing code:
- hornlab_search/design/generators/record_body.py: canonical_record_v2, digest-verified explicit points, quarter/half spans and searchable vertical timing/beak edits.
- hornlab_search/geometry/edits.py: smooth radial and axial record edits; existing validity checks.
- hornlab_search/geometry/sensitivity.py: point Jacobian, coupling, feasibility and feasible step analysis.
- hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py: G4, eight smooth H/V wall amplitudes alongside 13 body knobs.

G4 ran 27/260 evaluations (all valid, no refusals); the untouched seed F=0.68485 still beat the best modified F=0.77399. See G4_WALL_SEGMENT.md and runs/20261212T170210Z-screen-b615db. Incomplete, not a conclusive negative. It does not isolate the deformation variables because body knobs were searched too. Prior record edits/folds and localized bulges also have documented negatives. Avoid repeating them blindly.

If current analytic knobs cannot reach a desired shape, consider a small smooth parent-frozen residual deformation, using the existing record route. Concept: S(u,phi)=S_parent(u,phi)+sum a_i B_i(u,phi), where the basis uses longitudinal cubic splines or compact smooth bumps and low-order azimuthal modes (constant, cos 2phi, cos 4phi for bilateral symmetry; sin phi for upper/lower difference with x symmetry). Use signed radial/normal or axial displacement as appropriate. Start with only the few modes aimed at the observed defect; no mandated dimensionality. One particularly valuable mode is independent corner development, another is a distributed early-body/entry change. For rolled mouths use arc length or a material-coordinate chart rather than treating z as globally monotone.

Keep a zero-edit exact parent control; compare the actual solver-bound surface and outer shell, not only input points. Protect the driver ring and intended tangent, symmetry, continuous curvature, minimum clearance and nonintersecting surface. Do not silently change shell generation, source, mesher fitting, geometry hashes or fidelity. Respect owner direction: product-size and style preferences are soft costs; actual invalid geometry stays a hard failure. A legitimate pinch or rollover must not be rejected merely for violating a monotonic profile assumption appropriate to a different family.

The Roll V2–V4 construction already integrates wall slope/curvature. If you are working on that family, modifying a few tangent-angle/curvature controls (dtheta/ds=kappa; dz/ds=cos theta; dr/ds=sin theta) may be simpler and safer than a new generic spline operator. No need to implement both routes now.

## 4. Research that should inform the choice (not a reading assignment)
- [Morgans et al., EGO shape optimization of horn-loaded loudspeakers](https://digital.library.adelaide.edu.au/items/297012cf-65e8-4cb0-84a8-7ed4b08962be); [doctoral thesis](https://digital.library.adelaide.edu.au/items/df85ba4b-b3b4-420b-8dc5-e7167e9428be). Direct precedent for spline-based expensive acoustic shape search and surrogate optimization; supports limited smooth controls.
- [Kasolis, Wadbro & Berggren 2012, fixed-mesh curvature-parameterized horn optimization](https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf). Curvature controls can regularize shape and avoid ragged walls; study is axisymmetric, not proof for 3D asymmetric horns.
- [Gu, You & Shen 2025, rectangular horn optimization](https://doi.org/10.1121/10.0039253). Joint efficiency, directional objectives and smoothness; independent H/V targets supported. No universal weights or optimal coefficient count.
- [Dong et al. 2021, multimodal loading/directivity](https://pubmed.ncbi.nlm.nih.gov/33765791/). Supports investigating the trade-off directly rather than declaring loading and CD mutually exclusive.
- [Xiao et al. 2023, installed horn impedance matching](https://doi.org/10.1016/j.apacoust.2023.109619) and [Gu et al. 2026, installed directivity optimization](https://aes.org/publications/elibrary/elibrary-page/?id=23139). Mounting matters. Do not equate a standalone improvement with a better loudspeaker.
- [Keele, US4308932A](https://patents.google.com/patent/US4308932A/en). Distinct H/V contour construction and connecting transition; useful geometric precedent, empirical equations not universal bounds.
- [Schmidt et al. 2016, large-scale 3D horn optimization](https://doi.org/10.1137/15M1021131). 1,762 shape variables were made feasible by a specialized large-scale gradient approach. This is NOT a recommendation to implement adjoints or large-dimensional search now.

External abstracts, indexed papers and designer technical notes establish the method classes, not performance guarantees; the above are a targeted selection, not a new systematic literature review.

## 5. Where to look locally and what to decide
Read only the relevant sections of docs/knowledge/typologies/lean_parameters.md, wide_horn_design_rules.md, throat_constriction.md and docs/knowledge/GEOMETRY_LOG.md. Today's detailed work: docs/evidence/reference_speaker_2026-12-14/HANDOFF_2026-12-16.md and scripts/proven_family.py, knob_value.py, archive_learn.py in that evidence directory. G4: docs/evidence/campaign_rev6_2026-12-12/science/G4_PREREG.md and G4_WALL_SEGMENT.md. Existing geometry and source identity rules apply.

For your current horn: identify the biggest real acoustic defect, choose the smallest change with a plausible mechanism, preserve a matched parent control, and compare on identical source, frequency grid, mesh and objective. Prefer targeted single-solve variants before expanding a search. Verify actual complex loading and angular performance, not just a scalar J. Do not compare v50/v60 or 20/30-point screening scores directly. If needed, verify through 16 kHz and evaluate the installed system separately.

Use this note as optional engineering guidance. If your current implementation already does these things, simply continue it. If a small change is justified, make it within your existing authorization and report what it actually improved. No new queue, broad implementation roadmap, dependency, or refactor is requested.

Audit scope: local checkout at 47504cb2 earlier today, relevant current working files and recorded results, not a full re-audit of every branch. No new acoustic solves or independent replication of archive statistics. The deformation basis is a proposal, not a proven HornFab improvement. The current agent should reconcile with fresher results before using any recommendation.
