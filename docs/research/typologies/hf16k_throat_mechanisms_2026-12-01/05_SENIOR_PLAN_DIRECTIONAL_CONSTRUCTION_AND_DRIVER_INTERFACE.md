# 05 - Senior plan: continuous directional R-OSSE construction, searchable constriction tracks, driver interface (2026-12-01)

Integrates the owner's 2026-12-01 afternoon assignment (continuous directional horn geometry + driver-interface
optimisation) with what the HF16K program has measured so far. Supersedes the WP3/WP4 ordering in
`04_HANDOFF_2026-12-01.md` sec. 3 where they conflict (that file now points here). Labels as in `01_...`.

## 0. Owner clarification that changes the geometry brief
The intended directional geometry is **a constriction followed by a long, continuously developing flare that becomes the
rolled mouth** - not a local waist that recovers into an unchanged parent within 40-80 mm. Every overlay built so far on
the v2p lineage (the v04 "gentle waist": recovers by z 50-65 mm; my qt_style_entry: returns to the parent at z_b; the
draft WP4 slot: "expansion to the parent H wall") is of the *local* kind. They stay as Track A / controls; the new primary
work is a construction in which the constriction is part of the native profile law.

## 1. What we already know that constrains the design (evidence, not opinion)
| fact | source | design consequence |
|---|---|---|
| Native BLD `a0 = 8 - 35 cos^4(psi)` (psi 0 = H; identical to the owner's `8 - 35 sin^4(phi)` with phi from V - **state the convention in every config**) gives an H start angle of -27 deg, H pinch to **0.359 r0 (12.9 mm chord) at z ~37 mm (~1 d)**, V opening to ~5:1 aspect, 3.2 % area dip at z ~7 mm | `docs/evidence/directional_sculpt_bld_landscape_2026-11-29/` (R4_entry CAD-verified, L0 bit-exact) | the constriction is native R-OSSE behaviour with a *signed* a0(phi); BLD is an extremely deep pinch |
| Full BLD pinch + RX coverage anchors (a_H 30) is jointly infeasible (H meridian crosses the axis); deepest legal pinch 0.409 r0; `front_plane` cannot combine with the native return | same, L4/L4b, L2 | depth, body angle and termination are coupled in native R-OSSE; feasibility must be mapped, not assumed |
| E6 (directional lineage): 0.65 r0 (23.4 mm chord) at z 31.5, monotone area | same table | the useful 60-deg program used a far shallower pinch than BLD |
| Aperture ceiling sin(theta) ~ 0.6 lambda / w: 75 / 70 / 65 deg at 10 / 12.7 / 16 kHz need w ~34 / 28 / 24 mm (w/d ~0.95 / 0.78 / 0.67) | `03_WP4_...` [inferred] | for the 80 x 50 goal the needed pinch is **shallow (w/d 0.65-0.95)**; BLD depth (w/d 0.36) is for very wide H; the slot law is a ceiling, the downstream walls set the realised width (E6 measured far below it) |
| <= 10 kHz patterns are geometry-limited; >= 11.6 kHz excitation-limited (Psi01 bracket a01 0.2 moves 16 kHz H by +-4-5 deg) | `docs/evidence/hf16k_src_2026-12-01/` | geometry search should target 4-12 kHz; >= 11.6 kHz claims need the bracket rule and the driver interface (Priority 3) |
| Opening V faster near the throat narrowed H by up to 22 deg at 6-9 kHz with H geometry bit-identical; widened V/D robustly >= 10.7 kHz | `docs/evidence/hf16k_entry_2026-12-01/` | **planes are strongly coupled through the throat wavefront**: "opposite-plane opening" must be its own control, and area-coordinated vs area-free opening is an untested distinction (BLD/E6 open V *while* pinching H) |
| V5/V5g refused on H-major parents (32/32, monotone-shoulder rule): an H crest creates a diagonal lobe | ATH doc 13 sec. 7; `directional_sculpt_rx.md` | do not weaken the guard; change *how the diagonal is built* (sec. 3) |
| HF1440: 35.8 mm "combined exit", **no adaptation throat, no published exit angle** (our 2 deg is a model choice), min XO 700 Hz; HF146 35.6 mm **29 deg conical adaptation (half/full unstated)** 900 Hz; DE1090TN 36 mm 800 Hz; ND1460A 35 mm 800 Hz (angles unknown); HF1400 / HF143 **not in the catalog** | `docs/evidence/throat_loading_coupling_2026-11-27/driver_catalog/provenance.csv` | Priority 3 starts from a catalog that already has provenance and named unknowns |

## 2. Track B - native continuous directional R-OSSE (Priority 1)
**Core idea:** separate the *physical driver interface* from the *effective directional flare*. Two layers:
1. **Driver interface layer** (round, physical): exit diameter d, mechanical exit tangent theta_d (driver convention
   resolved, sec. 5), optional known adaptation throat, then a C2 blend of length L_i during which the section stays
   near-round. This is where `a0` physically lives for a real driver.
2. **Directional body layer** (native R-OSSE per meridian): an *effective* signed start angle
   a0_eff(phi) = a0_c - A_pinch * W(phi) (W from a sin^n / cos^n law, n searchable, BLD n = 4), plus per-plane body angle
   a(phi), k, q, apex/rollback - evaluated from a virtual origin at the end of the interface layer, so the negative
   flare acts downstream and develops continuously into the rolled mouth (no rejoin to any parent).
   Native R-OSSE knobs first (rev7: R, a, a0, r0, k, r, b, m, q); new code only for the two-layer split and the
   area coordination.
3. **Coordinated section area (optional mode):** in `coordinated` mode the opposite-plane start angle is solved per z so
   the section area follows a declared law A(z) (e.g. the parent's, or monotone with a minimum A/A0 >= 1.0); in
   `free` mode V is independent (the qt_style_entry result says these differ acoustically - test both).

**First CPU work (no GPU):** (i) read the required primary references (sec. 6) and the R-OSSE rev7 construction;
(ii) map the (A_pinch, a_H, k, L_i) feasibility region on the v2p 80 x 50 body (meridian crossing, area monotonicity,
lip/return guards) - the BLD-landscape lesson is that this region is narrow; (iii) emit **realised descriptors** for
every case: w_min, w_min/d, z(w_min)/d, recovery length to w = d, orthogonal opening at the waist, A_min/A0 and z,
aspect(z), per-plane wall angle(z), crest curvature radius, diagonal exponent(z); (iv) a geometry Jacobian
(finite differences of descriptors w.r.t. knobs) to prove each knob is active and to find degenerate pairs before any
search. Neutral control = the existing parent (A_pinch 0, L_i = 0, theta_d = 2) bit-identical.

Neutral naming: `rx_inspired_continuous_v1` (or `rosse_signed_a0_v1`) - "RX-inspired", never "RX" or "BLD replica"
(AudioHorn surface not available; R9).

## 3. Alternative to the V5g crest on H-major parents (Track B diagonal law)
Hypothesis [inferred]: V5/V5g build the constriction as a per-meridian crest interpolated in azimuth; on an H-major
parent the H crest is steep and its azimuthal fall-off produces a non-monotone shoulder near 22-45 deg -> diagonal lobe.
Alternative: build sections, not meridians - each z-slice a superellipse / rounded rectangle with semi-axes h(z), v(z)
and corner exponent n(z) (diagonal fullness), A(z) optionally prescribed. The diagonal is then set by one monotone
function n(z) instead of a crest interpolation, which removes the shoulder by construction while keeping the guard.
Check on CPU against the V5g refusal cases (32/32) before any acoustics. (The v2/v3 kernels already carry superellipse
apertures - reuse their section code.)

## 4. Searchable tracks (Priority 2) - kept separate, each with realised-geometry coordinates
| track | construction | searchable controls (realised where possible) | status |
|---|---|---|---|
| A local waist | existing `sculpted_rosse_dir_v2p_throat_v1` | w_min/d, z_min, recovery end; keep as control | done (v04+waist finalist) |
| B continuous signed-a0 R-OSSE | sec. 2 (+ sec. 3 diagonal law) | A_pinch -> realised w_min/d (0.55-0.95 for 80x50), z(w_min)/d, theta_d, L_i, n (azimuth law), opposite-plane mode (coordinated/free) + amount, a_H/a_V, k, q, apex/rollback | **new, primary** |
| C short diffraction passage | revise `03_WP4_...`: area-controlled short passage + **independent** downstream expansion law (not rejoining the parent) | w/d, passage L, z_s, expansion angle + length, crest radius, area mode | design; revise per sec. 0 |
| QT-style entry (non-constricting control) | `sculpted_rosse_dir_v2p_entry_v1` | dH, dV, support, gamma | built; batch 3 sign test prepared |
Rules: search coordinates are realised descriptors mapped to construction knobs by a CPU inverse (bisection, as the
entry family does for wall angle) - commanded values are recorded but never reported as geometry. Each track: neutral
parity test, Jacobian / activity report, feasible bounds from the CPU map, >= 3 physically distinct seeds (shallow-long,
deep-short, area-coordinated). **No CMA/BO until a track shows acoustic authority in a small screen** (owner); per-track,
per-source, per-objective identities never pooled.

## 5. Driver interface (Priority 3)
Versioned experimental interface (new module, does not touch `sculpted_rosse_family._source()` or historical digests),
with independent fields: exit diameter; mechanical exit tangent + **angle convention (half/full, reference plane)**;
adaptation throat (none / conical length+angle / unknown); horn-entry curvature (C2 blend length); source reference plane
z; source cap (flat / spherical sag, independent of the tangent); spatial complex excitation (WP16 alpha now; per-tag
complex amplitudes need fork work).
**Study design (two factors kept apart):** (F1) entry geometry: matched horn-entry tangent theta_d in
{0, 2, 6, 12, 15, 29} deg semi-angle, flat source, 36 mm, horn body re-solved so the wall is continuous (no imposed
mismatch); (F2) source wavefront at fixed geometry: cap sag {0, S1, S2} and the Psi01 bracket. Run F1 on one parent
(v04 body) first; F2 only at the theta_d values that matter. Use the existing fused-CUDA/quarter path.
**Driver attribution gate:** results are "generic 36 mm, theta_d = X" until the manufacturer convention and reference
plane are verified (HF146's "29 deg conical" is unstated half/full - 29 deg half-angle vs 14.5 deg changes everything).
Add HF1400 and HF143 to the catalog with provenance before attributing. Keep the HF1440 700 Hz task and the 800-1000 Hz
alternative-driver tasks as separate brief/objective identities.

## 6. Reading still required (delegate: Sonnet medium, read-only, report into `06_PRIMARY_REFERENCES.md`)
diyaudio ATH4 thread pp. 545, 547, 549 (BLD / ST260 discussion; author posts = primary (author, forum)); R-OSSE rev7 PDF
(construction equations; repo has a proxied excerpt in `docs/evidence/anchor_st260_2026-11-18/README.md`); AudioHorn
x-shape horn and cross-wavefront-syndrome pages (claims only unless data shown; our CWS note exists in
`rx_freestanding_2026-11-28/02_*`); the ST260-BLD STL/STEP already in the repo (`docs/evidence/anchor_st260_2026-11-18/`)
for realised meridians, not just w_min. Extract: the a0 angle convention, the full parameter block, realised H/V/D
meridians and area(z), and any statement about why the pinch continues into the flare.

## 7. Ordered next steps (supersedes handoff sec. 3 steps 2-3; steps 1, 4-7 there still stand)
1. GPU (parallel, cheap): launch prepared WP3 sign test `hf16k_entry_b3_2026-12-01` - it answers the coupling question
   that shapes the opposite-plane control.
2. Delegate sec. 6 reading (Sonnet). In parallel, CPU: Track B feasibility map + realised descriptors + Jacobian on the
   v04 body (senior agent; reuse `tools/geometry/directional_bld_landscape_report.py` descriptor code).
3. CPU: sec. 3 section-based diagonal law vs the V5g refusal set.
4. Implement Track B family (two-layer, native R-OSSE knobs, coordinated/free area); tests delegated (Haiku).
5. First Track B acoustic screen on v04 body: 3 seeds (shallow-long w/d 0.85, medium w/d 0.7, area-coordinated w/d 0.7)
   + neutral, 4-16 kHz piston + alpha +1 (8 solves, ~35 min); then full-band check of any survivor.
6. Driver interface F1 sweep (6 tangents, one parent) after the module exists; F2 only where F1 shows authority.
7. Revise Track C per sec. 0 and screen moderate/strong.
8. Only then: per-track bounded CMA, with BoTorch reserved for tracks that reach >= 100 solved rows (memory rule).

## 8. Senior direction 2026-12-01 15:54 (supersedes conflicting text above) and execution log
**Direction.** Target ~80 x 50 deg CD through 16 kHz; preferred envelope **400 x 340 x 300 mm** (use depth where it helps).
Shape rules (radial monotonicity, convexity, diagonal excess, extra radial maxima) are **diagnostics, not refusals**;
X / hourglass / reentrant sections are intended (RX / ATH research); keep genuine physical validity checks. Do not trade
expressiveness for a guard (an ordinary convex superellipse cannot make reentrant sections - sec. 3 "cap" withdrawn).
Section analysis on **constant-z** sections (station indices differ up to 13.42 mm in z). Tracks A-D run concurrently,
interleaved through the GPU queue; judge on full polar behaviour (H/V/D, DI, loading, resonances, source sensitivity),
not J. CMA/BoTorch where evidence supports it. Cross-plane coupling (V-only change moves all planes ~20 deg at 9 kHz) is
a design opportunity: develop H and V together.

**Done / launched 2026-12-01 (afternoon):**
| item | where |
|---|---|
| WP3 sign test dV -6/-12: odd, ~linear; +-20 deg all planes at 8-9 kHz; V/D narrow >= 11.6 kHz | `docs/evidence/hf16k_entry_2026-12-01/README.md` batch 3 |
| Track B CPU feasibility (v04-analog; w/d window, coupling, L_i rule) | `docs/evidence/hf16k_trackb_feasibility_2026-12-01/` |
| V5gd = V5g with shape diagnostics; 32/32 FAV-001 refusals now build as X sections; real refusal cause was "lobe enters shoulder" | `docs/evidence/hf16k_section_diag_law_2026-12-01/` |
| Track B builder (realised w/d inverse, signed dV, coordinated area at waist, slot = Track C, fixed-cap = Track D F1) | `tools/geometry/trackb_configs.py` |
| finding: scalar V a0 cannot preserve area at a w/d 0.70 waist (max 0.82 of unpinched at dV +30; V turns back beyond) -> true area coordination needs a downstream V term | this file |
| comparison tool (corridor miss vs 80x50, spreads, DI, side lobes, ReZ ripple, deltas) | `tools/analysis/hf16k_compare.py` |
| GPU queue: Track B screen 1 (8) -> Track A V-entry + Track D F1 (9) -> Track C (4) -> Track A FAV-001 V5gd (3) | `runs/nights/hf16k_{trackb_b1,AD_b1,C_b1,A_fav001_b1}_2026-12-01.yaml` |
| v04+waist baseline (4-16 kHz): H falls to 39-50 deg above 8 kHz (mean corridor miss 11 / 24 deg at 8-12.7 / 12.7-16 kHz); V mostly in 40-60 | compare tool on `runs/20261201T070243Z-screen-227625` |
| ATH CORE reference laws: a0 1.2 deg near-parallel start, s1/s2 throat stretch (+93 mm), fourfold superformula a(p), per-plane n/s | `ath_reference_benchmark_2026-11-30/02_ATH_GEOMETRY.md` |
