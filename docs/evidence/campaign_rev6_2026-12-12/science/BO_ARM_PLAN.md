# Rev 6.2 section 4b - TuRBO follow-up arm plan (Lane B, CPU proposals)

Lane B, 2026-12-12. Authoring only: this note names the arms, their exact commands and the
admission arithmetic. Nothing here takes the GPU lock or launches a solve; Lane A's runner solves
the journaled proposals. Governor: `lanes/PROTOCOL.md` section 4b (BO follow-up before a new CMA
run for these lineages; BO never blocks the queue).

Tool under review: `tools/analysis/rev6_bo_follow.py` (sha `c9561330da59775f`), **B PASS v2**
(`science/BO_ADAPTER_REVIEW.md`): round-trip 5/5 types zero error, trigger refusal exit 2, fit
1.468 s / propose 0.259 s on 40 rows, 5.0 % idle at batch 1, 12/12 tests. Interpreter is the
Bayesian one, never `.venv`:

```
C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe      (exists, checked 2026-12-12)
```

and `hornlab_search` must be imported from the runtime copy via `PYTHONPATH`; the tool prints and
records the resolved `hornlab_search.__file__` and flags a `-wt` / `forks` import as a worktree
import. A names the proven runtime copy for each arm.

## Admission arithmetic (read from the runs, not assumed)

Trigger is `max(20, 3 x searched_controls)`; a bound with `lo == hi` is not a searched control.

| arm (family) | run | EPW | free controls | trigger | valid rows | margin |
|---|---|---:|---:|---:|---:|---:|
| 1 `freeform_osse_home_fit` (FREEFORM grid) | `runs/20261211T160728Z-screen-b0a825` | 8.0 | 8 | 24 | 40 | +16 |
| 2 `biradial_home_fit` (biradial) | `runs/20261211T162622Z-screen-d7304f` | 8.0 | 7 | 21 | 40 | +19 |
| 3 `biradial_fit` (biradial) | `runs/20261211T142129Z-screen-fcaaa2` | **6.0** | 8 | 24 | 120 | +96 |
| 4 `cl3_a6b3` (compact v2p) | `runs/20261212T060645Z-screen-54599b` (rev6b and rev6c, same ndjson) | 8.0 | 11 | 33 | 200 | +167 |

The row counts (40 / 40 / 120) are the existing training sets named in section 4b's Order
paragraph, **not** the arm budgets. Each arm's budget is the "What runs" rule: **60 valid TuRBO
solves, matched by 60 valid CMA solves from the same set and score**, and whichever improves the best
score more per GPU hour gets that lineage's next hours.

- Arm 1 and arm 3 need both arms created; neither lineage has a CMA resume in flight.
- Arm 2's CMA side is **already queued**: A's G3 biradial resume (`--budget 160`) adds 120 further
  solves to the 40 stored. Section 4b wants equal budgets, so the pair is either 60 TuRBO / 60 CMA
  (trim the resume to 60) or 120 TuRBO / 120 CMA (leave the resume as queued). The queued 120 also
  contradicts "before new CMA runs of those types" literally; the intent that BO's first proposals
  are issued before the lineage's budget is all spent on CMA is met either way. **A/owner picks the
  pair; Lane B's recommendation is 120/120, because the resume is already committed to a runtime copy
  and re-cutting it risks a strict-resume mismatch.** Recorded, not silently decided.

Free keys as recorded:

- freeform_osse: `g_L_mm, g_a_h_deg, g_a_v_deg, g_k, g_n, g_r_lip_mm, g_s, g_wrap_deg`
- biradial_home_fit: `L_mm, h_a_deg, v_a_deg, h_rm_mm, v_rm_mm, h_n, v_n`
- biradial_fit: `L_mm, h_a_deg, v_a_deg, h_rm_mm, v_rm_mm, h_n, v_n, mouth_exponent`

Best rows show why the old adapter starved: freeform_osse best `ae276d4d8ac7` J 3.2374 (H 70.73 /
V 56.68, worst 4.95), biradial_home_fit best `9754c9605795` J 4.4541 (H 71.33 / V 55.42, worst
9.76), biradial_fit best `a184d65832d5` J 2.7119 (H 74.74 / V 56.67, worst 6.53). Every one misses
an angle window, so an in-window admission gate admits nothing; section 4b's plain valid-row census
is the correct gate and these 200 rows are the training set.

## Cohort rules (strict; a refusal is the correct answer if these fail)

- **One run per arm.** Do not append runs that are only "similar": the identity check is brief
  content hash, score id, frequency grid, mesh policy (mesh/solve spec + source + fidelity) and the
  ordered control set plus pinned values.
- **`biradial_fit` (EPW 6.0) is never pooled with `biradial_home_fit` (EPW 8.0)** or with any other
  EPW 8 lineage. Arm 3's `--run` list is arm 3's run only.
- Arm 3 also differs in the control set (adds `mouth_exponent`), so its space is not arm 2's space.
  A single-arm `--run` list makes the tool refuse any accidental cross-arm cohort.
