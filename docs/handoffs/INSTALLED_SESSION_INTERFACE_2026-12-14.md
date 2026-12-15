# Installed-session interface for the GUI owner — 2026-12-14

One page. Everything here is CPU-only except an authorized `mode="auto"` miss, which dispatches one
installed solve; no YAML editing and no raw solver traceback is needed by a semi-technical operator.
Evidence and the demonstration:
[`docs/evidence/installed_integration_2026-12-14/README.md`](../evidence/installed_integration_2026-12-14/README.md).

Module: `hornlab_search/system/installed_session.py`.

## The five calls

```python
from hornlab_search.system import installed_session as S

# 1. ASSEMBLY. source is any form speaker_solve.resolve_case accepts
#    (FAV id, (run_dir, design_hash), stored case.json path).
sel = S.select_assembly(
    source, box="12in", model="full",
    pose_request=None,                       # None = the stored/nominal placement
    pose_offset_mm=None,                     # or (dx, dy, dz) mm relative to the nominal solver pose
    # or {"dz_mm": 0.0, "dy_mm": None},     # assembly-frame request; None derives lowest legal height
    horn_mesh=None,                          # exported full horn mesh; required for a pose
    ranges=None,                             # contracts.AssemblyRanges; never invent bounds
    driver_frame=None,                       # frame_od_mm / depth_behind_baffle_mm / center_y_mm
)
# Pass either pose_request or pose_offset_mm, not both.
sel.to_dict()      # stable assembly record: offsets, geometry id, policy id+digest,
                   # clearance status + honest reading, support, driver_frame_checked, mesh/cabinet sha

# 2. RUN. grid is an explicit named grid: "search" (28-point default) or "full" (51-point
#    reference grid, g51_a7aba877). The grid enters the physical identity and the cache address.
#    mode="auto"  reuses a verified field case, otherwise solves once -- a miss REQUIRES
#                 authorized_by from the approved request; a caller must never invent it.
#    mode="build" CPU only: build and record the verified solver input, never solve.
#    mode="reuse" never builds or solves; a miss is REFUSED_STALE.
res = S.run_installed_session(
    sel, out_dir=case_root, source=source, mode="auto", grid="search",
    horn_epw=None, f_max_hz=None, authorized_by=None, backend=None)
# res["status"]  -> "verified_solver_input" | "solved" | "reused"
# res["reused"], res["grid"], res["grid_id"], res["n_frequencies"], res["physical_identity"],
# res["mesh_sha256"], res["fields_sha256"], res["pose_offset_mm"], res["horn_translation_m"],
# res["horn_translation_nominal_m"], res["frame_origin_m"], res["tag_areas_m2"], res["score_present"]
# A hit is read-only: case.json/mesh.msh/fields.npz are never rewritten, and score.json is
# not required (score is a derived artifact, not part of the physical field identity).

# 2b. HISTORICAL IMPORT (read-only baseline). Validates a pre-manifest stored case (for example
#     the 51-frequency control 7432736f593c__12in) against the same physical inputs. Passing
#     rebuilt_mesh_sha256 (from mode="build") proves the stored mesh is the rebuilt nominal control.
hist = S.historical_field_record(
    stored_case_dir, source=source, box="12in", model="full", grid="full", horn_epw=8.0,
    rebuilt_mesh_sha256=None)
# hist["historical"] is True; it is not a v3 cache hit and never modifies the stored directory.

# 3. COMPARE. Baseline vs optimised crossover on two stored cases, one contract.
#    Both cases must match on frequency grid, angular sampling, observation frame/distance,
#    model, numerical solver_meta, source tags/areas and balloon grid; a pose may differ.
cmp = S.compare_alignment(control_case_dir, variant_case_dir, fcs=None)
# cmp["compatibility"] = the validated shared field identity (grid_id, n_frequencies, ...)
# cmp["control"|"variant"] = {phase_check, n_admissible, fixed, fixed_at_900, constrained, free}
# cmp["delta"]["fixed"|"constrained"] = {l_spk, seated_cancellation_db, on_axis_ripple_db, fc_hz, ...}
# rows carry raw sys18_20/sys18_40 and support_gate (gate_id installed_support_gate_v1);
# cmp["notes"] carries the two sentences that must be shown verbatim.

# 4. SAVE / REOPEN.
S.save_session(document, path); doc = S.open_session(path)
```

