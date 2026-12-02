# HF950 V3 research-law screening, 2026-12-01

Six native wall-only CPU BEM screens (20 frequencies each, 250-8000 Hz); identical V11 brief and same backend as V2. All exited 0, some GMRES direct LU fallbacks. Full metrics/run IDs in V3_SCREEN_RESULTS.json; mesh sections in V3_AREA_PLUS_MESH_SECTIONS.json. No vaned acoustic solution. First group area0, area_plus, area_minus, crest_long; second group tip120 and bell45. No automatic objective changes.

| Case | J | H/V at 2 kHz | 4 kHz | 8 kHz | OEM six-width RMSE |
|---|---:|---|---|---|---:|
| V1 | 46.75 | 50.4/48.5 | 63.7/33.2 | 65.0/61.7 | 24.08 |
| V2 | 28.59 | 64.3/50.3 | 113.6/51.4 | 92.5/47.8 | 17.65 |
| area0 | 17.24 | 67.4/48.7 | 97.2/61.3 | 88.1/46.1 | 13.52 |
| area_plus | 14.64 | 67.6/48.9 | 98.6/59.9 | 90.0/45.6 | 13.53 |
| area_minus | 20.26 | 67.2/48.5 | 96.3/62.5 | 83.2/65.2 | 14.91 |
| crest_long | 15.67 | 72.8/49.4 | 101.4/62.0 | 88.3/45.4 | 12.72 |
| tip120 | 14.75 | 67.3/49.5 | 98.2/59.8 | 90.0/44.0 | 13.62 |
| bell45 | 20.26 | 62.8/48.8 | 103.2/61.2 | 91.2/45.3 | 16.20 |

Reference PDF digitized estimates 94.8/54.7,83.5/51.6,89.9/50.8. Not exact validation: measurement/source/mounting mismatch and only three reference frequencies. Keep area_plus (J) and crest_long (reference RMSE), not global winners. All V3 f_load_hz=1763.18, V2 2918.96; V1 1065.04. area_plus normalized real loading spikes 2.35 at 643,2.03 at 828, falls to .48 at 1065. Strong residual LF resonance; 2 kHz H too narrow. Further walls-only tuning risks compensating for missing internal vanes.

V3 compiler reuses _cd_backbone_v1 smootherstep and crowe_hv_area_aspect_v1 area basis, not their existing adapters. Physical inputs are offline; generated FREEFORM anchors are fixed recipes, not yet a live CMA family. Area-plus actual mesh area increases across all 16 sampled z stations. DXF exterior arc R500 used only as interior hypothesis; 2deg inlet slope assumed. Vane prototype adapts Gunness constant relative open-area rule to three vanes; equal area ratio is not equal phase, equal power, or proof of OEM. Leading-edge shapes and lengths remain unknown. See V3_RESEARCH_BASIS.md and tools/cad/hf950_v3_area_guided_vanes.py. QT whitepaper (Murray/Peavey, https://excelsior-audio.com/Publications/QTWaveguide/QTWaveguide_WhitePaper.pdf) provides counterpoint: smooth round-rectangle transitions and edge diffraction, not an HF950 slot recipe.

Next: use existing STEP import/repair contract, physically closed wall + fused vanes + real driver cap, legal source tag and symmetry; test thin vane quadrature/mesh convergence and compare source-matched wall-only/vaned; only then promote a versioned live geometry adapter. Do not alter installed mesher or registered historical families. No GPU interruption. No commit/push.
