# BO arm runner - implementation handoff (2026-12-13)

> **Finished, kept as history.** Built in `72ad7a76`: `tools/analysis/rev6_bo_arm.py`. The file still says not implemented. Status checked 2026-12-26: [register](README.md).

**Status: NOT IMPLEMENTED. This file is the entry point for the senior implementation agent.**
**Owner decision 2026-12-13 22:55 ET: build the runner now. Extra GPU time is approved; this is to
work correctly as planned, not to be shelved.** There is no earlier runner plan to amend: `science/BO_ARM_PLAN.md` is the *arm* plan (what to run),
`science/BO_ADAPTER_REVIEW.md` is the *proposal-tool* review (what already passed), and this is the
first document about the missing *runner*. If you find a later runner plan, that one wins and this
file is background.

Written by Lane A on 2026-12-13 22:40 ET. Nothing in this handoff launches a solve or changes a
contract. The proposal tool and `hornlab_search/bo/**` are **reviewed and frozen** for this work;
the runner is new code.

---

## 0. One-page summary

The Rev 6.2 campaign sanctions four TuRBO follow-up arms (`PROTOCOL.md` §4b). The proposal half is
finished and reviewed: `tools/analysis/rev6_bo_follow.py` (sha `c9561330da59775f`, **B PASS v2**,
12/12 tests) builds the strict cohort, fits the locked GP, and appends trust-region proposals to the
repository's `BenchmarkJournal`. The solve half was never written. The tool's own docstring says it
"never solves"; it expects "Lane A's runner" to consume `BenchmarkJournal(path).recover()`, solve
each unresolved proposal, and record the outcome. No such runner exists anywhere in `tools/` or
`hornlab_search/`, so `runs/bo_follow/` is empty and even the campaign's single 3-solve smoke never
ran.

**The runner must produce rows in the source run's own `search.ndjson`.** The tool does not read a
separate outcome log: on resume it re-reads the run directory and matches issued proposals by
`design_hash` (`_resolution`, `apply_resolutions`). The natural implementation is therefore to
reconstruct each proposal as a `Design` and call the run's own `evaluate(...)` with the run's
resolved config and `run_dir`, which appends a standard row; do **not** hand-craft row JSON and do
**not** re-journal through `optimizer_benchmark.Problem.solve` (it would claim the same proposal
index/seed).

Deliverable: a runner that passes the acceptance tests in §8, then the four arms in §3 at 60 valid
solves each (arm 2 possibly 120, owner decision D5), with one GPU solve at a time and the standard
GPU-lock/hygiene rules.

---

## 1. Where this sits (state at handoff)

- Campaign: Rev 6.2 whole-loudspeaker, plan
  `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`.
  Budget §8.1: 72 h whole-speaker search (60 %), 16 h installed library, 20 h horn feeders.
- BO governance: `docs/evidence/campaign_rev6_2026-12-12/lanes/PROTOCOL.md` §4b, lines 116-146.
  It **replaces** plan §10's "no BO" line; `bo/**` itself stays unedited.
- Arm plan: `docs/evidence/campaign_rev6_2026-12-12/science/BO_ARM_PLAN.md` (commands, admission
  arithmetic, cohort rules).
- Tool review: `docs/evidence/campaign_rev6_2026-12-12/science/BO_ADAPTER_REVIEW.md` (PASS v2;
  round-trip 5/5 types, refusal exit 2, fit 1.468 s / propose 0.259 s on 40 rows, 5.0 % idle at
  batch 1, 12/12 tests).
- Live queue on 2026-12-13 22:31 ET: Roll V2 CMA (pid 30040) -> `rev6c` combined block (6 compact
  seedchecks + 8 installed horn+woofer solves, controller pid 17640) -> the owner acoustic night
  (5 HF + 7 v4 + 8 hybrid, controller pid 32612). BO is **not** in any queue.
- Speaker work (S3/Queue 2) is a separate gate: S1/S2 PASS, S3 FAIL on the v1c replay. Do not
  couple the horn-objective BO arms to S3; §4b says each speaker lineage gets its own BO trigger
  after Queue 2 starts.

---

## 2. The exact gap

