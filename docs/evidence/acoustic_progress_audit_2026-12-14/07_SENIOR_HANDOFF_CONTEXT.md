# 07 — Senior handoff context: combined solves, BoTorch, queue failures, and how to budget the next queue

Supplement to `00`–`06` (same frozen cutoff **2026-12-14T13:26:02Z**, HEAD
`080be154149b8df7e2dfcd45978aff7a1ed75d7f`). This file exists because the original brief stressed
the horn audit and under-weighted three things the senior reviewer needs: **(a)** how the
horn+woofer combined solves actually work and where they failed, **(b)** what the BoTorch /
Bayesian-optimization work did and did not prove, and **(c)** a complete queued-vs-failed picture
so the next queue is budgeted on evidence, not habit. New tables:
`data/queue_outcome_summary.csv`, `data/bo_run_summary.csv`, `data/installed_cohort_summary.csv`
(script `analysis/make_handoff_context.py`). Tags as in `02`.

**Corrections to keep in mind while reading `00`–`06`** (detailed in §7):
the “F does not predict L_spk” line rests on n = 8 with a 0.269 spread — suggestive, not proof;
the best EPW6 installed case (FAV-009, 2.200) is a **different mesh cohort** from the EPW8
`a6b3` 2.6378; and `b0a825`'s best (1.9711) was produced by a **BoTorch proposal**, not by the CMA
emitter alone. None of these overturns the headline verdicts; all three change how the next queue
should be designed.

---

## 1. Combined horn + woofer solves: pipeline, status, and failures

### 1.1 How a combined solve works (VERIFIED from code)

1. **Stage** (`speaker_solve.py`): horn mesh + cabinet mesh (library box 420×620×420 mm, 18 mm
   wall, or the `372`/`345` mm narrow variants) + cone-surface woofer proxy at the Sd-equivalent
   diameter (12in = 12PR300, 533 cm² → 260.51 mm; 10in = 10PR320, 347 cm² → 210.19 mm). Unit
   axial acceleration, one surface at a time; tags 2 (horn) / 3 (woofer) / 4 (port).
   A driver with a different Sd needs a **new cabinet mesh and a new solve**.
2. **Half model (S1, PASS v2):** y-mirror halves the surface (14 quadrants, symmetry yz);
   byte-identical rebuild of stored full meshes verified on FAV-001 (EPW6) and LEAD-500 (EPW8).
3. **Score (S2, PASS v2):** `speaker_score.score_case` loads `case.json` + `fields.npz`
   (51 frequencies 39.7–4031.7 Hz, 73 cuts, 2048-direction balloon), resolves the standalone horn
   `response.npz` by design hash, sums horn+woofer through the crossover with phase preserved,
   normalises each driver by its own on-axis magnitude at fc, and searches 5 fc × 3 slopes.
   `L_spk` is an equalised 300–8000 Hz Olive-style adaptation — **not** a measured speaker
   (its header forbids promotion on the score alone). The >4 kHz octave is a splice of the
   standalone horn solve with one constant offset (seam 0.35–0.49 dB).
4. **In-loop fitness (S3, PASS v5 for execution):** `speaker_v1 = L_spk(search grid) + κ·F`,
   κ = 0.4993 frozen on the EPW8 calibration set so IQR(κF) = ½·IQR(L_spk); `F` is the unmodified
   `home_w1_v1` value (`speaker_fitness.py:1-14`). A horn whose W1 mean is >0.5° outside the
   brief coverage window skips the installed solve and gets `UNSOLVED_VALUE`. Results are cached
   per design under `<cache>/speaker_cases/<identity>/<hash>/` with a current `score.json`
   required — so kill/resume and fresh-dir replay re-score without re-solving. `speaker_v1` is
   opt-in, never an objective version, and is **never ranked against J or F**.
   Delay rule was amended by the owner mid-campaign (on-axis phase alignment at fc); score-id
   naming moved v1 → v2 (`speaker_l_spk_v2_inphase`). Treat v1/v2 labels in old logs with care.

Cost (measured): one installed case **408–460 s** GPU; re-scoring a stored case on CPU
**1.5–2.2 s**. A combined solve is therefore ~15× a horn screen solve (~30 s) but still cheap
next to a 200-evaluation campaign.

