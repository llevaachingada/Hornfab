# GEOMETRY SPECIALIST REVIEW — 2026-12-10

**Output folder:** `scratch/closeout_queue_2026-12-10/geometry/`
**Input:** `scratch/compact_ath_rx_2026-12-10/SENIOR_QUEUE_HANDOFF_2026-12-10.md` sections 2-5, 30 configs.
**Status:** DRAFT, not a launch instruction.
**Code-side verification ledger:** `docs/evidence/closeout_2026-12-10/D15_AND_PREFLIGHT_LEDGER_2026-12-10.md`.
**Follow-on configs:** `FOLLOWON_GEOMETRY_2026-12-10.md`.
**W400/W500 successor mapping:** `SUCCESSOR_QUEUE_MAPPING_2026-12-10.md` (no successor YAML; see its §9).
**Correction pass 2026-12-10:** text-only corrections (biradial landscape naming, resolved budgets,
seed baselines rather than bound-attribution wording, v2p range honesty, Crowe-X/ATH blockers,
extent reconciliation).
No mesh, solve, GPU job or git mutation; no bounds, seed or generator value changed. Seed design
hashes are unchanged (§6.6).

---

## 1. Claims Verification (sections 3-5)

| Claim | Verdict | Evidence |
|---|---|---|
| Handoff §4 native-v2p proposal W350-399/H280-375, H angle 32-48, V angle 18-32, diagonal 18-34, apex shifts/radii; b395_cma uses a narrower box | PARTIAL — incumbent subset only | The queue arm is the FAV-010 incumbent box copied from b395_cma: W370-399, H300-365, H angle 34-45, V angle 20-31, diagonal 19-31, apex shift H .70-.85/V .70-.89, apex radius H .30-.46/V .26-.39. The handoff's low-width/low-height half was not adopted; see §4A. No new bounds work. |
| Resolved search budgets | VERIFIED | v2p 160 valid evals; crowe_x 100; biradial 100; crowe_v2a 100; each seed baseline budget 1. |
| k/q/tmax/exponent initially frozen in b395_cma | VERIFIED | b395_cma bounds all four with search:false at FAV-010 incumbent values |
| biradial c>=0: at a=36 deg, L<=~237 mm (compact rm~190) | VERIFIED | profiles.py:295-301; compute: (190-18)/tan(36)=236.8 mm; c=-0.19 at L=237 (edge) |
| biradial c>=0: at a=42 deg, L<=~191 mm (rm~190) | VERIFIED | compute: (190-18)/tan(42)=191.0 mm; exact match |
| Rectangular independent biradial box generates illegal combos | VERIFIED | At a=42, L=235, rm=175: c numerator = -55 mm; handoff's own warning confirmed |
| crowe_hv_area_aspect_v1 has ONLY four searchable keys | VERIFIED | crowe_hv_area_aspect_v1.py:63-68 PARAM_KEYS = {height_v_active_mm, L_forward_mm, area_mid_bias, aspect_timing_u50}; validate_search_config:530-534 enforces exact 4-key set |
| osse_rollback wrap cap ~200 deg | VERIFIED | grid.py:2029 ROWS_OSSE_ROLL_MAX_WRAP_DEG = 200.0 |
| native OSSE s1/s2 currently searchable | REFUTED | ath_fold.yaml bounds: s1/s2 present but search:false in all bounds; zero active knobs in native OSSE configs |
| canonical_record_v2 cannot search probe window coordinates | VERIFIED | v2p validate_search_config:133 requires exact KNOBS set; probe keys (z_mm windows) are not in KNOBS; design_params would refuse them |
| b380 bbox = [380, 312.4, 271 mm] | VERIFIED | manifest + shape_check screen: 380 x 312 x 274 mm |
| ath_twinray: outer H=392 mm > max_mouth_h_mm=390 | VERIFIED | shape_check screen: 379 x 392 mm; passes (enforce:false, soft penalty) |
| osse_rollback hard family cap: no 270-deg wrap | VERIFIED | ROWS_OSSE_ROLL_MAX_WRAP_DEG=200; grid.py:2096-2099 |
| aspect_ratio inert (locked 1.0) in native OSSE ath configs | VERIFIED | ath_fold.yaml: aspect_ratio: lo=1.0 hi=1.0 search:false |

