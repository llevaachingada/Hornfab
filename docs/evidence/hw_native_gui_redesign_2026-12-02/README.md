# HornFab systems GUI redesign — implementation evidence, 2026-12-02

Controlling spec: `docs/handoffs/HORN_WOOFER_NATIVE_GUI_REDESIGN_2026-12-01.md`.
Audit source: `docs/evidence/hw_native_gui_audit_2026-12-01/` (10 PNGs, all read before edits;
the observer report confirmed the measured P0 defect: cabinet drawn at union extents
420×~754×~568 mm instead of its own 420×620×420 mm).

Live verification used a **temporary server on port 8899** started from the canonical checkout so
the new `/api/hw/request-builder` route and the freshly edited static modules were actually served.
The user's long-running 8765 server was left untouched. No solve, stage job, GPU work or git
mutation was performed by this work.

## What changed (by owner lane)

| Lane | Files | Result |
|---|---|---|
| Parent (geometry/nav/workflow) | `gui/static/hw.js`, `gui/static/app.js`, `gui/server.py` | G1 cabinet fix + regression; workbench tab rail; collapsed provenance; design-library visuals/favorites bridge; task-mode request builder UI; Elites/run "Use in system" |
| Backend | `gui/data_hw.py`, `gui/data_hw_stage.py`, `tests/system/test_gui_hw_mesh_roles.py`, `tests/system/test_gui_hw_request_builder.py` | mesh physical groups + complex polar data + `build_request` |
| GUI | `gui/static/hw3d.js`, `hw_dsp.js`, `hw_compare.js`, `hw_screen.js`, `hw_new.js`, `tests/gui_hw_lifecycle.mjs` | role-driven native 3D, raw-first crossover, differences-first compare, exact deep-link receiver |

Other dirty files in the tree (`gui/data.py`, `explorer.js`, `tests/conftest.py`,
`test_mesh_build.py`, `test_search_campaign.py`) belong to concurrent work and are **not** part of
this change set.

## P0 correctness — G1 cabinet dimensions

Exact audit fixture in a DOM regression (`tests/gui_hw_lifecycle.mjs`, section 7): box bbox
[-210,-310,-420]…[210,310,0] mm (420×620×420), horn bbox
[-116.67,212,10]…[116.67,445.35,152.87] (union 420×755.35×572.87). The test asserts both SVG
cabinet rectangles have aspect 620/420 = 1.476 (not 755.35/420 = 1.798), equal width/depth of
420 mm at one scale, bottoms inside the viewBox, every label inside the viewBox, desktop
side-by-side at 1440 and 680 content widths, stacked at 390, and an asymmetric-horn fixture.

Live browser read of `#hw-geo` at 680 content width (dark theme, 1440 viewport):
```
rects: [{x:78.95, y:88.81, w:170.09, h:251.09},
        {x:388.00, y:88.81, w:170.09, h:251.09}]
viewBox: "0 0 680 393.9"   aspect: 1.476
labels: W 420 mm · D 420 mm · H 620 mm · baffle z 0 ·
        bbox separation ≥10.0 mm (lower bound, not fitted clearance)
outOfBounds: []
```
Screenshot: `case_overview_corrected_geometry.jpg`. Front/side now share one scale and y datum,
dimension labels sit in reserved bands, the invented 45 mm depth tick is gone, the driver circle is
labelled "area-equivalent", the hull is labelled envelope-only, and support is "not modeled".

## Mesh identities and complex angular data (read-only live probes)

`GET /api/hw/mesh/…?part=box` on the exact case:
```
groups: outer_wall 3947, driver 476, port_mouth 193 (sum 4616 = triangle_count)
role_tris length 4616, groups_accurate true, no unassigned triangles
```
Names come from meshio dimension-2 physical names, not assumed tags; decimation drops roles with an
explicit flag instead of mislabelling. Horn groups are likewise read from stored data.

`GET /api/hw/basis/…?domain=observation:horizontal-polar`:
```
domains: 37-point horizontal polar + 37-point vertical polar at 2 m, plus five probes
frequencies: 7 (700 Hz–1.4 kHz)
per-excitation keys: rel_db, on_axis_spl_db, normalised_to_deg,
                     rel_phase_deg, complex_rel_re, complex_rel_im
```
No angle or point is invented; the complex fields are derived from the stored complex basis.
Screenshot of the actual H/V isobars: `directivity_hv_actual_37.jpg`.

## Native 3D — real WebGL, not DOM text

`?tab=geometry3d` on the exact case produced a live canvas (1240×744, WebGL context not lost) with
opaque neutral cabinet, neutral satin horn, distinct driver and port surfaces, role legend,
Iso/Front/Side/Top + Reset fit, Opaque/85/45/15% presets, mesh net, and a note carrying longest real
edge per part plus λ(1 kHz). The clearance chip was moved to the reserved corner so it no longer
covers the horn mouth. Screenshot: `native_3d_roles_opaque.jpg`.

## Workflows executed in the browser

