# Lane A — A7 status at the owner split (2026-12-12)

**Owner decision:** finish only the running 6D audit (≤30 min), start no more GPU jobs, leave
the Rev6 PAUSE and queue untouched, save results/resume commands, draft A9, prepare A10, no push.
Lane A handles the PAUSE/queue; this document does not modify them.

## GPU loop / lock

- The only GPU process at the split was the 6D audit launched from this session
  (`A7/6d/m1_*`, `m2_*`, `m4_*`). It completed; **no further GPU job was started**.
- **Loop ended:** shell pid 15032 exited, `runs/.gpu.lock` is **free**, no `julia.exe` host
  remains, VRAM 1170 MiB (desktop baseline). The Rev6 `PAUSE` file and queue were **not touched**.
- Measured A7 spend including the 6D tail: **0.972 GPU-h** (sum of memwatch walls, including the
  failed fused-host attempts); peak dedicated **4362 MiB**, WDDM shared peak 80 MiB,
  **0 MiB spill** on every job. Cap 3.0 GPU-h.
- 6D completion: six arms, all exit 0, no spill (walls 297/358/334/333/363/331 s; peaks
  2442/3850/2634/3274/2762/3434 MiB).

## Results (A7, measured)

| Item | Result |
|---|---|
| 6A analytic | **PASS**; R(ka) spread 0.020 dB (bar 0.5), monotone convergence, 74.9 s, peak 252 MiB |
| 6M band A | EPW 3/4/6/8/10 all solved for 4 C-M; EPW 10 refused only M2 (DOF) and M4 (geometry) |
| 6M band B | EPW 3/4/6/7/8 solved; M2 B7/B8 refused (DOF), M3 B8 refused (DOF), M4 B7/B8 refused (geometry/DOF) |
| **EPW_A** | **6** (EPW 6 and 8 pass vs EPW 10) |
| **EPW_B** | **6** (EPW 6 and 7 pass vs each design's highest fitting arm) |
| Screening gate | A: max \|ΔBW\| 0.0788°, median 0.027°; B: 0.0433°/0.0115°; \|ΔDI\| ≤ 0.0055 dB; \|Δon-axis\| ≤ 0.0144 dB; \|ΔRe z\| ≤ 0.00112 |
| Convergence sanity | **92.7 %** band A, **84.4 %** band B (≥80 % → both converged) |
| O1 (181 vs 73 angles) | max \|ΔBW\| **0.0772°** H / 0.0687° V (< 1.0°) → keep the run's angular sampling |
| O2 (4096 vs 1024 balloon) | max \|ΔDI\| **0.421 dB** (> 0.2) → HF bands **must use 4096 balloon points** |
| 6D dense audit | **completed**, six arms exit 0. Combining A+B gives material HF failures on all three C-M designs: M1 hf_rms H 27.97° / V 10.96°, collapse H+V; M2 30.73° / 11.93°, collapse H; M4 22.75° / 11.34°, collapse H+V. The dense-vs-6 pts/oct comparison is **not assessable** (no full 6 pts/oct comparator was run), so the 8 pts/oct rule remains provisional. |

## What was skipped (owner split)

- **A7.7 quadrature bench** (WP-S1) and **A7.8 batching at small N** — not run. Gate **G-S is
  not evaluated**; the far-pair entry error remains the documented aggregate proxy.
- **A8 / 6X** bempp cross-solve — not started (needs a quiet PC). Gate G-V is incomplete until
  6X and 6D finish; no `hf_verified` claim.
- **A7 full rough full-band arm** and **Gate R** — not run; only the rough low-band arms exist.
  `rough_full_v1` is not earned.
- **A10** — prepared only; waits for the owner's ≈2 h window.

## Exact resume commands

All from `$W`, canonical roots, `HORNLAB_GPU_LOCK=refuse`:

```powershell
# A7.7 quadrature bench (M1, M2 band-B meshes at EPW_B=6)
& $PY tools/bench/beat_quadrature_bench.py --mesh-dir "$OUT\A7\6m\bandB_epw6\04d3561b8b20,$OUT\A7\6m\bandB_epw6\099892745abd" --orders 1,2,4 --runs-root $C\runs --cache-dir $C\cache --out "$OUT\A7\bench\quadrature_epw6"

# A7.8 batching at small N (canonical copy, PYTHONPATH cleared)
Remove-Item Env:PYTHONPATH; Push-Location $C
& $PY tools\bench\throughput_matrix.py --config "$C\runs\20261210T081511Z-screen-cb8e6f\config.yaml" --mesh "$W\research_runs\hf_speed_2026-12-11\laneA\A7\6m\bandB_epw6\04d3561b8b20\bands\B\mesh.msh" --freq-sets 12 --batch-sizes 1,4,12 --out "$W\research_runs\hf_speed_2026-12-11\laneA\A7\batch"
Pop-Location; $env:PYTHONPATH = $W

# A8/6X (CPU, quiet PC, free RAM >= 16 GiB; EPW_A=EPW_B=6)
& $PY tools/hf/hf_band_audit.py --run "$C\runs\20261210T081511Z-screen-cb8e6f" --designs 04d3561b8b20 --profile ext --epw-a 6 --epw-b 6 --backend bempp_cpu --freqs 12699.21,17959.39 --timeout-s 5400 --runs-root $C\runs --cache-dir $C\cache --out "$OUT\A8\m1_epw6_6"
& $PY tools/hf/hf_band_audit.py --run "$C\runs\20261209T031550Z-screen-fd61c9" --designs 099892745abd --profile ext --epw-a 6 --epw-b 6 --backend bempp_cpu --freqs 12699.21 --timeout-s 5400 --runs-root $C\runs --cache-dir $C\cache --out "$OUT\A8\m2_epw6_6"

# A10 (owner window; see A10_PLAN.md)
```

## Code/validation note

The A7 run found and fixed a real CLI blocker: `hf_band_audit._backend_for` did not pass
`solve.cuda_fused` to `BeatBackend`, so it warmed a non-fused host and the fused-path sanity
check refused it. Fixed with a mixed-cohort guard; focused A-2 tests now **73 passed, 0 skipped**.
**Not committed/pushed** per the owner's split instruction.
