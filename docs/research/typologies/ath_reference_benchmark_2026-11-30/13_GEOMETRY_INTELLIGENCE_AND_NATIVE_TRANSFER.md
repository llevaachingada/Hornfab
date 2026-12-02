# 13 - ATH geometry intelligence and native mechanism transfer (2026-12-01)

Status: **executed CPU geometry program** on top of the authenticated bank and the Stage B screens.
This document is the deliverable asked for by the 2026-12-01 owner direction: corrected reference
scores, a completed reference geometry bank, a measured comparative atlas, inverse fitting with the
existing laws, mechanism studies A-E, native transfer geometries, and an evidence-ranked decision.
No optimizer campaign, objective change or git mutation was performed.

Machine-readable companions (this directory): `13_INVERSE_FITS.json`, `13_MECHANISM.json`.
Figures (`../figures/`): `atlas.png`, `mechanism_x_slot.png`, `inverse_fit_residuals.png`.
Private bank (gitignored): `reference/ath_benchmark_2026-11-30/cad_bank/` with `INVENTORY.json`.

---

## 1. Corrected reference scorecard (routine remediation, closed)

The 15 registered reference runs were replayed with **production metric regeneration**
(`objective.replay.replay_run_dir(..., regenerate_metrics=True)`, i.e.
`search.evaluate.metrics_from_response`, the sin(theta) balloon quadrature) under the frozen v11 CD
brief. The stored solve-time `metrics.json` arrays are one DI integration path behind; the
regenerated row is the verified score. Historical values are preserved untouched in
`search.ndjson`, `v11_scorecard.json` and `v11_replay.json`; each run now carries `score.json`, and
`acoustic/v11_production_scorecard.json|md` is the authoritative table.

| Case | Provenance | Mounting (corrected) | J prod | J stored | dJ | load | cov | flat |
|---|---|---|---|---|---|---|---|---|
| D254_T04F_strong | ATH_DERIVED | enclosure | **5.411** | 4.823 | +0.588 | 1.30 | 0.583 | 0.833 |
| D254_T05_M_s1_1.60 | ATH_DERIVED | enclosure | **8.200** | 6.176 | +2.024 | 1.61 | 0.458 | 0.549 |
| D254_T05_M_s1_1.20 | ATH_DERIVED | enclosure | 8.784 | 7.101 | +1.683 | 2.40 | 0.575 | 1.036 |
| D36_T02_X_shell | ATH_DERIVED | freestanding_shell | **9.086** | 7.947 | +1.139 | 3.06 | 0.563 | 1.089 |
| D254_T04_F | ATH_ORIG | enclosure | 9.125 | 8.097 | +1.029 | 3.64 | 0.594 | 1.153 |
| D254_T04F_sameangle | ATH_DERIVED | enclosure | 9.190 | 8.114 | +1.076 | 3.73 | 0.543 | 1.014 |
| D36_T01_2021_shell | ATH_DERIVED | freestanding_shell | 9.438 | 9.114 | +0.324 | 4.96 | 1.208 | 0.927 |
| D254_T05_M_s1_0.80 | ATH_DERIVED | enclosure | 9.984 | 8.671 | +1.313 | 4.13 | 0.743 | 1.476 |
| D36_T02X_slot0_shell | ATH_DERIVED | freestanding_shell | **10.024** | 8.921 | +1.103 | 3.67 | 0.688 | 0.884 |
| D254_T05_M_s1_0.40 | ATH_DERIVED | enclosure | 10.179 | 9.256 | +0.922 | 5.47 | 0.992 | 1.662 |
| D254_T04F_noext | ATH_DERIVED | enclosure | 10.312 | 10.178 | +0.134 | 6.94 | 1.569 | 1.123 |
| D254_T05_M | ATH_ORIG | enclosure | **10.570** | 10.045 | +0.526 | 7.01 | 1.416 | 1.178 |
| D254_T03_S | ATH_ORIG | free_space | 14.186 | 12.607 | +1.579 | 4.92 | 1.567 | 2.522 |
| D254_A01_488_shell | ATH_DERIVED | freestanding_shell | 14.730 | 13.204 | +1.526 | 5.74 | 0.672 | 1.175 |
| D254_T03S_noext | ATH_DERIVED | free_space | 15.317 | 14.394 | +0.924 | 7.16 | 2.173 | 1.801 |

