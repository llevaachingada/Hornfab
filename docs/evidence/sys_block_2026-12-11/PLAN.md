# Two-way horn + woofer: 8-hour research block - plan and do/don't (2026-12-11)

Owner-directed block: spend a solid ~8 GPU hours on the combined horn+woofer system, to move
toward optimizing a buildable two-way speaker. **Research-grade only.** No production promotion,
no build recommendation, no admitted winner. Source packet: the `horn-systems` audit of
2026-12-11 (state, contracts, J1-J8); every claim below is traceable to the artifacts it names.

## 1. What is actually established

| Status | Claim (mode; raw/masked; phase) | Artifact |
|---|---|---|
| Proven | v2 crossover studies replay byte-identically; **no case has an admissible row or a winner**; raw nulls 21.76/14.26 dB vs masked 0.38/0.42 are the corrected reading | `docs/evidence/woofer_matched_directivity_2026-12-02/WP0_REPLAY.md`; `system_runs/system/crossover_study_2026-11-30/crossover_study_v2_case-*.json` |
| Proven | geometry-only clearance (v2) for six A/B poses; all below `c_req` 3.0 mm; no acoustic claim | `docs/evidence/placement_frontier_2026-12-10/` |
| Data | 22 mounted free-space cases (M), 10 m, 51 freqs 39.7-4031.7 Hz, 73 angles, complex; unit acceleration, `exp(-i w t)`; 11.9k-22.1k DOF; 250.6-896.5 s/solve | `system_runs/two_way_library/cases/FAV-*__{10in,12in}/` |
| Modelled only | ideal piston E_shape / `quick_two_way` (level-only); bassbox half-space 1 m (no room/baffle step, no box air, no motor); fixed 20 mm gap / flush / 420 mm cabinet | `system/compatibility.py`, `piston.py`, `bass_reference.py`, `tools/system/two_way_library.py` |
| Staged, not run | four fixed-pose leader cases (LEAD-500/LEAD-420 x 10in/12in, EPW=8) in the P3 night | `docs/evidence/campaign_home_2026-12-11/installed_campaign.py` |
| Refused/unproven | any admitted crossover/winner; absolute SPL; real driver model; installed-asset identity; c_req convergence; D-20 matching objective; 4.6 aperture blend; measured two-way or phase centre | integration closeout; `DRIVER_MODEL.md`; D-07/D-20; WP7a 4.6 |

Modes: **F** free-standing horn shell (standalone W1/J), **M** mounted free-space assembly (the
library, 10 m), **I** coupled free-space assembly (BL, 2 m), **Measured** physical measurement.
There is no measured two-way in the repo. "On-axis" must name horn axis, woofer axis or pair
midpoint (FAV-011__12in differs by ~2 deg V).

## 2. Do / do-not, moving forward

**Frozen contracts**
1. `exp(+j w t)`, Pa RMS, declared per-input basis; convert acceleration->velocity once and apply
   it to both channels or neither; propagation phase at most once.
2. A magnitude-only asset is level-screen only; `PhaseUnavailable` is never laundered into PASS.
3. Compare only within one fidelity and one `system_objective_version`; no scalar system J; no
   horn `score_id` reused as a system id; `SCREEN_ONLY` is winner-ineligible.
4. Crossover study: raw is primary, masked is diagnostic; centres 700/800/900/1000/1200 Hz; no
   interpolation; <=400 grid points; sparse windows refuse.
5. Placement policy v1: `c_req` 3.0 mm, F1-F4, missing = UNPROVEN; fixed-pose controls never
   products; phase sign `arg(Q_h conj(Q_w))`, tau > 0 = horn delayed.

**Current engineering guidance**
6. A minimum crossover is never derived from a datasheet; state which joint axis the data bounds.
7. `d/lambda <= 1` and `asin(c/2df)` are point-source heuristics; the geometric centre is not the
   phase centre; test against fields.
8. Do not compare EPW=6 and EPW=8 cases before the mesh bracket (J3); do not compare 2 m and 10 m
   fields; do not quote a masked ripple, a sparse-window winner or an absolute SPL.
9. Do not present the ideal-piston mismatch as an installed result; do not claim box/port loading
   from the library (it has no box air or motor termination).
10. Any new horn entering the system obeys the one-constant-angle rule.

## 3. The 8-hour block (J1-J8)

Preconditions: campaign paused/finished, GPU idle baseline <=1.0 GB, lock free,
`HORNLAB_GPU_LOCK=refuse`, overlay written and unit-tested, `PREREGISTRATION.md` frozen before any
new field is read, owner GO. All artifacts under `docs/evidence/sys_block_2026-12-11/`.

