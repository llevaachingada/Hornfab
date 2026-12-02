# Horn Explorer — read-only preflight evidence (2026-12-02)

**Status: audit only. No implementation, no solver, no git mutation in the preflight pass.**

Repo boundary at audit time: `HEAD cebf605ba56fd241d6bff2aecaaeb66fc03fad1c`, branch
`hornfab-all-2026-11-18`, 98 modified / 238 untracked paths; GPU and CPU lane locks free, no running
job. Full machine-readable packet and raw JSON output were written to the gitignored
`scratch/2026-12-01_horn_explorer_preflight/` (`preflight.md`, `inventory.json`, `evidence.jsonl`,
`raw_overlap_summary.json`, `overlap_deepdive.json`, `intra_run_collision.json`). This README is the
committed summary; the scratch packet is local and reproducible from the commands below.

## Handoff identity (unknown)

The DeepSeek preflight prompt named `HornFab_Horn_Explorer_Opus_Handoff_Cost_Aware_v3.md`; no file by
that name exists under `C:/Users/hunte`. The nearest dated document,
`C:/Users/hunte/Downloads/HornFab_Horn_Explorer_Senior_Opus_Implementation_Handoff_2026-12-01.md`
(SHA256 `1129cd998a3c2a46eb05884e329da489e03c41d3962c25d38e3397574ad0386e`), was read in full and
used. Owner confirmation of the intended attachment is still open.

## Counts (distinct denominators)

```text
dataset/index.jsonl     54,923 rows / 47,007 ok / 53,030 unique design_hash / 2,342 traces
dataset_cpu/index.jsonl  1,887 rows /  1,733 ok /  1,886 unique design_hash /    86 traces
V11 ledger meta: 514 configs, 10,883 raw rows -> 10,856 dedup, 1,804 s
replayed compatible 8,318 | no stored response 1,677 | incompatible 839 | unloadable 22
grades E1 55, E2 6002, E3 2261, E4 2516, ungraded 22
parity: 3,566 pass, 4,422 target-differs, 330 score-input-differs
```

Index rows are not unique horns and `ok` is not an acoustic pass. The two index schemas expose only
12 keys (no mesh/solve hash, response digest, dimensions or brief identity). Ledger counts, grades
and parity match the handoff exactly; the GPU index drifted by +2 rows/+2 ok since the handoff.

## Decisive finding: replay-tier collision

`objective/replay.py::replay_run_dir` tries `run_dir/designs/<hash>` before
`run_dir/verify/designs/<hash>` (L998–1000). A raw, pre-dedup audit found:

```text
run dirs: 1,203 screen / 131 verify
screen occurrences 62,733 (54,704 unique hashes); verify 139 (118 unique)
cross-run hash intersection: 56
run dirs with verify/designs/: 108
run dirs with same hash in designs/ AND verify/designs/: 94 (349 occurrences)
ledger hashes spanning both tiers: 10
sampled colliding pairs with different response.npz SHA256: 10/10 intra-run, 11/12 cross-run
```

Real counterexamples: `0636d3f22d5c` screen J 3.7525 / E2 (18 freqs, 3,486 dof, balloon 16×32)
vs verify J 3.6645 / E1 (29 freqs, same dof, balloon 23×45); `e85cdd7c61f6` screen J 3.2940 / E2
vs verify J 3.3406 / E1; `01f4562e93fc` screen 12 freqs / 1,016 dof vs verify 25 freqs / 4,491 dof;
`15c2f35b4235` screen dir without `response.npz`, verify dir with one. The handoff's stated
zero-collision check is therefore contradicted: an Explorer must carry an explicit tier/artifact
locator and refuse ambiguous selection.

## Anchors confirmed (current HEAD)

- Catalog ingestion: `tools/analysis/catalog.py::{scan_root L722, records_for L1032}`;
  `dataset/store.py::__init__ L147 → _open_existing L193` always opens `r+b` and truncates torn tails
  (L209–226) — no read-only constructor.
- Replay/ledger: `objective/replay.py::{replay_record L925, replay_run_dir L980, rank_complete L492}`;
  `tools/analysis/v11_evidence_ledger.py::process_run L306` (both tiers L313–314,
  mode-based selection L313–349).
- Identities: `dataset/identity_v2.py::{physical_solve_id L40, score_id L55}`;
  `dataset/catalog_identity.py::catalog_identity_from_record L148`; catalog `score_hash` is a schema
  identity, **not** replay `score_id` (L152).
- GUI: no route table — `gui/server.py::_get_uncoalesced L288`, `elites L480`;
  `gui/study_designs.py::observations L916` provides paginated rows; `app.js::ROUTES L221–350`.
  **No Explorer-equivalent route exists**; Elites is gate-audit-only (`gui/data.py::_gate_audit_paths L5114`).
- Metrics: H/V width `metrics/polar.py::beamwidth_deg L69`; DI balloon-vs-cuts switch
  `metrics/compute.py L97–99` with `di_source`; loading `metrics/acoustic_v2.py::loading_onset L215`.
- QD/Pareto/BO: `search/cma_me.py::{_DESCRIPTOR_FIELDS L114, QD_PROTOCOL v3 L92, soft/hard split L431–443}`;
  `bo/pareto.py::nondominated L30` (2-D strict-weak, no epsilon);
  `bo/metric_training.py::{extract_v11 L276, _deduplicate L611}`;
  `search/campaign_size_policy.py::require_new_campaign L25` still refuses size5 metric-composite/Pareto BO.

The proposed seam is a thin read-only occurrence adapter (never `DatasetStore`), explicit
tier/artifact locators, canonical replay with ambiguity refusal, one new GET route plus JS route
entry, and reuse of existing pagination and detail views. No architecture was selected.

## Reproducibility and tests

Interpreter `.venv\Scripts\python.exe` (Python 3.12.10 per `TOOLCHAIN.md L13`); thread caps set to 1.
Commands: streaming Python counts over both `dataset*/index.jsonl` and the V11 ledger;
`scratch/2026-12-01_horn_explorer_preflight/{raw_overlap_audit,overlap_deepdive,intra_run_collision}.py`;
`tools/night_status.py --since-hours 48` (exit 1 from historical failures, no active job).

Reviewed and run, no solver or shared-source write:

```text
.venv\Scripts\python.exe -m pytest -q tests/test_bo_pareto.py tests/test_v11_evidence_ledger.py -p no:cacheprovider
.....................                                                    [100%]
EXIT=0
```

Other relevant tests (catalog, replay, dataset store, GUI elites, study pagination, metrics, CMA-ME,
BO metric training, browser checks) are proposed but were **not** run: they were unreviewed for
solver/subprocess/source-write side effects. Nothing here claims a full suite pass or measured query
performance. Open questions are the attachment identity, ownership of concurrent untracked field/woofer
files, and whether `field_bridge` writes derived artifacts.
