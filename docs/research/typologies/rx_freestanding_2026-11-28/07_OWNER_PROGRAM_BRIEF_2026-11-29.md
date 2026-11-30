# Owner program brief, 2026-11-29: native BLD landscape development and controlled optimization

**Status: governing owner brief for the directional-sculpt lane (verbatim, as supplied 2026-11-29 00:22 EST).** The implementation mapping is [docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md](../../../plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md). Where this brief and older lane documents disagree, this brief wins, except for owner corrections it does not mention (round driver interface; the V feature on the RX target is an outward relief).

---

# Native BLD Landscape Development and Controlled Optimization

## 1. Geometry direction

Rather than continuing to build increasingly complicated localized modifications on E6, investigate directly developing the verified native BLD profile into a landscape-oriented horn using our existing per-azimuth R-OSSE laws, independent H/V/diagonal profiles, superellipse aperture and driver-entry adaptation.

Preserve the characteristic BLD constriction, continuous orthogonal expansion and rounded throat geometry while independently developing the body toward our intended 80° horizontal by 50° vertical coverage.

Generate progressive landscape adaptations of the actual BLD recipe. Include both native rollback and our existing independent return. Compare the entire surfaces against the original BLD, E6, the latest photo-inspired variants and the older successful sculpted R-OSSE designs.

Reuse existing infrastructure. Do not reverse-engineer the STL again, invent another unrelated generator, or simply stretch the STL. Investigate whether the existing native parameters already provide the geometry authority we need.

## 2. Establish multiple parent geometries

Do not conduct the entire investigation on a single E6-derived body.

Select representative seeds from:

- The verified native BLD recipe adapted to landscape proportions.
- E6 and its strongest recent derivatives.
- The older acoustically successful sculpted R-OSSE family.
- A promising compact constant-directivity horn from our existing favorites.
- A slower-flaring or otherwise geometrically distinct parent.

Inspect existing acoustic evidence before selecting seeds. Where possible, include both relatively compact and larger horns to establish whether the effectiveness of sculpting depends on the overall body.

Preserve an unchanged acoustic baseline for every parent.

## 3. Controlled parameter-authority studies

Before releasing all geometry parameters to an optimizer, conduct focused experiments with major geometry parameters locked.

Investigate the following mechanisms independently and then in selected combinations:

| Mechanism | Experimental variables |
|---|---|
| Constriction depth | Minimum radius relative to source radius |
| Axial waist location | Distance from the driver to maximum constriction |
| Pinch roundedness | Longitudinal and circumferential curvature independently |
| Longitudinal ridge extent | How far the sculpting influences the body toward the mouth |
| Angular width | Circumferential extent of each ridge or depression |
| Twofold sculpting | Opposing horizontal or vertical constrictions |
| Fourfold sculpting | Four circumferential ridges or constrictions, including rotated configurations |
| Orthogonal expansion | Compensating outward flare and relief |
| Diagonal compensation | Independent intermediate meridian development |
| Section area | Natural versus controlled area progression |
| Horn proportions | Width, height, depth and aspect ratio |
| Mouth termination | Native rollback versus independently shaped return |

Treat twofold and fourfold geometry as angular symmetry mechanisms, not assumptions about acoustic modal behavior.

For ridge extent, explicitly investigate geometry whose influence is primarily near the throat, extends into the middle of the horn, continues through most of the body, or remains visible almost to the mouth.

Measure actual geometric influence rather than assuming a parameter's nominal value represents its realized effect.

## 4. Progressive constrained optimization

Structure the optimization campaigns so that we can attribute acoustic changes to meaningful geometric mechanisms.

### Campaign A: Throat sculpting

Lock the parent body, envelope, source interface and termination wherever mathematically possible.

Release only constriction depth, waist location and roundedness.

### Campaign B: Ridge development

Use promising results from Campaign A. Lock the waist dimensions and major body parameters.

Release ridge extent, angular width and downstream recovery.

### Campaign C: Angular topology

Compare twofold and fourfold sculpting, including different orientations, with comparable constriction severity and section area where feasible.

Investigate whether diagonal compensation improves the resulting full-sphere radiation.

