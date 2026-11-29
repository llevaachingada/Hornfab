# Directional-throat metric-BO readiness (WP6) — 2026-11-29

**Scope.** Can the metric-aware BO stack (`hornlab_search/bo`, `hornlab_search/studies`) be taken to a
`dt_A_honly__home700_v11cd` study on the CMA rows that exist today? This document finds the integration
refusals *before* the cohort reaches 100 rows, per
`docs/handoffs/directional_sculpt_2026-11-29/WP6_bo_bridge_readiness.md` and runbook §13.

**Machine.** One workstation, RTX 4060 present, CPU only for this pass (no solves, no nights, no
`hornlab-search search/run`). Interpreter `.venv\Scripts\python.exe` (3.12) for cohort/encoding work;
`..\oc-wt\bo-study\bayes-venv\Scripts\python.exe` for the BoTorch steps, exactly as runbook §13 orders.
A GPU night (the `dt_A_honly_s*` tranche itself) was live for the whole pass, which is why the s1 row
count moves between sections; every number below is labelled with the log that contains it.

**Raw logs** (`scratch/wp6_bo_readiness_2026-11-29/logs/`, local/gitignored): `00_env` … `12_knob_recovery_probe`.
Each log is UTF-8 (no BOM), LF-normalised, merged stdout+stderr of the command on its first line (the
`$ ` header). Quotes below are contiguous substrings of those files; §8 records the scripted check.

Snapshots. Every number below is a snapshot, not a final state: the s1 tranche run
`20261129T062217Z-screen-d5ea9e` was still appending rows during this pass (the cohort and preflight
runs were re-taken once for that reason, and the `prepare_study` dry run in §5 still shows the earlier
27-row s1 cohort). B1 and B2 are structural refusals, so the exact counts do not change the verdict.

---

## 1. Environment

```text
$ C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe -c import sys,torch,botorch,gpytorch;print('bayes-venv', sys.version.split()[0], 'torch', torch.__version__, 'botorch', botorch.__version__, 'gpytorch', gpytorch.__version__)
bayes-venv 3.12.10 torch 2.14.1+cpu botorch 0.18.1 gpytorch 1.15.2
```
(`00_env.log`; the following `FutureWarning` about `torch.jit.script` is from torch itself, elided here.)

The registry already carries the task identity the campaign needs — `builders.DT_A_HONLY_TASK_NAME =
"dt_A_honly__home700_v11cd"` with config `examples/typologies/directional_throat_2026-11-29/dt_A_honly_s1.yaml`,
brief `examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml`, objective 11. No
registry edit was needed (and none was made).

## 2. Knob recovery and recipe intake — PASS

Rebuilding the `Design` from `runs/<run>/designs/<hash>/design.json` and the run's config, then
`GeneratedSpace.knobs_for(design)`:

```text
config dt_A_honly_s1 objective 11 gen grid
space keys ['g_dst_h_curv_per_mm', 'g_dst_h_radius_mm', 'g_dst_h_waist_z_mm'] seed knobs {'g_dst_h_radius_mm': 10.5, 'g_dst_h_waist_z_mm': 32.0, 'g_dst_h_curv_per_mm': 0.008} 14.4s
627d297f74ce hash match: True hash 627d297f74ce
  knobs_for -> {'g_dst_h_curv_per_mm': 0.01541545, 'g_dst_h_radius_mm': 10.1193902061, 'g_dst_h_waist_z_mm': 34.2333481161} 12.7s
  recipe -> 627d297f74ce match: True 5.1s
```
(`12_knob_recovery_probe.log`; the same four-line pattern repeats for `8a99c6ec2c23`, `e2c4df60b49b`,
`f4fadfdda409` — elided, all `hash match: True`, all `knobs_for` non-null, all `recipe` hashes equal to
the recorded `design_hash`. Wall times in that log are inflated by the live night.)

`knobs_for` resolves the saved design through `family_registry.generated_knobs_families()` →
`directional_throat_family.resolve_grid`, i.e. the persisted recipe, never geometry inversion. The
`metric_intake` path (`design_from_recipe` / `_historical_design`) agrees: both reproduce
`design_hash` exactly, and a generated record without a `provenance.generator` block is refused with
`Unavailable` rather than inverted.

This is pinned by the new test file (one test per gate; `5` saved designs from the smoke run and the
three tranche runs, `2` smoke designs + `1` per other run):