### 1.2 What exists (VERIFIED, `data/installed_cohort_summary.csv`)

| cohort | cases | best stored L_spk | note |
|---|---:|---|---|
| EPW6 `two_way_library` | 22 | FAV-009 10in **2.2001**, 12in 2.2432 | SCREEN_ONLY / FAIL; horn 5.66° |
| EPW8 stored (S2 v2 JSONs) | 27 + 1 repeat | HOME-A 10in 2.7225; ffef 12in 2.7302; a6b3 12in 2.7387 | all FAIL SYS-18 |
| EPW8 12-inch, 12-14 | 8 | 6fb 2.8090 … d3c7 3.0783 | scored in CHECKIN table only; **no persisted artifact** |
| EPW8 10-inch, late (12-12) | 5 | a6b3 **2.6378**, ffef 2.6594, 7b8c 2.8395, 05fe 2.8623, 0523 3.0582 | first scored by this audit |
| **Total solved** | **64** | — | 63 scored, 1 refused; 3 further cases `built` with no fields |

Box split: 44 × 12in (12PR300 proxy), 20 × 10in (10PR320 proxy). **Every 10-inch case beats its
12-inch sibling by 0.07–0.11** (five audit pairs; stored S2 medians EPW6 +0.110, EPW8 +0.131).
Pose is fixed (0,0), `not_a_product_pose=true` for every library case. No case carries a
`StagePlanV1` spec_id in the 8 recent cases; the three older stage packets have spec IDs but
**no case directory at all** (`NO_CASE_FOR_PLAN, BL_PROJECT_NOT_VALIDATED, NO_DISPATCH_GRANT`).

### 1.3 What failed or was refused in the combined-solve line

| item | failure | status |
|---|---|---|
| `bc883f25e3f6__12in` | standalone response 2.0 m vs installed 10.0 m — identity mismatch | REFUSED, not scoreable offline |
| All 64 cases vs SYS-18 | vertical/oblique null at `v_p40`, 22.5–35.1 dB worst; 2 SCREEN_ONLY (detector inconclusive) | **no PASS anywhere** |
| `speaker_v1` smoke v1 (`75010c`) | best = **1000.0** on every row: flat-score bug path spent the budget on penalties | INVALID, superseded |
| smoke v1b (`a734ae`) | finished 19 rows, best 3.2380, but validity accounting rejected by Lane S review | INVALID as promotion evidence |
| smoke v1c (`a5a42b`) | 16 rows, best 3.1671; kill/resume snapshot proof passed | **PASS v5 (execution)**; cross-run replay NOT TESTED at review time |
| smoke v1d (`6c9823`, 12-14) | 20 rows, best **3.08412**; queue log said `(exit 1)`, job layer recorded exit_code **4** with infra abort | EXECUTED, exit-code discrepancy open |
| S3 smoke at cutoff | `ConnectionResetError(10054)` infra abort; **UNSIGNED** | FAILING at cutoff |
| Queue 2 (Rev6 speaker campaign) | yaml exists, **never launched**, no log, no run dir | NOT RUN |
| `rev6_bo_arm1_smoke` 12-13 | controller no-op relaunch counted as success, exit 2 → nothing dispatched | TRAP (see §3) |
| Mesh/frequency convergence | refined meshes move nulls up to ~16 dB; only 1000 Hz converged in the C4 ladder | NOT ESTABLISHED for any case |

The `speaker_v1` shape of the risk is important for budgeting: the fitness can spend its whole
budget on the `UNSOLVED_VALUE` penalty and still report a clean CMA finish (this is exactly what
smoke v1 did). Any future `speaker_v1` queue must gate on **solved-row count inside the loop**,
not on exit code or best-objective movement. The v1c/v1d smokes show solved rows are achievable
(15–20 rows), so the mechanism works; the accounting lesson is what failed.

---

## 2. Bayesian optimization / BoTorch: two generations, one proven win, one smoke

### 2.1 Generation 1 — November matched test (BoTorch scalar GP) — the win is real but narrow