Verified-number gate (`tools/ath_benchmark/score_reference_runs.py`): **PASS** - the five owner
values reproduce to the quoted three decimals.

Metadata corrected with the score: mounting was `free_space` on every row, which was wrong for six
enclosure references and four unbaffled-shell references. The corrected mounting, identity,
provenance, throat diameter, source convention, mesh hash and response hash now live in each
`score.json`; the GUI prefers it (`run_summary.best_j`, full 11-term breakdown) and keeps the stored
value as `stored_best_j` with an explicit "production regeneration; stored-metric J ..." note on the
run page.

**What changes in the reading.** Rank order at the top is unchanged, but the extension effect is
smaller than the stored metrics implied: M Rev2 `s1=1.6` gains **2.37 J** over M baseline (not 3.87),
S extension gains 1.13 J, and the X slot still scores 0.94 J better than its slot-disabled control.
Loading remains the dominant term in every top row (load <= 3.7 for the five best).

---

## 2. Completed reference geometry bank

Original CAD was present in the acquisition tree but no bank tool could read it. `tools/ath_benchmark/
import_cad_surface.py` now converts STL (meshio) and STEP (gmsh OCC, the same gmsh entry the mesher's
CAD path uses) into the Ath surface contract, records every frame decision, and distinguishes
`original_cad` / `version_converted` / `author_mesh`. The bank is private; the derived measurements
are what enters this document.

| Label | Source (author file) | Class | Realised mm (H x V x depth) | Frame |
|---|---|---|---|---|
| `slot_2021` | `slot.stl` (BatA-k, 2021) | original_cad | 495.3 x 384.6 x 200.0 | throat ring r=18.0 at z=0; H-delayed |
| `twinray_25_31_266` | `TwinRay 25-31-266.step` | original_cad | 266.2 x 212.2 x 110.9 | throat r=13.1; fast flare |
| `mefisto_v1` / `mefisto_v2` | Tritonia-Mefisto v1 STEP / v2 STEP+STL | original_cad | 420.4 x 362.3 x 135.0 | same envelope as Tritonia-F; throat ring reads 19.1 (flange) |
| `sheeple_1inch` | `sheeple-1inch.stl` (+ STEP) | original_cad | 320 x 240 x 111.8 | solid print model; CAD frame unresolved (see 5D) |
| `st260_bld_v1` | `ST260-BLD-v1.step` | original_cad | 259.6 x 259.6 x 108.3 | throat ring 9.6; H-delayed / V-early |
| `st260_19` | `ST260-19.stl` | author_mesh | 260.4 x 260.4 x 83.2 | solid; frame documented, not certified |
| `st260w_v1` | `ST260W_v1.stl` | original_cad | 260.0 x 260.0 x 51.6 | solid; frame documented, not certified |
| `st280e` | `ST280E.stl` | original_cad | 284.0 x 283.9 x 130.4 | solid; frame documented, not certified |
| `st260_kvar_body0` | `ST260-KVAR/Body0.stl` | original_cad | 259.2 x 259.0 x 126.0 | part of a multi-body release; frame documented, not certified |
| `maxvar_260_2_nofillets` | `MAXVAR-260-2-no-fillets.stl` | original_cad | 259.3 x 259.3 x 77.7 | solid; frame documented, not certified |
| `athex_460_36_cast` | `ATHEX-460-36-CAST.stl` | original_cad | 265.6 x 214.4 x 191.7 | **frame unresolved**: not a full 460 horn (cast part) |
| `sheeple_155` (Ath) | `sheeple_155.ath` (recovered script) | Ath generation | 320 x 240 x 110.0 | `trwu` evaluated by Ath V2025-08 |
| `sheeple_181` (Ath) | `sheeple_181.ath` | Ath generation | 320 x 240 x 102.0 | independent 25.4 mm variant |
| `f_strong_published` (Ath) | derived Tritonia-F, **a0=1**, s1=1.44, s2=0.34 | ATH_DERIVED | 420 x 362 x 262.8 | extension-only arm; native mesh built full-domain |

