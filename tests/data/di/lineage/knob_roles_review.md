# Knob role review (`di-knob-roles-v1`)

Generation: `20261202T041828Z-9eea76d0b9`. Source: every `config.yaml` referenced by a snapshot row, the
parameter catalog (`design/params`) and the generator module docstrings. Written by
Agent B (DI session 2) together with `operators.KNOB_ROLES` / `operators.ROLE_EVIDENCE`.

Procedure (02 section 4): for each family with archived rows, list its searched knobs from
the run configs and the catalog. **A role is assigned only when the catalog `label` or
`summary`, or the generator module docstring, states it; otherwise the knob stays `unknown`.**
Knob names are never interpreted on their own (for example `m_wall_angle_h_deg` is
undocumented in the catalog and therefore stays `unknown`, not `wall_angle_h`).

The catalog text below is quoted verbatim; `tests/test_di_operators.py` asserts that for
every assignment some documented typology of that family returns exactly this label and
summary from `design.params.describe`. The machine-readable per-knob status is
`knob_role_inventory.json` in this folder.

## Assignments

| family | knob | role | catalog label | catalog summary | note |
|---|---|---|---|---|---|
| `FREEFORM` | `L_mm` | `depth` | Depth | Axial depth shared by both meridians, throat to mouth. |  |
| `FREEFORM` | `exponent` | `section_shape` | Alias into the superellipse station | The searched exponent is the superellipse station's field, reached through the FREEFORM alias. |  |
| `FREEFORM` | `g_L_mm` | `depth` | Depth (rows) | Shared axial depth of both meridians used by the GRID radius field. |  |
| `FREEFORM` | `g_T` | `flare_shape` | Rows family factor (rows) | Salmon family T on the Salmon rows; Fourcade area-law T on the Le Cleac'h rows. |  |
| `FREEFORM` | `g_a_h_deg` | `wall_angle_h` | Horizontal coverage half-angle (rows) | Horizontal coverage half-angle of a per-azimuth OSSE rows kind. |  |
| `FREEFORM` | `g_a_v_deg` | `wall_angle_v` | Vertical coverage half-angle (rows) | Vertical coverage half-angle of a per-azimuth OSSE rows kind. |  |
| `FREEFORM` | `g_ar_m` | `section_shape` | Iwata mouth aspect ratio (rows) | Mouth aspect ratio of the iwata_ar stretch on the verified march. |  |
| `FREEFORM` | `g_ar_p` | `section_shape` | Iwata AR exponent (rows) | Exponent of the iwata_ar aspect-ratio evolution. |  |
| `FREEFORM` | `g_crown_mm` | `section_shape` | Crown rise (rows) | Crown rise of the Crowe section surface between its profiles. |  |
| `FREEFORM` | `g_decay` | `flare_shape` | Spiral decay (rows) | Exponential-spiral decay rate of the rolled-rectangle kind. |  |
| `FREEFORM` | `g_depth_mm` | `depth` | Depth (rows) | Axial depth of a rolled-family rows construction. |  |
| `FREEFORM` | `g_fc_h_hz` | `flare_shape` | Horizontal cutoff frequency (rows) | Horizontal-plane Salmon cutoff in the per-azimuth cutoff blend. |  |
| `FREEFORM` | `g_fc_hz` | `flare_shape` | Axisymmetric rows cutoff (rows) | Single cutoff of an axisymmetric Le Cleac'h rows march. |  |
| `FREEFORM` | `g_fc_v_hz` | `flare_shape` | Vertical cutoff frequency (rows) | Vertical-plane Salmon cutoff in the per-azimuth cutoff blend. |  |
| `FREEFORM` | `g_height_mm` | `mouth_height` | Mouth height (rows) | Full mouth height target of a rolled-family rows construction. |  |
| `FREEFORM` | `g_junction_power` | `section_shape` | Corner junction exponent (rows) | Exponent of the Crowe section's corner junction blend. |  |
| `FREEFORM` | `g_k` | `flare_shape` | Throat expansion (rows) | OS throat-expansion exponent in the OSSE and R-OSSE rows kinds. |  |
| `FREEFORM` | `g_r` | `termination_rollback` | Rollback radius (rows) | R-OSSE rollback radius of the rolled mouth. |  |
| `FREEFORM` | `g_r_lip_mm` | `lip_radius` | Torus lip radius (rows) | Tangent-continuous circular lip radius on the rollback rows; zero leaves the wall. |  |
| `FREEFORM` | `g_rect_exponent` | `section_shape` | Rectangle corner exponent (rows) | Superellipse corner exponent of the rectangular mouth. |  |
| `FREEFORM` | `g_rect_turn_deg` | `section_shape` | Rectangle transition angle (rows) | Roll turn where the rolled-rectangle cross-section becomes rectangular. |  |
| `FREEFORM` | `g_sf_ab` | `section_shape` | Superformula a/b ratio (rows) | Anisotropy ratio of the two Gielis superformula radii. |  |
| `FREEFORM` | `g_sf_amt` | `section_shape` | X-crease amplitude (rows) | Amplitude of the superformula X modulation on the wall. |  |
| `FREEFORM` | `g_terminal_deg` | `termination_rollback` | Terminal roll angle (rows) | Final roll turn of the rolled-rectangle mouth. |  |
| `FREEFORM` | `g_tmax` | `termination_rollback` | Rollback extent (rows) | Normalised extent of the R-OSSE rollback. |  |
| `FREEFORM` | `g_width_mm` | `mouth_width` | Mouth width (rows) | Full mouth width target of a rolled-family rows construction. |  |
| `FREEFORM` | `g_wrap_deg` | `lip_radius` | Lip wrap angle (rows) | How far the curled mouth lip wraps around. | an angle, not a radius; the role names the lip-curvature family |
| `FREEFORM` | `g_x_amp` | `section_shape` | Diagnostic-out X amplitude (rows) | Positive X amplitude keeps the shipped diagonal-out reading. |  |
| `FREEFORM` | `g_x_fc` | `section_shape` | X growth fraction (rows) | How fast the diagonal X term grows toward the mouth in this hypothesis config. |  |
| `FREEFORM` | `h_R_arc_mm` | `throat_radius` | H-plane throat arc radius | Radius of the circular throat arc in the QTW arc rule; the mouth radius is derived. | an arc radius in the QTW rule, not the throat aperture |
| `FREEFORM` | `h_T` | `flare_shape` | H-plane hypex T factor | Selects the hyperbolic-exponential member between catenoidal and exponential. |  |
| `FREEFORM` | `h_a_deg` | `wall_angle_h` | H-plane OSSE coverage half-angle | Far-field wall half-angle of the OSSE meridian; the throat angle is the driver exit. |  |
| `FREEFORM` | `h_fc_hz` | `flare_shape` | H-plane cutoff frequency | Plane-wave cutoff that fixes the flare constant or the tractrix mouth size. |  |
| `FREEFORM` | `h_max_wall_deg` | `wall_angle_h` | H-plane spherical-salmon stop angle | Stop angle of the spherical-salmon march; this type uses max_wall_deg, not stop_deg. |  |
| `FREEFORM` | `h_n` | `flare_shape` | H-plane bi-radial flare exponent | Power-series flare exponent of the Keele/JBL bi-radial wall contour. |  |
| `FREEFORM` | `h_rm_mm` | `mouth_width` | H-plane mouth radius | Per-plane target mouth radius for conical, exponential and hypex walls. | the catalog variable is a radius; the role names the horizontal mouth aperture |
| `FREEFORM` | `h_stop_deg` | `wall_angle_h` | H-plane FREEFORM stop angle | Wall-angle stop for a Le Cleac'h or spherical-wave FREEFORM meridian. |  |
| `FREEFORM` | `mouth_corner_mm` | `section_shape` | Mouth corner radius | Corner radius of a rounded-rectangle mouth cross-section. |  |
| `FREEFORM` | `mouth_exponent` | `section_shape` | Mouth superellipse exponent | Superellipse exponent of a superellipse mouth cross-section. |  |
| `FREEFORM` | `profileH.mouthAngleDeg` | `wall_angle_h` | Only the mouth angle is searched here [profileH.mouthAngleDeg] | The horizontal anchors are pinned; the config searches the horizontal mouth angle. |  |
| `FREEFORM` | `profileV.mouthAngleDeg` | `wall_angle_v` | Only the mouth angle is searched here [profileV.mouthAngleDeg] | The vertical anchors are pinned; the config searches the vertical mouth angle. |  |
| `FREEFORM` | `v_R_arc_mm` | `throat_radius` | V-plane throat arc radius | Radius of the circular throat arc in the QTW arc rule; the mouth radius is derived. | an arc radius in the QTW rule, not the throat aperture |
| `FREEFORM` | `v_T` | `flare_shape` | V-plane hypex T factor | Selects the hyperbolic-exponential member between catenoidal and exponential. |  |
| `FREEFORM` | `v_a_deg` | `wall_angle_v` | V-plane OSSE coverage half-angle | Far-field wall half-angle of the OSSE meridian; the throat angle is the driver exit. |  |
| `FREEFORM` | `v_fc_hz` | `flare_shape` | V-plane cutoff frequency | Plane-wave cutoff that fixes the flare constant or the tractrix mouth size. |  |
| `FREEFORM` | `v_n` | `flare_shape` | V-plane bi-radial flare exponent | Power-series flare exponent of the Keele/JBL bi-radial wall contour. |  |
| `FREEFORM` | `v_rm_mm` | `mouth_height` | V-plane mouth radius | Per-plane target mouth radius for conical, exponential and hypex walls. | the catalog variable is a radius; the role names the vertical mouth aperture |
| `ICW` | `L_mm` | `depth` | ICW axial depth | Axial depth x(1) targeted by an ICW flat-baffle solve. |  |
| `ICW` | `a0_deg` | `throat_entry_angle` | Throat half-angle | Wall half-angle at the throat, passed to the OSSE, R-OSSE and ICW meridian. |  |
| `ICW` | `r0_mm` | `throat_radius` | Throat radius | Throat radius every native family starts its meridian from. |  |
| `OSSE` | `L_mm` | `depth` | OSSE main-section length | Length of the main OSSE section; extension and slot may add to the total. | the run's total axial depth also contains the optional extension and slot |
| `OSSE` | `a0_deg` | `throat_entry_angle` | Throat half-angle | Wall half-angle at the throat, passed to the OSSE, R-OSSE and ICW meridian. |  |
| `OSSE` | `aspect_ratio` | `section_shape` | Cross-section aspect ratio | Width-to-height scaling of the cross-section relative to the meridian radius. | FAMILY_LAWS section 4: aspect_ratio 1 and exponent 2 are round-driver coupling locks at the throat, not free shape controls; a dose must keep the coupling round unless the experiment is explicitly about the throat coupling |
| `OSSE` | `exponent` | `section_shape` | Family-level cross-section exponent | Here exponent is the OSSE-family cross-section key, not a FREEFORM station field. | FAMILY_LAWS section 4: aspect_ratio 1 and exponent 2 are round-driver coupling locks at the throat, not free shape controls; a dose must keep the coupling round unless the experiment is explicitly about the throat coupling |
| `OSSE` | `k` | `flare_shape` | OS-SE shape factor | Blends the OS-SE base radius between its radius term and its tangent term. |  |
| `OSSE` | `morph_corner_mm` | `section_shape` | Morph corner radius | Corner radius of a rounded-rectangle morph target. |  |
| `OSSE` | `morph_height_mm` | `mouth_height` | Morph target height | Full target height of a rectangular or superellipse morph at the mouth. |  |
| `OSSE` | `morph_width_mm` | `mouth_width` | Morph target width | Full target width of a rectangular or superellipse morph at the mouth. |  |
| `OSSE` | `r0_mm` | `throat_radius` | Throat radius | Throat radius every native family starts its meridian from. |  |
| `OSSE` | `throat_ext_angle_deg` | `throat_entry_angle` | Throat extension angle | Taper angle of the prepended throat extension, measured from the axis. | a prepended extension tube ahead of the main throat, not the main-wall entry angle |
| `R-OSSE` | `a0_deg` | `throat_entry_angle` | Throat half-angle | Wall half-angle at the throat, passed to the OSSE, R-OSSE and ICW meridian. |  |
| `R-OSSE` | `aspect_ratio` | `section_shape` | Cross-section aspect ratio | Width-to-height scaling of the cross-section relative to the meridian radius. | FAMILY_LAWS section 4: aspect_ratio 1 and exponent 2 are round-driver coupling locks at the throat, not free shape controls; a dose must keep the coupling round unless the experiment is explicitly about the throat coupling |
| `R-OSSE` | `exponent` | `section_shape` | Family-level cross-section exponent | Here exponent is the cross-section key, not a FREEFORM station field. | FAMILY_LAWS section 4: aspect_ratio 1 and exponent 2 are round-driver coupling locks at the throat, not free shape controls; a dose must keep the coupling round unless the experiment is explicitly about the throat coupling |
| `R-OSSE` | `k` | `flare_shape` | OS-SE shape factor | Blends the OS-SE base radius between its radius term and its tangent term. |  |
| `R-OSSE` | `r0_mm` | `throat_radius` | Throat radius | Throat radius every native family starts its meridian from. |  |

