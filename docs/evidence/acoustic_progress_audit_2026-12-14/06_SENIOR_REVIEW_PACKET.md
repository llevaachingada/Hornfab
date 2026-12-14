# 06 — Senior review packet

Self-contained summary for the independent reviewer. Snapshot: HEAD
`080be154149b8df7e2dfcd45978aff7a1ed75d7f`, branch `task/rev55-sci-2026-12-11`, cutoff
**2026-12-14T13:26:02Z**. Package: `00`–`05`, `analysis/`, `data/`, `data/plots/`; hashes in
`data/input_manifest.csv` and `data/evidence_manifest.csv`; command record in `data/commands.log`
(annotated reconstructed invocation, not a decoded run log). Nothing was dispatched, queued,
committed or promoted. No requirement that the reviewer accept the recommendations below.

## 1. Claims to adjudicate (PASS / FAIL / NOT TESTED per row)

| # | claim | current status | reproduction |
|---:|---|---|---|
| C1 | The month contains 1 518 run dirs, 29 073 dataset rows, 25 875 ok, 316.4 solve-hours | **VERIFIED** | `analysis/census_runs.py`, `census_month.py` |
| C2 | Deduped queue GPU is 121.21 h (M0 69.89 / M1 21.22 / M2 8.36 / M3 21.73) | **VERIFIED** | `data/queue_ledger.csv`; recompute `sum(gpu_seconds)/3600` |
| C3 | The 14-day split is 10.7 % live-idle / 63.8 % no-queue in w1 | **VERIFIED** (corrected from 28.7/45.8) | `queue_findings.md` §month table |
| C4 | Replay parity is exact; 455 responses, 451 valid, 0 mismatches, 1 no_response, 3 unsupported | **VERIFIED** | `tools/analysis/rev6_w1_replay.py --scan` |
| C5 | Best Home design is `e914` F 0.5896, worst 1.791° H 76.36/1.79 V 50.30/1.70 | **VERIFIED** | `data/physical_comparison.csv`, `cohort_designs.csv` |
| C6 | Old best earlier designs are 4.022° (`570c`, Nov 16, pool) and 3.288° (`34c1`, Dec 1, screen-only) | **VERIFIED** | replay of named responses |
| C7 | `e914` is not verify-tier and has no bench measurement | **VERIFIED** | no `verify/designs/e914…` directory |
| C8 | Compact candidates span 4.19–5.02° against the 4.0° gate, with V drift −6° and f_load 1065 Hz | **VERIFIED** | `data/constancy_profile.csv`, `physical_comparison.csv` |
| C9 | The 8 recent installed cases are scored (2.8090–3.0783) but no score artifact is persisted | **VERIFIED** | `CHECKIN:76-95`; no `score.json`; `speaker_score.score_case` replay |
| C10 | `e914` ranks 6/8 by L_spk; F vs L_spk EPW8 Spearman +0.02 | **VERIFIED** | `CHECKIN:81-90`; `S2_readout_v2.md:94-101` |
| C11 | The best EPW8 installed case is `a6b3` 10-inch 2.6378, beating `6fb` 2.8090 | **VERIFIED** (audit replay; no stored artifact) | `speaker_score.score_case` on the 5 late cases |
| C12 | All 8 recent installed cases fail SYS-18 (22.5–26.3 dB); no case in 64 passes | **VERIFIED** | `speaker_score` SYS-18 on stored fields |
| C13 | `run.json.best` lagged `best.json` on 5 live runs at snapshot (max 1.266); `best.json` is authoritative | **VERIFIED** | `data/best_objective_check.json` |
| C14 | The finalist family holds one angle to <1.3° low-high drift vs 1.6–6.5° for old/compact | **VERIFIED** (diagnostic, not a gate) | `analysis/constancy_profile.py` |
| C15 | No STL/STEP exists for `e914`/`0bd4`/`11f1`; HOME500 STEP is claimed but absent | **VERIFIED** | `03` §5; `git ls-files`; disk |
| C16 | 827 runs of 1–2 evaluations cost 15.75 GPU-h | **VERIFIED** | `analysis/census`/inline bucket probe; `commands.log` |
| C17 | The proposed 7.7 GPU-h firm plan is sufficient to reduce the main uncertainties | **PROPOSED — challenge it** | `04`, `04_queue_proposal.csv` |
| C18 | Old horns are *intrinsically* worse shape families | **NOT TESTED / REFUSED** | only “worse under today’s policy” is tested |

