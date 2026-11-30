# What the throat-sculpt operators actually do to the throat (2026-11-28)

Scope: the `throat-sculpt-v1` kernel (`hornlab_search/design/generators/_throat_sculpt_v1.py`) as applied in the
FAV-001 pilot (`examples/typologies/throat_sculpt_2026-11-25/pilot_fav001.yaml`). Geometry only, CPU only, no solve.
Every curve is taken from the rows the pilot's own builder (`tools/geometry/throat_sculpt_pilot.py build()`) emits,
which are the rows that were meshed and solved; the 3D views are of the built verify meshes. Labels: [measured] =
computed here from those rows or meshes; [inferred] = an explanation not tested by a solve.

- [throat_anatomy.png](throat_anatomy.png): for 8 cases, the first 80 mm: H, 45° and V wall radius (dotted = station
  control), H and V wall angle, section area, and full-circle sections at z 0–50 mm. Numbers: [throat_anatomy.json](throat_anatomy.json).
- [throat_3d_sheet.png](throat_3d_sheet.png): built meshes, looking into the throat and in a half cut-away.

## The two operators, in plain terms

**Slot (`ts_slot_*`), "flare-onset delay".** Up to depth D(ψ) the wall is held on the 2° source cone, a short
36 mm tube. Between D and `z_rec` = max D + 40 mm it has to catch up with the parent, so it flares more steeply
than the parent. After `z_rec` it is the parent. A slot is therefore "hold, then kick": [measured] in S_h10 the H wall
sits at 2° for 17.5 mm and then peaks at 45° (the control peaks at 34°). The section area lags the control by up
to 26 % (S_h10), 36 % (S_h20) and 46 % (S_four30). Nothing goes below r0. S_four30 holds both axes on the cone
for about 35 mm: a 36 mm pipe 35 mm long, then a 59° / 48° flare.

**Radial sculpt (`ts_c2/c4/c6`), the "pinch".** `r += r0 · w(z) · (c2 cos2ψ + c4 cos4ψ + c6 cos6ψ)`. With c2 alone, the
H wall goes in and the V wall goes out by the same amount, so every "H pinch" is an ellipse that also blows the V
wall outward. [measured]:

- P20_h: the H wall turns inward at −31° just after the driver (z 3–10 mm), down to 0.80 r0.
- P20_h: the V wall jumps out at +44° for about 8 mm (+0.31 r0), then stalls near 0° (−1° to +3°) for about 11 mm
  until the parent catches up. The V wall forms a bulb, then a parallel-walled section.
- X_bldlike_h: V +0.58 r0, with the V wall at about 0° around z 45–50 mm.
- P20_v is the same with H and V swapped.

**"Free area" (P*) vs "area preserved" (PA*) are nearly the same geometry.** Because cos2ψ adds as much on V as it
takes from H, the free-area cases already keep area within −0.3 % / +3.5 % of the control [measured]. The P20_h /
PA20_h difference in J (14.07 vs 11.61) is not explained by an area difference.

**None of the pinches reproduces the ST260-BLD reference.** In the CAD, the unpinched axis flares smoothly and fast
(r/r0 from 1 to about 3.5 over 60 mm) with no stall (`../throat_sculpting_2026-11-25/atlas_sections.png`, last
panel). Here the opposite axis gets a bump that stalls while the parent catches up.

## Construction defect found: the H-only slot also changes V [measured]

`slot_depth()` uses `|cos ψ|^(2p)`. In floating point, cos(π/2) is 6e-17, not 0, so D(90°) = 1.4e-64, not 0. The
kernel's skip (`if D[i] <= 0.0: continue`) therefore never fires for the V row, and the V row is sent through
`slot_map(z, D≈0, z_rec)`.

That map is not the identity as D → 0. Its quintic has B'(0) = 0 for every D, so a zero-depth slot still holds the
wall on the source cone and then makes it catch up by `z_rec`:

```
slot_map D=0    : [ 0.  5. 10. 15. 20. 25. 30. 35. 40. 45. 50.]
slot_map D=1e-64: [ 0.    0.26  1.81  5.22 10.5  17.19 24.62 32.07 38.91 44.83 50.  ]
```

Consequence: in every slot case, every row is delayed, including those the case names as untouched.

| case | V row (labelled untouched or less touched): largest inward shift vs the control |
|---|---|
| S_h10 "slot H 10 mm" | −1.98 mm at z 24 mm (−8.8 %) |
| S_h20 | −2.71 mm at z 28.5 mm (−11.3 %) |
| C_slot_pinch | −1.94 mm at z 35.5 mm (−7.3 %) |
| S_four30 | −9.25 mm at z 44.8 mm (−30.5 %; V had a 30 mm slot by design, but the delay is larger than D alone implies) |

The built-mesh check found the same thing independently (S_h10 V-meridian pre-roll deviation 1.87 mm,
`../cd_backbone_geometry_check_2026-11-28/geometry_check.json`).

The pilot's one positive result therefore needs re-reading. S_h10 lifts 8 kHz H 69 → 79°, but **its V at 6.3 kHz
fell 58 → 48°** (pilot_table.md), and its V wall was also delayed. The case was not an H-only slot as labelled.
[inferred] The V loss at 6.3 kHz is plausibly that unintended V delay, not a cost of the H slot itself.

A correct H-only slot needs a kernel fix, because changing `_throat_sculpt_v1.py` changes the digest of the
`throat_sculpt_v1` kind (see the hornlab-generator-family skill). Two parts:
- treat D below a small tolerance as 0;
- make the remap tend to the identity as D → 0, for example `m = z` blended by a weight that vanishes with D, or
  B'(0) = D-dependent.
This is not done here.

## Other construction notes [measured]

- The pinches are carried by 3 mm core stations, so the emitted wall is a polyline. In P20_h the H wall angle jumps
  from −31° to +20° across one or two 3 mm segments (see the stair steps in the angle panels). Below λ/10 even at
  12 kHz, but a real corner in the printed part.
- The driver circle and tangent are kept by both operators (slot: exact source cone; sculpt: w, w', w'' = 0 at z0 = 0).
  The topology of every built mesh is clean: 0 non-manifold, 0 open or orientation faults, 0 self-crossings in 7
  meridian and 40 axial sections (pair 5 in the backbone geometry check).

## Reproduce

```powershell
.venv\Scripts\python.exe tools/geometry/throat_sculpt_pilot.py bank examples/typologies/throat_sculpt_2026-11-25/pilot_fav001.yaml --out scratch/geomcheck/sculpt --mode verify --only B0s_station S_h10 S_h20 S_four30 P20_h PA20_h P20_v X_bldlike_h X_bldfit_h
.venv\Scripts\python.exe docs/evidence/throat_sculpt_anatomy_2026-11-28/throat_anatomy.py
scratch\vizenv\Scripts\python.exe docs/evidence/throat_sculpt_anatomy_2026-11-28/throat_3d_views.py
.venv\Scripts\python.exe docs/evidence/throat_sculpt_anatomy_2026-11-28/compose_views.py
```
