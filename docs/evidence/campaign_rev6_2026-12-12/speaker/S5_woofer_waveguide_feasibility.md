# S5 — shallow woofer waveguide: feasibility note (one page)

> **Overtaken 2026-12-27.** The missing generator now exists as research code and the pilot ran: [results](../../one_surface_2026-12-27/README.md). One claim below is wrong: a rigid flare needs no new solver tag, it is ordinary wall.

Rev 6.2 §11 OD-15 allows a woofer-waveguide pilot, up to 4 installed cases from the speaker budget,
**"if S5 shows the tools support it"**. This note answers that condition. No solve was run for it.

## Verdict

**Not supported by the current tools.** A shallow waveguide is a flared, *non-moving* baffle surface
around the cone. The installed-solve generator has no parameter for it, and the nearest-looking
parameter is a different physical object. Running the pilot today would model a bigger cone, not a
waveguide, and would produce an installed score that looks authoritative and is wrong.

## Why, concretely

- The cabinet surface comes from Boundary Lab's reference project, driven by `BOXES[box]`
  (`hornlab_search/system/speaker_solve.py`). Its cavity parameters are `cap_diameter_m`,
  `cone_depth_m`, `surround_width_m`, `port_*`, `wall_m`, `driver_diameter_m`, `driver_y_m`.
- `surround_width_m` and `cone_depth_m` are **moving-surface** fields: they are members of
  `GEOMETRY_REQUIRED_FIELDS` in `hornlab_search/system/boundarylab/motor_map.py`, i.e. they shape the
  tagged cone (tag 3), whose area sets the woofer's radiation and whose motion the BEM drives.
  Widening the surround therefore enlarges the driven piston. A waveguide is the opposite: a fixed
  flare that loads the *same* piston.
- Because the tag-3 area is what the score's woofer channel is normalised against, a "waveguide"
  built from `surround_width_m` would silently change the driver the score is about. That is exactly
  the failure mode S2's own readout avoids by normalising each driver to its own on-axis response.
- Nothing in the stored or in-loop path can tag a baffle flare separately (tags are 1 wall,
  2 throat, 3 cone, 4 port), so a flare would also have to be a new surface tag with a new solver
  convention — a solver/mesher change, which the standing rules forbid.

## What the campaign already knows about the thing a waveguide would buy

The pose variants in S2 (`S2_readout.md` (e)) are the cheap part of the same question: forward-only
horn offsets of 25/50/100 mm are neutral (ΔL_spk ≤ +0.016), while a 50 mm vertical offset costs
+0.179/+0.208 L_spk and flips the best slope LR2→LR4. So horn–woofer geometry does move the score, and
the vertical axis is the sensitive one. A woofer waveguide would attack the same coupling from the
other side (woofer pattern near the crossover), but the current model cannot express it.

## If the owner wants it anyway

Minimum honest path, in this order, none of it started:
1. A cabinet-surface generator that emits a separate non-moving flare tag with the cone tag unchanged,
   and a solve convention for that tag (Boundary Lab fork, `docs/guides/FORKS.md` route).
2. A parity case: flat baffle vs flare with identical cone tag area, proving the only difference is the
   flare.
3. Only then the 4 installed cases OD-15 allows, compared at equal budget against the flat-baffle parent
   with the same woofer, cabinet width and pose.

Until step 1 exists, the honest answer to OD-15 is **decline the pilot for this campaign**; spend the
four cases on the narrow-cabinet variants instead, which the tools do support
(`S5_cabinet_width_variants.md`, meshes built and audited, no solve yet).

## Two physical points carried forward from the width variants (not acoustic claims)

- `12in_narrow` (0.372 m) leaves **10.4 mm** of baffle land per side outside the 315.2 mm frame.
  Justified as a design choice, not by any repo constant; grow the box if a gasket needs more.
- The stored 10-inch box puts the 261 mm frame at `driver_y = 179 mm` in a 620 mm-high cabinet:
  **0.5 mm** to the top edge. That is inherited, unaffected by width, and must be fixed (height or
  `driver_y`) before any 10-inch build package. It also means a 10-inch SPK-10C package cannot reuse
  this box height unchanged.
