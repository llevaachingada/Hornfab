# RCF HF950-inspired compact constant-directivity reconstruction (2026-12-01)

Status: geometry-checked research seed, not an exact proprietary solid, not a measured or BEM-validated 90 x 50 horn. No solver jobs authorized or launched. Native FREEFORM, not a new family or generator. Canonical checkout only.

## Provenance and constraints
- RCF product: https://www.rcf.it/en/products/product-detail/hf950 (36 mm nominal 1.4-inch entry, nominal 90 H x 50 V, 300 x 300 mm flange, published mounting depth 208 mm; 400 Hz loading claim is NOT a coverage or safe crossover guarantee).
- Supplied original 13133080-LINE ART 2D-HF950.dxf and ACOUSTIC MEASUREMENTS-HF950.pdf downloaded from the manufacturer and SHA256 matched to both user uploads. Retained locally in reference/rcf_hf950_2026-12-01/ (gitignored; no redistribution assumed).
- CAD_LANDMARKS.json: exact paper-space layout, 0.3 scale, source SHA256, selected DXF handles and projected extents. Model space empty; 14,675 drawing entities. Side silhouette is exterior and includes ribs/flanges; NOT an interior meridian. Front projection does not determine axial coordinates or establish that every seam is a bore edge. Projected central H width about 28 mm, V feature about 120 mm; no claim those occur at one z. Inner mouth proxy from 4B8/42C projected landmarks: 263.390 x 244.876 mm. Outer flange about 300 x 300; overall drawing side depth 221.035 mm. Use 208 mm flare-depth hypothesis, not overall flange dimension, then actual BEM shell depth 214 mm.
- Supplied acoustic PDF p1 has 1 W/1 m SPL and 1/3-octave horizontal/vertical polars at 2/4/8 kHz; driver and mounting not specified there. It cannot establish 16 kHz polar performance or absolute BEM level.
- Independent driver/horn test: https://audioxpress.com/article/Test-Bench-RCF-ND950-Neodymium-Compression-Driver-and-HF950-Horn.html ; ND950 measured with HF950 without baffle. Keep that setup distinct from RCF datasheet and from a uniform cap BEM.
- Related existing research: docs/knowledge/typologies/directional_sculpt_rx.md ; docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/ ; docs/evidence/hf16k_src_2026-12-01/ ; docs/evidence/hf16k_entry_2026-12-01/. Apply existing continuous directional construction and driver/source sensitivity lessons, not a claim of identical RX/BLD geometry.

## Model and compact search space
Native FREEFORM [z,r,angleDeg] control points and continuous interpolated meridians; circle at z=0, smooth transition to superellipse, planar open mouth. No phase plug, insert, rib reconstruction, bolt holes, cabinet, flange or rolled lip. Native default shell thickness and cap auto. Mechanical driver radius 18 mm and 2 deg half-angle are fixed; angle is assumed, not measured. Intentional H convergence uses native inflectionPolicy: warn; positive area expansion does not require every directional radius to expand. Do not import OSSE angles or local waist-overlay controls.

| Coordinate | Seed | Bounds | Meaning |
|---|---:|---:|---|
| profileH.points.1.0 | 35 | 25..48 mm | axial waist location |
| profileH.points.1.1 | 14 | 11.5..16.5 mm | H waist halfwidth |
| profileH.points.2.1 | 35 | 29..44 mm | H opening at z=85 |
| profileV.points.1.1 | 34 | 29..39 mm | V opening at z=35 |
| profileV.points.2.1 | 55 | 49..62 mm | V opening at z=85 |
| crossSections.1.exponent | 2.7 | 2..3.7 | shape near entry (t=.16) |
| crossSections.3.exponent | 6 | 4..8 | mouth rectangularity |

Fixed H/V points at z=155 and mouth hold the CAD-constrained envelope; fix t=.55 exponent=3, source and depth to avoid redundant dimensions. Terminal slope assumptions H50/V55 deg are wall tangents, not pattern angles. Search changes the full continuous interpolation; it is not a local waist graft. V location fixed deliberately even when H waist moves. Crest curvature is emergent, not an explicit independent coordinate. No custom registration or shared engine changes. Bounds are local hypotheses, not confidence intervals for OEM geometry.