Pre-declared matched comparison on one warm-started task (OSSE ext-throat, brief
`room_80x60_700_hf1440_v7`, objective **v7**): 185 prior CMA rows as shared training data, 60 new
screens + 6 verify per arm, 3 seeds per method, GP Matérn-5/2 with per-knob length scales +
qLogNoisyEI over a 4096-design size-checked pool (`docs/queue/BO_VS_CMA_PLAN_2026-11-15.md`;
readout `docs/status/2026-11-15-bo-vs-cma/README.md`):

| arm | best screen J | best verify J | solved/refused | beat start (3.2328) after |
|---|---:|---:|---:|---:|
| BoTorch s31001 | 3.146 | **3.107** | 60/0 | 6 solves |
| BoTorch s31002 | 3.090 | **3.251** | 60/0 | 23 solves |
| BoTorch s31003 | 3.242 | **3.189** | 60/3 | never |
| CMA s3101–3103 | 3.233 | 3.827 / 3.827 / 3.392 | 31–46 / 14–29 | never (0/3 arms) |

**BoTorch wins under the pre-declared rule**: median verify 3.189 vs 3.827 (gap 0.638 > both seed
spreads 0.145 / 0.435). Offline re-analysis: BoTorch picks drift less at verify (+3.4% median vs
+9.4%), rank agreement 0.86 vs 0.76, GP rank correlation 0.68–0.83 per arm (absolute intervals
uselessly wide, median 95% width ≈4.6 J). All three BoTorch arms converged on the same
110–127 mm / 4.3–4.8° throat-extension basin (vs incumbent 172 mm / 3.2°) — independently
confirmed by CMA arm 3's best. Caveats the readout itself states: **warm start only** (CMA had
already converged; cold-start is untested), one task/one objective version, and BoTorch steps
cost ~73 s vs ~55 s wall (model refit) — the comparison counts solves, not wall time.

Follow-on November TuRBO arms (10 runs, `data/bo_run_summary.csv`): bests 2.498–4.802 across
v7/v8 briefs, two still `running` at audit read time (stale status), one
`infrastructure_failures`. These objectives are **v7/v8-era and not comparable** to today's
`home_w1_v1` F or J_v11; their value is methodological (TuRBO works on several families), not a
candidate pool. The pilot that motivated the matched test: BO found `c27e1bd3` (J 3.105 screen /
3.117 verify) from 64 training rows in 18 screens.

**Interpreter discipline (load-bearing):** all BoTorch work must run under the sanctioned
**bayes-venv** (Torch/BoTorch/GPyTorch), never the production `.venv`, and `hornlab_search` must
be imported from the named runtime copy via `PYTHONPATH` (the tool prints `__file__` and flags
`-wt`/`forks` imports). Without `HORNLAB_REQUIRE_CAPABILITIES=1` the production lane will
silently skip BoTorch tests — a green production suite proves nothing about the BO code path.
Code map: `hornlab_search/bo/` (cohort admission, TuRBO, scalar/Pareto proposals, metric
training), `tools/bo_compare/prepare_study.py`, `tools/analysis/rev6_bo_follow.py` +
`rev6_bo_arm.py` (Rev6.2 generation), `tools/analysis/study_cohort.py`.

### 2.2 Generation 2 — Rev6.2 §4b TuRBO follow-up arms (planned 4, executed 1 smoke)

`BO_ARM_PLAN.md` defines four arms with admission trigger `max(20, 3 × searched_controls)`,
strict one-run identity cohorts (brief hash + score + grid + mesh + solve), and a matched
60-vs-60 (or 120-vs-120 on arm 2) TuRBO-vs-CMA budget per lineage:

| arm | anchor run | controls | trigger | valid rows | status at cutoff |
|---|---|---:|---:|---:|---|
| 1 freeform_osse_home_fit | `b0a825` | 8 | 24 | 40→42 | **smoke executed** (budget 3) |
| 2 biradial_home_fit | `d7304f` | 7 | 21 | 40 | planned; CMA resume already queued (--budget 160) |
| 3 biradial_fit (EPW6) | `fcaaa2` | 8 | 24 | 120 | planned; **never pool with EPW8** |
| 4 cl3_a6b3 (compact) | `54599b` | 11 | 33 | 200 | planned |

