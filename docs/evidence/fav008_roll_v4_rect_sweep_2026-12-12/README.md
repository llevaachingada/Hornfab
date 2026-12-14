# fav008_roll_v4 rect sweep — geometry evidence (2026-12-12)

**Status: GEOMETRY ONLY / NO ACOUSTIC CLAIM.** CPU construction, CPU meshing (gmsh via
`tools/shape_check.py`), and off-screen pyvista renders of the **actual saved solver meshes**
(`mesh.msh`, epw 6). No BEM/solver run, no GPU compute, no queue/night edit, no `v5`, and no edit
to the `fav008_roll_v4` kernel. The only new code is in this evidence folder.

## Question

Do the controls opened in `fav008_roll_v4` alone produce the owner-preferred **swept/beaked
rectangular** mouth, or is a degree of freedom still missing?

## Answer (short)

- **No axis-local forward beak is produced.** Across the neutral and all six variants the H axis
  sits 61.5–74.4 mm *behind* its neighbouring rim, and the V axis sits 0.17–4.27 mm *behind* the
  interior maximum located at 66–80° azimuth. The rim has one weak, smooth interior maximum near
  the diagonal/V, not a projecting upper/lower beak.
- **The mouth plan is strongly non-planar and swept, but that sweep is inherited from the v2
  parent body**, not created by the opened lip controls. The terminal rim spans 121.7–165.8 mm in
  z (neutral 143.0) and deviates 79.8–104.5 mm from its least-squares plane (neutral 92.2). That
  is dominated by the inherited `g_join_h_mm` / `g_join_d_mm` / `g_join_v_mm` depth field
  (174.0 / 266.3 / 273.4 mm) plus the H/V wall-angle difference.
- **`g_rect_exponent` is a section/ridge control, not a lip-axial control.** At 6.0 (neutral 4.5)
  it leaves the terminal axial profile *unchanged* (same H/D/V terminal z, same 92.16 mm plan
  deviation) and deepens the diagonal ridge at z = 100/120 mm by +1.77 / +2.77 mm. It makes the
  front outline more rectangular; it does not beak the rim.
- **Missing degree of freedom:** a mouth-local **azimuthal axial offset `dz(phi)`** applied to the
  terminal lip (per-meridian setback/projection), independent of the body join depths and the
  rolled return. Independent H/V wrap is only a two-plane global shift; even extreme differential
  probes leave the V-axis bump within −1.1…+0.3 mm. Do not implement here. Closest existing repo
  precedents (cited, not used): the Klangfilm–Lamé C2 beak law (`beak_h_setback_mm`,
  `beak_v_projection_mm`, `beak_diagonal_mm`, `beak_start_frac`) and the sculpted-finish
  setback/projection (`g_h_setback_mm`, `g_v_projection_mm`).

## Configs (seed-only, all bounds pinned, current 80×60 brief)

Base: `examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_neutral.yaml`
(`g_join_h/v/d` = 174.0236923534 / 273.4308379914 / 266.3041920265 mm; wall angles 60 / 48.4256°;
mouth 500 × 390 mm). Each variant changes exactly one control (two for wrap220):

| config | change |
|---|---|
| `fav008_roll_v4_neutral.yaml` | parent (v2 best knobs, all v4 new controls neutral) |
| `fav008_roll_v4_rho_h30.yaml` | `g_rho_h_mm` 50 → 30 |
| `fav008_roll_v4_rho_h70.yaml` | `g_rho_h_mm` 50 → 70 |
| `fav008_roll_v4_rect6.yaml` | `g_rect_exponent` 4.5 → 6.0 |
| `fav008_roll_v4_wrap220.yaml` | `g_wrap_h_deg` 200 → 220 and `g_wrap_v_deg` 200 → 220 |
| `fav008_roll_v4_hangle70.yaml` | `g_h_angle_deg` 60 → 70 |
| `fav008_roll_v4_mouth330.yaml` | `g_mouth_h_mm` 390 → 330 |

Created reproducibly by [`make_variants.py`](make_variants.py) (exit 0).

## Shape check (epw 6, actual meshes)

