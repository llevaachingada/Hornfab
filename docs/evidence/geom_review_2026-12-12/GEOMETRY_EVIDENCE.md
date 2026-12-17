# Geometry review evidence — 2026-12-12

Scope: the owner-directed landscape 80° H × 60° V home horn above a 10–12 in woofer, 900 Hz
crossover, one constant angle per plane, maximum 500 mm overall width. Two existing constructions
are preserved: the rolled rectangular radial-relief family and the ES section-sweep family. No new
acoustic solve was run for this note; the numbers below are analytic geometry, solver-mesh
intersections, shape checks, and stored 80×50/500 mm acoustic evidence.

## 1. Brief identity and the 900 Hz / 90° crossover decision

New brief:
`examples/briefs/home_goal_2026-12-08/home_two_way_80x60_xo900_w500_steady_2026-12-12.yaml`
- content id `b0545be15d35766f3158dcfc6b5fbdd4028b25cdf954c79428e6e785ac22b067`
- source sha256 `7509dbaabdc4ba042a6f46557de8445fffd10335abe42ac858be8e2c068cd8af`
- H 75–85° from 900 Hz; V 55–65° from 1600 Hz; 55–65 preferred 60.
- Below 1600 Hz the V side is one-sided: wider is free, narrower than 55° is charged.
- Loading judged at 900 Hz. H pattern from 900 Hz. V pattern from 1600 Hz. The three are separate
  measurements, not one frequency.
- Constancy: strict, weight 1.0, tolerance 0.165 (the sanctioned Rev 6.2 compact355 scale). The
  stricter 2.0/0.0625 2026-12-08 home-goal scale cannot pass the v11 penalty-ordering gate with
  `NAN_TERM_FILL = 30` (2.0 × 30 / 0.0625 = 960 J before any other term), so it is report-only.
- `campaign_size_policy` passes for a 420×240 rect probe and a 495×310 section probe:
  admission id `02ccd4cec6efed8d717f383246ba6a6ffbca2eb61035f46f9bf8fa045a9c20ca`, product box
  500×390×300, candidate ceiling 1.30×.

Why 1600 Hz and not 1250 Hz: the owner accepts a roll-off to about 90° at the 900 Hz crossover to
match a 10–12 in woofer. Stored measurements of the installed 12-inch cone give V900 = 117–135°
(median 122°) and V1600 = 70–80°; its secant is −52 to −66 deg/oct. The nearest stored 500 mm
horns give V900 = 89–108° and V1600 = 58–60°. A 900 Hz V width near 90° is therefore both natural
for the mouth and a reasonable woofer match; the 60° one-angle target belongs above the knee.
Sources: `docs/evidence/home_goal_2026-12-08/README.md:13,23-31,70`,
`docs/evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md:63-73,90-97,134-159,375-394`,
`docs/evidence/home_goal_2026-12-08/woofer_secant.txt`, KH-046. The woofer match is report-only;
no v11 term scores it, and none was added.

KH-001 is scoped to Keele Bi-Radial preliminary sizing. It is not used to size these rolled or
section horns, and a bare `25000/(A·f)` mouth number is not a feasibility gate.

## 2. Throat cross-section at 15 mm — analytic and solver mesh

Analytic v1 section surface, 417×203 seed (width 417, height 203, depth 198, crown 20,
junction_power 32, throat_blend 20, driver 18 mm / 2°):

| plane | analytic radius (mm) | solver mesh, radial v7 (mm) | solver mesh, control v7 (mm) |
|---|---:|---:|---:|
| H | 20.20 | 20.20 | 20.19 |
| V | 18.93 | 18.93 | 18.92 |
| diagonal | 26.46 | 25.85 | 25.29 |

Rect v1 at the same station: H 18.85, V 18.69, diagonal about 18.7 mm; mesh and analytic agree.
The control and radial section surfaces are identical at z = 15 mm because the relief window is
zero there; the 0.56 mm diagonal spread between their meshes is faceting/sampling, not a geometry
difference. This is the first separation of analytic law from mesher artifact.

Cause of the diagonal bulge — parameter sweeps at z = 15 mm (417×203 base):

| change | H (mm) | V (mm) | diagonal (mm) |
|---|---:|---:|---:|
| junction_power 16 | 20.20 | 18.93 | 26.04 |
| junction_power 24 | 20.20 | 18.93 | 26.34 |
| junction_power 32 | 20.20 | 18.93 | 26.46 |
| junction_power 48 | 20.20 | 18.93 | 26.54 |
| crown 0 / 10 / 20 / 40 | 20.20 | 18.93 | 26.46 (all) |
| throat_blend 10 mm | 20.29 | 18.99 | 26.89 |
| throat_blend 15 mm | 20.29 | 18.99 | 26.89 |
| throat_blend 20 mm | 20.20 | 18.93 | 26.46 |
| throat_blend 30 mm | 19.34 | 18.73 | 22.67 |

