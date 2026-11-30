# Photo-throat GPU screen + report-only directional diagnostics (2026-11-28)

Screening tier only: 8 kHz mesh, EPW 6, ideal uniform source, quarter symmetry. Not convergence-proven. Not a ranking.

## What ran

| | |
|---|---|
| Runner | `tools/geometry/solve_directional_photo_screen.py`: thin wrapper over the shared `solve_directional_vneck_screen.main` with full mesh SHA256 pins. Every case ran `--check` first, then `HORNLAB_GPU_LOCK=refuse`, one case per child, under `tools/bench/run_with_memwatch.py`. |
| Output | `runs/directional_sculpt_photo_throat_screen_2026-11-28_r1/<case>/{mesh.msh,response.npz,traces.npz,metrics.json,result.json}`, plus `<case>.log` and `<case>_memory.json`. |
| Control | E6 was **not** re-solved. Its control is the saved `runs/directional_sculpt_relief_screen_2026-11-28/E6_replay` (same brief, solve hash and runner). |
| Identity | Brief `room_landscape_80x50_700_hf1440_v11cd.yaml`, sha256 `dbd37f9c…1bde`. Solve `ca3243f60c10`; 18 frequencies 250–8000 Hz; 16×32 balloon at 10 m; `yz+xz`; BEAT CUDA. `lib_shas` hornlab_search `ce140a67` (committed code only; the runner and builders are working-tree files). |
| Process | A first launch from Git Bash died at `import numpy` in the child, before the lock, mesh copy or solve, so nothing was written. Its logs were removed and it was relaunched from PowerShell. |

### Mesh pins and source

| Case | Input mesh SHA256 | P1 | Source cap | Solve s |
|---|---|---:|---|---:|
| E6_replay | `483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a` | 4195 | 208 tri (reference) | 48.5 |
| V_channel | `2ddf6c85341d205a3978db33aead4ff1303d2256afc58fb632fe373274540a46` | 4201 | 195 tri, **retessellated** (node gap 1.22 mm, area Δ +9.6e-5 mm²) | 63.6 |
| V_channel_H_round | `cf997ef9618bc173ac2f0491a2127deeced2316ee58aaa9611634677f4dab84e` | 4140 | 195 tri, **retessellated** (same) | 64.3 |
| V_channel_H_long | `6220ab85c460a3b4f142c9caab9db53ff4adf91c079f4ef3568e46ce49219b98` | 4240 | 208 tri, connectivity = E6 | 62.8 |

The photo cases also recompute the outer shell. Their exterior boundary is therefore not identical to E6. The relief scoops keep the V shell fixed.

## v11 terms (raw, from `result.json`; lower is better except `rez_min_from_fx`)

| Case | J | diag | dislope | distd | flat | load | offaxis_smooth | cd_lw | cd_di_std | di_rough | rez_min |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E6_replay | 8.1201 | 7.212 | 4.644 | 1.867 | .929 | .801 | .997 | .280 | 1.895 | .373 | .464 |
| V_scoop_1p6 | 7.9781 | 6.994 | 4.371 | 1.828 | .913 | .783 | 1.019 | .276 | 1.866 | .438 | .467 |
| V_channel | 7.8415 | 6.630 | 3.682 | 1.756 | .942 | .745 | 1.161 | .277 | 1.811 | .657 | .473 |
| **V_channel_H_round** | **7.4453** | 6.618 | 3.526 | 1.727 | .984 | .779 | .855 | .241 | 1.766 | .666 | .472 |
| V_channel_H_long | 7.5420 | 6.557 | 3.685 | 1.743 | .935 | .740 | .910 | .256 | 1.790 | .620 | .488 |

`f11_hz` and `loaded_hi_hz` are 5600 Hz for all cases.

## Directional diagnostics (`python -m tools.analysis.directional_report`, all 7 responses)

