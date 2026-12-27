# Lane B orchestrator — HELIOS study and FDTD (k-Wave) spike

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

2026-12-11 ET · Executes Lane B of
[`HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md`](../plan/HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md)
("the plan"). The engineering choices in plan §4 are settled: engine, wall model, symmetry,
source, recording, far field, grids and designs. You execute them; you never swap the engine or
relax a gate. A real gap → `NOTES_FOR_SENIOR.md` in the canonical checkout (append-only), then
stop that line.

**This lane is a capped spike with a strict adoption rule.** FDTD is adopted as a rough-pass
candidate only if it reaches Gate-R-level accuracy at ≤ 0.5× Lane A's measured rough-BEM time.
A clean "CLOSED, here is why" is a successful outcome.

## 0. Session setup (PowerShell)

```powershell
$C   = "C:\Users\hunte\Hrns\hornlab-search"
$W   = "$C\.claude\worktrees\hf-research"
$PY  = "$C\.venv\Scripts\python.exe"           # BEM side: far field, comparisons, hf_report
$FPY = "$W\.venv-fdtd\Scripts\python.exe"      # FDTD side: k-Wave, trimesh
Set-Location $W
$env:PYTHONPATH = $W
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
& $PY "$C\tools\night_status.py" --since-hours 24
```

## 1. Rules

1. Edit only Lane B files (plan §5): `tools/fdtd/**` (including `tools/fdtd/engine_tests/`),
   `tests/test_fdtd_bem_side.py`,
   `docs/research/HELIOS_*`, `docs/evidence/hf_speed_2026-12-11/laneB/**`, `.venv-fdtd`,
   `third_party_readonly/`, `research_runs/hf_speed_2026-12-11/laneB/**`. Lane A files
   (including `hornlab_search/**` and `tools/hf/**`) are read-only to you; import them.
2. Installs go into `.venv-fdtd` only. Never touch the canonical `.venv`, `bayes-venv`, forks,
   queues, locks or caches.
3. HELIOS has no license: read it, cite file paths, learn ideas. Never execute it, never copy its
   code or text into HornFab files.
4. Do not write an FDTD/PSTD update kernel, a mesher or a Green's function (hard rule 2). k-Wave
   solves, `trimesh` voxelizes, and `hornlab_bempp_bem` computes the far field.
5. GPU jobs: only after Lane A window 1 has finished (its REPORT or A7 receipt exists), only in
   an owner-opened window, one job at a time, through `tools/hf/research_env.gpu_job()` (canonical
   lock, `HORNLAB_GPU_LOCK=refuse`). If a live GPU holder exists: report "waiting for GPU window",
   stop.
6. CPU work: at most one heavy process, and never at the same time as Lane A's bempp cross-solve
   (A8). Defer if free RAM < 8 GiB or sustained CPU > 70 %.
7. No git commands except `status`/`diff`. Paste real bytes. Label `[measured]`/`[inferred]`.

## 2. Sequence

```
B0 study (read-only agent) ─────────────────────────────────────────────► study doc
B1 env (you) ─► B2 adapters (B-1) ─► B3 CPU proof F-0 (you) ─► wait for Lane A A7 references
                                                     ─► B4 GPU spike (≤ 1 GPU-h) ─► B5 verdict
```

## 3. Your steps

**B0 — dispatch the study agent first** (brief §4). It needs:

```powershell
git clone --depth 1 https://github.com/officialnico/helios "$W\third_party_readonly\helios"
git -C "$W\third_party_readonly\helios" rev-parse HEAD   # record in the study
```

The owner authorized this download for read-only study (2026-12-11 conversation). Never run
anything from it.

**B1 — environment.**

```powershell
& "C:\Users\hunte\AppData\Local\Programs\Python\Python312\python.exe" -m venv "$W\.venv-fdtd"
& $FPY -m pip install --upgrade pip
& $FPY -m pip install "k-wave-python==0.6.2" trimesh h5py scipy numpy rtree pytest
& $FPY -m pip freeze | Out-File -Encoding utf8 "$W\research_runs\hf_speed_2026-12-11\laneB\ENV_freeze.txt"
& $FPY -c "import kwave, trimesh, numpy; print(kwave.__version__, trimesh.__version__, numpy.__version__)"
```

