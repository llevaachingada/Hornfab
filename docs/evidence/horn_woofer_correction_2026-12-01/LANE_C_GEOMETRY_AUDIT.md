# Lane C — geometry and evidence audit (2026-12-01)

**Scope.** Lane C of `docs/handoffs/HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01.md` §3
("geometry and evidence"). Read-only audit of stage packets, candidate→case joins, geometric
centres/axes, an independent piston benchmark, the driver-A/B confound set and the mesh-control
evidence, ending in one bounded next experiment. No solve, no mesher, no GPU, no git mutation, no
edit to any existing file. This document is additive; nothing here rewrites historical evidence.

**Inputs read (all bytes on disk, none re-derived from prose):**

| what | path |
|---|---|
| packets | `system_runs/stage_plans_2026-11-30/assembly_{1,2,3}_*.json`, `manifest.json`, `README.md` |
| solved cases | `system_runs/system/hf_assemblies_2026-12-01/*/{adapter_spec,case.blab,reference_prepare,reference_solve,stage_report}.json`, `*/run/{manifest,request,domains,compiled-system}.json`, `*/run/frequencies/*.{json,npz}`, `*/bl_output/*/{source,mesh_info}.json` |
| installed cases | `system_runs/system/hf_overhang_2026-11-22/*`, `system_runs/system/hf_c4_mesh_2026-11-22/*` |
| mesh control | `docs/evidence/horn_over_cabinet_2026-11-22/c4/{levels.json,levels_L3.json,mesh_sensitivity.json,subset4/mesh_sensitivity.json,overrides_L*.json}` |
| studies | `system_runs/system/crossover_study_2026-11-30/crossover_study_v2_case-*.json` |
| horn identity | `system_runs/system/ref_case/horn_full/lecleach_rollback_1in_v6_9e02db06ecc3/{full_mesh_qa,provenance}.json` |
| BL geometry semantics | `C:/Users/hunte/Github/boundary-lab/geometry_providers/vented_enclosure/enclosure/parameters.py` (read only) |
| piston benchmark | `hornlab_search/system/piston.py` (existing module, formula verified against the textbook expression) |

**Field-path correction to the brief.** The packets have `pose`, `cabinet`, `cabinet_overrides`,
`driver`, `bl_validation` at top level, and `plan_id`/`pose_geometry_id` as fields — there is no
`spec` sub-object. The *cases* have no `manifest.json` field named `payload.spec.horn.translation_mm`
either: the identity lives in `reference_prepare.json` → `payload` (a JSON **string**) →
`assembly_geometry_payload.horn.translation_mm`, `…assembly_pose`, `…source` (the BL overrides),
`…mesh_info`, and in `stage_report.json` → `horn.*`. Everything below quotes the paths that exist.

---

## 1. Stage packets — declared values, and each one checked

### 1.1 Identity

| field | packet 1 | packet 2 | packet 3 |
|---|---|---|---|
| `plan_id` | `6a903e62e48f0a1e` | `329b8fe30054d6bf` | `2f436acb47af649a` |
| `spec_id` | `ecbf55495a21ab54` | `949b2895ab07399a` | `32ceb66647cf1ff8` |
| `candidate_id` (= screen id, README §Lane B) | `6be1211367f6679f` | `906cd1e75b26772e` | `104c2948d3f0b2b5` |
| `asset_id` | `0062fb59fbf63eae` | `0062fb59fbf63eae` | `94b63ed005acf50d` |
| `horn_design_hash` | `f04827bc5973` | `f04827bc5973` | `fd63b53adeaf` |
| `horn_physical_solve_id` | `99e3e30d7f22215d` | `99e3e30d7f22215d` | `881d52a92f3e561e` |
| `horn_mesh_sha256` | `9b4057c27ba72779dc07bbf4a50f910ea9223fb982f0071cb0fb3139cf49815d` | same | `2eb2feb2ca3d6af7c56f2e95ebdf6a92992e2cf17b104025785ab71e22aca384` |
| `horn_mesh_path` | `system_runs/system/ref_case/horn_full/lecleach_rollback_1in_v6_9e02db06ecc3/mesh.msh` | same | `runs/20261027T064411Z-screen-019599/designs/fd63b53adeaf/mesh.msh` |
| `source_group` / `full_domain_group` | `SD1D1001` / `SD1D1001` | same | same |
| `full_domain_mesh_path` | = `horn_mesh_path` | = `horn_mesh_path` | = `horn_mesh_path` |
| `kind` | `system.stage_plan_v1` | same | same |
| `case_dir` | `system_runs/system/hf_assemblies_2026-11-30/assembly_1_lecleach_12pr300_area_equiv_p2b_dz013` | `…/assembly_2_lecleach_10pr320_p3_dz040` | `…/assembly_3_native_lecleach_1200_1in_v4_fd63b53adeaf_p2b_dz013` |

`case_dir` in all three packets **does not exist** (`Test-Path system_runs/system/hf_assemblies_2026-11-30`
→ `False`); it is a planned path, so it cannot be a join key.

Horn identity is *consistent but two-tokened*: the packet's `horn_design_hash` `f04827bc5973` is
`provenance.json`→`design_hash_full`, while the directory name token `9e02db06ecc3` is
`design_hash_original`. Both are recorded in the horn's own provenance, so the packet is not wrong,
but a consumer matching packet→directory must read `full_mesh_qa.json`, not guess a prefix.

### 1.2 Driver (the packet's *screen* record, not the solved model — see §2.4)

| field | packet 1 | packet 2 | packet 3 |
|---|---|---|---|
| `driver.driver_yaml` | `examples/systems/driver_ts/faitalpro_12pr300.yaml` | `…/faitalpro_10pr320.yaml` | `…/faitalpro_12pr300.yaml` |
| `driver.model_fidelity` | `T_S_SCREEN_AREA_EQUIVALENT_PROXY` | `T_S_SCREEN` | `T_S_SCREEN_AREA_EQUIVALENT_PROXY` |
| `driver.area_equivalent` | `true` | `false` | `true` |
| `driver.sd_cm2` | `533.0` | `347.0` | `533.0` |
| `driver.moving_diameter_m` | `0.26050655986823856` | `0.21019374919894776` | `0.26050655986823856` |
| `driver.frame_od_mm` / `frame.cutout_mm` / `frame.depth_mm` | `315.2` / `283` / `140.6` | `261.0` / `230` / `110` | `315.2` / `283` / `140.6` |
| `driver.throat_driver` | `UNMODELLED_1_INCH_EXIT_PRESCRIBED_NORMAL_VELOCITY` | same | same |
| `driver.lf_screen.port_neck_mm` / `port_total_length_mm` | `204.0` / `220.0` | `204.0` / `220.0` | `204.0` / `220.0` |
| `driver.lf_screen.effective_port_length_m` | `0.25499999999791834` | `0.25499999999791834` | `0.25499999999791834` |
| `driver.lf_screen.tuning_hz` | `19.637120957213813` | `19.637120957213813` | `19.637120957213813` |
| `driver.lf_screen.f3_hz` | `59.68348599059` | `56.910245176125` | `59.68348599059` |
| `driver.lf_screen.port_velocity_ratio` | `0.9572517266818236` | `0.7670627437761177` | `0.9572517266818236` |
| `driver.screen` | *absent* | *absent* | present: `accepted:false`, 2 rules each "only 1 stored frequency sample(s) … (need >= 3)", `xo_hz 827.75` |

`lf_screen.f3_hz` alignment model and the drive level behind `port_velocity_ratio` are
**not recorded** in the packet.

### 1.3 Cabinet, port, overrides