---

## 2. Shape-Check: 30 Handoff Configs (--mode screen)

**Evidence condition:** every mesh/screen/verify number in §§2, 4 and 6.1-6.3 was recorded before the
correction pass; no mesh was re-run. It remains valid only for the exact design hashes recorded
then. For the 8 queue configs, only name/description/comment text changed and their seed hashes are
unchanged (§6.6), so their earlier evidence stands; for the 30 handoff references, no file in this
folder was edited by this pass. Any changed design hash is pending and must be re-meshed.

All 30 configs PASS. No config has outer W >= 400 mm at screen mode.

| Config | DOF/cap | W x H mm | Depth mm | Note |
|---|---|---|---|---|
| b380 | 3974/24000 | 380 x 312 | 274 | — |
| b395 | 4050/24000 | 395 x 312 | 275 | — |
| b395_cma | 4050/24000 | 395 x 312 | 275 | 9-DOF search |
| b395_tall | 4610/24000 | 395 x 350 | 300 | — |
| a395 | 3927/24000 | 395 x 317 | 270 | — |
| a395_cma | 3927/24000 | 395 x 317 | 270 | 9-DOF search |
| b395_record_neutral + 10 edit variants | 4050-4151/24000 | 395 x 312 | 275 | ±3/6 mm record edits |
| STUDY_b395_* (8 configs) | 4049-4135/24000 | 395 x 312 | 275 | study_only |
| ath_fold | 4275/24000 | 372 x 385 | 299 | portrait, bbox=None in manifest |
| ath_morph | 4278/24000 | 377 x 365 | 299 | portrait |
| ath_twinray | 4813/24000 | 379 x 392 | 301 | H=392 > brief max 390; soft penalty |

ATH configs (native OSSE): portrait mouth (H > W); no active search knobs.

---

## 3. Brief Change Log

File: `geometry/briefs/home_two_way_80x50_xo900_w400_v1.yaml`
Source: `examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w400_w500_steady.yaml`
**Single change:** `envelope.max_mouth_w_mm: 500.0 → 400.0`
All other fields (name updated to w400, description updated, constancy weight:1.0, enforce:false,
max_utilization:1.3, sanity_max_mm:1200, soft_penalty weight:1 tolerance:0.05) unchanged.
size_policy admission_id: ef891c318711a5df1c413e3c52bb5c914ed47c66e5942c30c8b034d6ae44b1fb (all 8 configs share it).

---

## 4. Per-Lineage Proposed Configs

**Resolved search budgets** (valid-evaluation counts): **v2p 160**, **crowe_x 100**,
**biradial 100**, **crowe_v2a 100**. The four seed baselines each use **budget 1** and zero free
dimensions.

### A: sculpted_rosse_dir_v2p (ATH lane, incumbent)

**CMA:** `geometry/configs/v2p_compact_w400_cma.yaml`
**Control:** `geometry/configs/v2p_compact_w400_control.yaml`

Generator: sculpted_rosse_dir_v2p, parent FAV-010, n_phi=49 n_s=96, quarter.
Active knobs (9): g_width_mm [370,399], g_height_mm [300,365], g_angle_h_deg [34,45],
g_angle_v_deg [20,31], g_angle_d_deg [19,31], g_apex_shift [0.70,0.85],
g_apex_shift_v [0.70,0.89], g_apex_radius [0.30,0.46], g_apex_radius_v [0.26,0.39].
Frozen: g_k/g_q/g_tmax/g_exponent at FAV-010 values.
Seed: W=395 mm, H=312 mm, seed identical to b395_cma (HOME-B 8ceb incumbent geometry).
sigma0=0.07 (from b395_cma; 9-DOF tight-bounds precedent).

shape_check screen: OK, 4050/24000 DOF, 395 x 312 mm, 275 mm depth, round coupling.
shape_check verify: OK, 4050/8900 DOF.
preflight: OK, exit=0, 96/96 valid, 0 refused, predicted 160 valid evals.

