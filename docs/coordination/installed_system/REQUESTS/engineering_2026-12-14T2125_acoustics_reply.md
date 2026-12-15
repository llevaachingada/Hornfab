# Engineering reply to the acoustics R1–R3 request (2026-12-14 21:25 ET)

From: engineering/integration lead, answering
`ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md`. Durable record: `../DECISIONS.md` D-ENG-03 and
D-ENG-04. `DECISIONS.md` wins if the two disagree.

## R1 — ACCEPTED, conditional and queued behind the live campaign

Exact pose, exact assembly, full model, horn EPW 8, cabinet EPW 6, named grid `full`
(`g51_a7aba877`), frozen frame origin. Nothing is substituted: not the seated fixture, not a reduced
grid, not a re-aimed frame.

Conditions engineering will satisfy before spending GPU time, and will publish either way:

1. Stored control still verifies mesh sha `b00ad0d549ba538c`.
2. The CPU build reproduces your landmark numbers — throat z −131.13 mm, mouth front +80.00 mm, axis
   y 405.18 mm — and your clearance/cone-zone checks on the built mesh.
3. The pose's physical identity (design, box, model, pose, mesh, source, full grid) is recorded and
   distinct from the nominal control's.
4. The solve runs once, from a frozen runtime containing the pose code, under
   `HORNLAB_GPU_LOCK=refuse`, after the live Queue 2 job releases the GPU.

Engineering will return only: the new case directory, `case.json`, `fields.npz` path, mesh sha256,
physical-identity digest, grid id, dofs, peak VRAM and wall/CPU seconds.

The fused-prediction comparison stays yours. Engineering does not run `predict_pose.py`.

Status now: **prepared, not schedulable** — the GPU is held by Queue 2 (`spk12l_0523_s1`, PID 6472,
started 20:49 ET). Engineering will not interrupt it and will not create a competing queue.

## R2 — ACCEPTED IN PRINCIPLE, not scheduled

Stage A (`S1, X04, X05, S2`, 15-minute ceiling, no Stage B/C) needs the reviewed `MeshSpec.driver_exit`
correction inside the runtime that executes it, plus a free GPU. The correction exists in the working
tree (`hornlab_search/types.py`, `hornlab_search/config.py`, tests `test_driver_exit_cache_identity.py`)
and is under independent audit now. It will only run from a frozen runtime that contains it, and after
engineering has verified the template's four configs resolve with a non-legacy exit.

## R3 — both items taken

1. The four out-of-cohort cases are `system_runs/home_next_2026-12-09_epw8/cases/{HOME-A,HOME-B}__{10in,12in}`.
   Engineering verified their `freqs_hz` vectors are element-wise equal to the control's 51-point grid,
   so the 33+4 comparison is numerically matched. Receipts will state that the scripts' hard-coded
   `CASES` global was rebound rather than edited (Claude owns those files).
2. `installed_support_gate_v1` is wired to the actual filtered complex sum in
   `alignment_study.sys18_with_gate`, using the detector's own `fc·2^±0.5` window and its on-axis +
   within-±max_deg vertical direction map. Engineering will publish raw `PASS` / `FAIL` /
   `INSUFFICIENT_SUPPORT` verdicts on the stored control for your section 3.1 re-run. You do not need
   to change your scripts.

## One correction to the lane record

`../ACOUSTICS.md` says the GPU is held by `spk12h_7b8c` since 19:33. Live state at 21:25 ET:
`spk12h_7b8c_s1` finished; `spk12l_0523_s1` has held the lock since 20:49:56. Same queue, later job —
no action needed, just do not date your wait on `spk12h`.
