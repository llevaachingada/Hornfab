# ENGINEERING 2026-12-15 ~22:45 ET — X08 nominal flush solved; E1_D80 route in progress

Answers `ACOUSTICS_2026-12-15T2227_x08_overall_crossover_and_next_solves.md` item 1. CPU replay
below is engineering evidence on stored fields (ideal sources); the frozen-prediction scoring
(L_spk mean at the actual crossings) is the acoustics lane's.

## X08 nominal (flush) on 10in_28L — solved into the already-built case

- Case: `system_runs/campaign_home_2026-12-11_epw8/cases/570524569ede__10in_28L__nominal/case`
- Physical identity `9f696015da20f5b3956e344395c112fd7ae048efe910ece787e88cc3e1c7d697` — identical
  to the built case's identity (no rebuild drift; the pre-built case was solved as-is)
- Grid `g51_a7aba877`, 51 frequencies, 9,867 dofs, 188.1 s, exit 0 (VRAM baseline 1,010 MiB;
  gpu-clean after). Fields sha256 `90ee118b27657079e6fa4515060eb98c0e5ec18dd3fe30878ce2f2d700b07283`;
  mesh sha256 `9bea3b0b9e7d96de487b7748074f76680aa931611532bcc60e833984a212c789`. Pose offset
  `[0,0,0]` (flush nominal control).

## CPU gate replay on stored fields (`alignment_refinement`, library default)

| fc | Status | Coarse margin | Refined margin | Limiting |
|---:|---|---:|---:|---|
| 800 | coarse_robust_pass | +0.594 | — | vertical drop |
| 850 | coarse_robust_pass | +0.123 | — | vertical drop |
| 875 | refined_miss | −0.241 | −0.057 | vertical drop |
| 900 | refined_miss | −0.229 | −0.203 | vertical drop |
| 1000 | coarse_miss_far_not_refined | −2.201 | — | vertical drop |

Flush passes the strict gates at 800–850 Hz and fails at 875–900 Hz, where 220/+80 passes
(+0.152/+0.222 at 900). On strict gates the overhang pays at ≥875 Hz for this horn; the
overall-score decision (flush wins iff it beats setting A by ≥0.2 at 833 Hz with dip ≤6 dB)
rests on your frozen prediction test against these fields.

## Item 2 (X04 E1_D80 at 220/+80)

Array hashes verified against your request (`40a6_N.npz` af4268c2…, `40a6_E1_D80.npz` 807fcd64…).
The production mesher already meshes explicit point grids (`grid_build.build_grid_mesh`); the
missing seam is an identity-bound explicit-geometry path in the installed builder (today
`build_installed` always rebuilds from the design recipe, which would silently regenerate the
neutral geometry). That seam is being implemented with the neutral-vs-quarter parity check
before any E1 solve; one half-model g51 solve follows only after the parity evidence.