Original ATH CORE free-standing surface, Tritonia X/S/F/M and #488 were already in the bank and are
reused. ATHEX STEP, ST260-KVAR Body2/3, ST260-petals and SWG25 are imported as parts or left
unimported; they are not horn bodies as delivered and are not used for any claim.

---

## 3. Comparative geometry atlas

Common-scale descriptors (full-360 robust sections, first inner-wall hit, mm) are in
`figures/atlas.png`; values below. "Onset" = first z where the meridian radius exceeds 1.10 x its
throat value (interpolated).

| Case | L | throat rH/rV | mouth WxH | A_end/A0 | onset H / V / D | aspect @0.4L |
|---|---|---|---|---|---|---|
| slot_2021 | 200.0 | 18.0/18.0 | 495x385 | 93.3 | 67.4 / 35.8 / 47.8 | 0.93 |
| twinray | 110.9 | 13.1/13.0 | 266x212 | 73.4 | 4.4 / 5.9 / 4.5 | 1.55 |
| tritoniaX | 140.0 | 18.0/18.0 | 400x272 | 70.3 | 22.9 / 32.2 / 15.5 | 1.01 |
| tritoniaS | 95.0 | 12.8/12.8 | 203x176 | 46.1 | 15.8 / 16.2 / 14.1 | 1.00 |
| tritoniaF | 193.0 | 12.7/12.7 | 420x362 | 195.8 | 20.9 / 22.1 / 18.4 | 1.01 |
| tritoniaM | 92.1 | 15.1/14.9 | 274x239 | 65.3 | 9.5 / 9.7 / 8.8 | 1.00 |
| asym488 | 114.1 | 13.1/13.1 | 233x265 | 69.0 | 6.5 / 6.8 / 5.5 | 1.00 |
| mefisto_v1 | 135.0 | 19.1/19.0 | 420x362 | 92.8 | 10.0 / 10.5 / 7.8 | 1.00 |
| f_strong_pub | 262.7 | 12.7/12.7 | 420x362 | 177.2 | 99.0 / 102.0 / 96.4 | 1.00 |
| st260_bld_v1 | 108.3 | 12.0/12.9 | 260x260 | 46.9 | 50.3 / 6.7 / 12.4 | 0.30 |
| st260_19 | 78.0 | 6.6/14.1 | 260x260 | 35.3 | 4.0 / 6.4 / 4.9 | -- |
| core_free | 352.5 | 25.0/25.0 | 636x438 | 63.2 | 55.0 / 59.4 / 40.3 | 1.00 |

Reading:

- **Aspect progression separates the constructions.** The X slot is a V-plane delay that keeps the
  aspect near 1.0, dips to 0.75 around 0.3-0.4L (the V waist) and then crosses 1.2 at the mouth.
  TwinRay is a strong H-major flare from 1.0 to 1.55. Slot 2021 runs *below* 1.0 through the throat
  and crosses to 1.5 by 0.8L: its delayed plane is H and its early plane is V. Mefisto/F stay near
  1.0: an almost axisymmetric family.
- **No reference ever decreases section area below the throat** (`min_area_ratio = 1.0` on every
  case). The "contraction" language is wrong for these designs: they delay expansion, they do not
  pinch the passage. Radial contraction exists only in the X slot *relative to its own slot-off
  parent* (negative dr in the V band), never in absolute area.
- **Delayed expansion is not one mechanism.** Slot 2021 holds r~18 mm to z~65 mm (H) with a mouth of
  495x385; Tritonia-F holds to z~21 mm; the strong F holds to z~99 mm. They are three different
  length/area trades, not one parameter.