## 2. Key counterexamples the reviewer should re-run first

1. **`570c5fce85a0`** (Nov 16, verify): 4.022° H 79.25/4.02, V 54.12/2.61, ~561 mm, loading 0.521.
   Its screen tier is 3.542° — the tier shift is real and matters.
2. **`34c1edbce8ec`** (Dec 1, RX): 3.288° H 78.31/3.29, V 49.90/2.05, 566.9×436.4×416.4 mm.
   Best earlier eligible design outside the verify pool; screen only.
3. **`099892745abd`** (FAV008 v2): H in corridor 79.68/3.69, **V 57.49/3.46**, J 3.9683 verify.
   Its “J gain” is a constancy trade.
4. **`a6b3a35c9367` 10-inch**: L_spk 2.6378, SYS-18 SCREEN_ONLY, horn 6.13°. Best system proxy,
   not a good horn — the clearest proof that system and horn merit decouple.
5. **`6552f5c8c536`**: J 1.388 old brief → 6.3633 v11. Score identity moves it 4.6×.
6. **`6fb3054c3a3f` 12-inch**: L_spk 2.8090 with F 0.7525 — the CHECKIN’s “best so far”.
7. **`b0a825`** (finished 13:56Z): at snapshot best.json 1.9711 vs run.json 3.2374; run.json caught
   up and the run finished at 1.9711; seed F 4.6609.

## 3. Strongest contrary explanation

**“The December gain is a measurement/pool artifact, not a better horn.”** Three mechanisms:
(i) the replay pool over-represents New-December verify-tier designs, while old designs were
optimized for different bands/objectives; (ii) `e914` is screen-only and screen tier flatters
wobble by up to ~0.12° on paired comparisons, and more on the one old pair (+0.48° H RMS);
(iii) the 1.791° value comes from one run/time window and could be selection luck across 250
evaluations.

Why it does not overturn the headline: the four verify siblings of the same run are 1.891–1.982;
`4086` verify has the lowest J (1.959) with 1.891 worst; the top **eight** designs in the whole
455-response pool are one run; the low-high drift diagnostic independently shows <1.3° where old
and compact horns drift 1.6–6.5°; and the size/loading advantages (466 vs 561–567 mm, 0.876 vs
0.52–0.54) are physical, not score-scale effects. A verify-tier `e914` above 2.6° would be the
first real falsifier — hence Tier 0.

**Second contrary explanation:** the Home win may not transfer to the system. It does not, on
current evidence (`e914` 6/8, SYS-18 fail). The audit already treats the horn and system verdicts
as separate.

## 4. Unresolved decisions for the owner/senior

1. **Compact:** stop the CMA lane and commission a V-plane geometry-family change, or accept the
   compact brief as unreachable and drop it? Current audit position: stop GPU, research first.
2. **Crossover:** the campaign selected 800 Hz LR2 on every case, while the compact loading floor
   is 1065 Hz and the F fitness starts at 900 Hz. Is 800 Hz an owner requirement or a default?
3. **Cabinet:** keep the 420 mm research box (Home overhangs by 45.8 mm) or design a product
   cabinet around the 466 mm horn? The latter is a new installed case, not a re-score.
4. **Driver:** select the compression driver and woofer (Home shortlist in `03` §4) so the flange
   bolt pattern and cabinet can be drawn. No choice is recorded today.
5. **10-inch policy:** adopt 10-inch as the default installed proxy (all five pairs say it is
   better) and re-score the 12-inch cohort only for continuity, or keep 12-inch as the reference?
6. **Live queue:** `b0a825` finished at 13:56Z with best 1.9711; confirm it is not resumed and
   that the next job starts from `gpu-clean`.
7. **Score persistence:** authorize a small `rev6_installed score` path or a stored-score step so
   13 results do not live only in a markdown table and this audit.
8. **Budget:** is 7.7 GPU-h (firm) the right week, or should the owner buy the ~20 h stretch with
   explicit gates? The audit deliberately proposes less GPU than the month used.