| | |
|---|---|
| Command | `--band xo 600 1200 --band mid 1200 4000 --band hf 4000 8000 --target-ellipse 80 50 0` |
| Sidecars | `report/<case>.json` |
| Cohort tables | `tools/analysis/directional_cohort_compare.py` → `report/table.csv` (case × frequency: −3/−6/−10 dB widths at φ 0/22.5/45/67.5/90, DI, ellipse fit, φ-harmonics a2/a4/a6 at θ 30/45, Re/Im z_throat, lobe solid angle and islands, axis level) and `report/summary.json` (band means and Δ vs E6) |
| Plot | `report/cohort.png` (common axes, Δ rows) |
| Views | `views_sheet.png`: owner photo beside E6 and the 3 photo meshes (front, 3/4, mean curvature; fixed scale) |

### Main finding: every difference sits at 6.2 and 8 kHz [measured]

From 250 Hz to 4.8 kHz, all seven cases agree to within about 1° of −6 dB width and 0.1 dB of DI at every azimuth. The 700–1100 Hz crossover band is unchanged (Δ ≤ 0.04 in every reported quantity).

| at 8000 Hz | −3 dB H / V | −6 dB H / 45 / V | DI | axis dB (unit v) |
|---|---|---|---:|---:|
| E6_replay | 41.4 / 30.6 | 60.5 / 45.9 / 44.2 | 14.8 | 100.07 |
| V_channel | 39.0 / **45.7** | 58.3 / 56.2 / 58.1 | 13.2 | 98.84 |
| V_channel_H_round | 50.1 / 41.4 | 65.9 / 55.8 / 54.6 | 13.1 | 98.76 |
| V_channel_H_long | 48.3 / 41.5 | 64.0 / 55.2 / 54.9 | 13.2 | 98.91 |

What this means:
- The J gains are earned almost entirely at the **one frequency equal to the mesh f_max**, where the outer mesh is at its nominal 6 EPW. Accuracy there is lowest.
- In `V_channel` at 8 kHz the vertical −3 dB width is *wider* than the horizontal, and the axis level is 1.2 dB lower. That reads as an on-axis dip (pattern inversion), not improved vertical control.
- The H pinches restore H > V at 8 kHz and widen H by 4–9° at 6.2–8 kHz, which is the intended direction.
- The relief scoops act the same way but more weakly: V +0.7 to +1.35° in the 4–8 kHz band mean.
- This is consistent with the shapes acting only above the throat's first non-plane mode region (an 18 mm rigid duct has its m=1 mode at about 5.6 kHz). That is a hypothesis, not a proof. Odd modes are excluded by the symmetric quarter model.

**Conclusion:** no case may be called better until a mesh-convergence pair confirms the 6–8 kHz behaviour. The ranking H_round < H_long < channel < scoops < E6 is provisional.

## Tests (fresh, this session)

- `pytest -p no:cacheprovider` passed on v2, v3, v3_fidelity, relief, photo_throat, directional_report, metrics_loading, metrics_reflection and throat_sculpt_geometry (83 tests).
- `tests/test_directional_sculpt_photo_throat.py` first failed with an IndexError. Its fixture took `preview.build(e6)[3]` (psi) where the builder uses `[4]` (info). The fixture is fixed and both tests pass.

## Mesh convergence: E6 vs V_channel_H_round (run 2026-11-28, ~23:20 EST) [measured]

### Ladder