What actually ran (`runs/bo_follow/20261211T160728Z-screen-b0a825/`, loop report): budget-3 smoke,
batch 1, exit 0, 2 min 19 s. Proposal 0 → `3119047b` J 2.1241; proposal 1 → `ccc7e474` J 2.2674;
proposal 2 → **`1dcb93cb0e6a` J 1.97108 — the exact value in `b0a825/best.json`**. In other words,
the audit's “live CMA run stuck at F 1.971” was in fact improved by a BoTorch proposal injected
into its journal by the arm runner. That does not rescue the run (1.971 is still 3.3× the finalist
0.5896, and its basin is not the winning one), but the attribution matters: **3 BO proposals moved
that lineage 4.66 → 1.97 in the journal**, which is the warm-start regime where generation 1 says
BO is strongest. Fit cost measured: 1.4–4.9 s refit + 0.3–1.9 s propose per step; implied GPU idle
at batch 1 was 5.0% (review, 40 rows) to 19.5% (loop round 2) against a 20% ceiling — batch 1 is
correct, do not hand-pick larger batches without re-running `--time-fit`.

Adapter review verdict: **PASS v2** (round-trip 5/5 types zero error, typed refusal exit 2 on
trigger shortfall, 12/12 tests in bayes-venv). The old in-window/0.5°/100-row gates were
deliberately dropped — all three original arm bests miss an angle window, so those gates would
have admitted nothing. Condition still open: one real resume observed (the smoke's resume was
no-solve and clean) and arms 2–4 have **no executed proposals at all**.

### 2.3 What BO has not proven

- No cold-start BO result anywhere in the month. Every BO success is warm-started from a CMA
  cohort (generation 1: 185 rows; generation 2: 40–200 rows).
- No BO run has touched the `home_w1_v1` winning basin (`f95f7c` lineage) or the compact gate.
  Arm 4 (`cl3_a6b3`) is the first BO exposure to the compact family and it has not run.
- No BO-vs-CMA comparison exists under `home_w1_v1` F. The generation-1 win is J_v7, warm-start,
  one task. Extrapolating it to “BO instead of CMA for the Home search” is **not supported** —
  extrapolating it to “BO follow-up on an existing CMA lineage with ≥40 valid rows” **is**.

---

## 3. What was queued, what failed: the month in one ledger

Source: `data/queue_ledger.csv` (1 772 rows, 193 nights; method and traps in
`data/queue_findings.md`), summarised in `data/queue_outcome_summary.csv`:

| outcome | jobs | GPU-h | valid rows | typical exit |
|---|---:|---:|---:|---|
| done_scored | 981 | 110.09 | 11 335 | 0 |
| failed | 349 | 11.12 | 6 676 banked anyway | 75 watchdog ×211, 1 ×99, 3 ×16 |
| done_zero_eval | 357 | 0.00 recorded | 0 | 0 |
| stopped / skipped_silent / gated / censored_live / unknown | 84 | 0.00 | 0 | — |

Month GPU **121.21 h** (deduped resume chains; naive sum 147.34 h). Three reading warnings
before using this table:

1. **`done_zero_eval` (357) is not synonymous with waste.** It mixes aux/prep/analysis jobs,
   BO study packages (`bo_s31001`… with no row telemetry in the queue log), and solver-kind jobs
   on nights that do not emit rows. Their recorded GPU is 0 because `gpu_seconds` comes from
   `run.json`, which study packages do not write in that root — the November BO studies cost
   roughly 1–1.4 wall-hours per arm and are largely **missing** from the 121.21 h. The queue
   total is a lower bound on machine occupancy.
2. **“failed” ≠ “lost”.** 172 watchdog stops (`exit 75`) mostly banked a `best_J` before the
   budget was truncated; failed jobs still contributed 6 676 valid rows. The genuinely wasted
   GPU (no admissible row at all) is ~3.6 h (3.0%): three abandoned M0 runs (1.47 + 1.23 +
   0.51 h), `g4_v2p_wall_seed` ~0.3 h, `s3_smoke` 0.04 h, 14 argv-defect jobs at 0 GPU.
3. **A 66-row subset with GPU recorded but `valid_rows = 0` (40.5 h) is a telemetry gap, not
   waste**: 63 of them are `done_scored` exit-0 jobs from nights without rows telemetry
   (coverage is only 761/1772 rows; see `queue_findings.md` §7). Do not quote 40.5 h as loss.

