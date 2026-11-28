# Side-wall ridges + pointed horizontal beak on the FAV-001 (osse_rollback) horn (2026-11-28)

Owner request, with a sketch on render #17 (`rb_beak_reverse`, H beak +20 / V −15): put "ATH or Bose waveguide style
ridges" on the **horizontal-controlling (vertical) side walls**, and make the side view of those walls curve out more
or come to a point. Base it on repo research and outside sources. Status: **LABELED HYPOTHESIS-SHAPE EXPERIMENT**,
implemented as optional `osse_rollback` knobs, solves queued (night `sidewall_2026-11-28`).

## 1. Source table

| Source | What it gives us | Status |
|---|---|---|
| `docs/research/typologies/SPIRAL_PUCKER_VS_RADIAL_RIDGE_2026-11-15.md` | ATH ridges are **radial and intentional**: a per-direction flare law (CORE/Tritonia open the diagonal 7–10° wider), with the ridge where the wall angle peaks. Axial pucker is the wrong mechanism. | in-repo research |
| ATH User Guide 2.1.2 via `docs/knowledge/claims/KH-003_*` | Coverage.Angle and OS.k may depend on azimuth p | primary (carried) |
| `docs/research/typologies/MOUTH_RIPPLE_SERRATION_RESEARCH_2026-10-25.md` | ATH's surface vocabulary has **no** ripple/pleat/corrugation key; many visible "pleats" in ATH renders are segmented-mesh facets; Batík's stated virtue is smoothness. Microwave corrugated and ridged horns are a real but separate class. | in-repo research (verified key list) |
| Keele US4308932 (bi-radial) ([patent](https://patents.google.com/patent/US4308932A)) | The horizontal-controlling sidewalls are defined separately from the vertical ones | primary-summary (KH-003) |
| US4390078 ([patent](https://patents.google.com/patent/US4390078)) | A horn transition with a central vane dividing the section while the side walls flare faster | primary-summary (search result) |
| Bose ShowMatch waveguides ([product page](https://soundpro.com/products/bose-766713-9610)) | Swappable waveguides change coverage. **No ridge/fin geometry is published** in what we reached. | marketing; the ridge claim is unverified |
| `hornlab_search/design/generators/_klangfilm_lame_hv_core_v1.py` | The C2-gated axial beak law (H setback / V projection / diagonal) already in the repo | in-repo code |

**Honest grounding statement.** No published audio source was found that specifies longitudinal ridges on the
horizontal-controlling walls of a waveguide, Bose included. The construction below is therefore our own labeled
experiment, assembled from documented mechanisms: the ATH per-direction angle law (where a ridge is an angle lobe),
side-wall-specific shaping (bi-radial, vane horns), and the repo's C2 beak law. It ships under no published name.

## 2. Construction (osse_rollback, all optional; absent = byte-identical)

- **Side-wall ridges** `g_sr_deg` (signed, −10..10°): a(φ) += sr · Σ_k G(d − φ_k).
  - d is the angular distance from the H axis, and G is a Gaussian of width `g_sr_width_deg` (2.5–12°).
  - The ridges sit at φ_k = (k − (n−1)/2)·`g_sr_spacing_deg` (6–30°), with `g_sr_n` = 1–4 per side wall (one centred
    on the side-wall middle when n is odd).
  - This is the ATH per-direction mechanism moved from the diagonal to the side walls. Positive sr opens the wall
    angle at the lobes (outward lobes on the side-wall mouth); negative sr makes inward lobes (`sw5_grooves`).
  - Rows are 3.75° apart, so a width ≥ 3° is resolved by ≥ 2 rows.
- **Pointed H beak** `g_beak_h_point` ∈ [0, 1]: the H beak weight becomes (1−p)·cos²(ang) + p·(1 − |sin ang|).
  At p = 1 the side-view rim is a **chevron** with its apex forward at mid-height (the owner's sketch). At p = 0 it
  is exactly the existing cos² beak. It needs `g_beak_h_mm`.
- **Side-wall curl** `g_wrap_h_deg` ∈ [0, 90]: lip wrap += wrap_h·cos²(ang), so the side walls "curve out more"
  while the top and bottom lips are unchanged. Total wrap is refused above 200°.

Checkable properties (tests in `tests/test_design_generators_grid_osse_split.py`):
- The ridge changes only the side rows: H axis +sr, the second ridge at 15° ≈ +sr, V axis and diagonal unchanged within 0.05°.
- point = 0 is bit-identical to the cos² beak; point = 1 keeps the apex projection and falls off faster away from it.
- wrap_h leaves the V row unchanged.
- Refusals: sr_n without sr_deg, a non-integer sr_n, point without beak_h, total wrap > 200°, sr out of range.

Grid + mesh + catalog suites: **213 passed / 0 failed**.

## 3. Expected acoustics (inferred, to be measured)

- Side-wall ridges perturb the H-plane wall angle in narrow azimuth bands. The parent study expects 0.2–1 dB-class
  effects on rim diffraction coherence, not a new coverage law. They may roughen the H polar (`rip`, off-axis
  smoothness) or diffuse rim diffraction.
- The pointed H beak moves the side-wall rim forward at mid-height. Like any beak, it changes where the H mouth edge
  diffracts and may help or hurt H constancy near the pattern-control corner.
- The v11 terms that will show it are H polar ripple, off-axis smoothness, cd_lw / cd_nacc, and the 8 kHz H beamwidth.

## 4. Queued

Night `sidewall_2026-11-28` (`docs/queue/`, launched 2026-11-28 13:57, GPU otherwise idle), brief v11 home 80×50 700 Hz
(FAV-001's identity, so J compares with FAV-001's screen 4.996):
- Singles: `sw1_owner_sketch` (3 ridges ±15° 4°, chevron H beak +28, V −15, curl +30), `sw2_ridges_only`,
  `sw3_pointed_only`, `sw4_strong`, `sw5_grooves`.
- `favSW__sketch_cma`: 80 valid around sw1 (sr, spacing, width, beak h/point/v/start, curl, k_v/s_v, angles, depth).
- Verify top 3.

Configs `examples/typologies/favSW_2026-11-28/`; renders `docs/renders/2026-11-28-sidewall-ridge/`.
shape_check 6/6; preflight no HARD (valid 50 %).
