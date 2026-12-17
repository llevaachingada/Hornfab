# FOLLOW-ON GEOMETRY REVIEW — 2026-12-10

**Output folder:** `scratch/closeout_queue_2026-12-10/geometry/`
**Status:** DRAFT, geometry-only follow-on; not a launch instruction.
**Checkout:** `C:/Users/hunte/Hrns/hornlab-search`, branch
`task/closeout-scorer-queue-2026-12-10` @ `be6b5eb4`, interpreter
`.venv/Scripts/python.exe`.
**Evidence condition:** every number below comes from config load, size policy,
`tools/search_preflight.py`, the rows fast path (`grid.envelope_extents` /
`grid.rows_grid_points`) or the mesher's geometry-only surface resolver
(`resolve_geometry`, "without meshing it"). **No gmsh mesh, no BEM, no GPU, no solve and no
git mutation was run.** No existing config, report, queue, generator or scoring file was
edited; the three configs and this document are new files.

## 0. Files

| file | class | status |
|---|---|---|
| `configs/followon/v2p_broad_w400_cma.yaml` | optimization arm (CMA, Home cohort) | accepted stage 1 |
| `configs/followon/crowe_x_expanded_w400_cma.yaml` | optimization arm (CMA, Home cohort) | accepted stage 2 |
| `configs/followon/ath_native_s1s2_research.yaml` | **research-only** (legacy ATH cohort) | accepted stage 3 |

## 1. `v2p_broad_w400_cma.yaml` — optimization arm

### 1.1 Scientific intent
Broader exploration of the sculpted R-OSSE `sculpted_rosse_dir_v2p` body around the
FAV-010 incumbent, beyond the narrow `v2p_compact_w400_cma` refinement, under the W400
strict-Home v11 brief. Nine active geometry knobs; `k/q/tmax/exponent` stay frozen so the
throat-to-mouth flare, termination saturation and section exponent are not confounded with
the aperture/angle/apex search. This is the handoff 2026-12-10 section 4 proposal "only
where actual legal per-family validation admits"; no hard family limit was widened.

### 1.2 Generator, seed and bounds
Generator block unchanged from `v2p_compact_w400_cma`: `grid` +
`rows.type: sculpted_rosse_dir_v2p`, parent `FAV-010`, `n_phi 49`, `n_s 96`, quarter,
3 mm shell, `size_policy: report_only`, explicit seed. Seed: W 395.0, H 312.373296,
H/V/D angles 37.632683 / 25.299792 / 23.849318 deg, apex shift H/V 0.772389 / 0.778902,
apex radius H/V 0.401569 / 0.295032; frozen k 3.276623899, q 2.2721191965,
tmax 0.9770332426, exponent 4.8257936083. Seed extents (resolved quarter surface):
**395.000 x 312.373 x 272.515 mm**.

| active key | lo | hi |
|---|---:|---:|
| `g_width_mm` | 350 | 399 |
| `g_height_mm` | 280 | 375 |
| `g_angle_h_deg` | 32 | 48 |
| `g_angle_v_deg` | 18 | 32 |
| `g_angle_d_deg` | 18 | 34 |
| `g_apex_shift` | 0.70 | 0.89 |
| `g_apex_shift_v` | 0.70 | 0.89 |
| `g_apex_radius` | 0.26 | 0.46 |
| `g_apex_radius_v` | 0.26 | 0.46 |

### 1.3 Active-variable evidence (geometry-only, central difference at the seed)
Perturbation ±1% of each new box, no mesh. Per-normalized-unit response:

| key | dW/dx mm | dH/dx mm | dD/dx mm |
|---|---:|---:|---:|
| `g_width_mm` | +49.000 | 0 | +4.447 |
| `g_height_mm` | 0 | +95.000 | +63.760 |
| `g_angle_h_deg` | 0 | 0 | +11.686 |
| `g_angle_v_deg` | 0 | 0 | -13.295 |
| `g_angle_d_deg` | 0 | 0 | -202.440 |
| `g_apex_shift` | 0 | 0 | +40.327 |
| `g_apex_shift_v` | 0 | 0 | +52.435 |
| `g_apex_radius` | 0 | 0 | -27.936 |
| `g_apex_radius_v` | 0 | 0 | -36.324 |