| | |
|---|---|
| Meshes | `tools/geometry/directional_convergence_meshes.py` re-meshes the **saved** `rows.npz` grids into `runs/directional_sculpt_convergence_2026-11-28/`. |
| Route proof | The EPW 6 rebuild of each case is **byte-identical** to its screen mesh. |
| Refused | The pinned mirror-plane guard refused EPW 9, 11, 12 and 13 for both cases, and EPW 10 for E6 at throat scales 0.4–0.6. The guard was kept on. |
| Ladder | Therefore: L1 EPW 6 / throat 0.5 (screen), L2 EPW 8 / 0.5, L3 EPW 10 / 0.75. L3's throat (1.61 mm) is coarser than L2's (1.34 mm), but its body and mouth are finer (4.29 mm vs 5.36 mm). |
| Solves | `tools/geometry/solve_directional_convergence.py` is the shared runner with only its admission swapped. Same brief, solve `ca3243f60c10`, same 18 frequencies and 16×32 balloon. Lock `refuse`, run serially. |
| Output | `runs/directional_sculpt_convergence_screen_2026-11-28/<case>/` |
| Source cap | Retessellated at each level (+0.34 to +0.77 mm² toward π·18²) and identical between the two cases at the same level. |

| Case | Mesh SHA256 | P1 | J v11 | Solve s |
|---|---|---:|---:|---:|
| E6 L1 | `483d3268…be4a` | 4195 | 8.1201 | 48.5 |
| E6 L2 | `765ec37c7048ec40638cd84dddf7e04d923dd40921b2f7b8ebd8ccfe0ca245e1` | 6385 | 8.1025 | 67.1 |
| E6 L3 | `fab913fa1d9482b3db2f8c5ebe4d1127c24ab7f5a31aae7c339d622d4d125cad` | 8486 | 8.1013 | 93.3 |
| H_round L1 | `cf997ef9…4e` | 4140 | 7.4453 | 64.3 |
| H_round L2 | `cca4b37f20c7807cf8a5693116b96aac176a3d0edd42152c9cbaa2d1759e1d89` | 6336 | 7.4465 | 66.6 |
| H_round L3 | `2cd2ac373f268195f8ba5424bd7fe30b3c8b1d82000055de16d1ba341593511a` | 8460 | 7.4521 | 93.0 |

### Result

Tolerances were declared before the refined results were read: −6 dB width ±3° at each azimuth, DI ±0.25 dB, axis ±0.5 dB. Script: `python -m tools.analysis.directional_convergence_compare report/` → `report/convergence.{json,png}`.

| Check | Result |
|---|---|
| Level drift, any pair of levels, all 18 frequencies | worst −6 dB width 0.23° (E6 V at 8 kHz), DI 0.03 dB, axis 0.02 dB. **0 frequencies fail any tolerance.** |
| ΔJ (H_round − E6) | L1 −0.675, L2 −0.656, L3 −0.649 |
| Spread of the effect across levels | −6 dB width ≤ 0.21°, DI ≤ 0.014 dB, axis ≤ 0.015 dB |

Effect (H_round − E6), same at every level to within 0.2°:

| | −6 dB H | 22.5° | 45° | 67.5° | V | DI | axis |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4832 Hz | −0.9 | −0.6 | −0.3 | +0.1 | +0.3 | +0.05 | +0.1 |
| 6218 Hz | +4.1 | +2.3 | +1.5 | +1.9 | +1.9 | −0.35 | +0.1 |
| 8000 Hz | +5.3 | +7.3 | +9.9 | +10.7 | +10.3 | −1.65 | −1.3 |

**Conclusion:** the 6.2–8 kHz differences are **not** a mesh-density artefact at this frequency set.

That does not make them good:
- At 8 kHz H_round widens every azimuth, most of all the diagonals and V (+10°).
- It lowers on-axis level 1.3 dB and DI 1.65 dB.
- J rewards this. Whether it is desirable control or an on-axis dip needs a denser sweep.

### Still unproven

- **No samples between 6218 and 8000 Hz, or above 8 kHz.** The effect could be a narrow feature caught by a single sample. A dense 5–12 kHz sweep is needed, which requires a 12 kHz mesh and a new solve identity.
- Every mesh here was built for 8 kHz.
- The ideal source and quarter symmetry exclude odd modes.
- The photo cases recompute the outer shell, so the exterior is not identical to E6.

## Not done / next (needs owner OK for GPU)