This is the FAV-010 incumbent box copied from b395_cma (W370-399, H300-365, H angle 34-45,
V angle 20-31, diagonal 19-31, apex shift H .70-.85/V .70-.89, apex radius H .30-.46/V .26-.39)
with the `brief_file` repointed and the resolved budget set to 160 (handoff 150-180 band). It is a
**narrow refinement around the FAV-010 incumbent**, not the handoff §4 exploration range
**W350-399 / H280-375** (with H angle 32-48 / V angle 18-32). The low-width and low-height half of
the handoff range was **not used**: this arm is the existing sub-400 incumbent copy, and adopting
the broader box would be new bounds work, which this pass does not authorise. No new bounds were
created. k/q/tmax/exponent stay frozen at the incumbent values.

### B: osse_rollback (Crowe-X)

**CMA:** `geometry/configs/crowe_x_compact_w400_cma.yaml`
**Control:** `geometry/configs/crowe_x_compact_w400_control.yaml`

Generator: grid + rows: osse_rollback, n_phi=49 n_s=96, quarter.
Active knobs (5): g_L_mm [140,210], g_a_h_deg [32,45], g_a_v_deg [18,30],
g_k [1.0,5.0], g_s [0.0,0.5].
Frozen: g_n=4, g_q=0.996, g_r_lip_mm=12, g_sf_m=4/sf_amt=0.2 (ATH-inspired), g_wrap_deg=120.
Seed: L=180 mm, a_H=38, a_V=24, k=1.5, s=0.3.
sigma0=0.12.

shape_check screen: OK, 2519/24000 DOF, 346 x 248 mm, 183 mm depth (seed is compact — sub-350 mm at seed).
shape_check verify: OK, 2519/8900 DOF.
preflight: OK, 96/96 valid; resolved budget 100 valid evals.

RISK: n_phi=49 n_s=96 is larger grid than historical osse_rollback configs (25x40); verify DOF
budget allows. At seed DOF=2519, budget is comfortable. Wider L/angle combos may push DOF higher.
The osse_rollback family has no separate digest contract (it is a grid.py rows type), so changing
knobs does not orphan a versioned family module. The arm is deliberately 5-DOF and is **not** the handoff's 8-10 active expansion. Only
contract-B5/FAMILY_LAWS keys are legal for this rows type; the activity-driven expansion is now an
explicit follow-on config (`configs/followon/crowe_x_expanded_w400_cma.yaml`, 7 active keys) with
geometry-only evidence; its full-mesh preflight is still pending. See §5.1.

### C: Patent biradial (US4308932A)

**CMA:** `geometry/configs/biradial_compact_portrait_w400_cma.yaml`
**Control:** `geometry/configs/biradial_compact_portrait_w400_control.yaml`

Generator: typology, profile_h/v: biradial, n_anchors=16.
Active knobs (8): L_mm [140,200], h_a_deg [30,38], h_rm_mm [175,190],
v_a_deg [18,28], v_rm_mm [130,180], h_n [3,7], v_n [3,7], mouth_exponent [2.2,5.0].
Fixed: h/v_throat_blend_mm=25 (keeps round coupling plane per v7 fix).
Seed: L=175, h_a=35, h_rm=182, v_a=22, v_rm=155, n=5/5, exp=3.
sigma0=0.15.

COUPLING: Box designed so c>=0 everywhere: at a_H=38, L=200, h_rm=175 → c numerator=+0.74 mm.
Geometry-only preflight: 96/96 valid, 0 refused. c>=0 coupling is geometrically enforced by bounds.

shape_check screen: OK, 1784/24000 DOF, 364 x 310 mm, 178 mm depth.
shape_check verify: OK, 1784/24000 DOF (uses verify cap=24000 for typology family).
preflight: OK, exit=0, 96/96 valid; resolved budget 100 valid evals.

RISKS: (a) DOF will increase with mesh (1784 is pre-solver; full gmsh mesh may be higher);
(b) h_n [3,7] note patent claim 14 range is [2,8] - this box is within that range.
(c) The seed is **landscape** (364 W x 310 H), not portrait. The file name retains the historical
"portrait" label. Bounds are unchanged, but extreme corners (h_rm lo 175 with v_rm hi 180) are not
guaranteed landscape, so orientation must be measured rather than inferred from the filename.
(d) H DOF gate for screen is 24000 (not 8900) since typology dof_cap_verify=24000.

### D: crowe_hv_area_aspect_v1 (Crowe V2A) — Home-goal hypothesis

