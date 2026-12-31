---
id: KH-052
short_title: For a rigid wall, two wall pressures give the effect of every wall push (adjoint); no solver shape derivatives needed
status: supported_with_scope
kind: physical_principle
statement: >
  For a sound-hard horn at one frequency, the first-order change of the pressure at a listening point caused by moving the
  wall outward by dn is the wall integral of dn (k^2 p q - grad_t p . grad_t q), where p is the wall pressure with the
  driver on and q the wall pressure with a unit point source at the listening point. For throat loading q equals p, so no
  second solve is needed. One factorization per frequency serves all listening points and any number of wall movements.
scope:
  families: []
  sources: ["ideal flat 36 mm and 25.4 mm source caps"]
  mounting: [free_standing, "horn on a box with a woofer (one horn)"]
  band_hz: [826, 12700]
  units: "Pa per mm of normal wall movement"
  conditions: ["rigid walls", "steps up to 3 to 4 mm, then solve again", "6 elements per wavelength with curved reading of the wall pressure"]
does_not_apply_when:
  families: []
  contexts:
    - "absorbing, porous, vibrating or otherwise non-rigid walls"
    - "large moves: 6 mm on a raw throat failed (predicted 1.97, solved 3.73)"
    - "a claim that the result is the best horn: it finds the nearest good shape"
evidence:
  - relation: supports
    ref: "docs/evidence/field_first_2026-12-29/LEDGER.md"
    locator: "L11, L12"
    note: "[measured-here] five wall moves really solved: miss under 1 % at 1 and 4 kHz, 3 to 5 % at 12.7 kHz; 12 archived GPU probes predicted from one CPU solve, correlation 0.999"
  - relation: supports
    ref: "docs/evidence/field_first_2026-12-29/LEDGER.md"
    locator: "L28"
    note: "[measured-here] horn tuned this way, solved on the project GPU solver: 0.463 against 0.762"
  - relation: supports
    ref: "docs/evidence/field_first_2026-12-29/LEDGER.md"
    locator: "L35, L38"
    note: "[measured-here] complete-speaker score predicted within 0.02 for steps up to 3 mm; a small pulsating ball replaces the point source within 0.3 % up to 6.2 kHz, on CPU only"
  - relation: supports
    ref: "SRC-CAD-2021103126"
    locator: "section 3, shape derivative and adjoint field"
    note: "[published] same kind of derivative for acoustically hard objects in 3D with boundary elements"
  - relation: qualifies
    ref: "SRC-UDAWALPOLA-NME2132"
    locator: "abstract"
    note: "[published] adjoint horn optimization for efficiency and directivity existed in 2008; forcing directivity cost much efficiency"
review: {by: parent, on: 2026-12-29, level: checked}
code_anchors:
  - {path: hornlab_search/solve/beat.py, symbol: solve_traced}
supersedes: []
---
This corrects older plan text that says adjoints need changes inside BEAT. They do for general shape derivatives; for rigid walls two
wall pressures are enough. Guide and decision tree: [ADJOINT_METHOD.md](../ADJOINT_METHOD.md). Not a project module yet.