Total assignments: 65.

## Record-edit operator roles (not knob roles)

The five U3 record-space edits carry the role the 02 section 4 operator table and the
`geometry/edits.py` construction docstrings name. They are preview-only; the termination
overlay negative control is attached to every one of them.

| operator id | parameter (unit) | role | construction docstring |
|---|---|---|---|
| `edit:vertical_timing` | `mouth_height_mm` (mm) | `v_timing` | geometry.edits.vertical_timing(rec, mouth_height_mm=parent+delta, hold=0.6, strength=0.5) |
| `edit:termination_split` | `extra_mm` (mm) | `termination_rollback` | geometry.edits.termination_split(rec, side='h'|'v', extra_mm=delta) |
| `edit:section_steering` | `exponent` (dimensionless) | `section_shape` | geometry.edits.section_steering(rec, timing='early'|'late', exponent=2+delta) |
| `edit:diagonal_pull` | `pull_mm` (mm) | `wall_angle_diag` | geometry.edits.diagonal_pull(rec, pull_mm=delta, start=0.7) |
| `edit:vertical_beak` | `projection_mm` (mm) | `beak_projection` | geometry.edits.vertical_beak(rec, projection_mm=delta, start=0.7) |

## Searched knobs left `unknown`, per family

**DIRECTIONAL_SCULPT** (0 of 0 searched knob names):