## 5. Prompt to the independent senior agent (handoff §10, verbatim)

Act as independent senior acoustic engineer, optimization mathematician and product-development
reviewer. Read the audit outputs and current owner contracts, current Rev6/unified system plan and
the most recent actual worktree/queue state. Do not merely summarize or endorse the local agent's
conclusions. Reconstruct the census independently from sampled roots and producer logs; rerun
CPU-only representative original-score and common-physical replay on old incumbent, recent leaders,
refused and duplicate rows; verify system joins and raw crossover evidence from the stored fields.
Seek contradictory old candidates, alternate explanations for apparent gains, score/fidelity
changes, family bias, missing observations, numerical uncertainty, missed queue work, and hidden
costs. Verify scientific assumptions against existing research routes and relevant original papers
where material (not another sprawling unrelated literature review).

Make your own determination of whether the last two weeks improved standalone acoustic quality,
actual woofer integration, build readiness and GPU efficiency, with confidence and evidence.
Challenge the 7-day allocation and propose a better one if warranted. Decide which exact designs
deserve installed verification or a reversible physical prototype and which campaigns should be
stopped/deferred. Reconcile with actual Lane A/B/S and current owner decisions; identify conflicts
and decide which tasks can run concurrently on CPU and which must share GPU serially. Provide a
prioritized, dependency-aware action plan with explicit acceptance/stop criteria, budgets, exact
config/artifact paths, ownership, and owner decision points. Mark PASS / FAIL / NOT TESTED per
material claim and cite reproduction commands and observed outputs. No new solves, code changes,
queue actions or production promotion without separate authority. Deliver a short adjudication
report plus revised schedule and unresolved decisions, not a new architecture for its own sake.

## 6. Fast reproduction for the reviewer

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe tools\analysis\rev6_w1_replay.py --scan
.venv\Scripts\python.exe docs\evidence\acoustic_progress_audit_2026-12-14\analysis\dump_w1_replay.py
.venv\Scripts\python.exe docs\evidence\acoustic_progress_audit_2026-12-14\analysis\constancy_profile.py
.venv\Scripts\python.exe docs\evidence\acoustic_progress_audit_2026-12-14\analysis\best_objective_check.py
.venv\Scripts\python.exe docs\evidence\acoustic_progress_audit_2026-12-14\analysis\make_manifests.py
```

For the installed replay, `speaker_score.score_case(<case_dir>)` is CPU-only and needs the
standalone `response.npz` resolved by design hash; the 13-case set and expected values are in
`03` §2 and `data/installed_cases.csv`. SYS-18 is emitted by the same call.

## 7. Handoff context supplement (`07_SENIOR_HANDOFF_CONTEXT.md`)

Read `07` before designing the next queue. It adds, beyond the blind audit verdicts:

- **Combined solves:** the S1/S2/S3 pipeline as built, the 64-case cohort by mesh policy and box,
  every refusal/failure in that line (smoke v1 flat-1000 budget burn, v1b invalid accounting,
  S3 infra abort/unsigned, Queue 2 never launched, `bc883f` distance mismatch, SYS-18 zero passes).
- **BoTorch:** the November matched test BoTorch actually won (median verify J 3.189 vs CMA 3.827,
  warm-start only, J_v7), the November TuRBO arms, and the Rev6.2 §4b arms 1–4 — of which only the
  arm-1 budget-3 smoke ran, and its third proposal (`1dcb93cb0e6a`) is the `b0a825` best. Includes
  the bayes-venv/`PYTHONPATH` discipline without which BO tests silently skip.
- **Queued vs failed:** the full outcome ledger (981 scored / 349 failed / 357 zero-eval), the
  failure-class signatures (211 watchdog stops, 16 exit-3, 14 argv defects, no-op relaunches,
  9 never-dispatched nights), and the two telemetry traps that make the raw table misread.
- **Budgeting and queue options:** where the 121 GPU-h went, why evaluation count was not the
  constraint, and three costed queue shapes (audit firm plan 7.7 h; BO-arm completion ~7–12 h;
  `speaker_v1` campaign ~8 h) with dependency order, CPU-parallel vs GPU-serial split, and stop rules.