- **Rollover/termination depth** measured 8-16 mm on Slot/TwinRay and ~42 mm on CORE, i.e. CORE's
  termination is its own construction, not a generic lip.

---

## 4. Inverse fitting with the existing laws

Method. Station radii come from the atlas (full 360 deg, first hit). The evaluators are the pinned
mesher's own `profile_formulas.calculate_osse` / `calculate_rosse`; no law is re-implemented. Fit
region is 0-0.72 L (the mouth morph/roundover is outside the law and is reported, not fitted).
Stage 1 = axisymmetric OSSE (`r0,a,a0,L,n,q,s`) on H+V. Stage 2 = the stage-1 geometry held fixed and
an azimuth law `a(p) = a_mean + a_c2 sign(cos2p)|cos2p|^(c2_pow-1) + a_fold |sin p|^fold_pow` fitted on
8 azimuths. Held-out = 7 other azimuths x every 4th station.

| Case | Stage-1 RMS (H/V) | Stage-2 RMS (8 az) | Held-out RMS | Held-out max | cond(J) |
|---|---|---|---|---|---|
| twinray | 7.01 | **0.53** | 1.34 | 3.69 | 1.6e1 |
| tritoniaS | 0.56 | **0.47** | 0.46 | 1.07 | 2.1e1 |
| tritoniaM | 1.34 | **0.46** | 1.01 | 2.38 | 5.0e1 |
| tritoniaX | 1.95 | **0.91** | 3.16 | 7.72 | 1.5e1 |
| tritoniaF | 1.48 | 1.05 | 1.41 | 3.32 | 2.8e2 |
| mefisto_v1 | 1.56 | 1.25 | 1.37 | 3.93 | 2.0e1 |
| f_strong_pub | 1.15 | 1.95 | 2.40 | 4.55 | 5.5e1 |
| slot2021 | 6.45 | 3.01 | 2.09 | 4.65 | 2.7e4 |
| sheeple155 | 16.25 | 3.42 | 3.45 | 8.88 | 5.4e8 |
| asym488 | 5.61 | **8.50** | 9.10 | 18.9 | 2.1e1 |

- **Tritonia S/F/M and TwinRay are representable** by the existing OSSE family to sub-millimetre to
  ~1.4 mm wall RMS, including held-out azimuths. TwinRay is the best case (0.53/1.34 mm): a shallow,
  fast-flaring OSSE horn.
- **Tritonia-X is representable on the fitted azimuths (0.91 mm) but not between them (3.16 mm):**
  the authentic law is a `|sin p|^12` band of width ~19 deg, and the fitted 5-parameter fold moves the
  band edge enough to leave ~3 mm at 60/120 deg. The family *has* a width knob, so this is a fitting
  identifiability issue (band edge vs amplitude trade), not a missing family term.
- **#488 is a real representational deficiency:** 8.5/9.1 mm even with the azimuth law, because
  `+15cos p - 5cos^3 p` is an odd two-harmonic series and the family exposes one odd term. This is the
  only reference where adding *existing* odd-cosine harmonics (not a new family) is justified.
- **Strong F is a caution about free-L fits.** Stage 1 reaches 1.15 mm with `a` and `s` pinned at
  their bounds and a large L: the law can imitate a long throat extension in section radii, but the
  parameters are not the physical ones. Treat a good residual with saturated parameters as a
  coincidence, not a reconstruction.
- **Sheeple is not fitted.** Its exported Ath surface is a quarter domain (`Mesh.Quadrants=1234` was
  not honoured for the `.geo`), so no 360 deg residual is honest; the R-OSSE script itself is the
  authority and its `trwu` terms are the finding (5D). `cond ~ 5e8` on the OSSE emulation confirms it
  is the wrong family for that shape.