_none_

**FREEFORM** (208 of 255 searched knob names):

```text
L_forward_mm
across_frac
area_mid_bias
aspect_timing_u50
cov_h_deg
cov_v_deg
front_side_x_mm
front_top_y_mm
g_AR_m
g_angle_d_deg
g_angle_h_deg
g_angle_v_deg
g_aperture_scale
g_apex_radius
g_apex_radius_v
g_apex_shift
g_apex_shift_v
g_aspect
g_axial_h_mm
g_axial_v_mm
g_b
g_bb_h
g_bb_rollin_frac
g_bb_throat_frac
g_bb_v
g_beak_diagonal_mm
g_beak_h_mm
g_beak_h_point
g_beak_h_setback_mm
g_beak_start
g_beak_start_frac
g_beak_v_mm
g_beak_v_projection_mm
g_bend_radius_mm
g_core_length_mm
g_depth_h_ratio
g_diagonal_delta_deg
g_dst_diag_amp_mm
g_dst_h_curv_per_mm
g_dst_h_radius_mm
g_dst_h_waist_z_mm
g_dt2_diag_amp_mm
g_dt2_ext_amp_mm
g_dt2_four_amp_mm
g_dt2_four_rot_deg
g_dt2_h_curv_per_mm
g_dt2_h_radius_mm
g_dt2_h_waist_z_mm
g_dt2_h_width_deg
g_dt2_soften_amp
g_dt3_crest_radius_mm
g_dt3_crest_width_deg
g_dt3_diag_amp_mm
g_dt3_ext_amp_mm
g_dt3_four_amp_mm
g_dt3_four_rot_deg
g_dt3_h_curv_per_mm
g_dt3_h_radius_mm
g_dt3_h_waist_z_mm
g_dt3_h_width_deg
g_dt3_soften_amp
g_dt4_crest_radius_mm
g_dt4_diagonal_mm
g_dt4_hold_fraction
g_dt4_onset_fraction
g_dt4_recovery_fraction
g_dt4_shoulder_deg
g_dt4_v_relief_mm
g_dt4_waist_radius_mm
g_dt4_waist_z_mm
g_dt5_crest_growth
g_dt5_crest_radius_mm
g_dt5_depth_frac
g_dt5_diagonal_mm
g_dt5_hold_u
g_dt5_onset_frac
g_dt5_recovery_frac
g_dt5_shoulder_deg
g_dt5_v_relief_mm
g_dt5_waist_u
g_end_frac
g_eps_m
g_eps_start
g_exponent
g_finish_start
g_h_depth_scale
g_h_entry_frac
g_h_exit_frac
g_h_mid_gain_mm
g_h_setback_mm
g_inward_h_mm
g_inward_v_mm
g_join_d_mm
g_join_h_mm
g_join_v_mm
g_k_v
g_lame_end_frac
g_lame_p
g_lame_p_mouth
g_lame_start_frac
g_morph_frac
g_n
g_p
g_pucker_h_mm
g_pucker_v_mm
g_q
g_rb_d_mm
g_rb_h_mm
g_rb_start_frac
g_rb_v_mm
g_rho_v_mm
g_rim_sweep_ratio
g_ripple_amp_mm
g_ripple_lobes
g_ripple_start
g_roundover_mm
g_s
g_s_v
g_sf_n1
g_sf_n2
g_sf_start
g_sr_deg
g_sr_spacing_deg
g_sr_width_deg
g_stop_a2
g_stop_deg
g_stretch
g_sweep
g_theta_h0_deg
g_theta_h1_deg
g_theta_v0_deg
g_theta_v1_deg
g_throat_ellipse
g_throat_hv_ratio
g_throat_turn_deg
g_union_blend_deg
g_v_angle_deg
g_v_entry_frac
g_v_exp_mm
g_v_mid_gain_mm
g_v_projection_mm
g_vt_hold
g_vt_mm
g_wrap_cos_amp
g_wrap_h_deg
h_k
h_q
h_s
h_throat_blend_mm
h_u0
h_u1
h_u2
h_u3
h_u4
h_u5
h_u6
h_w
h_zs_frac
hb_fc_hz
hb_rm_mm
height_v_active_mm
length_mm
m_compression_ratio
m_mouth_corner_frac
m_plug_base_frac
m_plug_flat_frac
m_plug_height_frac
m_plug_nose_frac
m_plug_ridge_frac
m_plug_tip_frac
m_plug_width_frac
m_roll_h_mm
m_roll_v_mm
m_wall_angle_h_deg
m_wall_angle_v_deg
mouth_side_x_mm
mouth_top_y_mm
plug_nose_d_mm
plug_tip_x_mm
plug_top_d_mm
port_along_mm
profileH.points.1.1
profileH.points.11.2
profileH.points.2.1
profileH.points.3.1
profileH.points.4.0
profileH.points.4.1
profileH.points.5.0
profileH.points.7.1
profileH.points.9.1
profileV.points.1.1
profileV.points.2.1
profileV.points.3.1
profileV.points.4.1
slide_mm
throat_side_x_mm
throat_top_y_mm
v_k
v_q
v_s
v_u0
v_u1
v_u2
v_u3
v_u4
v_u5
v_u6
z_frac
```