Junction power 16 → 48 changes the diagonal by 0.50 mm (1.9%). Crown has no effect at this
station. The throat-blend length changes it by 4.2 mm (16%). Therefore the diagonal expansion
knob belongs on the throat-blend window, not on `junction_power`; the 16/24/32 power sweep is still
reported as a separate, small junction-shape effect.

## 3. Transverse area progression, first branch

Area is `0.5 ∫ rho² dφ` over the quarter, ×4, from the analytic surface at constant z; the first
forward crossing is used. Values past the mouth return are not reported (the first-crossing method
wraps to the rear body there).

| z (mm) | section radial v7 area (mm²) | rect control v7 area (mm²) | section / rect |
|---:|---:|---:|---:|
| 0 | 1017.9 | 1017.9 | 1.00 |
| 5 | 1051.4 | 1040.9 | 1.01 |
| 10 | 1228.3 | 1070.7 | 1.15 |
| 15 | 1509.7 | 1107.8 | 1.36 |
| 20 | 1659.5 | 1152.4 | 1.44 |
| 30 | 1939.7 | 1265.8 | 1.53 |
| 50 | 2859.4 | 1600.8 | 1.79 |
| 75 | 4546.3 | 2281.4 | 1.99 |
| 100 | 7340.2 | 3506.1 | 2.09 |

The section family expands the throat area much faster than the rect family; the diagonal is
already 1.31× the H radius at 15 mm. This is the geometric signature the section v3 diagnostic
must explain before any acoustic claim is made.

### Section v3 diagnostic — 495×310 crown seed, actual mesh

`tools/geometry/section_v3_diagnostics.py` (CPU, numpy + matplotlib) reports:
- z=15 mm analytic: H 19.886, V 19.141, diagonal 26.801 mm, area 1507.4 mm², perimeter 152.81 mm.
- z=15 mm solver mesh: H 19.881, V 19.136, diagonal 26.162 mm, area 1492.3 mm², perimeter 150.13 mm.
  The 0.64 mm diagonal gap (2.4 %) is mesher faceting, not an analytic difference.
- Analytic vs mesh inner surface: point error p50/p95/max 0.001/0.028/0.167 mm; normal p95/max
  5.22°/35.95°; signed radial bias 0.000 mm.
- Inner triangles: min angle min/p05 30.13°/45.39°, aspect p95/max 1.37/1.74.
- z=15 diagonal sweeps: junction_power 16/24/32/48 -> 26.269/26.635/26.811/26.973 mm; crown
  0/10/20/40 -> 26.812 mm (unchanged); throat_blend 10/15/20/30 -> 27.147/27.147/26.811/22.758 mm;
  diagonal_expansion 0/2/4/6/8 -> 26.811/27.098/27.384/27.671/27.958 mm.

The 417×203 neutral reproduces the earlier analytic values (H 20.20, V 18.93, D 26.46; junction
16/24/32/48 -> 26.04/26.34/26.46/26.54; blend 30 -> 22.67). The diagnostic also reports where the
mesh under-resolves the analytic V curvature; that is a mesh-fidelity flag, not a shape change.
The v3 focused suite passes 9/9; the earlier 0.04 mm diagonal mismatch was a diagnostic sampling
expectation, not a geometry change. The 4 mm diagonal overlay at the directed depth 235 has a
converged local transverse-area ripple of 1.3e-4 relative while the minimum wall radius is strictly
monotone; a 3.0 mm overlay is strictly area-monotone if a strict guard is later required. The 495
inner mouth is 494.999 mm overall, a 5.001 mm margin under the owner 500 mm limit.

## 4. Compact boxes and true neutral controls

Overall extents from the v1 kernels (inner + outer body), no mesher:

| box (inner mouth W×H×D) | section overall (mm) | rect overall (mm) |
|---|---|---|
| 420×240×230 | 420.0 × 240.0 × 230.0 | 420.0 × 240.0 × 230.1 |
| 470×270×255 | 470.0 × 270.0 × 255.0 | 470.0 × 270.0 × 255.1 |
| 495×310×280 | 495.0 × 310.0 × 280.0 | 495.0 × 310.0 × 280.1 |

All are under the 500 mm overall width limit. `shape_check` confirms:
- `probe_rect_compact_420x240`: 4455 / 6000 dofs, mouth 420×240, depth 233 mm, fits, round driver.
- `probe_section_compact_495x310`: 5892 dofs, mouth 495×310, depth 283 mm, fits, round driver.
  Owner amendment 2026-12-12: over 6000 dofs is not a problem; the new seeds use
  `dof_cap_screen: 10000`.