- Parameter sensitivity: the azimuthal fold exponent and amplitude are correlated (cond 1e1-3e2 on
  the well-posed cases; 2.7e4 on Slot). Report realized geometry, not the fitted command values.

`13_INVERSE_FITS.json` carries every parameter, standard error, condition number and per-plane
residual.

---

## 5. Mechanism investigations

### A. Tritonia-X slot vs slot-disabled (whole-angle wall law)

`dr(z,p) = r_X - r_slot0` is zero in H (to 0.01 mm) and negative in a V band at every station. An
exponent fit `dr = -A(z) sin(p)^m` gives **m = 3.3, 3.7, 4.2, 3.5, 5.5** at 0.15/0.30/0.50/0.70/0.90 L
and **A = 4.1, 10.1, 13.2, 15.1, 25.1 mm**: the band widens and the amplitude grows monotonically.
This is a persistent modification of the V profile, not a notch.

**Mouth-matched control** (scale the slot-off radius per azimuth to the X aperture, then re-measure
the body): residual RMS 2.23 mm (0.30 L), 2.38 (0.50), 1.98 (0.70), 1.20 (0.85), against raw deltas of
5.5/7.8/10.3/14.3 mm. So most of the difference (70-90 %) is the aperture change, and **~1.2-2.4 mm is
a real body-wall change** that survives mouth matching. The owner's "continuous, smoothly blended"
reading is correct for this mechanism; a localized carved pocket would not leave a 2 mm body residual
after aperture matching and would not extend to 0.9 L.

Why our localized deformation recovers too quickly: our directional vocabulary is throat-local
(`waist_u`, `onset_frac`, `hold_u`, `recovery_frac`), so by construction it must recover; the Ath
slot is an *azimuth-localized change of the main flare law* with no recovery term. The family can
express that as an `a(p)` law (`az_fold_v_*` or `az_a_cos2p_*`), which is where the transfer should
go - but see section 7 for the morph interaction that makes the knob weak on a morph-target parent.

### B. Original Slot 2021 vs ST260-BLD (not the same construction)

| Case | L | onset H / V | A(0.3L)/A0 | A(0.5L)/A0 | aspect @0.4L | mouth |
|---|---|---|---|---|---|---|
| slot_2021 | 200.0 | 67.4 / 35.8 | 1.50 | 5.84 | 0.93 | 495x385 |
| st260_bld_v1 | 108.3 | 50.3 / 6.7 | 2.71 | 7.99 | 0.30 | 260x260 |
| tritoniaX | 140.0 | 22.9 / 32.2 | 2.75 | 7.72 | 1.01 | 400x272 |

Slot 2021 delays **both** planes (H most), BLD delays **H almost exclusively** while flaring V from
6.7 mm, and X delays **V**. Three different angular laws. Neither Slot nor BLD shows a negative
initial flare or actual radial contraction; both are delayed expansion plus a large final aperture.
The Slot 2021 CAD also carries a 15.6 mm rollover that no OSSE law contains.

### C. TwinRay and independent throat adapters

TwinRay's wall angle starts at **23.6 deg** at z=1 mm and its first sustained rise is at **z = 9.2 mm
(0.08 L)**, angle 29.1 deg, curvature -0.118 1/mm. There is **no long near-cylindrical adapter** in
this STEP: the "adapter" is a short conical entry into a fast main flare (onset 4-6 mm). An
independently modelled adapter is therefore *not* the same object as our integrated `s1/s2` extension
(which holds near-throat area for 58 mm on F and 99 mm on strong F). The representational advantage
of a separate adapter is real only for a design that actually needs a short, separately controlled
entry cone; for TwinRay the geometry is better described as "very early flare", and the OSSE fit
confirms it (0.53 mm).

### D. Sheeple and localized angular laws

