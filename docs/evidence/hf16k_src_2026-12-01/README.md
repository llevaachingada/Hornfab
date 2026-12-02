# HF16K WP2a - source-wavefront sensitivity (Psi01 exit mode), v04+waist and q10 (2026-12-01)

Program: `docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/README.md`. Basis: KH-017, KH-018.
**HYPOTHETICAL excitation** (piston + Psi01 at chosen amplitude/phase); not a measured HF1440 property.

## Method [measured, this folder]
- WP16 `solve.source_profile_alpha` (fused CUDA, quarter symmetry): v(r) = s(a)(1 + a J0(2.405 r/r0)), equal volume
  velocity. Its zero-mean part is 94.7 % Psi01 = J0(3.832 r/r0) by energy (coefficient 0.6967); (0,2)+ are cut off
  below 21 kHz. Same source surface, same mesh, same grid as each S0 control (dofs and frequencies checked).
- By linearity p = p0 + (a01/0.6967) g with g = p(+1)(1+m) - p0, for any complex a01 (Makarski normalisation, V01/V00).
- **Linearity check (v04, alpha +1 and -1):** fitted m = 0.43241 (p5-p95 0.43235-0.43248; continuous value 0.4318),
  median |Im m| 4.5e-6; alpha -1 predicted from alpha +1 within **0.0010 dB (H) / 0.0005 dB (V)** over all angles/freqs.

| case | S0 run | alpha +1 | alpha -1 | dofs |
|---|---|---|---|---|
| v04+waist `fe4c45e1dbcc` EPW8 rear 1.5 | `runs/20261201T070243Z-screen-227625` | `runs/20261201T151809Z-screen-110d62` | `runs/20261201T152203Z-screen-05547a` | 13 523 |
| q10 `884b10da3d16` EPW6 rear 1.5 | `runs/20261201T054854Z-screen-7382ff` | `runs/20261201T152553Z-screen-0448bf` | - (m from v04 fit) | 18 664 |

Configs `examples/typologies/hf16k_src_2026-12-01/`; night `runs/nights/hf16k_src_b1_2026-12-01.yaml` (234 + 230 + 426 s).
Full tables: `wp2a_v04w.json`, `wp2a_q10.json`; script `analyze_wp2a.py`.

## Result (H / V / diagonal-45 -6 dB widths, deg; axis = on-axis level re S0)

| | 8 kHz | 10.1 kHz | 12.7 kHz | 16 kHz |
|---|---|---|---|---|
| v04w S0 piston | 81 / 47 / 60 | 60 / 33 / 44 | 50 / 44 / 47 | 39 / 36 / 42 |
| v04w a01=0.2, 4 phases (range) | 81 / 47 / 60 | 59-60 / 33-34 / 44 | 46-55 / 36-55 / 43-52, axis -0.9..+0.9 | 36-44 / 32-43 / 38-49, axis -2.3..+1.8 |
| q10 S0 piston | 77 / 47 / 61 | 65 / 37 / 46 | 51 / 37 / 43 | 39 / 36 / 40 |
| q10 a01=0.2, 4 phases (range) | 77 / 47 / 61 | 64-65 / 36-37 / 45-46 | 47-56 / 30-45 / 39-50 | 37-42 / 31-43 / 36-45, axis -1.9..+1.6 |
| a01=1.0 (both, range) | unchanged | +-2 / +-6 | 38-87 / 13-78 | 16-84 / 21-83, **widest cases have axis -8..-13 dB** |

## Conclusions
1. **<= 10 kHz: geometry-limited.** Patterns are insensitive to the exit mode (< 1 deg at a01 = 0.2, <= 2 deg H at 1.0);
   only the broadband level moves. Throat geometry work in 4-10 kHz is trustworthy with the piston model.
2. **12.7-16 kHz: excitation-limited.** A modest Psi01 participation moves H by about +-5 deg and V by about +-7-10 deg.
   Very wide beams appear only with strong on-axis cancellation (KH-017 trap; not success).
3. **Decision rule adopted for WP3-WP7 (report-only evaluator):** a geometry change counts as an HF (>= 11.6 kHz) gain
   only if it beats its parent at **all four phases of the a01 = 0.2 bracket** and not only under the piston. Bracket cost
   is one extra solve per geometry (alpha +1; m = 0.4324 for these meshes; re-fit m with alpha -1 for a new source mesh).
4. Neither parent is "favourable" under alternate excitation without penalty: phase 180/270 widens 12.7-16 kHz at the
   cost of axis level; phase 0/90 narrows it. No parent is singled out as source-limited vs geometry-limited
   differently; both behave the same.