The meshes were saved with `--save-mesh`; all seven configurations are admitted, all driver
couplings are round and match the 36 mm exit, and all fit the 500 × 390 × 300 exploration
envelope. Raw capture: [`shape_check.txt`](shape_check.txt) (exit 0; blank lines are a PowerShell
redirection artifact).

| config | ok | dofs / cap | mouth W × H (mm) | depth (mm) | envelope | driver coupling |
|---|---|---:|---|---:|---|---|
| neutral | yes | 3282 / 30000 | 500 × 390 | 294 | fits (exploration) | round, matches the exit |
| rho_h30 | yes | 3266 / 30000 | 500 × 390 | 293 | fits (exploration) | round, matches the exit |
| rho_h70 | yes | 3435 / 30000 | 500 × 390 | 295 | fits (exploration) | round, matches the exit |
| rect6 | yes | 3467 / 30000 | 500 × 390 | 294 | fits (exploration) | round, matches the exit |
| wrap220 | yes | 3428 / 30000 | 500 × 390 | 294 | fits (exploration) | round, matches the exit |
| hangle70 | yes | 3323 / 30000 | 500 × 390 | 293 | fits (exploration) | round, matches the exit |
| mouth330 | yes | 3096 / 30000 | 500 × 330 | 294 | fits (exploration) | round, matches the exit |

The tool rounds the mouth display to whole mm. Exact mesh bboxes and the generator's measured
width admission are in the next table; every actual width is ≤ 500 mm and **no width refusal
occurred**.

## Measurements

Definitions (also in `measurements.json`):

- **terminal rim** — last sampled station of each of the 73 inner meridians (the visible mouth edge);
- **crest** — maximum-radius station per meridian (the widest lip);
- **plan deviation** — max `|z − (a x + b y + c)|` after fitting a plane to the fourfold-mirrored
  rim; raw z range beside it;
- **local axis bump** — rim z on the axis minus the largest rim z 15–30° away from that axis
  (positive = axis projects forward of its neighbours, i.e. a local beak);
- **ridge depth at z** — 45° wall radius minus the ellipse radius through the H and V wall radii at
  the same z (positive = diagonal stands proud). Mesh values use the first inner-wall hit of the
  saved quarter mesh; analytic values use the v4 core law. The two agree within 0.06 mm.

### Body, width admission, dofs

| case | mesh W × H × D (mm) | dofs | generator mouth W (mm) | width ≤ 500 | sampled clearance (mm) |
|---|---:|---:|---:|---|---:|
| neutral | 499.978 × 389.983 × 294.197 | 3282 | 499.980 | yes | 12.268 |
| rho_h30 | 499.987 × 389.987 × 293.143 | 3266 | 499.985 | yes | 12.257 |
| rho_h70 | 499.982 × 389.988 × 295.138 | 3435 | 499.990 | yes | 12.298 |
| rect6 | 499.988 × 389.988 × 294.213 | 3467 | 499.980 | yes | 12.267 |
| wrap220 | 499.968 × 389.986 × 294.098 | 3428 | 499.988 | yes | 12.242 |
| hangle70 | 499.976 × 389.977 × 293.311 | 3323 | 499.979 | yes | 12.265 |
| mouth330 | 499.978 × 329.995 × 294.192 | 3096 | 499.979 | yes | 12.312 |

### Return, wrap, angles, plan, ridge

`rho` is the circular return radius at the lip. `wrap` is the terminal roll end angle measured
from the axis (180° = radial inward; >180° = rolled back). `turn` is `wrap − wall angle` (the
realized roll development). `dz_ret` is the terminal rim z minus the body join depth `L(phi)` at
H/D/V; negative = the lip is set back from the join.

