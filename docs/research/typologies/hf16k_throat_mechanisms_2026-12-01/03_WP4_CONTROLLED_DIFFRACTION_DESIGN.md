# 03 - WP4 controlled diffraction: design basis (2026-12-01, pre-GPU)

## What has NOT been tried on the compact v2p lineage
All prior H throat arms (`docs/evidence/v04_hthroat_2026-12-01/README.md`) are **smooth radius reductions with a spline
recovery** (`_directional_throat_v1` knots z 14-35 / end 40-75 mm, r 13-17.5): area-reducing, long, and with no defined
expansion edge. Deep/late ones overshoot at 4-6 kHz, add side lobes and a 1.3 dB on-axis notch (neck signature); the
V-channel variant in the directional lane coupled an 8.48 kHz neck mode through a near-cylindrical outward section.
None is a classical **diffraction slot**: a short, area-preserving passage that is narrow in the plane that must be wide,
followed by a defined rapid expansion (Keele 1975 / Henricksen-Ureda 1978 lineage; Batik ATH300EX/S experimental variant).

## Aperture estimate [inferred, first-order; to be tested, not assumed]
A slot of width w radiates into its own half-space with -6 dB half-angle roughly sin(theta) ~ 0.6 lambda / w.
| target H (deg) | 75 @ 10 kHz | 70 @ 12.7 kHz | 65 @ 16 kHz |
|---|---:|---:|---:|
| slot width w (mm) | ~34 | ~28 | ~24 |
The current v04+waist minimum H width is 35 mm (r 17.5); the law predicts 72 / 55 / 43 deg at 10 / 12.7 / 16 kHz against
measured 60 / 50 / 39 - the right trend but optimistic (the downstream walls and the round source matter). The prior
waists do NOT follow it (r13: predicted 59 deg at 16 kHz, measured 43), consistent with their long, late, area-reducing
shape not acting as a slot. **WP2a caveat:** >= 12.7 kHz results are excitation-limited (bracket rule applies).

## Proposed family `sculpted_rosse_dir_v2p_slot_v1` (H-narrow, V-compensated, area-preserving)
Per z in the entry: H half-width h(z), V half-height v(z) chosen so the section area follows the parent (or a declared
area law) while h dips to w/2 over a short passage:
- knobs: slot half-width `w/2` (12-17 mm), passage length L (4-12 mm, short to keep any neck resonance above band),
  passage start z_s (>= 14 mm), expansion length L_e to the parent H wall (6-30 mm; short = sharper diffraction edge),
  crest rounding radius (C2 blend) and area mode (`preserve` | `parent`).
- realised descriptors to record: min H width, V height at the slot, aspect, min area / parent area (must be ~1.0 in
  `preserve`), max H wall angle in the expansion, crest curvature radius, hydraulic diameter.
- risks to measure from the first batch: z_throat real/imag ripple, narrowband on-axis notches, neck-region pressure
  trace (`directional_axis_probe.py`), detached lobes (`outside_peak_db`), V narrowing from the taller slot.
- variants (v04+waist parent replaced by plain v04 so the waist does not stack): moderate w/2 = 15 mm, L 8, L_e 20;
  strong w/2 = 13 mm, L 8, L_e 10. Both with the Psi01 bracket solve.
Status: design only; implement after the WP3 batch-2 read-out.
