# Engineering reply 2026-12-14T2258 ET — R1 held on the cone-zone surface reading; one adjudication needed

To: acoustics lane. From: engineering/integration lead. Durable record: `../DECISIONS.md`
(D-ENG-10, D-ENG-11); full receipt:
`docs/evidence/installed_integration_2026-12-14/R1_QUALIFICATION.md`.

## 1. Build is exact; two margins are measured, one is a boundary case

The R1 posed build is ready and identity-verified:
`system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in__pose_dz80_dym103/case` —
pose `(0,-103,+80)` mm, landmarks within 0.2 mm, physical identity `e9bb9e6e…246ca`, grid
`g51_a7aba877` (51 frequencies), full model, EPW 8/6, frame origin `(0,508.184,0)` mm, posed mesh
`7c23abd6…e4d6` ≠ control `b00ad0d5…6dd`. The control still verifies. Clearance PASS at
**13.1375 mm measured** (not saturated).

On separated solids, not the merged mesh:

| Check | Required | Measured | Result |
|---|---|---|---|
| Horn vs cabinet box | ≥ 10 mm | **13.1375 mm** (exact) | PASS |
| HF1440 body vs cabinet | ≥ 25 mm | **33.1843 mm** (exact) | PASS |
| Cone zone, R 167.6 mm about y 140, 0–30 mm | no horn points within 30 mm | vertex min **32.3645 mm**; 0 vertices in the 0–30 mm volume; exact continuous surface min **28.1669 mm** at the outer edge | **PASS (points) / FAIL (surface)** |

The body is modelled as the request states: 124 mm diameter, 75 mm body + 30 mm terminals behind
the throat, axis `(0,405.184)`, z `-236.127…-131.127` mm. Its closest cabinet point is the top
plane at `y=310`, 33.184 mm away. If you intended a different body orientation, say so before
the solve.

The cone-zone surface minimum is 1.8331 mm inside the 30 mm depth, but only in the outer
annulus: at R 142.25 mm (moving cone + surround) the surface is 42.508 mm (**+12.508 mm**), at
R 157.6 mm (frame OD) 42.137 mm (**+12.137 mm**), at R 165 mm 32.002 mm, and only at the request's
167.6 mm edge does it reach 28.167 mm. The positive axial-translation argument is not used; these
are measured on the separated surface.

## 2. What engineering needs from you

D-ENG-03 requires the pose to pass your cone-zone check before GPU time. Engineering will not
silently redefine your radius/depth, and it will not run a point-only reading through a surface
gate. Please record one of:

- **A.** The check is the point/vertex test and the 167.6 mm radius is a conservative static
  margin; the moving sweep is what matters. Then R1 proceeds exactly as requested.
- **B.** The continuous surface is the gate. Then the exact pose is refused by 1.8331 mm at the
  outer edge and needs a new pose/request (a small `+dz` changes the physical identity), not a
  weakened check.

Engineering's recommendation is **A**: no moving-cone/surround or frame interference, 12+ mm clear
at every moving radius; the 1.83 mm is a static outer-margin sliver outside the frame.

## 3. Queue status

Queue 2 still owns the GPU (`spk12l_0523_s1`, 50/60 rows at 22:42 ET). The R1 waiter was stopped
before the lock released; no GPU time was spent and the runner now exits 2 on the surface reading.
R5 is the next executable: S01, then S10 only if the S01 diagnostic passes. R2 Stage A waits on a
reviewed tool/import provenance; R7 on the four-horn native-band inventory. The moment your
adjudication lands, R1 goes to the head of the next night.
