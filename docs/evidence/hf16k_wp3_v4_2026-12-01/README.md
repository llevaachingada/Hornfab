# HF16K WP3 - bounded experimental solves on the v4 family (2026-12-01)

Senior WP3: pre-register the hypotheses and controls, separate waist-position effects from depth and area compensation,
8-12 geometries with controls, identical solved frequencies, mesh/frequency verification separate from acoustics.
Night `runs/nights/hf16k_wp3_b1_2026-12-01.yaml` (7 jobs, one GPU at a time). Report-only diagnostic; J not compared.

## Registration (written before the solves)

| arm | config | hypothesis / role |
|---|---|---|
| `wp3_ctl_p60` | v4 kernel, no downstream term | **control**: proves the new kernel/family path reproduces the v2 body |
| `wp3_pos_early` | w/d 0.60, slot 10 (waist z 39.0 vs 55.75) | **H1 position**: move the waist upstream at the same depth |
| `wp3_v2` | p60 + V +2 mm @ z 90 (w 40), free area | **H2 dose**: first downstream V step |
| `wp3_v4` | V +4 mm, free | H2 dose |
| `wp3_v6` | V +6 mm, free | H2 dose (upper end that still clears D-1) |
| `wp3_v4_cv50` | V +4 mm, cv 0.5 | **H2 compensation**: partial area recovery |
| `wp3_v4_cv100` | V +4 mm, cv 1.0 | H2 full area recovery |

Not solved, deliberately: the three D-1 *policy* twins. They are identical geometry on every buildable window (the
guard clears the same windows and the shell refuses the same ones - `docs/evidence/hf16k_wp2_v4_kernel_2026-12-01/`),
so a solve would compare a horn with itself. The D-1 comparison is recorded there as a build-time result.

All arms: same brief, same 4-16 kHz 1/12-oct grid (25 freqs), EPW 8, rear 1.5, quarter symmetry, 36 mm round source,
source cap auto, envelope 400 x 340 x 300. Mesh/dofs verified by `tools/shape_check.py` before queueing (10.6-10.7k
dofs, 366-367 x 330 x 181 mm, envelope fit). Mesh convergence and frequency density are checked separately from the
acoustic comparison (sec. "Verification").

## Results

(filled from the night summary)

## Verification
- `wp3_ctl_p60` vs the v2-path `p60h25` run (`20261201T234231Z-a2f35d`): every band metric identical in the compare
  tool (4-16 missH 2.5 / missV 1.8, 8-12.7 0.0 / 1.9, 12.7-16 13.7 / 0.8, DI 12.80 / 15.38, axdip 1.1) - the v4 path
  reproduces the v2 body acoustically, not just point-wise.
- Frequencies: all arms share the same 25-row grid, so deltas are per-frequency, not interpolated.
- Budget: 7 solves, ~155 s each at ~2.5 GB peak.

## Limits
- One source model (piston); the >= 11.6 kHz bracket (a01 = 0.2, four phases) is not solved for these arms. Any top-band
  statement here is provisional until a bracket pair exists for the winning arm.
- Downstream V expansion is a radial construction; it changes the local wall slope implicitly and has no tangent
  constraint at the window edges beyond C2 of the radial offset.
- Area compensation is one station, not a profile.
