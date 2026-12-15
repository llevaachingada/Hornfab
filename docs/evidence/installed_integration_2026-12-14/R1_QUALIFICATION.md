# R1 posed placement: qualification receipt and hold (2026-12-14)

> **UPDATE 2026-12-15 00:45 ET — the R1 night from `rev6h` refused the existing case; root cause
> found and fixed.** The physical identity hashed the verified-pose `horn_mesh_path` spelling:
> canonical `system_runs/...` (`e9bb…`) versus the frozen runtime's absolute
> `C:/.../system_runs/...` (`db07…`). `_built_only_matches` correctly refused to overwrite.
> `speaker_fitness._portable_pose_path` now normalizes absolute paths under the canonical
> `system_runs`/`runs` junction to repo-relative POSIX; the old `e9bb…` identity is preserved and
> a focused test pins it. The fresh `_r1b` build has identity `e9bb…`, grid `g51_a7aba877`, 51
> frequencies and all checks PASS; the existing authorized solve is scheduled from `rev6j` in the
> live chain. The original built case and the `_r1a` bug build are preserved. Full cause:
> `R1_RECOVERY_2026-12-15.md`.

> **UPDATE 2026-12-14 23:45 ET — adjudication A received; R1 is unblocked.** The acoustics lane
> (author of the cone-zone check) answered `engineering_2026-12-14T2258_r1_cone_zone_hold.md` with
> **A**: the physical gate is the continuous surface inside the moving cone+surround radius and the
> frame radius; the 167.6 mm radius is the frame radius + 10 mm static margin and is not a moving
> boundary. On that rule the exact pose passes: moving cone+surround (R 142.253 mm) **42.5075 mm**
> and frame (R 157.6 mm) **42.1371 mm** against the 30 mm envelope. The 167.6 mm surface minimum
> **28.1669 mm** stays published as a diagnostic (shadowing, not penetration). The gate in
> `tools/analysis/r1_pose_solve.py` now implements the adjudicated rule and exits 0; R1 is queued
> from frozen `rev6h`. The sections below are the historical hold record and remain accurate for
> the point/surface readings; the "why R1 is held" section is superseded by this adjudication.

**Status: HELD — no GPU solve, no `fields.npz`.** The request's pre-solve cone-zone check is not
met on the continuous surface. The R1 runner now computes all three request margins on separated
solids and refuses the solve (exit 2); the queued waiter was stopped before Queue 2 released the
lock. Nothing in Queue 2 was touched.

Request: `docs/coordination/installed_system/REQUESTS/ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md` R1.
Decision: `D-ENG-03` (R1 accepted conditionally). Owner amendment: freestanding placement,
2026-12-14 (`AGENTS.md`).

## 1. Exact assembly and identity

| Field | Value |
|---|---|
| Source control | `system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in` |
| Control mesh sha | `b00ad0d549ba538c82f8d9ff2b5bc3f419a22da087d3b533669524095a1364dd` (still verifies) |
| Posed case | `system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in__pose_dz80_dym103/case` |
| Posed `case.json` | `.../case/case.json` (status `built`, no fields) |
| Posed mesh sha | `7c23abd6d12f19c39bd9c7df94ab7934e8c6c149b7e8a667dcb0a63838a1e4d6` (differs from control) |
| Physical identity | `e9bb9e6ee719d302c9596b208fc785befdd1c6be9d252de0cc0cf30891b246ca` |
| Grid | `g51_a7aba877`, 51 frequencies, full model |
| EPW | horn 8, cabinet 6 |
| Frame origin | `(0, 508.184326, 0)` mm (frozen nominal) |
| Pose offset | `(0.0, -103.0, +80.0)` mm |
| Pose translation | `(0, 405.184326, -131.127046)` mm |
| Landmarks | throat z `-131.127` (request `-131.13`), mouth front `+80.000`, axis y `405.184` |
| Clearance | policy `geometry_first_placement_freestanding_v1`, digest `21e4f37c7aac6255`, PASS, **13.137501 mm measured** (not saturated) |
| Mesh | 15,542 points, 31,076 triangles; tags 1/2/3/4 = 29,418/104/1,142/412 |
| Runtime of this build | canonical `C:/Users/hunte/Hrns/hornlab-search/.venv` (Python 3.12.10), HEAD `b328ad5c` + this tool patch; no frozen runtime was used |

