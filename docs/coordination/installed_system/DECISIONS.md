# DECISIONS (engineering lane)

Append-only decision record of the engineering/integration lead. Each entry: id, date, request
reference, disposition, rationale, owner of the work, evidence, next action. A later entry may
supersede an earlier one by id; nothing here grants acoustic, hardware, fabrication or spend
authority beyond what the owner already gave.

---

## D-ENG-01 — Driver catalog extension root accepted (answer to `REQUESTS/components_2026-12-14_initial.md` R1)

**Date:** 2026-12-14 · **State:** ACCEPTED · **Owner:** Components (package) / Engineering (integration)

New compression-driver records live in `drivers/catalog_extensions/` and are read by the **same**
production schema (`hornfab_driver_catalog_v1`), the same `hornlab_search.driver.catalog.load_driver`
parser and the same `validate_driver_spec` validator as `drivers/catalog/`. Conditions:

1. **Cross-root duplicate refusal.** Any variant appearing in both roots is a hard error wherever the
   two roots are combined. The component registry must refuse it explicitly, not resolve by load
   order. (`load_catalog` already refuses duplicates inside one root; the combined reader is the
   component package's job and is tested by it.)
2. **Physical identity vs economics.** `drivers/market/` carries prices/availability under its own
   schema (`hornfab_component_economics_v1`). No price, supplier or stock field may enter a physical
   identity, a mesh hash, a field digest or a score. Economics is a selection filter only.
3. **One runtime interface.** Engineering consumes one registry/selection entry point from
   `hornlab_search/components/`; system/GUI code must not learn a second driver database or a second
   parser. `tests/test_driver_catalog.py` and the 18-anchor production snapshot stay untouched.
4. **Promotion is deliberate.** Moving a record into `drivers/catalog/` edits
   `tests/test_driver_catalog.py:EXPECTED_VARIANTS` and is a parent decision with its own evidence.
   Default answer here: **not requested, not done.**
5. **Evidence.** Extension records carry published/repo-reported evidence grades only until a solve
   or a measurement exists; no record may claim `new_solve` without the receipt.

**Verified at decision time:** `load_catalog(Path('drivers/catalog'))` → 18 variants;
`load_catalog(Path('drivers/catalog_extensions'))` → 6 variants (CDX1-1010-8, CDX1-1425-8,
D2200Ph-8, D290Py-B-8, DE10-8, DE160-8); intersection empty. Both roots parse under production code
from the canonical checkout.

**Next action:** Components delivers `hornlab_search/components/` (registry + economics + enclosure +
selection) and its tests; Engineering wires it into system/discovery/GUI and owns the INDEX/CODE_MAP
lines.

---

## D-ENG-02 — Compact bands and the 80 Hz handoff (answer to `REQUESTS/components_2026-12-14_initial.md` R2)

**Date:** 2026-12-14 · **State:** ACCEPTED AS EXPLORATORY · **Owner:** Components (study) / Acoustics (interpretation)

1. The working **net internal volume** bands 8 in: 7–16 L, 10 in: 12–25 L, 12 in: 18–35 L are accepted
   as *exploratory* search ranges, not product commitments and not a size policy. Net volume must be
   reported with the displacement basis actually used (driver, bracing, port, horn intrusion); an
   unresolved displacement is reported unresolved, never silently assumed.
2. The system is a **two-way main with an external subwoofer**. The handoff near 80 Hz is an
   **acoustic** transition: the main's high-pass and the sub's low-pass are judged on the summed
   complex response at the listening positions, under the installed evidence level actually held.
   An electrical high-pass at 80 Hz alone is **not** evidence of a correct acoustic handoff, and no
   component study may present it as one.
3. `tools/bassbox.py` defaults are inspected but not reused blindly; a compact helper with its own
   explicit band must state where it differs and why.
4. LF enclosure estimates stay a separate evidence class from installed BEM fields and from
   calibrated physical prediction. No J, Home F, `L_spk` or enclosure estimate may be ranked against
   each other.

**Next action:** Components publishes the trade study with the net-volume basis and the reported
difference from `bassbox` defaults; Acoustics owns the acoustic handoff interpretation.

---

## D-ENG-03 — R1 accepted as the next GPU experiment; identity first

**Date:** 2026-12-14 · **State:** ACCEPTED, CONDITIONAL · **Owner:** Engineering (execution) / Claude (prediction comparison)

Accept `REQUESTS/ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md` R1 exactly as written: one
posed full-model solve of the stored 7432/12-inch control at `pose_offset_mm=(0.0,-103.0,+80.0)` on
the named 51-point grid `g51_a7aba877`, frozen frame origin `(0,508.184,0)` mm, horn EPW 8, cabinet
EPW 6. Conditions:

- The stored control must still verify its mesh sha `b00ad0d549ba538c` before the pose is built; if
  it does not, the experiment stops and the deviation is published.
- The pose build must reproduce the request's landmark numbers (throat z −131.13 mm, mouth front
  +80.00 mm, axis y 405.18 mm) and pass the request's clearance and cone-zone checks before any GPU
  time is spent.
- Execution happens once, from a frozen runtime that contains the pose/identity code, on a free GPU,
  under `HORNLAB_GPU_LOCK=refuse`. No second control solve is spent if the stored control verifies.
- Claude's frozen prediction is compared by Claude. Engineering returns `case.json`, `fields.npz`,
  mesh sha and the physical identity digest only.

**Next action:** CPU dry build + checks, then queue behind the live Queue 2 lock.

---

## D-ENG-04 — R3 software items are engineering work; no new gate