k-wave-python downloads the k-Wave C++/CUDA binaries on first use. Record the binary
version, path and sha256 in `research_runs/hf_speed_2026-12-11/laneB/ENV.md`. If the first-use
download is refused or fails twice, stop and report (no manual binary hunting). CPU smoke test:
a 64³ homogeneous grid, point source, 200 steps, run with the CPU (OMP) binary. Paste its timing
line.

**Dispatch B-1 (brief §4) after B1 passes.**

**B3 — CPU proof F-0 (after B-1 lands B2 with green tests).** Using the CPU binary at a coarse
grid:
- a pulsating sphere (ka ≤ 3), far field vs the analytic monopole, ≤ 0.5 dB;
- the same case in a quarter domain with mirror slabs vs a full domain, ≤ 0.3 dB;
- wall density 100× vs 1,000×: pick 1,000× unless they differ by > 0.1 dB.

Also run the voxelization checks on M1 and M4 (volume within 2 %, flood-fill leak test).
Kill switch: F-0 not passed within 3 agent-hours after B2 lands, or the same blocker twice →
CLOSED (structural or tooling) with the reason. Then consider plan §4 fallback 1 once; fallback
2 is an owner question only.

**B4 — GPU spike (≤ 1 GPU-h; window + Lane A A7 references required).** Follow the
`hornlab-gpu-job` skill: baseline, memwatch with shared usage, verified shutdown. Matrix, in
this order, stopping early if a gate fails:
1. F-1: pulsating sphere at the ka equivalent to 18 kHz on the M1 grid scale, PPW 4/6/8.
2. F-2: M1 and M4 at PPW 4, 6, 8 (stop at the first PPW that passes), compared with Lane A's
   resolved `hf_ext` and legacy responses on the 1–18 kHz cuts through `hf_report.compute`.