The built case is a solver input, not a solved case: `fields.npz`, `seconds`, `dofs` and
`fields_sha256` are absent by design.

## 2. The three request margins (separated solids, exact geometry)

The merged installed mesh has one exterior tag, so these checks use the separated horn surface
(`case/horn_full.msh`, the design surface exported by the builder) transformed by the recorded
horn translation, the declared cabinet box (420 x 620 x 420 mm), and the request's driver body.

| Check | Required | Measured | Result |
|---|---|---|---|
| Horn vs cabinet box | >= 10 mm | **13.137501 mm** exact, not intersecting | **PASS** |
| HF1440 body vs cabinet | >= 25 mm | **33.184326 mm** exact, not intersecting | **PASS** |
| Cone zone (R 167.6 mm about y 140, 0-30 mm in front) | no horn points within 30 mm | vertex min z **32.364475 mm** (0 vertices in the 0-30 mm volume); continuous surface min z **28.166862 mm** at the outer edge | **FAIL (surface) / PASS (points)** |

The HF1440 body is modelled as the request states: 124 mm body diameter, 75 mm body plus 30 mm
terminals behind the throat, axis at `(x=0, y=405.184)`, z from `-236.127` to `-131.127` mm. The
closest cabinet point is the top plane at `y=310`, giving 33.184 mm.

The cone-zone surface minimum is **1.833138 mm inside** the 30 mm depth at the 167.6 mm radius.
The minimum occurs only in the outer annulus: the same surface is clear by

| Radius | Surface min z | Margin to 30 mm |
|---|---|---|
| 130.253 mm (moving diameter / 2) | 42.552 mm | +12.552 mm |
| 142.253 mm (moving + surround) | 42.508 mm | +12.508 mm |
| 157.600 mm (frame OD / 2) | 42.137 mm | +12.137 mm |
| 165.000 mm | 32.002 mm | +2.002 mm |
| 167.600 mm (request radius) | 28.167 mm | **-1.833 mm** |

No horn vertex lies inside the 0-30 mm volume (`vertices_inside_volume = 0`); the exact
triangulated surface reaches the 30 mm plane at the very edge of the request's conservative
radius. The moving cone/surround and the static frame are clear by >12 mm.

## 3. Why R1 is held

D-ENG-03 requires the pose to pass the request's clearance **and cone-zone** checks before GPU
time. The request's literal wording is "no horn points"; the vertex reading passes by 2.364 mm.
The continuous surface, which is what a BEM mesh actually represents, dips 1.833 mm inside the
30 mm depth at the 167.6 mm edge. The positive axial-translation argument does not cover the
103 mm vertical drop, and it is not used as a substitute. Under the owner's 2026-12-14 freestanding
amendment only actual solid penetration, clearance below `c_req`, or moving cone/frame interference
refuses a pose; the moving sweep is clear, but the request's conservative radius is the author's
gate and is not engineering's to redefine silently.

**Disposition:** R1 stays held until the acoustics lane (request author) records one of:

- **A.** the cone-zone check is the point/vertex test and the 167.6 mm radius is a conservative
  static margin — then the passing point reading is the gate and R1 may run as requested; or
- **B.** the continuous surface is the gate — then the exact pose fails and a new pose/request is
  needed (for example a small `+dz` increase, which changes the physical identity), not a
  weakened check.

Engineering recommendation is **A** (no moving-part interference; the moving sweep is clear by
>12 mm), but the decision is recorded only by the author/owner. No solve is spent in the meantime.

## 4. Reproduce

```
.venv\Scripts\python.exe -B tools/analysis/r1_pose_solve.py \
  --out system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in__pose_dz80_dym103 --build-only
```

The runner prints the exact JSON above and exits 2 on the current surface reading. The machine-
readable receipt is `data/r1_pose_qualification.json`. Focused tests:
`tests/system/test_r1_pose_checks.py` (3 passed).