## Errors: branch on `code`, show `message`, offer `remedy`

`select_assembly`, `run_installed_session`, `historical_field_record` and `compare_alignment` raise
`S.SessionRefusal` with `.code`, `.message`, `.remedy`, `.as_dict()`.

| code | UI behaviour |
|---|---|
| `REFUSED_DESIGN` | "That design is ambiguous or missing." Offer the exact asset picker. |
| `REFUSED_CABINET` | Name the supported cabinets (`speaker_solve.BOXES`). |
| `REFUSED_POSE_POLICY` | The request is outside the spec's declared range. Show the range. |
| `REFUSED_POSE_ILLEGAL` | Show `message` (it names the offending solid) and the frontier suggestion. |
| `REFUSED_POSE_UNPROVEN` | The placement is not marked PASS. Offer the last legal pose. |
| `REFUSED_ASYMMETRY` | "A side-to-side offset needs the full model." Switch `model`. |
| `REFUSED_SOURCE_DATA` | Missing horn mesh / driver data, or a historical case that fails compatibility. Name the field. |
| `REFUSED_STALE` | A `reuse` request with no verified field case. Offer `mode="auto"`. |
| `REFUSED_SOLVER` | Backend/GPU problem or a bad solve answer, not an acoustic result. Offer retry, never a penalty. |
| `REFUSED_GRID` | The named grid is unknown. Offer `"search"` (28-point) or `"full"` (51-point). |
| `REFUSED_STORAGE` | The directory already holds artifacts that do not verify for this exact assembly/grid/pose (or were tampered with). Offer a fresh `out_dir`; never overwrite. |
| `REFUSED_UNAUTHORIZED` | A solve miss without an authorization. Do not invent one; show the approved request reference. |
| `REFUSED_INCOMPARABLE` | The two field cases are not matched; no delta is reported. Show the listed mismatches. |

`S.STALE_EVIDENCE_CODES` is the set a "retry with solve" action may follow; every other code means
the input itself is unsupported or unsafe.

## What the UI must not do

- **Do not offer a pose the policy refused.** `select_assembly` already refuses; do not re-derive a
  fallback "closest" pose in the client.
- **Do not let the UI invent `authorized_by`.** A GPU solve only runs from an approved request; the
  guided flow may reuse/compare/build/select without it, and must show "solve needed, not yet
  authorised" on a miss.
- **Do not silently change `grid`.** `full` is the stored reference grid (51 points); `search` is the
  28-point optimizer grid. Comparing across grids is refused before any delta; reusing a directory
  solved on another grid/pose is refused without overwriting.
- **Do not display `l_spk` alone.** Always the row plus `seated_cancellation_db`, `on_axis_ripple_db`
  and `n_admissible`. `free` is a bound, never a selectable result.
- **Do not present raw SYS-18 `PASS` as a support-gate pass.** Show `support_gate` verdict and the
  raw `sys18_20`/`sys18_40` status beside it; missing/sparse support is `INSUFFICIENT_SUPPORT`, and
  a raw `FAIL: ...` stays `FAIL`.
- **Do not present any delay as a DSP setting.** Show `woofer_delay_ms` only beside
  `cmp["notes"]`, which says it is a relative research value with the historical sign.
- **Do not show a saturated clearance as a measurement.** `sel.clearance["status"]` is `"at_least"`
  when the value hit the 50 mm search cutoff, `"measured"` otherwise.
- **Do not claim support was verified** when `sel.driver_frame_checked` is false or
  `sel.support` is `unmodeled_cantilever`.
- **Do not treat `mode="build"` or a historical import as an acoustic result.** They prove solver
  input / baseline identity only.
- **Do not treat a historical v2 cache entry as a verified hit.** The search cache never serves
  pre-manifest v2 records automatically (the driver exit is unrecorded); it re-solves into the v3
  identity. Only `historical_field_record` reads a historical case, read-only.

## Status for the UI

Preview, assembly selection, `mode="build"` and rejecting incompatibilities are usable now.
`run_installed_session(mode="auto")` needs a GPU lane and a non-empty `authorized_by` from an
approved request; until a job is authorised, the supported UI path is `select_assembly` ->
`mode="build"` -> `compare_alignment` on compatible stored/fresh cases, which is what the
demonstration exercised.