All nine are active: W is driven only by width (the v2p aperture is the mouth width),
H only by height, and depth by height plus the five angle/apex knobs. The diagonal angle
is the stiffest depth lever (-202 mm per box unit).

### 1.4 Neutral parity
The v2p knobs have no legal zero neutral: width, height, angles and apex radii are positive
aperture controls, and apex shifts are bounded away from 0. The documented exact identity is
per-plane collapse — setting `g_apex_radius_v = g_apex_radius` and
`g_apex_shift_v = g_apex_shift` reproduces the v2 kernel exactly
(`sculpted_rosse_dir_v2p_family.py:1-5`). This was not re-measured; no zero-control was
searched.

### 1.5 Expected failure modes
1. **Depth envelope fringe** — seed 272.5 mm, 1σ depth move 14.2 mm; exact corners exceed
   the 300 mm soft box (soft penalty) and some the 390 mm candidate limit.
2. **W ≤ H corner band** — the independent W350-399/H280-375 rectangle contains illegal
   landscape corners (`width > height` kernel law). Analytic uniform probability ≈ 6.7%;
   the sampler observed 15/96 = 15.6% `invalid_geometry`, so the excess over that band is
   apex/rolled-validity corner refusal.
3. **Rolled/apex validity at corners** — one-forward-branch, returned-lip/collar and shell
   clearance checks can refuse angle/apex corners; not separately decomposed.
4. **Width > 400 mm in the measured band** — generator meta caps at the `g_width_mm` knob
   (≤399 mm); a post-mesh shell normal offset at the high-width corner can measure >400 mm,
   soft-penalised only.

### 1.6 Budget and sigma rationale
Budget **200 valid**, `max_attempts 350` (handoff band 180-220). sigma0 **0.07**, the same
step as the `b395_cma`/compact incumbent (9-D tight-bound precedent), sized from the measured
Jacobian: 1σ = 3.43 mm W (0.86% of 400), 6.65 mm H, 1.12° diagonal and 14.2 mm depth (5.2%
of seed depth; 0.52× the 27.5 mm soft-depth headroom). At 0.10 the depth step would be
20.2 mm (0.74× the soft headroom) and the diagonal step 1.6°, coarser than the measured
depth fringe can absorb.

### 1.7 Size / promotion note
Seed outer W is 395 mm, under the 400 mm product width. Within the box the generator meta
caps at 399 mm, but the measured post-mesh shell extent can cross 400 mm at the high-width
corner. **Promotion still requires a measured W < 400 mm, not a nominal knob.** Size5
exploration (product 400×390×300, `enforce: false`, `max_utilization 1.30`, sanity 1200,
soft penalty 1.0/0.05) is intact; oversize is legal and soft-penalised, never a geometry
refusal.

### 1.8 Comparison class
**Optimization arm.** CMA on the Home cohort, W400 strict-Home v11 brief, 10 m / 73 angles /
4096 balloon / caps 8900. J is comparable to the other W400 Home v11 arms, not to legacy
objective-v4 ATH rows.

### 1.9 Validation commands and exit codes
All commands run from the repo root with `.venv/Scripts/python.exe`; exact outputs in
section 4. Size policy: **exit 0**, shared `admission_id ef891c31…`. Preflight `--samples 0`:
**exit 0**, 9 free dimensions, no WARN/HARD. Preflight `--samples 96 --geometry-only`:
**exit 0**, **valid 81 / refused 15**, all `invalid_geometry`, predicted valid evals 168.75
of 200. Seed hash: **`18a5c25adb1e`**.

## 2. `crowe_x_expanded_w400_cma.yaml` — optimization arm