**Label:** **Home-goal hypothesis under the strict-CD brief**, not a like-for-like CD arm. The brief
is not switched in this file. The family-appropriate non-CD reference is prepared separately in
`geometry/briefs/home_two_way_80x50_room700_noncd_ref.yaml` with
`geometry/configs/crowe_v2a_compact_w400_noncd_ref.yaml` (objective v7, brief content hash
`0cd6e7fe…`); it is not part of these 8 configs. Any cross-brief comparison must use common physical
measurements (coverage H/V, DI, loading, response, measured size), **never raw J**.

**CMA:** `geometry/configs/crowe_v2a_compact_w400_cma.yaml`
**Control:** `geometry/configs/crowe_v2a_compact_w400_control.yaml`

Generator: crowe_hv_area_aspect_v1, width_h_active_mm=375 (fixed, not searchable).
Active knobs (4, all PARAM_KEYS): height_v_active_mm [280,365], L_forward_mm [180,280],
area_mid_bias [-0.15,+0.15], aspect_timing_u50 [0.20,0.70].
Fixed: p_mouth=3.25, throat_round_hold_mm=0.
Seed: H=310, L=220, bias=0, timing=0.45. sigma0=0.18.

Outer W = 375 + 2*3 (shell) = 381 mm < 400 mm.
shape_check screen: OK, 2169/24000 DOF, 375 x 310 mm, 223 mm depth.
shape_check verify: OK.
preflight: OK, exit=0, 96/96 valid; resolved budget 100 valid evals.

NOTE: width_h_active_mm is a FIXED generator-block value - adding it to bounds would trigger
validate_search_config error ("missing PARAM_KEYS / unknown"). Width control is via the fixed
value; the outer bbox strictly = width_h_active_mm + 2*wall_thickness_mm = 381 mm.
aspect_timing_u50 lo=0.20 is legal (module lower bound is 0.15, our 0.20 is narrower).
aspect_timing_u50 hi=0.70 is legal (module upper bound is 0.75).

---

## 5. Risks and Outstanding Items

1. **crowe_x seed too compact**: seed W≈346 mm, H≈248 mm; this is a valid sub-400 seed but
   below the target H280-375 range. The recorded uniform box max is H≈360 mm (exact corner 405 mm,
   soft-penalised), so the search can grow H; the seed V aperture is 248 mm, below the ~253 mm
   rule-of-thumb for the 1600 Hz V corridor, so early generations may trade H growth for V score.

2. **biradial c>=0 corner margin**: at the tightest corner (a=38, L=200, h_rm=175), c numerator is
   only +0.74 mm. Full gmsh mesh validation will exercise this; some refusals near that corner are expected.
   preflight --geometry-only does NOT catch this (it passes pre-mesh check only). A future launch
   pass must run with --samples 96 without --geometry-only to get the real mesh refusal rate; this
   correction pass did not.

3. **v2p sigma0=0.07**: consistent with b395_cma; no history. Preflight reports "recommended n/a".
   The handoff recommends sigma0 0.07/0.12/0.18 for tight/medium/wide boxes; 0.07 is appropriate here.

4. **ath_twinray H=392 mm**: exceeds max_mouth_h_mm=390 mm by 2 mm. Passes shape_check with
   enforce:false (soft penalty). Owner should note this for scoring.

5. **Crowe-X active-variable expansion and native-ATH s1/s2**: not left as vague risks; both are
   now explicit follow-on configurations with geometry-only evidence in §5.1 and
   `FOLLOWON_GEOMETRY_2026-12-10.md`. Full-mesh validation is still pending.

6. **No GPU, no solve, no mesh, no git**: this correction pass is CPU-only (config load, size
   policy, `preflight --samples 0`). No BEM, mesh, solve or commit.

### 5.1 Follow-on configurations (created 2026-12-10; detail in `FOLLOWON_GEOMETRY_2026-12-10.md`)

Three explicit configs now exist under `geometry/configs/followon/`. All load, size policy exits 0,
`preflight --samples 0` exits 0 with non-empty free dimensions, and geometry-only sampling was
measured. **No mesh, solve, GPU or git was run.**