| field | packet 1 | packet 2 | packet 3 | check |
|---|---|---|---|---|
| `cabinet.external_width_mm/height_mm/depth_mm` | `420.0 / 620.0 / 420.0` | same | same | internal box = `0.384×0.584×0.384` = `0.086114304 m³` = **86.114304 L** |
| `cabinet.wall_mm` | `18.0` | same | same | — |
| `cabinet.net_volume_l` | `85.689` | `85.689` | `85.689` | see 1.5 |
| `cabinet.port_area_m2` | `0.002827433388` | same | same | = π·(0.030)² → throat **Ø60.000000 mm** exactly |
| `cabinet.port_length_mm` | `220.0` | same | same | BL "Total length (incl. lips)" (`parameters.py:21`) |
| `cabinet_overrides` keys present | 19 | 19 | 19 | `cap_diameter_m .05`, `cone_depth_m .04`, `depth_m .42`, `detail_size_m .0063`, `driver_diameter_m`, `driver_y_m`, `height_m .62`, `mesh_size_m .021`, `port_area_m2`, `port_length_m .22`, `port_nfr .12`, `port_roundover_m .008`, `port_wall_m .003`, `port_y_m −.13`, `surround_width_m .012`, `wall_m .018`, `width_m .42` |
| `bl_validation.mesh_level` | `{mesh_size_m: 0.021, detail_size_m: 0.0063, label: "L1 production placement level (2026-11-22 README 5.6)"}` | same | same | **no solved case is L1** (§2.2) |
| `bl_validation.case_state` / `bl_project_validated` | `PLANNED_NOT_STAGED` / `false` | same | same | matches reality: no packet was ever staged |

### 1.4 Pose

| field | packet 1 | packet 2 | packet 3 |
|---|---|---|---|
| `pose_geometry_id` (== `pose.geometry_id`) | `e103801d9faca608` | `9df8f3839c94f4f1` | `9f2d0a91a73af868` |
| `pose.translation_mm` | `[0.0, 328.674157, 13.0]` | `[0.0, 328.674157, 40.0]` | `[0.0, 329.196627, 13.0]` |
| `pose.dx_mm/dy_mm/dz_mm` | `0.0 / 328.674157 / 13.0` | `0.0 / 328.674157 / 40.0` | `0.0 / 329.196627 / 13.0` |
| `pose.layout` | `seated_overhang` | `seated_overhang` | `seated_overhang` |
| `pose.support` | `unmodeled_cantilever` | `unmodeled_cantilever` | `unmodeled_cantilever` |
| `pose.legal` | `true` | `true` | `true` |
| `pose.clearance_mm` | **`3.0`** | **`3.0`** | **`3.0`** |
| actual achieved clearance (`bl_validation.min_clearance_mm`) | `10.440306440626852` | `37.12142236733655` | `10.741376473711139` |
| `pose.clearance.min_distance_m` (same quantity, second location) | `0.010440306440626853` | `0.03712142236733655` | `0.010741376473711138` |
| `pose.horn_world_bbox_mm` z-max | `152.87388726248884` | `152.87388726248884` | `183.32363203071503` |
| `pose.transform_m` translation row | `[0,0,1,0.013]` (y row `0.328674157`) | `[0,0,1,0.04]` | `[0,0,1,0.013]` |

**Trap recorded:** `pose.clearance_mm = 3.0` is the *required* gap (`min_gap_m 0.003`), not the
achieved one; the achieved values are `min_clearance_mm` / `clearance.min_distance_m`. A consumer
that reads the shorter field reports "3.000 mm clearance" for a 10.44 mm assembly.

### 1.5 Arithmetic verification rows

| declaration | independent recompute | verdict |
|---|---|---|
| `cabinet.net_volume_l = 85.689` (packets 1/2/3) | BL OCC air volume of the D2 generation (`hf_d2_cabinet_2026-11-22/20261123T012306Z-vented-29388-4c3be5b0`): `0.0856891759716514 m³` = 85.689176 L; the R1 12PR300-proxy rebuild: `0.0856891883609126 m³` = 85.689188 L | **verified** (Δ ≤ 1.2e-8 m³); naive internal box 86.114304 L ⇒ 0.425116 L of solid volume is subtracted and **not itemized** in the packet |
| packet 2/3 declare 85.689 for the **10PR320** build | the actual 10PR320 builds measure `0.08560344210995516 m³` = **85.603442 L** (`64112`, `6db07e17`) | **−0.085558 L (−0.10 %)**; the packet already flags this as "expected but unmeasured", and the value is inherited from the 12PR300 build |
| `port_area_m2 = 0.002827433388` | `π·r²` ⇒ `r = 30.000000 mm`, `d = 60.000 mm`; BL `port_profile` flares the mouth to `2·mouth = 0.087486041 m` (area `0.006011286 m²`, **2.1261×** the declared area) | **semantics verified**: `port_area_m2` is the *throat* area (`parameters.py:22` "Throat cross-sectional area"), not the mouth. The realized interface area is recorded separately as `stage_report.port_mouth_diameter_m = 0.0874860406606417` and `represented_area_m2 = 0.0059702136` |
| `effective_port_length_m = 0.25499999999791834` | `0.220 + 0.8·mouth_radius = 0.220 + 0.034994 = 0.254994 m` | **verified to 6e-6 m** — the recorded "effective" length is total length + one 0.8·r_mouth end correction |
| `tuning_hz = 19.637120957213813` | Helmholtz from the packet's own `(A=0.002827433388, V=0.085689188361, Leff=0.255)`: `c/2π·√(A/(V·Leff)) = 19.637099 Hz` | **verified (Δ 2.2e-5 Hz)**. Consequently Fb ≈ 19.6 Hz: an EBS-like tuning, far below the 700–1400 Hz study band, so the port is *acoustically inert as a lumped element* there — but not as a duct (§4.4, §7) |
| port/box lumped `port_velocity_ratio` | — | **not checkable**: drive level not recorded |
| `f3_hz` 59.683 / 56.910 | — | **not recorded**: which alignment model produced it is not in the packet |
| packet 1's stated clearance `10.440306 mm` | `bl_validation.clearance.min_distance_m = 0.010440306440626853`, `triangles_tested 886`, `distance_exact true` | verified internally consistent |
| packet 2's stated clearance `37.121422 mm` | `0.03712142236733655`, `triangles_tested 418` | verified |
| packet 3's stated clearance `10.741376 mm` | `0.010741376473711138`, `triangles_tested 973` | verified |

---

## 2. Candidate → case joins

### 2.1 The join key that works, and the key that must not be used

No solved case contains any packet identifier. `Select-String` over
`system_runs/system/hf_assemblies_2026-12-01/*/*.json` and `*/run/*.json` for
`6be1211367f6679f`, `906cd1e75b26772e`, `104c2948d3f0b2b5`, `6a903e62e48f0a1e`, `329b8fe30054d6bf`
returns **0 files**. The census record for a solved case is
`fidelity: UNDECLARED`, `motor: UNDECLARED`, `transducer_shape: UNDECLARED`, `driver_name: null`,
`horn_mesh_sha256: null`, `request_sha256: null`, `authorized_by: null`
(`docs/evidence/horn_woofer_system_2026-11-30/census_2026-12-01.json`, case record
`hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434`).