### 2.1 Scientific intent
Activity-driven legal expansion of the `grid` + `rows.type: osse_rollback` Crowe-X compact
arm. The five existing active keys (`g_L_mm`, `g_a_h_deg`, `g_a_v_deg`, `g_k`, `g_s`) are
joined by the two keys with material, non-redundant geometry response measured at the seed:
the lip roll radius `g_r_lip_mm` and the superformula morph amplitude `g_sf_amt`. No key
outside contract B5 / FAMILY_LAWS was added and no hard family limit was widened.

### 2.2 Generator, seed and bounds
Generator block unchanged from `crowe_x_compact_w400_cma`: `grid` + `rows: osse_rollback`,
`n_phi 49`, `n_s 96`, quarter, 3 mm shell, explicit seed. Seed: L 180, a_H 38, a_V 24,
k 1.5, n 4, q 0.996, r_lip 12, s 0.3, sf_ab 1.0, sf_amt 0.2, sf_m 4, sf_n1 2, sf_n2 7,
sf_start 0.25, wrap 120. Seed outer extents: **352.5919 x 254.0386 x 183.1946 mm**.

| active key | lo | hi |
|---|---:|---:|
| `g_L_mm` | 140 | 210 |
| `g_a_h_deg` | 32 | 45 |
| `g_a_v_deg` | 18 | 30 |
| `g_k` | 1.0 | 5.0 |
| `g_s` | 0.0 | 0.5 |
| `g_r_lip_mm` | 8.0 | 30.0 |
| `g_sf_amt` | 0.10 | 0.38 |

Pinned at the seed: `g_n 4.0`, `g_q 0.996`, `g_sf_ab 1.0`, `g_sf_m 4`, `g_sf_n1 2`,
`g_sf_n2 7`, `g_sf_start 0.25`, `g_wrap_deg 120`.

### 2.3 Active-variable evidence (rows fast path, no mesh)
Seed outer W/H/D 352.5919/254.0386/183.1946 mm. Endpoint sweeps:

| knob | values | W range | H range | verdict |
|---|---|---|---|---|
| `g_L_mm` | 140/180/210 | 280.944 → 406.647 | 203.938 → 291.992 | material |
| `g_a_h_deg` | 32/38/45 | 301.742 → 424.564 | 244.689 → 273.430 | material, W-dominant |
| `g_a_v_deg` | 18/24/30 | flat | 230.613 → 286.465 | material, H-dominant |
| `g_k` | 1/1.5/5 | 366.040 → 283.360 | 265.229 → 203.179 | material, collinear with s |
| `g_s` | 0/0.3/0.5 | 300.508 → 394.698 | 205.170 → 293.056 | material |
| `g_n` | 3/4/5 | 365.882 → 342.261 | 266.162 → 244.561 | rejected: weak, same-sign as k/s |
| `g_r_lip_mm` | 0/8/12/20/30 | 324.515 → 394.708 | 232.343 → 287.842 | **added** |
| `g_sf_amt` | 0/0.10/0.20/0.30/0.38 | 374.494 → 332.914 | 259.052 → 272.194 | **added: unique W-down/H-up aspect** |
| `g_sf_ab` | 0.70/0.85/1.00/1.15/1.30 | 388.455 → 335.249 | 230.246 → 273.626 | rejected: duplicates sf_amt; seed 1.0 neutral; B5 box excludes seed |
| `g_sf_start` | 0.0/0.10/0.25/0.50/0.80 | max Δ 0.157 | max Δ 0.101 | rejected: inert for mouth/envelope |
| `g_wrap_deg` | 80/100/120/140/160/200 | 100-200 flat to <0.001; 80 gives −1.416 | same | rejected: no envelope response in searched band |

Central-difference Jacobian at the seed (±1% of each new box): dW/dx = +125.9 (L), +119.6
(a_h), 0 (a_v), −103.5 (k), +103.2 (s), +51.5 (r_lip), −30.6 (sf_amt); dH/dx = +88.3, +32.4,
+50.7, −84.7, +95.8, +40.2, +23.7 mm/unit.

### 2.4 Neutral parity (all exact)
- `g_sf_amt = 0`: outer **374.4943 / 259.0523 / 183.1697**; `sf_ab` 0.70 vs 1.30 and
  `sf_start` 0.0 vs 0.80 both give **max |extent diff| = 0.0** (dormant pair).
