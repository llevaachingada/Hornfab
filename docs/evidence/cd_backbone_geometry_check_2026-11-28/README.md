# CD backbone: are the constructions built correctly? Built-mesh geometry check (2026-11-28)

Owner question: show, on the actual meshes, that the `cd-backbone-v1` variants change only what they claim to.
CPU only, no solve. Every pair is built from its config with `tools/shape_check.py --mode verify --save-mesh`
(throat-sculpt cases via the pilot's `bank`), then the **emitted triangles** are sliced: no analytic curves stand in for
the mesh. Analytic rows are overlaid only to separate mesh chording from construction. Labels: [measured] = computed
here.

Context: [backbone readout](../cd_backbone_2026-11-25/README.md), [hardening](../cd_backbone_hardening_2026-11-28/README.md).
The companion throat-sculpt explanation is in [throat_sculpt_anatomy_2026-11-28](../throat_sculpt_anatomy_2026-11-28/README.md).

## Verdict

The backbone does what the dossier says, on the meshes too. Throat circle, driver tangent, roll-on station, return,
lip and rim are unchanged, and the 3 mm shell follows the moved wall. No mesh has a fold, self-intersection, open edge
or pinch.

**One construction defect: azimuthal creases.** Every candidate's moved body is not smooth across rows, and you can
see it in the renders. In the two rolled keepers it is a row-to-row zig-zag caused by how the roll-on station is
picked (below). It is small in millimetres (≤ 0.6 mm) but makes 20–27° creases. It is not in the controls, and it is
in the geometry that was solved.

## Images

| file | what |
|---|---|
| [sheet_rolled.png](sheet_rolled.png) | rolled body 1 and 2, control vs keeper `bb_h` 0.65 / throat 0.25: front, 3/4, behind, side |
| [sheet_lame_lcl.png](sheet_lame_lcl.png) | Lamé m0.40 control vs `bb_h` 1.0 t25 r20; Le Cléac'h parent / neutral control / `bb_h` 1.0 t25 r30 |
| `overlay_<pair>.png` | per pair, same axes: H, V and 45° meridians; throat zoom; H and V wall angle vs pre-roll arc (mesh + analytic row); shell thickness along H and V; axial sections at the throat, 20 / 40 / 60 % of the H arc and 1 mm before roll-on |
| [crease_map.png](crease_map.png) | section turn per row (deg) over z × ψ, control vs candidate: where the creases are |

Pairs: 1 `rolled_bb_control` vs `rolled_bb_h065_th025`; 2 `rolled2_bb_control` vs `rolled2_bb_h065_th025`;
3 `lame_bb_control_m040` vs `lame_bb_h100_m040_t25_r20`; 4a `lcl_parent` vs `lcl_control` (neutral parity);
4b `lcl_control` vs `lcl_bb_h100_v000_t25_r30`; 5 throat sculpt `B0s_station` vs `S_h10`.

## Numbers [measured] (geometry_check.json, crease_check.json, zigzag.json)

| check | 1 rolled | 2 rolled2 | 3 Lamé | 4b LCL | 5 sculpt S_h10 |
|---|---|---|---|---|---|
| mesh topology: non-manifold / open off symmetry / orientation conflicts | 0/0/0 both | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 |
| self-crossings in 7 meridian + 40 axial sections | 0 | 0 | 0 | 0 | 0 |
| driver face rim radius / z (mesh) | 18.000 / 0 both | same | same | same | same |
| analytic throat-station move | 5e-15 mm | 5e-15 | 4e-15 | 4e-15 | n/a |
| analytic move at roll-on station and every station after it (return, lip, rim) | 7e-14 mm | 6e-14 | 4e-14 | 0 | n/a |
| roll-on station index unchanged on every row | yes | yes | yes | yes | n/a |
| mesh section deviation over return / lip / rim (H / 45° / V; chording only) | 0.21 / 0.44 / 0.17 mm | 0.50 / 0.38 / 0.29 | 0.07 / 0.18 / 0.01 | 0.02 / 0.14 / 0.01 | 0.08 / 0.32 / 0.07 |
| V meridian pre-roll deviation (mesh); `bb_v` = 0 | 0.007 mm | 0.007 | 0.14 | 0.007 | **1.87** (see sculpt README) |
| entrance (driver tangent) angle H, control → cand (mesh first segment) | 3.85 → 3.89° | 3.85 → 3.71° | 11.47 → 11.65° | 8.28 → 8.74° | 5.49 → 3.42° |
| analytic shell offset (outer − inner) | 3.000 mm everywhere | 3.000 | 3.000 | (rows family: offset in mesher) | n/a |
| mesh shell thickness along H pre-roll | 2.98–3.16 mm | 2.99–3.16 | 2.99–3.40 | 3.0–3.7 at the roll | n/a |
| largest inner move | 17.1 mm | 17.3 | 20.8 | 33.0 | 5.1 |
| solved body angle θc (H row) | 38.75° | 39.72° | 37.01° | 37.54° | n/a |
| H wall angle, mean over 20–60 % of arc, control → cand (analytic) | 32.3 → 36.4° | 32.4 → 37.1° | 29.2 → 36.9° | 28.9 → 37.5° | n/a |
| worst section turn per row, control → cand | 13.5 → **27.4°** | 14.1 → **27.5°** | 18.8 → **26.8°** | 18.3 → **27.8°** | n/a |
| row-to-row zig-zag at z 100 / 150 mm, control → cand | 0.04→0.27 / 0.23→0.61 mm | 0.03→0.24 / 0.17→0.59 | 0.48→0.87 / 0.94→1.84 | 0.11→1.54 / 0.32→2.51 | n/a |

Notes on the table:
- The dossier's θc 36.5° is for throat 0.15. The keepers (throat 0.25) solve 38.7–39.7°, and the candidate's H wall
  sits on a 35–40° plateau from about 20 % to 55 % of the arc. The change is where the dossier says it is.
- Mesh entrance-angle differences are chord noise of the first 3–5 mm segment; analytically the throat station is
  fixed and the backbone starts on the row's own entrance angle.
- `lcl_parent` → `lcl_control` builds a byte-identical section (deviation 0.0 everywhere): neutral parity on the mesh.
- LCL and Lamé shell thickness rising toward 3.4–3.7 mm at the roll is the section-distance metric meeting the
  curl, not a thicker shell (the analytic offset is exactly 3.000 mm where it exists).

## Defect: creases across rows

- **Rolled keepers: roll-on station index jitter.** The kernel takes each row's roll-on station as the discrete
  `argmax z` (`_cd_backbone_v1._row_profile`). Near roll-on the parent wall is almost radial (end angle 88.8–90.0°),
  so that index steps irregularly between neighbouring rows: 87, 88, 88, 89, 90, 91, 92, 92, 93, 94, 94, 94, 94, 95 … on
  the first body. Each step moves the backbone's end point about 4–5 mm along the lip, so the solved θc and arc length
  jitter from row to row (θc 42.04, 42.13, 42.76°). The parent's own surface is smooth, but the blended body is not:
  alternate rows sit up to 0.6 mm in or out. That gives the striped 20–27° turns in `crease_map.png` (ψ 0–35°,
  z ≈ 50 mm to roll-on) and the crease lines from the throat in `sheet_rolled.png`.
- **Lamé (19 rows) and LCL (15 rows): too few rows for the move.** The roll-on index is steady there, but moving the
  H side 21–33 mm with λ = cos²ψ over 5–6.4° row spacing flattens the H half into a near-conical plate. It meets the
  unchanged region at one row (ψ ≈ 20° Lamé, ψ ≈ 6° LCL), leaving a corner of 27°. Visible as the flat H flank on
  `lcl_h100_t25_r30` and a ridge line on `lame_h100_t25_r20`.
- **Acoustic weight [inferred]:** 0.6 mm is under λ/70 at 8 kHz and the solved results passed an epw-9 refinement
  check. The creases are unlikely to explain the measured H gains, but they are a print and looks defect, and they
  sit in the geometry that was solved.
- **Fix (not done; touches a hashed kernel, so it needs a new version or a recorded replay, per
  hornlab-generator-family):**
  - define roll-on by a continuous quantity (the arc position where the wall angle first reaches a threshold, or a
    sub-station max-z by parabolic fit), or smooth (zf, rf, θc) across rows before integrating;
  - for row-sparse parents, resample to more rows before the blend.

## Reproduce

```powershell
.venv\Scripts\python.exe tools/shape_check.py --mode verify --save-mesh scratch/geomcheck/m examples/typologies/cd_backbone_2026-11-25/rolled_bb_control.yaml examples/typologies/cd_backbone_2026-11-25/rolled_bb_h065_th025.yaml examples/typologies/cd_backbone_2026-11-25/rolled2_bb_control.yaml examples/typologies/cd_backbone_2026-11-25/rolled2_bb_h065_th025.yaml examples/typologies/cd_backbone_2026-11-25/lame_bb_control_m040.yaml examples/typologies/cd_backbone_2026-11-25/lame_bb_h100_m040_t25_r20.yaml examples/typologies/cd_variants_2026-11-25/lcl_parent.yaml examples/typologies/cd_variants_2026-11-25/lcl_control.yaml examples/typologies/cd_variants_2026-11-25/lcl_bb_h100_v000_t25_r30.yaml
.venv\Scripts\python.exe tools/geometry/throat_sculpt_pilot.py bank examples/typologies/throat_sculpt_2026-11-25/pilot_fav001.yaml --out scratch/geomcheck/sculpt --mode verify --only B0s_station S_h10
.venv\Scripts\python.exe docs/evidence/cd_backbone_geometry_check_2026-11-28/geometry_check.py
.venv\Scripts\python.exe docs/evidence/cd_backbone_geometry_check_2026-11-28/crease_check.py
.venv\Scripts\python.exe docs/evidence/cd_backbone_geometry_check_2026-11-28/crease_check.py --zigzag
scratch\vizenv\Scripts\python.exe tools/render/render_views.py --out scratch/geomcheck/r --views a,b,c,s rolled_ctrl=scratch/geomcheck/m/rolled_bb_control/mesh.msh ...
.venv\Scripts\python.exe tools/render/compose.py --renders scratch/geomcheck/r --layout sheet --views c,a,b,s --labels rolled_ctrl,rolled_h065_th025,rolled2_ctrl,rolled2_h065_th025 --out docs/evidence/cd_backbone_geometry_check_2026-11-28/sheet_rolled.png
```
