# HornFab | RX-inspired free-standing directional sculpt program
**Owner update: 2026-11-28. Superseding execution brief for Claude Opus.**

## Mission
Develop an original free-standing, rolled/rounded-termination directional waveguide inspired by the AudioHorn RX-Shape, with the continuous sculpting visible in the owner's reference photograph. The primary product is an independently printable horn sitting above a woofer cabinet, not a flange-dependent horn or an infinite-baffle simulation. The scientific objective is a coherent three-dimensional radiation pattern with useful loading and controlled H/V dispersion, not a visually impressive hourglass or a flat pair of principal-plane curves. Do not claim commercial CAD fidelity or brand equivalence.

**Read in this order:**
1. This file (takes precedence where there is conflict).
2. `02_AUDIOHORN_RX_AND_CROSS_WAVEFRONT_RESEARCH.md` (primary source review and independent literature).
3. `01_ORIGINAL_V2_IMPLEMENTATION.md` (preserved prior full technical brief, local findings, equations, regression requirements and images).
4. `03_FIELD_DIAGNOSTICS_AND_EXPERIMENT_MATRIX.md` (mandatory new field/polar/termination evidence and experimental plan).
5. `04_SOURCE_REGISTER.md` (linked source catalog with confidence/limitations).

## Non-negotiable product direction
- Primary visual reference for complete product: https://audiohorn.net/horn/rx-shape/ (open front and rear photos; compare their actual rounded lips). The supplied owner photo remains the interior directional-surface reference, not a requirement to copy its flange or orange trim. See both included images in `references/`.
- Primary numerical reference for 36 mm work: RX34, published external 416 W × 290 H × 207 D mm, HF1440 listed, crossover recommendation 750 Hz. These are reference dimensions, not verified acoustic limits or a constraint on all discovery. RX25 and RX28 are separate 1-inch comparators; do not scale their performance to a 36 mm driver. Preserve X34/X40 lanes from the prior brief as baffle/compact reference comparisons, NOT the primary final form.
- Model the complete air-facing inner wall, rounded termination, exposed return/rear shell, source cap and mounting interface in an exterior/free-space BEM model. No infinite rigid baffle, invisible fictitious baffle, or unfinished cut-off rim in the primary lane. A separate cabinet-top model is required before complete-system claims. Retain physically meaningful mounting details, not gratuitous aesthetic hardware.
- Generate the constricted throat, downstream meridians, diagonal transitions and mouth as a coherent continuous shape. No compact bump with fixed downstream parent as the only implementation. No arbitrary cross-shaped surface as a proxy for suppressing a cross-shaped radiation pattern. Include both actual true-contraction and no-contraction variants.
- Cross-wavefront syndrome (CWS) is AudioHorn's name for a proposed failure mechanism; translate it into measurable oblique-sector spectral/pattern degradation, modal coupling, field phase and magnitude, and radiated power. Do not treat the vendor's name or perceptual explanations as a validated standard or proof of mechanism.
- Default experimental brief: use common 80H × 50V home HF1440 reference identity from current local repo (confirm current v11 definitions and any fixes); also evaluate alternative frequency-dependent corridors and measured woofer matching as diagnostics. Loading onset, coverage onset and crossover are distinct. Do not register a new production objective just to force attractive results.

## Immediate work sequence and checkpoints
**P0: read-only preflight**. Confirm HEAD/worktree, `AGENTS.md`, `CLAUDE.md`, locks, exact mesher and solver, current v1/sidewall/digest state. Resolve saved-recipe replay before changing dispatch. Existing jobs take precedence. Do not reset, force push, delete artifacts, or change scoring defaults. Local HEAD was `ce140a67` at the source audit; recheck on execution.

**P1: geometry implementation now**. Implement continuous native-profile track and/or area/independent-angular-field track as in original brief, with an independently designed termination. Reproduce actual BLD CAD first; do not use a single-section Fourier fit. Correct the slot discontinuity in a new identity. Build the deterministic full-horn bank in 03, including RX34-sized examples and matched termination controls. Generate actual analytic and solver-bound mesh views; record full shape and measured descriptors, mesh fidelity and refusal causes. Run CPU geometry tests. Deliver reproducible configs, generator tests, atlas and a short decision report. No AI-rendered geometry. The owner should be able to reproduce any row from a saved recipe.

**P2: owner visual checkpoint**. Stop before any new substantial BEM campaign. Show full front, rear, top, side, 3/4, H/V/diagonal sections and unwrapped deviation/curvature maps; include source circle and scale. The key question is whether the side-wall crests/valleys are really continuous through the intermediate flare and whether the return looks like a free-standing horn. Invalid examples stay in evidence. At least two matched-waist geometries must exhibit different midbody evolution, and at least two RX-like completed outer surfaces must exist. Make extension authority measurable, not merely a parameter called 'long'.

**P3: matched acoustics after approval**. Use the field/balloon diagnostics in 03, common identities, independently vary internal sculpt and termination, then validate on at least two parents. Small matched bank, not CMA or BoTorch until repeatable positive acoustic evidence. Use CPU or authorized idle GPU lane per repo policies. Preserve raw responses/traces and run metadata. If field evaluation isn't reliable, mark it unavailable and demonstrate a direct or reference parity test instead of inventing wavefront evidence.

**P4: production integration only after review**. Preserve versioned generators and replay compatibility; release preview/mesh/search/verify only with passing tests and owner approval. Deliver a ready-to-print finalist only after high-frequency convergence and installed-system verification; real measurements remain required.

## Final handoff expectations
- A working generator, deterministic recipes and full-horn geometry evidence, not another memo.
- One consolidated source-to-claim ledger and experimental report, including negatives.
- A clear list of blockers, outstanding checks, exact commands, and whether visual/mesh/acoustic readiness is achieved separately.
- Explicitly distinguish source-derived facts, measured local evidence, hypotheses, and proposed thresholds. Never imply an ideal piston proves real HF1440 performance, or an AudioHorn marketing plot proves your new design.
