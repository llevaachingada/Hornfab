# Build note — `521ba24f0c73` (500 x 390 mm compact favourite)

One favourite horn, exported as a printable part. The machine-checked numbers are in
[`summary.json`](summary.json) under `HOME500`; the files are
`HOME500_521ba24f0c73.step` / `.stl` and `HOME500_521ba24f0c73_sec00` … `_sec11` (STEP + binary
STL each). The four-view sheet is [`sheet_521ba24f0c73.png`](sheet_521ba24f0c73.png).

**This is a geometry export, not a promise that a printed horn measures like the BEM result.**

## The part

| | |
|---|---|
| Envelope (x, y, z) | 500.0 x 390.0 x 294.3 mm (the 294 includes the 8.1 mm rear flange; the horn body alone is 286 mm deep) |
| Material volume | 0.918 L at the design's 3 mm wall |
| Throat | 36.0 mm bore (1.4-inch driver), measured open: the axis point at the throat plane is 18.0 mm from the solid |
| Wall | measured minimum 2.35 mm (the generator's 3 mm is an in-plane meridian offset, not a guaranteed normal wall) |
| Inner surface | matches the solved mesh: p95 0.009 mm, max 0.041 mm |
| Flange | 118 mm OD plate, 8.1 mm thick, 36.0 mm bore, **no bolt holes** |
| Valid / watertight / self-intersection | yes / yes / none |
| Sections | 12 closed solids, all bboxes within 250 mm; volumes sum to 99.93 % of the part |

## Why there are no bolt holes

The brief (`fav008_compact500_xo1000_v11cd_pm5const`) names no specific compression driver, so
there is no published mounting pattern to copy for this horn. Per the plan, the part is exported
with a plain flange plate and no holes rather than inventing a pattern. The plate is 118 mm OD,
which is the common 102 mm bolt circle plus an 8 mm rim, so it can be drilled for the driver you
pick. For a FaitalPRO HF1440 (35.8 mm exit, 4 x M6 on 102 mm PCD), drill four 6.6 mm clearance
holes at radius 51 mm on the flange's driver face. The driver face sits 0.1 mm behind the throat
plane (a gasket recess); the 0.1 mm step is deliberate and does not obstruct the bore.

## Section map

The split is equal bins per axis (250 mm bed): one x plane at x = 0, one y plane at y = 0, one z
plane at z = 139.0. The rolled lip produces four small tabs in addition to the eight main
quadrants.

| # | What it is | x span (mm) | y span (mm) | z span (mm) | Volume (cm3) |
|---|---|---|---:|---:|---:|---:|
| 0 | mouth, +x +y | 0 … 250 | 0 … 195 | 109.3 … 286.2 | 173.9 |
| 3 | mouth, +x −y | 0 … 250 | −195 … 0 | 109.3 … 286.2 | 173.9 |
| 6 | mouth, −x +y | −250 … 0 | 0 … 195 | 109.3 … 286.2 | 173.9 |
| 9 | mouth, −x −y | −250 … 0 | −195 … 0 | 109.3 … 286.2 | 173.9 |
| 1 | throat/flange, +x +y | 0 … 122.9 | 0 … 70.8 | −8.1 … 139.0 | 51.9 |
| 4 | throat/flange, +x −y | 0 … 122.9 | −70.8 … 0 | −8.1 … 139.0 | 51.9 |
| 7 | throat/flange, −x +y | −122.9 … 0 | 0 … 70.8 | −8.1 … 139.0 | 51.9 |
| 10 | throat/flange, −x −y | −122.9 … 0 | −70.8 … 0 | −8.1 … 139.0 | 51.9 |
| 2 | lip tab, +x +y | 243.9 … 250 | 0 … 72.7 | 112.9 … 139.0 | 3.6 |
| 5 | lip tab, +x −y | 243.9 … 250 | −72.7 … 0 | 112.9 … 139.0 | 3.6 |
| 8 | lip tab, −x +y | −250 … −243.9 | 0 … 72.7 | 112.9 … 139.0 | 3.6 |
| 11 | lip tab, −x −y | −250 … −243.9 | −72.7 … 0 | 112.9 … 139.0 | 3.6 |

The four lip tabs are cut off the mouth edge by the z = 139 plane because the FAV-008 mouth rolls
back below that plane. Each tab glues to its mouth quadrant on the z = 139 face; they are small
but closed solids, not slivers of a broken boolean (the section volumes sum to the part within
0.07 %).

## Print settings (starting point, PETG)

* 0.4 mm nozzle, 0.2 mm layers, 4 perimeters, 25–35 % gyroid; raise to 5 perimeters or local
  100 % infill at the thin lip (the measured minimum wall is 2.35 mm).
* 250 x 250 mm bed. The mouth quadrants are 250 x 195 x 177 mm; the throat quadrants
  123 x 71 x 147 mm; the tabs 6 x 73 x 26 mm.
* Orient each section so a flat cut face is on the bed. Print the mouth quadrants with the cut
  face down and the bell opening upward; use supports on the outside, not on the inner acoustic
  wall, where you can avoid it.
* Glue with epoxy or CA. Dry-fit first; the cut planes are the mating faces. Glue the throat
  quadrants into a ring, the mouth quadrants into a ring, join the two rings at the flare, then
  add the four lip tabs last. Sand the outer joints flush; do not sand the inner surface except
  at the joint line.

## Checks before and after printing

* Throat bore: 36.0 mm; the bore is open (measured clearance from the throat axis to the solid
  is 18.0 mm, not 0).
* Minimum wall 2.35 mm. If that is too thin for your material or print, re-export with a
  thicker outer wall — the inner surface does **not** move:

  ```powershell
  hornlab-search export-step --run <run> --top 1 --out <dir> --wall-mm 5
  ```

  On FAV-001 the 5 mm option measured a 3.90 mm minimum wall and the same inner surface; expect
  the same relationship here.
* Inner-surface check: the exported inner sheet is the solved inner surface to p95 0.009 mm,
  max 0.041 mm (0.02 mm tessellation method). Do not "correct" the inner surface by sanding it.

## Limits

* Sections are butt-glued, not bolted. No bolt holes cross the section faces.
* The 2.35 mm minimum wall is below the design's nominal 3 mm; it is reported, not hidden.
* Printed acoustic performance is not claimed to match the BEM prediction.
