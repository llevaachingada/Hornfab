# Lane A — A10 status (HF check executed 2026-12-13)

**Gate:** `docs/evidence/campaign_rev6_2026-12-12/lanes/HF_CHECK.md` — `STATE: OPEN` by Lane A at
2026-12-13 18:52 ET (condition 2: `rev6_queue1c` finished 2026-12-12 12:23 exit 1, no controller,
lock pid 39540 dead, GPU idle). A10 claimed 18:52 ET, stopped at a design boundary 21:24:42 ET,
`STATE: DONE` written at closeout.

## GPU window / lock

- Jobs, one fresh process each, all with `HORNLAB_GPU_LOCK=refuse`, `HORNLAB_BEAT_FUSED_BM_CUDA=1`,
  `HORNLAB_BEAT_WORKER_DIR=runs\lanes\gpu\workers`, BLAS threads pinned to 1.
- **Backend confirmed fused CUDA, not a fallback:** `bands/A|B/band_meta.json` → `"backend":
  "beat_cuda"`, `"response_backend": "beat_cuda"`, `solve_spec.extra.cuda_fused = true`;
  `band_solve.json` → `"assembly_path": "fused_cuda"`, `"backend": "cuda"`,
  `"dense_solve_fell_back": false`, `"dense_solve_method": "lu"`, `"message": "Julia direct dense
  solve"`. `nvidia-smi` showed `julia.exe` resident during the solves.
- **Spend:** memwatch walls **100.969 + 1165.750 + 7944.891 s = 2.56 GPU-h** against the 2.5 h
  hard limit (**+3.5 min**). Cause, recorded honestly: at 21:22 the 15th design was in flight and
  finished 21:24:36; the wrapper started the next design's mesh 4 s before the stop took effect, no
  solve ran, and its partial directory was deleted.
- **Peak dedicated VRAM 4042 MiB** (audit; ext passes 1418 MiB), WDDM shared peak 80 MiB,
  **0 MiB spill** on every job. Desktop baseline ~1065 MiB.
- **Closed clean:** audit pid 11324 stopped at the boundary, `hornlab-search gpu-clean` killed the
  orphaned BEAT host (11628, 26364), **0 `julia.exe`**, no `hf_band_audit`/memwatch process remains.
  `runs\.gpu.lock` still names dead pid 11324 — left in place per the never-delete rule; `gpu_lock`
  takes over a dead holder (verified earlier with dead pid 39540).
- **Update 21:31 ET:** the lock was taken over by a live campaign search
  (`hornlab-search search --config examples/typologies/rolled_family_2026-12-12/roll_v2_80x60_cma32.yaml
  --mode screen --resume ...`, lock pid 30040, `julia.exe` host up) — i.e. the GPU went back to the
  queue lane two minutes after this handoff. That is not a Lane A process; nothing was killed or
  altered by Lane A after the handoff.

## Results (measured)

| Job | Cohort | Result | Wall | Peak |
|---|---|---|---:|---:|
| ext finalist | `e914a2d42736` alone | **material failure** (`hf_collapse:h`, `hf_rms>6deg:h`, `hf_rms>6deg:v`); H rms **27.18°**, V rms **9.57°** | 101.0 s | 1418 MiB |
| ext priority | 21 designs (finalist, NEW-01..14, 3 CB-top, 3 CB-extra) | **21/21 material failures**; H rms 26.35–28.62°, V rms 9.23–11.79°; **H collapse 21/21**, V collapse 0/21 | 1165.8 s | 1418 MiB |
| audit top-5 | 19 ordered (top 5 by draft F_hf + every material failure) | **15/15 audited are material failures** at EPW_REF 8; H rms 26.27–27.48°, V rms 9.09–9.94°; H collapse 15/15 | 7944.9 s | 4042 MiB |

- **The Home finalist does not hold its angle above 8 kHz.** H pattern collapses; V fails the 6°
  rms bar without collapsing. Nothing in the cohort is material-failure free, so the owner statement
  "a horn failing above 8 kHz is not ready to build" applies to every A10 candidate as scored.
- **Every reading above ~11.6 kHz is ideal-source** (no driver/directivity model), i.e. an upper
  bound on real performance.

## Gate G-B (as written in the plan)

| Claim | Value |
|---|---|
| Material-failure rate | **21/21 = 100 %** (ext, EPW 6/6); 15/15 on the dense audit |
| Top 3 by draft F_hf | NEW-05 `56259ce50af8`, NEW-11 `53493c0c9f9d`, CB-top `0318e857e0bf` |
| Their rank by low-band `fit_w1_v1` | **6th, 12th, 16th** of 19 |
| Spearman(draft F_hf, fit_w1_v1) | **0.119** (n = 19) |