Rect v2 seed audit (kernel/family CPU at `epw 6`, dof estimate is the mesh-sizing chain, not a
solver mesh; every seed was then meshed with `tools/shape_check.py --save-mesh`):

| config | dofs_est | realized W×H×D (mm) | min wall gap (mm) | source tangent error |
|---|---:|---|---:|---:|
| `rect_v2_420x240_smooth` | 3071 | 420.0 × 240.0 × 230.1 | 12.10 | 3.9e-8 |
| `rect_v2_420x240_signed` | 3081 | 419.9 × 241.5 × 230.1 | 12.10 | 3.9e-8 |
| `rect_v2_420x240_signed_rev` | 3069 | 421.0 × 239.9 × 230.1 | 12.10 | 3.9e-8 |
| `rect_v2_470x270_depth_h085_v095` | 3640 | 470.0 × 270.0 × 228.1 | 11.96 | 4.3e-8 |
| `rect_v2_470x270_return220` | 3580 | 470.0 × 270.0 × 240.1 | 12.07 | 4.3e-8 |
| `rect_v2_470x270_return240` | 3625 | 470.0 × 270.0 × 240.1 | 12.01 | 4.3e-8 |
| `rect_v2_470x270_return270` | 3674 | 470.0 × 270.0 × 240.1 | 11.98 | 4.3e-8 |
| `rect_v2_470x270_signed` | 3697 | 469.8 × 274.8 × 240.1 | 11.98 | 4.3e-8 |
| `rect_v2_470x270_slow_expansion` | 3682 | 470.0 × 270.0 × 240.1 | 11.96 | 4.3e-8 |
| `rect_v2_470x270_wide_recovered` | 3611 | 469.4 × 269.6 × 240.1 | 11.87 | 4.3e-8 |
| `rect_v2_495x310_signed` | 4388 | 494.8 × 316.0 × 262.1 | 11.94 | 4.1e-8 |

The 495×310 signed seed stays under 500 mm realized width because its 8 mm H inward relief trims
the lip. All 11 build, fit the brief envelope, and match the round 18 mm / 2° driver. The return
220/240/270 trio is meshed at the same `n_s 128`; the 220 case is 6042 dofs, the 240 5653, the 270
4797. Owner amendment 2026-12-12: going over the old 6000 screen cap is not a problem, so the new
v2/v3 seeds use `dof_cap_screen: 10000` and the 220 return is not degraded to fit 6000.
The v2 smooth family reproduces the frozen v1 family exactly (`assert_array_equal` on inner and
outer), and `campaign_size_policy` passes all 11 configs.

True zero-relief controls:
- `rf__rect_control_v7` — mode `smooth`, all inward/axial amplitudes 0. This is the rect neutral.
- `rf__section_control_v7` — mode `smooth`, all amplitudes 0. This is the section neutral.
- `rf__rect_axial_v7` and `rf__section_axial_v7` contain 3/4 mm axial displacement and are NOT
  neutral controls. They are retained as axial-relief references only.

Approved visual parents `rf__rect_radial_v7` (inward H 3 / V 4 mm) and
`rf__rect_radial_strong_v7` (6 / 8 mm) are preserved. The recovered wide mechanism is
`rf__rect_radial_wide_v7` (12 / 16 mm). The 542×299 parents exceed the 500 mm overall-width limit
and remain reference-only; new development uses 420/470/495 mm boxes.

## 4b. Recovery of existing ES Spiral, Crowe Panel and Section Axial responses

The recovery lane scanned 1,612 `runs/*/run.json` files (1,523 with a resolved brief). Every
ES-spiral, Crowe-panel and section-axial hit is a v7 run on the 80×50 / 700 Hz room brief and the
600×480×480 envelope. None is comparable to the new v11 80×60 / 900 Hz / 500×390×300 brief; the new
brief had zero runs. Within that one v7 identity, descriptively: ES-spiral best J 15.69 (run
`20261116T001222Z-screen-b25d61`), Crowe-panel home 16.92 (`20261115T205453Z-screen-32f7c4`),
section-axial 17.40 (`20261116T015510Z-screen-e75ec8`), ES-600 replica 22.54
(`20261115T171150Z-screen-d66ffb`), wide radial 32.74 (`20261116T005943Z-screen-20db0d`, only two
rows). These are not a certified leaderboard: 11 runs carry 11 different `hornlab_search` SHAs, no
`score_id` is stored, and budgets range from 2 to 203 evaluations. Replay is deterministic (three
exact duplicate design/J pairs, 0.0 J spread), so a repeat is a cache hit, not a noise estimate.

