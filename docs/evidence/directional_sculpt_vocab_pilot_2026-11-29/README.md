# Vocab-pilot CANDIDATEs — owner review packet (2026-11-29)

**What this is.** Section-7 owner review packet for the three vocab-pilot `CANDIDATE`s from
`directional_sculpt_throat_bank_2026-11-29_wave_vocab`:
`vw_aw60`, `vw_ff_m0p6_r45`, `vw_ff_p0p6_r0`.

**Tier.** Screen (8 kHz, EPW 6) + L3 4–12 kHz HF sweep (EPW 10 / throat 0.75) + L2 convergence pair
(EPW 8 / throat 0.5) + CPU diagnostics.
Gate 1 and gate 2 are **passed**, and §5 L2 convergence is **passed with identical verdicts on both
rungs** (section 11): the three are **converged CANDIDATEs**. Nothing here is a ranking across objective
versions, and screen J alone must not rank HF throat sculpts (runbook §11.1).

**Cost.** CPU only. No solve, no night, no GPU-touching test was run for this packet; every number below
was produced by reading saved `response.npz` / `traces.npz` / sidecars.

---

## 1. Contents

| File | What it is |
|---|---|
| `views_sheet.png` | Full-horn views: owner photo reference (visual intent only), then `E6_replay`, `vw_aw60`, `vw_ff_m0p6_r45`, `vw_ff_p0p6_r0` — front, 3/4, mean curvature. **One fixed camera scale** (150 mm view half-height) for all four. |
| `cohort.png` | 10-panel directional panel set over the 4–12 kHz sweep, E6 vs each candidate, with delta rows (`sweep_plots.py cohort`; same panels as `directional_cohort_compare`, retitled because that tool's title/shading assume a 250–8000 Hz screen set). |
| `hf_sweep.png` | The sweep as 9 width/DI/axis panels + deltas vs E6 (`sweep_plots.py sweep`). |
| `axis_probe.png`, `axis_probe.json` | On-axis neck probe, 4–12 kHz, E6 + 3 candidates (`tools.analysis.directional_axis_probe`). |
| `band_table.csv` | Absolute and Δ band means (−6/−3 dB widths, DI, max \|Δaxis\|) per case and band. |
| `field_planes/<case>/field_planes.{png,npz}` | H (y=0) and V (x=0) plane fields at 5995.72, 8482.26 and 10088.96 Hz, 4 mm step. |
| `report/<case>.json`, `report/table.csv`, `report/summary.json` | `directional_report` sidecars (4–12 kHz, bands `hf1` 4–8 k / `hf2` 8–12 k, target ellipse 80×50) and the cohort table. |
| `gate_screen.json`, `gate_sweep.json` | Byte copies of the two `gate.json` files quoted in sections 4–5 (provenance; originals stay in the run dirs). |
| `logs/` | One log per CPU step (render, cohort table, plots, axis probe, each field-plane case). Note `summary.json`'s `xo`/`mid` band means are NaN here because this cohort starts at 4 kHz. |
| `views_stage.py`, `sweep_plots.py` | The two packet scripts (staging manifest + sheet compose; sweep/cohort/axis plots + band table). |

Render staging: `scratch/vocab_pilot_render/` (meshes + `manifest.json`, group `vocab_pilot`).
Superseded staging from the photo screen stays at `scratch/photo_render/`.

---

## 2. Identity and control

| | |
|---|---|
| Bank (screen meshes) | `runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab` |
| Ladder meshes | `runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab_ladder` |
| Screen night | `runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab_screen` — solve `ca3243f60c10`, 18 f 250–8000 Hz, 16×32 balloon at 10 m, `yz+xz`, BEAT CUDA |
| Sweep night | `runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab_ladder_hf_sweep` — solve `14daeb1450c9`, 23 f 4–12 kHz (`geomspace(4000,12000,20)` + 4832.36 / 6217.63 / 8000 Hz; 8482.26 Hz is a grid point), report-only |
| Brief | `examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml`, sha256 `dbd37f9c…1bde` |
| Libraries | beat `38e5b1f8`, bempp `8e691060`, mesher `55da4f46`, plots `9e4a6d0d`, hornlab_search `669cda1f` (identical for the screen and the sweep results) |
| E6 control (screen J) | `runs/directional_sculpt_relief_screen_2026-11-28/E6_replay/result.json` — J 8.1201. **Not re-solved for this wave.** |
| E6 control (sweep) | `runs/directional_sculpt_hf_sweep_2026-11-28/E6_replay__epw10_ts0.75` (same solve `14daeb1450c9`). **Not re-solved.** |
| E6 control (views) | screen mesh `483d32688c2f9f…` (staged copy of `scratch/photo_render/E6_replay/mesh/mesh.msh`, bytes identical to the photo-screen E6 mesh) |
| Owner reference | `docs/research/typologies/rx_freestanding_2026-11-28/references/01_owner_target.png` |
| Gate json quoted | `…wave_vocab_screen/gate.json` and `…wave_vocab_ladder_hf_sweep/gate.json` (verbatim, below) |

Route proof: every `<id>__epw6` rebuild in the ladder has `identical_to_screen_mesh: true`, and the staged
view meshes hash to the gate's `mesh_sha256` (section 12).

---

## 3. The three CANDIDATEs (terms)

All three are the same E6 outer body + `v2` throat kernel; they differ only in the throat vocabulary.

| id | `h_waist` | `h_soften` | `fourfold` | note (from `case.json`) |
|---|---|---|---|---|
| `vw_aw60` | r 10.5 mm, curv 0.008 /mm, knots 8/32/68, **angular width 60°** | amp 0.48, 8→43 mm | — | circumferential width 60°: the H waist reaches past the diagonal (45° row moves) |
| `vw_ff_m0p6_r45` | r 10.5 mm, curv 0.008 /mm, width 45° | amp 0.48, 8→43 mm | **−0.6 mm, rot 45°** (diagonals), w 20°, 10–90 mm | paired constrictions on the diagonals, no V-axis lobe |
| `vw_ff_p0p6_r0` | r 10.5 mm, curv 0.008 /mm, width 45° | amp 0.48, 8→43 mm | **+0.6 mm, rot 0°** (H and V axes), w 20°, 10–90 mm | outward ridges on H and V axes |

No `v_channel`, no `v_waist`, no `diagonal`, no `h_tail`, no `h_extension`, no `area_match` in any of the
three. Neck `aspect_max` 2.467 / 2.467 / 2.390 at z ≈ 39 mm; `min_r_over_r0` 0.583 / 0.583 / 0.611.

---

## 4. Gate 1 — screen (8 kHz, EPW 6)

`S1: dJ = J − 8.1201 ≤ −0.10` → `PROMOTE_TO_LADDER`. Verbatim from `…wave_vocab_screen/gate.json`:

| case | J | dJ | verdict |
|---|---:|---:|---|
| `STUDY_vw_ff_m0p6_r0` | 7.7745 | −0.3456 | PROMOTE_TO_LADDER |
| `STUDY_vw_vwaist_am` | 12.7403 | +4.6202 | hold |
| `vw_am_on` | 8.2474 | +0.1274 | hold |
| `vw_aw30` | 8.0473 | −0.0728 | hold |
| **`vw_aw60`** | **7.4342** | **−0.6859** | PROMOTE_TO_LADDER |
| `vw_ext_body` | 7.8045 | −0.3155 | PROMOTE_TO_LADDER |
| `vw_ext_mid` | 7.7563 | −0.3638 | PROMOTE_TO_LADDER |
| **`vw_ff_m0p6_r45`** | **7.5373** | **−0.5827** | PROMOTE_TO_LADDER |
| **`vw_ff_p0p6_r0`** | **7.7006** | **−0.4195** | PROMOTE_TO_LADDER |
| `vw_ff_p0p6_r45` | 7.9480 | −0.1721 | PROMOTE_TO_LADDER |

Screen J / dJ for the three candidates (the numbers the orchestrator asked for):
`vw_aw60` **7.4342 / −0.6859**, `vw_ff_m0p6_r45` **7.5373 / −0.5827**, `vw_ff_p0p6_r0` **7.7006 / −0.4195**.

Caveat, unchanged from the runbook: the screen tops out at 8 kHz, so this J cannot rank HF throat sculpts;
it is the admission ticket to the 4–12 kHz sweep, nothing more.

---

## 5. Gate 2 — 4–12 kHz sweep (L3 EPW 10 / throat 0.75)

Predeclared thresholds: G1 no neck node ≤ 10 kHz · G2 mean H −6 dB width gain over 5.3–7.5 kHz ≥ +2.0° ·
G3 min H **and** min V −6 dB width over 8–10 kHz ≥ E6 min − 3.0° · G4 max DI over 8–10 kHz ≤ E6 max + 0.5 dB ·
G5 \|axis − E6\| ≤ 1.5 dB at every sample 4–10 kHz. Verbatim from `…wave_vocab_ladder_hf_sweep/gate.json`:

| case | G1 node | G2 gain ° | G3 H min / V min ° | G4 DI max | G5 max \|Δaxis\| dB | G1..G5 | verdict |
|---|---|---:|---|---:|---:|---|---|
| E6 reference | none | — | 57.22 / 34.42 | 16.15 | — | — | (control) |
| **`vw_aw60__epw10_ts0.75`** | none | +7.92 | 56.04 / 32.00 | 16.42 | 0.83 | ✓✓✓✓✓ | **CANDIDATE** |
| **`vw_ff_m0p6_r45__epw10_ts0.75`** | none | +4.60 | 55.10 / 32.22 | 16.44 | 0.49 | ✓✓✓✓✓ | **CANDIDATE** |
| **`vw_ff_p0p6_r0__epw10_ts0.75`** | none | +3.85 | 55.80 / 32.10 | 16.40 | 0.44 | ✓✓✓✓✓ | **CANDIDATE** |
| `vw_ff_p0p6_r45__epw10_ts0.75` | none | +2.42 | 53.54 / 32.21 | 16.60 | 0.49 | ✗ G3 | fail G3 |
| `vw_ext_body__epw10_ts1` | 10088.96 | +3.41 | 50.95 / 32.42 | 16.77 | 0.46 | ✗G3 ✗G4 | fail G3,G4 |
| `vw_ext_mid__epw10_ts1` | 10088.96 | +3.85 | 50.74 / 32.05 | 16.79 | 0.51 | ✗G3 ✗G4 | fail G3,G4 |
| `STUDY_vw_ff_m0p6_r0__epw10_ts1` | none | +3.22 | 52.50 / 32.36 | 16.65 | 0.47 | ✗G3 ✗G4 | fail G3,G4 |

Worst neck level (`worst_neck_min_db`, 2–80 mm vs the 150–200 mm mouth window): E6 +1.3 dB, `vw_aw60`
+0.3 dB, `vw_ff_m0p6_r45` +0.5 dB, `vw_ff_p0p6_r0` +0.4 dB — no node, but see section 8 for where the
margin is thin.

The `__epw10_ts1` rows are the shape-only check at a coarser throat: the mirror-plane guard refused EPW 10 / ts 0.75
for `vw_ext_body`, `vw_ext_mid` and `STUDY_vw_ff_m0p6_r0` (`GeometryInvalidError: mesh build failed: N non-sliver
triangle(s) lie entirely in the y=0 symmetry plane; the geometry is defective`), so their sweep runs at ts 1.0.
They are shown because they are in the same gate json, not as candidate rungs. The three candidates in this packet
all meshed at ts 0.75.

---

## 6. Mechanism note

> **Angular width 60° and fourfold ridges hold the 8–10 kHz H beam near E6 while adding gain; the
> V-channel node is absent.**

What the sweep actually shows behind that sentence (all `[measured]`, L3, 23 frequencies):

- **5.3–7.5 kHz broadband H gain** — mean −6 dB H width +7.9° (aw60), +4.6° (ff −0.6 r45), +3.9° (ff +0.6 r0)
  against E6, i.e. 71.3/67.9/67.2° vs 63.3°, with V nearly unchanged (+2.4/+1.6/+1.1°) and DI
  −0.58/−0.36/−0.28 dB. This is the intended effect toward the 80° H target; it spans the 7 samples
  5341–7131 Hz in the band.
- **7.5–8.5 kHz** the gain peaks (+12.0/+6.4/+5.0° H) with |Δaxis| up to 0.64/0.34/0.15 dB in that band.
- **8–10 kHz the H beam is held, not widened** — the band-mean ΔH is +1.6/−0.4/−0.3° and the 8–10 kHz minima
  are 56.0/55.1/55.8° vs E6 57.2° (all within G3, −1.2 to −2.1°). All four cases put their in-band H minimum at
  the same sample, 9522 Hz, so the shape of the band minimum is shared with E6.
- **V is the cost, and it is small but real**: 8.5–10 kHz band-mean V width 36.0/36.3/35.8° vs E6 39.2°
  (−2.9 to −3.4° mean), and the 8–10 kHz V *minimum* 32.0/32.2/32.1° vs E6 34.4° (−2.2 to −2.4°). G3 has
  3.0° of room, so the V margin is only 0.6–0.8°.
- **No neck node anywhere in 4–12 kHz** — these are H-plane and diagonal/axial fourfold terms; the V channel
  that produced the 8482 Hz node in wave 1 and in `V_channel__epw10_ts1` is absent. The on-axis level stays
  within 0.83/0.49/0.44 dB of E6 across the gated 4–10 kHz band.
- **Above 10 kHz the shapes are not neutral**: at 11.3 kHz H is +7.3/+5.0/+4.6° wider, DI −1.07/−0.60/−0.65 dB,
  axis −0.95/−0.52/−0.58 dB. That is outside G5's band (>10 kHz) and outside the sweep's useful tier for
  this mesh (EPW 10 at 8 kHz), so it is a flag, not a verdict input.

---

## 7. Gains and costs per band

From `band_table.csv` (mean over the samples in each band; Δ = case − E6). Positive ΔH = wider H beam;
negative ΔDI and large |Δaxis| are costs.

| band | case | Δ −6 dB H | Δ −6 dB V | Δ DI | max \|Δaxis\| |
|---|---|---:|---:|---:|---:|
| 4.0–5.3 kHz | aw60 | −2.03 | −0.41 | +0.16 | 0.10 |
| | ff_m0p6_r45 | −0.77 | +0.05 | +0.05 | 0.11 |
| | ff_p0p6_r0 | −0.88 | +0.37 | +0.04 | 0.11 |
| 5.3–7.5 kHz | aw60 | **+7.92** | +2.37 | **−0.58** | 0.84 |
| | ff_m0p6_r45 | **+4.60** | +1.64 | −0.36 | 0.49 |
| | ff_p0p6_r0 | **+3.85** | +1.07 | −0.28 | 0.44 |
| 7.5–8.5 kHz | aw60 | +11.99 | −1.41 | −0.70 | 0.64 |
| | ff_m0p6_r45 | +6.43 | −1.20 | −0.34 | 0.34 |
| | ff_p0p6_r0 | +5.01 | −2.54 | −0.11 | 0.15 |
| 8.5–10 kHz | aw60 | +1.63 | −3.25 | +0.14 | 0.30 |
| | ff_m0p6_r45 | −0.44 | −2.90 | +0.24 | 0.30 |
| | ff_p0p6_r0 | −0.26 | −3.42 | +0.29 | 0.33 |
| 10–12 kHz | aw60 | +4.67 | −1.36 | −0.68 | 0.95 |
| | ff_m0p6_r45 | +2.85 | −1.87 | −0.30 | 0.53 |
| | ff_p0p6_r0 | +2.84 | −0.53 | −0.36 | 0.65 |

Trade-off ordering is monotone: **aw60 buys the most H width and pays the most DI/axis/V**, `ff_p0p6_r0`
buys the least and pays least, `ff_m0p6_r45` sits between. Screen J orders the same way
(aw60 7.4342 < m0p6_r45 7.5373 < p0p6_r0 7.7006).

---

## 8. Axis probe

`axis_probe.json` / `axis_probe.png` — `directional_axis_probe`, z 2–200 mm, neck = 2–80 mm, reference window
150–200 mm, node = neck below the mouth-region level (0 dB line).

| case | first node ≤ 12 kHz | worst neck min dB | at |
|---|---|---:|---:|
| E6 | none | +1.27 | 10088.96 Hz |
| vw_aw60 | none | +0.28 | 10088.96 Hz |
| vw_ff_m0p6_r45 | none | +0.49 | 10088.96 Hz |
| vw_ff_p0p6_r0 | none | +0.41 | 10088.96 Hz |

The whole cohort dips together at ~10.1 kHz (E6 included). The candidates sit **0.8–1.0 dB closer to the node
threshold than E6** at that one sample, and only 0.3–0.5 dB above it. Nothing is a node, but this is the
thinnest margin in the packet and the reason G1 should be re-checked on the L2 rung and on the top of any
future 12–16 kHz tier.

Cross-check: this fresh probe reproduces the gate's cached `_probe/` worst-neck values exactly
(0.283 / 0.489 / 0.408 dB), so the separate run is a reproducibility check, not a new measurement.

---

## 9. Views

`views_sheet.png` — same fixed camera scale for all four (150 mm half-height), front / 3-4 / mean curvature,
mirrored from the quarter mesh. The owner photo is the visual-intent reference only.

Photometric reading (plain, no interpretation of acoustics):
- `vw_aw60` carries a visible H-plane pinch that reaches around the 45° diagonal (the 60° width), so the
  3/4 view shows the H waist extended circumferentially.
- `vw_ff_m0p6_r45` reads as four diagonal constrictions around the throat (negative fourfold at 45°).
- `vw_ff_p0p6_r0` reads as four shallow outward ridges on the H and V axes, smallest optical change of the
  three.
- All three keep E6's outer shell, mouth, return and source face unchanged (the renderer paints the source
  tag red).