```text
$ .venv/Scripts/python.exe -m pytest tests/test_directional_throat_bo_intake.py -p no:cacheprovider
.......                                                                  [100%]
7 passed in 353.92s (0:05:53)
```
(`11_pytest_bo_intake.log`; the wall time is dominated by row-geometry rebuilds on a loaded machine —
measured 10–13 s per design while the night was solving — not by the assertions.)

## 3. Cohort (`tools/analysis/study_cohort.py`) — 124 usable rows, 0 scoring exclusions, 3 config groups

`--help` first, as the WP requires:

```text
usage: study_cohort.py [-h] --config CONFIG --dataset DATASET --out OUT
                       [--limit LIMIT] [--run-id RUN_ID]
                       [--allow-unranked-replay]
                       [--expected-score-identity EXPECTED_SCORE_IDENTITY]
                       [--expected-brief-hash EXPECTED_BRIEF_HASH]

Prepare a task-specific scalar study cohort using canonical offline replay.
Reads dataset metadata/arrays without opening a writable DatasetStore. The
caller chooses one config, backend and fidelity. Distinct dependency/grid
groups remain separate; the largest compatible group is selected and all
exclusions disclosed.
```
(`01_study_cohort_help.log`.) Note what it does **not** have: a `--task` option. The tool is
config-scoped (`--config` is required and `prepare()` skips every record whose catalog `config_name`
differs), so "all `dt_A_honly_s*` runs together" is three cohorts today, not one.

Three invocations, one per campaign config, into scratch cohorts:

```text
$ .venv\Scripts\python.exe -m tools.analysis.study_cohort --config examples/typologies/directional_throat_2026-11-29/dt_A_honly_s1.yaml --dataset dataset --out scratch/wp6_bo_readiness_2026-11-29/cohort_s1 --limit 256
```
```text
  "counts": {
    "exact_complete": 49
  },
  "selection": {
    "group": [
      "f4dcdca807bdfad0",
      "91a9b43820780626",
      "c3ad3481e9c9",
      "aba20f7b4c4409d6"
    ],
    "group_count": 1,
```
(`02_cohort_s1.log`; the `$ ` header line and the `"source"` block it prints first are elided between the
two fences.)

```text
  "counts": {
    "exact_complete": 40
  },
```
(`03_cohort_s2.log`.)

```text
  "counts": {
    "exact_complete": 35
  },
```
(`04_cohort_s3.log`.)

| config | runs contributing rows | rows | usable (`metric_selection.status`) | exclusions |
|---|---|---:|---|---|
| `dt_A_honly_s1` | `20261129T061809Z-screen-47791b` 4 + `20261129T062217Z-screen-d5ea9e` 45 | **49** | `ok`, d=3, 49/49 selected | `excluded_ids: []`, `excluded_reasons: []`, `identity_excluded: []`, `other_dependency_grid_brief_groups: 0` |
| `dt_A_honly_s2` | `20261129T064621Z-screen-f5621c` 40 | **40** | `ok`, d=3, 40/40 | none |
| `dt_A_honly_s3` | `20261129T070953Z-screen-c438ae` 35 | **35** | `ok`, d=3, 35/35 | none |
| **task total** | 4 runs | **124** | — | — |

The per-config selection block is identical apart from the row count:

```text
    "metric_selection": {
      "status": "ok",
      "reasons": [],
      "d": 3,
      "n_available": 49,
      "n_compatible": 49,
      "n_unique": 49,
      "n_selected": 49,
      "n_min": 16,
      "n_max": 256,
```
(`02_cohort_s1.log`; `03`/`04` read `40` and `35` in the same positions. `n_min: 16` is the policy
floor, `n_max: 256` the cap.)

**Grouping.** All three configs land in **one** compatible group — the same four identity hashes
(`dependency_hash f4dcdca807bdfad0`, `grid_hash 91a9b43820780626`, `brief_hash c3ad3481e9c9`,
`task_identity aba20f7b4c4409d6`) — and the only difference between the configs is `name`, CMA `seed`
and the seed knob vector (bounds, generator block and brief are byte-identical; pinned by
`test_campaign_configs_are_one_bo_identity`). Row-level scoring identity is homogeneous:
`policy_hash 969f07055a0a7dee466cf4c6ca891e16cbb11cc565a5ea533276f9464c9065da`, one
`score_identity` per cohort family, and the six v11 components are present
(`load_j, other_base_j, cd_lw_j, cd_di_std_j, cd_nacc_j, offaxis_smooth_j`).

