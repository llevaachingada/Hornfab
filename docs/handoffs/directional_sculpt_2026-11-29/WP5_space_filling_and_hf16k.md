# WP5 — Space-filling wave generator (T7) and 16 kHz tier proposal (T10). CPU only, no git, no GPU. Round 2.

**Read first:**
- the plan §4 (campaign design, "space-filling first") and §8;
- `tools/geometry/directional_wave_next.py` (`COORDS`, bounds, `variant_sha` dedup);
- the runbook §5 (convergence);
- the v2 fidelity / mesh-adequacy notes in `docs/knowledge/typologies/directional_sculpt_rx.md`.

## Tasks
1. **`tools/geometry/directional_wave_sobol.py`.** Same interface style as `directional_wave_next`.
   - Inputs: parent incumbent or explicit terms template, coordinates (names from `COORDS` or the `g_dst_*` / `g_dt2_*` knobs), `--n ≤ 12`, `--seed`.
   - Output: a wave YAML of scrambled-Sobol (scipy.stats.qmc) points inside the bounds.
   - Skip already-built `variant_sha256` values across the given banks; print the discrepancy and coverage metrics.
   - Deterministic for a fixed seed.
   - Tests: determinism, bounds, dedup.
2. **`docs/plan/HF16K_TIER_PROPOSAL_2026-11-29.md`** (owner decision document; **propose, do not change caps**).
   - Measured facts to build on:
     - 8 kHz meshes at EPW 10 / throat 0.75 meet 12 kHz EPW 6 sizing.
     - The CUDA mesh budget guard is `FMAX_MESH_DOFS = 8900` (`tools/geometry/solve_sculpted_v11.py`).
     - The 16 kHz half model was 42–47k triangles in the v2 pilot.
     - The mirror-plane guard refuses many fine quarter meshes.
   - On CPU, estimate the DOF and triangle counts and the expected solve time for a 16 kHz tier on E6 and H_only:
     - quarter vs half model;
     - EPW 6 at f_max 16 kHz, plus a local throat refinement option.
     - Build meshes CPU-only with `tools/geometry/directional_convergence_meshes.py` variants or the v2 bank `--fmax 16000 --span half` route into `scratch/`. Record refusals.
   - Recommend one tier and the owner decisions it needs: the DOF cap, the solve identity, and the frequency list 8–16 kHz at 1/12 octave.

## Deliverables
- The files listed under WP5.
- The scratch mesh table (paths, SHA, counts, refusals).
