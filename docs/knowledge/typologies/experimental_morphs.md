# Experimental morphs and reconstructions

- **Principle:** Rolled mouths, superellipse or other section morphs, and guiding curves vary geometry to explore aperture transitions and radiation. Crowe-style, Klangfilm-inspired and other reconstructions must be identified by their actual construction and evidence.
- **Useful objectives:** Compare complete shapes on relevant coverage, response, loading, physical envelope and source/mounting conditions; preserve a baseline and report separate measures.
- **Limits / wrong assumptions:** Visual similarity is not proof of an original profile or acoustic equivalence. The documented Solana and SAWMOD phase-one models are single-source control reconstructions, not complete multiple-entry systems; some dimensions or mounting assumptions differ. Radial and axial relief are different mechanisms. No universal Keele/CD target applies.
- **Sources:** [Rolled-family correction](../../research/typologies/ROLLED_FAMILY_MASTER_RESEARCH_2026-11-15.md), [Klangfilm handoff](../../research/typologies/KLANGFILM_ELLIPSE_HANDOFF_2026-11-16.md), [Solana reconstruction](../../research/typologies/SOLANA_WAVEGUIDE_2026-11-01.md), [SAWMOD control](../../research/typologies/SAWMOD_CONTROL_WAVEGUIDE_2026-11-01.md).
- **Construction contracts (draft):** [Klangfilm–Lamé H/V](../contracts/klangfilm_lame_hv.md), [CROWE V2A and Crowe-X](../contracts/crowe_v2a_and_crowe_x_osse.md), [rolled section pucker](../contracts/rolled_section_pucker.md), [Le Cléac'h/Iwata H/V](../contracts/lecleach_iwata_hv.md).

## Spline handles on a finished horn: `record_handles_v1` (2026-12-26, provisional)

- Module `hornlab_search/design/generators/record_handles_family.py`. Knobs `g_h1..4`, `g_d1..4`, `g_v1..4`, mm along the wall normal, + = outward; 1 is nearest the driver. Limit +-8, search +-6.
- Cubic B-splines in arc length on knots 0.045 0.07 0.12 0.21 0.34 0.52 0.74 0.93 (0 = driver, 1 = lip). Freestanding quarter hosts only. Use the host's own shell mode.
- Four horns improved in about 30 solves each (dense `home_w1_12k7_v1`: 2.61 -> 0.80, 1.80 -> 1.43, 5.40 -> 1.95, 2.92 -> 1.03). Use the 45-degree and bulge costs. They cannot move the lip or lengthen the throat. Simulation only: [ledger](../../evidence/spline_handles_2026-12-26/LEDGER.md).
- Their diagonal is fixed at 45 degrees and misses the corner when H and V differ. For new work read the [line guide](handle_lines_guide.md).
- `record_handles_lip_v1` (`record_handles_lip_family.py`) adds `g_lh`, `g_ld`, `g_lv`: mm of front-edge movement along the axis, + = forward, width kept. Bringing leading corners back also removes the centre trench, which came from the corners lagging in width at each depth (geometry; ledger L22). On FAV-013 it also gave the best score, 0.76 against 1.03 with wall handles only (L24).