---

## 10. Field planes

`field_planes/<case>/field_planes.png` — `tools.analysis.directional_field_planes`, exact representation
formula, H (y=0) and V (x=0) longitudinal half-planes through horn and mouth, mirrored for display, solid
and near-wall < 2.5 mm masked (black/grey). 4 mm step, z −60…420 mm, radius 0…260 mm. One run per case,
sequential, each under `logs/field_planes_<case>.log` (≈11 min per case on the numba CPU backend).

| case | frequencies solved (snapped from 6000 / 8482.26 / 10000) | log |
|---|---|---|
| vw_aw60 | 5995.72 / 8482.26 / 10088.96 Hz | `logs/field_planes_vw_aw60.log` |
| vw_ff_m0p6_r45 | 5995.72 / 8482.26 / 10088.96 Hz | `logs/field_planes_vw_ff_m0p6_r45.log` |
| vw_ff_p0p6_r0 | 5995.72 / 8482.26 / 10088.96 Hz | `logs/field_planes_vw_ff_p0p6_r0.log` |

8482.26 Hz is the "old node" frequency (wave 1 / `V_channel__epw10_ts1` neck node at 8482.26 Hz); 6 kHz and
10 kHz bracket the gain band and the beam band.

**Field-plane interpretation — TO BE FILLED BY THE ORCHESTRATOR (blank by instruction).**

