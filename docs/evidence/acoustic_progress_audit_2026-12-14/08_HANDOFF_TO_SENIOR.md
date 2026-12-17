# Handoff to the senior agent — copy everything below the line to send

---

You are the independent senior reviewer for a completed HornFab audit. Do not merely summarise or
endorse it. Reconstruct, spot-check, adjudicate, and design the next queue.

## Where everything is

Base path: `C:\Users\hunte\Hrns\hornlab-search\docs\evidence\acoustic_progress_audit_2026-12-14\`

Read in this order:

1. `00_EXECUTIVE_REPORT.md` — the verdicts in 5 minutes (horn: yes; system: no; prototype: blocked on CAD).
2. `07_SENIOR_HANDOFF_CONTEXT.md` — **read this before designing any queue.** Combined horn+woofer
   solve pipeline and failures, the BoTorch/BO history (including the November matched test BoTorch
   won, and the fact that `b0a825`'s best is a BoTorch proposal), the full queued-vs-failed ledger,
   winner pick-list, budget re-evaluation, and three costed queue options (A: audit firm plan
   7.7 GPU-h; B: BO-arm completion ~7–12 h; C: `speaker_v1` campaign ~8 h).
3. `06_SENIOR_REVIEW_PACKET.md` — claims table C1–C18 to mark PASS / FAIL / NOT TESTED, key
   counterexamples, the strongest contrary explanation, and unresolved owner decisions.
4. `02_ACOUSTIC_PROGRESS.md` — cohort/lineage/optimizer evidence, loading definitions, compact gate.
5. `03_SYSTEM_AND_BUILD_READINESS.md` — installed-case reality, woofer shortlists, A–E evidence levels.
6. `04_NEXT_7_DAY_GPU_PROPOSAL.md` + `data\queue_proposal.csv` — the proposed 7-day plan.
   **The CSV is a planning table, NOT a runnable queue. Nothing in this package has been dispatched.**
7. `01_CENSUS.md`, `05_REPRODUCTION_AND_LIMITATIONS.md` — census, data dictionary, reproduction
   commands, and the 13 limitations that bound every claim.

Machine-readable evidence (same folder): `data\run_ledger.csv`, `data\queue_ledger.csv`,
`data\response_ledger.csv`, `data\cohort_metrics.csv`, `data\parent_child_pairs.csv`,
`data\candidate_ledger.csv` (24 candidates with F/J, H/V, dims, loading, L_spk, SYS-18),
`data\queue_outcome_summary.csv`, `data\bo_run_summary.csv`, `data\installed_cohort_summary.csv`,
`data\plots\` (6 PNGs), `analysis\` (all scripts; start with `make_handoff_context.py`,
`constancy_profile.py`, `candidate_ledger.py`), `data\input_manifest.csv` (31 SHA-256-pinned
inputs), `data\evidence_manifest.csv` (72 files), `data\commands.log` (exact commands + exit codes).

Frozen snapshot: HEAD `080be154149b8df7e2dfcd45978aff7a1ed75d7f`, branch
`task/rev55-sci-2026-12-11`, cutoff **2026-12-14T13:26:02Z**. The tree is dirty and other lanes are
active — recheck git/queue state yourself; do not trust the snapshot blindly.

## Your job

1. **Adjudicate C1–C18** in `06` §1 as PASS / FAIL / NOT TESTED with your own reproduction commands
   and observed outputs. Spot-check at minimum: the W1 replay parity, `e914` vs `570c`/`34c1`,
   one compact design at both tiers, the 8-case L_spk table, one refused row, one duplicate row,
   and the `b0a825` BO-proposal attribution in `07` §2.2.
2. **Seek counterexamples**: an older horn that beats the December family under the same policy, a
   system case that passes SYS-18, a BO result that contradicts the warm-start claim, a cheaper
   explanation for the December gain (pool bias, mesh tier, selection luck).
3. **Pick the winners**: decide which exact designs (hashes in `07` §4) deserve installed
   verification, a reversible printed/spun prototype, or neither — and which lineages to stop.
4. **Challenge the budget**: the audit proposes 7.7 GPU-h firm (options A/B/C in `07` §6). Say what
   you would cut, add, or re-sequence, with GPU-hour estimates grounded in the measured costs
   (screen ~30 s, verify ~37 s, installed ~7.5 min, BO step ~73 s wall in November).
5. **Deliver**: a short adjudication report (PASS/FAIL/NOT TESTED per claim, with commands), a
   revised dependency-aware queue schedule with budgets, entry/abort gates, exact config/artifact
   paths and owners, CPU-parallel vs GPU-serial tasks, and the owner decisions still required.

## Constraints

- CPU-only for your review. **No GPU solves, no queue launches, no config/code edits, no promotion**
  without separate authority. (`HORNLAB_GPU_LOCK=refuse`, thread caps = 1, project `.venv`.)
- BoTorch work, if you inspect it, runs only in the sanctioned bayes-venv
  (`C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe`) with `PYTHONPATH` set to the
  named runtime copy — never the production `.venv`, where BO tests skip silently.
- Never rank F (`home_w1_v1`), J_v11, and L_spk (v2) against each other; never pool EPW6 with EPW8;
  never equate the three loading bands (700–900 / 900–5600 / 800–1100 Hz); `best.json` is
  authoritative, `run.json.best` lagged it on live runs.
- Respect the owner rules in `hornlab-search\AGENTS.md` (one constant angle; size policy; no frozen
  contract changes). The one-constant-angle gate is not negotiable in your recommendations.
- If you find the audit wrong, say so with evidence — that is the point of the review. A plausible
  guess is not an answer; static checks are not runtime proof.

## The three corrections to apply while reading

1. “F does not predict L_spk” rests on n = 8 (spread 0.269) — suggestive, not a law; the n = 6
   version was withdrawn by the owner. A defensible test needs the full 63-case cohort on one
   score version.
2. Best EPW6 installed (FAV-009, 2.2001) and best EPW8 installed (`a6b3` 10in, 2.6378) are
   different mesh cohorts — never compare them directly.
3. `b0a825`'s best (1.9711) is a BoTorch proposal journalled into a CMA run; credit it correctly,
   and do not resume that finished run.

--- END OF HANDOFF ---