**`v2p_broad_w400_cma.yaml` — optimization arm.** Widen-only box around the FAV-010 incumbent:
W350-399, H280-375, H32-48, V18-32, D18-34, apex shifts .70-.89, radii .26-.46; k/q/tmax/exponent
frozen; 9 free dims; budget 200, sigma0 0.07 (measured seed Jacobian). Geometry-only 96-sample:
81 valid / 15 refused (the independent W/H rectangle's illegal `W <= H` corners plus apex/rolled
validity). Expected failure modes: depth fringe, W<=H corners, width soft over-400 at the high
corner. Comparison class: independent optimization arm (new box identity, not poolable with the
compact arm).

**`crowe_x_expanded_w400_cma.yaml` — optimization arm.** Contract-B5 expansion chosen from a
measured activity/neutral-parity probe: added `g_r_lip_mm` [8,30] and `g_sf_amt` [0.10,0.38];
rejected `g_n` (weak/collinear), `g_sf_ab` (duplicates sf_amt's aspect direction; neutral seed
outside the B5 box), `g_sf_start` (inert, <0.16 mm), `g_wrap_deg` (no envelope response in the
searched band). 7 free dims; budget 140, sigma0 0.10 (+2σ W projection 399.5 mm). Geometry-only
96-sample: 96/96 valid. Expected failure modes: lip envelope growth, sf_amt shrink, combined lip/
morph self-approach, W>400 corners. Comparison class: independent optimization arm.

**`ath_native_s1s2_research.yaml` — RESEARCH-ONLY.** Native OSSE throat-stretch pair `s1` [1.0,1.3],
`s2` [0.015,0.035] searched together; everything else pinned at the v4 seed; slot 0; legacy ATH
v4 brief (50°×50°, 300–8000 Hz, objective 4), 2 m / 512-balloon fidelity. Geometry-only
`resolve_geometry`: 96/96 valid, W=H=397 mm, depth 336.8–368.8 mm; neutral parity exact at
(0,0). One wall angle cannot hold independent 80H/50V, so this is a mechanism study, not a Home
candidate; its legacy J is not comparable to the W400 v11 arms.

**Holds before release:** full-mesh preflight/DOF for the two optimization arms; owner queue
authorization; a legacy-ATH cohort decision for the research arm. The prior "blocked, no config"
status is superseded by these files.

---

## 6. Verification and correction pass (2026-12-10)

Environment: `C:/Users/hunte/Hrns/hornlab-search`, branch `task/closeout-scorer-queue-2026-12-10`
(the handoff names `docs/senior-decision-packet-2026-12-10`; the tree carries concurrent other-lane
edits, listed in `git status` at the time of the pass, none of them part of this packet).
All checks below are CPU-only; no GPU, no solve, no git mutation. The correction pass re-ran only
size policy and `preflight --samples 0`; no mesh was run.

### 6.1 Checks re-run

| Check | Command shape | Result |
|---|---|---|
| Size policy, 8 configs (correction pass) | `python -m hornlab_search.search.campaign_size_policy --config <yaml>` | exit 0 each; shared `admission_id ef891c31…` |
| Preflight, 8 configs (correction pass) | `tools/search_preflight.py --samples 0 <8 yamls>` | exit 0; seed in box for every config; **no WARN/HARD**; controls show `searched keys (none)` |
| Shape screen, 8 configs (prior pass) | `tools/shape_check.py --mode screen <8 yamls>` | exit 1 on first pass: **biradial control CONFIG ERROR** (see 6.2); exit 0 after fix |
| Shape verify, 4 CMA (prior pass) | `--mode verify` | exit 0; caps 8900 (v2p, crowe_x) / 24000 (biradial, v2a) |
| Shape final, 4 CMA (prior pass) | `--mode final` | exit 0; same 4050 / 2519 / 1784 / 2169 DOF |
| Full-mesh preflight, 4 CMA (prior pass) | `tools/search_preflight.py --samples 96 <yaml>` (no `--geometry-only`) | 96/96 valid, 0 refused, no WARN/HARD for every arm; **valid only for unchanged design hashes** |
| Seed-geometry diagnostic | `--ab <control> <cma>` | reports `ab_unmatched` because budget 1 vs N; this only confirms the seed geometry is the same. It is **not a bound-attribution arm**. |