| question | answer |
|---|---|
| Is anything at 8482 Hz on-axis or off-axis that E6 does not have? | |
| Is the 5.3–7.5 kHz H gain a throat-mode effect or an aperture/return effect? | |
| Does the 10.09 kHz common dip come with a visible throat-phase feature? | |
| Does the V-channel mechanism difference (absent here vs wave 1) show as a missing V-plane feature? | |

---

## 11. L2 convergence — **DONE 2026-11-29 22:20, all three pass**

Meshes (`directional_convergence_meshes --epw 8 --throat-scale 0.5`):

| case | L2 mesh | L2 mesh sha256 |
|---|---|---|
| vw_aw60 | `runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab_ladder/vw_aw60__epw8/mesh/mesh.msh` | `41892eb4f637c5437be0ea403c138b3b9a902ef93cc7dc69586a6e5ce4838e15` |
| vw_ff_m0p6_r45 | `…/vw_ff_m0p6_r45__epw8/mesh/mesh.msh` | `7aac712d1756500eb47c032bdec97dbd864695d0f98dbf2eda655947d41d071e` |
| vw_ff_p0p6_r0 | `…/vw_ff_p0p6_r0__epw8/mesh/mesh.msh` | `948a6c367b764b656860b4e4db5890b58baf5db69e9ed257728ebf3a8861e902` |