**Date:** 2026-12-14 · **State:** ACCEPTED · **Owner:** Engineering

- R3.1: score the four out-of-cohort cases
  (`system_runs/home_next_2026-12-09_epw8/cases/{HOME-A,HOME-B}__{10in,12in}`) with the existing
  reconcile/guarded rules. They share the control's 51-point `freqs_hz` vector exactly, so the
  comparison is numerically matched; the receipt must say how the invocation was reconstructed.
- R3.2: `installed_support_gate_v1` is wired into `alignment_study.sys18_with_gate` on the actual
  filtered complex sum. A `PASS` from the old detector without adequate support reads
  `INSUFFICIENT_SUPPORT`; a detected `FAIL` stays `FAIL`. No threshold, band or detector changes.

**Next action:** publish raw verdicts to `docs/evidence/installed_integration_2026-12-14/` and to
Claude's request file; Claude re-runs its section 3.1.

---

## D-ENG-05 — No competing runtime, no competing queue

**Date:** 2026-12-14 · **State:** BINDING for this lane

A new frozen runtime copy (`hornlab-runtime-rev6e`) may be created from a committed HEAD for
measurement only, with the same junction layout as `rev6d`; it is not a development environment.
Queue 2 keeps `rev6d`. Engineering never kills, pauses or renames another lane's job, never deletes
`runs/.gpu.lock`, and runs at most one GPU solve machine-wide. A busy GPU does not block CPU
integration.

---

## D-ENG-06 — Support gate v2: a covered no-dip may pass (answer to `ACOUSTICS_2026-12-14T2140_support_gate_never_passes.md`)

**Date:** 2026-12-14 · **State:** ACCEPTED, SUPERSEDES the v1 PASS rule · **Owner:** Engineering

The acoustics finding is correct: every installed detector reports ``proves_absence`` false, so the
v1 rule made a supported PASS unreachable and every verdict became FAIL or INSUFFICIENT_SUPPORT.
The readiness plan asks to "disallow unsupported PASS", not to require a detector self-declaration.

`support_gate.GATE_ID` is now `installed_support_gate_v2`. A detector PASS is reported as PASS only
when every required direction carries at least 3 finite, distinct in-band samples (the existing
counts); the PASS carries an explicit coverage-qualified claim, the detector's own
``proves_absence`` is recorded verbatim and never upgraded, a detected FAIL is always preserved, and
`policy="v1"` reproduces the old rule for old reports. `alignment_study.sys18_with_gate` keeps the
detector's exact band and direction map on the filtered complex sum.

Not adopted: folding the 9-corner delay ±0.05 ms / gain ±0.5 dB tolerance into the gate. That is a
stability sensitivity of a chosen setting, not a coverage property; it belongs in the comparison
report as a reported sensitivity and veto axis.

**Evidence:** `tests/system/test_support_gate.py`, `tests/system/test_alignment_study.py`,
`docs/evidence/installed_integration_2026-12-14/` (raw verdicts to be appended after Claude's
section 3.1 re-run).

---

## D-ENG-07 — Components handoff accepted; no promotion; PRV air-load caveat kept

**Date:** 2026-12-14 · **State:** ACCEPTED · **Owner:** Components (package) / Engineering (integration)