1. **Design library / navigation** — `#/hw` renders the recorded-title design table (74 installed,
   34 solved), now with a recorded-bbox schematic, cabinet/tuning line, readiness chip and a
   ★ Favorites filter. Favorites genuinely do not join to installed cases by design hash (0 honest
   matches), so the empty state points to native Elites rather than pretending a match.
   The case tab rail is now Overview | 3D / Geometry | Response | Directivity | Crossover | Compare;
   provenance/workflow/packet/limitations moved into a collapsed Details block, so the geometry
   card starts at y≈558 in the first viewport.
2. **Response** — `#/hw/case/…?tab=response`: "fitted to the solved band 700 Hz–1.4 kHz · 7 actual
   samples; nothing outside it is drawn." Four per-channel SPL/phase panels; raw units stay
   separate; phase wrapped/unwrapped selection retained.
3. **Crossover** — `#/hw/case/…/crossover`: scenario card with "RAW · per-channel basis (never
   summed)" and one stored record offered, no 404 and no full-page refusal; the first raw SPL curve
   now starts at y≈634. No synthetic record is applied silently.
4. **Compare** — `#/hw/compare?a=…&b=…`: "What differs — before any ranking" is the first block;
   no winner is asserted.
5. **Exact asset deep link** — native Elites cards gained "Use in system →" (`?design=<hash>&run=<id>`);
   native run detail gained the same action. An unknown hash or run id is refused with a specific
   status and the picker stays unselected (no newest/arbitrary fallback). With a hash+run that is
   present in the 200-run inventory, hw_new.js picks exactly that asset and shows its recorded
   band and "full-domain mesh not recorded". Screenshots: `exact_asset_deeplink.jpg` plus the
   refusal path observed before loading the full inventory.
6. **Locked request builder** — "Prepare simulation…" opens four task modes. Crossover development
   with XO 800 reported:
   ```
   requested frequencies 25 · 200–2500 Hz, supported/missing 25/0,
   backend beat_cpu, estimate from 9 recorded runs,
   "exact_xo_hz 800 is not a requested frequency; nearest grid point 785.58 Hz (no point is inserted)"
   submit disabled; export available
   ```
   A stale-response race in the mode/field wiring was found in the browser and fixed with a
   generation guard. Screenshot: `locked_request_builder.jpg`.

## Verification commands and results

```
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"
.venv\Scripts\python.exe -m pytest tests/system/test_gui_hw.py tests/system/test_gui_hw_assembly.py `
  tests/system/test_gui_hw_calibration.py tests/system/test_gui_hw_compare.py `
  tests/system/test_gui_hw_controls.py tests/system/test_gui_hw_dsp.py `
  tests/system/test_gui_hw_mesh.py tests/system/test_gui_hw_mesh_roles.py `
  tests/system/test_gui_hw_new.py tests/system/test_gui_hw_request_builder.py `
  tests/system/test_gui_hw_screen.py tests/system/test_gui_hw_stage.py `
  tests/system/test_gui_hw_study.py tests/test_gui_hw_lifecycle.py `
  tests/test_gui_favorites.py tests/test_gui_visual_audit_fixes.py -p no:cacheprovider
264 passed in 11.99s

node tests/gui_hw_lifecycle.mjs
hw GUI lifecycle ok

node --check app.js hw.js hw3d.js hw_new.js hw_dsp.js hw_compare.js hw_screen.js  → all OK
.venv\Scripts\python.exe -m py_compile gui/server.py gui/data_hw.py gui/data_hw_stage.py → OK
```

`tests/gui_hw_lifecycle.mjs` also needed two stale markers repaired to match the already-shipped
design-first overview (`/api/hw/designs`, heading "Designs") and the renamed 3D tab label; those
assertions kept their intent (real content paints) and were not weakened.

## Honest limitations

- No solve, stage, mesh rebuild or GPU job was run. `build_request` only reads recorded grids and
  reports coverage; submit stays locked and the server rechecks authorization.
- The starred Elites designs in this store do not map to the saved-horn asset inventory, so most
  "Use in system" links correctly land on an explicit "Exact asset not found" state. One real
  asset/run pair was used to demonstrate the successful exact resolution.
- The 37×7 polar contour uses the existing native `polarMap` utility, which interpolates for
  display; the actual sampled angles/frequencies are also drawn as curves/markers and the payload
  is the stored complex basis. No sound-power/DI/spinorama claim is made from these 1-D cuts.
- Full 20 Hz–16 kHz installed verification remains unavailable: recorded grids stop at 2500 Hz and
  the wideband mode reports the goal and missing support rather than fabricating points.
- Browser viewport emulation to 768/390 was not available in this session; responsive behaviour was
  checked via the DOM harness at 390/680/1440 host widths and the existing wrapping CSS, not a real
  390 px browser viewport.
- The long-running 8765 server predates these edits; all new API/browser evidence was taken on the
  temporary 8899 server. Registry docs (CONTINUITY/ISSUES/INDEX/CODE_MAP) were not mutated here.
