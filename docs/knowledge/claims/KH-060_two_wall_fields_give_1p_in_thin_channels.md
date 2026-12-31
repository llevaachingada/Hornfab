---
id: KH-060
short_title: In a channel thinner than half a wavelength, path stretch and gap thickness together allow an exact one-parameter wave between curved side walls
status: supported_with_scope
kind: physical_principle
statement: >
  For a rigid channel thin enough that pressure does not vary across the gap, any chosen set of wave fronts on its middle surface
  can carry a one-parameter wave at every frequency at once, provided two quantities are set at each spot: the path between
  neighbouring fronts is equal all along the front (stretch, by corrugating out of plane) and the product of gap thickness and
  strip width follows one area law (thickness). These are Putland's two existence conditions applied to a bent surface.
scope:
  families: []
  sources: [SRC-GP-US11626098B2, SRC-PUTLAND-TEL01546159, SRC-SALFORD-1318281]
  mounting: [internal_to_driver_or_lens]
  band_hz: [1000, 20000]
  units: "dB and degrees of phase across the outlet front"
  conditions: ["rigid walls", "gap below half a wavelength", "stretch of 1 or more", "ideal flat input front", "lossless"]
does_not_apply_when:
  families: []
  contexts:
    - "an open horn with a single surface: there only planes, cylinders and spheres are exact"
    - "the part of the wave after it leaves the last thin channel"
    - "control of the plane across the channel stack, unless the stack is fanned"
evidence:
  - relation: supports
    ref: "docs/evidence/lensguide_checks_2026-12-30/README.md"
    locator: "checks 1 to 3"
    note: "[calculated] two ideal quantities: 0.00 dB, 0.0 degrees. Real corrugation: 2.0 dB with 6 crests, 0.8 dB with 14, against 12.3 dB"
  - relation: supports
    ref: "SRC-PUTLAND-TEL01546159"
    locator: "sections 4.2 and 5.1 to 5.5"
    note: "[published, sections read] existence conditions, and the proof that flat space allows only three shapes"
  - relation: supports
    ref: "SRC-GP-US11626098B2"
    locator: "summary; steps 1 to 10; Figs. 3 and 4"
    note: "[published, full text read] the construction. Maker's simulations, no measurement"
  - relation: supports
    ref: "SRC-KTH-GEODESIC-2022"
    locator: "sections I and II"
    note: "[published] microwave version of the same device, built and measured"
review: {by: parent, on: 2026-12-30, level: checked}
code_anchors: []
supersedes: []
---
Note for the wave-first lane: its claim KH-053 (branch `claude/eloquent-mendel-inyaoo`) that no wall fits a chosen beam stays true for one open
surface. This is the way round it. Dossier: [Lensguide](../../research/typologies/lensguide_1p_2026-12-30/README.md).