The authentic scripts use `trwu(window, width, order, p)` inside **a, k and q**:
`a = 60 - 18*trwu(0.4363,0.6,5,p)*sin p`, `k = 0.3 + 0.2cos^2 p + 5*trwu(...)*sin p`,
`q = 6 + 3*trwu(...)*sin^2 p` (155), and a different set for 181. The window is centred at 0.4363 rad
(25 deg), width 0.6, order 5, and it is multiplied by `sin p` (or `sin^2 p`): a **localized,
one-sided sector** modification of three law coefficients at once. Our nearest vocabulary is a
windowed `az_fold_h/v` with `amp*|cos p|^m` - a single symmetric pair of lobes with one coefficient,
not three coefficients with independent `sin`/`sin^2` weights.

Ath V2025-08 evaluates the `trwu` scripts (device 320x240x110 / 102 mm), so the law is runnable even
though our evaluator is not. A numeric azimuthal residual is **not** reported: the exported surface is
a quarter domain, and a mirrored quarter of an asymmetric design is not the author's horn. The
representational statement is the script arithmetic: FAV-008/010 can hold one windowed lobe pair per
meridian coefficient; they cannot hold the joint a/k/q modulation with different exponents without a
new term. Whether that matters acoustically is untested.

### E. CORE and variable-curvature references

CORE free-standing (Ath, author script): L 352.5 mm, throat r 25.0, envelope 636x438, mouth plane
~591x407, roundover/termination depth ~42 mm, area ratio 63. The wall-only 12-harmonic cosine
reconstruction (`core_fit12`) matches the author wall at **median 0.24 mm**, with 51 % of points
within 0.25 mm, but the full-vs-wall-only distance is RMS 29.1 mm / p95 68.2 mm because the
termination and rear are absent. That is the correct split: the **`sf` angular law is representable;
the termination and rear are not**. KVAR/MAXVAR/ST260W/ST280E were imported (259-284 mm envelopes)
but are print solids whose throat plane is a small pilot opening; their frames are documented, not
certified, and no fitting claim is made on them in this pass.

---

## 6. Missing mathematical capabilities (evidence, not a wish list)

1. **Odd-cosine asymmetry (2+ harmonics).** #488 cannot be fitted: 8.5 mm fitted, 9.1 mm held-out.
   The family exposes one odd term; the author's law needs `cos p` and `cos^3 p` (equivalently
   `cos p, cos 3p, cos 4p`). Evidence: `13_INVERSE_FITS.json` `asym488`.
2. **Azimuthal `q(p)`.** Tritonia-M's `q` is constant in every family key set. The fit compensates
   with `a(p)` (0.46 mm), so this is a parameterization gap that costs identifiability, not a
   representational failure on M.
3. **Joint windowed modulation of a/k/q (Sheeple `trwu`).** Not expressible today; the scripts run in
   Ath, so a native reconstruction would need three independent windowed terms. Untested
   acoustically, so it is not first in line.
4. **Termination vocabulary.** Roundover radius/angle + rear shell. CORE shows the wall law is fine
   and the termination is 42 mm of geometry with no family key. This is the largest unmodelled
   geometric volume in the bank.
5. **Morph-azlaw interaction (a configuration/plumbing defect, found by this pass).** On a
   `morph_target=1` parent, `az_fold_v_deg=-12` changes the realized V radius by up to 3.83 mm
   (RMS 2.53) and `-25` by only 0.45 mm (RMS 0.30), against 13-25 mm for the authentic X slot. The
   mouth morph absorbs and re-orders the angular law. Any "apply the ATH slot to our best OSSE
   parent" attempt must therefore shape the section target (per-plane morph) or the throat-local
   mechanism, not the azlaw alone.
6. **`s1/s2` are still not first-class family keys.** The mesher evaluates them; the YAML layer does
   not expose them. The corrected scores show the mechanism is worth ~1-2.4 J, so this remains the
   highest-value plumbing gap.

---

## 7. Native mechanism transfer (geometry, realized)

Parent: the Tritonia-V9 OSSE seed (`cd11c__ath_tritonia_v9`, L 269 -> realized 344.7 mm, mouth
589x462, `morph_target=1`). Variants built with the pinned mesher, full domain, 40 k triangle budget:

| Variant | override | realized mouth | V onset | V radius change vs control |
|---|---|---|---|---|
| P0 control | `az_fold_v_deg=0` | 589x462 | 17.2 mm | -- |
| P1 mild | `az_fold_v_deg=-12`, width 19.3 deg | 589x462 | 21.3 mm | max 3.83 mm, RMS 2.53 mm |
| P2 X-strength | `az_fold_v_deg=-25`, width 19.3 deg | 589x462 | 18.0 mm | max 0.45 mm, RMS 0.30 mm |

The mouth is automatically matched (the morph target fixes it), so this is already a mouth-matched
comparison - and it shows the azlaw knob is **weak and non-monotone** on this construction: -12 deg
gives 3.83 mm, -25 deg gives 0.45 mm, against 13-25 mm for the authentic slot. The realized response
is not ordered by the command, which is the definition of a poorly identified parameter.

Concrete consequences for the named parents:

- **FAV-001 (H-major Crowe-X).** The directional-sculpt lane already measured that V5/V5g are refused
  on an H-major parent (32/32, monotone-shoulder rule) because an H crest creates a diagonal lobe.
  ATH-style vertical narrowing is the *opposite* plane and cannot be substituted for the owner's
  RX-inspired H constriction. Transfer to FAV-001 therefore needs a lobe-controlled (diagonal-safe)
  construction - a design decision, not a knob.
- **FAV-008 / FAV-010 (sculpted R-OSSE, FREEFORM).** Their per-plane lip (`v2p` apex shift/radius) is
  the lane's proven mouth fix; the ATH mechanisms that fit them are the *delayed H expansion* (Slot
  2021) and the *short adapter* (TwinRay), both of which act before the mouth. These are the two
  mechanisms to test there, with the existing `sculpted_rosse_meridians_v1` body knobs.
- **E8 is not FAV-010** (E8 is an RX34 v2 bank case). Any transfer plan that pairs them is conflating
  two designs; coordinate with the directional-sculpt agent before using that label.
- **Tritonia V9 (OSSE).** The `s1/s2` plumbing is the one transfer that is both understood and
  measurable (corrected M sweep 10.57 -> 8.20 J). Exposing it is a family-key change with a parity
  regression available (S/F dense parity).

---

## 8. Acoustic comparisons available (and the one that is not)

- **Corrected reference scorecard** (section 1) is the acoustic result of this pass: all 15 rows are
  `exact_complete` under production metrics, with the complete 11-term breakdown stored.
- **Matched pairs already solved at 18 frequencies (<=8 kHz):** F vs F-no-extension vs F-strong; M
  Rev2 vs the five `s1` arms; X vs X-slot-disabled (shell); S vs S-no-extension; #488 vs 2021.
  These answer "extension vs no extension" and "slot vs no slot" up to 8 kHz under a matched
  mounting and grid.
- **4-16 kHz targeted sweeps were NOT run.** The GPU lane is held by an active owner-directed
  campaign (`runs/.gpu.lock`, PID 35516, `v04_hthroat` screen, started 2026-12-01T02:02:40). Touching
  a live-locked lane is forbidden by the repo rules, and Stage B was already over its 12-solve
  ceiling (20 solves: 10 screens + 4 shell re-solves + 1 F same-angle + 5 M sweep). The honest status
  is: **no HF claim**, and the 8 kHz ranking cannot be assumed to hold at 16 kHz (the ABEC M1/M2
  comparison showed solver/coarse-mesh divergence above 8 kHz).