3. F-3: the passing PPW with a second random sub-cell offset.
4. F-4: end-to-end wall time (voxelize + solve + far field) at the passing PPW vs Lane A's
   measured `rough_full_epw4` s/candidate on M1 (from Lane A's A7/A11 receipt).

**B5 — verdict.** Write `docs/evidence/hf_speed_2026-12-11/laneB/REPORT.md`: F-0..F-4 tables
with numbers; verdict **ADOPT-AS-ROUGH-CANDIDATE** (all pass, joins Gate R in a later window
with owner approval) or **CLOSED: <measured reason>**; GPU-h/CPU-h spent; lessons from B0 that
apply to HornFab (forwarded to the parent for Lane A or later plans).

## 4. Agent briefs

### B0 — `horn-research` (read-only)

> Study the read-only clone at `third_party_readonly/helios` (commit recorded by the
> orchestrator). Write `docs/research/HELIOS_SENIOR_STUDY_2026-12-11.md` (your only file).
>
> Sections:
> 1. Solver: scheme, grid, CFL, precision, cut-cell α/β method, quarter symmetry, CFS-CPML,
>    source, early stop, recording, DFT, impedance.
> 2. Geometry: Bernstein × cos(mθ) parameterization, projection constraints, voxelizer cost
>    history.
> 3. Far field: nested-shell Kirchhoff, its forward-hemisphere limitation, sampling density.
> 4. Scoring: every term with weight/σ, held-out metrics, `scored_regression`,
>    `dominant_term`, `_first_populated`.
> 5. Optimizer: CMA settings, restart rule, projection, Webster filter, evaluations per hour.
> 6. Validation evidence and what is missing (no BEM, no measurement).
> 7. Both documented failures (grid exploitation, objective gaming) with numbers.
> 8. **Lessons for HornFab**, ranked by value/cost and labelled ADOPT-IDEA / ALREADY-HAVE /
>    NOT-APPLICABLE, each with the HornFab file it would touch. At minimum cover the guards
>    (Lane A's A1 implements them), the incumbent grid-convergence rule (Lane A rough-pass
>    confirmation), projection-vs-penalty, Webster pre-filter (HornFab has BEM throat-loading
>    terms) and the parameterization.
> 9. Its throughput at 8 kHz scaled to 18 kHz, with arithmetic. State as [inferred].
>
> Cite file paths and line ranges. Quote at most one sentence. Copy no code. No license means
> no reuse.

### B-1 — `horn-acoustics` (writer)

> Env: §0 of `docs/handoffs/HF_SPEED_LANE_B_ORCHESTRATOR_2026-12-11.md`. FDTD-side modules run
> under `$FPY`; the far field and comparison run under `$PY` with `PYTHONPATH` = worktree. The
> two exchange data through `.npz` files under `research_runs/hf_speed_2026-12-11/laneB/`.
> Implement plan §4 "Settled engineering choices" exactly.
>
> Files:
> - `tools/fdtd/voxelize.py` (`$FPY`): mirror the quarter `.msh` to the full closed surface,
>   voxelize the solid with trimesh at `dx`, enforce ≥ 1 solid voxel across walls (record
>   thickening), crop to the quarter domain, report solid volume vs mesh volume, and run a
>   flood-fill leak test (inner air must connect to the outside only through the mouth plane).
> - `tools/fdtd/kwave_run.py` (`$FPY`): build `kWaveGrid`, medium (c = 343, ρ = 1.2;
>   wall ρ × 1,000), mirror slabs at x = 0 and y = 0, `pml_size` on open faces only,
>   `pml_inside=False`, `source.u_mask` throat piston with a Gaussian-modulated pulse (−20 dB at
>   20 kHz), Kirchhoff-box sensor recording `p` and `u` (all components), CFL 0.3, 25 ms,
>   seeded sub-cell offset. Options `--device cpu|gpu`, `--ppw`, `--fmax 18000`, `--seed`. GPU
>   runs go through `tools/hf/research_env.gpu_job()`. Output npz + provenance.
> - `tools/fdtd/kirchhoff_box.py` (`$PY`): unfold the quarter box records to a closed full box
>   (mirror rules for p and each u component), triangulate the box surface, FFT to the requested
>   frequencies, and form P1 pressure and DP0 `∂p/∂n = iωρ u·n` (outward n; e^{iωt} convention
>   matched to BEAT, asserted by a synthetic-monopole test).
> - `tools/fdtd/far_field.py` (`$PY`): call
>   `hornlab_bempp_bem.evaluate_exterior_from_traces(...)` at 10 m on the HornFab H/V cut
>   angles; output complex pressure.
> - `tools/fdtd/to_response.py` (`$PY`): build the `Response`-shaped object (`freqs_hz`,
>   `h_angles_deg`, `v_angles_deg`, `spl_h_db`, `spl_v_db`) and run Lane A's
>   `hornlab_search.metrics.hf_report.compute` against the legacy and `hf_ext` references.
>   Also emit per-frequency H/V −6 dB width deltas vs BEAT.
> - `tools/fdtd/README.md`: commands, conventions, limits.
> - Tests are split by interpreter, so nothing is ever skipped for a missing import:
>   - `tests/test_fdtd_bem_side.py` (`$PY`): mirror-unfold symmetry, FFT/normal-derivative sign on
>     an analytic monopole box, far-field call on a tiny box (marked `native`, since it runs
>     bempp), and the `to_response` shape contract.
>   - `tools/fdtd/engine_tests/test_engine_side.py` (`$FPY` only). It lives outside `tests/`,
>     which is the canonical suite's only `testpaths`, so the production suite never collects it
>     and nothing is skipped. It covers voxel volume and leak tests on a synthetic
>     thick-walled cone, and a 32³ k-Wave CPU run.
>
> Run:
> - `& $PY -m pytest tests/test_fdtd_bem_side.py -m "not native" -p no:cacheprovider -q`
> - `& $PY -m pytest tests/test_fdtd_bem_side.py -m native -p no:cacheprovider -q`
> - `& $FPY -m pytest tools/fdtd/engine_tests -p no:cacheprovider -q`
>
> Return: files, both pytest count lines, open issues.

## 5. Receipts to the parent

Per step: id, files, commands with pasted bytes, gate verdicts, GPU-h/CPU-h vs cap. At B5: the
report path plus a 5-line summary, and the B0 study path.