- `g_r_lip_mm = 0`: outer **324.5148 / 232.3431 / 183.0000**; wrap 80 vs 200 gives
  **max |extent diff| = 0.0**.
- `a_h = a_v = 38` with `sf_amt = 0`, `r_lip = 0`: outer **W = H = 346.6867**, D 183.0000,
  mouth 340.6867 square, max row-radius deviation across azimuth **8.5e-14 mm** (exact
  axisymmetric parent). At the seed morph/lip, `a_h = a_v = 38` gives W = H = 352.5919.
- Coupling: `sf_ab` 0.70→1.30 at `sf_amt` 0 / 0.10 / 0.38 gives dW **0.0 / −26.617 /
  −100.970 mm**; `sf_start` gives dW **0.0 / +0.074 / +0.363 mm**. `g_sf_amt` lo = 0.10 > 0,
  so the conditional pair is never dormant even though pinned.
- Self-approach at `r_lip` 8/12/20/30 = **11.382/12.022/12.788/13.977 mm** (limit 8); at
  `sf_amt` 0.10/0.20/0.38 = **12.028/12.022/12.119 mm**. No seed-side self-approach.

### 2.5 Expected failure modes
1. **Lip envelope growth** — `r_lip 30` alone is W 394.7 mm; with high L/a_h/s the corner
   exceeds 400 mm (soft penalty) and approaches the 520 mm candidate cap.
2. **`sf_amt` shrink** — 0.10 widens W to 363.5 mm and lowers H to 251.9 mm; the low-X side
   can lose the sub-400 width trade the seed's 0.20 buys.
3. **Self-approach** — clean at the seed and along single-knob endpoints; combined
   `r_lip`/`sf_amt`/L corners can erode the 8 mm clearance.
4. **W > 400 at corners** — exact L/a_h/s corners exceed 400 mm; soft-penalised.

### 2.6 Budget and sigma rationale
Budget **140 valid**, `max_attempts 400` (band 120-160). Seven free dims, default pop ~10
→ ~14 generations; 140/7 = 20 valid per dimension, the same density as the parent 100/5.
sigma0 **0.10**: 1σ RMS W 23.5 mm / H 17.3 mm; the +2σ linear W projection is 399.5 mm
(0.09: 394.8; 0.12: 408.9), and P(W>400) = 2.2% per draw (0.09: 1.2%; 0.12: 4.6%). 0.10 is
the largest step whose +2σ projection stays inside the 400 mm promotion width with the
measured expansion; the parent 0.12 crosses at 2σ.

### 2.7 Size / promotion note
Seed outer W 352.6 mm, well under 400. `r_lip 30` alone reaches 394.7 mm; the W/L/a_h corner
exceeds 400. **Promotion requires a measured W < 400 mm.** Size5 exploration is allowed;
oversize is soft-penalised, not refused. The 400-520 mm candidate width band is legal
exploration.

### 2.8 Comparison class
**Optimization arm.** CMA on the Home cohort, W400 strict-Home v11 brief, 10 m / 73 angles /
4096 balloon / caps 8900. `osse_rollback` has no versioned implementation digest; the recipe
is the FREEFORM grid config. J is comparable to the other W400 Home v11 arms.

### 2.9 Validation commands and exit codes
Size policy: **exit 0**, shared `admission_id ef891c31…`. Preflight `--samples 0`: **exit 0**,
**7 free dimensions**, no WARN/HARD. Preflight `--samples 96 --geometry-only`: **exit 0**,
**valid 96 / refused 0**. Seed hash: **`fc403b07466a`** (matches the parent).

## 3. `ath_native_s1s2_research.yaml` — RESEARCH-ONLY

### 3.1 Scientific intent
Isolate the native ATH OS-SE throat-stretch mechanism: the pair `s1` (mm/deg) and `s2`
(1/mm) maps the axial coordinate as `x_stretched = x + s1·degrees(atan(s2·x))`, moving where
the expansion stations sit without changing the mouth radius. This is **research-only**:
native OSSE has **one** wall angle `a_deg` (24.2° half-angle here) plus a fixed
rectangular morph, so it cannot hold independent 80° H / 50° V plane angles. The arm studies
the historical CORE s1/s2 box under the prior ATH 50/50 brief; it is **not** a Home
candidate and its J is **not comparable** with the 10 m W400 Home arms.

