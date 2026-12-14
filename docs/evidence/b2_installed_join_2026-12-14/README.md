# B2 installed dry join - ledger and blockers (2026-12-14)

Lane B, 2026-12-14. Scope: the B2 work package in
`docs/plan/HORNFAB_UNIFIED_SYSTEM_DISCOVERY_AND_COOPTIMIZATION_IMPLEMENTATION_PLAN_2026-12-13.md`
("map one verified plan to capability-checked dry runs; output exact join ledger and blockers").
CPU only, zero stage/solve calls, no dispatch, no GPU, no live service.

## The wiring gap, stated exactly

`hornlab_search.system.preview_identity.inspect_stage_plan` verifies a stored `StagePlanV1` against
its own evidence (mesh bytes, driver geometry, pose, spec) and returns `dispatch_allowed: False`.
Before this pass it had **no caller outside its own unit test** (`tests/system/test_stage_plan.py`):
no ledger, no blocker list, no capability check, nothing that consumed it. That is what "B2 is not
wired" meant, and it was accurate.

What this pass adds:

- `tools/analysis/rev6_b2_join.py` - the join. For each packet it records the plan id, spec id,
  the inspector's evidence digest and per-file sha256s, the local Boundary Lab capability token
  (`probe_boundarylab`, read-only), whether a case exists for the plan, and every blocker.
- `tests/test_tools_analysis_rev6_b2_join.py` - two tests: the three stored packets join with full
  evidence and zero dispatch, and the seven refusal controls all refuse or block.
- `JOIN_LEDGER.md` / `join_ledger.json` in this folder - the run on the three stored packets.

Not done here, and stated as a blocker rather than faked: the **product path** (GUI/server preview)
still does not call the join. Those files are being edited by another writer
(`gui/server.py`, `gui/data_hw_new.py`, `gui/static/hw_new.js` are modified in the working tree), so
wiring them is the parent's integration step, not this pass. The join is callable now; the call site
is the remaining work.

## Result on the three stored packets

`system_runs/stage_plans_2026-11-30/assembly_{1,2,3}_*.json`, run 2026-12-14:

| plan_id | spec_id | evidence sha256 | capability | case | blockers |
|---|---|---|---|---|---|
| `6a903e62e48f0a1e` | `ecbf55495a21ab54` | `68d50d40457e6053...eaf115d4` | `BL_CAPABILITY_OK` | **missing** | NO_CASE_FOR_PLAN, BL_PROJECT_NOT_VALIDATED, NO_DISPATCH_GRANT, DRY_EVIDENCE_ONLY |
| `329b8fe30054d6bf` | `949b2895ab07399a` | `c56c9ee87a8296a9...cba3d14ef` | `BL_CAPABILITY_OK` | **missing** | same four |
| `2f436acb47af649a` | `32ceb66647cf1ff8` | `5ec2f0e8728ae19f...88a1e68e` | `BL_CAPABILITY_OK` | **missing** | same four |

- All three plans still verify: their evidence digests are stable, every referenced file exists, and
  the pose re-resolves to the recorded `pose_geometry_id`.
- All three **case directories do not exist**. The packets were written but never staged; each plan's
  own `bl_validation.bl_project_validated` is `false`. That is a replay miss, recorded as
  `NO_CASE_FOR_PLAN`, not silently treated as an empty case.
- Boundary Lab itself is present and verified on this machine (`BL_CAPABILITY_OK`), so the blocker is
  the missing case and the absent grant, not the toolchain.
- No row can dispatch: `dispatch_allowed` is `false` on every row and the join has no code path that
  writes a case.

## Refusal controls (all PASS)

Run on a deep copy of packet 1; a control passes only when the join refuses or blocks:

| control | outcome |
|---|---|
| malformed: JSON is not a stage plan | `DataQualityError: kind must be 'system.stage_plan_v1'` |
| missing field: drop `pose` | `DataQualityError: missing required key(s) ['pose']` |
| wrong `plan_id` | `DataQualityError: declared plan_id ... does not match the payload` |
| stale spec: declared `spec_id` does not match the body | `ValueError: stale stage spec` |
| changed / frozen request (`expected_sha256` differs) | `ValueError: stage evidence differs from frozen request` |
| missing mesh evidence (path absent) | `ValueError: mesh mismatch or distinct full-domain join unsupported` |
| replay miss (no case dir) | blocked: `NO_CASE_FOR_PLAN` |

No control was allowed to pass a bad packet, and the replay-miss control blocks rather than raising,
which is the distinction the packet asks for ("demonstrate zero dispatch on malformed data, missing
fields or replay miss").

## Field requirements the join enforces (from the frozen V1 contract, not invented here)

A packet is admissible only with every `StagePlanV1` field present (`candidate_id`, `asset_id`,
`horn_physical_solve_id`, `horn_mesh_sha256`, `horn_design_hash`, `horn_mesh_path`, `source_group`,
`full_domain_mesh_path`, `full_domain_group`, `cabinet`, `cabinet_overrides`, `pose`,
`pose_geometry_id`, `driver`, `bl_validation`, `case_dir`, `spec_id`), plus:

- `cabinet` keys: `external_width_mm`, `external_height_mm`, `external_depth_mm`, `wall_mm`,
  `net_volume_l`, `port_length_mm`, `port_area_m2`;
- `driver` keys: `driver_yaml`, `model_fidelity`, `sd_cm2`, `frame_od_mm`, `area_equivalent`,
  `throat_driver`, and `geometry_yaml` (required by the evidence check);
- a declared `plan_id` that equals the recomputed body hash, and a `pose_geometry_id` that
  re-resolves exactly.

## Handoff to S: preset/variable geometry parity fixture

The packet asks for a preset-vs-variable geometry parity fixture. It is not in the checkout yet, and
it must be built from real solved evidence, not synthesised. The fixture S needs to supply:

1. **One horn whose solid geometry is identical under both encoding paths** - the same physical
   surface produced once as a preset/saved asset and once through the variable/recipe path - with
   both `mesh.msh` sha256s recorded. If the two encodings produce different triangle sets, that is a
   result, not a fixture failure; record both digests and say so.
2. For each encoding: `horn_mesh_sha256`, `horn_physical_solve_id`, `design_hash`, the full-domain
   mesh path + sha256, and the solved installed case (`case.json` with `status: solved`,
   `fields.npz`, `mesh.msh`).
3. The join then runs on two `StagePlanV1` packets that differ **only** in `horn_mesh_path` /
   `horn_mesh_sha256`. Expected: two different evidence digests; the same `verified_installed_key`
   only if the declared physical inputs are identical; otherwise an explicit refusal.
4. Field requirements the S side must carry for reuse to be checkable:
   `geometry`, `mesh`, `boundary_conditions`, `sources`, `solver`, `precision`, `symmetry`,
   `frequencies`, `observations`, `basis`, and an independent `fields_sha256` - the eleven
   discriminants `preview_identity.verified_installed_key` requires. A packet missing any of them is
   refused, not defaulted.

Until that fixture exists, the join can prove staleness and refusal but not equivalence between the
two geometry encodings. That is the honest limit of this pass.

## What this establishes / does not

Established: the inspector is now consumed; the three stored packets join with stable evidence and
zero dispatch; seven named failure modes refuse or block with the exact message; the missing case and
absent grant are visible as blockers instead of silent gaps.

Not established: that any of the three assemblies can be staged (no case exists), that preset and
variable geometry are equivalent (no fixture), any acoustic or physical claim, and any dispatch
authorisation. The product-path call site is still open and belongs to the parent.
