# HornFab | Continuous directional sculpting corrective implementation brief

**Owner-directed engineering work package · 2026-11-28**  
**Audience:** Claude Opus / senior local geometry agent  
**Status:** implementation authorization for isolated geometry work and CPU mesh preflight; not a release to production search or a new GPU campaign.  
**Repository:** `C:\Users\hunte\Hrns\hornlab-search` (`llevaachingada/Hornfab`)

## 0. Mission, and the non-negotiable distinction

Implement a *continuous, directionally sculpted horn family* with a round compression-driver interface, a real optional directional contraction, and coherent longitudinal ridges/valleys and wall development extending through the intermediate flare toward the mouth. This is not a cosmetic change to a conventional horn. The inner acoustic wall must actually have this geometry, and the BEM mesh must faithfully retain it.

The owner is explicitly correcting the previous implementation's interpretation of “throat sculpt.” A short neck pinch that vanishes into an otherwise unchanged ordinary parent is a useful control, not the intended new family. Merely increasing `ts_fall_mm`, matching one hourglass section, adding a mouth pucker, or combining two existing postwarps is **not sufficient** to close this task. Demonstrate independent control of the throat waist, its recovery, the opposite wall, diagonal transitions and downstream directional flare. The exterior aperture may remain fixed in matched tests; the internal surface must not be fixed by construction beyond a tiny core.

**Execute the geometry implementation, tests and full-horn atlas in this task.** Do not stop after a research memo. If an architectural blocker prevents safe integration, implement an isolated, reproducible preview/mesh route and identify the remaining blocker. Do not launch a new optimizer run before owner review of the actual full-horn surfaces and completion of the numerical release criteria below.

## 1. Read the images first

### A. Owner's desired visual direction (new reference, highest priority)