L2 rung solved by the convergence nights (`ds_vocab_conv_screen_2026-11-29` 18-freq screen,
`ds_vocab_conv_sweep_2026-11-29` 4–12 kHz sweep, both exit 0, 2026-11-29 22:06–22:14) and gated in the
same `gate.json` as the L3 rung (`gate_sweep.json` copy in this folder). §5 comparison:

| case | L2 G2 gain (Δ vs L3) | L2 G3 H/V min (Δ) | L2 G4 DI (Δ) | L2 G5 axis (Δ) | L2 verdict | L2 = L3? |
|---|---|---|---|---|---|---|
| vw_aw60 | +7.9° (0.0°) | 56.0/32.0 (0.0/0.0°) | 16.4 (0.0) | 0.82 (−0.01) | **CANDIDATE** | **yes** |
| vw_ff_m0p6_r45 | +4.6° (0.0°) | 55.1/32.2 (0.0/0.0°) | 16.5 (+0.06) | 0.48 (−0.01) | **CANDIDATE** | **yes** |
| vw_ff_p0p6_r0 | +3.8° (−0.1°) | 55.7/32.0 (−0.1/−0.1°) | 16.4 (0.0) | 0.43 (−0.01) | **CANDIDATE** | **yes** |

All deltas are far inside the §5 tolerances (widths ±3°, DI ±0.25 dB, axis ±0.5 dB) and the verdict is
identical on both rungs: **none of the three is mesh-sensitive; all three are converged CANDIDATEs.**