Failure classes the senior should recognise on sight in future logs:

| class | signature | month count | lesson |
|---|---|---:|---|
| Watchdog timeout | exit 75, `stop_reason=watchdog` | 211 | budgets truncated, results usually banked; worst nights 14–19 hits (`compact400`, `home_day2`, `fable_*`) |
| exit 3, no cause | `status=failed`, empty reason | 16 | absent from the 14-day window; clustered in `home_day2` ext jobs and `fav8` verifies |
| argv defect | `-m hornlab_search run` (no `.cli`) → exit 1, `No module named …__main__` | 14 | 4 s each, 0 GPU; fixed by `.cli` — still the cheapest failure to prevent by dry-run |
| Silent skip | job exits 1, re-dispatch exits 0, downstream runs 0→0 | 2 (`prep_hl_*`) | transient prep failures absorbed silently |
| No-op relaunch as success | controller `RESUME: N job(s) already done` → `QUEUE DONE`, nothing dispatched | ≥4 nights | exit 0 with zero work; the Dec-13 BO/S3 smokes hit exactly this |
| Infra abort | exit 4, `ConnectionResetError(10054)` | S3 smoke at cutoff | unsigned chain; replay proof still owed |
| Never dispatched | night yaml exists, no log, no run dir | 9 files | incl. `rev6_queue2`, `rev6_hf_hybrid`, `campaign_home_…_r4`, `home_next_2026-12-09` |

Queue state at cutoff: GPU held by `b0a825` resume (pid 2980; finished 08:56:46 ET = 13:56Z,
after the cutoff, best 1.9711); S3 **unsigned and failing**; BO arm-1 smoke exit 0 (2 solved /
1 skipped); Queue 2 **never launched**. The month's throughput: 18 011 admissible rows,
~149 rows/GPU-hour, 24.6 rows/calendar-hour — but “rows” over-counts repeats, and unique-solve
and verified-improvement rates are **NOT MEASURED** by queue telemetry (proxy: 625/823 =
75.9% of logged runs “improved on the seed”).

---

## 4. Winners the senior can pick from (with the next test for each)

| pick | evidence | next test (cost) | do not |
|---|---|---|---|
| **`e914a2d42736`** Home horn | F 0.5896, worst 1.791°, H 76.36/V 50.30, drift <1.3°, 465.8 mm, Re z 0.876, screen-only | verify-tier solve (~1 min), then solid export + bench | do not print a cabinet before the solid exists |
| **`4086770a3c43`** Home (J leader) | J_v11 **1.959** (lowest Dec Home), worst 1.891° verify-tier, 456.8 mm | 10-inch installed case (~8 min) | do not rank its J against `e914`'s F |
| **`0e53d881a4a2`** Home alternate | F 0.5997, worst 1.824°, best 10-in-family L_spk of the four (2.9864) | 10-inch installed case | — |
| **`31fa70323106` / `d18619ed243c`** | only Dec designs inside the 420 mm box (419.4 / 419.9 mm), worst 2.462° / 2.376° | use only if the 466 mm cabinet is refused | do not re-search this size class without a new brief decision |
| **`a6b3a35c9367` 10-inch** installed | best EPW8 L_spk **2.6378**, SCREEN_ONLY, horn 6.13° | keep as system reference; re-run XO grid off stored fields (CPU) | do not present it as a good horn |
| **`6fb3054c3a3f`** 12-inch | best of the 8 new 12-inch (2.8090), F 0.7525 | 10-inch sibling case to test rank survival | do not call it “best installed” without the 10-inch qualifier |
| **BO winner `c27e1bd3`** (Nov) | J_v7 3.105/3.117 verify, short-extension basin | historical only; v7 identity | do not pool into v11/F rankings |
| **BO proposal `1dcb93cb0e6a`** | J 1.9711 in `b0a825` journal after 3 proposals | none — lineage superseded by `f95f7c` | do not resume `b0a825` |
| Compact: **none** | best 4.190° (`9dbd`, screen) / 4.214° (`b867`, verify) vs 4.0° gate | geometry-family research first (§5) | do not queue another CL1/CL3 CMA or BO arm |

---

## 5. Budget re-evaluation: where the month's hours actually went