**So the 100-row floor is already met in raw rows (124), but not in any single admissible cohort (49 max).**
That is blocker B1 below.

## 4. Preflight (`tools/bo_compare/preflight_arms.py`) — the expected row refusal, and one real refusal

Run through the bayes interpreter with the three-layer `PYTHONPATH` from
`docs/research/metric_bo_2026-11-22/12_HANDOFF_2026-11-24.md` §2 (repo source, bayes site-packages,
`.venv` solver site-packages).

```text
$ C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe tools\bo_compare\preflight_arms.py --budget-profile comparison-25 --min-rows 100 --arm dtA_s1=dt_A_honly__home700_v11cd:scratch/wp6_bo_readiness_2026-11-29/cohort_s1
{
 "ready": false,
 "budget_profile": "comparison-25",
 "budget": {
  "screen_calls": 25,
  "verify_calls": 6,
  "total_calls": 31,
  "attempts": 150
 },
 "min_rows": 100,
```
(`05_preflight_s1_min100.log`, head; `exit=1`.)

```text
   "training_status": "ok",
   "n": 49,
   "d": 3,
   "n_eligible": 49,
```
(`05_preflight_s1_min100.log`, arm block.)

```text
   "execution_pins_match": true,
   "ready": false,
   "reason": "insufficient_rows: status=ok n=49 < 100"
```
(`05_preflight_s1_min100.log`.)