The join is therefore **values-only**, on this tuple of exact fields (each side's real path given):

```
join = (horn mesh sha256, source group, driver_diameter_m, driver_y_m,
        pose.translation_mm, pose.geometry_id,
        cabinet W/H/D/wall, port area/length/y/nfr/roundover/wall,
        cone_depth, surround_width, cap_diameter)
```

`pose.geometry_id` **is** a valid join key (it is a function of the pose payload, not of the mesh);
`assembly_geometry_id` is **not** (gmsh rebuild non-determinism: `64112` = `cb09ce10e3c2a0f7`,
`6db07e17` = `c1df02aacc939c7b`, `dedea434` = `01ca9719c97d4bfd`, all with identical recorded
inputs except the build).

### 2.2 Join table (exact values, both sides)

| field | packet 1 | case `dedea434` | packet 2 | case `64112` | case `6db07e17` | match |
|---|---|---|---|---|---|---|
| horn mesh sha256 | `9b4057c2…9815d` | `9b4057c27ba72779dc07bbf4a50f910ea9223fb982f0071cb0fb3139cf49815d` | `9b4057c2…` | `9b4057c2…9815d` | `9b4057c2…9815d` | **exact** |
| source group | `SD1D1001` | `stage_report.horn.moving_group = SD1D1001` | same | same | same | exact |
| driver_diameter_m | `0.26050655986823856` | `0.260506559868` | `0.21019374919894776` | `0.210193749199` | `0.210193749199` | exact (12 dp in prep payload) |
| driver_y_m | `0.098` | `0.098` | `0.179` | `0.179` | `0.179` | exact |
| pose translation_mm | `[0.0, 328.674157, 13.0]` | `[0.0, 328.674157, 13.0]` | `[0.0, 328.674157, 40.0]` | `[0.0, 328.674157, 40.0]` | `[0.0, 328.674157, 40.0]` | exact |
| pose geometry_id | `e103801d9faca608` | `e103801d9faca608` (`adapter_spec.pose.geometry_id`) | `9df8f3839c94f4f1` | `9df8f3839c94f4f1` | `9df8f3839c94f4f1` | **exact** |
| cabinet W/H/D/wall | `420/620/420/18` | same | same | same | same | exact |
| port area/len/y | `0.002827433388 / 0.22 / −0.13` | same (`source.json`) | same | same | same | exact |
| port nfr/roundover/wall | `0.12 / 0.008 / 0.003` | same | same | same | same | exact |
| cone/surround/cap | `0.04 / 0.012 / 0.05` | same | same | same | same | exact |
| **mesh_size_m / detail_size_m** | **`0.021 / 0.0063` (L1)** | **`0.03 / 0.009` (L0)** | **`0.021 / 0.0063`** | **`0.03 / 0.009`** | **`0.03 / 0.009`** | **MISMATCH** |
| net volume L | `85.689` | `0.085689188361 m³` | `85.689` | `0.08560344211 m³` | `0.08560344211 m³` | match (p2: −0.086 L) |
| assembly_geometry_id | — | `01ca9719c97d4bfd` | — | `cb09ce10e3c2a0f7` | `c1df02aacc939c7b` | not a key |
| candidate_id in artifact | `6be121…` | **absent** | `906cd1…` | **absent** | **absent** | **no join field** |

### 2.3 Verdict per candidate

| case | joins to | on what | assumption baked into the join |
|---|---|---|---|
| `20261201T054239Z-assembly-64500-dedea434` | **packet 1's intent** | all §2.2 rows except mesh class | equal *intent*, different mesh build: L0 not L1, and the 12PR300-proxy "cone" is BL's demo cone/surround/cap geometry with only the moving diameter changed |
| `20261201T054733Z-assembly-64112-3be60c7e` | **packet 2's intent** | same rows | same, **plus** the packet's 85.689 L is 0.086 L above the delivered 85.603 L |
| `20261201T061344Z-assembly-56560-6db07e17` | **case `64112`, not a packet** | identical inputs to `64112` | rebuild: 8496 tets / 40589 vs 8503 / 40638, exterior sha `194dc7b0…` vs `0716513c…`; same air volume to 1e-17 m³ |
| packet 3 (`104c2948…`) | **nothing** | — | never staged; its horn `fd63b53adeaf` / sha `2eb2feb2…` appears in **no** solved case (checked all 12) |
| `98b4310e`, `7dee2536`, `0f425b7b`, `77467bec`, `4bbd22ee` | **no packet** | — | different cabinet `320×500×360` (42.169 L), 200 mm demo driver at y = 0.1 m, poses `(0,369.673,0)` / `(0,268.674,40)` / `(0,268.674,13)` / `(0,268.674,13)`(d = 0.2605) |
| `45740/60396/49572/14652` (C4 mesh ladder) | **no packet** | — | 200 mm driver, 42.169 L box, pose `(0,268.674,13)`, four mesh levels |

### 2.4 The `model_fidelity` label does not describe the solved system

`case.blab.json` → `physical_system.components["vented/driver"].parameters` is **byte-identical** in
all three R1 cases:

```json
{"bl_n_per_a": 8.0, "cms_m_per_n": 0.0004, "le_h": 0.0005, "mmd_kg": 0.035,
 "motion_axis": [0,0,1], "motion_profile": "rigid_translation", "re_ohm": 5.8,
 "rms_n_s_per_m": 1.5}
```

That is Boundary Lab's hard-coded demo motor (`parameters.py` `DRIVER_DEFAULTS`), not either Faital
driver. The repo **has** a sanctioned T/S→BL staging path that produces a different motor — the
`bl_motor12pr` staging carries `{"bl_n_per_a": 14.1, "cms_m_per_n": 0.00023, "le_h": 0.00042,
"mmd_kg": 0.0295, "re_ohm": 5.4, "rms_n_s_per_m": 1.4}`
(`system_runs/system/bl_motor12pr/20261119T005942Z-motor12pr-08924-642dfb2d/case.blab.json`) — and
`hornlab_search/system/boundarylab/motor_map.py` exists for exactly this. The R1/R2/R1b cases were
staged by `reference prepare` and carry the defaults; no `component_parameters` patch appears in any
of their project files.

Consequence: between `dedea434` (12PR300-proxy) and `64112` (10PR320) the *only* electro-mechanical
difference is the moving-surface **area** (`acoustic_impedance_normalization.vented/driver
.effective_area_m2`: `0.05285380354084657` vs `0.034270006777354894`, ratio 1.5424) and the vertical
position. Not Re, not BL, not Mms, not Cms, not Le, not Rms. Every `model_fidelity` string in the
packets describes the *screen* record (`lf_screen`), which is a separate offline calculation.

---

## 3. Geometric centres, axes, and what the 5-probe set actually measures

### 3.1 Centres (from the cases' own records)

| quantity | `dedea434` (12PR300 proxy) | `64112` / `6db07e17` (10PR320) | source field |
|---|---|---|---|
| horn mouth centre | `(0, 328.674157, 152.873887) mm` | same | `pose.translation_mm[1]` = 328.674157; z = 13.0 + local `horn_bbox_mm` z-max `139.8738872624888` |
| horn throat (driven) surface | `(0, 328.674157, ~10…23) mm`, area `0.0005018406 m²` ⇒ equivalent radius **12.64 mm** | same | `compiled-system.metadata.acoustic_impedance_normalization["component:horn"].effective_area_m2`; group `SD1D1001` has 102 of 5950 triangles (`full_mesh_qa.json`) |
| woofer (diaphragm) centre | `(0, 98.0, 0) mm` | `(0, 179.0, 0) mm` | BL provider model "zero-thickness rigidly translating diaphragm"; `source.driver_y_m` |
| vertical (y) separation | **230.674157 mm** | **149.674157 mm** | difference of the two |
| 3-D centre distance (mouth ↔ diaphragm) | **276.733 mm** | **213.946 mm** | `√(Δy² + z_mouth²)` |
| pair midpoint (y) | `213.337079 mm` | `253.837079 mm` | mean |
| probe `(0,0,2.0)` to mouth centre | `1876.1401 mm` | same | `√(y² + (2 − 0.152874)²)` |
| probe `(0,0,2.0)` to woofer centre | `2002.3996 mm` | `2007.9943 mm` | `√(y² + 2²)` |
| path difference ⇒ relative arrival | horn **0.3681 ms earlier** | horn **0.3844 ms earlier** | Δd/343 |

### 3.2 The reference axis is the cabinet centreline, not either acoustic axis

From the run's own observation metadata (`run/request.json`, `run/domains.json`): every probe is
`coordinate_frame: "project"`, one point, at radius exactly 2.0000 m from `(0,0,0)`
(`|(0,1,1.7320508)| = 2`), and the polar domains run −180…+180° about the same origin with the axis
along +z (`d0000_c_0000[0] = [-2.4e-16, 0, -2.0]`). Nothing in the run declares a source-relative
frame; the only "source frame" statement is the *pose* field
`detail.source_frame: "horn throat near z=0, mouth at +z, axis on x=y=0"` — which is the horn's
**local** frame before its `translation_mm` of +328.674157 mm in y.

Therefore the reference axis is the **project z-axis through the cabinet's geometric centre**
(y = 0, i.e. between the woofer at +98/+179 mm and the port at −130 mm). It is:

| relative to | `dedea434` | `64112`/`6db07e17` |
|---|---|---|
| horn axis (y = 328.674157) | `9.332°` below | `9.332°` below |
| pair midpoint (y = 213.337 / 253.837) | `6.089°` below | `7.233°` below |
| woofer axis (y = 98 / 179) | `2.805°` below | `5.114°` below |

So the "2 m observation origin" is **neither the horn axis nor the midpoint**; it is the cabinet
centreline, and the declared `distance 2.0 m / origin (0,0,0)` is measured to that origin, not to
either acoustic centre (1.876 m to the mouth, 2.002–2.008 m to the diaphragm).

### 3.3 What the 5 probes therefore measure

The five probes are `on_axis_2m (0,0,2)`, `up30_2m (0,1,1.7320508)`, `down30_2m (0,−1,1.7320508)`,
`horz_right_2m (1,0,1.7320508)`, `horz_left_2m (−1,0,1.7320508)` — i.e. 0° and ±30° in two planes
about the **cabinet-centreline axis**. Re-expressed about the axes that matter:

| axis | v+30 is at | v−30 is at | asymmetry |
|---|---|---|---|
| horn axis | `+20.67°` | `−39.33°` | **18.66°** |
| pair midpoint (`dedea434`) | `+23.91°` | `−36.09°` | 12.18° |
| pair midpoint (`64112`/`6db07e17`) | `+22.77°` | `−37.23°` | 14.47° |
| woofer axis (`dedea434`) | `+27.19°` | `−32.81°` | 5.61° |
| woofer axis (`64112`/`6db07e17`) | `+24.89°` | `−35.11°` | 10.23° |

The two vertical probes are **not symmetric about any of the three candidate axes**, and the two
acoustic centres are **not the same acoustic centre**: they are 230.7 mm (case 1) / 149.7 mm (case 2)
apart vertically and 152.9 mm apart in depth. The consequences are concrete:

1. Any statement of the form "the vertical null is at ±30°" is a statement about a *pair* of
   directions 18.7° apart in horn-relative terms; a detected asymmetry between `v+30` and `v−30`
   cannot be split into "directivity" and "axis offset" from these two numbers.
2. There is no `0°` sample on either source axis, so the on-axis reference itself sits in the
   horn's −9.33° and the woofer's −2.8°…−5.1° direction. All five `curves_db_rel` are normalised to
   a point 6.1–7.2° below the driver-pair midpoint.
3. The geometric relative delay at the reference point is **−0.368 / −0.384 ms** (horn earlier;
   `contracts.py:465`: "`relative_delay_ms` delays the HORN (positive = horn later)"). That is 106°
   at 800 Hz and 132° at 1000 Hz — larger than one 0.5 ms step of the study's scanned delay grid
   `{−0.5, 0, +0.5}`. The only interior scanned delay (0.0) is 0.368 ms away from the geometric
   alignment, which is exactly why `7dee2536` reports `delay_edge.pinned = true` with
   `min_ripple_delay_ms = −0.5`.
4. The probes at radius 2 m in the four oblique directions are all 2.0 m from `(0,0,0)`, but 1.876 m
   (horn) / 2.002 m (woofer) from the sources, so a "2 m" comparison between channels carries a
   0.7 dB inverse-square difference and the ~0.37 ms path difference already noted.

---

## 4. Independent circular-piston sanity check

Model: `D(θ) = |2 J₁(ka sinθ)/(ka sinθ)|`, `a = √(Sd/π)`, `c = 343 m/s`, evaluated with the existing
`hornlab_search/system/piston.py` (its docstring matches the textbook expression; verified here by
direct evaluation at θ = 0 → exactly 1.0). The module is already exercised by
`tests/system/test_compatibility.py` and `tests/system/test_horn_import.py` (the latter asserts the
"12-inch piston has no −6 dB crossing at 700 Hz" case that reappears in the table below).

`30°` reaches −6 dB at `f = 3.2319 c/(2πa)` ⇒ **1354.5 Hz** for the 12PR300-proxy radius and
**1678.7 Hz** for the 10PR320 radius.

### 4.1 Piston predictions

| f Hz | ka (a=130.253 mm) | D(30°) | D(60°) | −6 dB half-angle | ka (a=105.097 mm) | D(30°) | −6 dB half-angle |
|---|---|---|---|---|---|---|---|
| 700 | 1.67 | −0.77 | −2.38 | *(never, 90° = −3.23)* | 1.35 | −0.50 | *(never, 90° = −2.05)* |
| 800 | 1.91 | −1.01 | −3.16 | *(never, 90° = −4.31)* | 1.54 | −0.65 | *(never)* |
| 1000 | 2.39 | −1.59 | −5.14 | 68.0° | 1.93 | −1.03 | *(never)* |
| 1100 | 2.62 | −1.94 | −6.34 | 57.4° | 2.11 | −1.24 | *(never)* |
| 1250 | 2.98 | −2.54 | −8.68 | 47.9° | 2.41 | −1.62 | 66.8° |
| 1400 | 3.34 | −3.23 | −11.66 | 41.5° | 2.70 | −2.05 | 55.1° |
| 1600 | 3.82 | −4.31 | −17.59 | 35.4° | 3.08 | −2.72 | 45.9° |
| 2081.4 | 4.97 | −7.88 | −21.93 | 26.4° | 4.01 | −4.80 | 33.5° |
| 2281.1 | 5.44 | −9.91 | −18.44 | 24.0° | 4.39 | −5.90 | 30.2° |

Knee: the piston is effectively omni (≤1.6 dB at 30°) below ~1 kHz for the 12PR300-proxy radius and
below ~1.4 kHz for the 10PR320 radius.

### 4.2 Measured, woofer channel only (raw `vented/voltage` fields, dB re its own on-axis)

`dedea434` (a = 130.253 mm):

| f Hz | v+30 | v−30 | h+30 | h−30 | piston D(30°) | Δ(vs piston, h) |
|---|---|---|---|---|---|---|
| 700 | +3.10 | −1.13 | −2.56 | −2.56 | −0.77 | −1.79 |
| 1000 | −0.58 | +2.06 | −0.97 | −0.97 | −1.59 | **+0.62** |
| 1050 | −2.36 | −2.02 | −1.35 | −1.35 | −1.76 | **+0.41** |
| 1100 | −2.03 | −1.88 | −1.55 | −1.55 | −1.94 | **+0.39** |
| 1150 | −1.79 | −2.27 | −1.58 | −1.57 | −2.13 | **+0.55** |
| 1250 | −2.37 | −4.13 | −1.22 | −1.22 | −2.54 | +1.32 |
| 1400 | **−10.35** | **−7.62** | **+1.31** | +1.31 | −3.23 | **+4.54** |

`64112` / `6db07e17` (a = 105.097 mm), agreeing to ≤0.04 dB between the two builds:

| f Hz | v+30 | v−30 | h+30 | h−30 | piston D(30°) | Δ(vs piston, h) |
|---|---|---|---|---|---|---|
| 700 | +2.88 | −2.92 | −2.61 | −2.61 | −0.50 | −2.11 |
| 1000 | −0.49 | +0.84 | −0.73 | −0.74 | −1.03 | +0.30 |
| 1400 | **−9.86** | **+0.71** | **+3.61** | +3.61 | −2.05 | **+5.66** |

### 4.3 Measured, summed DSP response (`curves_db_rel[label] − curves_db_rel[on_axis]`, v2 reports, common point `xo1000|LR4|pos|g−19.00|d+0.000`)

| case | f Hz | h+30 | h−30 | v+30 | v−30 |
|---|---|---|---|---|---|
| `98b4310e` | 832.6 | +0.46 | +0.46 | +2.11 | +5.24 |
| | 1000 | +0.74 | +0.74 | +1.39 | +4.35 |
| | 1201.1 | +0.48 | +0.48 | +2.52 | +0.50 |
| | 1581.1 | −2.38 | −2.38 | +0.85 | −5.70 |
| | 1899.1 | −4.07 | −4.07 | −0.57 | −7.63 |
| | 2281.1 | −4.15 | −4.15 | −0.48 | −7.03 |
| `7dee2536` | 1000 | +11.14 | +11.13 | +17.38 | +21.10 |
| | 2281.1 | −5.37 | −5.37 | −2.07 | −8.58 |
| `dedea434` | 700 | −2.75 | −2.75 | +3.62 | −0.93 |
| | 1000 | +0.85 | +0.85 | +5.04 | +8.30 |
| | 1100 | +1.67 | +1.67 | +4.17 | +6.79 |
| | 1400 | +1.27 | +1.28 | −2.37 | −3.78 |

### 4.4 Where the model is plausible, and where it is not

| claim | evidence | verdict |
|---|---|---|
| Horizontal 30° attenuation of the **woofer channel** at 1000–1150 Hz | measured −0.97…−1.58 vs piston −1.59…−2.13 (Δ ≤ 0.62 dB, right sign, right order) | **plausible** — the piston is a usable low-frequency benchmark here |
| The 30° attenuation **increases** with frequency across 700→1400 Hz on the woofer channel | piston: −0.77 → −3.23 (−2.46 dB); measured h±30: −2.56 → **+1.31** (**+3.87 dB**) | **falsified in sign**: the installed woofer gets *less* attenuated at 1400 Hz than at 700 Hz at 30° |
| A `−6 dB at 30°` knee near 1.35 kHz (12PR300) / 1.68 kHz (10PR320) | summed response never reaches −6 dB at ±30° anywhere in 526.6–2281.1 Hz (worst `7dee2536` −5.37 dB at 2281 Hz); `dedea434` is **+1.3…+2.3 dB above on-axis** at ±30° h from 1050 Hz up | **not supported** |
| Left/right symmetry | `h+30 − h−30` ≤ 0.01 dB at every frequency in every case | **exact** — a genuine implementation check the model passes |
| Up/down symmetry (piston is symmetric in ±θ) | measured v+30 vs v−30 differ by 4.2 dB (700), 2.6 dB (1000), 1.8 dB (1250), 2.7 dB (1400) for `dedea434`; **10.6 dB** at 1400 for `64112` | **not a single-piston pattern**; the asymmetry is a property of the assembled system |
| `dedea434` at 1400 Hz, vertical | woofer v+30 = −10.35 dB, v−30 = −7.62 dB, while h±30 = +1.31 dB | vertical-only structure ⇒ interference, not cone directivity |

**Limits, stated explicitly.** The piston is a low-frequency (ka ≲ 3) approximation of a rigid
uniformly moving disc in an *infinite baffle*: no cone breakup, no surround, no dust cap, no finite
baffle/cabinet edge, no port, no horn, no interference. `Sd` equivalence is a *low-frequency in-phase
area* equivalence, not cone geometry — the repo's own `piston.py` docstring says the same. It can
never be evidence about a two-source sum.

**A measured-data limit found in the study output itself.** `dedea434`'s on-axis band reference
contains a −13.55 dB point at 1000 Hz relative to its own band maximum, so `D(θ,1000 Hz)` for that
case is normalised to a locally notched reference and reads **+0.85 dB (h) and +5.04 dB (v)** — an
"off-axis gain" that is an artefact of the reference. The study's `on_axis_null` guard only fires at
`threshold_db = 60.0` (`metrics.directivity.on_axis_null.detected = false`), so a 7.7 dB on-axis notch
does not trip it. Any comparison of D(θ) to a monotone piston trend must exclude on-axis-notched
frequencies, and 7.7 dB is enough to invert the sign of a 30° comparison.

---

## 5. Confound audit — `dedea434` (12PR300 proxy) vs `64112` (10PR320)

Every recorded variable, both sides, exact values:

| # | variable | `dedea434` | `64112` | differs? |
|---|---|---|---|---|
| 1 | declared driver | 12PR300, `area_equivalent: true`, `T_S_SCREEN_AREA_EQUIVALENT_PROXY` (packet) | 10PR320, `area_equivalent: false`, `T_S_SCREEN` (packet) | yes (declaration) |
| 2 | **solved motor/LEM** | `bl 8.0, cms 4.0e-4, le 5.0e-4, mmd 0.035, re 5.8, rms 1.5` | **identical** | **no** |
| 3 | moving diameter | `0.26050655986823856 m` (effective projected area `0.05285380354 m²`) | `0.21019374919894776 m` (`0.03427000677 m²`) | yes (1.5424× area) |
| 4 | driver_y | `0.098 m` | `0.179 m` | yes (+81 mm) |
| 5 | horn translation | `[0, 328.674157, 13.0] mm` | `[0, 328.674157, 40.0] mm` | yes (+27 mm depth) |
| 6 | pose geometry_id | `e103801d9faca608` | `9df8f3839c94f4f1` | yes |
| 7 | cabinet | `420×620×420, wall 18 mm`, overrides identical | identical | no |
| 8 | net air volume | `0.085689188361 m³` = 85.689188 L | `0.085603442110 m³` = 85.603442 L | yes (−0.0857 L, 0.10 %) — an **effect** of #3 |
| 9 | port | area `0.002827433388`, len `0.22`, y `−0.13`, nfr `0.12`, roundover `0.008`, wall `0.003` | identical | no |
| 10 | port mouth diameter (realized) | `0.0874860406606417 m` | `0.0874860406606417 m` | no |
| 11 | mesh level | L0 `0.03 / 0.009` | L0 `0.03 / 0.009` | no (class) |
| 12 | mesh build | 39815 tets, 4616 ext tris, interior sha `e51d1fae…`, ext sha `f6de8881…` | 40638 tets, 4718 ext tris, interior sha `689414df…`, ext sha `0716513c…` | yes (build) |
| 13 | horn mesh | sha `9b4057c2…9815d`, group `SD1D1001` | identical | no |
| 14 | frequencies | 7: `700, 1000, 1050, 1100, 1150, 1250, 1400` | 3: `700, 1000, 1400` | yes |
| 15 | probes / frame | 5 probes, 2 m, origin `(0,0,0)`, project frame | identical | no |
| 16 | backend/precision | `beat_cpu`, float32, `phasor exp(+iωt)` | identical | no |
| 17 | assembly_geometry_id | `01ca9719c97d4bfd` | `cb09ce10e3c2a0f7` | yes (meaningless across builds) |
| 18 | calibration_id (study) | `daab89fe92c07df5` | `a8e17edcf42928af` | yes (asset-dependent) |

**Seven** substantive variables differ (#1/#2 as one driver-model pair, #3, #4, #5, #8, #12, #14).
Since #2 shows the motor is identical, the acoustically meaningful differences are **diaphragm area**,
**vertical placement**, **depth offset**, **mesh build**, and **grid coverage**.

Not supported by these two cases:

- "the 12PR300 is better/worse than the 10PR320" (no motor, no cone geometry, different placement)
- "driver X has more/less vertical cancellation" (different `driver_y`, different horn depth, and the
  vertical probes are 18.7° asymmetric horn-relative / 12.2°–14.5° about the midpoint — §3.3)
- "driver X is smoother / has a dip at 1000 Hz" — the 1000 Hz dip belongs to `dedea434` alone and the
  only identical-in-everything-else control is `64112` at a *different* diameter and position; the
  port decomposition (§5.1) and mesh control (§6) narrow it but do not attribute it to a driver
- "one model needs less gain" — the 1 dB difference (−16 vs −15 dB) is within a 31-point gain grid on
  a 3- vs 7-frequency band and neither row is admissible
- any absolute SPL or sensitivity statement (both are `APPROXIMATION` records with BL defaults)

Supported:

- "this installed assembly, at this pose, cabinet, port and mesh, produces this on-axis and ±30°
  field at 700–1400 Hz" — with the mesh caveat of §6 at 1400 Hz
- "raising the diaphragm by 81 mm and increasing its diameter by 1.24× changes the crossover-band
  on-axis response by up to 7.7 dB at 1000 Hz and the vertical ±30° asymmetry at 1400 Hz by ~10 dB"
  (a whole-assembly statement, not a driver statement)

### 5.1 A new decomposition from the saved fields (both cases, both builds)

`run/frequencies/*.json` records `acoustic:interface-radiated-pressure` as three radiation sources at
the on-axis 2 m point (`radiation_source_ids: ["vented/port_interface", "radiation:other-exterior",
"radiation:total"]`, `decomposition: "fixed_operating_flux_full_exterior_replay"`). Reading the saved
arrays (`q0003`, excitation `vented/voltage`), dB re total, on axis:

| f Hz | `dedea434` port / other / total | `64112` port / other / total | `6db07e17` port / other / total |
|---|---|---|---|
| 700 | −26.49 / −5.24 / −5.97 | −21.42 / −7.84 / −7.91 | −21.38 / −7.84 / −7.90 |
| 1000 | −30.67 / −12.61 / −13.70 | −44.81 / −7.74 / −7.63 | −44.92 / −7.74 / −7.63 |
| 1050 | −33.39 / −5.17 / −4.84 | — | −32.48 / −7.93 / −7.44 |
| 1100 | −42.58 / −4.56 / −4.46 | — | −50.05 / −6.87 / −6.93 |
| 1150 | −38.60 / −5.83 / −5.68 | — | −39.66 / −7.52 / −7.31 |
| 1250 | −29.11 / −8.09 / −7.37 | — | −28.05 / −9.45 / −10.36 |
| 1400 | **−2.34** / −2.96 / **+3.38** | **−12.47 / −12.46** / −6.51 | **−12.43 / −12.47** / −6.50 |

Read-only observations (arithmetic from the saved arrays, no new physics):

- At 700–1250 Hz the port mouth is 17–38 dB below the total in `dedea434` — negligible, consistent
  with Fb = 19.6 Hz being far below the band.
- At **1400 Hz the port mouth is at the same level as the rest of the cabinet** (−2.34 vs −2.96 dB in
  `dedea434`; −12.47 vs −12.46 dB in both 10PR320 builds) and the two add coherently to the measured
  peak. The port contribution rises 26.8 dB between 1250 and 1400 Hz in `dedea434`.
- A 220 mm duct is an open-open pipe: `c/(2·0.220) = 779.5 Hz` and `1559.1 Hz`; with the recorded
  `Leff = 0.255`: `672.5 Hz` and `1345.1 Hz`. The 1400 Hz port peak is within 4 % of the `Leff` second
  mode. **This is a hypothesis, not a measurement**: it is arithmetic about the declared geometry
  plus a recorded field decomposition, and nothing here establishes the mode.
- The 1000 Hz dip in `dedea434` is **not** the port (−30.67 dB there); it is in
  `other-exterior` (−12.61 dB vs −5.17 dB at 1050). Its mechanism is unresolved by this audit.

---

## 6. Mesh evidence (`system_runs/system/hf_c4_mesh_2026-11-22/` + its recorded analysis)

### 6.1 What the four cases actually are

| level | case | `mesh_size_m`/`detail_size_m` | interior tets | ext tris | exterior sha | wall s / s per freq | freqs |
|---|---|---|---|---|---|---|---|
| L0 | `20261123T011651Z-assembly-45740-4b3fbc6a` | `0.03 / 0.009` | 23150 | 3248 | `7bfbb95e…` | 183.7 / **18.4** | 10 (700–1600) |
| L1 | `20261123T012027Z-assembly-60396-c33304e6` | `0.021 / 0.0063` | 51397 | 6440 | `475e0695…` | 331.0 / **33.1** | 10 |
| L2 | `20261123T012101Z-assembly-49572-fbe5af54` | `0.015 / 0.0045` | 110106 | 11962 | `e9c5f29d…` | 750.0 / **75.0** | 10 |
| L3 | `20261123T020636Z-assembly-14652-2acd8a5a` | `0.010 / 0.0030` | 327766 | 25598 | `79f987f4…` | 2137.4 / **534.3** (`levels_L3.json`: "per-frequency elapsed budget failure") | 4 (1000,1100,1400,1600) |

All four: box `320×500×360` wall 18 mm, air `0.042169449931 m³`, driver **Ø200 mm** at y = 0.1 m,
port `0.22 m / 0.002827433388 m² / nfr 0.12`, horn sha `9b4057c2…` at `(0, 268.674157, 13.0)`;
frequencies `700, 800, 900, 1000, 1050, 1100, 1150, 1250, 1400, 1600`; probes 5 × 2 m; both
excitations.

**This is not the R1 assembly.** It is a 200 mm demo driver in a 42.169 L box at a different pose
(268.674 mm). The mesh ladder therefore constrains *mesh behaviour on that geometry class*, not the
86 L 260.5 mm case.

### 6.2 What the comparison shows (recorded `mesh_sensitivity.json`, on-axis, `vented/voltage`)

| f Hz | L0 | L1 | L2 | L3 | spread (L0..L3) | L0→L1 | L0→L2 | L2→L3 |
|---|---|---|---|---|---|---|---|---|
| 1000 | 83.450 | 83.413 | 83.388 | 83.365 | **0.085 dB** | −0.037 | −0.062 | −0.023 |
| 1100 | **77.600** | 87.755 | 86.966 | 86.583 | **1.172 dB** | **+10.155** | +9.366 | −0.383 |
| 1400 | 84.140 | 77.796 | 75.103 | 81.162 | **9.037 dB** | −6.344 | −9.037 | **+6.059** |
| 1600 | 77.210 | 83.808 | 91.901 | 84.270 | **14.691 dB** | +6.598 | +14.691 | −7.631 |

Recorded null positions/depths (not scores) — `nulls_ref` = the L0 reference, `nulls_level` = the
level being compared, `depth_below_band_peak_db`:

| comparison | L0 nulls (`ref`) | compared-level nulls |
|---|---|---|
| L0→L1 | 900 (−4.90), 1100 (−9.11), 1250 (−6.29) | 900 (−5.84), 1050 (−6.39), 1400 (−9.96) |
| L0→L2 | same L0 set | 900 (−9.96), 1050 (−11.41), 1400 (**−16.80**) |
| L1→L2 | 900 (−5.84), 1050 (−6.39), 1400 (−9.96) | 900 (−9.96), 1050 (−11.41), 1400 (−16.80) |

Summary statistics per observation domain (`on_axis_2m` / `vertical-polar` / `horizontal-polar`):

| comparison | `vented/voltage` rms dB | max dB | phase rms | `excitation:horn` rms dB | max dB |
|---|---|---|---|---|---|
| L0→L1 | 4.341 / 3.972 / 4.705 | 10.158 / 17.091 / 11.693 | 59.3° / 35.7° / 59.0° | 0.059 / 0.083 / 0.082 | 0.108 / 0.340 / 0.339 |
| L0→L2 | 6.238 / 5.113 / 7.842 | 14.689 / 21.989 / 23.368 | 50.8° / 33.7° / 54.9° | 0.110 / 0.153 / 0.113 | 0.248 / 0.744 / 0.371 |
| L1→L2 | 2.723 / 2.071 / 4.543 | 8.093 / 9.816 / 19.569 | 46.0° / 28.1° / 47.5° | 0.058 / 0.088 / 0.067 | 0.140 / 0.464 / 0.207 |

### 6.3 Verdict on convergence

- **The horn channel is mesh-converged on this geometry class**: rms ≤ 0.15 dB and max ≤ 0.74 dB
  across L0/L1/L2/L3 on every domain. (Its mesh is byte-identical; only the exterior BEM surface
  changes.)
- **The woofer channel is not**: rms 2.7–7.8 dB, max 8.1–23.4 dB, phase rms 28–59°, and the change is
  **non-monotone** — at 1400 Hz L0 is the highest, L2 the lowest, L3 back up by 6.06 dB; at 1600 Hz L2
  is 14.7 dB above L0 and L3 is 7.6 dB below L2.
- **Only 1000 Hz of the four probe bins is converged**, to 0.085 dB across four levels. At 1100 Hz the
  L0 value is a 9–10 dB outlier that refinement removes; at 1400 and 1600 Hz nothing has settled.
- The earlier "nulls move up to ~16 dB" statement is traceable to
  `L0→L2.vented/voltage.nulls_level[1400].depth_below_band_peak_db = 16.797924792388272` (and
  independently to the +14.691 dB level change at 1600 Hz). It is a real recorded number, not a
  summary.
- **Backward error is not convergence**: the R1 cases' `dense_refinement_backward_error`
  (0.0098–0.0395 for `dedea434`, 0.0044–0.0077 for `64112`) sits inside the reference case's own
  range, which says the *linear solve* behaved; it says nothing about discretisation error, which the
  table above shows is O(10 dB) on this class.

### 6.4 What a minimal controlled test needs

1. One **geometry intent** held fixed (same driver diameter, `driver_y`, pose, cabinet, port, horn
   mesh sha, excitation set, probes, observation frame).
2. One **mesh variable** changed (`mesh_size_m`/`detail_size_m` only), same frequencies — exact
   strings, no interpolation.
3. Both excitations, because the two channels respond completely differently to refinement.
4. A **pre-declared criterion** in dB on the on-axis and the two vertical probes (the repo has no
   inherited tolerance; the C4 ladder's own `null_gate_db = −20.0`, `window_deg = 60.0` are analysis
   gates, not convergence limits).
5. At least one **repeat** of the same level to separate mesh from build-to-build noise (the two
   stagings of identical `64112`/`6db07e17` inputs agree to ≤0.036 dB and ≤0.53° at their three
   shared frequencies across all five probes and both excitations — recomputed here from the raw
   fields; the 2026-11-30 README states ≤0.010 dB / ≤0.20°, which is tighter than its own
   ≤3.6e-3 relative ≈ 0.031 dB figure), so a rebuild cannot mask an O(1 dB) effect.
6. The existing C4 ladder **cannot** serve as that test for the R1 assembly: different box, driver,
   pose and grid.

---

## 7. One bounded next experiment (proposed, not run)

**Question it resolves** (the highest-value open item this audit finds): *is the 1400 Hz
crossover-band feature a converged property of the 86 L / 260.5 mm assembly (in which case it is a
port-cabinet feature that any crossover study must include), or an L0 discretisation artefact (in
which case the `dedea434` study's `xo800` optimum, its band and its ripple numbers are built on a
grid point that has not converged)?* Today's evidence points both ways: the port decomposition puts
the port at the same level as the cabinet at 1400 Hz, and the mesh ladder shows 9.0–14.7 dB of
level spread at 1400/1600 Hz on a different-but-adjacent geometry class.

**Request (exact):**

| item | value |
|---|---|
| intent | `dedea434` reproduced exactly: 12PR300 area-equivalent proxy, `driver_diameter_m 0.26050655986823856`, `driver_y_m 0.098`, pose `[0, 328.674157, 13.0]`, cabinet `420/620/420` wall `18`, port `0.22 / 0.002827433388 / −0.13 / nfr 0.12`, horn sha `9b4057c2…9815d`, group `SD1D1001`, BL **default motor** (so the comparison isolates the mesh) |
| mesh | **L1** (`mesh_size_m 0.021`, `detail_size_m 0.0063`) — the packet's own declared level, one step from the existing L0 |
| frequencies | `1250.0, 1300.0, 1400.0, 1500.0, 1600.0` Hz — brackets the feature with one point either side and keeps 1250 as the shared anchor to the existing L0 run |
| probes | the existing five (`on_axis_2m`, `up30_2m`, `down30_2m`, `horz_right_2m`, `horz_left_2m`), same project frame, 2 m |
| excitations | `vented/voltage` **and** `excitation:horn` (both are already in every case) |
| backend | `beat_cpu`, float32, symmetry off, per-excitation only, no ranking, no DSP study |
| cost | **≈ 5 × 84 s + 40 s staging ≈ 8 min** at L1 on the 86 L box. Basis, all recorded: L0 on this exact 86 L / 260.5 mm intent is **35.7–37.7 s/f** (`64112` 107 s/3; `dedea434` 264 s/7; `6db07e17` 252.8 s/7); on the 42 L ladder L0 = 18.4, L1 = 33.1, L2 = 75.0 s/f with tets 23.2k → 51.4k → 110.1k, i.e. ≈ linear in tets in that range; the 86 L L0 mesh has 39 815 tets, an L1 build is ≈2.22× (the ladder's own L0→L1 ratio) ⇒ ≈88.4k tets, and `37.7 × 88.4/39.8 = 83.7 s/f` using the 86 L case's own s-per-k-tet. `levels_L3.json` records 534 s/f at 327 766 tets, so **do not** fund L2/L3 on the 86 L box without a new budget. |
| pre-declared reading (fill before running) | converged if `|Δ| ≤ 1.0 dB` on the woofer on-axis and the port-share classification (`port` within 6 dB of `other-exterior`) is unchanged at 1250/1400; unresolved if it exceeds that. Written now, before any solve, so it cannot be fitted afterwards. |

**Why not the 1077 Hz null**: the R2 bracket already showed it is level-dependent, and the study's
band is 700–1400 Hz; it is outside the current band and is not what blocks a usable answer.
**Why not L2/L3**: 75 s/f and 534 s/f on a *different* box; the marginal information per minute is
worse than the L0/L1 bracket, and the strongest existing evidence (the 1400 Hz port share) does not
depend on it.

---

## 8. What the existing simulations support / do not support

**Support (with the stated conditions):**

1. `dedea434` and `64112` are faithful stagings of **packet 1's and packet 2's intent** — every
   recorded geometry field joins exactly, including `pose.geometry_id`
   (`e103801d9faca608` / `9df8f3839c94f4f1`) and the horn mesh sha `9b4057c2…9815d` — **except mesh
   class** (L0 `0.03/0.009`, not the packets' L1 `0.021/0.0063`) and, for packet 2, a 0.086 L
   (0.10 %) net-volume difference (declared 85.689 L, delivered 85.603 L).
2. Packet 1/3's `net_volume_l = 85.689`, `port_area_m2 = 0.002827433388` (throat, Ø60), 220 mm total
   port length, `effective_port_length 0.255` (= 220 + 0.8 r_mouth) and `tuning_hz 19.637` are all
   internally reproducible from the packet's own numbers (Δ ≤ 2.2e-5 Hz on the Helmholtz check).
3. The installed two-channel BEM/FEM fields are real, complex, per-excitation, at a declared 2 m /
   `(0,0,0)` frame, exactly left-right symmetric (|h+30 − h−30| ≤ 0.01 dB), and repeatable across a
   rebuilt mesh to **≤0.036 dB and ≤0.53°** (recomputed here at 700/1000/1400 Hz, all five probes,
   both excitations, `64112` vs `6db07e17`).
4. The piston benchmark (`2J₁(ka sinθ)/(ka sinθ)`) is within 0.62 dB of the woofer's own horizontal
   ±30° response at 1000–1150 Hz, and its ±30° attenuation increases with frequency as expected —
   so it is a usable *low-frequency single-source sanity bound* in that window.
5. The horn channel of this installed assembly is mesh-converged on the C4 geometry class (rms
   ≤0.15 dB, max ≤0.74 dB across four levels).
6. Statements of the form "this installed assembly, at this pose/cabinet/port/mesh, produces this
   field" are supported for `dedea434`, `64112`, `6db07e17`, and the four 2026-11-22 cases — each
   within its own declared grid.

**Do not support:**

1. **Any driver ranking.** The two "driver A/B" cases share BL's default motor
   (`bl 8.0 / cms 4.0e-4 / le 5.0e-4 / mmd 0.035 / re 5.8 / rms 1.5`) and differ only in moving
   area (1.5424×), vertical placement (+81 mm) and depth offset (+27 mm); the T/S never reaches the
   BEM/FEM. `model_fidelity` describes the screen record only.
2. **"The vertical null is at ±30°", or any symmetric-directivity reading of the 5-probe set.** The
   probes are 0°/±30° about the cabinet centreline, which is 9.33° below the horn axis and 6.09°/7.23°
   below the pair midpoint; the vertical pair is asymmetric by 18.7° (horn-relative). There is no
   on-axis sample on either source axis.
3. **"2 m, on axis" as a listening-axis claim.** The declared 2 m is from the project origin; the
   sources are 1.876 m (mouth) and 2.002–2.008 m (diaphragm) away, with a geometric
   −0.368 / −0.384 ms relative arrival at that point.
4. **Crossover time alignment at 0.5 ms steps.** The geometric requirement (−0.368 ms) is more than
   one step (106° at 800 Hz, 132° at 1 kHz) from the only interior scanned delay (0.0), which is why
   one reported optimum is pinned at the scanned edge `d = −0.5`.
5. **A piston model of the installed system.** At ±30° the measured woofer attenuation *decreases*
   with frequency (700 → 1400 Hz: −2.56 → +1.31 dB) where the piston predicts −0.77 → −3.23 dB;
   the summed response never reaches −6 dB at ±30° up to 2281 Hz; the vertical response is
   asymmetric by up to 10.6 dB, which a piston cannot be.
6. **D(θ) at an on-axis-notched frequency.** `dedea434`'s 1000 Hz on-axis level is 13.55 dB below its
   band maximum and yields a spurious `+0.85/+5.04 dB` "off-axis gain"; the study's 60 dB on-axis-null
   guard does not catch a 7.7 dB notch.
7. **Mesh convergence for the LF channel of the 86 L / 260.5 mm build.** No control exists on that
   intent; the adjacent C4 ladder shows 9.0–14.7 dB spread at 1400/1600 Hz. The 1400 Hz feature and
   the 1000 Hz dip are therefore *uninterpreted*, and only 1000 Hz of the ladder's probe bins is
   converged (0.085 dB).
8. **Multi-horn optimisation.** All 12 solved two-channel cases use the same horn mesh
   (`9b4057c2…9815d`); packet 3's `fd63b53adeaf` / `2eb2feb2…` was never staged.
9. **Port inertness above the tuning.** Fb = 19.64 Hz is inert as a lumped element, but the port mouth
   radiates at the same level as the rest of the cabinet at 1400 Hz in both builds (−2.34 vs −2.96 dB;
   −12.47 vs −12.46 dB), i.e. the 1400 Hz feature must include the port in any explanation. The
   duct-mode arithmetic (672.5 / 1345.1 Hz with `Leff 0.255`) is a hypothesis, not a result.
10. **Packet 3 as a screened pairing** — its own `driver.screen.accepted = false` ("only 1 stored
    frequency sample(s) … need >= 3"), and its `case_dir` does not exist.

---

## Appendix A — commands run (read-only; no solve, no mesher, no GPU, no git)

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
# inventory (no writes)
Get-ChildItem -Recurse system_runs\stage_plans_2026-11-30, system_runs\system\hf_assemblies_2026-12-01, system_runs\system\hf_c4_mesh_2026-11-22
# JSON field extraction and recomputation (temp scripts, outside the repo)
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_probe.py      # per-excitation probe levels via read_bl_headless_result
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_summarize.py  # per-channel D(theta) table
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_study.py      # v2 curves_db_rel / directivity at the comparison point
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_mesh.py       # L0/L1/L2 (and subset4 L3) on-axis + nulls
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_mesh2.py
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_cases.py      # per-case source/mesh/timing table
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_port.py       # q0003 port/other/total decomposition
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_driver.py     # compiled-system motor parameters per case
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_piston.py     # piston benchmark vs measured
.venv\Scripts\python.exe C:\Users\hunte\AppData\Local\Temp\opencode\lane_c_math.py       # volume / port / centre / delay arithmetic
```

Piston values were produced by the repo's existing `hornlab_search.system.piston`
(`piston_directivity`, `first_minus6db_angle`, `ka`). Probe levels were read through the repo's own
`read_bl_headless_result` so the npz key→domain mapping is the canonical one, not a guess.

## Appendix B — "not recorded" (checked, absent from every file read)

- the alignment model behind `lf_screen.f3_hz`; the drive level behind `port_velocity_ratio`
- the driver **T/S actually applied to the BEM/FEM** — none was applied; BL defaults are recorded
- any packet/candidate/plan identifier inside a solved case (0 files contain one)
- readiness declaration, `authorized_by`, `request_sha256`, `horn_mesh_sha256` inside the case census
  record (`UNDECLARED` / `null`)
- per-frequency phase deltas for the C4 mesh ladder (only `phase_rms_deg` per domain is recorded)
- a convergence tolerance for mesh levels (the C4 gates are analysis gates, not acceptance limits)
- packet 1/2's `driver.screen` verdict (only packet 3 carries one)
