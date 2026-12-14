# Freestanding placement — stored-mesh renders (2026-12-14)

Owner correction implemented per `docs/handoffs/FREESTANDING_PLACEMENT_EXECUTE_FIRST_2026-12-14.md`:
front-view (2-D) overlap is not a collision; only finite 3-D penetration,
sub-`c_req` exact clearance, or moving-sweep interference refuses a pose.

## What was rendered

Actual stored geometry, no invented shapes and no fresh meshing/solves:

- Horn: `system_runs/system/ref_case/horn_full/lecleach_rollback_1in_v6_9e02db06ecc3/mesh.msh`
  (the Nov22 `SD1D1001` horn, same mesh as `docs/evidence/horn_over_cabinet_2026-11-22`).
- Cabinet body: vendored compiled exterior
  (`tests/system/fixtures/placement/bl_horn_assembly/exterior.msh`, 320×500×360 mm);
  exact clearance uses the declared cabinet **box** solid (`exact_triangle_box_v2`).
- Woofer: 12PR300 frame OD 315.2 mm, depth 140.6 mm, centre y = 98 mm (Nov22 record);
  cone disc = 260.5 mm area-equivalent moving diameter from Sd, labelled proxy.

Tool: `tools/system/freestanding_render.py` (front / side / plan / perspective per pose,
same geometry in every panel). Numbers: `measurements.json`.

| Pose | Translation (x,y,z) mm | Cabinet exact | Frame exact | Cone-disc projection overlap | Verdict |
|---|---|---|---|---|---|
| P1 above (`01_above_top_P1.png`) | (0, 369.673, 0) | ≥ cutoff (50 mm, not exact) | ≥ cutoff | 0 % | CLEAR (cabinet/frame only) |
| P2b overhang (`02_overhang_front_P2b.png`) | (0, 268.674, 13) | 10.440 mm | 10.000 mm | 9361 mm² (17.6 % of disc) | CLEAR (cabinet/frame only) |
| P3 forward (`03_cone_overlap_clear_P3.png`) | (0, 268.674, 40) | 37.121 mm | 37.000 mm | 9361 mm² (17.6 %) | CLEAR (cabinet/frame only) |
| P2 refused (`04_true_collision_refused_P2.png`) | (0, 268.674, 0) | 2.724 mm | 0.000 mm, intersecting | 9361 mm² (17.6 %) | **REFUSED** |

`measurements.json` records `qualified_verdict` explicitly
(`CLEAR_CABINET_FRAME_ONLY__SWEEP_SUPPORT_UNPROVEN`): mechanical clearance PASS
here means cabinet+frame exact solids only — excursion and support remain
UNPROVEN and are never folded into a bare CLEAR.

## Reading the renders

- **Front view** is where the owner's photo lives: the horn disc overlaps the cabinet
  outline and the (dashed red) cone disc. That overlap is a 2-D projection and is
  reported as the shadow diagnostic only — it never refuses a pose.
- **Side view** is where physical clearance lives: at P2b/P3 the horn material that
  projects inside the cone disc sits at z ≥ 101.6 mm (P2b) / 128.6 mm (P3) in front of
  the baffle plane `z=0`, far ahead of the frame solid (z ≤ 0) and any cone sweep.
  At P2 the throat reaches the frame plane and intersects the frame prism — correctly
  refused even though its front view looks identical to P2b.

## Caveats (unchanged from the Nov22 record)

- P2b cabinet gap here is 10.440 mm against the declared **box** solid; the Nov22
  record's 10.000 mm was measured against the compiled BL exterior mesh. P3 matches
  the recorded 37.121 mm. Cabinet-fit/calibration caveats in the Nov22 README stand.
- Cone sweep (surround height + declared one-way `xmech`) is **undeclared** for the
  12PR300 catalog geometry, so sweep clearance at these poses is UNPROVEN, not PASS.
  The 1.5·Xmax fallback remains a labelled proxy and is not used as proof.
- Support at P2b/P3 is `unmodeled_cantilever` (unverified). Nothing here is promoted
  to product-ready, and no acoustic claim is made: shadowing must be decided by a
  phase-correct installed evaluation later.
