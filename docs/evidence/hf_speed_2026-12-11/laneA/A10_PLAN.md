# Lane A — A10 GPU window 2 plan (≈2 h, owner-gated)

**EXECUTED 2026-12-13 18:52–21:24 ET, stopped at a design boundary on the owner's instruction.
Receipt, Gate G-B numbers and the Lane A / queue handoff: `A10_STATUS.md` in this directory.**

2026-12-12 · Prepared after the A7 split. **No job runs until the owner opens the window.**
The Rev6 queue has GPU priority; the PAUSE file is owned by the owner/Lane A coordinator, not
this plan.

## Fixed inputs

- `EPW_A = 6`, `EPW_B = 6` (A7 6M rules, 2026-12-12).
- HF observation: `--angle-count 73` (O1: max |ΔBW| 0.077° < 1.0) and
  `--balloon-points 4096` (O2: max |ΔDI| 0.421 dB > 0.2).
- Canonical runs/cache roots; `HORNLAB_GPU_LOCK=refuse`, canonical worker dir, fused host env.
- Cohort: `A10/cohort_priority.json` — **HOME-FINALIST `e914a2d42736` first**, then 14 best new
  `f95f7c` shapes (`NEW-01..NEW-14`), then 3 extras + 3 controls (21 designs; built by
  `A10/build_priority.py`).

## Commands (one job per fresh process; priority order)

```powershell
$C  = "C:\Users\hunte\Hrns\hornlab-search"
$W  = "$C\.claude\worktrees\hf-research"
$PY = "$C\.venv\Scripts\python.exe"
$OUT = "$W\research_runs\hf_speed_2026-12-11\laneA"
$env:PYTHONPATH=$W; $env:HORNLAB_GPU_LOCK="refuse"
$env:HORNLAB_BEAT_WORKER_DIR="$C\runs\lanes\gpu\workers"
$env:HORNLAB_BEAT_FUSED_BM_CUDA="1"
```

1. **Finalist first** (same command, one-design cohort so it reports before the rest):

```powershell
& $PY tools/hf/hf_band_audit.py --cohort "$OUT\A10\cohort_finalist.json" --profile ext `
  --epw-a 6 --epw-b 6 --balloon-points 4096 --runs-root "$C\runs" --cache-dir "$C\cache" `
  --out "$OUT\A10\ext_finalist"
```

2. **Best new shapes + controls** (21-design priority cohort; e914 is skipped automatically if
   already solved/cached, but keep the order):

```powershell
& $PY tools/hf/hf_band_audit.py --cohort "$OUT\A10\cohort_priority.json" --profile ext `
  --epw-a 6 --epw-b 6 --balloon-points 4096 --runs-root "$C\runs" --cache-dir "$C\cache" `
  --out "$OUT\A10\ext_priority"
```

3. **Audit top 5 by draft `F_hf` + every material failure** (built from step 2):

```powershell
& $PY "$OUT\A10\build_top5.py"   # writes cohort_top5.json + TOP5.md
& $PY tools/hf/hf_band_audit.py --cohort "$OUT\A10\cohort_top5.json" --profile audit `
  --epw-ref 8 --balloon-points 4096 --runs-root "$C\runs" --cache-dir "$C\cache" `
  --out "$OUT\A10\audit_top5"
```

4. **Rough full band, only if ≥35 min remain** (Gate R; true rough pass = EPW 4 on all bands):

```powershell
& $PY tools/hf/hf_band_audit.py --cohort "$OUT\A10\cohort_priority.json" --fidelity rough_full `
  --epw-low 4 --epw-a 4 --epw-b 4 --runs-root "$C\runs" --cache-dir "$C\cache" `
  --out "$OUT\A10\rough_epw4"
```

Every job writes `RESULT.jsonl`, `hf_report.json` and provenance under its `--out` only.

## Time budget and stop rules

| Phase | Budget | Stop/fallback |
|---|---|---|
| finalist ext | 5 min | if >10 min, record and stop the window |
| priority ext (21) | 45 min | at 50 min stop; record which designs were not reached |
| top-5 audit | 40 min | at 45 min stop; report partial |
| rough full | 20 min | only if ≥35 min remain; else mark Gate R deferred |
| total | **≤2 h** | stop at the next job boundary; no queue/night changes |

At the end: `gpu-clean` (no live holder), record peak dedicated/shared VRAM, and report
Gate G-B (material failure rate, top-3 F_hf vs fit_w1_v1, Spearman), Gate R if rough ran, and
the renders of the top 5 (`hornlab-render`).

## CPU-only validation already done

`--dry-run` on the 21-design priority cohort: **21 designs, 0 failed/missing**, all `hf_ok` at
EPW 6/6 (band A 6.2–6.4k DOF, band B 12.0–12.6k DOF; 1.5–3.5 s mesh per band). Estimate from the
6M solves: ext ≈2 min/design (~40 min for 21), audit ≈10–12 min/design at EPW 8 (≈50–60 min for
top 5), so the rough full-band arm likely does not fit a 2 h window and is the first thing to
drop. Queue 2 has no best speaker yet (parked); the current order is e914 first, then NEW-01..14,
then the extras/controls.

