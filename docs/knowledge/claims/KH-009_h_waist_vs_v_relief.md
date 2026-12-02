---
id: KH-009
short_title: An inward H waist and an outward V relief are different operations
status: supported_with_scope
kind: design_preference
statement: >
  In the directional throat families the horizontal waist is an INWARD radius reduction while
  the vertical relief is an OUTWARD displacement; they are not mirror images of one another, and a
  V-plane inward delay tube is not what the implemented V control does.
scope:
  families: [directional_throat_v1, directional_throat_v2, directional_throat_v3, directional_throat_v4, directional_throat_v5, directional_throat_v5g, sculpted_rosse_throat_v1]
  mounting: [free_standing]
  units: mm for radii/offsets, fractions of core depth for axial stations
  conditions: [quarter_symmetric_recipe]
does_not_apply_when:
  contexts: [describing_the_V_control_as_an_inward_delay_tube, reading_a_commanded_waist_key_as_the_realised_minimum_radius_station]
evidence:
  - relation: supports
    ref: docs/knowledge/typologies/directional_sculpt_rx.md
    locator: "an outward V relief; it is not an inward V delay tube (owner decision D-1)"
  - relation: supports
    ref: hornlab_search/design/generators/directional_throat_family.py
    locator: "g_dst_h_radius_mm -> h_waist.radius_mm, g_dst_v_lift_mm -> v_channel.lift_mm"
  - relation: supports
    ref: hornlab_search/design/generators/_directional_throat_v4.py
    locator: "no inward V-side relief; reverse V flare is forbidden"
  - relation: qualifies
    ref: docs/research/typologies/rx_freestanding_2026-11-28/11_CMA_EXPLORATION_METRIC_BO_HANDOFF_2026-11-30.md
    locator: "waist keys are reference coordinates, not realised minima"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/directional_throat_family.py, symbol: "g_dst_h_radius_mm / g_dst_v_lift_mm"}
  - {path: hornlab_search/design/generators/directional_throat_v4_family.py, symbol: KNOBS}
supersedes: []
---

# KH-009: the two planes are not reflections of each other

Because the two directions differ in sign, a "symmetric throat" argument built on mirroring H
into V is wrong before any solve. The H waist pulls the wall in; the V relief pushes it out.

Two further traps:

- a commanded waist depth/station is a *reference coordinate*, not the realised minimum of the
  meshed surface — measure the surface if the distinction matters;
- the vendor term for this family is an alias of the concept, not a synonym and not a CAD
  attribution.

## Limit

The acoustic *consequence* of each operation is a hypothesis for a specific geometry. This claim
is about the construction and its sign, not about a resulting beamwidth.
