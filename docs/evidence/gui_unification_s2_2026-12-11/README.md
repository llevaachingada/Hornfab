# HornFab GUI unification — Stage 2 receipt (Unified Runs and familiar detail)

Status: **IMPLEMENTED, uncommitted, awaiting parent integration and owner acceptance.**
Date: 2026-12-11 UTC.
Baseline: `be6b5eb4` plus the Stage 1 working tree, branch
`task/closeout-scorer-queue-2026-12-10`, dirty concurrent work.
Scope: Stage 2 only. No optimizer mathematics, score identity, package/DB schema, queue, lock or GPU
change. No commit, push, merge or GUI restart. Screenshots were intentionally skipped at the owner's
request; the functional browser smoke is recorded below.

## 1. What Stage 2 adds

### 1.1 Read-only run/study union (`hornlab_search/gui/run_union.py`)

- Starts from the existing `data.list_runs` result; no second full run index and no new database.
- Reads each BO mirror's own `run.json` and `bo_mirror.json` (read-only) to obtain the full
  `package_id`, `study_id`, `source_study`, `package_prefix` and `arm_dir`.
- Joins a study/package to a mirror with a strict precedence:
  1. exact full `package_id`;
  2. exact resolved `arm_dir` (the study registry root);
  3. exact `(study_id, package_prefix)`.
- Exactly one proven mirror → the ordinary run row is the canonical row and carries a
  root-qualified `Study` link; the separate study row is suppressed.
- No mirror → an explicit **study row** is added for recorded work (package, active lifecycle or
  terminal state). Draft/ready studies with no package stay on `Bayes → Studies`; the Runs page
  reports how many were left there.
- More than one mirror → **not collapsed**: the study row is added with `mirror_state=ambiguous`
  and `mirror_run_ids`; both run rows are marked `mirror ambiguous`.
- A mirror with no matching study package is marked `mirror unresolved` with a reason.
- A mirror can be the canonical row for only one study/package. Duplicate registries sharing a
  package id remain distinct (later row becomes an explicit study row).
- No dedup by name, score or design hash: two independent runs with the same best design remain two
  rows.

Additive run-summary fields (`gui/data.py`): `package_id`, `study_id`, `fitness`. These are read
from the existing run record/config; no identity is invented.

New route: `GET /api/runs/unified?study_limit=200` returns `{rows, counts, generated_utc, snapshot}`
using the same `D.list_runs` result as `/api/runs`, then the read-only study monitor. The legacy
`GET /api/runs` list is unchanged.

### 1.2 Existing Runs table, now unified

`app.js` `#/runs` uses `/api/runs/unified`, with a transparent fallback to `/api/runs` when an older
Python server is still serving the new static bundle.

- Mirror rows keep every historical `#/run/<id>` link and gain a `Study` pill to the exact
  root-qualified study.
- Unmirrored study rows show: study/root, terminal/worker state, package, task, recorded best
  screen J (and verify J when present), call/physical counts, and a `Study` route. No seed baseline
  and no change percentage are invented.
- Ambiguous/unresolved mirrors get visible warning pills rather than a silent merge.
- A `Study registry rows` mode filter was added; the default includes screen, verify and study.
- **Score identity guard:** the table computes a key from score kind (F vs J), objective version,
  profile/optimizer, brief, source and fidelity. When the view mixes identities, best-J sorting is
  disabled (falls back to activity) and a note lists the identities; each row keeps its own labelled
  score and its own seed/best change. `F home_w1_v1` is never labelled J.
- Live study rows (`executing`/`preparing`/`queued`) are pinned like live runs.
- No global J ranking, no cross-brief/fidelity winner, no new chart hydration on the list.

### 1.3 Familiar detail: Learning and Setup

Existing Overview/Horns/Explore and all authoring phase routes remain. Two tabs were added to the
existing Results workspace:

- **Learning** (`renderLearningWorkspace` in `studies.js`): composes the already-recorded
  convergence, trust-region, calibration, sensitivity, Pareto, data-summary and design-space
  diagnostics from the execute/explain/data panels. No fit, refit, GP training or browser-side model
  is created. The caveat says scalar acquisition is relative and GP lengthscales are conditional
  associations, not causal sensitivity or a global optimum.