### 3.2 Generator, seed and bounds
Family **OSSE** (no generator block). Brief
`examples/briefs/campaign_2026-10-26_v4/native_ath_core_2in_v4.yaml` (resolved by the
loader's repo-root base; loaded brief name `native_ath_core_2in_v4`, 50° × 50°, band
300–8000 Hz, objective v4). Seed is the v4 seed **unchanged**: `r0 25.4`, `a0 1.2`,
`L 260`, `a 24.2`, `n 6.75`, `s 0.715`, `q 0.996`, `k 1.0`, `exponent 2.0`,
`aspect_ratio 1.0`, `s1 1.14`, `s2 0.025`, `morph_target 1`, `morph_width 397`,
`morph_height 397`, `morph_corner 16.5`, `morph_exponent 4`, `morph_rate 3`,
`morph_fixed 0`, `morph_allow_shrinkage 1`. Seed design hash **`b930c6c35b14`**, identical
to `native__ath_core_v4`; the seed geometry is unchanged.

Searched (2 free dimensions): `s1` **[1.0, 1.3]**, `s2` **[0.015, 0.035]**, both
`search: true`. Every other knob is pinned at the v4 seed (`lo = hi = seed`,
`search: false`): `r0_mm, a0_deg, L_mm, a_deg, n, s, q, k, exponent, aspect_ratio,
morph_target, morph_width_mm, morph_height_mm, morph_corner_mm, morph_exponent,
morph_rate, morph_fixed, morph_allow_shrinkage`.

`slot_length_mm` is **absent**, which means the mesher default **0**; `throat_ext_length_mm`
and `throat_ext_angle_deg` are absent = 0; no rotation is present. Mesher semantics
confirmed from `hornlab_search/design/params/knobs_native.py:209–236` and
`hornlab_mesher/throat_stretch.py`: `s1` is mm/deg, `s2` is 1/mm, the pair is active only
when **both** are nonzero, and a nonzero `slot_length_mm` is refused with OSSE throat
stretch. Both searched bounds are strictly positive, so no sampled point can make the pair
dormant.

Mesh/solve fidelity is the v4 legacy cohort, unchanged: `epw 6.0`, quarter, cap 12000,
2.0 m, 512 screen / 1024 verify balloon, 73 angles, `cuda_fused true`.

### 3.3 Active-variable evidence (geometry-only)
`resolve_geometry` (the mesher's own geometry resolver, documented as building the
point-grid geometry "without meshing it"), no gmsh. Inner acoustic extents and the φ=0
forward-meridian stations where radius reaches 50 % / 90 % of the mouth radius:

| s1 | s2 | W mm | H mm | D mm | z50 mm | z90 mm |
|---:|---:|---:|---:|---:|---:|---:|
| 1.14 | 0.025 (seed) | 397.000 | 397.000 | 352.629 | 289.121 | 350.447 |
| 1.00 | 0.015 | 397.000 | 397.000 | 335.619 | 270.968 | 333.406 |
| 1.00 | 0.035 | 397.000 | 397.000 | 343.729 | 281.298 | 341.577 |
| 1.30 | 0.015 | 397.000 | 397.000 | 358.304 | 292.425 | 356.056 |
| 1.30 | 0.035 | 397.000 | 397.000 | 368.848 | 305.852 | 366.681 |

The pair moves the axial geometry materially: depth spans **335.619–368.848 mm** and the
50 % radius station **270.968–305.852 mm** over the historical box, while the fixed morph
holds W = H = 397.000 mm. A 96-draw uniform sample of the s1/s2 box resolved **96 valid,
0 refused** (W = H = 397.000 fixed; D **336.849–368.688 mm**, all inside the 520 mm legacy
envelope).