**Reading:** `draft F_hf` does not discriminate in this cohort — with every design carrying the
same collapse/rms penalties it is dominated by the penalty term, and its ordering is almost
unrelated to the low-band fit. Recommendation: keep the HF check as a **pass/fail build gate**; do
not rank or select on `F_hf` as drafted.

## Dense audit vs ext (resolution check)

For the 15 designs audited at EPW_REF 8 (19+14 frequencies) against ext (5+4 frequencies):

- Verdict agreement **15/15** (no design flips between grids).
- Median Δrms (audit − ext) **−0.064° H**, **−0.184° V**; max Δ **−0.039° H**, **−0.140° V**.
- The dense grid never finds a failure the ext grid missed, and its rms is marginally *lower* —
  the coarse ext sampling is not optimistic on this cohort. Ignored-band-null risk is not
  demonstrated here, but the general 6-vs-8 pts/oct comparison (A7 §5.6) is still **not run**.

## Deviation from the written A10 scope

The protocol said "top 5 by draft F_hf + **every** material failure" (19 designs). Stopped at
**15/19** on the owner's instruction at 21:24 ET to return the GPU to the queue:

- all five top-ranked designs, the Home finalist and nine further failures were audited;
- the four unaudited designs were already material failures at ext, and the 15 audited show
  15/15 agreement with ext, so the extra dense runs could not change a verdict or a gate claim;
- remains available as `A10/cohort_audit_remaining.json` (NEW-03, NEW-07, NEW-10, CB-extra
  `cd7f1fa3199c`) — ~35 min at the measured 8.6 min/design.

## Not run (carried forward unchanged)

- **Rough full-band arm / Gate R** — did not fit the window; `rough_full_v1` still not earned.
- **A8 / 6X** CPU same-mesh cross-solve — not run (quiet-PC requirement). Gate G-V incomplete.
- **A7.7 quadrature bench** — not run. Gate G-S not evaluated.
- **Renders of the top 5** — not produced (CPU-only, deferred with the evidence above).
- `EPW_REF = 8`, the 8 pts/oct rule and all A10 verdicts above 11.6 kHz remain **provisional** for
  the same reasons recorded in `A9_PROFILE_DRAFT.md`.

## Exact commands

Reproduce the two completed passes (CPU-only dry check first):

```powershell
$C="C:\Users\hunte\Hrns\hornlab-search"; $W="$C\.claude\worktrees\hf-research"; $PY="$C\.venv\Scripts\python.exe"
$OUT="$W\research_runs\hf_speed_2026-12-11\laneA"; $RUNS="$C\runs"; $CACHE="$C\cache"
$env:PYTHONPATH=$W; $env:HORNLAB_GPU_LOCK="refuse"
$env:HORNLAB_BEAT_WORKER_DIR="$C\runs\lanes\gpu\workers"; $env:HORNLAB_BEAT_FUSED_BM_CUDA="1"

# finalist
& $PY tools/hf/hf_band_audit.py --cohort "$OUT\A10\cohort_finalist.json" --profile ext --epw-a 6 --epw-b 6 --balloon-points 4096 --runs-root $RUNS --cache-dir $CACHE --out "$OUT\A10\ext_finalist"
# 21-design priority cohort
& $PY tools/hf/hf_band_audit.py --cohort "$OUT\A10\cohort_priority.json" --profile ext --epw-a 6 --epw-b 6 --balloon-points 4096 --runs-root $RUNS --cache-dir $CACHE --out "$OUT\A10\ext_priority"
```

Resume only the four unaudited designs (do this when the GPU is free; the 15 finished ones are
skipped by cache):

```powershell
& $PY tools/hf/hf_band_audit.py --cohort "$OUT\A10\cohort_audit_remaining.json" --profile audit --epw-ref 8 --balloon-points 4096 --runs-root $RUNS --cache-dir $CACHE --out "$OUT\A10\audit_top5"
```

## GPU handoff (for Lane A / the queue owner)

GPU is **free and clean** (`gpu-clean` run, 0 `julia.exe`, no lane worker holding it). The Rev6
queue is **stopped**, not waiting: `runs\nights\rev6_queue1c_2026-12-12\queue_state.json` =
`state: stopped`, `running: null`, **15 items pending** (`seedcheck_*`, `seg_hl1_*`, `seg_hl3_*`,
`q1c_identity_end`); its controller exited 2026-12-12 12:23. Relaunching is the queue owner's
call and content; the mechanics are the documented queue recipe, which live-reloads the night file
and never re-runs a completed job:

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 `
  -Script tools\night_queue\queue.ps1 `
  -ScriptArgs "-Nights rev6_queue1c_2026-12-12 -Log runs\nights\queue_rev6d.log"
```

Nothing from Lane A holds the GPU after this document; no push was made.