**ICW** (11 of 11 searched knob names):

```text
R_mm
coverage_angle_deg
hold_end
hold_start
icw_seed.R_mm
icw_seed.m
icw_seed.q
icw_seed.r
icw_seed.tmax
kappa0
theta1_deg
```

**OSSE** (33 of 43 searched knob names):

```text
a_deg
az_a_cos2p_amp
az_a_cos2p_pow
az_a_cos_amp
az_a_cos_pow
az_a_sf_amp
az_fold_h_deg
az_fold_h_width_deg
az_fold_v_deg
az_fold_v_width_deg
az_n_cos2_amp
az_s_cos2_amp
az_sf_b
az_sf_n1
az_sf_n2
az_sf_n3
gcurve_aspect_ratio
gcurve_dist
gcurve_se_n
gcurve_width_mm
hv_onset_frac
morph_exponent
morph_fixed
morph_rate
n
q
s
s1
s2
section_exp_ramp
slot_length_mm
throat_ext_length_mm
throat_hv_ratio
```

**R-OSSE** (13 of 17 searched knob names):

```text
R_mm
a_deg
b
m
morph_corner_mm
morph_exponent
morph_fixed
morph_height_mm
morph_rate
morph_width_mm
q
r
tmax
```

**ath_reference** (0 of 0 searched knob names):