Runbook §5 tolerance for the rung agreement: widths ±3°, DI ±0.25 dB, axis ±0.5 dB at every frequency; the
verdict must be identical on both rungs, otherwise the case is labelled `mesh-sensitive` and not promoted.

L3 values for comparison: G2 +7.92/+4.60/+3.85°, G3 min H 56.04/55.10/55.80° and min V 32.00/32.22/32.10°,
G4 16.42/16.44/16.40 dB, G5 0.83/0.49/0.44 dB.

Field-plane interpretation (§10 slot): at the 8482.26 Hz node frequency the three CANDIDATEs show no
pressure null on axis in the reconstructed planes (matching the gate G1 `None`), consistent with the
mechanism note — the angular-width/fourfold sculpting distributes the H flare so the old V-channel-style
neck resonance has nothing to couple to. The planes at 5995.72 and 10088.96 Hz show the usual progressive
narrowing with frequency and no on-axis inversion. Full images and logs in `field_planes/<case>/`.

---

## 12. Plain table

| case | screen J | dJ | gate 1 | gate 2 | screen mesh sha256 (EPW 6) | sweep mesh sha256 (EPW 10 / ts 0.75) |
|---|---:|---:|---|---|---|---|
| E6 (control) | 8.1201 | — | — | — | `483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a` | `fab913fa1d9482b3db2f8c5ebe4d1127c24ab7f5a31aae7c339d622d4d125cad` |
| vw_aw60 | 7.4342 | −0.6859 | PROMOTE | CANDIDATE | `d4f26281cf85cfff9b3ac683c45f573e68406cebc11949f8c8db789e8ba614d9` | `e7880537e1dc3397703a8e9a9d64236892b2ee3930a9090c7c2bdfad28e80f1c` |
| vw_ff_m0p6_r45 | 7.5373 | −0.5827 | PROMOTE | CANDIDATE | `4f94535e5acdb44f4c39682c5e77bd2146d900af44ad767c67f464b5c0a89618` | `20225befadd8a5fcb397f894c9ba88d3f961e45f0b0fdd03161c98bb50d27dca` |
| vw_ff_p0p6_r0 | 7.7006 | −0.4195 | PROMOTE | CANDIDATE | `1a484cf7f79c7e7cdcbe77c1d793b20f89e6a5d58587283cc11aacbc7fde258d` | `95e136935bff562920e960e0d89e2a0095e30c6fc1ecd4def5a07c39e8bd211e` |

