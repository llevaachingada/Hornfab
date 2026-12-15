# Installed two-way session: pose, evaluation, crossover comparison — 2026-12-14

Installed-system integration lane (readiness plan §2, item 2). CPU only: no GPU solve, no launch, no
queue, no deployment, no Git mutation, no package install. Canonical checkout
`C:\Users\hunte\Hrns\hornlab-search`, branch `task/rev55-sci-2026-12-11`, HEAD `0897394f` plus the
concurrent working tree. Raw captured output is in [`data/`](data/).

**What this record claims:** an existing supported assembly now goes from exact selection through a
physically valid, genuinely different pose to *verified solver input* with byte-level provenance,
and a baseline-versus-optimised crossover comparison now runs on real stored installed fields under
one contract. **What it does not claim:** no new physical solve was run for the pose variants, no
measured improvement is established, and no delay, level or product setting may be exported.

## 0. Reproduction

From the canonical checkout, production `.venv`. Each script is the exact one that produced its
`data/` file, and each was re-run from this tracked copy after being moved out of `scratch/`:

```powershell
$env:HORNLAB_GPU_LOCK='refuse'
.venv\Scripts\python.exe docs/evidence/installed_integration_2026-12-14/scripts/pose_pair.py
.venv\Scripts\python.exe docs/evidence/installed_integration_2026-12-14/scripts/alignment.py
.venv\Scripts\python.exe docs/evidence/installed_integration_2026-12-14/scripts/refusals_and_frontier.py
```

Byte check: all three exits are 0 and every `data/<name>.recheck.txt` is **SHA-256 identical** to the
`data/<name>.txt` quoted below (`pose_pair`, `alignment`, `refusals_and_frontier` all
`identical=True`). The scripts write their case trees under
`scratch/installed_session_2026-12-14/`; that directory is a scratch artefact, not evidence.


## 1. What was missing, and what now exists

| Step | Before | Now |
|---|---|---|
| Exact assembly selection | `resolve_case` refused the nested benchmark run the 7432 case records | `resolve_case(..., allow_nested=True)` under the same literal-path rule already proven in `library_leaders` (`..`, absolute, drive letter and globs refused) |
| Pose reaches the solver | `build_installed` had no translation parameter; `shift` was a hard-coded flush literal; the resolver *refused* every non-zero pose | `build_installed(pose=...)` / `pose_offset_mm=...`; the offset is recorded, converted from the assembly frame, and checked after the build |
| Pose identity in the cache | identity covered design/box/model/grid/mesh only | the pose is a physical discriminant; a nominal placement adds **no** key, so no stored record changes identity |
| Crossover comparison | `alignment_study.compare_modes` existed but nothing consumed it as a baseline-vs-variant result | `installed_session.compare_alignment` adds the comparison, the shared grid and the plain-language tradeoffs |
| Sparse-support false pass | a detector `PASS` reads as "no null" even with 0–1 samples | `system/support_gate.py` (new, versioned `installed_support_gate_v1`) returns `INSUFFICIENT_SUPPORT` instead, and never flips a detected `FAIL` |

Files: `hornlab_search/system/speaker_solve.py`, `search/speaker_fitness.py` (pose discriminant
only), `system/installed_session.py` (new), `system/support_gate.py` (new),
`tests/test_rev6_speaker_solve.py`, `tests/system/test_installed_session.py` (new),
`tests/system/test_support_gate.py` (new). `system/score.py`, `system/crossover_study.py`,
`system/calibration.py` and `alignment_study.py` were **not** edited.

## 2. The exact assembly

- Horn `7432736f593c`, the 36 mm-exit (18 mm radius, 2.0 deg) Crowe-X control.
- Cabinet `12in` library box, 420 x 620 x 420 mm — inside the declared research spec ranges
  (340–510 x 470–850 x 260–570).
- Stored installed case `system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in/`:
  51 frequencies, `horn_epw 8.0`, full model, 15 542 dofs, solved 414.5 s.
- Recipe run `optimizer_benchmark_home_goal_2026-12-08/crowe_x/rep2_turbo`.

