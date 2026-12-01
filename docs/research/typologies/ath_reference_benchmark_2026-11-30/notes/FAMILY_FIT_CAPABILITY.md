# ATH reference -> HornFab family fit capability (WP4 input)

Read-only survey, 2026-11-30; no code, family or objective changed. Basis: `FAMILY_LAWS.md`,
`docs/knowledge/README.md`, `generators/family_registry.py`, `registry.py`, `grid.py`,
`design/families.py`, `config.py` (`MeshSettings`), `mesh/sizing.py`, `01_CONTRACTS.md` §6,
`07_MECHANISM_MATRIX.md`, `10_AUTHENTICATED_SOURCE_ACQUISITION.md`. **family literal** =
`Design.family` (`OSSE`/`R-OSSE`/`ICW`/`FREEFORM`); **generator KIND** = registry/rows kind.

## 1. Capability table

| Reference | Simplest family | Rich family | Key gap |
|---|---|---|---|
| Tritonia-X | `OSSE` (numeric) | `OSSE` full azlaw + `directional_throat_v5g` for slot relief | `Slot.Length(p)` law; carved pocket |
| Tritonia-S | `OSSE` (numeric + s1/s2) | `OSSE` full keyset + morph | `Scale`; no richer family keeps s1/s2 |
| Tritonia-F | `OSSE` + `brief.mounting` | `OSSE` + mounting + morph | ATH `Mesh.Enclosure` sub-keys |
| Tritonia-M Rev2 | `OSSE` (numeric) | `OSSE` full azlaw | no `q(p)` azimuth law |
| Asymmetric #488 | `OSSE` (numeric) | `OSSE` azlaw + folds | odd cos series (3 terms) |
| ATH CORE | `OSSE` azlaw (exact sf) | `OSSE` azlaw + morph | 42 mm roundover; rear shape 3 |
| Sheeple R-OSSE | `R-OSSE` (numeric) | `OSSE` azlaw approximation | `trwu(...)` window terms |
| Slot 2021 CAD | `OSSE` + `slot_length_mm` | `directional_throat_v5g` / imported surface | carved 3D pocket |

## 2. Per-reference detail (a-b-c-d)