`rev6_bo_follow.py` (read its docstring, lines 1-123) does all of this and stops:

1. builds one strict cohort from a run (identity: brief content hash, score/fitness, frequency
   grid, mesh policy, ordered searched controls + pinned values; bounds are *not* identity);
2. enforces the trigger `max(20, 3 x searched_controls)` over unique valid solves;
3. fits the locked GP and runs one TuRBO step (trust box -> scrambled Sobol -> qLogNEI -> argmax)
   using the same loop as `optimizer_benchmark.run_turbo`;
4. decodes the chosen unit vector once, through the run's own space, into `design_hash` + params;
5. fsyncs a `proposed` record through `BenchmarkJournal`, then writes `<out>/state.json`;
6. on `--resume`, re-reads the run, replays outcomes into the trust region **by design hash**, and
   issues the next indices.

It never meshes, never calls a solver, never takes the GPU lock (`rev6_bo_follow.py:7-9`). The
missing consumer must turn an `unresolved` journal proposal into a real evaluation in the run that
the cohort came from.

---

## 3. The four arms (from `BO_ARM_PLAN.md`; identity-checked there)

| arm | family | run | EPW | free controls | trigger | valid rows | budget |
|---|---|---|---:|---:|---:|---:|---:|
| 1 `freeform_osse_home_fit` | FREEFORM grid | `runs/20261211T160728Z-screen-b0a825` | 8.0 | 8 | 24 | 40 | 60 |
| 2 `biradial_home_fit` | biradial | `runs/20261211T162622Z-screen-d7304f` | 8.0 | 7 | 21 | 40 | 60 or 120 (D5) |
| 3 `biradial_fit` | biradial | `runs/20261211T142129Z-screen-fcaaa2` | **6.0** | 8 | 24 | 120 | 60 |
| 4 `cl3_a6b3` | compact v2p | `runs/20261212T060645Z-screen-54599b` (same ndjson in rev6b/rev6c) | 8.0 | 11 | 33 | 200 | 60 |

Rules that bind the runner:

- **One run per arm.** Never pool arms, EPW 6 with EPW 8, or different control sets. Arm 3 also
  adds `mouth_exponent`, so its space is not arm 2's.
- Arm 4's matched CMA side is a strict resume of the same run to `--budget 260`; use the rev6c copy
  for proposals so they land beside the copy the next queue solves from.
- Arm 2's CMA side (`G3` biradial resume, `--budget 160`) is already queued; §4b wants equal
  budgets, so the pair is either 60/60 (trim) or 120/120 (leave). B recommends 120/120; the owner
  picks (D5).
- Per-arm command (proposal side, Bayesian interpreter, `PYTHONPATH=<COPY>`):
  `<bayes> tools/analysis/rev6_bo_follow.py --time-fit --run <RUN>`
  `<bayes> tools/analysis/rev6_bo_follow.py --run <RUN> --budget <B> --dry-run`
  `<bayes> tools/analysis/rev6_bo_follow.py --run <RUN> --budget <B> --smoke 3 --batch 1`
  `<bayes> tools/analysis/rev6_bo_follow.py --run <RUN> --budget <B> --resume <out>/state.json`
- Default output: `<COPY>/runs/bo_follow/<run_id>/` (`state.json` + `proposal_journal.jsonl`).
  `runs` is a junction shared with the main checkout (`hornlab-runtime-rev6c/runs` ->
  `hornlab-search/runs`), so both trees see the same files.
- Exit codes: 0 ok, 2 typed refusal (trigger/identity/fit/proposal/type), 3 unreadable run.

---

## 4. Contract for the runner (requirements)

**R1 - Two interpreters, one direction.** Proposals run in the Bayesian interpreter
(`C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe`, or `.venv-bayes`, or
`HORNLAB_STUDY_PYTHON`); solves run in the production `.venv` with `PYTHONPATH` set to the proven
runtime copy. The production `.venv` has no BoTorch; the Bayesian env must not be used for the
solve path. Record the resolved `hornlab_search.__file__` in the run log; a `-wt`/`forks` import is
a failure.