## Evidence and reproducibility
- examples/typologies/rcf_hf950_reconstruction_2026-12-01/ contains frozen 8 kHz baseline, 7-D CMA, held 16 kHz baseline. Baseline and CMA use identical seed geometry. 8 kHz screen mesh EPW8 quarter, 3,234 DOF, mouth 268 x 249 mm, shell depth 214 mm; round exit matches. Real validator 8 uniform samples, 8 valid, 0 refusals; no history, sigma .12 provisional, 48 valid evaluations budget. No acoustic solves. Seed render hf950_seed.png and individual views renders/.
- SEED_MESH_SECTIONS.csv: interior sampled from nearest positive polar intersection of wall-tag triangles with each transverse plane, 181 angles per quadrant, z=1.01..206.01 mm at 1 mm spacing; quarter area A=2 integral(r^2 dphi). Actual mesh coordinates converted m to mm. 206 sections, no decreases in sampled area; H min radius 14.023 at z=34.01 mm, V radius 33.538 and area 1617.16 mm2 there. This is sampled mesh evidence, not proof of global continuous monotonicity or acoustic quality. Diagonal excess at 85 mm about 0.44 mm, at 155 mm 15.24 mm and max about 27.72 mm (intended rectangular mouth corners, NOT an automatic invalidity). Inspect diagonal shoulders near throat separately from intended corners. Coarse faceting affects values.
- Mesh: runs/rcf_hf950_reconstruction_2026-12-01/final/hf950_inspired_cd36_cma_v1/mesh.msh (gitignored). Rebuild using the standard tool:
  .venv/Scripts/python.exe -B tools/shape_check.py examples/typologies/rcf_hf950_reconstruction_2026-12-01/hf950_inspired_cd36_cma_v1.yaml --save-mesh runs/rcf_hf950_reconstruction_2026-12-01/final
  .venv/Scripts/python.exe -B tools/search_preflight.py examples/typologies/rcf_hf950_reconstruction_2026-12-01/hf950_inspired_cd36_cma_v1.yaml --samples 8 --seed 9501
- New brief uses size5 production policy: 300 x 300 x 221.035 mm box, max utilization 1.30, sanity 1200 mm, soft penalty weight 1 tolerance .05. 90 H corridor 85..95 above 1100 Hz; 50 V corridor 45..55 above 2000 Hz. Onsets approximate aperture/coverage estimates, not exact physical limits; 700 Hz loading target is a design choice distinct from vendor 400 Hz loading. V11 scoring mechanics unchanged. Separate identity; do not pool with 80x50, HF1440, or other target/source histories.

## Promotion gate
1. Benchmark frozen baseline 350..8k first (includes 2/4/8 kHz). Compare normalized -6 dB H/V polars against digitized vendor curves, not marketing coverage alone. Record baffle/source differences and on-axis response relative to reference. Check loading and detached lobes.
2. Held HF16 baseline: dense 4..16k diagnostic (explicit solve.freq_grid, 25 points at 1/12 octave; ordinary screen_extra_hz clips above 10 kHz), extended CD/off-axis band, EPW8 and rear 1.5 as a starting mesh. Compare converged meshes at key frequencies before using results for selection; do not claim 8k screen gains persist at 16k. Investigate source tangent and source shape separately, including radial proxy and corrected complex replay if applicable (G=(1+m)(Pplus-P0)). Use actual driver geometry and measured excitation when available.
3. Only after baseline comparison and mesh convergence, authorize bounded CMA pilot. Keep actual H/V/diagonal polar maps, axis cancellations, area, realized waist, source loading, and detached lobes. Sample geometry beyond seed; no guarantee all bounds valid, no universal extra acoustic gate or change to scorer. No BO until enough same-identity evidence.
4. If front-photo discrepancy persists, obtain real sectioned CAD or measured interior scan, then add a versioned section/area-aspect law only if native FREEFORM cannot express the needed rounded directional crest. Do not fit exterior ribs as interior. Physical product flange, screw holes and ribs are separate manufacturing CAD task; baffle modelling is separate acoustic BC task (no rigid cap substitute for true IB).

Owner/integrator: new files are isolated; shared dirty continuity/index/registry not edited and no commits/pushes. Index this dossier at integration.


## 2026-12-01 correction: V2
V1 is retained as the failed solved reference, not recommended for commercial-replica optimization. See V2_REVERSE_ENGINEERING.md and V2_PHOTO_REGISTRATION.json for the new photo-registered staged feeder, actual vaned CAD, validated wall-only configs and outstanding BEM adapter gap.