### 3.4 Neutral parity (exact)
With both stretch coefficients zero: W = H = 397.000, **D = 260.000 mm**, z50 = 199.451,
z90 = 257.897. Any single zero coefficient — `s1 = 0, s2 = 0.025`; `s1 = 1.14, s2 = 0`;
`s1 = 0, s2 = 0.035` — gives the same unstretched point grid with **max |point difference|
= 0.000e+00** versus `(0, 0)`. The pair is exactly dormant when either coefficient is zero;
both searched bounds are positive, so the search cannot enter that state.

### 3.5 Expected failure modes
1. **Stretch/slot or rotation combination refused** — the mesher refuses a nonzero slot
   with OSSE stretch and a stretch with rotation; **not applicable** here because the slot
   is absent (0) and no rotation key is present. No such refusal was observed.
2. **Morph envelope growth** — the morph is pinned (`morph_target 1`, 397 × 397, corner
   16.5); W and H are exactly 397.000 in every sampled draw. Not an active failure mode.
3. **Non-CD coverage** — native OSSE is a single 24.2° half-angle (≈48.4° full) plus a
   rectangular morph; it is not an independent 80° H / 50° V CD design. This is the reason
   the arm is research-only and cannot be promoted to the Home goal.
4. **Pair dormancy** — avoided: `s1 lo 1.0 > 0` and `s2 lo 0.015 > 0`.
5. **Depth envelope** — worst measured corner 368.848 mm, inside the 520 mm legacy limit.

### 3.6 Budget and sigma rationale
Budget **100 valid**, `max_attempts 250`, distinct seed **121014**. With 2 free dimensions
and the default population (~10) this is ~50 generations, ample for a 2-D box. sigma0
**0.15** is the v4 precedent; the same normalized step on the s1/s2 axes as the v4 arm,
now with only those two axes free. One sigma is 0.045 mm/deg on s1 and 0.003 1/mm on s2:
the measured axial span over the whole box is 33.2 mm, so 1σ s1 moves the mouth station by
≈3.7 mm, while s2's absolute effect is small at the mouth (≈0.02 mm) and ≈0.07 mm at
x = 20 mm. The pair is searched together as instructed; the budget resolves the s1 axis
and the s1/s2 trade without inventing a per-axis sigma.

### 3.7 Size / promotion note
W = 397 mm is under 400 mm, but the section is 50 × 50, not 80 × 50; **this arm is not a
Home promotion candidate**. Its size policy runs in the legacy production mode
(650 × 650 × 520 mm, no soft penalty) because objective **v4 < 11** is legacy-exempt by
the close-out policy; shared admission `dca6ddbd…`. Do not apply the W400 Home size5
policy or promotion gate to this arm.

### 3.8 Comparison class
**Research-only.** Objective v4 legacy (300–8000 Hz, 50/50, 2 m, 512 balloon) versus the
W400 Home v11 arms (80/50, 10 m, 4096 balloon, strict constancy). J must never be ranked
across these two classes; compare only physical geometry/response under a matched legacy
cohort if ever solved.

### 3.9 Validation commands and exit codes
Size policy: **exit 0**, production envelope, admission `dca6ddbd…`, objective 4
(legacy-exempt). Preflight `--samples 0`: **exit 0**, **2 free dimensions (`s1`, `s2`)**,
seed in box, no WARN/HARD. Preflight `--samples 96 --geometry-only`: **exit 0**,
**valid 0 / refused 0 / unvalidated 96** (native families have no pre-mesh generator
check; the INFO line states this). The supplementary `resolve_geometry` sample above gives
**96 valid / 0 refused** with real extents. Seed hash: **`b930c6c35b14`** (same as v4).

## 4. Commands, exit codes and raw evidence

All commands were run from `C:/Users/hunte/Hrns/hornlab-search` with
`.venv/Scripts/python.exe`; every exit code below is the actual `$LASTEXITCODE`.