- Bounds are not identity. An earlier same-identity run may be appended after the leading run and
  its rows are re-encoded through the current bounds; rows outside the current box are refused, not
  clamped. No arm here needs a second run.

## Commands per arm

Common: `<bayes>` = the bayes-venv python above; `<COPY>` = the proven runtime copy A names;
`PYTHONPATH=<COPY>` in the environment. Output defaults to `<COPY>/runs/bo_follow/<run_id>/`
(`state.json` + `proposal_journal.jsonl`).

The three run dirs above live in the **main checkout** (`hornlab-search/runs/...`), not in a runtime
copy. Pass them as absolute paths so the tool reads the run identity from disk rather than resolving
a relative path against `<COPY>`; the imported package still comes from `<COPY>` via `PYTHONPATH`.

1. `freeform_osse_home_fit`, 60 TuRBO proposals, and the one smoke:

```
set PYTHONPATH=<COPY>
<bayes> tools/analysis/rev6_bo_follow.py --time-fit --run runs/20261211T160728Z-screen-b0a825
<bayes> tools/analysis/rev6_bo_follow.py --run runs/20261211T160728Z-screen-b0a825 --budget 60 --dry-run
<bayes> tools/analysis/rev6_bo_follow.py --run runs/20261211T160728Z-screen-b0a825 --budget 60 --smoke 3 --batch 1
```

   The `--smoke 3` pass is the campaign's single 3-solve smoke. It must be followed by **one real
   resume with no new solve**: the tool refits nothing and issues nothing, and the journal shows the
   same proposal indices (this is the resumability claim, checked before the arm proper).

2. `biradial_home_fit`, 60 TuRBO proposals (120 if the 120-solve CMA resume stands, see above):

```
<bayes> tools/analysis/rev6_bo_follow.py --run runs/20261211T162622Z-screen-d7304f --budget 60
```

3. `biradial_fit` (EPW 6 only), 60 TuRBO proposals:

```
<bayes> tools/analysis/rev6_bo_follow.py --run runs/20261211T142129Z-screen-fcaaa2 --budget 60
```

4. `cl3_a6b3` (compact v2p, added after the segment finished 2026-12-12): 11 free controls, trigger
   33, **200 valid rows** - section 4b names CL-3 in its order after the three Home lineages. The
   arm's matched CMA side is a strict resume of the same run to `--budget 260` (60 more valid rows):

```
<bayes> tools/analysis/rev6_bo_follow.py --run <rev6c>/runs/20261212T060645Z-screen-54599b --budget 60
```

   The run sits in both `hornlab-runtime-rev6b` and `rev6c` with identical ndjson (same sha256); use
   the rev6c copy so the proposals land beside the copy the next queue solves from.

Resume form (any arm, after A's runner has solved proposals and recorded outcomes):

```
<bayes> tools/analysis/rev6_bo_follow.py --run <run> --budget <b> --resume <out>/state.json
```

Batch: default 1. The 4b cost rule may raise it to 2/4/8 to hold GPU idle at or below ~20 %; Lane B's
measurement gave 5.0 % idle at batch 1 on 40 rows with ~30 s solves, so batch 1 is already inside the
rule and no batch change is required. If A's runner reports a different solve time, re-run `--time-fit`
and take the smallest batch the rule allows; do not pick a batch by hand.

## Runner handoff (A)

- The tool only appends `proposed` records, fsynced, through
  `tools.analysis.optimizer_benchmark.BenchmarkJournal` (schema `optimizer-benchmark-journal-v1`).
  Each record carries the unit vector, ordered keys, bounds, identity, proposal index and the decoded
  design hash + params.
- A's runner consumes it with `BenchmarkJournal(path).recover()`; every unresolved record is a
  proposal awaiting a solve, keyed by `proposal_index` and `design_hash`. Dispatch params through the
  runner's own evaluator and record the outcome in the run journal.
- **Do not re-journal the same index through `optimizer_benchmark.Problem.solve`** - that class writes
  its own proposal record and would claim the same index/seed.
- Exit codes: 0 ok, 2 typed refusal (trigger, identity, fit, proposal), 3 unreadable run/manifest.

## What Lane B will check on the first real arm

1. `state.json` admitted-row digest equals the unique valid row count above and no row is a duplicate.
2. The proposal journal's `proposal_index` is strictly increasing, no index issued twice across a
   resume, and every solved proposal has exactly one resolution (measured / geometry_refusal).
3. No proposal outside the arm's bounds; the decoded design hash rebuilds from the recorded params.
4. Fit/propose seconds and the implied GPU idle at the chosen batch (report measured, not modelled).
5. The arm's solved rows stay in its own journal; `biradial_fit` rows never appear in an EPW 8 arm.

## Not claimed here

- No arm outcome, no expected J gain, and no statement that TuRBO will beat the CMA best. The tool's
  proposal quality was not re-benchmarked by Lane B beyond the 3/3 matched-benchmark evidence the
  protocol already cites.
- No GPU cost estimate: 60 + 60 + 60 proposals (or 120 on arm 2 if the matched 120/120 pair is kept)
  is the section 4b budget, and the wall time depends on the run's own solve spec, which Lane A
  measures.