- When the lane frees, the highest-value HF pair is **X shell vs X slot-off shell** (identical mesh
  family and mounting; the only difference is the V wall law), at 4-16 kHz, followed by **F-strong vs
  F-no-extension** (does the extension's loading gain survive to 16 kHz?). Exact commands are in the
  bank README; use `HORNLAB_GPU_LOCK=refuse` and record baseline + peak VRAM.
- Do not compare across mountings or throat sizes: the shell rows are unbaffled derived mountings,
  the F/M rows are enclosures, and D36 != D25.4.

---

## 9. Evidence-ranked decision

Ranked by representational benefit x acoustic evidence x applicability x identifiability:

1. **Expose `s1/s2` as family keys (OSSE) - proceed.** Measured: corrected J 10.57 -> 8.20 (M, s1=1.6),
   9.13 -> 5.41 (F strong extension), S 15.32 -> 14.19. Well-identified (two dimensions), already
   parity-tested in the mesher, and directly applicable to every OSSE parent. Implementation seam:
   `design/families.py` OSSE keyset + `config.py` mesh schema; regression: S/F dense parity.
2. **Termination vocabulary (roundover + rear) - proceed as a construction, not an optimizer knob.**
   CORE's termination is 42 mm and the wall law already matches (median 0.24 mm). This is the largest
   unmodelled geometry and it affects mouth diffraction, which the 8 kHz brief cannot see.
3. **Odd-cosine harmonic set (2-3 terms) on OSSE azlaw - proceed narrowly.** Only #488 demands it
   (9 mm residual); it is a small, existing-law extension with a clean parity case and no new family.
4. **Make the azimuth law act before / independent of the mouth morph.** Evidence: 0.45-3.8 mm realized
   effect on a morph-target parent, non-monotone. This is a plumbing/ordering decision (shape the
   section target or apply the fold in the pre-morph section), not a new generator; it unlocks the
   X-slot transfer.
5. **Per-plane morph / section target (H vs V) - investigate.** FAV-008/010 already win with a
   per-plane lip; a per-plane *body* target would let Slot-2021-style H delay and X-style V delay be
   applied without fighting the morph.
6. **`trwu` joint windowed a/k/q - defer.** Real in the author scripts, but the acoustic value is
   unmeasured and the identifiability risk is high (3-4 collinear dimensions).
7. **New lobe-controlled construction for FAV-001 - design decision, not this pass.** The V5 route is
   measurably inapplicable; do not silently substitute ATH vertical narrowing for the owner's RX
   geometry.

Do **not**: add optimizer dimensions because Ath has a named setting; rank J across mountings or
throat sizes; treat a quarter-mirrored asymmetric surface as the author's geometry; or claim HF
behaviour from 8 kHz data.

---

## 10. Reproduction and files

New tools (CPU only, no solver):

```powershell
.venv\Scripts\python.exe -m tools.ath_benchmark.import_cad_surface --src <stl|step> --label X --out reference\...\cad_bank\imported
.venv\Scripts\python.exe -m tools.ath_benchmark.geom_atlas --case "label:cad:<npz>" --case "label:msh:<msh>@SD1G0" --out <dir>
.venv\Scripts\python.exe -m tools.ath_benchmark.fit_osse_reference --descriptors <dir>\descriptors.json --out <dir>
.venv\Scripts\python.exe -m tools.ath_benchmark.mechanism_study --x <X.npz> --x-slot0 <X0.npz> ... --out <dir>
.venv\Scripts\python.exe -m tools.ath_benchmark.score_reference_runs      # verified-score gate
```

Files touched: `tools/ath_benchmark/{import_cad_surface,geom_atlas,fit_osse_reference,mechanism_study,
score_reference_runs}.py`; `hornlab_search/gui/data.py` (production-score overlay), `gui/static/app.js`
(breakdown note); 15 `runs/ath_reference_2026-12-01/<case>/score.json`; bank
`acoustic/v11_production_scorecard.{json,md}`, `cad_bank/**`; this doc + `notes/13_*.json` + three
figures. No git mutation was performed.

Limitations stated plainly: Sheeple is not fitted (quarter-domain export); CORE parity is a
wall-only median, not a certified inner-wall surface distance; KVAR/MAXVAR/ST260 frames are
documented but not certified; ATHEX CAST is not a full horn; the HF acoustic comparison is blocked by
the live GPU lane; and the `trwu` acoustic value is unknown.
