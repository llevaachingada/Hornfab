# §4b BO follow-up adapter - Lane B review (PASS for the signalled file)

Lane B, 2026-12-12. Reviewed file: `tools/analysis/rev6_bo_follow.py`,
sha256 `c9561330da59775f`, 82,844 bytes, mtime 2026-12-12T04:54Z; tests
`tests/test_rev6_bo_follow.py` sha `feb2928c5759061b`, 12 passed in 17.7 s in the Bayesian
interpreter. This is the file S signalled as `BO_TOOL: READY v1`.

## What §4b asks, and what I checked

| §4b requirement | check | result |
|---|---|---|
| Reuses `bo/cohort.py` admission, repository TuRBO, solve journal | code imports `admit_observations`, `CohortAdmission`, `bo.turbo.propose_turbo`; reads the journal tolerantly; `--run` repeat pools earlier solves inside the bounds | PASS (read + dry run) |
| Drops the in-window, 0.5 deg and 100-row gates | code/docstring: the three gates are removed; the trigger is the row count | PASS (read) |
| Trigger `max(20, 3 x controls)` as `min_rows`; refuse below with a clear reason | `--min-rows 100` on the 40-row `biradial_home_fit` | exit 2: "40 unique valid solves < 100 (trigger = max(20, 3 x 7) = 21; --min-rows 100) ... short by 60" |
| Runs in the Bayesian interpreter | `../oc-wt/bo-study/bayes-venv/Scripts/python.exe` (Torch/BoTorch/GPyTorch) | PASS |
| Stored design -> search vector -> design for fav008_roll_v2, osse_rollback, biradial, v2p, native v2 | `--roundtrip-check` | 3 designs each, max unit error **0**, "left on CMA: none" |
| Fitting time per proposal and GPU-idle cost | `--dry-run --time-fit` on `biradial_home_fit` (40 rows) | cohort 0.2 s, fit **1.468 s**, propose **0.259 s**, **5.0 %** GPU idle for 60 solves at batch 1 (ceiling 20 %); recommends batch 1; 256-row cap |
| No solving, no GPU lock, no mesh | code path + dry run writes nothing ("no journal and no state written") | PASS |
| Strict identity: one score, grid, mesh, solve, source; no pooling across them | code compares the run's own identity and refuses mismatches; tests cover score/grid mismatch and changed bounds; the dry run admitted 40/40 with 0 refusals | PASS (read + run + tests) |
| Refuses non-screen, missing brief, native `search.links`, unrepresentable rows | typed refusals in code; the dry run on the biradial screen run admitted cleanly; tests pin the trigger refusal | PASS |
| Resume after a stop | `--resume state.json` path; tests `test_resume_issues_no_duplicate_proposal` and `test_resume_refuses_a_changed_identity` pass | PASS at unit level; the real resume is A's 3-solve smoke |
| No duplicate proposal from a resumed state | test `test_resume_issues_no_duplicate_proposal` | PASS |
| Source identity | dry run prints `source beat_cuda|unresolved`; the brief hash is part of the identity, so a source difference across briefs is still separated; the field is cosmetic for single-brief cohorts | PASS with note |

## Verdict

**PASS for the signalled file.** The CPU behaviours §4b names are verified: round-trip on all five
types with zero error, trigger refusal with a clear one-line reason, fit/propose time measured
(1.47 s / 0.26 s, 5 % idle at batch 1), no solve/mesh/GPU, strict identity and a unit-tested resume.

Condition on the first arm: A's 3-solve smoke must pass and one real resume must be observed
(`state.json` -> no duplicate proposal, no re-solve of finished rows). The first arms A named
(`biradial_home_fit`, `freeform_osse_home_fit`, both EPW 8, distinct types) are the right ones; the
EPW 6 `biradial_fit` must never be pooled with them.

Reproduce:

```
../oc-wt/bo-study/bayes-venv/Scripts/python.exe tools/analysis/rev6_bo_follow.py --roundtrip-check
../oc-wt/bo-study/bayes-venv/Scripts/python.exe tools/analysis/rev6_bo_follow.py \
  --run runs/20261211T162622Z-screen-d7304f --budget 60 --dry-run --time-fit
../oc-wt/bo-study/bayes-venv/Scripts/python.exe tools/analysis/rev6_bo_follow.py \
  --run runs/20261211T162622Z-screen-d7304f --min-rows 100 --budget 60 --dry-run
../oc-wt/bo-study/bayes-venv/Scripts/python.exe -m pytest tests/test_rev6_bo_follow.py -q
```