| spend | GPU-h | share | return |
|---|---:|---:|---|
| Nov 14–24 queues (M0) | 69.89 | 57.7% | weakest acoustics: median 6.29°, 8/188 both-corridor; residence of most timeouts/exit-3 |
| Nov 25–29 (M1) | 21.22 | 17.5% | 1 verify design in the replay pool |
| Nov 30–Dec 6 (M2) | 8.36 | 6.9% | 2 verify designs; 147.6 h with no queue at all |
| Dec 7–14 (M3) | 21.73 | 17.9% | **all** of the progress: 39 designs, 37/39 both-corridor, best 1.791° |
| Within M3: finalist run `f95f7c` | 2.165 measured | — | 250 evals → F 0.5896 |
| Within month: 827 runs of 1–2 evals | 15.75 | 13% of queue GPU | seed probes; ~zero design progress |
| Within month: failed jobs | 11.12 | 9.2% | but 6 676 rows banked; true no-row waste ~3.6 h |
| BO studies (Nov, generation 1) | ~1–1.4 h/arm wall (largely unrecorded) | small | matched win on one warm-started task |
| Installed cases | 408–460 s each | trivial | the only system evidence that exists |

Three budgeting conclusions the data supports:

1. **Evaluation count is not the binding constraint; seed/cohort identity is.** Near-converged CMA
   gains 0.06–0.17 F per 160–250 evals; the winning run gained because its seed chain changed
   (`cd7f1f` 0.7638 → `e914` 0.5896), and BO's generation-1 win came from re-using 185 rows of
   prior knowledge, not from more solves. Budget should buy **new basins and verification**,
   not longer tails on converged lineages.
2. **Verification and system probes are 1–2 orders of magnitude cheaper than search and were
   bought last.** A verify solve is ~37 s, an installed case ~7.5 min, a score replay ~2 s.
   The month spent 121 GPU-h on search and left its five best system cases unscored in any
   stored artifact. Any rebalanced budget should front-load Tier-0 truth (verify + installed +
   persisted scores) before any new search hour.
3. **Failure overhead is a queue-design problem, not a solver problem.** 211 watchdog stops,
   16 unexplained exit-3s, 14 argv defects, ≥4 no-op relaunches, 9 never-dispatched nights and
   an unsigned S3 chain cost more senior attention than GPU. The next queue's first line item
   should be a dry-run + solved-row gate per job (the `speaker_v1` lesson: exit 0 and a moving
   best are both insufficient).