**R2 - Recover, do not invent.** Read proposals with
`BenchmarkJournal(<out>/proposal_journal.jsonl).recover()`; every `unresolved` record is a pending
solve keyed by `proposal_index` and `design_hash`. A record with an incomplete tail is repaired by
the tool, never by the runner.

**R3 - Decode and prove.** Rebuild the design from the record's `params` through the run's own
space and assert the rebuilt `design_hash` equals the recorded one. A mismatch is a typed refusal
and stops that proposal, not the arm.

**R4 - Evaluate through the run's own path.** Call the same evaluator the run uses (`evaluate(...)`
in `hornlab_search/search/evaluate.py` writes the standard `search.ndjson` row) with the run's
resolved config, mode/fidelity, run directory, store and backend. **Never hand-write a row** and
never write to a different run directory than the cohort's. Do not call
`optimizer_benchmark.Problem.solve` for a journal proposal: it writes its own proposal record and
would claim the same index/seed.

**R5 - Resolution is by design hash.** The proposal tool resolves on the next `--resume` by finding
a row in the source run whose `design_hash` matches (`_resolution`: `ok` + finite objective =
`measured`; a row exists but none measured = `refused`; no row = `pending`). The runner therefore
has one job per proposal: make the row appear, with the run's own schema and identity. A cached
row (same design, cache hit) still counts as solved for the campaign's valid-row census; do not
fabricate a solve to avoid a cache.

**R6 - Batch and idle.** §4b's CPU-starvation rule: fit/propose must not leave the GPU idle more
than ~20 %. The tool measures `--time-fit` and proposes batch 1 by default; if a measured batch 1
idle is above the ceiling and batch 4 is under it, it auto-selects 4. The runner must not choose a
batch by hand; if the runner's own solve time differs, re-run `--time-fit` and take the smallest
batch the rule allows.

**R7 - Stop and resume.** A kill between `proposed` and the row write leaves an unresolved
proposal; restart must re-solve it (or accept a cache hit) and continue, never duplicate an index.
A restart after the row write refits nothing (rows digest unchanged) and issues only the next
indices. Test both.

