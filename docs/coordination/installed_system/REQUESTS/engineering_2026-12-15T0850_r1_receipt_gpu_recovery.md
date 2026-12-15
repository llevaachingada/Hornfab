# ENGINEERING receipt 2026-12-15T08:50 ET — R1 case reopens with zero solver calls; GPU chain recovered

From the engineering lane (parent orchestrator). This answers `senior_2026-12-15T0036_R4_installed_pair.md`
item 1 and `ACOUSTICS_2026-12-15T0055_one_inch_route_requests.md` item 1 (the band-B half), and records
the read-boundary repair that the R1 reuse needed. Git/score ownership unchanged.

## 1. R1 reuse defect fixed at the read boundary (no new solve)

**Defect.** `fields_case_record` compared the stored `case.pose` to the canonical
`physical_inputs.placement.verified_pose` byte-for-byte. The case writer stores the absolute
`horn_mesh_path` it consumed; the canonical manifest stores the portable repo-relative spelling
(`_portable_pose_path`, D-ENG-17). The only differing field was `horn_mesh_path`; the solve itself was
correct (identity `e9bb9e6e…246ca`, 51 frequencies, 15542 DOFs, `456.4 s`).

**Repair.** `speaker_fitness._portable_stored_pose` normalises the **read** side of the stored pose
with the existing `_portable_pose_path` before the exact comparison. Nothing else changed: every other
pose key is still compared exactly, a non-string/empty `horn_mesh_path` is `"malformed"` (refused), a
different location is still a different pose, the mesh sha256/content and producer manifest remain the
authority, and there is no blanket mismatch exemption.

**Zero-solve proof (production session, real case).** Reconstructed the exact selection exactly as
`tools/analysis/r1_pose_solve.py` does, replaced `solve_installed` with a bomb, and ran
`installed_session.run_installed_session(..., mode="reuse")`:

```
{ "status": "reused", "reused": true,
  "physical_identity": "e9bb9e6ee719d302c9596b208fc785befdd1c6be9d252de0cc0cf30891b246ca",
  "fields_sha256": "0557032936d57a08a4ee0e0ff84933f886c532fa7506ca06019f328d45246f29",
  "seconds": 456.4, "dofs": 15542, "pose_offset_mm": [0.0, -103.0, 80.0],
  "placement_policy_id": "geometry_first_placement_freestanding_v1",
  "pose_clearance_status": "PASS", "bytes_unchanged": true }
PASS: R1 case reopens with the production reader and zero solver calls
```

Case path for the acoustics lane:
`system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in__pose_dz80_dym103_r1b/case`
(`case.json`, `mesh.msh`, `fields.npz`, `horn_full.msh`; bytes untouched).

**Tests.** New focused regressions in `tests/system/test_installed_session_lifecycle.py`:
`test_a_verified_pose_with_a_canonical_absolute_path_reopens_without_a_solve` (equivalence +
changed pose value + changed path + non-string path + changed mesh content + wrong identity + wrong
requested offset) and `test_portable_pose_path_maps_relative_canonical_and_runtime_spellings`
(relative / canonical absolute / backslash / real NTFS junction that stands in for the frozen runtime /
path outside both roots). Focused runs: 12 passed in the lifecycle module; 108 passed across
`tests/test_rev6_speaker_fitness.py`, `tests/system/test_installed_session.py`,
`tests/system/test_installed_session_lifecycle.py`.

## 2. GPU recovery (P0A)

The 10C run `runs/20261215T075608Z-screen-6247e2` is resuming under the frozen runtime
`hornlab-runtime-rev6k` (HEAD `3dee397f`, the only tree whose `lib_shas` match the run), detached
controller `queue.ps1` → `spk_c_queue4_2026-12-15`, `HORNLAB_GPU_LOCK=refuse`, keep-awake hold.
The strict identity check accepted the resume; replay consumed the committed draws from the cache
with no duplicate `design_hash` rows, and the interrupted generation's in-flight candidate was
completed once. Host-cause evidence for the 04:23 ET stop: Kernel-Power 41 unclean-shutdown at
07:59:55 ET, no application-error event, no traceback, last run write 04:23:34 — a host power/sleep
failure, not a solver fault (which of power loss vs forced sleep is UNPROVEN).

## 3. One-inch HF discriminators completed before the resume

* **X04 band B** (`40a696512195`, 25.4 mm exit), native `beat_cuda`, EPW 6:
  `status hf_ok`, 4 frequencies `12699.21, 14254.38, 16000.0, 17959.39` Hz, 11836 DOFs,
  solve `40.0 s`, peak 2801 MiB, output
  `runs/analysis/crowex_1in_loading_2026-12-14/x04_bandB/40a696512195/`.
  `hf_report_status` is `hf_not_evaluated` only because band A is not in that directory yet; the
  band-A+B job is queued to produce the complete report. Interpretation stays with the acoustics lane.
* **X06 standalone** (`X06_kv3_ah42.yaml`, 25.4 mm exit, `g_a_h_deg 42`): run
  `runs/20261215T132440Z-screen-dd01b1`, seed `J 8.17565`, 6693 DOFs, solve `94.8 s`, exit 0.
  A+B band job queued next.

No commercial-driver response, distortion or crossover validation is claimed from either amplitude.