Suggested split for a normalised 168-hour week (senior to adjudicate, §6):
**~5% truth/system probes, ~35% one disciplined Home continuation (CMA or BO arm, not both),
~10% BO arm completion on arms 2/4 cohorts, ~5% geometry research (CPU, no GPU), and the
remainder deliberately unallocated** until Tier-0 gates pass. The audit's firm plan (`04`) is
7.7 GPU-h because the gates, once passed, may justify more; committing the whole week up front
repeats the M0 pattern (58% of the month's GPU in its least productive block).

---

## 6. Next-queue design inputs: options, dependencies, stop rules

Dependencies (GPU-serial unless marked CPU-parallel):

```
gpu-clean + lock free
 ├─[CPU] persist 13 stored scores; sigma0 preflight sweep; BO --time-fit re-run
 ├─[CPU] export e914 solid; cabinet/BOM decision        ← prototype critical path
 └─ T0 verify e914 (+3 siblings) ──gate ≤2.6°──► T1 Home/BO continuation
     └─ T0 10-inch installed: e914, 4086, 6fb ──► SYS-18 replay (CPU)
         └─ T2 narrow-box / aperture-blend probes (small, gated)
```

| option | content | est. GPU | when justified |
|---|---|---:|---|
| **A (audit firm plan)** | T0 truth + T1 three 250-eval CMA runs from `e914` + T2 probes (`04`) | **7.7 h** firm, ~10 h with contingency, ≤30 h stretch | default; gates decide the stretch |
| **B (BO completion)** | execute §4b arms 2–4 as matched pairs (arm 2 at 120/120 if its CMA resume stands): 180 TuRBO proposals + 240 matched CMA solves, each ≈30 s solve, BO steps carrying ~2–5 s refit/propose on top | **~7–12 h** including verify solves | if the senior wants the warm-start question answered under `home_w1_v1`/J_v11 before committing to a longer Home search; arm 4 also gives the compact family its first BO exposure |
| **C (speaker_v1 campaign)** | Queue-2-style in-loop `speaker_v1` search from a stored winner | 60 candidates × ~8 min ≈ **8 h** + overhead | only after the S3 signature + cross-run replay lands, and only with a solved-row gate; otherwise it re-runs the smoke-v1 failure at campaign scale |

Concurrency: BO proposal fitting, score persistence, CAD export and the sigma sweep are
**CPU-only and can run beside one GPU job**; everything that solves (verify, installed, CMA,
BO-arm runner solves, `speaker_v1` evaluations) is **serial on the single GPU lock**. The BO
runner and the CMA search for the same lineage must not interleave solves into one journal
without the arm's identity checks — that is the `proposal_index` double-claim trap named in
`BO_ARM_PLAN.md`.

Hard stop rules for any option: verify `e914` > 2.6° → stop Home continuation; a run whose best
after 100 evals is worse than its seed → cancel, do not extend; solved-row count zero after the
first dispatch → stop and debug argv/prep before burning budget; any SYS-18 claim from a
SCREEN_ONLY case → refuse the claim, not the case.

Owner decisions still required (from `06` §4, unchanged): compact stop-vs-research, the 800 Hz
crossover vs the compact 1065 Hz loading floor, 420 mm box vs 466 mm cabinet, driver selection,
10-inch default policy, and whether to build the missing `score` persistence path.

---

## 7. Corrections and confidence notes

1. **“F vs L_spk +0.02” is n = 8 with a 0.269 spread.** The earlier n = 6 version of this claim
   was explicitly withdrawn by the owner (provisional pre-re-score values, one horn counted
   twice; `S1_S2_S3_REVIEW.md:35-37`). The audit's n = 8 discordance (winner 6/8) is real but
   small-sample; quote it as “standalone F did not order these eight cases”, not as a general
   law. A defensible test needs the full 63-case scored cohort re-ranked on one score version.
2. **EPW6 and EPW8 installed cohorts are never comparable.** FAV-009 EPW6 2.2001 is the best of
   its cohort; `a6b3` EPW8 2.6378 is the best of its own. Any single “best installed speaker”
   sentence that ignores the mesh policy is wrong.
3. **`b0a825`'s best is a BO proposal's design** (`1dcb93cb0e6a`, J 1.97108, journalled by the
   §4b arm runner into the run). Pair-delta tables that credit it purely to CMA overstate CMA by
   exactly this run's −2.69 F improvement. The run finished after the cutoff (13:56Z) at that
   value; do not resume it.
4. **Queue GPU totals under-count BO studies and any non-`run.json` GPU user.** 121.21 h is a
   lower bound. Conversely, the 40.5 h “GPU>0, valid_rows=0” subset is a telemetry gap
   (63/66 exit-0 `done_scored`), not waste — the true no-row waste is ~3.6 h.
5. **BO's generation-1 win does not transfer across objective versions.** It is J_v7, warm-start,
   one ext-throat task. It justifies §4b-style follow-up arms on existing cohorts; it does not
   justify replacing CMA as the default Home search, and it says nothing about the compact gate.

## 8. Reproduction pointers

```powershell
cd C:\Users\hunte\Hrns\hornlab-search
$env:OMP_NUM_THREADS="1"; $env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe docs\evidence\acoustic_progress_audit_2026-12-14\analysis\make_handoff_context.py
# BO matched-test readout: docs/status/2026-11-15-bo-vs-cma/README.md (+data.json)
# Rev6.2 arms: docs/evidence/campaign_rev6_2026-12-12/science/BO_ARM_PLAN.md; loop evidence:
#   runs/bo_follow/20261211T160728Z-screen-b0a825/{loop_report.json,proposal_journal.jsonl,state.json}
# Combined-solve reviews: .../science/S1_S2_S3_REVIEW.md (note the part-superseded banner)
# Queue traps: data/queue_findings.md sections 3-9
# BO in bayes-venv only, e.g.:
C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe tools\analysis\rev6_bo_follow.py --run <run> --budget 60 --dry-run --time-fit
```