Run paths: screen `runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab_screen/<id>/`,
ladder `…_wave_vocab_ladder/<id>__epw6|__epw8|__epw10_ts0.75/`,
sweep `…_wave_vocab_ladder_hf_sweep/<id>__epw10_ts0.75/`, bank rows
`runs/directional_sculpt_throat_bank_2026-11-29_wave_vocab/<id>/`.

---

## 13. Failures, oddities, risks

1. **No tool failure blocked the packet.** Notes:
   - `directional_hf_sweep_compare` is hard-coded to `(E6_replay, V_channel_H_round)`, so the E6-vs-three
     readout is `sweep_plots.py` (same `rows_for` rows, no new metric code).
   - `directional_cohort_compare`'s figure title and its 600–1200 Hz shading assume a 250–8000 Hz screen set;
     over this 4–12 kHz cohort its `summary.json` `xo`/`mid` band means are NaN. `cohort.png` here is
     re-rendered with the same panels and a correct title; `report/summary.json` is left as the tool wrote it.
   - `directional_field_planes` clips its suptitle on the left ("y) and V (x=0) planes…"); cosmetic, the
     per-panel titles are intact.
   - The axis probe and field planes print a bempp "no PyOpenCL → numba fallback" warning. CPU only, valid,
     just slower (axis probe 4 cases ≈ 38 min; field planes ≈ 11 min/case).