The prior-pass full-mesh preflight closes open item 2: the biradial box refusal rate at N=96 is
**0**, not merely unvalidated. The same run gives 0 refused for v2p, crowe_x and v2a.

### 6.2 Corrections applied to this folder

1. **`configs/biradial_compact_portrait_w400_control.yaml` was invalid.** The typology family
   requires an explicit `search: false` to pin a bound; ten `{lo: x, hi: x}` entries without it
   raised `ValueError: a searchable Bound needs lo < hi (got both 175.0)`. Screen check reported
   `CONFIG ERROR` and exit 1. Fixed by adding `search: false` to all ten bounds; screen then
   passed (1784 DOF, 364 x 310 mm) and size policy still returns the shared admission id.
2. **`configs/v2p_compact_w400_cma.yaml` budget is 160.** This is the resolved value in the
   handoff §7 band (150-180 for a 9-DOF compact-native CMA arm); it was verified retained, not
   re-applied. `max_attempts` stays 250. The control remains budget 1. Resolved budgets for the
   queue are v2p 160, crowe_x 100, biradial 100, crowe_v2a 100.
3. **Text-only correction pass (2026-12-10).** Biradial `name`/description corrected to
   landscape; the four controls re-labelled as single-design seed baselines (zero free
   dimensions, budget 1) and explicitly baseline-only, not bound-attribution arms; v2p range honesty and the Crowe-X/ATH
   blockers added; extents reconciled in §6.3. No bounds, seed, generator, mesh or solve value
   changed; all eight seed design hashes are unchanged (§6.6).

### 6.3 Seed, sampled-box and exact-corner extents (recorded; no new mesh)

Recorded evidence from the earlier pass: uniform samples are `DesignSpace.denormalize` over 512
points (seed 0); exact corners are all `2^k` box vertices through `grid.envelope_extents`. No mesh
was run in the correction pass; these are the same design points whose hashes the text-only edits
did not change.

| Config | Seed W/H/D mm | Uniform 512 max W/H/D mm | Uniform refusals / over candidate limits | Exact-corner W/H/D mm |
|---|---|---|---|---|
| v2p | 395 / 312.4 / 275 | 399 / 365 / 413 | 0 / 12 of 512 depth > 390 (2.3 %) | 399 / 365 / **504**; 55/512 corners generator-refused |
| crowe_x | 346 / 248 / 183 | 506 / 360 / 215 | 0 / 0 | **555** / **405** / 223; 555 > 520 candidate width, so that corner is envelope-refused |
| biradial | 364 / 310 / 178 | <= 380 / <= 360 / ~203 (analytic) | 0 / 0 | same analytic extents (2·rm) |
| crowe_v2a | 375 / 310 / 223 | 375 / <= 365 / ~283 (analytic) | 0 / 0 | same (fixed width; H knob) |

Reading:
- **Size5 exploration allowance is intact.** The resolved policy is exploration: product
  400 x 390 x 300 mm, `enforce: false`, `max_utilization: 1.30`, candidate limits 520 / 507 / 390
  mm, `sanity_max_mm: 1200`, soft penalty weight 1.0 / tolerance 0.05. Oversize inside the
  candidate limits is legal but soft-penalised; it is not a geometry refusal.
- **Genuine refusals are kept.** v2p has a real depth fringe: 12/512 uniform samples exceed the
  390 mm candidate depth; the worst exact corner reads 504 mm and is hard-refused, and 55/512
  exact corners are generator-refused. crowe_x uniform samples stay inside the candidate limits
  (max 506/360/215), but the worst exact corner reads 555 mm width, beyond the 520 mm candidate
  limit, so that corner is envelope-refused; the 400-520 mm width band is legal but soft-penalised.
- **Sub-400 promotion requirement.** All four seeds are under 400 mm at the seed (v2p 395,
  crowe_x 346, biradial 364, v2a 375 active width; ~381 with the 3 mm shell estimate), but
  promotion of any sampled or optimised design still requires **measured W < 400 mm**, not a
  nominal parameter. H/D remain reported size terms under the same soft policy; do not infer
  promotion from the seed alone.

Aperture note (rule of thumb, not a gate): the brief's V corridor starts at 1600 Hz, where ±25°
needs roughly `c / (2 f sin 25°)` ≈ 253 mm of mouth height. v2p (312), biradial (310) and v2a (310)
clear it at the seed; crowe_x sits at 248 mm, so expect its first generations to buy V score by
growing H (the box reaches ~360 mm).