Everything else preflight checks is green on this task: task registered, config and brief exist,
objective 11, cohort `offline_scores.json` + `catalog.csv` present, `training_status: "ok"`, `d = 3`,
`execution_pins_match: true` (the measured mesher/BEM/plots SHAs of the rows equal the executing
interpreter's pins), and the named budget profile resolves. **The only refusal is the expected
`insufficient_rows`.** s2 was run under `comparison-60` for the same result (`06_preflight_s2_min100.log`,
`n: 40`).

Now the real finding. Teaching preflight the whole task by merging the three cohorts by hand
(concatenating `offline_scores.json` rows and `catalog.csv` rows under one payload, 124 rows; that is
*all* the current tooling allows) still admits only one config:

```text
$ C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe tools\bo_compare\preflight_arms.py --budget-profile comparison-60 --min-rows 100 --arm dtA_merged=dt_A_honly__home700_v11cd:scratch/wp6_bo_readiness_2026-11-29/cohort_merged
```
```text
   "n": 49,
   "d": 3,
   "n_eligible": 49,
```
(`07_preflight_merged_min100.log`, with `exit=1` and
`"reason": "insufficient_rows: status=ok n=49 < 100"`; 124 rows in, 49 out. The arm block is elided
between the two fences.)

The refusal codes, from the same join at the `bo.data` level:

```text
 "n": 49,
 "d": 3,
 "n_refused": 75,
 "refusal_codes": {
  "config_mismatch": 75
 },
 "refused_rows_per_catalog_config": {
  "'dt_A_honly_s2'": 40,
  "'dt_A_honly_s3'": 35
 },
 "first_refusal": {
  "id": "c997d381b7b32ddeab4837ab1ae772dd076d6d93a59601646cc41e9e7c0c8027",
  "reasons": [
   "config_mismatch"
  ],
  "shard": 107,
  "row": 151,
  "detail": "catalog='dt_A_honly_s2' score='dt_A_honly_s2' expected='dt_A_honly_s1'"
 },
```
(`10_merged_refusal_codes.log`.) The 49 accepted rows are one policy identity — the block is the
evidence that nothing *acoustic* is mixed:

```text
   "brief_hash": {
    "c3ad3481e9c9": 49
   },
   "dependency_hash": {
    "f4dcdca807bdfad0": 49
   },
   "task_identity": {
    "aba20f7b4c4409d6": 49
   },
```
(`10_merged_refusal_codes.log`.)

## 5. Encoding and `prepare_study` — encoding PASS (d=3), pipeline BLOCKED at the candidate pool

**Encoding.** `bo/encoding.py` is dimension-agnostic (`MIN_ACTIVE_DIM=1`, `MAX_ACTIVE_DIM=20`); the
historical `d=13` is a property of the M0 native task, not of the module. On this family
`ActiveProjection.from_space(GeneratedSpace(...))` yields `d = 3`, `full_d = 3`, active keys
`('g_dst_h_curv_per_mm', 'g_dst_h_radius_mm', 'g_dst_h_waist_z_mm')`, and
`normalize_design(design, verify_round_trip=True)` round-trips every saved design hash-exactly (test
`test_active_projection_accepts_the_three_knob_dst_space`). The cohort logs show the same `"d": 3` from
`select_metric_training_observations`. `bo/metric_identity.py` is also dimension-agnostic
(`bounds_payload` hashes the per-key box, not a count) and accepted these rows: the identity checks in
§4 produced zero `identity_excluded` rows. **No code change needed in either module.**

**`prepare_study` dry run.** Command (scratch root, `--min-rows 1`, scalar policy; the study was
never launched and nothing was deleted):

It must run under the bayes interpreter (the analysis/proposal steps import torch/BoTorch; `.venv` has
neither):

```text
training rows: 27 (min 1)
```
(`08_prepare_study_dryrun_pool4.log`; that run was made when s1 had 27 rows.)

The first attempt used the real command line unchanged and had to be stopped: after **~28 min**
(process start 13:00:44 local, `StartTime` from the process table; wall time until I terminated it —
there is no log, because I killed it) the study root held snapshot + training-manifest + training-dataset
+ analysis artifacts and the process was still inside `build_proposal`, in the Sobol pool builder (the
pool default is `bo.data.POOL_SIZE = 4096` candidates per seed, up to 3 seeds). Isolating that builder
at `n=8`:

```text
materialize_geometry REFUSED UnsupportedGeometryError: CAD/point-grid designs are unsupported by the canonical radial surface sampler
```
(`09_pool_probe.log`.)

```text
 "n_requested": 8,
 "seed": 31001,
 "seconds": 299.4,
 "status": "pool_exhausted",
 "n_candidates": 0,
 "counts": {
  "generated": 24,
  "schema_rejected": 0,
  "envelope_rejected": 0,
  "throat_rejected": 0,
  "geometry_rejected": 24,
```
(`09_pool_probe.log`; 24 = 3 seeds × 8. `299.4 s / 24 ≈ 12.5 s` per candidate, so the real
`4096 × 3 = 12288`-candidate pool needs **≈ 42 h of CPU per arm** before it can print the same
`pool_exhausted`.)

So the dry run was repeated with **only the pool size patched to 4** (in-process wrapper, documented in
the report; every other argument is the documented command). The pipeline then reached the package step
and refused:

```text
training rows: 27 (min 1)
```
```text
Traceback (most recent call last):
  File "C:\Users\hunte\AppData\Local\Temp\opencode\wp6_prepare_smallpool.py", line 31, in <module>
    sys.exit(prepare_study.main([
             ^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\hunte\Hrns\hornlab-search\tools\bo_compare\prepare_study.py", line 195, in main
    package = prepare_run_package(service, sid, lane=a.lane, deadline=deadline,
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\hunte\Hrns\hornlab-search\hornlab_search\studies\package.py", line 591, in prepare_run_package
    artifacts = {kind: _current_artifact(service, study_id, revision, kind)
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\hunte\Hrns\hornlab-search\hornlab_search\studies\package.py", line 543, in _current_artifact
    _validate_proposal_payload(raw)
  File "C:\Users\hunte\Hrns\hornlab-search\hornlab_search\studies\package.py", line 526, in _validate_proposal_payload
    raise Unavailable(f'current proposal artifact is {status}'
hornlab_search.studies.schema.Unavailable: current proposal artifact is pool_exhausted: pool_exhausted
```
(`08_prepare_study_dryrun_pool4.log`, `exit=1`.)

Snapshot → training (27 rows, `ok`) → analysis (GP fit and diagnostics completed) → proposal
`pool_exhausted` → package refused. **The BO study cannot propose on this family today**, whatever the
row count, because the pool's cheap geometry check only knows the rolled-family recipe.

The unfinished first study root is left in place as provenance:
`scratch/wp6_bo_readiness_2026-11-29/study_s1/` (snapshot, training manifest/dataset/npz, analysis; no
`package.json`); the small-pool run wrote `scratch/wp6_bo_readiness_2026-11-29/study_s1_pool4/`.

---

## 6. Readiness verdict

**BLOCKED.** Two blockers, both in `hornlab_search/bo` + `studies`, neither acoustic:

| # | Gate | State | Evidence |
|---|---|---|---|
| — | task registry, config/brief/objective, dependency pins, budget profile | **READY** | §1, §4 |
| — | encoding (`ActiveProjection`, d=3) and `metric_identity` on a 3-D `g_dst_*` space | **READY** | §5 |
| — | knob recovery + recipe intake (`knobs_for`, `metric_intake`) | **READY** (probe 4/4 smoke designs; test 5/5 across the four runs) | §2 |
| — | cohort replay on real rows | **READY** (124 rows, 0 scoring exclusions) | §3 |
| **B1** | one task-level cohort of ≥100 rows | **BLOCKED** — config-name equality, max 49 admissible of 124 | §3, §4 |
| **B2** | a candidate pool / proposal for this generated family | **BLOCKED** — `pool_exhausted`, 100 % `geometry_rejected` | §5 |

Worst case for the owner: at 100+ rows in *one* config, B1 disappears and preflight would pass; B2
remains and would still refuse at `prepare_run_package`.

### Blocker B1 — the cohort cannot be pooled across the campaign's seeds

`tools/analysis/study_cohort.py` requires one `--config` and drops every record whose catalog
`config_name` differs (`catalog._config_name(meta) != cfg.name`), and
`bo.data.build_native_training_set` then compares each row's catalog/score config name against the
payload's `cohort.native_config` and refuses `config_mismatch` otherwise (`bo/data.py`, the
`effective_config != expected_config` check). The campaign is deliberately three configs (three CMA
seeds) of one identity, so the 100-row floor is unreachable as specified: **124 rows in, s1 49 admitted,
s2 40 and s3 35 refused `config_mismatch`** (arithmetic from §3 and §4, not a new command).