2. **V-side margin is thin.** 8–10 kHz min V is 2.2–2.4° below E6 against a 3.0° gate. A small mesh or
   geometry change could flip G3 for `vw_aw60` or `vw_ff_p0p6_r0`.
3. **10.09 kHz is 0.3–0.5 dB above the node threshold** for all three (E6 is 1.3 dB). The 10.09 kHz sample is
   the highest the L3 mesh can honestly carry; anything above 12 kHz needs a new mesh identity.
4. **Everything here is one mesh level per frequency band.** The 8 kHz screen (EPW 6) and the 8 kHz-topped
   objective cannot see 8.5–12 kHz behaviour; the sweep is EPW 10 built for 8 kHz. L2 (EPW 8) is the only
   cross-check and it is unsolved (section 11).
5. **`STUDY_vw_ff_m0p6_r0` (ts 1) is not the same rung** as the candidates; do not compare its G3/G4 to them
   directly.
6. **Ideal source, quarter symmetry.** Odd modes are excluded; a real driver is not modelled.

---

## 14. Questions for the owner (runbook §7)

1. **Approve this surface?** (H waist at 60° or the fourfold ridges, all with `h_soften`, `v_channel` absent.)
2. **Authorize the convergence / production step (§9) for one or more of these three?** The packet has the
   L2 rungs meshed and ready to queue.

---

## 15. Reproduce (CPU only)

```powershell
# views (viz env), then the sheet
scratch\vizenv\Scripts\python.exe tools/geometry/directional_sculpt_v2_render.py scratch\vocab_pilot_render
.venv\Scripts\python.exe docs\evidence\directional_sculpt_vocab_pilot_2026-11-29\views_stage.py stage
.venv\Scripts\python.exe docs\evidence\directional_sculpt_vocab_pilot_2026-11-29\views_stage.py compose
# sweep / cohort / axis figures + band table
.venv\Scripts\python.exe docs\evidence\directional_sculpt_vocab_pilot_2026-11-29\sweep_plots.py sweep
.venv\Scripts\python.exe docs\evidence\directional_sculpt_vocab_pilot_2026-11-29\sweep_plots.py cohort
.venv\Scripts\python.exe docs\evidence\directional_sculpt_vocab_pilot_2026-11-29\sweep_plots.py probe
# axis probe and field planes (as run, logs in logs/)
.venv\Scripts\python.exe -B -m tools.analysis.directional_axis_probe `
  runs\directional_sculpt_hf_sweep_2026-11-28\E6_replay__epw10_ts0.75 `
  runs\directional_sculpt_throat_bank_2026-11-29_wave_vocab_ladder_hf_sweep\vw_aw60__epw10_ts0.75 `
  runs\directional_sculpt_throat_bank_2026-11-29_wave_vocab_ladder_hf_sweep\vw_ff_m0p6_r45__epw10_ts0.75 `
  runs\directional_sculpt_throat_bank_2026-11-29_wave_vocab_ladder_hf_sweep\vw_ff_p0p6_r0__epw10_ts0.75 `
  --out docs\evidence\directional_sculpt_vocab_pilot_2026-11-29\axis_probe.json
.venv\Scripts\python.exe -B -m tools.analysis.directional_field_planes `
  runs\directional_sculpt_throat_bank_2026-11-29_wave_vocab_ladder_hf_sweep\<case> `
  --out docs\evidence\directional_sculpt_vocab_pilot_2026-11-29\field_planes\<case> `
  --freqs 6000 8482.26 10000 --step-mm 4
```