| case | rho H/V (mm) | wrap H/V (°) | turn H/V (°) | wall H/V (°) | dz_ret H/D/V (mm) | term z H/D/V (mm) | term plan dev (mm) / z range (mm) | crest plan dev (mm) | bump H/V (mm) | ridge z60/100/120 (mm) |
|---|---|---|---:|---|---:|---|---:|---:|---:|---:|---|
| neutral | 50 / 17.90 | 200 / 200 | 140.0 / 151.6 | 60 / 48.43 | −56.48 / −34.59 / −14.41 | 117.54 / 231.72 / 259.02 | 92.16 / 143.00 | 86.69 | −67.92 / −1.52 | +5.55 / +11.63 / +16.06 |
| rho_h30 | 30 / 17.90 | 200 / 200 | 140.0 / 151.6 | 60 / 48.43 | −32.38 / −23.10 / −14.41 | 141.65 / 243.20 / 259.02 | 79.83 / 121.65 | 77.52 | −61.48 / −4.27 | +5.41 / +13.61 / +19.64 |
| rho_h70 | 70 / 17.90 | 200 / 200 | 140.0 / 151.6 | 60 / 48.43 | −80.62 / −46.09 / −14.41 | 93.40 / 220.21 / 259.02 | 104.51 / 165.79 | 94.87 | −74.35 / −0.17 | +6.12 / +11.28 / +14.63 |
| rect6 | 50 / 17.90 | 200 / 200 | 140.0 / 151.6 | 60 / 48.43 | −56.48 / −34.59 / −14.41 | 117.54 / 231.72 / 259.02 | 92.16 / 143.00 | 86.72 | −67.92 / −1.52 | +5.93 / +13.40 / +18.83 |
| wrap220 | 50 / 17.90 | 220 / 220 | 160.0 / 171.6 | 60 / 48.43 | −71.52 / −44.80 / −19.79 | 102.50 / 221.51 / 253.64 | 96.99 / 151.89 | 86.72 | −70.33 / −0.75 | +5.55 / +11.63 / +16.06 |
| hangle70 | 50 / 17.90 | 200 / 200 | 130.0 / 151.6 | 70 / 48.43 | −61.44 / −36.80 / −14.41 | 112.59 / 229.50 / 259.02 | 94.77 / 147.65 | 88.87 | −69.27 / −1.22 | +6.66 / +13.06 / +16.31 |
| mouth330 | 50 / 17.90 | 200 / 200 | 140.0 / 151.6 | 60 / 48.43 | −56.48 / −34.59 / −14.41 | 117.54 / 231.72 / 259.02 | 92.16 / 143.00 | 86.78 | −67.92 / −1.52 | +4.58 / +7.87 / +10.46 |

All values are **measured** on the generator inner surface (`resolve_grid`) except the dofs and
mesh W/H/D (actual `mesh.msh`) and the mesh ridge cross-check (actual `mesh.msh` sections).
The terminal axial profile of `rect6` and `mouth330` is numerically identical to neutral; their
differences are radial (outline/ridge/size). The one interior rim maximum occurs at 66.2–80.0°
azimuth in every case (neutral 72.5°).

### Control-space probe (generator only; no configs, no renders)

To test whether independent H/V wrap could supply the missing beak, three in-box extremes were
built on the generator only:

| probe | H/D/V terminal z (mm) | plan dev (mm) | bump H/V (mm) |
|---|---:|---:|---:|
| `wrap_h240_v180` | 91.34 / 226.35 / 265.15 | 110.60 | −78.79 / −0.74 |
| `wrap_h180_v240` | 134.64 / 226.35 / 249.64 | 74.42 | −54.31 / −1.06 |
| `rho_h80_v12` | 81.33 / 217.85 / 265.35 | 113.97 | −79.31 / +0.30 |

Differential wrap moves the global plan by tens of mm but still leaves the V axis behind the
interior maximum (≤ +0.30 mm, and that only in the rho probe). It is not a substitute for a
mouth-local `dz(phi)` lip law.

## Renders (actual saved solver meshes, epw 6)

All images are pyvista views of `meshes/<config>/mesh.msh` (quarter mesh mirrored to the full
horn), not analytic-surface illustrations.

- [Contact sheet](contact_sheet.png) — front, front 3/4, side, rear 3/4; one row per config.
- [Mouth + plan sheet](mouth_plan_sheet.png) — straight mouth (along axis) and top plan for all seven.
- [Neutral vs variants](neutral_vs_variants.png) — top plan, neutral left / variant right, equal
  camera and scale.