**Minimal change (proposed; not implemented).**
1. `hornlab_search/bo/data.py::build_native_training_set`: accept a *set* of config names and refuse
   only rows outside it. Keep the current single-name behaviour as the default so every existing study
   and test is byte-identical: read `payload["cohort"]["native_configs"]` (list) and fall back to
   `["<native_config>"]`. The row-level policy identity already proves "one BO identity" across the
   accepted rows (`cohort_policy`: backend / brief_hash / dependency_hash / task_identity /
   objective_version / target / weights / metric_source, all fail-closed, plus single fidelity, grid
   and solve hash) — that block, not the config name, is what must stay homogeneous.
2. `tools/analysis/study_cohort.py`: allow `--config` to repeat (or add `--task NAME`) and write
   `cohort.native_configs` plus the resolved group; keep the largest-compatible-group selection and the
   exclusion disclosure as they are.
3. `tools/bo_compare/prepare_study.py`: pass the cohort's declared config set through (it already
   copies `cohort.native_config` implicitly via the payload; only the reader changes).

Cheaper alternative with no code change: run one seed to ≥100 rows (e.g. resume `dt_A_honly_s1` with a
new job id and `budget: 60`) and keep the other two seeds as diversity/CANDIDATE sources. That trades
campaign design for the floor; it does not help B2.

### Blocker B2 — the candidate pool has no sampler for a generated rows family

`bo/data.py::materialize_geometry` resolves only the rolled-family point-grid recipe and refuses
everything else:

```text
materialize_geometry REFUSED UnsupportedGeometryError: CAD/point-grid designs are unsupported by the canonical radial surface sampler
```
(`09_pool_probe.log`.)