**R8 - Refusals are outcomes, not failures.** A geometry/mesh refusal is recorded as a row with
`ok: false` (the run's normal refusal row) and resolves the proposal as `refused`; it must not abort
the arm. A pipeline error (solver crash, OOM) follows the normal retry-once rule, then stops that
proposal and records it; two consecutive pipeline failures stop the arm and report.

**R9 - No duplicate work.** One resolution per proposal; strictly increasing proposal indices; no
design hash solved twice within an arm; the runner's own ledger must be derivable from the journal
and the run rows, not a second source of truth.

**R10 - GPU discipline.** One solve at a time machine-wide; `HORNLAB_GPU_LOCK=refuse`;
`gpu-clean` before the arm and record the VRAM baseline next to every peak; never kill
`julia.exe`; no second GPU job while a night is live. The campaign's nights share one lock
(`runs/.gpu.lock` through the junction), so an arm must wait for the live queue or run in a gap.

**R11 - Logging and evidence.** Capture the exact command, exit status, interpreter, resolved
package path, arm run id, proposal indices, design hashes and J per solve. The evidence standard is
the project's: real terminal bytes, JUnit counters, no tolerance changes.

**R12 - No scope creep.** Do not edit `tools/analysis/rev6_bo_follow.py`, `hornlab_search/bo/**`,
the frozen `01_CONTRACTS.md`, or the reviewed arm definitions. The only pending one-line change in
the reviewed path is the documented `BRIEF is not None` fix in `tools/analysis/optimizer_benchmark.py`
(PROTOCOL §4b tool bullet); it belongs to whoever lands the runner, with B's review.

---

## 5. Code map

| piece | path | why it matters |
|---|---|---|
| proposal tool | `tools/analysis/rev6_bo_follow.py` (82 KB; docstring 1-123; `run_follow` 1342-1530; `_resolution` 972-1004; `apply_resolutions` 984-1004) | the contract above; read only |
| journal | `tools/analysis/optimizer_benchmark.py` (`BenchmarkJournal` 106-330; `recover` 181; `propose` 222; `resolve` 267) | durable proposal records; schema `optimizer-benchmark-journal-v1` |
| cohort/model/turbo | `hornlab_search/bo/cohort.py`, `model.py`, `turbo.py`, `acquisition.py` | reused by the tool; not to be edited |
| evaluator + row writer | `hornlab_search/search/evaluate.py` (`evaluate` 961+) | the run's own path that appends `search.ndjson` |
| run identity | `hornlab_search/config.py` (`load_config`, `mesh_spec`, `solve_spec`) | resolve the arm's config and fidelity exactly |
| tests | `tests/test_rev6_bo_follow.py`, `tests/test_optimizer_benchmark*` | the tool's 12/12; extend for the runner |
| runbook | `docs/guides/BAYESIAN_STUDIES_RUNBOOK.md` | interpreter/capability rules |
| arm plan | `docs/evidence/campaign_rev6_2026-12-12/science/BO_ARM_PLAN.md` | exact per-arm commands and cohort rules |
| review | `docs/evidence/campaign_rev6_2026-12-12/science/BO_ADAPTER_REVIEW.md` | what is already proven and what is not |
| governance | `docs/evidence/campaign_rev6_2026-12-12/lanes/PROTOCOL.md` §4b | budgets, order, collapse rule, "BO never blocks the queue" |

---

## 6. Open decisions (owner or senior)

- **D1 - Where the runner lives.** Campaign-specific `tools/analysis/rev6_bo_arm.py` (small, easy
  to review) vs a generic `hornlab_search` runner usable by speaker arms later. Recommendation:
  campaign-specific first, with the evaluate/row path imported from `hornlab_search`, so the
  generic form is a later refactor.
- **D2 - Solve entry point.** Reuse `evaluate(...)` directly (writes the row) vs the CLI `run`
  path with a one-design config (heavier, resolves identity again). Recommendation: `evaluate`
  with the arm's resolved config, after R3's rebuild proof.
- **D3 - Orchestration.** One process alternating proposal and solve (imports BoTorch only in the
  proposal step) vs two processes and a journal handoff. Recommendation: two processes (Bayes
  proposes, production solves) so neither environment is polluted; the journal is already the
  interface.
- **D4 - Batch.** Start batch 1; apply the tool's measured idle rule. Do not hard-code 4.
- **D5 - Arm 2 budget.** 60/60 (trim the queued G3 resume) vs 120/120 (leave it). B recommends
  120/120; the owner must pick because it changes the queued CMA resume.
- **D6 - Scoring comparability.** The arms optimise the same F/J as their runs (identity-proven);
  do not rank BO J against another brief or fidelity. The report must say which score each arm
  used.
- **D7 - Cache hits.** A proposal that hits the run's cache still produces a row and resolves as
  `measured`/cached; it counts for the valid-row census. Do not count it as a fresh GPU solve when
  reporting hours.
- **D8 - Journal home.** Proposals default to `<runtime>/runs/bo_follow/<run_id>/`; because `runs`
  is a junction this is visible from both trees. Keep it there; do not split the stream.
- **D9 - Speaker arms.** §4b says each speaker lineage gets its own trigger after Queue 2 starts;
  the runner should not be hard-coded to horn-only, but do not build the speaker path before S3 is
  signed.
- **D10 - Approval.** New code needs the normal review; the campaign sanctions the arms, not an
  unreviewed solver path. B reviews the runner before the first real arm.

---

## 7. What "done" looks like for the first arm

1. `--dry-run` cohort report on arm 1: 40 rows, 8 controls, trigger 24, identity lines as in
   `BO_ARM_PLAN.md`.
2. One 3-solve smoke (`--smoke 3`): three journal proposals, three solved rows in the run, no
   duplicate index, resolutions applied once on the next `--resume`.
3. One no-solve resume: refits nothing, issues nothing, `state.json` notes unchanged except the
   prior replay.
4. One kill/resume: a killed solve leaves an unresolved proposal; restart re-solves it (or hits
   cache) and continues.
5. Arm 1 at 60 valid solves: report best J, best-row angles, valid-row count, fresh vs cached
   solves, GPU seconds, and the TuRBO-vs-CMA comparison against the matched CMA side.
6. Only then repeat for arms 3, 2, 4 (order in `BO_ARM_PLAN.md`; arm 4 after the compact segment).

---

## 8. Acceptance tests (must run and be pasted)

| test | command | pass condition |
|---|---|---|
| tool regression | `.venv\Scripts\python.exe -m pytest tests/test_rev6_bo_follow.py -q` (production env, CPU) | all pass, 0 skipped |
| round trip | `<bayes> tools/analysis/rev6_bo_follow.py --roundtrip-check` | 5/5 types, max unit error 0 |
| cohort dry run | `<bayes> ... --run runs/20261211T160728Z-screen-b0a825 --budget 60 --dry-run` | identity + 40 rows + trigger 24; exit 0 |
| 3-solve smoke | `<bayes> ... --run ... --budget 60 --smoke 3 --batch 1` then the runner | 3 proposals, 3 rows, unresolved 0 |
| no-solve resume | `<bayes> ... --resume runs/bo_follow/<id>/state.json` | no new index, no refit, notes only the replay |
| kill/resume | kill the runner mid-solve, restart | unresolved 1, then resolved once; no duplicate index |
| identity refusal | point the tool at a different-fidelity run | exit 2, one-line reason, no journal write |
| geometry refusal | a proposal that cannot mesh | row `ok: false`, resolution `refused`, arm continues |
| duplicate guard | replay a solved proposal | one resolution, no second row |
| GPU hygiene | `gpu-clean`, baseline/peak, lock refused | lock not stolen, no second solve, peak recorded |

Do **not** weaken a test to make it pass. The project rule is a failure is information.

---

## 9. Reading order and budget (do not bulk-read)

1. This file.
2. `PROTOCOL.md` §4b only (lines 116-146).
3. `BO_ARM_PLAN.md` (9 KB).
4. `BO_ADAPTER_REVIEW.md` (4 KB).
5. `rev6_bo_follow.py` docstring (1-123), then `run_follow`, `_resolution`,
   `apply_resolutions` only.
6. `BenchmarkJournal` (`optimizer_benchmark.py` 106-330).
7. `hornlab_search/search/evaluate.py` `evaluate` signature and row write.
8. `tests/test_rev6_bo_follow.py`.
9. `BAYESIAN_STUDIES_RUNBOOK.md` if the interpreter is unclear.

Skip: the full campaign plan (read §7.1/§8.1 only), `docs/research/**`, the old BO study docs, and
any `-wt`/`forks` tree.

---

## 10. Risks and guards

| risk | guard |
|---|---|
| second proposal stream / split journal | tool refuses a different `--out`; keep one `runs/bo_follow/<run_id>/` |
| duplicate index or row | journal `proposal_index` is global and increasing; runner ledger from recover() |
| re-journal through `Problem.solve` | forbidden (tool docstring 84-89); call `evaluate` instead |
| mixing EPW 6 and EPW 8 | one run per arm; arm 3 alone |
| GPU contention with the live queue | wait for the shared lock; `HORNLAB_GPU_LOCK=refuse`; never kill |
| interpreter pollution | proposals in Bayes env, solves in production `.venv` with runtime `PYTHONPATH` |
| BO starving the queue | §4b: BO never blocks; a refusal or two failures releases CMA |
| trust-region collapse | fallback: remaining solves go to CMA from the best design (§4b) |
| replay/kill defect repeating the S3 failure | exercise kill/resume and no-solve resume before a real arm |

---

## 11. Definition of done for this handoff

- Runner code reviewed (B) and landed on a branch; no push without CONTINUITY/ISSUES updates.
- The 3-solve smoke + no-solve resume + kill/resume evidence pasted in
  `docs/evidence/campaign_rev6_2026-12-12/science/BO_RUNNER_EVIDENCE.md`.
- Arm 1 queued in a night with the exact command, GPU lock rule and timeout; arms 3, 2, 4 after.
- `ACTIVE_STATE.md` and `CONTINUITY.md` updated in the same commit as any queue change.
- The owner decides D5 (arm 2 60 vs 120) before that arm is queued.