`hornlab_search/components/`, `tests/components/` (53 passed under engineering's lane),
`drivers/catalog_extensions/` (6) and `drivers/market/` are integrated as a read-only selection and
reporting surface. Never imported by search/solver/scoring/campaign/installed-session paths;
`studies/*.json` never enters a score or archive. The production catalog stays exactly 18 anchors;
no extension record is promoted (promotion remains a deliberate `EXPECTED_VARIANTS` edit with its
own evidence). The two documentation lines are present in `docs/INDEX.md` and `docs/CODE_MAP.md`
(verified, not duplicated).

PRV 10W650A publishes a one-sided air-load convention while the frozen C7 mass model subtracts a
two-sided load. Decision: keep the published `Mmd` and the declared caveat (option a). A per-record
air-load basis would be a C8 schema revision with its own tests, not a quiet change to a frozen
model.

---

## D-ENG-08 — Pre-manifest v2 fields are never served automatically; no installed cohort is affected

**Date:** 2026-12-14 · **State:** BINDING · **Owner:** Engineering

`speaker_terms_for` no longer serves a pre-manifest v2 case, whatever the requested configuration:
the request cannot prove which driver exit produced the stored bytes (audit FAIL 2, both
directions). A v2 miss re-solves into the request's v3 identity and records
`speaker_legacy_v2_refused`; the historical bytes stay readable and are imported explicitly through
`installed_session.historical_field_record`. A verified physical field without a derived score is
reused as `field_hit` / `verified_field_reuse` with zero solver calls; `_solve_and_store` refuses to
rebuild or re-solve a directory that already verifies as a physical field.

Exposure (read-only inventory, `docs/evidence/identity_exposure_2026-12-14/`): 66 `system_runs` and
72 cache fields all agree with their own declared grid; every run that produced or consumed the
installed v2 cache is configured on the legacy 18/2 exit; no installed run used an alternate exit;
the October collision rows are standalone horn caches, not installed cases. Minimal recomputation
list: empty. No cohort invalidated, no historical solve repeated.

---

## D-ENG-09 — GPU order after Queue 2

**Date:** 2026-12-14 · **State:** BINDING for this lane · **Owner:** Engineering (execution) / Claude (interpretation)

Queue 2 (live, rev6d) → **R1** posed 7432 solve (≈8 min, full grid) → **R5** source 2×2 (2 × ≈100 s,
needs the driver-exit fix in the executing runtime) → **R2** Stage A (≤15 min, its own gate) →
**R6** compact 10-inch box solve (≈8 min, after R1's verdict). One solve machine-wide, from a frozen
runtime built at this commit, `HORNLAB_GPU_LOCK=refuse`. R4 (half-span geometry route) is software
work deferred until R1 shows shadowing.

---

## D-ENG-10 - R1 held on the cone-zone surface reading (request author adjudication needed)

**Date:** 2026-12-14 - **State:** BINDING HOLD - **Owner:** Engineering (gate) / Claude (definition)

The R1 posed build at `(0,-103,+80)` mm is exact and verifies its identity `e9bb9e6e...246ca`,
grid `g51_a7aba877`, 51 frequencies, full model, EPW 8/6, frozen frame origin. On separated
solids: horn vs cabinet **13.1375 mm** (>= 10 mm, PASS), HF1440 body vs cabinet **33.1843 mm**
(>= 25 mm, PASS). The cone-zone check does not pass on the continuous surface: the exact
minimum height inside the request's 167.6 mm radius is **28.1669 mm**, i.e. 1.8331 mm inside the
30 mm depth at the outer edge; the vertex-only reading passes (32.3645 mm; 0 vertices inside the
0-30 mm volume). The moving cone/surround is clear by 12.5 mm at R 142.25 and the frame by
12.1 mm at R 157.6.

The request says "no horn points"; the surface is what a mesh represents. Engineering does not
silently redefine the author's radius or depth and does not spend the solve on a point-only
reading. R1 stays held (queued waiter stopped; no lock touched) until the acoustics lane records
either (A) the point reading / 167.6 mm static margin is the intended gate (engineering
recommendation: no moving-part interference) or (B) the continuous surface is the gate and a new
pose/request is required. Evidence:
`docs/evidence/installed_integration_2026-12-14/R1_QUALIFICATION.md` and
`data/r1_pose_qualification.json`; runner gate `tools/analysis/r1_pose_solve.py` (exits 2).

---

## D-ENG-11 - Post-Queue-2 order reconciled with the R1 hold

**Date:** 2026-12-14 - **State:** BINDING for this lane - **Owner:** Engineering (execution)

The acoustics v4.1 order is R1, R5, R2, R7, R6, R4 (prep), R8 (proposal only). Because R1 is held
under D-ENG-10, the executable chain after Queue 2 is **R5 (S01, then S10 only if the S01 diagnostic
passes) -> R2 Stage A (only after its tool/import provenance is reviewed) -> R7 (four v4.1 horns)
-> R6 (after its box software is reviewed)**. R1 is inserted at the head of the next night as soon
as the adjudication lands; no other job is delayed waiting for it. SPK-10C/12C and the qualified
speaker continuations are the highest-value fill (P2) and are staged only after their own
eligibility/preflight gates. One GPU solve machine-wide; `HORNLAB_GPU_LOCK=refuse`; no lock deletion.

---

## D-ENG-12 - R5 reconciled stop rule accepted; R7 reduced to three horns; R2/R7 blocked on HF tool provenance

**Date:** 2026-12-14 - **State:** ACCEPTED for R5, BLOCKED for R2/R7 - **Owner:** Engineering

**R5.** The acoustics lane's 22:50 reconciliation is accepted as the documented adjudication of the
stricter rule: after S01, abort only if at or below 2 kHz the S01-vs-S00 difference exceeds 1 deg in
H or V width or 0.02 in Re z. Differences between 2 and 8 kHz are recorded, not a stop; S10 runs.
S00 and S11 stay read-only, no S11 re-solve. The queued night is
`runs/nights/r5_source2x2_2026-12-14.yaml` from frozen `hornlab-runtime-rev6f` (HEAD 3577434f); the
resolved mesh specs are `53ce53fff20d` (S01) and `3a7756c22359` (S10), and the resolved exits are
18/2 legacy and 18/14.5 non-legacy. The configs/briefs are the acoustics lane's evidence files, read
in place; no copy or promotion.

**R7.** The 22:50/22:58 superseding request is the current definition: three designs
(`f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6`), band A and, if the DOF guard and cost allow, band B.
`cc281ea5e199` is removed because it already has dense native A/B bands; `dd78be3866b6` already has
A/B; `9dbd798a252a` is not independently needed. The `hf_inventory.csv` confirms none of the three
has stored evidence above 8 kHz. This is not a reduction of the request without record: the removed
designs are reused native data, not new solves.

**Blocked.** Both R7 and R2 Stage A name `tools/hf/hf_band_audit.py` and a `PYTHONPATH` into
`.claude/worktrees/hf-research`. The canonical tree has no `tools/hf/`, no
`hornlab_search/search/hf_extension.py`, `hf_profiles.py` or `metrics/hf_report.py`; those exist only
in the acoustics worktree. The template is not executable from a clean frozen runtime and is not run
from a dirty worktree. Integrating the HF subsystem is a reviewed code change with its own tests and
provenance record, not a queue job; it is the gating task for R7/R2 and is priced separately (band A
~1-1.5 min, A+B ~3-5 min for the three R7 horns, once the tool is canonical).

---

## D-ENG-13 - R4 half-span route: CPU preparation authorized now, GPU parity gated

**Date:** 2026-12-14 - **State:** ACCEPTED for CPU preparation - **Owner:** Engineering

The owner's 2026-12-14 P3 direction makes asymmetric geometry a primary engineering priority and
authorizes CPU route preparation independently of R1 shadowing. This supersedes only the
*deferral of the software preparation* in D-ENG-09; it does not authorize a GPU parity or E1 solve.
The existing `grid` generator already supports `span: half` (phi -90..+90, x >= 0, mirror yz,
quadrants "14") and `grid_outer_points(..., half=True)`; the gap is `record_body.py`
(`canonical_record_v2`), which is quarter-only. The bounded representation is an optional
`rows["row_span"]`: absent/"quarter" is byte-identical to today; "half" is an explicit, digest-
gated half record with the existing shell and the half-model source tag. Quarter records, their
digests and historical bytes stay untouched. Validation: unit byte-parity/refusals, then a neutral
D = 0 half-vs-quarter mesh/orientation/topology/driver-exit/identity parity, then a priced
half-vs-quarter acoustic parity solve (0.1 deg H/V, 0.005 Re z) only after R1's shadowing verdict.
No broad asymmetric optimizer, no promotion. Evidence:
`docs/evidence/installed_integration_2026-12-14/R4_HALF_SPAN_ROUTE_PREP.md`.

---

## D-ENG-14 - R1 cone-zone adjudication A accepted; R1 unblocked and queued

**Date:** 2026-12-14 - **State:** ACCEPTED, SUPERSEDES the D-ENG-10 hold - **Owner:** Claude (author)
/ Engineering (execution)

The acoustics lane's `ACOUSTICS_2026-12-14T2340_R1_cone_zone_adjudication_A.md` chooses **A**: the
physical gate is the continuous separated surface at least 30 mm in front of the baffle inside the
moving cone+surround radius and inside the frame radius. The 167.6 mm radius is the 12PR300 frame
radius (157.6 mm) plus a 10 mm static margin; it is not a moving boundary, and front-view overlap
there is shadowing, which R1 measures. Measured on the exact pose: moving cone+surround (R 142.253
mm) **42.5075 mm**, frame (R 157.6 mm) **42.1371 mm**, both PASS; the 167.6 mm static diagnostic
**28.1669 mm** is published but not a gate. The horn/cabinet 13.1375 mm and HF1440 body 33.1843 mm
checks are unchanged; the body orientation is confirmed.

The runner `tools/analysis/r1_pose_solve.py` implements the adjudicated gate and exits 0 on the
existing build (`7c23abd6…e4d6`, identity `e9bb9e6e…246ca`, grid `g51_a7aba877`). R1 is queued from
frozen `rev6h`; the stored control is not re-solved; Claude compares the frozen prediction. The
mechanical items not modelled (terminal leads, mounting hardware, real driver body shape) stay
UNRESOLVED in the R1 claim.

---

## D-ENG-15 - SPK-10C blocked on the coded 10-inch box; 12C is the conditionally ready installed arm

**Date:** 2026-12-14 - **State:** BINDING for the current queue - **Owner:** Engineering

The geometry lane's independent check (2026-12-14) finds the coded `10in` box is the 420 x 620 x 420
mm reference rig, not the ~28 L product box. The 10PR320 frame (261 mm OD at `driver_y=179 mm`)
leaves **0.5 mm** of baffle land to the 310 mm top; the repo's S5 note says the height or
`driver_y` must be fixed before any 10-inch build package. The horn placement itself passes for all
candidates, but the build package does not; support F3 is also UNPROVEN (10 mm air gap, no declared
spacer/bracket/COM). SPK-10C is therefore **not queued** on the coded box. The 10C configs
(`spk10c_f9e06`, `spk10c_c9c87`, `spk10c_253d`) are kept for a corrected/new 10in box (R6) only;
`b8675` is removed (seed height 343.67 mm > the Home 340 bound; compact 345 box exceeded by
3.43 mm).

The 12C placements are conditionally valid on the coded 12-inch box: 12.4 mm frame land, exact
horn/cabinet 10.000 mm, frame 22.400 mm, moving-cone 30 mm prism 67.255-82.379 mm, no penetration.
Support F3 remains UNPROVEN, so 12C is a research measurement, not a product claim. The queued C
night is **12C f9e06f122c15 then 12C c9c87b86c8b7**, both 60-valid `speaker_v1` segments from
`rev6h`, `HORNLAB_SPEAKER_BOX=12in`. The 10C unblock path is R6 (compact 10in box) + the R1/R6
pose question; no 10C GPU job until that box exists.

---

## D-ENG-16 - R4 half-span record route implemented (CPU only)

**Date:** 2026-12-14 - **State:** IMPLEMENTED, CPU only - **Owner:** Engineering

`canonical_record_v2` now accepts optional `rows["row_span"]`. Absent/"quarter" is byte-identical
to the historical quarter path (same `points_digest` input, same `spec_from_record` output, same
meta); "half" is explicit and digest-gated: x >= 0, phi -90..+90, odd n_phi >= 3, both endpoint
rows on x = 0, the grid outer shell `grid_outer_points(..., half=True)`, and
`quarter: False`/`row_span: "half"`/`symmetry_plane: "yz"`/`quadrants: "14"` metadata. The digest
includes the declared span, so a quarter and a half with the same numbers cannot collide. The
classifier `tools/analysis/classify_recipes.py` verifies the half digest. Tests:
`tests/test_design_record_body_half.py` plus the record vt/beak/geometry/classifier suite, **43
passed, exit 0**.

Not done and still gated: the neutral D = 0 half-vs-quarter mesh/orientation/topology/driver-exit/
physical-identity parity, the priced acoustic parity solve (0.1 deg H/V, 0.005 Re z), and E1. No
point arrays from Claude were used; no GPU or solve was run. The quarter route, every quarter
record identity and all historical bytes are untouched.

---

## D-ENG-17 - R1 recovery: normalize the pose path in the physical identity

**Date:** 2026-12-15 - **State:** FIXED, R1 RESCHEDULED - **Owner:** Engineering

The R1 night from frozen `rev6h` exited 1 with `REFUSED_STORAGE` before solving. The existing
built case was physically correct (`e9bb9e6e…246ca`, pose `(0,-103,+80)`, grid `g51_a7aba877`, 51
frequencies, mesh `7c23abd6…e4d6`, no fields), but a fresh build from `rev6h` produced
`db074b5a…4468`. The sole differing physical field was
`placement.verified_pose.horn_mesh_path`: the canonical build records `system_runs/...`; the
frozen runtime records the absolute `C:/.../system_runs/...` through the junction. The pose record
is hashed into the identity, so `_built_only_matches` saw a different identity and refused to
overwrite.

`speaker_fitness._portable_pose_path` now normalizes an absolute path under either canonical
`system_runs`/`runs` junction to its repository-relative POSIX spelling before the identity is
hashed; paths outside both roots keep the absolute spelling, and `horn_mesh_sha256` remains the
content authority. The old `e9bb…` identity is preserved; a focused absolute-vs-relative test is
added. 65 focused tests pass. The fresh `_r1b` build is `e9bb…` with all checks PASS; the original
built case and the `_r1a` bug build are preserved. The existing authorized R1 solve is scheduled
from frozen `rev6j` in the live chain, in `_r1b`, after the running 12C f9e06 segment and before
c9c87. No gate was weakened. Evidence: `R1_RECOVERY_2026-12-15.md`.

---

## D-ENG-18 - dd78 10-inch evidence is real; keep it separate from the 12-inch v2 cache

**Date:** 2026-12-15 - **State:** CORRECTED ATTRIBUTION - **Owner:** Engineering / Claude

The prior eligibility handoff incorrectly said no 10-inch installed evidence existed. The stored
case `system_runs/campaign_home_2026-12-11_epw8/cases/dd78be3866b6__10in` is a full-model,
51-frequency, 16,401-DOF solved case (469.4 s, fields present). The independent canonical CPU replay
through `modes.py` + `speaker_score` returns **L_spk 2.546322475481575**, **800 Hz LR2**, and
**SCREEN_ONLY** under the fixed rule. It is a screening verdict, not a pass or a product claim.
It is the matched nominal control for R6. The 12-inch half-model historical `speaker_v1` cache
(`253d388a8d78`, 2.937924) and Claude's separate supported 800/850 LR4 evidence are different
models/boxes and are never pooled with it. Evidence: `DD78_10IN_EVIDENCE_2026-12-15.md`.

---

## D-ENG-19 - R6 final box: 29.74 L, 10.5 mm land, round-equivalent port, full-model control

**Date:** 2026-12-15 - **State:** ACCEPTED - **Owner:** owner decision + Engineering

The compact box is 300 x 470 x 320 mm external, 18 mm walls, **29.74 L net** (not 28 L; labelled),
with the latest amendment's **driver_y 94.0 mm = 141 mm below the top = 10.5 mm frame land** and
the **+10 mm** horn-to-woofer spacing relative to the 620 mm control. The 76 cm2 port is the
Boundary Lab **round equivalent** (180 mm, y = -145 mm); the true 220 x 34.5 mm slot and its end
correction are unmodeled. The R6 arm is the **full-model** dd78 control at 51 frequencies
(g51_a7aba877); the half model is a separate software check. The historical 420 x 620 x 420 `10in`
box and the 0.0925 m/12 mm build are preserved. Support F3 stays UNPROVEN; no product claim.
Evidence: `R6_BOX_FINAL_2026-12-15.md`; case
`dd78be3866b6__10in_28L_land10p5c`, identity `0665e6a8…10d2`, mesh `f666ab92…8f4`.

---

## D-ENG-20 - c9c87 is deferred behind R1, R6 and the 10C compact box

**Date:** 2026-12-15 - **State:** SCHEDULING DECISION - **Owner:** Engineering

The running 12C f9e06 is not interrupted. The 10C f9e06 on the new `10in_28L` box is inserted before
c9c87; R1 `_r1b` and the R6 box solve run before both. The c9c87 compact 12C is a conditional filler
after the 10C, not a priority: its 16 kHz evidence is H42.6 / V41.6, essentially the same as the
running f9e06 (H42.6 / V41.8), while the one-inch 2e92 aperture result is the genuinely different HF
architecture (H69.3 / V55.8 at 16 kHz). No live solve is interrupted; no speculative work replaces
the queue.

---

## D-ENG-21 - R7 16 kHz and the 2e92 aperture verified; one-inch installed comparison is next

**Date:** 2026-12-15 - **State:** ACCEPTED - **Owner:** Engineering (verification) / Claude (selection)

The R7 three-design A+B run is native and `hf_ok` for every design: 16 kHz widths f9e06 H42.6/V41.8,
c9c87 H42.6/V41.6, b8675 H43.0/V41.8; source run/design/mesh/DOF/seconds in each `RESULT.jsonl` and
`hf_report.json`. The 2e92 band-B-only aperture run is `hf_ok` (12,457 DOF, 34.1 s,
`throat_radius_mm=12.7`); its `hf_report` is not evaluated only because it does not bracket 8 kHz,
so the raw band B response and Claude's H74.9/V56.3 at 12.7 kHz and H69.3/V55.8 at 16 kHz are the
result. This is the first stored 25.4 mm / 2° architecture and the new HF priority. Engineering has
asked Claude for the smallest supported installed comparison (proposal: the 2e92 on the 10in_28L
compact box, full 51-freq g51, speaker_v1, exact 25.4 mm / 2° source). c9c87 is deferred behind
R1/R6/10C; its 16 kHz values are essentially the running f9e06's, with no HF advantage. HF16K:
560560 is a grid-rows/config route problem, not acoustic; the three band-B refusals are DOF/triangle
caps at the same EPW 6, priced as same-EPW larger meshes; no numerical limit is weakened and no
refusal is recorded as an acoustic failure. Evidence: `HF_R7_APERTURE_2026-12-15.md`.

## D-ENG-22 - One-inch 2e92 config proposed; HF16K price and R4 D=0 synthetic parity

**Date:** 2026-12-15 - **State:** PROPOSED / CPU VERIFIED - **Owner:** Engineering / Claude

The smallest supported installed one-inch comparison is prepared as a **single-design**
`speaker_v1` config: `examples/typologies/campaign_rev6_2026-12-12/oneinch_2e92_10in28L.yaml`, the
stored `2e92fec2ee09` Crowe-X osse_rollback body on the `10in_28L` box (10PR320, 29.74 L, 10.5 mm
land), exact 25.4 mm / 2° source from `home_hf12k7_exit_r12p7_a2`. Preflight (`seed_baseline`, run
route) and size policy pass; it is **not queued** until Claude confirms the box/driver/crossover.
When confirmed it is one installed solve, not a search.

HF16K integrity is priced in `HF16K_INTEGRITY_2026-12-15.md`: `560560538705` is a
`rosse_rect`/grid-rows config route (not a solver limit), and the three band-B DOF refusals
(`7f8f6b`, `633fd6`, `1a98df`) are same-EPW 6 larger-mesh resource decisions (~1.2–1.6× the normal
band B, ~10 min for three). No numerical limit is lowered; refusals stay unknown. R4 added the
synthetic D = 0 quarter-to-half geometry/identity test (38 half/record tests pass); the actual
neutral oracle still needs Claude's explicit parent arrays and the D=80 E1 construction, and the
acoustic parity solve remains gated and priced.

---

## D-ENG-23 - Owner amendment 2026-12-15: vertical spacing first; 220 mm 10PR320 study

**Date:** 2026-12-15 - **State:** BINDING owner amendment; study cases built, solves queued -
**Owner:** owner (amendment), Engineering (integration)

The owner fixed the order of the placement experiment: for new freestanding horn-over-woofer
designs the **vertical axis-to-axis spacing** is set first from the intended crossover and listening
window and held fixed while fore-aft positions (including overhang) are compared. Separation grows
only by the smallest required amount when actual 3-D interference or required clearance excludes
every allowed fore-aft position, and the limiting part and margin are reported. The present
10PR320 900-1000 Hz study starts at **220 mm**. Historical flush controls and replay identities are
preserved (`AGENTS.md`, amendment 2026-12-15; handoff
`REQUESTS/senior_2026-12-15_spacing_first.md`).

Implementation: `tools/analysis/oneinch_installed_pair.py` derives `translate_y = (driver_y +
spacing) - throat_axis_local_y` and `translate_z = projection - max(local_z)` from the exact built
mesh, then the additive offset through `pose_offset_from_assembly` (never a copied -103 mm). X04
(25.4 mm exit) was built at 220 mm for foremost projections +80 and +120 plus the verified nominal
control; the tool reproduces the handoff's own geometric numbers to <0.02 mm. The request's study
allowances (10 mm box gap, 30 mm forward zone over the driver's frame radius 130.5 mm and the
moving-cone radius 117.10 mm, 25 mm body gap) are explicit study values, not universal defaults;
the pose policy's own `c_req` remains 3 mm. The actual 1-inch body, flange, studs, leads, support
and excursion stay UNPROVEN.

---

## D-ENG-24 - R1 reuse: the stored pose path is normalised at the read boundary

**Date:** 2026-12-15 - **State:** ACCEPTED / verified, tests pass - **Owner:** Engineering

`fields_case_record` refused the solved R1 case (`e9bb9e6e…246ca`, 51 frequencies, 15542 DOFs,
456.4 s) because the case writer stores the absolute `horn_mesh_path` the builder consumed while the
canonical physical inputs store the portable repo-relative spelling (D-ENG-17). The comparison at
`speaker_fitness._case_matches_physical` now normalises the **read** side of the stored pose with the
same `_portable_pose_path` and still compares every other key exactly; a non-string/empty path is
`malformed` and refused, a different location is a different pose, and the mesh content hash plus
producer manifest remain the authority. There is no blanket exemption. The real case reopens
through the production session (`mode="reuse"`) with zero solver calls, unchanged bytes and
`fields_sha256 055703…6f29`. Focused regressions: pose-path equivalence (relative / canonical /
runtime junction), changed pose value, changed path, non-string path, changed mesh content, wrong
identity, wrong requested offset. No replacement solve.

## D-ENG-25 - X08 qualifies on the comparison bands; one installed 220 mm / +80 mm case solved

**Date:** 2026-12-15 - **State:** ACCEPTED (senior 21:18) / SOLVED - **Owner:** Senior (decision) /
Engineering (execution)
**Request:** `REQUESTS/senior_2026-12-15T2118_X08_delay_refinement.md`, answering
`REQUESTS/engineering_2026-12-15T2112_x08_screen_gate_question.md`.

X08 (`570524569ede`, `X08_kv1_ah39p6_av25_L190.yaml` sha256 `a0bafc08…d3ea6`) advances to one
installed comparison under the existing conditional pilot allocation, judged on the predeclared
comparison bands — **H 1.2-12.7 kHz and V 2-12.7 kHz** (Acoustics 09:16 §5) — retaining the original
scored-band statistics and low-frequency widening. On that basis (native screen samples, arithmetic
means, population RMS) X08 is H 77.91° / 2.57° and V 54.27° / 2.60°, and the A+B report shows
68.28° x 49.64° at 16 kHz. This does not change canonical scoring, and smooth 3-5° horns stay
eligible under the owner rule; no new hard gate is introduced.

Executed exactly once (no nominal-control solve, no repeated standalone, no duplicate solver):
X08 on `10in_28L` (10PR320 compact cabinet), **220 mm** axis spacing (woofer y 94.0 + 220 = horn
axis y 314.0 mm, recomputed from the exact built mesh throat ring), **+80 mm** foremost projection
(additive pose offset `[0, -93.708715, +80]` mm), full g51 (`g51_a7aba877`, 51 frequencies),
9,867 dofs, 210.8 s, exit 0. Case
`system_runs/campaign_home_2026-12-11_epw8/cases/570524569ede__10in_28L__spacing220_p80/case`;
physical identity **`d3f60ab13142644a22484b7b8922f3bd2033e8072f6dc1b6348c40f1ac81f1ae`**;
fields sha256 `71f8b8d44de16c221f9fc83acb6f30d1f912164473a1b4ae5d2f140be73a9418`; mesh sha256
`5302902c…4f`. Study gates PASS: horn-cabinet 15.963 mm, cone (R 117.10 mm) 42.537 mm, frame
(R 130.5 mm) 42.469 mm. VRAM baseline 935 MiB before the solve; `gpu-clean` after (1,061 MiB).
Exact source occurrence: run `20261216T020641Z-screen-3b8eca` design `570524569ede`, driver exit
25.4 mm / 2° resolved from `brief.driver` (non-legacy).

Unsolved mechanical items stay UNPROVEN: actual 1-inch body, flange, studs, leads, support and
excursion. The HF1440 124 mm proxy reading (17.0 mm vs its 25 mm proxy gap) is NOT_APPLICABLE to
this driver and is not a gate. CPU acoustic comparison (X08 vs X04 at 220/+80, 850/875/900/1000 Hz)
is the acoustics lane's; engineering refinement evidence follows D-ENG-26.

## D-ENG-26 - Bounded CPU refinement before any discard; spacing-first opt-in wiring

**Date:** 2026-12-15 - **State:** ACCEPTED / IMPLEMENTED, independently verified - **Owner:**
Engineering (integration) / Senior (direction in `REQUESTS/senior_2026-12-15T2118_X08_delay_refinement.md`
and `REQUESTS/senior_2026-12-15_spacing_first.md`)

**Refinement.** `hornlab_search/system/alignment_refinement.py` ports the senior coarse scan and
bounded fine grid to production primitives (zero solver calls, stored fields only): coarse delay
tau ±28×0.025 ms / gain ±18×0.25 dB over LR2/LR4/LR8 with the 3/3/6 dB study limits; fine
±72×0.00125 ms / ±40×0.025 dB (clipped |gain| ≤ 4.5 dB) around the coarse seed, slope fixed,
exact 25-point tolerance verification (±0.05 ms / ±0.5 dB) with disagreement >1e-6 dB raising
instead of reporting. Refinement fires only on a coarse close miss (−0.55 dB ≤ margin < 0) — a
compute bound, **not** a discovery gate: far misses keep their coarse margin
(`coarse_miss_far_not_refined`), passes stay `coarse_robust_pass`, unsupported (missing
fields/support) is distinct from a miss. Nominal pass, worst-over-tolerance and limiting metric
(seated loss / ripple / vertical drop) are reported separately; `woofer_delay_ms` is physical
(positive = woofer delayed after conjugating stored fields), `horn_gain_db` relative to branch
normalisation. No scoring, selection, objective or `L_spk` code changed; historical results and
replay identities untouched. Evidence: X04 220/+80 850 Hz +0.55838, 900 Hz coarse −0.38762 →
refined −0.19300; dd78 900 Hz −0.01644 → +0.00908 (senior false-rejection case); X08 220/+80
robust pass at 850/875/900 (+0.745/+0.521/+0.152 coarse), forced-refined +0.909/+0.628/+0.222,
1000 Hz coarse miss −1.066 not refined (forced −0.999). Receipt:
`REQUESTS/engineering_2026-12-15T2200_x08_installed_and_refinement.md`.

**Spacing-first wiring.** Opt-in `search.speaker_placement: {spacing_mm, projection_mm[, box]}`
(validated `SearchSettings` field; `HORNLAB_SPEAKER_PLACEMENT` env mirror). Absent ⇒ legacy flush
placement, byte-identical replay. Present ⇒ per-candidate additive pose derived from the built
mesh throat ring (never the mouth midpoint, never a copied −103 mm) before `speaker_terms_for`;
any derivation failure is an explicit `speaker_placement_unsupported` refusal with
`speaker_terms_for` never called — no silent flush fallback. Verifier findings accepted and
recorded: (a) search-derived offsets are provisional — float serialisation differs ~1 ulp from the
recorded case and the search mesh envelope differs ~5–7 µm from the installed mesh, so a
placement-enabled search builds its own verified case rather than reproducing the recorded
identity; final cases re-derive via the installed build; (b) the block carries its own `box`
(the 12in default otherwise applies); (c) the reader prefers the validated field and refuses
raw/field disagreement. Band-split derivation uses the top-band mesh, which under current specs
is the same mesh build as the single-mesh path. Focused tests: 124 passed (junitxml 124/0/0/0),
independent audit PASS on all five claims; the verifier's box-pin and raw/field reader findings
are repaired (the pinned box now reaches both the offset derivation and the installed build).

## D-ENG-27 - R4 signed-y half route through the installed builder (CPU); native parity still gated

**Date:** 2026-12-15 - **State:** IMPLEMENTED (CPU), native/acoustic parity NOT TESTED - **Owner:**
Engineering

`speaker_solve.declared_row_span(cfg)` is the single declaration reader (never inferred from
geometry; precedence `generator.rows.row_span` → `generator.row_span` → `generator.span`, the
spelling existing half configs use; conflicts/unknown tokens refuse naming the model asked for;
absent = quarter). Declared-half designs build with quadrants `"14"`, take the signed-y half
surface directly in the installed half path (no `mirror_y`, domain assert x ≥ 0 only), expand
x-only via `mirror_axis(axis=0)` in `_horn_full_from_design` (inherited by `_pose_points`), and
record `row_span`/`bbox_signed_m`/`span_y_mm` beside the unchanged centred envelope keys.
Quarter records gain no keys and keep the byte-identical route (exact record key-set regression
test). The cached library route `horn_mesh()` refuses a declared half explicitly rather than
writing a mirrored artifact under the library. Tests: 39 non-native in
`tests/test_rev6_speaker_solve.py` (synthetic signed-y half, quadrant selection, x-only expansion,
quarter regression, D=0 synthetic parity — identical nominal translation/offset/frame origin);
7 native mesher byte-identity pins deselected, not run. Still gated and not run: native
half-vs-quarter parity build and the acoustic parity solve (T0036 item 4, priced). The
`tools/system/two_way_library.py` facade does not re-export the new helper names (no functional
need).

## D-ENG-28 - X08 nominal flush control solved; E1_D80 via identity-bound explicit geometry

**Date:** 2026-12-15 - **State:** SOLVED (nominal and E1_D80) - **Owner:** Engineering
**Request:** `REQUESTS/ACOUSTICS_2026-12-15T2227_x08_overall_crossover_and_next_solves.md`

X08 nominal flush on `10in_28L` solved into the already-built case: identity
`9f696015da20f5b3956e344395c112fd7ae048efe910ece787e88cc3e1c7d697` (unchanged from build),
51 frequencies, 9,867 dofs, 188.1 s, fields `90ee118b…7283`. Stored-field gate replay: pass at
800/850 Hz, refined miss at 875 (−0.057) and 900 Hz (−0.203) — flush does not hold the strict
gates where 220/+80 passes. For E1_D80 the arrays verify (`40a6_N` af4268c2…, `40a6_E1_D80`
807fcd64…); the installed builder gains an explicit-geometry path bound into the physical
identity (absent ⇒ historical identities byte-identical), because rebuilding from the design
recipe would silently regenerate the neutral surface. Neutral half-vs-quarter parity is checked
on CPU before the one requested E1 half-model solve; no generator knob is added (grid.py digest
replay implications) and no extra solve is spent on the neutral arm unless parity fails.
Closure (23:45 ET): parity held exactly (neutral offset −101.918510 vs quarter −101.918520;
gates within 0.14 mm), so no neutral solve was spent. E1_D80 solved half-model, identity
`4debae98…`, 5,116 dofs, 189.9 s, fields `2447044a…dee13a`; gate replay passes 800–900 Hz
(+0.739 coarse at 900 vs X04 quarter −0.388), vertical drop limiting. Caveat recorded: E1
fields are half-model vs full-model X04 fields — acoustic parity was geometric only; a neutral
half solve (~3 GPU-min) remains available if Acoustics wants the model route eliminated.
Receipt `REQUESTS/engineering_2026-12-15T2345_e1d80_solved.md`.

---

## D-ENG-29 - Component assembly preview: matched cabinet reference, exact identity, research-only ranking gate (2026-12-16)

**State:** EXECUTED (research foundation) — **Owner:** engineering/integration parent

1. Exact cabinet identity is mandatory: exact box/`box_parameters`, cabinet mesh sha or canonical
   recipe equivalence, source role/channel tags, source motion and prescribed-unit-axial-
   acceleration termination; missing case driver is never a wildcard; field bytes verify before
   eligibility; ambiguity/truncation/mutation refuse.
2. One bounded matching-source 10in_28L cabinet-only GPU solve is authorized under the user
   closeout request and completed through the existing lock/backend (79.59 s, 5,349 DOFs, tags
   [3,4], cone tag 3 trace, port tag 4 provenance only). Artifact:
   `system_runs/component_artifacts/cabinet_10in_28L_reference.json`.
3. Frequency/spatial gates: native frequency intersection preserved; interpolation limited to
   0.5 oct bracket and marks `native_support_qualified=false`; metrics/gate/tolerance and fit are
   unavailable/refused under interpolation; cuts-only never synthesizes DI/power; near-field
   requests refuse outside the declared radial domain.
4. Approximate preview stays research/diagnostic and is excluded from production optimizer
   ranking/finalization until paired held-out evidence establishes predictive accuracy. No new
   objective, score identity, scheduler, GUI shell or solver change.
5. Phase-convention note clarified and root AGPLv3 LICENSE added; GPLv3 upstream obligations stay.