Two consequences:
- The archived wide-radial geometry is 542×299×238. The rolled family hard-refuses actual extents
  over the brief's 500 mm `max_mouth_w_mm` even with `enforce:false`; the measured refusal is
  `max_mouth_w_mm 541.449 exceeds 500.0`. The new wide seed is therefore a **transplant of the
  mechanism** at 470×270, not a replay of the archival response. The old v7 comparison gave the
  wide radial a +2.98 J same-base negative (33.34 seed vs 30.36 neutral), but it is a two-row,
  unconverged, different-brief datum and is not a gate.
- The saved rolled recipes carry implementation digest `1879ad5a…`; the current digest is
  `9bab8261…`. No saved row may be called a replay. The recovery lane did not re-run any archive
  geometry under the new brief.

The only relevant acoustic warning remains the 80×50 / 500 mm home-goal set: V at 900 Hz is
89–108°, V above 1600 Hz is 53–56°, and loading Re(z) over 800–1100 Hz is 0.47–0.78. That supports
the 1600 Hz V anchor and the report-only 900 Hz woofer match; it does not predict the new boxes.

## 5. Renders and sections

Actual solver meshes, no GPU:
- `scratch/geom_review_2026-12-12/sheet_views.png` — 3/4, front and side views, nine variants.
- `scratch/geom_review_2026-12-12/sheet_rect_sections.png` — H/V centreline sections, rect family.
- `scratch/geom_review_2026-12-12/sheet_section_sections.png` — H/V centreline sections, section family.
- Per-variant `*_slice_H.png`, `*_slice_V.png` in the same folder.
Sections are cut 0.6 mm off the symmetry plane inside the air domain, 1:1 mm grid, model frame.

## 6. Research corrections carried into the new work

- ATH CORE is a published OS-SE recipe (`a(p)=5+35·sf(4,12,15,16,1,0.618,p)−15·cos¹⁰p`,
  `n(p)=6+1.5·cos²p`, `s(p)=0.6+0.23·cos²p`, Morph FixedPart 0 / Rate 3). The native OSSE family
  already implements the az-law; the rolled and section kernels do not. It is not faked in v2/v3;
  a CORE route needs native OSSE/R-OSSE or a new versioned kernel.
- AudioHorn publishes only "a slight, smooth constriction in the throat adapter"; the
  horizontal-specific attribution is unverified. The documented genuine H-restriction is the
  ATH/BLD law `a0(ψ)=8−35·cos⁴ψ`, with a measured H waist `r/r0=0.378` at 25.5 mm and total
  area/source 1.868. Any later restriction is labelled BLD-inspired and keeps a total-area guard.
- Crowe's public ES450 page gives external geometry and a 39 mm TAD-specific throat, not the
  section law. `_crowe_section_v2.py` is a genuine swept-panel mechanism driven by fitted ES600
  drawing meridians, not the original ES equation and not an ES450 reconstruction. Preserve the
  mechanism; report the input uncertainty.

### Throat pinch / loading constriction — white-paper read

AudioHorn publishes a “slight, smooth constriction in the throat adapter” and a “smooth pinch …
as if it were a 1 inch throat”, but gives no radius, area, length, station or H/V symmetry. Its
loading page says a longer, more constricted throat raises low-frequency loading and costs upper
resistance; it does not separate a local pinch from a longer throat. “ATH A-style” is not a
published ATH term. ATH’s documented post-driver constriction is the BLD signed-`a0(ψ)` law
(`a0(ψ)=8−35 cos⁴ψ`), a genuine H-plane waist to `r/r0=0.378` at z=25.5 mm while V opens and section
area/source reaches 1.868; ATH’s other loading route is the EXT longer throat, not a local pinch.
No peer-reviewed primary source isolating a local post-driver pinch as a loading law was found.

The repo’s measured evidence is a trade, not a free gain:
- Track C pinch (`KH-031`): Re(z) 1–2 kHz 0.86 → 1.55 (+2.5 dB), 2–4 kHz 1.07 → 0.90 (−0.9 dB),
  ripple 0.04 → 0.21, phase −16°; 8–12.7 kHz Re(z) unchanged while output drops 2.6 dB, so that
  band is a coverage effect, not loading.
- Deep H waist (`KH-025`, `KH-042`): 9.5–12 kHz cross-plane event; the late waist (z≈55 mm) avoids
  it, an early waist (z≈39 mm) does not.
- BLD/true-waist geometry (`GEOMETRY_ATLAS`): H can go far below r0 while total area stays at or
  above source; the landscape true waist keeps area/source ≥1.0. A sub-source-area pinch is a
  study hypothesis, not a documented loading law.