| Job | Content | Gate | Expected |
|---|---|---|---|
| J1 | `compare-bl` on `20261201T054239Z-assembly-64500-dedea434` | horn channel median abs(delta) <=1 %, max <=2 %, phase <=2 deg over 700-1600 Hz, else stop | ~15 min, no acoustic claim |
| J2 | installed solves LEAD-500/LEAD-420 x 12in/10in at EPW=8 (the four P3 fixed-pose cases moved here) | same mesh/identity; skip if already solved | 4 solves, 600-1500 s each |
| J3 | mesh bracket: **DEFERRED** - the literal FAV-011 EPW=8 vs LEAD-500 EPW=6 pair is a horn-identity confound and neither case exists; a same-horn EPW=6/EPW=8 pair needs a case-key extension. Cross-EPW comparisons are refused until then; the block works within EPW=8 | gate when the pair exists: abs(delta E_level) <=0.3 dB, null angle <=2.5 deg, raw ripple <=0.5 dB | 0 solves (deferred) |
| J4 | repeat LEAD-500__12in in a fresh root, same mesh bytes | <=0.05 dB, <=0.5 deg | 1 solve, ~20 min |
| J5 | add W1 #2/#3 x 12in EPW=8: `W1-2` = `d22f9a6d46cd` in `20261210T071704Z-verify-cde65f` (2.21 deg, rank 2); `W1-3` = `cd7f1fa3199c` in `20261210T110453Z-screen-4b1fea` (2.40 deg, rank 3) | exact run; ambiguity refused | 2 solves, ~40 min |
| J6 | pose sweep on LEAD-500: (0,0), (25,0), (50,0), (100,0), (0,+50), (50,+50) mm, research only; the (0,0) case is J2's, so 5 new solves | declared pose offsets; fixed-pose label | 5 solves, ~1.5 h |
| J7 | optional, owner-gated 500 mm cabinet for LEAD-500 | new cabinet identity | 1 solve + staging, ~1 h, not in the base |
| J8 | CPU readout: raw on-axis ripple, vertical cancellation p90, first-null angle vs `asin(c/2df)`, E_level vs piston, 10/12 diagnostic; every row labelled `fixed_pose_control`, `absolute_spl=false` | no winner, report-only | ~1 h CPU |

Base block: 12 GPU solves (J2 4 + J4 1 + J5 2 + J6 5) plus J1, ~3-6 h with builds; hard stop at
8 h; J6 truncates pose-by-pose if late. Minimum viable: J1+J2+J4 (~2-2.5 h). VRAM class 8 GB;
abort if free <2.5 GB or peak >7.0 GB. Cost anchor [measured]: the 22 existing EPW=6 cases took
10,203.5 s (2.83 h); EPW=8 is unmeasured, expect 1.5-2.5x, cap 2400 s/solve.

**Free matched comparison available now (CPU, ~30 min):** 11 FAV horns were each solved in both
10in and 12in cabinets (same box/horn/grid/frame; cone diameter, y and cutout differ). Report the
cone-channel -6 dB width at 700/900/1200 Hz, E_level(10in,12in), and the horn+cone raw sum at a
declared cone velocity (LR4 900 Hz). Matched woofer/cabinet variant comparison, D-20 diagnostic
only, not a driver swap.

**Real result vs proxy:** real within the declared fidelity = same-grid, same-frame, same-recipe
complex comparisons with J3/J4 floors, e.g. a W1<->system rank reversal larger than the floors, or
a field null that follows the `asin(c/2df)` oracle within one 2.5 deg step at dz=0 and departs at
dz>0. Proxy = piston E_shape, an analytic null table before field confirmation, any single-velocity
sum called a speaker, any masked-only number. **No genuine optimization is possible in this block**
(no authorised system objective, no motor/box termination, no validated merit function); J6 is a
deterministic research sweep, not an optimizer.

## 4. Schedule and integration

- Insert a new night `campaign_home_2026-12-11_system8` after `r2` and before `r3`; move the four
  installed stage/solve pairs from `r3` into J2 (same identities, no duplicate spend). Use the
  documented controller swap (`taskkill /PID <controller>` only; relaunch with `-WaitPid <r2
  runner>` and the order `r2, system8, r3, r4`; the runner skips completed job ids from
  `queue_state.json`).
- The system block never touches `hornlab_search/`; the adapter scripts live in the evidence dir.
- P3's compact/hybrid searches and verifies stay in `r3`; P4 stays conditional.

## 5. Non-goals / owner decisions

Do not attempt: production promotion, `versions.py`, a scalar system J; a synthetic/uncalibrated
driver as real; a phase-sensitive claim from magnitude-only assets; minimum XO from a datasheet;
an in-room claim from F/M fields; a vented-box LF claim from the library; absolute SPL from
unit-acceleration fields; masked ripple as the result; a sole winner from sparse/`SCREEN_ONLY`
rows; D-20 ranking; 4.6 aperture-blend geometry; a 500-wide cabinet without owner authorisation;
a second GPU solve or any lock/`julia` manipulation.

Owner decisions: launch GO for the block (required); D-07 remains decided but 4.6 code is blocked
(not needed here); D-20 is research-only (diagnostic only); WP7a 4.6 blocked (fixed-pose controls
only). Optional: GO for the WP3-A cabinet-only 10PR320 BL solve; GO for the 500-wide cabinet; a
real compression-driver model/measurement before any absolute claim.
