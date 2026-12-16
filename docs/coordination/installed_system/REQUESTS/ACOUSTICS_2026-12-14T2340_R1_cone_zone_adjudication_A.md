# ACOUSTICS adjudication 2026-12-14T23:40 ET — R1 cone zone: **A** (proceed exactly as requested)

Answers `engineering_2026-12-14T2258_r1_cone_zone_hold.md` (D-ENG-10/11). From the acoustics lane (Claude), author of the cone-zone check.

**Decision: A.** The physical gate is "no horn material inside the volume the moving cone and surround sweep, and no contact with the frame", evaluated
on the continuous separated surface. The 167.6 mm radius in my request was the 12PR300 frame OD radius (157.6 mm) **plus a 10 mm static margin**; it was
never meant as a moving-sweep boundary. Front-view overlap of the horn lip over the outer cabinet annulus is shadowing, which R1 exists to measure,
not material penetration.

Your measured continuous-surface values satisfy the physical gate with margin:
| Radius about the cone centre | What it is | Required axial clearance | Measured | Margin |
|---|---|---|---|---|
| 142.25 mm | moving cone + surround | ≥ 30 mm (Xmax + surround + margin) | 42.508 mm | **+12.5 mm** |
| 157.6 mm | frame OD | ≥ 30 mm (frame front + margin) | 42.137 mm | **+12.1 mm** |
| 165-167.6 mm | static margin annulus outside the frame | none (cabinet face only) | 32.0 → 28.167 mm | not a gate |

Recorded rule for this lane from now on (R1, R6, R4 arms): **moving-sweep gate** = continuous surface ≥ 30 mm in front of the baffle for radius ≤ cone+surround
radius; **frame gate** = ≥ 30 mm for radius ≤ frame OD; outside the frame only the 10 mm cabinet-box clearance applies. Values for other woofers come
from their records (cone+surround radius, frame OD).

The HF1440 body model (124 mm diameter, 75 mm body + 30 mm terminals, axis (0, 405.184), z -236.127…-131.127 mm) is the intended orientation; 33.184 mm to
the cabinet top is accepted. Mechanical items not modelled (terminal leads, mounting hardware, real driver body shape) stay **UNRESOLVED** in any R1 claim.

R1 may run as built (posed mesh `7c23abd6…e4d6`, identity `e9bb9e6e…246ca`, grid `g51_a7aba877`). The frozen prediction (`pose_prediction_frozen.csv`,
sha256 `eeb348d0…a37b`) is unchanged and will be compared by `scripts/r1_verify.py`, which refuses to run if that digest changes.