Plan: do not add a pinch to the 12-screen. Build a separate versioned overlay that reuses the
existing `_directional_throat_v5d.TrueWaist` kernel (H C2 descent/hold/recovery, V outward only,
source and return frozen) on the compact rect/section parent. Start with a matched neutral, a mild
and a stronger H waist, plus an area-kept arm, and read LFP20, Re(z) at 900/1250/1600/2000, the
1–2 kHz peak, the 2–4 kHz tilt, and the 8–12.7 kHz output. A pinch is only promoted if it raises
loading without collapsing the high band. The owner’s “A-style” wording should be treated as
“signed-`a0`/BLD-style or AudioHorn-style pinch” until disambiguated; no source uses “A-style.”

### Formula check — what the sources actually specify

| source | exact law / geometry | measured / derived progression | local constriction? | post-constriction |
|---|---|---|---|---|
| ATH BLD (R-OSSE signed `a0`) | `a0(ψ)=8−35 cos⁴ψ` (ψ=0 at H); `k=3, q=4.5, r=0.25, m=0.82, b=0.29, a=39.5°`, `r0=12.7` (CAD) | H radius 12.70 at z=0 → 4.80 at 25.5 → 5.10 at 30 → 7.31 at 40 → 11.98 at 50 → 19.29 at 60 mm. H wall angle −28.4° → 0° at the waist → +19.0° at 40 → +30.9° at 50 → +36.2° at 60. V expands 12.70 → 22.25 at 25.5 → 49.92 at 60; area/source 0.972–0.994 near the throat, then 1.868 at the waist. | yes, H meridian below source radius; total area stays ≥ source | smooth convex recovery; NO straight hold. H re-crosses r0 ≈52 mm and continues to the mouth. |
| JBL/Keele Bi-Radial (US4308932) | each pair `y=a+bx+cx^n`; circular throat → monotonically expanding connector → 18 mm gap slot → flared H/V pairs. Example: 80×36°, 780×780 mouth, L=815.1, throat 48.8, gap 18.0, gap at x=516, n_v=4.0/n_h=5.5, gap area ≈4.0× throat. | V pair: 18.0° at throat → 24.2° at gap → 39.3° at mouth. H pair is a surface of revolution, not an axial `y(x)` meridian; H radius vs z is not computable from the printed table. | no below-source-area pinch; the gap is a thin tall slot with monotone area | 299.1 mm of flared wall pairs to the mouth; no straight post-pinch cone |
| ATH CORE | OS-SE `a(p)=5+35·SF(4,12,15,16;1,0.618,p)−15 cos¹⁰p`, `n(p)=6+1.5 cos²p`, `s(p)=0.6+0.23 cos²p`, `s1=1.14, s2=0.025`, `Morph.FixedPart=0, Rate=3` | monotone radius: 25.00 at z=0 → 27.07 at 20 → 38.35 at 60 → 101.80 at 200 → 206.04 at 260 mm (base OS-SE; extension formula unpublished) | no | extended OS-SE throat + superelliptical termination; no local pinch |
| AudioHorn | prose only: “slight, smooth constriction in the throat adapter”, “smooth pinch … as if it were a 1 inch throat”, “throat diameter or pinch distance”; no radius, area, station or H/V law | not computable | claimed, not published | unknown |
| JBL Progressive Transition | “single mathematically-continuous surface … lack of a traditional diffraction slot”; proprietary vector splines | not published | no | continuous expansion to the square/rectangular mouth |

The owner’s “constrict → straight → wide mouth” is **not** a single law shared by these sources.
Only the first step is real, and only in BLD (and claimed by AudioHorn). The “straight” step is not
BLD (smooth convex recovery), not CORE (monotone hyperbolic expansion), not PT (continuous
surface), and not the JBL Bi-Radial (slot then flared wall pairs). The only published “straight”
feature is the ATH `Slot.Length` / `Throat.Ext.Length`, a **prepended straight/extended throat**,
not a post-pinch cone.

**Owner clarification (later 2026-12-12): the JBL/Keele bi-radial gap/slot is NOT the target.** The
target is the ATH/AudioHorn-style **gentle** throat constriction / pinch / ridge: smooth, understated,
with a long C2 transition. Past agents exaggerated this and produced a small dimple or mountain with
a poor transition; that is the failure mode to avoid. The JBL formula is boundary evidence, not the
design.

The design target is therefore:
1. **Primary — gentle H pinch** (BLD/AudioHorn-inspired): a parent-relative C2 contraction after the
   source matching region, mild depth, optional short hold, long smooth recovery into the parent
   mouth flare. Start at `waist_u` 0.88–0.92, `depth_frac` 0.08–0.15; medium 0.80/0.20. Do not copy
   BLD’s 0.378-r0 depth or its −27° source tangent into the real driver. H-only; a V pinch is a
   separate versioned mode (v5d V-outward-only is owner D-1).
2. **Separate control — ATH Slot/EXT-style throat extension**: a straight/conical section after the
   source, monotone area. This is a loading/length mechanism, not a pinch, and is not the JBL gap.