![Owner's desired directional-sculpt reference](references/01_owner_target.png)

Observation from this particular front photograph, not an identified commercial CAD model:

- Rectangular, landscape mouth; broad upper and lower surfaces and triangular/curving sidewall transitions.
- The central white projected opening is approximately hourglass shaped: the left/right sides appear to intrude, producing a narrow horizontal waist while upper/lower lobes remain open.
- On each side the visible near-throat transition appears to continue as a longitudinal radial crest/valley toward the side of the mouth. Diagonal shading separates the main wall regions. The overall shape reads as one continuous directional surface, rather than an ordinary flare with a little deformed neck.
- The photo is the target for **surface development and visual continuity**, not a demand for a rectangular flange, orange trim, sharp crease, precise dimension, or exact proprietary replica. Curvature, true source-plane circle, and local physical intrusion cannot be established from this projection alone. The white opening is a projected silhouette, not necessarily a planar axial section. Do not identify the manufacturer from appearance or fabricate geometry measurements from lighting.
- Reproduce this type of geometric behavior in at least two full-depth examples: one rectangular/rounded rectangular aperture close to the visual reference; one integrated with HornFab's rounded/rolled lip geometry. Include both as original research shapes, not as claimed replicas.

### B. Existing implementation to learn from, not copy as final form

![Existing local first-70-mm mesh contact sheet](references/02_existing_pilot.png)

The existing sheet shows the first 70 mm only. It is useful for identifying the central waist, but cannot establish full-body geometry. `P20_h`, `PA20_h`, `X_bldlike_h`, `X_bldfit_h` show local horizontal intrusions. In the local audit, the opposite wall forms an outward bulb followed by an almost parallel segment, unlike the continuously opening opposite axis in BLD. The photograph above motivates a full-depth surface, not just more aggressive narrowing in this cropped sheet.

Do not use image synthesis for engineering validation. Render actual generated and meshed geometry. The new atlas must contain both photos as reference context, and label all simulated surfaces separately.

## 2. Current local truth to recheck before changing code

Last inspected local checkout: branch `hornfab-all-2026-11-18`, HEAD `ce140a67`. Work was ongoing and the November 28 anatomy folder was untracked at inspection. Treat these as a snapshot, not an assertion about today's HEAD. Read root `AGENTS.md`, `CLAUDE.md`, relevant skills and local lane/lock policies; record worktree status, exact commits, mesher/solver revisions and active jobs. Leave all other agents' changes and active work alone.

Read these files (and follow their linked evidence):

| Path | Why |
|---|---|
| `docs/research/typologies/sculpted_throat_2026-11-25/00_HANDOFF_2026-11-25.md` | Original intent, sources, multiple geometry hypotheses; this corrective brief supersedes its narrower implementation interpretation |
| `.../01_SOURCE_VERIFICATION.md`, `02_REFERENCE_AND_REPO_AUDIT.md`, `03_OPTIMIZER_RECOMMENDATION.md`, `04_SENIOR_INTEGRATION_REVIEW_2026-11-28.md` | Source verification, CAD parity, outdated recommendation, latest known integration status |
| `docs/evidence/throat_sculpting_2026-11-25/` | Actual CAD-derived sections, manifest, full pilot table/CSV, atlas; prefer completed table over stale narrative |
| `docs/evidence/throat_sculpt_anatomy_2026-11-28/README.md`, `throat_anatomy.json`, `throat_anatomy.png` | Important slot defect, opposing-wall bulb/stall, actual mesh views |
| `docs/knowledge/typologies/throat_sculpt.md` | Vocabulary and existing family contract |
| `hornlab_search/design/generators/_throat_sculpt_v1.py`, `throat_sculpt_family.py` | Existing versioned localized overlay; preserve |
| `tools/geometry/throat_sculpt_pilot.py`, `throat_sculpt_atlas.py`, `throat_sculpt_render.py`, `throat_sculpt_report.py`, `throat_sections.py`, `rosse_reference_fit.py` | Reuse real build/section/render/report paths; confirm current file names |
| `examples/typologies/throat_sculpt_2026-11-25/pilot_fav001.yaml`, `tests/test_throat_sculpt_geometry.py` | Actual bank and tests |
| `docs/research/typologies/FAV_SIDEWALL_RIDGE_BEAK_2026-11-28.md` | New full-body azimuth-dependent flare controls, separate from true pinch |
| `hornlab_search/design/generators/grid.py`, `profiles.py`, `throat_hv.py`, `cd_backbone_rows_family.py`, `mesh/build.py` | Native profiles, construction order, replay/digest issues; resolve actual locations |
| `docs/evidence/cd_backbone_hardening_2026-11-28/`, `docs/evidence/cd_backbone_geometry_check_2026-11-28/` | Slow-flare parents, geometry checks, replay hazards |

Relevant commits: `2ad05ba0` (sculpt work), `fae94e99` (sidewall features), `82c03055` (integration review), `ce140a67` (replay findings). Inspect actual history and any newer fixes. Do not overwrite historical reports or reuse their stale statuses as release authority.

### 2.1 What v1 actually does

`r(z,phi) = r_parent(z,phi) + r0 * w(z) * F(phi)` with `F=c2 cos(2phi)+c4 cos(4phi)+c6 cos(6phi)`. One common compact-support window rises then falls to zero, leaving the downstream analytic parent unchanged. This is a separable perturbation, not a joint profile law. Default rise 12 mm and fall 30 mm (42 mm total). The BLD-like arms end at 70 and 60 mm respectively. Resampling means even an unchanged analytic parent need not be a bit-identical downstream mesh.

The slot delays excess flare past the source cone until D and forces recovery by `max(D)+span`; it is not a physical below-radius contraction. Default recovery span 40 mm. The `area` flag preserves the pre-sculpt, potentially already slotted area, not an independently designed expansion law. The positive and negative cos2 contributions are coupled, which causes the undesired opposing-wall bulge/stall in the tested examples. Matching the source circle/tangent and a single waist is insufficient.

### 2.2 Confirmed slot defect

At `phi=pi/2`, floating-point `cos(phi)` is tiny but nonzero. `D<=0` skips only exact zero. For `D -> 0+`, the current quintic map does not approach the identity; its initial derivative is still zero. Thus H-only slots unintentionally delay the V wall. Local measured inward V displacement: S_h10 1.98 mm, S_h20 2.71 mm, combined case 1.94 mm. Correcting the epsilon comparison alone leaves a discontinuous parameter response. This is a **versioned correction**, not a silent change to historical v1.

### 2.3 Completed acoustic pilot (not a family-wide negative result)

BEAT CPU, 18 solved incl. 2 controls, single FAV-001 parent, ideal source, historical 700 Hz v11 brief, up to 8 kHz. S_v20 refused due to triangles on the symmetry plane. Epw9 and 12 kHz diagnostics were not completed at inspection. All 16 sculpt cases lose to both controls by more than the original 0.02 J pilot threshold; no CMA release. That threshold is an experiment-specific decision rule, not a proven numerical uncertainty bound.

| Case | J v11 | H/V at 8 kHz | Notes |
|---|---:|---|---|
| B0_parent | 4.9939 | 69/57° | archived parent |
| B0s_station | 5.0044 | 69/57° | station control |
| S_h10 | 6.0502 | 79/59° | V fell to 48° at 6.3 kHz; confounded slot |
| S_h20 | 7.3585 | 86/71° | confounded slot |
| P10_h | 8.0511 | 91/43° | mild pinch changes HF strongly |
| PA20_h | 11.6137 | 80/30° | area-preserved arm |
| P20_h | 14.0749 | 76/29° | localized radial-only arm |
| X_bldfit_h | 16.4040 | 53/28° | isolated cross-section fit, NOT native BLD |
| X_bldlike_h | 17.2567 | 50/30° | localized BLD-inspired pinch |

Retain failures and raw data. The negative outcome supports rejecting these specific constructions/parent combinations, not rejecting continuous directional profiles. Correct the status docs with dated append-only notes or coordinated edits; explicitly label slot arms confounded. The high-frequency directivity movement is evidence of parameter authority, not evidence of an acoustic improvement.

## 3. Scientific reference baseline: reproduce the real mechanism before inventing one

### 3.1 ATH ST260-BLD: exact reference lane

Local CAD: `reference/ath_st260_bld/` (git ignored; verify exists and inspect manifest). Original archives and forum links in source register. Local STEP/STL study reports 0.016 mm RMS between CAD-derived wall samples and ~0.082 mm RMS / 0.39 mm max between analytic recipe and STL for z=0–50 mm. Recheck the exact extraction/branch and residual definition. The transcribed, locally CAD-checked recipe is:

```ini
R-OSSE = {
  R = 130
  r0 = 12.7
  a0 = 8 - 35*sin(p)^4
  a = 39.5
  k = 3
  r = 0.25
  b = 0.29
  m = 0.82
  q = 4.5
}
```

`a0` is degrees; azimuth p is according to ATH's expression convention (verify). V is the constricted plane in native orientation, H opens. Do not rotate until native reference parity is established. The signed angle ranges +8 to -27 degrees. A true below-radius contraction is inherent in the profile law. The source circle is round; its tangent is direction dependent. The local CAD evidence establishes a near-constant area early on, not constant area throughout.

| z mm | rH mm | r45 mm | rV mm | area/source |
|---:|---:|---:|---:|---:|
| 0 | 12.70 | 12.70 | 12.70 | 0.994 |
| 5 | 13.69 | 12.93 | 10.13 | 0.972 |
| 10 | 15.13 | 13.54 | 8.02 | 1.024 |
| 15 | 17.02 | 14.70 | 6.36 | 1.179 |
| 20 | 19.29 | 16.36 | 5.24 | 1.439 |
| 25.5 | 22.25 | 18.70 | 4.80 | 1.868 |
| 30 | 25.01 | 21.00 | 5.10 | 2.352 |
| 40 | 31.90 | 26.99 | 7.31 | 3.888 |
| 50 | 40.23 | 34.59 | 11.98 | 6.420 |
| 60 | 49.92 | 43.68 | 19.29 | 10.34 |

Native CAD depth about 108.3 mm, source radius 12.7 mm, waist 4.8 mm (0.378 r0) at 25.5 mm (~1 throat diameter), returns above r0 at ~52 mm (~2.05 diameters). A/Aconvex_hull minimum ~0.876; axial source-disk occlusion ~21%, local audit. The opposite meridian expands throughout; it is not a compensating temporary bulb. The Fourier result at one z is insufficient to capture this development. Use the entire section history and compare coefficients *as functions of z*.

For a geometrically scaled 36 mm reference only: waist ~36.1 mm downstream, recross ~73.7 mm, depth ~153.5 mm. This is a diagnostic prior, not an acoustic optimum and not a real HF1440 interface. Do not confuse r=R parameter with physical aperture or force this scaled geometry into every parent. Preserve native CAD orientation, dimensions and license; reference downloads remain local-only unless redistribution rights are established. A commercial use decision requires separate review.

### 3.2 Separate mechanisms, not interchangeable names

- **Native angular signed flare:** BLD; true contraction can occur in one direction, continuous profile law through the body. Native tangent is not necessarily appropriate for a real compression driver.
- **Circumferential flare onset:** different axial delay around the perimeter, as in relevant JBL patent figures and ATH forum experiments. Can create longitudinal ridges without true contraction. A short pipe alone is not proof of wavefront control.
- **Continuous angular flare variation:** ATH CORE varies coverage/shape parameters with azimuth. Local `g_sr_*` adds angle lobes around H-controlling sidewalls; valuable independent downstream control. Not by itself a true throat pinch.
- **Independent meridian loft:** Bezzola patent's smooth profiles in several angular planes; alternative to OSSE-only parameterization. The surface interpolation, not merely the three curves, must be smooth and valid.
- **AudioHorn X/MX:** visual and commercial-performance reference; proprietary exact contours unknown, manufacturer claims not independent evidence. A modular throat is possible if matched coherently to the body. Do not claim reproduction or equal acoustics.

### 3.3 Driver/source contract

Historical FAV-001 reference uses r0=18.0 mm and 2° source tangent. HF1440's published throat diameter is 35.8 mm and exit described as Combined Exit, not a measured scalar 2° tangent. Preserve historical source identity for matched comparison; do not silently replace with 17.9 mm or assert 2° is exact driver geometry. A separate real-fit/source sensitivity study may use measured driver CAD or exit data. Keep native BLD reference and driver-matched production hypotheses in distinct cohorts. Do not infer acoustic performance or distortion from geometric constriction or the ideal uniform piston alone.

## 4. Implementation architecture: two tracks, with a preferred route

Working name `directional_sculpt_v2` is proposed, not a pre-existing identifier. Choose a versioned family/kernel name consistent with current repo conventions. Preserve v1 unchanged. Implement the reference-faithful native direction-dependent profile track first. Implement a bounded freeform/area-shape track as a comparison if native parameters cannot express the required surface. Do not build a giant master typology or optimize dozens of knobs before shape proof.

### Track A (preferred): continuous meridians with a compatible driver interface

1. Generate dense H/V/diagonal and intermediate azimuth meridians from the actual native OSSE/R-OSSE or backbone profile functions. Expose independent azimuth-dependent effective flare angles and shape/acceleration controls. Keep consistent coordinate/sign conventions. Reference lane must support signed `a0` directly and native reference reconstruction without forced positive tangent.
2. For the driver-matched lane, distinguish physical entry tangent from the downstream effective profile. One candidate is a short C2 Hermite transition: match circle, derivative `tan(a_entry)` and declared entrance curvature at z=0; match the target native directional profile's value, slope and curvature at z=z_join. Select the join and effective profile so the waist is retained downstream. Refuse overshoot/negative radius/self-intersection; a quintic alone is not proof of monotonicity or acceptable curvature. Try other smooth transition formulations if they better preserve shape. Do not introduce an arbitrary long straight pipe to hide the tangent mismatch.
3. Jointly resolve intermediate and body flare. Allow H, V and diagonal flare acceleration and recovery to differ; do not multiply all angular shape by a common compact-support envelope. Avoid a compensating opposite-wall bulge that then stalls. Distinguish real below-radius waist from wall displacement relative to parent.
4. Incorporate existing `g_sr_deg`, `g_sr_width_deg`, `g_sr_spacing_deg`, `g_sr_n` behavior or equivalent smooth angular lobes at the *profile generation* stage, not as a mandatory second postwarp. Keep sidewall ridges, diagonal angle variation, beak and lip wrap separately identifiable. New family need not use every knob. Do not add mouth beaks in the first matched mechanism comparisons.
5. Specify order: physical interface -> continuous forward acoustic wall -> mouth contour/morph -> lip/return -> shell. If morphing/return overwrites the intended directional feature, fix composition and prove on actual sections. A rolled lip may not be single-valued r(z); apply forward-profile law only on its valid branch and construct return separately. Preserve smooth tangent/curvature at the join as appropriate. A true below-radius inward wall is legal, but source cap, exterior and rear flange must not be mistaken for inner wall.

### Track B: axial area + angular-shape field (fallback/comparison, original hypothesis)

Define `s=z/L_core` and an independently varying even-harmonic field:

```
F(z,phi) = sum(c_2k(z) * cos(2k*phi), k=1..3)  # add higher orders only when justified
r(z,phi) = sqrt(2*A(z) / integral_0^2pi exp(2*F(z,t)) dt) * exp(F(z,phi))
```

This follows from `A=1/2 integral r^2 dphi` for a positive star-shaped section. Use stable quadrature/normalization and verify convergence. `A(z)` and angular coefficients jointly describe the passage; this is not a validated published commercial design equation. It cannot represent a non-star-shaped cross-section with multi-valued radii; detect that condition and switch to a suitable parametric loft if needed.

- Represent coefficient histories with bounded smooth splines or piecewise quintic profiles. Allow the twofold term to create the waist and decay on its own schedule while the fourfold term grows/decays on another schedule. Add sixth order only if useful. A global field can remain nonzero at the mouth if the desired boundary calls for it. No universal mandatory zero at an early station.
- Enforce `F(0,phi)=0`, and for an isotropic entry tangent `dF/dz(0,phi)=0`, plus area derivative consistent with `A'(0)=2*pi*r0*tan(a_entry)`. Match curvature when required by the chosen interface contract. Native signed-tangent reference is a separate lane and need not meet this isotropic derivative restriction.
- Parameterize area growth separately, starting with smooth positive or near-monotonic growth. Permit the measured BLD-like small initial area reduction as a deliberate hypothesis rather than a silent general prohibition. Never impose local monotonic r on every direction. Track area minima/derivative and contraction severity; avoid uncontrolled cavity or global choke. Area normalization does not establish acoustic impedance or safety.
- If starting from a noncircular parent, represent its angular field and area consistently; neutral must reproduce the parent under the same stations or explicitly quantify conversion error. Avoid silently replacing a superellipse with a truncated Fourier approximation. For fixed-mouth controls, constrain boundary values/derivatives and allow internal coefficients to differ until the downstream blend. For joint-body variants allow aperture and depth to vary in a separately labeled cohort.

### 4.1 Corrected slot track (independent of extended-flare design)

A correct map must be monotone, satisfy `m(z,0)=z`, and tend uniformly in value to identity as D approaches zero. For D>0 it may satisfy `m=0` until D, `m=z` at/after recovery, C2 joins in z and a bounded physical wall curvature. Exact delay implies a zero derivative in the held zone; do not falsely promise uniform convergence of m' at z=0 as D tends to zero. Test continuity of the *physical surface* and relevant derivatives as well.

One concrete candidate (not mandatory): set `a=min(kD,(R-D)/2)`, where k>0, R>D and a>0. Let `S(t)=6t^5-15t^4+10t^3` on [0,1], clipped outside, and `G(t)=integral_0^t S(u) du` inside [0,1]. For `x=z-D`, define:

```
x <= 0: m=0
0 < x < a: m=a*G(x/a)
x >= a until R: m=x-a/2 + (D+a/2)*S((x-a)/(R-D-a))
z >= R: m=z
D == 0: m=z
```

With positive denominators, derivatives are nonnegative; onset and recovery join with the required first/second derivatives in z. The correction vanishes in value as D->0. Validate physical wall behavior, particularly as D becomes small; if numerically stiff or shape-poor, use a better monotone remap. Canonicalize analytically zero angular factors to zero; test a near-zero sweep, not just one epsilon. Keep a distinct version identity and don't reinterpret old solves.

## 5. Small parameter set and deliberate shape variation

Begin with physical parameters, not a large rectangular search box. Use normalized axial distances in throat diameters and forward-core fractions; save resolved mm and actual attained values. Peak bump parameter is not the physical waist location. Suggested initial anchors below are engineering hypotheses, not universal admissibility limits.

| Control | Initial anchors / intent |
|---|---|
| Minimum pinched radius / r0 | 1.0, 0.9, 0.8, 0.65, 0.55; native 0.378 reference only until warranted |
| Actual waist location | 0.5, 1.0, 1.5 throat diameters |
| Return above r0 | ~1.5–3 throat diameters; reference ~2.05; separate from return to parent |
| Driver matching transition | short, ~0.1–0.5 diameter as starting bracket, vary with curvature; test zero/native separately |
| Extended sculpt/flare influence | medium and long, e.g. 0.4/0.65/0.85 of forward-core depth; verify actual displacement rather than input label |
| Opposite-plane growth | independent early/mid flare rate, avoid artificial stalling in BLD-like arm |
| Angular shape | independent c2/c4 histories or signed-angle + diagonal flare controls; no forced fixed ratio |
| Area law | matched-parent area control vs independent growth; log actual minima and recovery |
| Mouth | fixed boundary in matched lane; joint H/V aperture and depth only in exploratory lane |
| Ridge strength/width | zero plus mild and strong smooth angle lobes, aligned with local sidewall experiments |

For compact reference lane use AudioHorn X34 / X40 published nominal external envelopes approximately 339×211×207 mm and 408×248×230 mm (verify current table), 1.4/1.5-inch context, not acoustic aperture dimensions. Do not claim matching the published envelope implies matching coverage or crossover. Distinguish aperture, outer flange and shell. Wider/larger HornFab parents remain valid research controls; packaging constraints are report-only in discovery subject to current physical/hardware guards.

## 6. Required deterministic geometry bank (CPU geometry first)

Create a minimum 14 actual, materially distinct variants; add more if needed to compare both mechanisms and scales. Each row must have resolved parameters, actual measured geometry, status, hashes and rendered full surface. If a row is invalid, retain the failure record and replace with a feasible neighboring design so the review still contains a useful diversity set. This is not 14 independent optimizations.

| ID | Case | Required distinction |
|---|---|---|
| R0 | FAV-001 archived neutral | existing physical control; separate station-matched neutral |
| R1 | existing `X_bldfit_h` or `X_bldlike_h` | negative localized control; v1 unchanged |
| R2 | native BLD CAD-matched orientation | original 25.4 mm source, no driver matching imposed |
| R3 | geometric 36 mm BLD reference | scale full geometry, reference only |
| R4 | 36 mm driver-matched BLD, H pinch | preserve continuous profile, not compact fit |
| R5 | R4 rotated to V | orientation/sign and 90° geometry check |
| E1 | mild extended H contraction | 0.9-ish waist, medium body authority |
| E2 | moderate extended H contraction | 0.8-ish, same mouth and depth as E1 |
| E3 | long blended H contraction | comparable waist to E2, extended independent body development |
| E4 | E3 with altered diagonal development | independent c4/diagonal flare, not a duplicate of E3 |
| E5 | photo-inspired rounded rectangular horn | pronounced continuous sidewall crest/valley into broad flare; fixed mouth control |
| E6 | photo-inspired rolled-lip horn | same overall mechanism with coherent rounded termination |
| E7 | corrected directional slot / fourfold onset | no true pinch required, check isolated axis plus fourfold arm |
| E8 | extended pinch + existing sidewall angle lobes | independently variable body feature with matched no-ridge control |
| C1 | X34-size original hypothesis | compact envelope, not commercial replica |
| C2 | X40-size original hypothesis | larger compact envelope |

For E1–E4, at least one neutral and pair of variants must have equal aperture/depth/interface, and at least one pair must have nearly equal achieved waist (proposed ±0.03 r0) but visibly/numerically different midbody development. Include a slow-flare backbone parent in addition to the already-CD FAV-001. Use a verified reproducible keeper; do not silently choose a nonreplayable historical seed. If the original parent has excellent HF coverage already, a different parent may be a better diagnostic. No score-based preselection of the geometry atlas; retain diversity.

## 7. Geometry truth: reports and measurable acceptance criteria

### 7.1 Mandatory deliverable: full-horn atlas

Use actual solver-bound inner-wall meshes and matching analytic surfaces. Same scale/camera within each matched group, fixed axis labels, consistent lighting/material; no arbitrary camera autozoom. Include a 36 mm scale reference in adapted cases and 25.4 mm in native. Full depth, not just the first 70 mm.

For each candidate show:

- Orthographic front looking down axis with the source disk outline and projected occlusion; remove the source cap from the wall-only visualization. Separate image with source tag shown.
- 3/4 front oblique and rear, side and top, with neutral matte shading and a second curvature/deviation-colored view. Use a fixed light to expose longitudinal crests and valleys.
- H, V, 45° longitudinal sections with control overlays, plus 22.5/67.5° where useful. Show wall radius, slope, curvature vs axial distance.
- Axial sections at z/d = 0, 0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 3, and s = 0.25, 0.5, 0.75, 0.9, 1 where valid, including actual waist/recovery positions. Label physical mm. Separate rolled-lip branches and avoid false cap intersections.
- 2D unwrapped heatmap of signed radial deviation from matched parent vs z and azimuth, plus angular coefficients and actual area history. Also show a neutral vs variant surface overlay at mid-depth.

Explicitly put owner photo and existing cropped pilot alongside E5/E6 **full-horn** views. Explain differences; no claim of source identity. Save PNG/SVG plus a machine-readable case manifest and raw axial/azimuth sample arrays. Include at least one unclipped full-depth common-scale plate comparing localized v1 versus extended v2 on the same parent.

### 7.2 Required numerical descriptors

On the forward branch, sample matched z planes and 360+ azimuths when practical (check convergence); distinguish angular sampling vs actual mesh resolution. Record source r0, min r/r0, direction and position of waist, re-crossing z/r0 or z/d, fraction occluded by axial wall projection, min opposing-wall chord, H/V bbox vs centerline waist, area/area0, area derivative, contour convexity A/Ahull, minimum shell clearance, source-tangent error, directional radii/slopes/curvature, and Fourier coefficients normalized consistently vs z. Define each in units and preserve sign. Include a star-shapedness test; reject ambiguous first-hit extractions rather than treating exterior or cap as the wall.

Use a matched control `r_ref(z,phi)` on the same valid coordinate domain and define `delta=r-r_ref`; report per-section RMS, max |delta|, normalized RMS relative to local parent radius, and azimuth of extrema. Compute both dimensional displacement and relative displacement to avoid a large parent hiding a meaningful feature. Show downstream coefficient/angle changes as well; a simple difference in mouth dimensions alone must not count as extended sculpting.

**Proposed project-specific visual geometry gates** (not acoustic laws):

- For E3/E5/E6 and other designated long-sculpt examples, demonstrate a connected directional shape departure through midbody, not just at one stray station. In the forward core, the signed structure should be measurable around 0.4–0.7 L (and toward 0.8–0.9 L for the long arm), and visible in actual meshes. As an initial measurable check, require a coherent directional displacement of at least max(1 mm, 3× measured surface error) at several contiguous sections covering ~0.2 L within 0.4–0.8 L; alternatively document an equivalent directional slope/curvature feature if radius residual is not the appropriate descriptor. These are suggested engineering atlas gates, refine with explicit owner rationale if mismatched to the intended geometry. Exact recovery to a fixed boundary at the mouth is allowed.
- On designated BLD-like cases, opposite meridian should expand continuously through the intended opening region without the v1 artificial bulb/stall, unless a distinct intentional alternative is labeled. Show signed slope and compare with native BLD; do not enforce a universal no-stall law for all horn families.
- Native BLD: reproduce the earlier z=0–50 mm parity at comparable sampling/tessellation, report full forward-core and lip error separately. Target ~0.1 mm RMS and ~0.5 mm max on the previously verified region as a reproduction check, not a new claim that full-depth CAD already matches. If unable, report failure and fix before calling an adaptation BLD-derived. Measure waist and area progression against local CAD. Scale comparison coordinates consistently.
- Driver-matched arms: exact generator source circle and agreed tangent within numerical precision; verify emitted mesh against specified chord/tangent tolerance. Real driver geometry remains unverified. Avoid hardcoding a source tangent that mutates native reference.
- No invalid acoustic wall, shell penetration, reversed normals, non-manifold edges, unintended symmetry-plane elements, missing source tag, nonpositive passage or mislabelled cap. Honor repo hardware and topology policies.

### 7.3 Mesh fidelity and stationing

The earlier v1 used 3 mm core stations and piecewise linear edges, resulting in measurable stair steps in wall angle. Dense analytic sampling alone does not make the actual surface smooth. Separate (i) mathematical model, (ii) emitted row interpolation/CAD fit, (iii) triangulation and (iv) solver convergence. Audit whether the mesher approximates a B-spline or interpolates rows. A higher triangle count cannot repair an upstream fit error.

Use shared consistent angular/axial topology with adaptive station concentration where curvature or waist changes rapidly; ensure angular ridges are actually resolved (verify Gaussian width conventions and use multiple independent samples across the feature). Compare nested axial and angular resolutions, and compare analytic vs emitted point grid vs inner-wall mesh. Use explicit max and RMS radius/surface error, curvature and achieved waist residuals, and check error against feature amplitude. Start with a proposed target of <0.25 mm local surface error and <5% of intended feature amplitude where achievable; report actual numerical resolution and relax only with documented justification. Avoid conflating mesh error with CAD fit error. For narrow waists, require several elements across the passage and local geometric curvature, not only a wavelength heuristic. Record mesh counts, source tags and failed guard reasons. Run full-mesh preflight without an acoustic solve first.

## 8. Required regression tests and release boundaries

- Frozen v1 results replay under their historical identity when their original path is available; no silent changes. New family neutral path should exactly preserve an intended parent where feasible; otherwise quantify stationing conversion with neutral mesh control and distinguish it by version.
- Native BLD source and cross-section parity; rotated version exchanges H/V without changing area, equivalent to rotating actual geometry. Fourfold symmetry as applicable; diagonal interpolation smooth.
- True pinch test on actual inner wall; slot-only does not imply pinch. Occlusion silhouette vs true section extraction, excluding caps.
- Driver match test: circle, slope/curvature and attachment; ensure feature survives the transition and later mouth morph.
- Slot test: H-only leaves V analytic meridian untouched (mesh tolerance checked separately), vice versa; zero and near-zero sweep D=0, 1e-12, 1e-9, 1e-6, 1e-3, 0.1 mm; continuity, bounded curvature, monotone map and C2 joins. Probe intermediate azimuths and opposite-plane effects after any *deliberate* area normalization. Isolate pure slot from coupled operators.
- Independent-control tests: changing waist changes actual min radius; changing recovery modifies axial shape; changing diagonal changes diagonal beyond numerical noise without unintended source-plane effects; changing body coefficient modifies midbody even when waist and mouth fixed; neutral sidewall features unchanged. Report sensitivity matrix and inactive/coupled knobs, do not expose dead parameters to optimizer.
- Full surface quality tests, station and angular convergence, deterministic serialization, geometry identity, preview/mesh route parity, search preflight compatibility where safe. Test invalid-domain refusals and informative failure labels.

### 8.1 Digest / registration blocker (do not handwave)

At inspected HEAD, `rows_bb_v1` historical recipes were refused because their saved implementation digests (`344c386e...`) no longer match current (`d6fb8c3a...`); an earlier digest was `3ce85c42...`. The current scheme hashes whole dispatch files including `grid.py`, so new registration can invalidate unrelated saved designs. `throat_sculpt_v1` dispatch registration exists only as `dispatch_registration.patch` (0 of 14 entries registered at the reviewed state). Recheck newer fixes before doing anything. Do not blindly apply that patch or weaken digest checks. Coordinate with integrator to define versioned transitive semantic dependencies, freeze historical kernels/recipes, or use an explicit replay shim with verified geometry/mesh parity. Do not bless a changed geometry under old solve/cache identities. If safe CLI registration is blocked, keep the new isolated preview/mesh path reproducible and report exact blocker; do not mark production integration done. Preserve raw responses and score identities. Do not force-push, reset, clean or delete worktrees, or publish licensed CAD.

## 9. Acoustic validation (only after geometry review)

First report the geometry atlas and evidence to the owner. No large CMA/BO or new GPU queue before acceptance. Propose a small matched diagnostic set, not a broad hyperparameter sweep. Suggested first group 6–10 cases including neutral, station neutral, local v1 control, corrected mild slot, extended mild pinch, longer same-waist pinch, photo-inspired shape, and alternate-parent control/candidate. Native BLD is a separate 1-inch benchmark or scale-appropriate ideal-source comparison. Full BLD measurements, if recovered, use their own documented driver/fixture.

- Match aperture/depth, mounting, source, frequency grid, observation method, scoring identity and solver settings across control/candidate comparisons. If mouth/depth are optimized jointly use a separate cohort. Save complex raw results and relevant metadata. Use the historical v11 brief only for comparable deltas; also report raw independent physical metrics so a scalar score cannot hide lobe or loading issues. No production scoring changes.
- Start in the historical 700 Hz–8 kHz comparison region (include appropriate lower-frequency loading diagnostic), then 12 kHz on shortlisted arms and 16 kHz high-fidelity finalists. Denser solved frequency grid around sharp features; interpolation cannot recover missing resonances. Match frequencies across mesh levels. Converge mesh and angular resolution independently; e.g. existing 6 vs 9 EPW diagnostic then finer if needed, with local throat feature refinement. Establish numerical floor from actual convergence and paired station controls, not a universal 0.02 J.
- Save H/V/diagonal and full-sphere polars, first-crossing main-lobe widths, detached lobes, off-axis hot spots, full-sphere DI and DI roughness, angular spectral distortion/pattern correlation, listening-window/absolute and normalized transfer, complex throat impedance, loading onset, raw pressure/velocity if supported. Include full angular samples and absolute normalization/source convention. No claim of CTA compliance for a bare horn.
- Inspect local sound field near waist and recovery, standing-wave/reflection signatures, group delay with consistent phase/reference, and the new additive loading/driver/reflection diagnostics (commit `f051fcaa`, inspect applicability and limitations). If using `(Z-Zref)/(Z+Zref)` report characteristic impedance, volume vs particle-velocity convention, plane-mode validity and reference plane. This is a one-port diagnostic, not a spatial map of every internal reflection. Don't confuse room first reflections with internal horn reflections.
- At 36 mm, first nonaxisymmetric rigid circular duct cut-on estimate ~5.6 kHz (not exact for expanding horn or proof of excitation). Strong non-axisymmetric shaping couples modes; higher-frequency behavior can depend on actual exit velocity and driver phase plug. Ideal-source BEM establishes relative geometry behavior only. Later source sensitivity/measurement needed; no linear BEM claim about nonlinear distortion, compression, maximum SPL or safe crossover.
- Judge candidates on balanced loading, clean H/V/diagonal pattern, broadband smoothness and numerical confidence. A visually convincing candidate can fail acoustically and vice versa. Do not overrule the geometry goal to win J before testing the intended surface. Preserve negative data. If all extended arms fail after correct modeling, report that honestly and recommend a bounded next hypothesis, not a wider automatic search.

Only after a promising matched pilot and successful replay/CLI integration: propose a 4–6 active dimension search, with sensitivity-based ranges, short matched starts and owner-approved compute budget. Do not expose a high-dimensional freeform optimizer or resume a historical run under new geometry identity.

## 10. Outputs and definition of done

Use existing repo conventions, avoid duplicating research-library hierarchy. Suggested `docs/evidence/directional_sculpt_v2_2026-11-28/` and versioned generator/configs/tests. If folder naming differs, record exact actual paths. Deliver:

1. `DESIGN_DECISION.md`: short evidence table contrasting compact overlay vs native profile vs alternative field; why the chosen construction matches the desired surface and where uncertain. Record exact source and local repo state.
2. Implemented versioned code + tests + reproducible example configs; exact run commands and status of dispatch integration. Not just pseudocode.
3. `GEOMETRY_ATLAS.md` and full-horn visual contact sheets; original reference photos alongside results, measured diagnostic tables, full forward-body overlays; at least 14 materially different built geometry cases or explicit failures/replacements.
4. `geometry_manifest.json`/CSV + section arrays, geometry/mesh hashes, generator/mesher revisions, actual dimensions and diagnostics, refusal reasons. Archive raw evidence not just scores.
5. `VERIFICATION.md`: parity, slot corrections, driver match, surface/mesh and sensitivity checks, known blockers. Include tests actually run and results, not an intended checklist presented as passing.
6. `ACOUSTIC_PILOT_PROPOSAL.md`: exact candidates, controls, proposed brief/source/mesh/frequency identity, cost and decision criteria. If no GPU authorization, this remains a proposal.
7. Dated status update and navigation references in existing knowledge/index documents, with stale pilot recommendation corrected. Keep v1 research usable and historical results immutable.

Owner-review checkpoint: present the full-horn geometry sheet directly, summarize which examples best match the supplied photo and why, which ones demonstrate true BLD-like continuous opposite-wall expansion, which ones differ materially beyond mid-depth, and any failures. Report exact files changed, commit/worktree, unverified assertions, decisions made and blocked steps. Do not label task complete if only a short cropped throat, a parameter list, an unmeshed concept or a renamed v1 exists.

## 11. Source register and claim boundaries

### Primary/direct geometry sources

- [ATH waveguide formula](https://www.at-horns.eu/osse.html); [R-OSSE rev7](https://at-horns.eu/release/R-OSSE%20Waveguide%20rev7.pdf); [ATH CORE](https://www.at-horns.eu/core.html): continuous profiles and published azimuth-dependent parameters. Read actual equations and license; no universal acoustic result inferred.
- [ATH Gen2](https://www.at-horns.eu/gen2.html): example single continuous R-OSSE profile. [ATH EXAR400](https://at-horns.eu/exar400.html): cubic Bézier throat extension precedent, not a BLD replica.
- ST260-BLD [STEP](https://at-horns.eu/ext/ST260-BLD-v1-STEP.zip), [STL](https://at-horns.eu/ext/ST260-BLD-mres.zip), [forum recipe discussion p549](https://www.diyaudio.com/community/threads/acoustic-horn-design-the-easy-way-ath4.338806/page-549), [variable negative throat angle discussion p686](https://www.diyaudio.com/community/threads/acoustic-horn-design-the-easy-way-ath4.338806/page-686), [STEP/measurement discussion p545](https://www.diyaudio.com/community/threads/acoustic-horn-design-the-easy-way-ath4.338806/page-545). Exact CAD parity values in §3 are local recorded findings, not independently rerun in this handoff.
- [Designer disagreement, Beyond the Ariel p775](https://www.diyaudio.com/community/threads/beyond-the-ariel.100392/page-775): BLD and X-shape discussion; read disagreement regarding off-plane radiation, DI, loading and smoothing. Do not present as independent validation of either design.
- [ATH M2-inspired slot thread p332](https://www.diyaudio.com/community/threads/acoustic-horn-design-the-easy-way-ath4.338806/page-332), [Tritonia-X discussion p701](https://www.diyaudio.com/community/threads/acoustic-horn-design-the-easy-way-ath4.338806/page-701): earlier research leads; exact recipe/access unverified here; do not assert official published product status. Original local handoff contains transcriptions to check.
- Harman/Sprinkle [US9924249B2](https://patents.google.com/patent/US9924249B2/en), [US9386361B2](https://patents.google.com/patent/US9386361B2/en): directional throat and wall construction, especially figures 8–13 and 19, including meridian plot. Extract figure dimensions and conventions only if legible and explicitly label patent embodiments, not production JBL M2 CAD. Check legal scope separately before commercialization.
- Bezzola [US11012773B2](https://patents.google.com/patent/US11012773B2/en): independent meridians and smooth off-axis waveguide construction; compare drawings and text. Use as alternate parametric method, not attribution of owner photo.
- [AudioHorn X-Shape](https://audiohorn.net/x-shape-horn/), [MX-Shape](https://audiohorn.net/horn/mx-shape/), [Cross Wavefront Syndrome](https://audiohorn.net/sciences/cross-wavefront-syndrome/), [1.4-inch driver tests](https://audiohorn.net/test/compression-driver/1.4inch/): visual geometry and author claims. Proprietary geometry unavailable; do not use marketing as proof of performance. [HF1440 manufacturer specifications](https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020185): 35.8 mm exit, combined exit.

### Physics and validation sources

- [Gu, You & Shen 2025: multimodal optimization of rectangular horns](https://pubmed.ncbi.nlm.nih.gov/40928147/) and [2021 multimodal directivity/efficiency shape optimization](https://pubmed.ncbi.nlm.nih.gov/33765791/): supports joint shape, loading, and directivity objectives, not a particular v2 law or parameter bound.
- [2026 rectangular horns in finite enclosures](https://aes.org/publications/elibrary/elibrary-page/?id=23139) and [2024 finite enclosure directivity](https://pubmed.ncbi.nlm.nih.gov/38546169/): mounting sensitivity; separate installed-system claims from free-field tests.
- [Behler & Makarski, velocity distribution at horn-driver interface](https://aes.org/publications/elibrary/elibrary-page/?id=12743), [higher-order modes](https://aes.org/publications/elibrary/elibrary-page/?id=12845): source-model limitations and modal excitation.
- [Sridhar, Tylka & Choueiri, generalized CD metrics](https://3d3a.princeton.edu/publications/generalized-metrics-constant-directivity): pattern/spectral evaluation beyond H/V beamwidth.

Some links were rechecked at publication/page-summary level in the corrective review; older forum transcriptions and full paper content require local verification if used quantitatively. Distinguish published geometry, local recorded measurements, your new computed evidence, vendor claims and design hypotheses. Do not imply that resemblance to the owner photo proves acoustic improvement or identifies its maker.

**Final instruction:** The goal is an actual, continuous, physically testable directional waveguide geometry, not a more impressive-looking throat crop or a new name for the old overlay. Use the photographs, native CAD reference, independent full-body geometry controls and measured surface fidelity to prove the intended geometry before spending search compute.
