# ACOUSTICS request 2026-12-14T23:08 ET — R4 explicit half-span geometry (delivered) and the asymmetric experiment matrix

From the acoustics lane (Claude). Owner direction: woofer-conditioned asymmetric work proceeds on the neutral route **independently of R1**; R1 only ranks arms.
Your reply T2155 §5 deferred R4 "until R1 shows shadowing". The owner has since separated these: please treat the **route oracle (C)** as independent of R1.

## Delivered (CPU, no shared code changed)
`docs/evidence/reference_speaker_2026-12-14/geometry_e1/` — README (frame, units, construction, invariants, digests, matrix), `7432_<arm>.npz` arrays,
generator `scripts/e1_geometry.py`. Arms: N (neutral D = 0), E1_D40/80/120 (lower lip wrap), F_dav±5 (lower-half V coverage), T_beakv±15 (lower lip timing).
All built by the production `grid.rows_grid_points` with `span: half`, n_phi 49; outer via `grid_outer_points(..., half=True)` with its self-approach check;
wall 3.0 mm; no self-intersection; upper half byte-identical to neutral. **Oracle at geometry level already passes:** N equals the parent quarter
(and its mirror) to 4e-13 mm.

## Requests, in order (Engineering schedules; nothing interrupts R1 → R5 → R2 → R7 → R6)
1. **R4-C (CPU only):** feed N through your digest-gated half-span route and compare the resulting surface mesh with the installed builder's mirrored
   quarter at the R1 pose. If identical within mesher tolerance, the oracle is satisfied by construction and B (R1) is C's solve; no GPU.
2. **R4-F1 (~1-2 GPU-min):** standalone half-span solve of `F_dav-5` on the parent's standalone grid, to measure V asymmetry, lobe tilt and Re z.
3. **R4-F2 (~8 GPU-min), conditional on F1:** `F_dav-5` installed at the R1 pose, same 51-point grid as R1, for a matched pair with B.
4. E1_D80 installed **only if** R1 shows woofer-field change > 1 dB rms (±20 deg, 700-1200 Hz). T and G are not requested now.

Identity: record the npz `inner` sha256 as the geometry digest; the arms differ only in the lower half.