Test neutral, mild pinch, medium pinch, and extension-only; combine only if the mild/medium top view
is clean. The “straight” look should come from a short smooth hold plus the wide C2 merge, not from a
long constant-radius JBL slot. Report realized H min/z, H/V radius vs z, H/V wall angle vs z, area/A0,
A/A_hull and occlusion. The area guard is diagnostic: the measured BLD envelope is 0.972–0.994 A0
near the throat then 1.868 A0; a sub-source-area pinch is a study hypothesis, not a documented
loading law. A top view showing a dimple/mountain or a wall-angle kink is a refusal, not a tuning
result.

**Owner geometry rule for the pinch (2026-12-12).** The restriction must be a gentle throat
contraction that merges smoothly and widely into the mouth, like an ATH waveguide or AudioHorn
horn. It must not read as a local dimple, a small mountain, a triangle intruding into the throat,
or a sharply recovered waist. In the H-plane top view the wall must show a smooth contraction and a
smooth, wide merge; a short hold is optional, and the “straight” impression should come from that
short hold plus the wide merge, not from a long constant-radius JBL slot. The pilots therefore use
onset 0.02–0.06, waist station 0.08–0.15, hold 0.00–0.10, recovery 0.50–0.60 of the forward core,
crest radius 8–12 mm, and depth 0.10 (mild) / 0.20 (medium), i.e. waist ratios 0.90 / 0.80. Do not
jump to 0.65–0.70. The proof is an H-plane top-view section, a diagonal section and an
H-radius-vs-z table for every pilot; a second neck, re-entrant bump or wall-angle kink is a
refusal, not a tuning result. H-only for now; a vertical waistband is a separate versioned mode
(the v5d V-outward-only guard is owner D-1), not a flipped V sign.

**First pilot refusal (2026-12-12).** The first mild/medium arms mis-set the V5d
`g_dt5_waist_u` station to 0.88/0.80, putting the waist at z 140.4/127.8 mm, not at the throat. The
recovery then had only 7.5/15.1 mm, and the H wall angle dropped −5.30°/−4.13° inside the recovery
(a visible step/dimple); the absolute H minimum stayed 18.000 mm at z=0, so these were
parent-relative late-body dips, not throat pinches. Both were refused by the new H-angle guard.
The corrected arms use waist station 0.08–0.15, onset 0.02–0.06, hold 0.05–0.10, recovery
0.50–0.60, and depth 0.10/0.20; the re-run is pending. This is the refusal guard working, not a
tuning result. The extension-only arm is deferred because `throat_turn_deg` is not a prepended ATH
Slot/EXT section; a true extension needs a separate versioned law.

**Corrected early pilots (2026-12-12).** With `waist_u = 0.12` (station fraction), onset 0.04,
hold 0.08, recovery 0.55, crest 10 mm, shoulder 35°:
- Mild (depth 0.10): H minimum 17.157 mm at z=21.0 (H/r0 0.953, 0.843 mm below source), V 20.01 mm,
  A/A0 1.167 at the H minimum, area monotone and ≥ source.
- Medium (depth 0.20): H minimum 15.251 mm at z=21.0 (H/r0 0.847, 2.749 mm below source), V 21.01 mm,
  A/A0 1.128, area monotone and ≥ source.
- H recovery wall angle rises 0.2→21.6° (mild) / 0.3→21.6° (medium) with no drop through recovery.
  The top views show the intended gentle contraction → short hold → wide smooth merge; no step,
  dimple, second neck or re-entrant bump. The late 0.88/0.80 arms remain refused by the same guard.
- `shape_check`: neutral/mild/medium mesh at 4797/5491/5362 dofs, all fit, round 18 mm/2° coupling.
  The mesher warns that the outer wall clearance wants 2.452 mm (mild, 9/129 rings) / 2.205 mm
  (medium, 13/129 rings) but holds at 3.573 mm; the acoustic inner surface is unaffected. This is a
  shell/manufacturing note, not an acoustic shape defect.
The pinch kind is registered; the three-seed pilot is ready for the next GPU slot after the diverse
12-screen. No loading claim yet.

## 7. Queue / GPU state at the time of this note

- Rev 6.2 `rev6c` was resumed in the frozen `hornlab-runtime-rev6c`; its first job calls
  `gate.py wait-lock`, but that runtime copy predates the action and rejects it. The runner
  stopped; queue state is `running: q1c_wait_gpu`, no process, no `runs/.gpu.lock`.
- The main checkout `docs/evidence/campaign_rev6_2026-12-12/queue/gate.py` DOES have `wait-lock`.
  The runtime copy must not be edited. Resume rev6c either from the main checkout with the
  approved jobs or after a new runtime freeze decision; do not patch the frozen copy.