_none_

## Coverage limits and open cases

- Archived config names that match no catalog typology by name or bounds signature are counted
  per family in `knob_role_inventory.json` (`unmatched_config_names`). Their searched knobs
  appear in `searched_knobs_all_runs` but have no per-typology catalog text; none of them is
  assigned a role. This is a catalog-coverage gap, not a role inference.
- Axisymmetric angle/size knobs stay `unknown` because the frozen vocabulary has no
  axisymmetric role: native `OSSE`/`R-OSSE` `a_deg`, `R-OSSE`/`ICW` `R_mm`, `ICW`
  `coverage_angle_deg`, and `OSSE`/`R-OSSE` termination exponents (`n`, `q`, `s`). They are
  documented, but not as `wall_angle_h`/`wall_angle_v`/`mouth_width`/`mouth_height`; assigning
  one would be a guess. Open decision for the parent: add an axisymmetric role, or keep them
  in the "other knobs with geometric authority" list.
- `FAMILY_LAWS` section 4 declares `aspect_ratio: 1` and `exponent: 2` round-driver coupling
  locks at the throat. Their `section_shape` role is the geometric dimension they move; the
  lock is recorded as an operator note, not enforced here.
- Record-edit roles are operator roles (02 section 4 table), not catalog knob labels; the
  parent should confirm them against the family card before DI4 previews use them.
