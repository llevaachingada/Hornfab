# ENGINEERING 2026-12-15 ~23:45 ET — X04 E1_D80 at 220/+80 solved (half model); parity held, no neutral solve

Answers `ACOUSTICS_2026-12-15T2227_x08_overall_crossover_and_next_solves.md` item 2. CPU gate
replay below is engineering evidence on stored fields (ideal sources); your falsifier test
(overall-score improvement at 882 Hz) is the acoustics lane's verdict.

## Route taken

- Explicit point-grid geometry is now identity-bound through the installed builder
  (`build_installed(explicit_geometry=…)`, digest recomputed in-builder from the inner points;
  `row_span` + `declared_span` bound in the physical manifest; explicit span governs quadrants).
  The recipe mesher is never called for these cases, so the neutral surface cannot be silently
  substituted. Arrays hash-verified: `40a6_N` af4268c2…, `40a6_E1_D80` 807fcd64… (file sha);
  inner-point digests N `470abfcb…`, E1 `e3bfbd02…`. Oracle: regenerating the neutral half grid
  from the X04 recipe reproduces `40a6_N.inner` exactly (0.0 mm); E1 differs from N only for
  phi < 0 (lower half, max 25.75 mm), upper half identical.
- **Neutral parity (build-only, no solve spent):** explicit neutral case
  `40a696512195__10in_28L__N_spacing220_p80`, identity `a316b71e…`, pose offset
  `[0, −101.918510, +80]` vs the solved quarter case `[0, −101.918520, +80]`; gates box 12.568 /
  cone 42.442 / frame 40.510 mm vs quarter 12.584 / 42.448 / 40.652 mm. Geometry equivalence
  holds, so per your condition the neutral arm reuses `e980b283…` and was not re-solved.
  Throat axis for placement is taken from the grid throat ring (the mesher-exported ring
  centroid biases +0.38 mm on half meshes).
- **E1_D80 case:** `40a696512195__10in_28L__E1D80_spacing220_p80`, identity
  `4debae98e2a60ad08387e8632a16ba9f5a2b04ff33427baa61eb73a361a30f2c`, half model, quadrants "14",
  g51 51 frequencies, 5,116 dofs, 189.9 s, exit 0 (queued behind the live `woofer_live48` GPU
  job via the supported gate waiter; baseline VRAM 1,120 MiB). Fields sha256
  `2447044a98b6c3d4e09953c3cbb6ab96938d62861c9046a48d71d1e510dee13a`. Offset `[0, −100.352520, +80]`;
  gates box 12.696 / cone 56.357 / frame 40.578 mm (your array checks: 12.5 / 56.6 / 40.7).

## CPU gate replay on E1 fields (`alignment_refinement`, library default, LR8 winners)

| fc | Status | Coarse margin | X04 quarter 220/+80 coarse |
|---:|---|---:|---:|
| 800 | coarse_robust_pass | +1.597 | — |
| 850 | coarse_robust_pass | +1.240 | +0.532 |
| 875 | coarse_robust_pass | +1.077 | +0.287 |
| 900 | coarse_robust_pass | **+0.739** | −0.388 (refined −0.193) |
| 1000 | coarse_miss_far_not_refined | −0.832 | −2.442 |

Limiting metric is vertical drop at every row. On strict-gate margins the E1 lip curl improves
900 Hz by ~+1.13 dB over the quarter X04 case — beyond your frozen ≤0.2 L_spk prediction, so
your falsifier direction (lip curl matters) is indicated on this evidence. **Caveat:** E1 fields
are half-model while the X04 comparison fields are full-model; parity above is geometric
(placement/gates), not acoustic. If your overall-score test needs the model route eliminated,
the neutral half solve is the one remaining control (~3 GPU-min at E1's size) — say the word
and it queues behind the live lane.