- The 12-screen queue `runs/nights/rev6_geom_screen_2026-12-12.yaml` is now running: wait-lock,
  identity, disk gates, then six rect v2 and six section v3 seed solves, then an end identity. The
  first rect seed is solving under the new brief. It uses `-m hornlab_search.cli run`, not the
  nonexistent `hornlab_search.__main__`.
- The old `g4_v2p_wall_seed` search was stopped by owner request: its best was still eval 0
  (J 0.68485) after 27 rows, i.e. no improvement over the seed. The whole rev6c queue was stopped
  with a `STOP` file so the remaining 15 same-family jobs (seedchecks and installed segment solves)
  do not run later. They are held, not deleted. The G4 process tree and its BEAT worker were the
  only processes killed; the machine-wide lock is absent.

## 8. Open items

- Rect v2: signed radial relief, independent H/V terminal returns, independent H/V depth,
  compact 420/470/495 seeds, 220/240/270 return variants, wide recovery. In progress.
- Section v3: junction-power 16/24/32 tests, diagonal-throat diagnosis, diagonal/transverse
  diagnostics, crown/return preservation. In progress.
- 12-solve screen: 6 rect + 6 section, true neutral controls, screen fidelity, promotion to CMA
  only after a verify repeat and balloon DI. Matrix not final.
- Acoustic results: none for the new boxes. The only relevant stored data are the 80×50/500 mm
  solves cited above, which warn that V at 900 is 89–108° and loading Re(z) is 0.47–0.78.

## 9. 2026-12-12 evening: CD pilot, proven roll baseline, roll CMA

### 9.1 12-screen closure

The `rev6_geom_screen_2026-12-12` queue finished: 16 jobs, 13 ok, 3 failed. The two
`section_v3_420x240_j24/j32` jobs failed with `ConnectionResetError: [WinError 10054]`
(worker transport, not a geometry refusal). The trailing `geom_identity_end` exited 75 with
no cause line; it is not a geometry result. Ten valid seeds (6 rect v2 + 4 section v3) are in
the table of section 7; the best new-family result is `section_v3_470x270_diag` J 43.30
(H/V 94.8/130.7 at 900, 88.7/95.6 at 1600, 52.5/37.0 at 8000), then 495 crown J 44.24
(93.2/126.5, 88.2/92.8, 46.5/34.7). Rect v2 remains J 88-115. The HF narrowing is real in
both new families.

### 9.2 CD wall-angle dose does not fix the HF

`cd_470x270_neutral` and `cd_470x270_dose` (+10 H / +6 V pre-roll wall-angle dose) were solved
seed-only at epw 12 under the current brief:

```text
cd_neutral       J 97.1593  9234 dof  H1600 129.3 V1600 96.0  H8000 42.9 V8000 37.8  LFP20 482 rez 0.87
cd_dose+10H/+6V  J 86.4590  9364 dof  H1600 124.7 V1600 95.5  H8000 46.5 V8000 35.5  LFP20 488 rez 0.82
```

The dose lifts H8 by only +3.6 deg relative to the comparable rect seed (44.8 -> 46.5) while
keeping the 1.6 kHz H width near 125 deg. It is not the HF mechanism and is not promoted.

### 9.3 The proven rolled ancestor holds the target

The fold study (2026-12-10) preserved a `fav008_roll_v2` parent, run `20261209T031550Z-screen-fd61c9`,
500 x 390 x 291.2 mm, that measured H 84.1 / 76.3 / 74.8 and V 84.5 / 52.8 / 54.6 at
900 / 2000 / 8000 Hz on the older 80x50 brief. Re-solving its best knobs and the v3 sibling on the
**current** 80 H x 60 V / 900 Hz brief at epw 12 (throat 1.786 mm) gives:

| config | J | dof | H900 | H1600 | H2000 | H8000 | V1600 | V2000 | V8000 | LFP20 | rez |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| roll_v2_500x390_80x60 | **3.59288** | 12446 | 84.0 | 85.5 | 76.3 | 74.8 | 56.9 | 52.8 | 54.7 | 553 | 0.961 |
| roll_v3_500x390_80x60 | 4.57262 | 12158 | 85.0 | 85.8 | 74.7 | 76.0 | 55.0 | 49.7 | 60.9 | 586 | 0.954 |

The v2 residual defects are small and specific: V 52.8 deg at 2.0 kHz and 50.3 deg at 3.76 kHz
against the 55-65 corridor, V 54.7 at 8 kHz (-0.3), H 74.8 at 8 kHz (-0.2), H 74.5 at 2.27 kHz
(-0.5), and constancy 1.196. H stays 75-85 across the band apart from those half-degree dips.
The v2 J is 12x lower than the best new section (3.59 vs 43.30) and its loading is the best in the
screen (rez 0.961). The fold-study status remains provisional and its old J is not comparable to
this J; the comparison here is a fresh solve under one brief.