- [Mouth-crest plan curves](crest_plan.png) — measured terminal rim z(phi) and its residual from
  the fitted plane (generator inner surface; the mesher's input).
- Per-case views in [`renders/`](renders/): `<label>_c.png` front, `_a.png` perspective,
  `_s.png` side, `_b.png` rear 3/4 (project tool), `_rear.png` rear 3/4 (extra), `_top.png` top
  plan, `_mouth.png` straight mouth.

## Reproduction

Interpreter for construction/meshing/plots: `.venv\Scripts\python.exe`
(Python 3.12.10). Renders: `%LOCALAPPDATA%\hornlab\vizenv\Scripts\python.exe`
(pyvista 0.49.1, meshio 5.3.5). The render env is used for a short off-screen display render
only; it is not a solver or GPU-compute job.

```powershell
# 1. configs (exit 0)
.venv\Scripts\python.exe docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/make_variants.py

# 2. mesh + save (exit 0; raw output in shape_check.txt)
.venv\Scripts\python.exe tools/shape_check.py `
  examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_neutral.yaml `
  examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_rho_h30.yaml `
  examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_rho_h70.yaml `
  examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_rect6.yaml `
  examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_wrap220.yaml `
  examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_hangle70.yaml `
  examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_mouth330.yaml `
  --save-mesh docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/meshes

# 3. measurements (exit 0)
.venv\Scripts\python.exe docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/measure.py

# 4. renders (exit 0 each)
$viz="$env:LOCALAPPDATA\hornlab\vizenv\Scripts\python.exe"
& $viz tools/render/render_views.py --out docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/renders `
  --views a,b,c,s --color gray --size 1200 neutral=... rho_h30=... rho_h70=... rect6=... wrap220=... hangle70=... mouth330=...
& $viz docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/render_extra.py --out docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/renders `
  neutral=... rho_h30=... rho_h70=... rect6=... wrap220=... hangle70=... mouth330=...
.venv\Scripts\python.exe tools/render/compose.py --renders docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/renders `
  --layout sheet --views c,a,s,b --out docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/contact_sheet.png
.venv\Scripts\python.exe tools/render/compose.py --renders docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/renders `
  --layout sheet --views mouth,top --out docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/mouth_plan_sheet.png
.venv\Scripts\python.exe docs/evidence/fav008_roll_v4_rect_sweep_2026-12-12/compose_compare.py

# 5. focused tests after the config edits (exit 0, 10 passed)
.venv\Scripts\python.exe -m pytest tests/test_fav008_roll_v4.py tests/test_family_map.py -q -p no:cacheprovider
```

The `label=...` arguments in step 4 are the seven `meshes/<config>` directories; they are
abbreviated above only for width.

## Risks and limits

- All numbers are geometry. A swept-looking mouth is not evidence of constant directivity,
  loading or acoustic benefit; no solve was run and none may be inferred.
- The terminal-rim plane deviation is one scalar; it mixes the inherited H/V difference with the
  return. The per-azimuth curve in `crest_plan.png` is the authority, not the scalar alone.
- The local-axis-bump window (15–30° from the axis) and the ridge definition (45° wall radius minus
  the ellipse through the H/V wall radii at the same z) are operational definitions of this note,
  not existing project metrics; no repository metric with either name was found. Mesh and analytic
  ridge values agree within 0.06 mm, which validates the section extraction, not the name.
- The plan/return/ridge numbers are computed on the generator inner surface (the mesher's input).
  The dofs, W/H/D and ridge are cross-checked on the saved `mesh.msh`; a direct mesh-vertex
  extraction of the terminal rim was not done.
- The mesh cross-section at z = 60/100/120 uses the first inner-wall hit; at these stations the
  body is still forward-only, so no returned-lip branch can mask it.
- The `g_mouth_w_mm` 500–510 band remains construction-refused by design; these variants stay at
  500 and are admitted.
- The pyvista renders use the project's existing off-screen display renderer (short OpenGL
  display context), not a solver/CUDA/GPU-compute job; no GPU lock, run or queue was touched.