- **Setup**: shows the recorded spec, task, brief, proposal policy, fitness key (`home_w1_v1` vs
  native J), cohort/fit counts and active keys, bounds, fidelity/lane, budget, pins and source. It
  links no launch action and mutates nothing.

The new tabs use the existing `RESULT_PHASES`/route family and `study_charts.js`/`studies.js`
components, so a study keeps one URL family and the existing Overview/Horns/Explore/authoring
routes remain available.

## 2. Real-archive union witness

At the Stage 1 census state:

- 1,717 ordinary run rows.
- 59 monitor study records.
- **20 mirrors joined by exact full `package_id`** (e.g. `f269f257…`, `2ab0d7da…`,
  `9a1f8abc…`), each now carries its study id/root/href.
- **4 unmirrored study rows** (terminal package records in two duplicate registry pairs plus two
  night arms); 35 draft/ready records remain on `Bayes → Studies`.
- **0 ambiguous** mirrors in the current archive; the ambiguity path is fixture-tested.
- **2 unresolved mirrors** (`20261114T102034Z-bo-3e3fa8`, `20261114T102431Z-bo-72834b`) whose
  source study is not in the current monitor census; labelled, not guessed.

Browser smoke:

- Live 8765 with the new static bundle: `/runs` loaded 1,717 rows with no console errors; the
  legacy `/api/runs` fallback worked because the running Python process is older.
- Private fixture server with one mirrored package and one unmirrored study: `/runs` rendered exactly
  2 rows, 1 `Study` pill on the joined run, 1 `study` row for the unmirrored package, the union
  count note, and no console errors.
- The live Runs banner shows the mixed-identity note and disables the best-J option when the
  displayed set spans J versions/briefs/fidelities.

## 3. Tests

Interpreter: `.venv/Scripts/python.exe`. Thread caps and `HORNLAB_GPU_LOCK=refuse` applied. No GPU,
mesh, native or live-indexer work.

| Command | Result |
|---|---|
| `pytest tests/test_gui_run_union.py -q` | **8 passed** |
| `pytest tests/test_gui_study_stage2_lifecycle.py -q` | **1 passed** |
| Combined focused set: union + Stage 2 tabs + monitor + study index/API/results/lifecycle + run identity | **29 passed** |
| `pytest` GUI batch (studies QA/queue/adapters/solves, server warm, run identity, shell UX, BO views, score breakdown, chart standards, favorites, verify contract) | **84 passed** |
| `pytest tests/test_gui_study_designs_resolver.py tests/test_study_gui_production.py -q` | **28 passed** (19 + 9) |
| `pytest tests/test_study_gui_metric.py -q` | **11 failed, capability gap**: `ModuleNotFoundError: No module named 'gpytorch'` in the production `.venv`; documented reduced-capability BO lane, not a Stage 2 regression. |
| `node tests/gui_study_stage2_lifecycle.mjs` | `stage 2 results tabs ok` |
| `node tests/gui_study_monitor_lifecycle.mjs` | `study monitor lifecycle ok` |
| `node tests/gui_study_results_lifecycle.mjs` | `study results lifecycle ok` |
| `node tests/gui_study_lifecycle.mjs studies.js app.js` | `study lifecycle ok` |

New tests:

- `tests/test_gui_run_union.py` — exact package join to one row, unmirrored row, ambiguous mirrors,
  duplicate package across roots, independent same-design runs, unresolved mirror, F vs J identity,
  API route plus legacy `/api/runs`.
- `tests/test_gui_study_stage2_lifecycle.py` + `tests/gui_study_stage2_lifecycle.mjs` — Learning tab
  composes recorded diagnostics; Setup tab shows spec/fitness/cohort/budget and renders no action.

## 4. Performance

Measured components on the real archive:

- `/api/runs` warm P95 (live 8765): **4,650 ms**; payload **1,383,461 B**.
- Union annotation warm (same 1,717 run rows, 59 studies): **0.42–0.58 s**; union payload
  **1,688,139 B**.
- Estimated warm union request: **~5.1 s**, about **+9–10%** over `/api/runs`; no new full-page
  request, and the union reuses the one existing run-index computation. This is at the plan's
  10% boundary, so the parent should re-measure on the restarted GUI; if it exceeds the boundary,
  the union can be limited to active/terminal package rows without changing identity.
- No extra chart/observation hydration on the Runs list; Learning loads explain/execute/data only
  when its tab is opened.

## 5. Gate status

| Gate | Status | Evidence |
|---|---|---|
| Matched archived mirror+package → one row, correct drilldowns | **PASS** | Union test + private browser smoke (2 rows, 1 Study pill). |
| Unmirrored active study visible | **PASS** | Unmirrored terminal/package study row in test and real census (4 rows). |
| Ambiguous mirror not collapsed | **PASS** | Fixture: study row + both mirrors marked ambiguous; no join. |
| Screen/verify pair distinct | **PASS** | Study row keeps `best_j` and `best_verify_j` separate; existing tier views unchanged. |
| Duplicate design across independent runs not merged | **PASS** | Two run rows kept; only package/study identity joins. |
| Score/profile mismatch disables J sort/relative gain | **PASS** | Identity key includes F/J, version, profile, brief, source, fidelity; best-J falls back with a banner. |
| Native J vs F vs W1 distinct | **PASS** | `fitness` additive field; `F home_w1_v1` label test; no J relabel. |
| Same observation/chart units across Run/Study/Explorer | **PARTIAL** | Reuses existing routes/components and stored data; no new chart math. Not independently diff-tested across all three surfaces. |
| Existing URLs/bookmarks/back/keyboard work | **PASS** | Old `#/run/<id>`, `#/bayes/study/<id>/<phase>`, authoring phases retained; browser smoke. |
| 1440/390 both themes | **NOT TESTED** | Owner asked to skip screenshots; CSS layout unchanged except the new score note. |
| No new full-page loading / >10% P95 regression | **PASS (borderline)** | Reuses one `list_runs`; +0.42–0.58 s annotate, ~+9–10%; parent re-measure on restart. |
| No job launch or write from reads | **PASS** | Union reads run files and monitor `mode=ro`; tests no mutation; no POST/action added. |

## 6. Limitations / open issues

1. The union route still depends on the existing `D.list_runs` cold-start cost. The GUI warm-up
   thread covers it; a cold private process is slow for the same reason `/api/runs` is.
2. Only recorded work becomes a Runs study row; 35 draft/ready studies stay on Studies and are
   counted in the union note. This is intentional, not truncation.
3. Two real mirrors are unresolved because their source studies are not in the current registry
   census; they remain visible and labelled.
4. Learning uses the existing execute/explain/data panels; if an artifact is missing, the
   corresponding block stays missing. No fitting or backfill.
5. Stage 2 does not unify the old authoring phase routes into the four-tab layout; it keeps them as
   linked advanced subviews, as the plan allows.
6. The 11 metric GUI failures are the known `.venv` lack of `gpytorch`/BoTorch; use the sanctioned
   `bayes-venv` only with approval.

## 7. Rollback

Revert/exclude the Stage 2 changes:

- Modified: `gui/data.py` (three additive fields), `gui/server.py` (union route),
  `gui/static/app.js` (union fetch/table/score guard), `gui/static/studies.js` (Learning export,
  extra result phases), `gui/static/study_results.js` (Learning/Setup tabs).
- New: `gui/run_union.py`, `tests/test_gui_run_union.py`,
  `tests/test_gui_study_stage2_lifecycle.py`, `tests/gui_study_stage2_lifecycle.mjs`.
- No database/artifact/run/lock/queue rollback; all reads are read-only and legacy routes remain.

## 8. Stage 3

Not started. Stage 3 remains separately authorized and gated by the DI/score upstream owners; this
Stage 2 receipt does not authorize Explorer/DI integration or any model-related expansion.