### Campaign D: Body interaction

Hold promising sculpting recipes constant while varying horn width, height, depth, aspect ratio and native flare characteristics.

Determine whether the same sculpting mechanism behaves differently on shallow, deep, compact and larger horns.

### Campaign E: Joint refinement

Release a small number of influential body and sculpting parameters together, informed by the previous campaigns.

Do not begin with an unrestricted high-dimensional CMA search.

Use multiple geometric starting seeds and, where compute permits, independent optimizer random seeds. Keep comparable evaluation budgets across competing mechanisms. Begin with deterministic sensitivity experiments or space-filling samples, followed by short focused CMA-ES or suitable BO campaigns.

Use existing optimizer infrastructure and review results in small tranches before expanding the budget.

## 5. Separate geometry effects from area and size effects

A deeper pinch may change total passage area, loading, effective throat dimensions and modal behavior simultaneously.

Where feasible, construct comparisons that preserve:

- Overall outer envelope.
- Active aperture dimensions.
- Source geometry.
- Total section-area progression.
- Waist depth and location.
- Mouth termination.

These are different experimental controls and may not all be achievable simultaneously. Clearly disclose any compensation or remaining confounding variables.

Include both naturally evolving and area-matched variants so that we can distinguish the effects of cross-sectional shape from the effects of overall expansion.

## 6. Acoustic evaluation

Evaluate the complete acoustic consequences of sculpting, including:

- Low-frequency loading and usable crossover behavior.
- Complex throat impedance and reflection diagnostics.
- Horizontal, vertical and intermediate-plane coverage.
- Full-sphere radiation and directivity index.
- Off-axis smoothness and detached lobes.
- Frequency-dependent pattern stability.
- Internal wavefront development and higher-order mode indicators.
- High-frequency behavior through 12–16 kHz on appropriately converged meshes.

Use the existing V11 objective for comparable screening, but do not rely exclusively on scalar J.

Retain complex pressure traces and use the existing report-only diagnostic infrastructure. Establish whether improvements exceed numerical uncertainty before making strong attribution claims.

## 7. Build a persistent geometry-to-acoustics evidence ledger

The long-term deliverable is not simply a winning horn. It is reusable knowledge about how these sculpting mechanisms behave.

Create a machine-readable experiment ledger containing:

- Parent design and baseline identity.
- Geometry mechanism and parameter values.
- Locked and free parameters.
- Realized geometry descriptors.
- Optimizer settings, starting seed and evaluation budget.
- Mesh, source, solver and scoring identities.
- Acoustic metrics and changes relative to the matched parent.
- Numerical uncertainty and convergence status.
- Geometry refusals and failed acoustic experiments.
- Interactions between sculpting parameters.
- Relevant renders, polar data and complex field artifacts.

Record unfavorable results as carefully as favorable ones.

Develop sensitivity plots, parameter-interaction plots, baseline-relative performance maps and Pareto comparisons. Normalize the geometric descriptors by throat diameter or horn depth where appropriate so that findings can be compared across different horn sizes.

Use the resulting evidence to distinguish:

1. Mechanisms that consistently improve performance across multiple parents.
2. Mechanisms that work only with particular horn geometries.
3. Parameters with negligible acoustic authority.
4. Parameters that interact strongly and should be optimized together.
5. Geometric modifications that introduce loading, reflection, directivity or manufacturability problems.

## 8. Eventual integration

Use the evidence ledger to recommend how these mechanisms should become reusable capabilities within our existing horn families.

Determine whether the strongest approach is native per-azimuth R-OSSE parameterization, a transferable directional sculpting operator, an independently controlled area-and-shape representation, or a combination.

Avoid exposing redundant or poorly identifiable optimizer parameters. Derive sensible initial seeds, bounds, parameter relationships and geometry constraints from actual experiments.

Preserve historical geometry identities and existing scoring contracts. Respect active GPU jobs and repository ownership.

The goal is to develop a reusable, evidence-backed understanding of directional horn sculpting that can improve our entire geometry and optimization ecosystem, rather than endlessly hand-tuning one particular horn.