`build_candidate_pool` counts that as `geometry_rejected` for **every** candidate (it is a property of
the family, not of the candidate), tries 3 seeds, and returns `pool_exhausted`; `prepare_run_package`
then refuses. The same seam blocked the c500 generated cohort on 2026-11-24 (`build_metric_pool` "no
candidates", `12_HANDOFF_2026-11-24.md` §5.2), so this is the second generated family to hit it.

**Minimal change (proposed; not implemented).**
1. `bo/data.py::materialize_geometry`: add a `directional_throat_family` branch next to the existing
   `rolled_family` one — `directional_throat_family.resolve_grid(block, brief_for_envelope_adapter(brief))`
   returns exactly `{"inner_points", "outer_points", "meta"}`, the same shape the rolled branch returns,
   and it is the authoritative geometry (it also asserts the frozen source/return rows). Guard it with
   `is_family_spec(block)` the way the rolled branch is guarded, so the refusal for genuinely
   unsupported recipes stays.
2. `bo/data.py::build_candidate_pool`: abort the seed loop when a *systematic* refusal means no seed can
   help (`geometry_rejected == generated` and `schema_rejected == 0`). Today a 100 %-refused family
   costs ≈ 42 h of CPU per arm before returning the same `pool_exhausted`; with the abort it returns after
   the first refused candidate (≈ 12 s) and still reports the exact reason.
3. `studies/builders.py::build_proposal`: treat `directional_throat_family` like the rolled family for
   `known_geometry_hashes` (the `rolled_family.is_family_spec(space.gen)` test), so pool candidates are
   deduplicated against already-solved surfaces instead of re-proposing them.

Item 1 alone unblocks the study (item 2 is the cost/timeout guard, item 3 the duplicate guard).

---

## 7. The command block to run at ≥ 100 admissible rows

Once B1 and B2 are fixed (or under the single-config workaround, which still needs B2), from
`C:/Users/hunte/Hrns/hornlab-search`, with the GPU lane free (`tools\night_status.py`) and
`HORNLAB_GPU_LOCK=refuse` set for the launch:

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornlab-search;C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Lib\site-packages;C:\Users\hunte\Hrns\hornlab-search\.venv\Lib\site-packages"
$env:OMP_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"
$studyPython='C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe'

# 1. cohort (one config today; repeat --config once B1 lands)
.venv\Scripts\python.exe -m tools.analysis.study_cohort `
  --config examples/typologies/directional_throat_2026-11-29/dt_A_honly_s1.yaml `
  --dataset dataset --out runs\bo_vs_cma\dtA_honly\cohort --limit 256
#   require: counts.exact_complete >= 100 and selection.metric_selection.status == "ok"

# 2. preflight (must exit 0)
& $studyPython tools\bo_compare\preflight_arms.py --budget-profile comparison-60 --min-rows 100 `
  --arm dtA_honly=dt_A_honly__home700_v11cd:runs\bo_vs_cma\dtA_honly\cohort

# 3. prepare the package (never with the live-night root; one fresh --root per arm)
& $studyPython tools\bo_compare\prepare_study.py `
  --root runs\bo_vs_cma\dtA_honly\arm_s31001 --cohort runs\bo_vs_cma\dtA_honly\cohort `
  --seed 31001 --deadline-hours 6 --label dtA_honly_s31001 `
  --task dt_A_honly__home700_v11cd --policy scalar --min-rows 100
#   expected after B1+B2: "<n> training rows", steps all ok, preflight ok

# 4. dry-run the package before any GPU time (no backend calls)
& $studyPython -m hornlab_search.studies.cli run `
  --root runs\bo_vs_cma\dtA_honly\arm_s31001 --package package.json --dry-run `
  --project-root C:\Users\hunte\Hrns\hornlab-search

# 5. launch: the study runner uses the GPU lane like a night job (needs owner approval; one GPU solve
#    at a time). Every BO finalist still goes through runbook §12 steps 2-4 before it is a CANDIDATE.
```

Do not paste step 5 without the owner's GPU authorisation; steps 1–4 are CPU-only.

## 8. Honesty notes and reproduction

- Every fenced block above is a contiguous substring of a log in `scratch/wp6_bo_readiness_2026-11-29/logs/`,
  verified by a script (`in`-substring per block, 22 of 23 blocks; the one exemption is the §7 future
  command block, which no log can contain). Where two fences sit under one file name, a block was elided
  between them and the caption says so.
- Logs are line-ending-normalised (`CRLFCRLF`/`CRLF` → `LF`); no byte of payload text was altered.
  `Get-Content`/`Tee-Object` UTF-16 traps are avoided because these logs were written UTF-8 by a
  `subprocess` capture, not by PowerShell redirection.
- The `prepare_study` command in §5 was executed twice: once verbatim (stopped after ~28 min inside
  `build_proposal`, study root kept), once with `POOL_SIZE`-equivalent `n=4` patched in-process so the
  pipeline could reach its own refusal. The wrapper is quoted in the report; the patched value is the
  only difference from the documented command line.
- The s1 row count is a moving target: `20261129T062217Z-screen-d5ea9e` was still solving during this
  pass. B1 and B2 are independent of the count — they are structural refusals, not thresholds.
- No file outside this directory and `tests/test_directional_throat_bo_intake.py` was created or edited;
  `hornlab_search/bo/*` and `hornlab_search/studies/*` were read only.