| config | command | exit | key result |
|---|---|---:|---|
| v2p broad | `-m hornlab_search.search.campaign_size_policy --config …/v2p_broad_w400_cma.yaml` | 0 | admission `ef891c31…`; exploration, product 400/390/300, candidate 520/507/390 |
| v2p broad | `tools/search_preflight.py --samples 0 …` | 0 | 9 free dims; seed in box; no WARN/HARD |
| v2p broad | `tools/search_preflight.py --samples 96 --geometry-only …` | 0 | valid **81**, refused **15** (`invalid_geometry`); predicted 168.75/200 |
| v2p broad | `DesignSpace.from_config(load_config(path)).seed.hash()` | 0 | `18a5c25adb1e` |
| crowe_x expanded | `-m hornlab_search.search.campaign_size_policy --config …/crowe_x_expanded_w400_cma.yaml` | 0 | admission `ef891c31…`; exploration, product 400/390/300 |
| crowe_x expanded | `tools/search_preflight.py --samples 0 …` | 0 | 7 free dims; seed in box; no WARN/HARD |
| crowe_x expanded | `tools/search_preflight.py --samples 96 --geometry-only …` | 0 | valid **96**, refused **0** |
| crowe_x expanded | `DesignSpace.from_config(load_config(path)).seed.hash()` | 0 | `fc403b07466a` (parent match) |
| ATH research | `-m hornlab_search.search.campaign_size_policy --config …/ath_native_s1s2_research.yaml` | 0 | admission `dca6ddbd…`; production legacy 650/650/520; objective 4 (<11 exempt) |
| ATH research | `tools/search_preflight.py --samples 0 …` | 0 | 2 free dims (`s1`, `s2`); seed in box; no WARN/HARD |
| ATH research | `tools/search_preflight.py --samples 96 --geometry-only …` | 0 | valid **0**, refused **0**, unvalidated **96** (native INFO) |
| ATH research | `DesignSpace.from_config(load_config(path)).seed.hash()` | 0 | `b930c6c35b14` (v4 match) |
| ATH research | inline `resolve_geometry` probe, 96 uniform s1/s2 draws | 0 | **96 valid / 0 refused**; W/H 397.000; D 336.849–368.688 |

The ATH preflight reports `valid=0 refused=0 unvalidated=96` by design: `--geometry-only`
runs only the generated-design pre-mesh `_generator_error` check, and native families have
no such check. The independent `resolve_geometry` sample is the real geometry-only valid
count for that arm; it uses the installed mesher's own surface resolver and does not build
a mesh.

## 5. Statement of no mesh / solve / GPU
**No mesh, gmsh build, BEM solve, GPU job or git mutation was run in this work.** The
`--geometry-only` preflight path executes only the generated-design pre-mesh check and never
imports gmsh; the native ATH supplement uses `resolve_geometry`, documented as building the
point-grid geometry "without meshing it". No existing config, report, queue, generator or
scoring file was edited; no git command was run.

## 6. Hold list

- **v2p broad** — needs (1) a real full-mesh preflight (`--samples 96` without
  `--geometry-only`) to measure the mesh/DOF refusal rate at the broad corners, (2)
  owner/integrator authorisation to queue, and (3) recognition that sigma0 0.07 has no
  prior-run history (`recommended n/a`). Promotion of any design still requires a measured
  W < 400 mm; the 15.6 % geometry-only refusal rate is a lower-bound warning, not a mesh
  result.
- **crowe_x expanded** — needs (1) a real full-mesh preflight and a DOF check at the
  expanded corners (the 96/96 geometry-only pass is not a mesh result), (2) owner/integrator
  authorisation, and (3) monitoring of the `r_lip 30` envelope growth and the W > 400
  corners. Sigma0 0.10 comes from the measured local Jacobian, not from run history. No
  target DOF count was used; the 7-key set is the measured material/non-redundant set.
- **ATH research** — not releasable to the Home queue. Needs a legacy ATH cohort decision
  and a real mesh check at the 12000 cap before any solve. Its J is research-only and must
  not be ranked against the W400 Home arms.
- **Cross-cutting** — all three configs are geometry-ready only; no acoustic, mesh, DOF,
  GPU or provenance claim is made beyond the commands above. The parent integrator owns
  git, promotion and queue registration.