**Tritonia-X** (legacy r0 18, a0 0, L 140, a=38-20cos(2p)^5-25sin(p)^12, s=.7+.2cos²p, n 3.7,
q .995, Slot.Length=20sin(p)^4, morph corner 4, TargetWidth 400, IB).
(a) `OSSE`. (b) azimuth: yes — `az_a_cos2p_amp=-20` + `az_a_cos2p_pow=5` reproduces
`-20cos(2p)^5` (sign-preserving law); `az_fold_v_deg=-25` with `az_fold_v_width_deg≈19.3`
gives `-25|sin p|^12`. morph: yes (`morph_target=1`, `morph_width_mm=400`,
`morph_corner_mm=4`). slot/s1-s2: slot only as a scalar. roundover/rear: no. enclosure/IB:
`mode: infinite-baffle` is a legal literal but rear/lip construction is not native.
(c) `r0_mm, a_deg, a0_deg, L_mm, n, q, s, az_a_cos2p_amp, az_a_cos2p_pow, az_fold_v_deg,
az_fold_v_width_deg, slot_length_mm, morph_target, morph_width_mm, morph_corner_mm,
morph_rate, morph_fixed`. (d) `Slot.Length = 20 sin(p)^4` is azimuth-dependent; only the scalar
`slot_length_mm` exists (matrix #4). No carved pocket, no `Scale`, no native lip/rear.

**Tritonia-S** (r0 26.458333, Scale 0.48, a0 10, s1 0.8, s2 0.06, morph).
(a) `OSSE`. (b) extension yes (`s1`, `s2` first-class, finite numbers only); morph yes;
roundover/rear no. `Scale` is not a key — re-express as scaled `r0_mm`/`L_mm`/morph dims. (c) `r0_mm, a0_deg, a_deg, L_mm, n, q, s, s1, s2, morph_*`.
(d) no global `Scale` axis; no rounded lip. Matrix #2: lateral parity under s1/s2 is open —
treat equality as unproven, not a representational claim.

**Tritonia-F** (r0 12.7, a0 1, s1 0.7, s2 0.06, enclosure).
(a) `OSSE` + `brief.mounting`. (b) extension/morph yes; enclosure only via `mounting` ->
`enclosure_section()` (`depth_mm`, 4 margins, `edge_mm`, `plan: rounded_rectangle` = plan_type 1).
(c) OSSE knobs above + `depth_mm, margins_mm{l,t,r,b}, edge_mm, plan`. (d) ATH `EdgeType`,
`Front/BackResolution`, `Spacing` are not emitted (mesher defaults); only the rounded-rectangle
plan exists; rear shape is not a generator knob.

**Tritonia-M Rev2** (Scale 0.702, r0 18.091168, a0 10, n 4.7, q 0.992, enclosure; a=48.5-
7cos(2p)^5-16sin(p)^12, s=.7+.2cos²p).
(a) `OSSE`. (b) a-law yes (`az_a_cos2p_amp=-7, pow 5`; `az_fold_v_deg=-16`, width 19.3);
s-law yes (`az_s_cos2_amp=0.2`); n constant 4.7, q constant .992. (c) `r0_mm, a0_deg, L_mm,
a_deg, n, q, s, az_a_cos2p_amp, az_a_cos2p_pow, az_fold_v_deg, az_fold_v_width_deg,
az_s_cos2_amp` + mounting. (d) **no `q(p)` knob at all** (matrix #1) — q can only be constant;
no `Scale`; no rear.

**Asymmetric #488** (a=40-10cos(2p)^2+15cos(p)-5cos³p, r0 12.7, a0 10, L 115, n 4, q .996,
s 0.5, k 1).
(a) `OSSE`. (b) `-10cos(2p)^2` yes (`az_a_cos2p_amp=-10, pow 2`); the `+15cos(p)-5cos³p`
pair is **one** term only (`az_a_cos_amp` + `az_a_cos_pow`), so it is fitted, not represented.
(c) `r0_mm, a0_deg, L_mm, a_deg, k, n, q, s, az_a_cos2p_amp, az_a_cos2p_pow,
az_a_cos_amp, az_a_cos_pow` (+ optional `az_fold_h_*`). (d) a 2-harmonic odd cos series cannot
be exact; matrix #1's 12-harmonic series fit (max 0.23°) is a legal-expression workaround, not
a family feature.

**ATH CORE** (sf superformula law, roundover 42 mm, rear shape 3).
(a) `OSSE` — the azlaw block *is* the CORE construction (`_AZLAW` docstring cites at-horns.eu/core.html).
(b) azimuth: **exact** (`az_a_sf_amp, az_sf_m, az_sf_n1, az_sf_n2, az_sf_n3, az_sf_a, az_sf_b,
az_a_cos_amp, az_a_cos_pow, az_n_cos2_amp, az_s_cos2_amp`); see `atlas__core_law.yaml` /
`atlas__ath_core.yaml`. roundover/rear: **no** (`Mesh.Roundover`, `RearShape != 1` refused,
matrix #6; measured envelope 591x407 -> 636x438 mm). (c) the 11 azlaw keys + `r0_mm, a0_deg, L_mm, a_deg, n, q, s, s1, s2, morph_*`. (d) 42 mm
rolled lip and rear shell: 45 mm width / 31 mm height envelope difference on D50. `sf` is not a
gap; the *termination vocabulary* is.

**Sheeple R-OSSE** (`trwu(window,width,order,p)` terms, r0 9.3, a0 10.85, R=160-40sin²p).
(a) `R-OSSE`. (b) azimuth: **no** — `_ROSSE` has no `_AZLAW`/`_THROAT_HV` keys and the adapter
only folds azlaw for `family == "OSSE"` (`families.py:743`); `trwu` is absent from the evaluator
(matrix #8). (c) `r0_mm, a0_deg, a_deg, k, q, R_mm, tmax, m, r, b, exponent, aspect_ratio,
morph_*`. (d) `trwu` localised window terms in a, k and q; nearest is an `OSSE` `az_fold_h/v`
or `az_a_cos` window, which changes the law family. No `R(p)` mouth law either.

**Slot 2021** (`slot.stl`, 3 448 tri, 495.26 x 384.56 x 200.00 mm).
(a) `OSSE` with `slot_length_mm`. (b) azimuth slot length: no (scalar only); carved pocket:
no. (c) `r0_mm, a_deg, a0_deg, L_mm, k, n, q, s, slot_length_mm, morph_*`.
(d) the CAD is a real 3D relief; the native slot is a constant-radius band = flare-onset delay
(matrix #4), not a pocket. Fit only as a labelled variant or via an imported/GRID surface.

## 3. JSON (machine-readable handoff)

```json
{
  "tritonia_x": {"simple_family": "OSSE", "simple_params": ["r0_mm","a_deg","a0_deg","L_mm","n","q","s","slot_length_mm","morph_target","morph_width_mm","morph_corner_mm"], "rich_family": "OSSE (full azlaw) + directional_throat_v5g", "rich_params": ["az_a_cos2p_amp","az_a_cos2p_pow","az_fold_v_deg","az_fold_v_width_deg","g_dt5_*"], "cannot_represent": ["Slot.Length=20sin(p)^4 (scalar slot_length_mm only)","carved pocket depth/window","Scale","native roundover/rear"]},
  "tritonia_s": {"simple_family": "OSSE", "simple_params": ["r0_mm","a0_deg","a_deg","L_mm","n","q","s","s1","s2"], "rich_family": "OSSE (full keyset + morph)", "rich_params": ["morph_target","morph_width_mm","morph_height_mm","morph_corner_mm","morph_rate","morph_fixed","morph_allow_shrinkage"], "cannot_represent": ["Scale 0.48","rounded lip / rear shell"]},
  "tritonia_f": {"simple_family": "OSSE + brief.mounting", "simple_params": ["r0_mm","a0_deg","s1","s2","depth_mm","margins_mm","edge_mm","plan"], "rich_family": "OSSE + mounting + morph", "rich_params": ["edge_mm","morph_*"], "cannot_represent": ["Mesh.Enclosure EdgeType","Front/BackResolution","non-rounded-rectangle plans","rear shape"]},
  "tritonia_m_rev2": {"simple_family": "OSSE", "simple_params": ["r0_mm","a0_deg","L_mm","a_deg","n","q","s"], "rich_family": "OSSE (full azlaw)", "rich_params": ["az_a_cos2p_amp","az_a_cos2p_pow","az_fold_v_deg","az_fold_v_width_deg","az_s_cos2_amp"], "cannot_represent": ["q(p) azimuth law","Scale 0.702","rear shell"]},
  "asymmetric_488": {"simple_family": "OSSE", "simple_params": ["r0_mm","a0_deg","L_mm","a_deg","k","n","q","s"], "rich_family": "OSSE (azlaw + folds)", "rich_params": ["az_a_cos2p_amp","az_a_cos2p_pow","az_a_cos_amp","az_a_cos_pow","az_fold_h_deg"], "cannot_represent": ["exact +15cos(p)-5cos(p)^3 two-harmonic series"]},
  "ath_core": {"simple_family": "OSSE", "simple_params": ["r0_mm","a0_deg","L_mm","a_deg","n","q","s","s1","s2","morph_target","morph_width_mm","morph_corner_mm"], "rich_family": "OSSE (azlaw + morph)", "rich_params": ["az_a_sf_amp","az_sf_m","az_sf_n1","az_sf_n2","az_sf_n3","az_sf_a","az_sf_b","az_a_cos_amp","az_a_cos_pow","az_n_cos2_amp","az_s_cos2_amp","morph_rate","morph_fixed"], "cannot_represent": ["42 mm roundover/lip","rear shape 3"]},
  "sheeple_rosse": {"simple_family": "R-OSSE", "simple_params": ["r0_mm","a0_deg","a_deg","k","q","R_mm","tmax","m","r","b"], "rich_family": "OSSE (azlaw window approximation)", "rich_params": ["az_fold_h_deg","az_fold_h_width_deg","az_a_cos_amp","az_a_cos_pow"], "cannot_represent": ["trwu(window,width,order,p) terms in a/k/q","R(p) mouth law","per-azimuth k in R-OSSE"]},
  "slot_2021_cad": {"simple_family": "OSSE", "simple_params": ["r0_mm","a_deg","a0_deg","L_mm","k","n","q","s","slot_length_mm","morph_*"], "rich_family": "directional_throat_v5g / imported GRID surface", "rich_params": ["g_dt5_depth_frac","g_dt5_waist_u","g_dt5_onset_frac","g_dt5_hold_u","g_dt5_recovery_frac","g_dt5_crest_radius_mm","g_dt5_shoulder_deg","g_dt5_diagonal_mm","g_dt5_v_relief_mm","g_dt5_crest_growth"], "cannot_represent": ["carved 3D pocket from slot.stl by any native family"]}
}
```

## 4. GRID / FREEFORM for an arbitrary inner wall

Yes, two routes, both under family literal `FREEFORM`:

1. **Anchor FREEFORM** (`FAMILY_KEYS["FREEFORM"]`): `profileH`/`profileV`
   `{points, throatAngleDeg, mouthAngleDeg}` + `crossSections` (2..32 stations, shapes
   `circle|ellipse|superellipse|rounded_rectangle`, `exponent` 2..16 / `cornerRadiusMm`).
   Generator form emits `n_anchors` (default 16) + `perturb` knobs `{h,v}_u0..u{n-2}` (`u_max`
   0.35, `mode legacy|shape`) -> up to `n_anchors-1` DOF per meridian.
2. **GRID** (`design.params["grid"]`, `grid.py`): `r(s,phi)` superellipse field with even
   Fourier `a_k(s)` (k up to `MAX_FOURIER_K=16`), `pnorm` (constant only), `term_side_mm`;
   rows kinds `salmon_elliptical|salmon_axisym|lecleach|iwata_ar|toroidal_rollback|lecleach_mod|
   lecleach_ar|lecleach_asym|osse_rollback`. Spans `quarter|half|half_xz|full`; `n_phi>=13`
   (quarter) / 25; `n_s` free.

Limits: single-valued `r(z)`; one shared z span; no twist (G12) or up/down asymmetry (G11) in
the superellipse field; odd-cosine asymmetry only via `lecleach_asym` (full model by default).
Absolute wall fitting (`slot.stl`) needs a CAD/STEP or point-grid import, not a formula family.

## 5. DOF caps (imported meshes and directional studies)

- No cap is hardcoded in `mesh/sizing.py`; `max_triangles_for(cap, quadrants, dof_per_triangle,
  slack=1.15)` / `dof_cap_for()` read `MeshSettings` (`config.py:83-102`: `dof_cap_screen/verify/
  final`, `dof_cap_finalist` 0 = 2x screen, `dof_per_triangle` 0.51). `mesh/build.py` raises
  `MeshTooLargeError` before the solver.
- Approved policy: `docs/plan/01_CONTRACTS.md` §6 (frozen) — `max_triangles =
  ceil(2*dof_cap*qf*1.15)`, theoretical 8 GB caps 8,000 / 16,000 / 24,000; measured shipped
  caps are **5,000 quarter** (`TOOLCHAIN.md` M3, RTX 4060 8 GB; `examples/*.yaml:
  dof_cap_screen: 5000`) and 12,000 fused verify/final.
- Imported/CAD/grid routes carry the **same** guard (`build_mesh` -> `step_build` /
  `grid_build`); a top-level `max_triangles` is ignored by the mesher (default 18,000) — it must
  live in `mesh` (`families.py:727`). No import-specific cap exists.
- Directional study cap: `DOF_CAP = 5000` (`tools/geometry/solve_directional_vneck_screen.py`);
  `FMAX_MESH_DOFS = 8900` (`tools/geometry/solve_sculpted_v11.py`). `09_WEB_RECOVERY_
  CONTINUATION.md:31`: Tritonia 5,093 dofs vs the 5,000 runner cap = **not admitted** without
  an approved exception.

## 6. Handoff

- **State**: mapping complete for all eight references; report only — no family, config,
  objective or GPU job touched.
- **Files touched**: this file only; `notes/` created.
- **Next step**: WP4 CPU fit — fit X/S/F/M-Rev2/#488 azimuth laws into `OSSE` azlaw knobs
  (`az_a_cos2p_*`, `az_fold_*`, `az_a_cos_*`) with per-reference residuals; hold out oblique
  angles and stations before any acoustic use.
- **Open question**: is the 12-harmonic legal-expression series (matrix #2, max 0.23°) an
  accepted surrogate for `trwu`/odd-cos laws, or do those stay unrepresentable?
- **Commands run**: file reads/greps only (`read`, `grep`, `Get-ChildItem`, `Select-String`).