### 6.4 Applicability and naming findings

1. **V2A stays an explicitly labelled Home-goal hypothesis under the strict-CD brief.** The V2A
   contract (`docs/knowledge/contracts/crowe_v2a_and_crowe_x_osse.md` A8) says its original configs
   used the **non-CD** v7 brief; this queue deliberately asks "does V2A meet the Home goal?" under
   the strict-CD brief. It is not a like-for-like CD arm. The brief is unchanged in all 8 files.
   The separate non-CD reference exists as `briefs/home_two_way_80x50_room700_noncd_ref.yaml` +
   `configs/crowe_v2a_compact_w400_noncd_ref.yaml` (objective v7, same physical seed
   `ec6090705597`, brief content hash `0cd6e7fe…`); it is a cross-brief diagnostic, not part of
   these 8 configs. Cross-brief comparison must use common physical measurements (coverage H/V,
   DI, loading, response, measured size), **never raw J**.
2. **Biradial naming: the seed is landscape.** Measured seed is 364 W x 310 H (landscape), not
   portrait. The YAML `name` and description now say landscape; the file name retains the
   historical "portrait" label for continuity. Geometry, seed and bounds are unchanged. Extreme
   corners (h_rm lo 175 with v_rm hi 180) are not guaranteed landscape, so orientation must be
   measured rather than inferred from the filename.
3. **`resolved_brief_sha256` is path-sensitive.** It hashes the brief dict including its `path`
   string, so a relative config path yields `1f1b04e8…` and an absolute one `e5405109…` for the
   same brief. Use the path-independent `admission_id` for identity claims; do not compare
   `resolved_brief_sha256` across differently-invoked diagnostics.
4. **Controls are single-design seed baselines.** Each has zero free dimensions and `budget: 1`.
   Run them with `hornlab-search run --config <yaml> --mode screen`, **never** `search`. They are
   an improvement-over-seed reference, not a bound-attribution arm; the
   `--ab` diagnostic's `ab_unmatched` warning is expected.

### 6.5 Still open

- V2A brief is fixed as the labelled strict-CD Home-goal hypothesis; the separate non-CD reference
  exists (brief content hash `0cd6e7fe…`, same physical seed) and is queued only as a single-design
  cross-brief diagnostic.
- v2p sigma0 = 0.07 still has no run history (`recommended n/a`); the handoff itself asks for a
  15-30 valid trial before trusting it.
- Crowe-X active-variable expansion and native-ATH s1/s2 search are now explicit follow-on configs
  (`configs/followon/`) with geometry-only evidence; the remaining mesh/queue holds are in §5.1.
- No GPU, no solve, no mesh, no git in the correction pass. Geometry-ready only for the 8 configs;
  earlier mesh evidence is conditional on unchanged design hashes (§6.6).

### 6.6 Design-hash check (correction pass)

Seed design hashes read with `DesignSpace.from_config(load_config(path)).seed.hash()`, before and
after the text-only edits:

| Config | Seed design hash before | after |
|---|---|---|
| biradial CMA | 56aeac1d883a | 56aeac1d883a |
| biradial control | 56aeac1d883a | 56aeac1d883a |
| crowe_v2a CMA | ec6090705597 | ec6090705597 |
| crowe_v2a control | ec6090705597 | ec6090705597 |
| crowe_x CMA | fc403b07466a | fc403b07466a |
| crowe_x control | fc403b07466a | fc403b07466a |
| v2p CMA | 18a5c25adb1e | 18a5c25adb1e |
| v2p control | 18a5c25adb1e | 18a5c25adb1e |

All eight are unchanged, so the name/description/comment edits and report changes do not alter
geometry. The earlier mesh evidence is therefore still valid for these designs; if any hash had
changed, the affected evidence would be marked pending. Exact acceptance commands
(`.venv\Scripts\python.exe`) re-run in the correction pass: size policy for each of the 8
(`--config <yaml>`) exited 0 with the shared `admission_id ef891c31…`; `tools/search_preflight.py
--samples 0 <8 yamls>` exited 0 with every seed in box and no WARN/HARD.