1. **Dense HF sweep** for E6 and V_channel_H_round on a 12 kHz mesh: about 1/12-octave from 4 to 12 kHz, plus trace planes at the dip frequencies. This decides whether the 8 kHz widening is broadband or a notch.
2. A clean same-precursor long/short H pair (brief P1), and one diagonal-compensation arm on the best photo case.
3. Trace-field H/V/45° planes at 6.2 and 8 kHz, to check the on-axis dip in `V_channel`.

## 4–12 kHz sweep: E6 vs V_channel_H_round (run 2026-11-28, ~23:30 EST) [measured]

### Setup

| | |
|---|---|
| Solve | `14daeb1450c9`: the screen spec with only the frequency list replaced. 23 frequencies: `geomspace(4000, 12000, 20)` (about 1/12 octave) plus 4832.36, 6217.63 and 8000. |
| Runner | `python -m tools.geometry.solve_directional_convergence <case> --hf-sweep`, **report-only** (no v11 J; v11 is defined on the brief band). The shared runner gained `freqs_hz=` and `score=False`. Its default path still resolves to `ca3243f60c10` / 18 frequencies, and the vneck and relief tests pass. |
| Output | `runs/directional_sculpt_hf_sweep_2026-11-28/<case>/{response,traces}.npz` |
| Meshes | The admitted L3 (EPW 10 / throat 0.75; mouth 4.29 mm ≈ 6.7 EPW at 12 kHz) is primary. L2 (EPW 8; ≈ 5.3 EPW at 12 kHz) is the cross-check. |
| Readout | `python -m tools.analysis.directional_hf_sweep_compare report/` → `report/hf_sweep.{json,png}`; sidecars `report/hf_<case>.json` |

### Convergence

L2 vs L3, every frequency to 12 kHz: worst width difference 0.19°, DI 0.02 dB, axis 0.02 dB. **No frequency fails the predeclared tolerances.**

### What the sweep shows (L3)

| | |
|---|---|
| 4.0–5.3 kHz | Same within about 1°. |
| **5.3–7.5 kHz** | **Broadband H gain.** E6's H −6 dB width collapses 66 → 61°. H_round holds 66–70° (+1 → +9°). V changes by +1–2°, DI by −0.2 to −0.8 dB, and the axis stays within 0.2 dB. This is the intended effect toward the 80° H target, and it spans 9 samples. |
| **7.5–8.5 kHz** | **A narrow transitional event in H_round.** V jumps 45 → 55° at 7.6–8 kHz with a 1.4 dB axis dip. By 8.5 kHz it reverses: H −6 dB is 47°, H −3 dB is 30°. The old screen's single 8 kHz sample landed on this transition, so the screen J gain is partly an artefact of where that sample fell. |
| **8.5–10 kHz** | **Narrowing (beaming).** Both horns beam: E6 at 9.5–10 kHz (V −6 dB 30–34°, DI 16.1). H_round's narrowing starts about 1 kHz lower and goes deeper: at 9 kHz H 51 / 45° 30 / V 27°, DI 17.9, axis +2.2 dB. |
| 10.7–11.3 kHz | H_round is wider again (H +8–9°). |
| 12 kHz | Similar. |

### Meaning

- The H pinch with the V channel gives real, mesh-converged H width from 5.3 to 7.5 kHz.
- It also moves the existing 9–10 kHz narrowing down to about 8.5–9 kHz and makes it worse. The 18-frequency screen (top sample 8 kHz) cannot see this, so screen J alone must not rank HF throat sculpts.
- The physical cause is not yet attributed. It could be a non-plane mode of the throat or neck, or an interference with the return. Trace-field planes would tell, at 7.5, 8.0, 8.5, 9.0 and 9.5 kHz (CPU only, from the saved traces).
- Still not tested: odd modes, which the symmetric quarter model excludes, and a real driver source in place of the ideal one.