Renders of the epw-12 mesh (saved by `shape_check`): `scratch/geom_review_2026-12-12/roll_v2_views.png`
and `roll_v2_throat.png`. The throat entry is a clean circular-to-rolled-rectangle transition at
1.79 mm local resolution; no jagged rim and no visible step. The four-view sheet shows the rolled
mouth/saddle body.

### 9.4 Targeted CMA launched

`examples/typologies/rolled_family_2026-12-12/roll_v2_80x60_cma32.yaml` (seed = the v2 best above)
frees eight narrow knobs: `g_rho_v_mm` 14-22, `g_join_h_mm` 168-182, `g_join_v_mm` 264-282,
`g_join_d_mm` 258-269, `g_h_entry_frac` 0.44-0.52, `g_h_exit_frac` 0.47-0.55,
`g_v_angle_deg` 44-53, `g_v_entry_frac` 0.49-0.55; sigma0 0.12, popsize 8, 32 valid evals,
max 96 attempts, epw 12. Preflight: 8 free dims, 24/24 geometry samples valid, 32 predicted valid.
Night: `runs/nights/rev6_roll_cma32_2026-12-12.yaml`, runner started 18:11 UTC. Target: flatten the
2.0/3.76 kHz V dips, lift H8 to >=75, keep the one constant angle per plane. No promotion and no
loading claim beyond the stored proxy.

## 10. 2026-12-12 owner follow-up: Roll V2 reference, HF diagnostic, hybrid screen

### 10.1 Permanent Roll V2 reference

The proven Roll V2 body is the 2026-12-09 `fav008_roll_v2` best design, design hash
`cc2df68522be`, run `20261209T031550Z-screen-fd61c9`. Re-solved under the current
80 H x 60 V / 900 Hz / 500 mm brief at epw 12 it is J 3.59288 (run
`20261212T180241Z-screen-be6e11`), 12,446 dofs, 500 x 390 x 294.2 mm, throat 1.786 mm,
LFP20 553.1 Hz, min Re(z) 0.961. The seed knobs are recorded in
`examples/typologies/rolled_family_2026-12-12/roll_v2_500x390_80x60.yaml`. This is a
permanent reference, not a new identity. Roll V3 (`roll_v3_500x390_80x60`, J 4.57262,
12,158 dofs) is retained as the upper-band vertical comparator (V8 60.9 vs 54.7).

### 10.2 Active Roll V2 CMA

`examples/typologies/rolled_family_2026-12-12/roll_v2_80x60_cma32.yaml` (8 narrow knobs,
sigma0 0.12, popsize 8, 32 valid evals) is running as run
`20261212T181331Z-screen-fe7b79`. At the time of writing it had 4 rows, best still the
seed J 3.59288. The target is the V 2.0/3.76 kHz dips (52.8/50.3 deg) and H8 74.8.
Do not rank the seed J against any different brief.

### 10.3 8-16 kHz diagnostic

`examples/briefs/home_goal_2026-12-08/home_two_way_80x60_xo900_w500_hf16k_diag_2026-12-12.yaml`
is a separate identity: same corridor extended to 16 kHz, 31-point 250-16000 Hz screen
grid, epw 6 (1.79 mm throat, the same resolution as the 8 kHz epw-12 baseline). Its J is
NOT comparable to the scored brief; use H/V, DI, lobes and loading only. Configs
`roll_v2_hf16k_diag` and `roll_v3_hf16k_diag` mesh at 12,446/12,158 dofs and are queued in
`runs/nights/rev6_hf16k_diag_2026-12-12.yaml` behind the CMA.

### 10.4 Hybrid diagnostic screen

Eight canonical records of the verified scratch inner surfaces are re-meshed at epw 16
(18.5k-20.6k nodes) under the current brief in
`examples/typologies/beak_hybrid_2026-12-12/`: k6_sweep45, k6_sweep35, k5_sweep45,
k5_sweep35, k6_sweep_deeper, native_k6_ref, graft_control, and the new
k6_sweep45_neutral (amp=0 matched throat-off, 18,846 dofs). The screen queue is
`runs/nights/rev6_hybrid_screen_2026-12-12.yaml`; it runs after the HF diagnostic.
Beak/sweep attribution is not claimed: the native/graft controls change width, sweep and
return together. The acoustic audit found the a0 law is a broad H-meridian constriction
(no area pinch; area ratio >= 1.012), eta=eta*r0 is a base-term identity not a section or
V-plane law, and the source collar turns 2 deg -> -12.5 deg within 6 mm (ring fit only).
Those are the risks the screen and the HF diagnostic test.