## 3. The pose actually reaches the solver (the milestone claim)

`scratch/build_pose_pair_2026_12_14.py`, production `.venv`, exit 0. Verbatim from
[`data/pose_pair.txt`](data/pose_pair.txt):

```text
control          offset_mm=[0.0, 0.0, 0.0]
  translation_m   [0.0, 0.508184, -0.211127]
  mesh            b00ad0d549ba538c  pts=15542 tris=31076
pose_low_seated  offset_mm=[0.0, -174.1972305075073, 211.1270456501962]
  translation_m   [0.0, 0.333987, 0.0]
  mesh            a9b387ae43738d0a  pts=15542 tris=31076
  clearance       {'status': 'measured', 'at_least_mm': 2.999999999999947, 'cutoff_mm': 50.0, 'saturated': False}
  support         seated_on_cabinet_top   frame_checked=False
pose_cantilever  offset_mm=[0.0, -120.0, 271.12704565019624]
  translation_m   [0.0, 0.388184, 0.06]
  mesh            8159c28e65c2a341  pts=15542 tris=31076
  clearance       {'status': 'at_least', 'at_least_mm': 50.0, 'cutoff_mm': 50.0, 'saturated': True}
  support         unmodeled_cantilever   frame_checked=False
== acceptance checks ==
control          mesh_differs=False pose_differs=False frame_frozen=True  status=verified_solver_input
pose_low_seated  mesh_differs=True  pose_differs=True  frame_frozen=True  status=verified_solver_input
pose_cantilever  mesh_differs=True  pose_differs=True  frame_frozen=True  status=verified_solver_input
stored campaign case mesh b00ad0d549ba538c
control          sha_matches_stored=True  horn y=[ -173.64,  526.18] z=[ -211.13,    0.00]
pose_low_seated  sha_matches_stored=False horn y=[ -173.64,  351.99] z=[  -40.00,    0.31]
pose_cantilever  sha_matches_stored=False horn y=[ -173.64,  406.18] z=[  -40.00,   60.31]
```

**Read this as three separate proofs.**

1. **The new path is not a competing build.** The nominal rebuild reproduces the stored campaign
   mesh **byte-for-byte** (`sha_matches_stored=True`, `b00ad0d549ba538c`), so every comparison below
   is against the historical control itself, not a look-alike.
2. **Two genuinely different poses are built, not just recorded.** The horn's own mouth top
   (`y_max`) moves 526.18 -> 351.99 mm (**174.2 mm lower**, seated) and -> 406.18 mm (**120 mm
   lower**, cantilever); the mouth plane moves 0 -> 60 mm further forward for the cantilever. The
   merged mesh sha changes with each. The `z` lower bound of −40 mm in the posed rows is the woofer
   cone recess, not horn geometry.
3. **Nothing is silently forced back to flush.** `frame_origin` stays at the nominal position for all
   three (`frame_frozen=True`), so the two poses are compared at one fixed seat rather than re-aimed;
   and the built `case.json` is re-read and its `pose_offset_mm` must equal the selected offset or
   the session refuses.

Two frame facts that must not be misread:

- `dz_mm` in `assembly_pose` is a shift from that module's own datum (throat plane), **not** a mouth
  offset from the baffle. At `dz_mm = 0` the 7432 mouth already sits 211.13 mm in front of the
  baffle. The conversion in `speaker_solve.pose_offset_from_assembly` recovers the nominal shift from
  the rebuilt points, never from a constant, which is why proof 1 holds.
- `achieved_clearance_mm` is a bounded search result with a 50 mm cutoff. `clearance_reading` marks a
  saturated value `at_least` and never prints it as a measurement. The seated pose's 3.00 mm is a
  real measurement; the cantilever's 50.0 mm is a lower bound.

## 4. Refusals (a bad input is a typed refusal, not a traceback)

[`data/refusals.txt`](data/refusals.txt), exit 0:

```text
refused REFUSED_POSE_ILLEGAL | resolved pose is not legal: status=VIOLATION min_distance_m=0.0 reason=horn geometry inside the cabinet solid (37_horn_vertices_inside_cabin
refused REFUSED_ASYMMETRY | lateral offset 25 mm breaks the x = 0 mirror
```

Every refusal carries a stable `code`, a plain sentence and a `remedy`
(`installed_session.SessionRefusal`). Codes in use: `REFUSED_DESIGN`, `REFUSED_CABINET`,
`REFUSED_POSE_POLICY`, `REFUSED_POSE_ILLEGAL`, `REFUSED_POSE_UNPROVEN`, `REFUSED_ASYMMETRY`,
`REFUSED_STALE`, `REFUSED_SOURCE_DATA`, `REFUSED_SOLVER`.

The derived-pose frontier for this horn, same file:

```text
dz=  0.0 dy_abs= 333.987 offset=(0.0, -174.197, 211.127) clear=2.999999999999947 support=seated_on_cabinet_top
dz= 20.0 dy_abs= 491.184 offset=(0.0, -17.0, 231.127) clear=50.0 support=unmodeled_cantilever
dz= 40.0 dy_abs= 491.184 offset=(0.0, -17.0, 251.127) clear=50.0 support=unmodeled_cantilever
dz= 60.0 dy_abs= 491.184 offset=(0.0, -17.0, 271.127) clear=50.0 support=unmodeled_cantilever
dz= 80.0 dy_abs= 491.184 offset=(0.0, -17.0, 291.127) clear=50.0 support=unmodeled_cantilever
```

Note the honest consequence: beyond `dz = 0` the derived height saturates, because the policy only
relaxes the rim gap (20 mm nominal -> 3 mm required), never below the cabinet top. A genuinely lower
hanging pose therefore needs an explicit `dy_mm`, and is labelled `unmodeled_cantilever`.

## 5. Phase convention and physical delay, verified per case

[`data/alignment.txt`](data/alignment.txt), exit 0. `alignment_study.propagation_sign_check`
discriminates the two sign conventions from signed vertical propagation alone, using no label:

```text
7432 nominal (control)   freqs=51 pose=[0.0, 0.0] half=None
   phase err (exp-i w t)  10.261 deg   (exp+i w t) 144.073 deg  -> exp(-iwt)
   admissible 65 of 1215 grid rows
   fixed_at_900 fc=900    LR2  delay=+0.419 ms gain=+0.0 dB  l_spk=2.6496  seated_cancel= -3.90 dB  on_axis_ripple=1.19 dB
   fixed        fc=800    LR2  delay=+0.385 ms gain=+0.0 dB  l_spk=2.4137  seated_cancel= -3.16 dB  on_axis_ripple=1.04 dB
   constrained  fc=800    LR2  delay=+0.485 ms gain=+2.0 dB  l_spk=2.1758  seated_cancel= -2.31 dB  on_axis_ripple=2.09 dB
   free         fc=800    LR2  delay=+0.085 ms gain=+2.0 dB  l_spk=1.7041  seated_cancel= -9.68 dB  on_axis_ripple=1.66 dB
```

- The stored convention is `exp(-iwt)` by a factor of ~14 in angular error, in all three cases
  (10.0–10.3 deg vs 138–144 deg). That is the solver convention `solve/phasor.py` declares.
- A stored `relative_delay_ms` of `+0.419` is therefore physically a **woofer** delay, consistent
  with a throat sitting behind the cone. `compare_alignment` reports it as `woofer_delay_ms` and
  states in every result that it is not a DSP setting.
- **The free mode is the trap the handback warned about, and the guard works.** `free` reaches
  `l_spk 1.7041` only by destroying the seated window: `seated_cancel = -9.68 dB` against −2.31 dB
  for the constrained winner. The constrained search excludes it by construction
  (window floor −3 dB, on-axis ripple ≤ 3 dB), and only `constrained` may be presented as an
  improvement. Presenting `l_spk` alone would recommend a cancellation.

## 6. Baseline vs optimised, stated for a builder

On the 7432 control, same grid, same zones, same contract:

| Setting | fc | slope | woofer delay | l_spk | seated cancellation | on-axis ripple |
|---|---|---|---|---|---|---|
| baseline (frozen v2 in-phase) | 900 | LR2 | +0.419 ms | 2.6496 | −3.90 dB | 1.19 dB |
| optimised (constrained) | 800 | LR2 | +0.485 ms | 2.1758 | −2.31 dB | 2.09 dB |
| rejected (free) | 800 | LR2 | +0.085 ms | 1.7041 | −9.68 dB | 1.66 dB |

In ordinary language: moving the crossover down to 800 Hz and delaying the woofer slightly lowers
the predicted response error by 0.47 while keeping the seated window coherent, at the cost of a
1.6 dB louder cancellation just outside it and 0.9 dB more on-axis ripple. The `free` row shows that
a further 0.47 is available only by pointing a null at the listener, so it is refused. Only 65 of
1215 searched rows satisfy the constraints — the admissible set is sparse, which is exactly why the
baseline must be shown beside the winner.

## 7. Real installed field provenance for a posed assembly

A stored posed case scores through the same path with its pose in the record
(`LEAD-500`, different horn, lateral +50 mm):

```text
LEAD-500 pose x=+50      freqs=51 pose=[50.0, 0.0] half=None
   phase err (exp-i w t)  10.016 deg   (exp+i w t) 137.728 deg  -> exp(-iwt)
== same horn, lateral +50 mm: delta ==
   fixed        l_spk +0.0029  seated_cancel +0.00 dB  ripple +0.00 dB  (fc 800 LR2, delay +0.530)
   constrained  l_spk -0.0037  seated_cancel -0.01 dB  ripple +0.01 dB  (fc 800 LR2, delay +0.630)
```

This proves the *consumer* side on real BEM fields with a recorded non-zero pose. It also shows a
50 mm lateral shift is nearly a no-op on these metrics — reported rather than dressed up.

## 8. Sparse support: the demonstrated false pass is now closed at the consumer boundary

`system/support_gate.py` (`installed_support_gate_v1`). Twelve tests in
`tests/system/test_support_gate.py`, including the exact 2026-12-14 counterexample (21 in-band nodes,
one finite off-axis sample, detector `PASS`): the verdict is `INSUFFICIENT_SUPPORT`, never `PASS`.

Rules, and the reasoning:

- a detected `FAIL` is preserved whatever the support, so no historical failure is re-read as a pass;
- a `PASS` becomes `INSUFFICIENT_SUPPORT` unless every required direction carries at least 3 finite,
  ≥2-distinct in-band samples — these are *coverage* requirements for the claim, not a new acoustic
  threshold;
- a detector that reports `proves_absence = false` cannot be upgraded by support alone;
- a missing direction is `UNSUPPORTED`, never satisfied by silence.

`system/score.py` and `system/crossover_study.py` were not touched; this is the eligibility boundary
their callers were missing, versioned so an older report cannot be silently re-read.

## 9. Cache reuse and invalidation

- Nominal placement adds **no** key to the identity payload, so every record written before the pose
  channel keeps its exact identity. Verified: `speaker_identity("12in","full")` equals the same call
  with explicit `(0,0,0)`.
- A non-nominal pose changes both the case directory and the verified request.
- `_cache_is_current` compares the recorded offset directly, because the stored `mesh_sha256` hashes
  the stored file and cannot prove which placement produced it. A stored posed case therefore never
  satisfies a nominal request (test `test_a_stored_posed_case_never_satisfies_a_nominal_request`).

## 10. Concurrent-write collision — resolved the same session

The cache owner's bounded driver-exit correction landed in `search/speaker_fitness.py` at 17:06:49,
in the same functions this lane had edited. Its version **keeps** the pose channel
(`_identity_payload(..., pose_offset_mm=..., physical_identity=...)`), so the two discriminants
compose rather than conflict.

Its first bytes were mid-flight: 26 of 53 tests in `tests/test_rev6_speaker_fitness.py` failed with
`physical_identity_invalid` pre-empting `verified_cache_blocked` (the physical identity was resolved
before the guard). The owner completed the guard ordering before this record was finalised. Confirmed
at the settled bytes:

```text
tests/test_rev6_speaker_fitness.py ............................................. 61 passed
```

The collision was reported in `NOTES_FOR_SENIOR.md` with exact node IDs and is closed there too. This
lane never edited that region.

**Settled joint verification** (production `.venv`, five BLAS caps, `HORNLAB_GPU_LOCK=refuse`,
`HORNLAB_BL_REAL_TESTS=0`, deselected `slow/gpu/crosscheck/native`):

```text
301 passed, 7 deselected in 88.16s (0:01:28)
```

across `tests/system/test_installed_session.py`, `tests/system/test_support_gate.py`,
`tests/test_rev6_speaker_solve.py`, `tests/test_rev6_speaker_fitness.py`,
`tests/test_driver_exit_cache_identity.py`, `tests/system/test_alignment_study.py`,
`tests/system/test_freestanding_e2e.py`, `tests/system/test_stage_plan.py`,
`tests/system/test_preview_identity.py`, `tests/system/test_stage_packet_verification.py`,
`tests/system/test_fixed_preview.py`, `tests/system/test_portfolio.py`,
`tests/system/test_horn_assets.py`, `tests/system/placement/`.


## 11. Not proven / open

1. **No new physical solve exists for either pose.** `pose_low_seated` and `pose_cantilever` are
   proven to *verified solver input* only. Their acoustic fields, and therefore any claim that a
   lower pose helps, are unmeasured.
2. **The compression driver is not modelled in the clearance check** (`driver_frame_checked=False`).
   The seated pose is legal against the cabinet solid and the modelled cone/port, not against a real
   driver body or a mounting bracket. Support is `seated_on_cabinet_top` or `unmodeled_cantilever`;
   neither is a fabrication approval.
3. **Excursion and sweep are unproven.** The owner amendment requires the moving cone/frame sweep to
   be respected; that predicate was not exercised here.
4. **No HF above 4 kHz.** The installed grid stops at 4 kHz; the 12.7 kHz HF hold is out of scope.
5. **The lateral +50 mm comparison** shows the metrics are insensitive to that shift. It is not
   evidence that placement does not matter; it is evidence that this particular change is small.

## 12. Priced request to Campaign A (smallest real solve pair)

The single missing input for a confirmed placement result. Two installed solves, same design, same
cabinet, same numerical policy, differing only by pose.

| | control | variant |
|---|---|---|
| horn / cabinet | `7432736f593c` / `12in` | same |
| pose offset | `(0, 0, 0)` — nominal flush | `(0, −174.197, 211.127)` mm — seated low |
| model / epw | full, `horn_epw 8.0` | same |
| frequencies | 51 (40 Hz–4 kHz) | same |
| dofs | 15 542 | 15 542 |
| established cost | **414.5 s** (stored campaign case, same mesh policy) | expect the same order |

- **Price:** 2 solves, ~14 GPU-minutes at the established 414.5 s per solve, ~0.42 GPU-hours with a
  50 % retry allowance. One machine-wide solve at a time under `HORNLAB_GPU_LOCK=refuse`.
- **Control can be reused, not re-solved:** the nominal rebuild is byte-identical to the stored mesh
  (`b00ad0d549ba538c`), so a fresh control solve is only needed if A wants a same-day pair.
  The minimum is therefore **1 solve (~7 GPU-minutes)** if the stored control fields are accepted.
- **Acceptance:** both cases solve to `status="solved"` with 51 frequencies and `solver_meta` naming
  both planes; `compare_alignment` then reports the same-grid baseline/constrained/free table for
  each, and the paired difference is read only where the seated window stays coherent.
- **Stop:** any DOF or mesh-sha drift from the recorded 15 542 / `b00ad0d549ba538c` control, any
  angle refusal, or a rank flip between control and variant under mesh refinement. A single pair
  establishes a local placement result only — never a general mechanism, never a build decision.

No launch is requested by this document. A owns dispatch.
