# 00 - Orchestrator runbook (DI0 to DI3, then DI4 to DI5)

You are the parent integrator and orchestrator. You own shared contracts, `gui/server.py` integration, scientific
acceptance and git. You do not invent science: use `02_SCIENCE_RULEBOOK.md`. You do not improvise architecture:
use `01_ARCHITECTURE_AND_CONTRACTS.md`. When a step's check fails, use the decision tables in section 9. When a
case is not covered, write NOTES (section 10) and stop that line.

## How to use this runbook

- Do the steps **in order**. Each step has **Do**, **Check** (with the expected result) and sometimes **If**.
- Keep a run log at `scratch/di_<YYYY-MM-DD>/RUNLOG.md`. For every step write: time, command, the real terminal
  output (or the first and last 40 lines), PASS/FAIL, and any decision taken. AGENTS rule 6: a checkpoint without
  pasted bytes is not done.
- PowerShell is the shell. Interpreter is always `.venv\Scripts\python.exe`. Set the thread caps once per terminal:

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
```

- Never: restart or kill the GUI on port 8765, touch `runs/.gpu.lock` or `runs/.cpu.lane.lock`, start a GPU job,
  run `taskkill /IM julia.exe`, run a second full test suite while one is running, stage another lane's hunk, push.

## 1. Roles, models and file ownership

| Role | Who | Model guidance | Owns (writes) |
|---|---|---|---|
| Parent | you | strongest available; science acceptance is yours | `design_intelligence/{__init__,contracts,refs,http,service,__main__}.py`; `tests/test_di_contracts.py`, `tests/test_di_service_api.py`, `tests/di_fixtures.py`, `tests/data/di/contract_examples/*.json`; the DI hunk of `gui/server.py`; DI5 edits to `explorer/launchpad.py`; spec status table; evidence README; NOTES entries |
| Agent A | subagent | capable coding model; must follow the rulebook literally | `design_intelligence/{diagnose,mechanisms,evidence,recommend,plan}.py`; `tests/test_di_diagnose.py`, `tests/test_di_evidence.py`, `tests/test_di_recommend_plan.py`; `tests/data/di/diagnosis/**` |
| Agent B | subagent | capable coding model | `design_intelligence/{lineage,descriptors,operators,precedents,census,index_build}.py`; `tests/test_di_lineage.py`, `tests/test_di_operators.py`, `tests/test_di_precedents.py`, `tests/test_di_census.py`; `tests/data/di/lineage/**`; census outputs under the evidence folder `census/` |
| Agent C | subagent | capable coding model with front-end skill | `gui/static/explorer.js` (horn page tabs, Improve, History; styles go into its own injected CSS string, so `app.css` is untouched); `tests/explorer_improve.mjs`, `tests/test_explorer_improve_gui.py`; browser evidence under the evidence folder `browser/` |

Mechanical sub-tasks (fixture JSON, CSS tweaks, test boilerplate) may go to an economical model **inside an
agent's own files**. Science decisions never do. Hard cap: 3 concurrent writers (AGENTS). No worktrees.

## 2. Phase 0 - session start (15 minutes)

1. **Do** read, bounded: `AGENTS.md` (all), `docs/START_HERE.md`, `docs/ACTIVE_STATE.md`, first 80 lines of
   `docs/CONTINUITY.md`, first 80 of `docs/ISSUES.md`, last 60 of `NOTES_FOR_SENIOR.md`, the spec, then this
   package's README, 00, 01, 02. Do not bulk-read `docs/research/**`.
2. **Do** `.venv\Scripts\python.exe tools/agent/repo_health.py` (or read the session hook output).
   **Check** the FAIL lines. Dirty files from other lanes are **not yours**: record them in RUNLOG, do not commit,
   revert or stash them.
3. **Do** create `scratch/di_<YYYY-MM-DD>/RUNLOG.md` with a header: date, HEAD, branch, your role.

## 3. DI0 - reconcile and freeze (read-only except contracts and fixtures)

### Step 0.1 - baseline facts

```powershell
git rev-parse HEAD; git branch --show-current; git status --short
git log --oneline -15
.venv\Scripts\python.exe tools/night_status.py --since-hours 48
Test-Path runs\.locks\test_runner_full.lock
```

**Check**: HEAD is `238f8b9d...` or newer. **If newer**: `git log --oneline 238f8b9d..HEAD -- hornlab_search/explorer hornlab_search/geometry hornlab_search/targets hornlab_search/research hornlab_search/gui/static/explorer.js hornlab_search/gui/server.py`
and read every listed commit message and diff stat. Record anything that touches a reused function in 01 section 8.

### Step 0.2 - live server (read-only)

```powershell
Invoke-RestMethod http://127.0.0.1:8765/api/explorer/meta | ConvertTo-Json -Depth 3
```

**Check**: returns a generation like `2026...Z-xxxxxxxxxx` and `horn_explorer_snapshot_v2`. Record the generation as
`GEN`. **If** the server is down, do not start or restart 8765; use `explorer.query.load_snapshot` from Python for
DI0 and start your own server on a free port in step I1.4.

### Step 0.3 - verify assumptions (V-01 to V-24)

Run each check, record PASS, FAIL or DIFF with output. A FAIL does not stop DI0 unless marked **blocking**; apply
the matching decision in section 9.

| Id | What | Command or method | Expected |
|---|---|---|---|
| V-01 | DI package absent | `Test-Path hornlab_search\design_intelligence` | `False` (**blocking** if True: someone started; find the owner) |
| V-02 | Explorer files clean | `git status --short -- hornlab_search/explorer hornlab_search/gui/static/explorer.js` | empty |
| V-03 | `server.py` foreign hunk | `git diff --stat -- hornlab_search/gui/server.py` | about 42 lines from the HW lane; note them |
| V-04 | `app.css`, `index.html` ownership | `git status --short -- hornlab_search/gui/static/app.css hornlab_search/gui/static/index.html` | clean, else note owner |
| V-05 | curve payload keys | snippet S-1 below | includes `main_lobe_h_deg`, `re_z_throat`, `outside_peak_h_db` for a features-ok row |
| V-06 | historical goal reconstruction | snippet S-2 on the FAV-001 verify run | dict with `coverage` (and `profile` for v9+) |
| V-07 | parent source resolution | snippet S-3 (`launchpad._source`) on 3 pilot keys | config path and `design.json` params |
| V-08 | research packet | `.venv\Scripts\python.exe -m hornlab_search.research literature query "OSSE vertical beamwidth narrow at high frequency" --limit 3` | exit 0, a packet; record `readiness` and index status |
| V-09 | claims load | snippet S-4 | >= 44 claims (KH-001..KH-044) |
| V-10 | canonical record on FAV-001 | snippet S-5, time it | a `SurfaceRecord`; record seconds (expect well under 10 s) |
| V-11 | Jacobian cost | snippet S-6 on FAV-001 | seconds and number of knobs; if > 20 s, DI4 preview is explicit-only (D-11) |
| V-12 | warm-start lineage present | `rg -l --glob run.json '"warm_start"' runs \| Measure-Object -Line` | a count (0 is allowed; then no warm-start edges) |
| V-13 | Explorer sidecars | `Get-ChildItem examples\explorer -Filter *.explorer.json -ErrorAction SilentlyContinue \| Measure-Object` | a count (0 is allowed) |
| V-14 | universal-scoring R2/R3/R4 landed? | `rg -n "curves_sha256\|di_roughness\|load_deficit\|\"mapping\"" hornlab_search/explorer` | record which exist; decides D-03/D-04 |
| V-15 | S7/S8 artifacts | `rg --files scratch docs runs -g "*card*.json" -g "*surrogate_validation*"` (cap output) | list; none is allowed |
| V-16 | directional ledger outputs | `Get-ChildItem docs\evidence\directional_campaign_2026-11-30` | ledger files exist |
| V-17 | Explorer regression baseline | `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider -m "not slow and not gpu and not crosscheck and not native" tests/test_explorer.py` | all pass; record count (68 tests at write time) |
| V-18 | JS tooling | `node --version; node --check hornlab_search/gui/static/explorer.js` | a version; syntax OK |
| V-19 | Playwright for browser check | `& "C:\Users\hunte\AppData\Local\Programs\Python\Python313\python.exe" tools/gui/browser_check.py --help` | help text (record whether `--widths` exists) |
| V-20 | GUI CLI | `.venv\Scripts\python.exe -m hornlab_search.gui --help` | accepts `--port` and `--no-browser` (as `.claude/launch.json` uses) |
| V-21 | source radius field | `rg -n "throat_d\|exit_d\|source.*diam\|radius" hornlab_search/config.py hornlab_search/mesh/build.py \| Select-Object -First 20` | the field that records the source or throat radius; else D-08 |
| V-22 | pre-v9 coverage tolerance | open a v4 run's `config.yaml` objective block (snippet S-2 on a v4 run) | whether a numeric coverage tolerance exists |
| V-23 | balloon lobe arrays in snapshot | in S-1 output, look for `lobe_out` or `islands` | absent today: R-LOBE balloon part is `skipped` |
| V-24 | tests import path | `Select-String -Path pyproject.toml -Pattern "pythonpath\|rootdir\|testpaths"` | decides how `tests/di_fixtures.py` reuses `tests/test_explorer.py` builders |

Snippets (run from the repo root; they only read):

```powershell
# S-1 curve keys for one row (replace KEY)
.venv\Scripts\python.exe -c "from pathlib import Path; from hornlab_search.explorer import query as Q; s=Q.load_snapshot(Path('.')); i=s.by_key['KEY']; c=s.curve(i); print(sorted(k for k,v in c.items() if v is not None)); print(s.obs[i].get('features'))"
# S-2 historical goal for a run directory (replace RUN)
.venv\Scripts\python.exe -c "from pathlib import Path; from hornlab_search.gui import data as D; import json; v=D._cfg_scoring_view(Path('RUN')); print(json.dumps({k:(type(x).__name__) for k,x in (v or {}).items()}))"
# S-3 parent source
.venv\Scripts\python.exe -c "from pathlib import Path; from hornlab_search.explorer import query as Q, launchpad as L; s=Q.load_snapshot(Path('.')); o,cfg,dd,d=L._source(Path('.'),s,'KEY'); print(cfg, sorted(d['params'])[:12])"
# S-4 claims
.venv\Scripts\python.exe -c "from pathlib import Path; from hornlab_search.research import literature as R; c,p=R.load_claims(Path('.')); print(len(c), len(p))"
```

S-5 and S-6 (record and Jacobian) need the design and config objects: load the config path from S-3 with
`hornlab_search.config.load_config`, build `hornlab_search.design.space.DesignSpace.from_config(cfg)`, take the seed
design, then `geometry.record.record_for_design(design, cfg)` and `geometry.sensitivity.jacobian(space, cfg,
sensitivity.seed_unit(space))`. Write the 15-line script into `scratch/di_<date>/v10_v11.py`, run it with
`Measure-Command`, paste output. If the exact constructor names differ, read `design/space.py` and adapt; record the
real call sequence in RUNLOG because Agent B will reuse it.

### Step 0.4 - concurrent lanes

**Do** read the last 60 lines of NOTES and the newest CONTINUITY entries again and list active lanes:
universal scoring (`docs/handoffs/universal_scoring_2026-12-02/06_ORCHESTRATOR_ADJUDICATION.md` R1-R7), acoustic
integrity, HW/systems GUI (owns the `server.py` and `app.js` hunks), test infrastructure (owns
`tools/agent/test_runner.py`, CI files, conftest), HF16K (owns KH-017..031 claims, `sources.yaml`, `vocabulary.yaml`).
**Check**: none of them owns a file in the DI ownership table. **If** one does, change DI ownership, not theirs, and
record it.

Write one coordination note to NOTES (append-only) that says: DI lane started, files it will create, the one
`server.py` hunk it will add, and that it consumes (never edits) universal-scoring outputs.

### Step 0.5 - apply decisions

Apply these defaults unless a V-check result says otherwise. Record each as `D-xx: applied` or `D-xx: changed
because V-yy`.

| Id | Decision | Default |
|---|---|---|
| D-01 | package path | `hornlab_search/design_intelligence/` |
| D-02 | target-mapping owner | universal-scoring lane R4; DI GoalRef `explicit` mapping stays `pending_universal_scoring_R4`; new-target launch refused |
| D-03 | DI roughness and loading deficit source | if V-14 shows R3 exposure: call it; else `diagnose.py` calls the existing formula functions (`objective/scalar_v9` roughness helper if it is a pure function, `metrics.loading.integrated_deficit`) with an equality test; never a new formula |
| D-04 | fold correctness | if R2 is absent: folded mirrors resolve to the representative with `FOLDED_MIRROR`; `response_sha256` stays null |
| D-05 | coverage gap policy | `max_gap_oct = 0.5`, recorded per result, user-changeable in the explicit goal form |
| D-06 | width basis | `main_lobe` when features are ok, else legacy with caveat |
| D-07 | plan persistence | none in DI3 (download JSON only); DI5 uses Launchpad sidecars |
| D-08 | source radius | if V-21 finds no recorded field: `SOURCE_RADIUS_UNKNOWN` caveat above 10 kHz; never guess a radius |
| D-09 | GUI file | extend `explorer.js`; split into `explorer_di.js` only if `explorer.js` would pass ~1,600 lines (parent adds the `index.html` line) |
| D-10 | evidence folder | `docs/evidence/design_intelligence_<YYYY-MM-DD>/` with `api/`, `browser/`, `census/`, `perf/`, `README.md` |
| D-11 | DI4 preview cost | if V-11 > 20 s: preview only on explicit click with progress text; never on page load |
| D-12 | test server port | first free port from 8799, 8800, 8801; never 8765 or 8766 if in use |
| D-13 | companion index scope | families supported by the operator catalog plus pilot horns and their candidate precedents; `--all` only with owner approval of CPU time |

Owner-only decisions (do not take them; none blocks DI0-DI3): GPU pilot (DI7); registering any new operator or
generator law; any LLM provider or external data sharing; nominating a 2 m canonical brief (scoring lane);
changing the dose default or ML thresholds; commit and push timing.

### Step 0.6 - freeze contracts (parent writes code)

1. **Do** create `hornlab_search/design_intelligence/__init__.py` (docstring: purpose, read-only guarantees, link to
   this package) and `contracts.py` with: the vocabularies of 01 section 3, `canon`, `digest`, `short`, `DIError`,
   and builder functions that validate and return each DTO of 01 section 4 (`make_observation_ref(...)`,
   `make_finding(...)`, ...). Builders reject unknown keys, NaN and inf, and values outside the vocabularies.
2. **Do** write one example JSON per schema to `tests/data/di/contract_examples/<schema>.json` (copy the shapes in
   01 section 4, with values that pass the builders).
3. **Do** write `tests/test_di_contracts.py`: every example round-trips through its builder byte-identically; a NaN
   is refused; an unknown status is refused; digest ignores `created_utc` and `id`; canon is stable across dict
   insertion orders; `test_di_imports_no_solver` (import `design_intelligence.http` in a subprocess and assert no
   module whose name starts with `hornlab_beat_bem`, `hornlab_bempp_bem`, `hornlab_mesher`, `gmsh`, `julia` is in
   `sys.modules`).
4. **Do** create stub modules for A and B with only signatures and docstrings that raise
   `NotImplementedError("owned by Agent X")`. This fixes the interfaces:

```python
# diagnose.py   def diagnose(snap, root, obs_ref: dict, goal: dict, *, options: dict | None = None) -> dict
# recommend.py  def investigations(snap, root, diagnosis: dict, *, operators_fn, precedents_fn) -> dict
# evidence.py   def evidence_for(finding: dict, mechanism_id: str, *, root, family: str, precedents: list) -> list[dict]
# plan.py       def build_plan(snap, root, diagnosis: dict, investigation: dict, *, doses=None, include_remesh_arm=None) -> dict
# operators.py  def operators_for(snap, root, obs_ref: dict, roles: list[str]) -> list[dict]
#               def authority(snap, root, obs_ref: dict, operator_id: str) -> dict
# precedents.py def precedents_for(snap, root, obs_ref: dict, *, finding: dict, operator_id: str | None, index) -> dict
#               def summary_for(snap, root, obs_ref: dict, *, finding: dict, operator_id: str, index) -> dict
# lineage.py    def history(snap, root, obs_ref: dict, index) -> dict
# index_build.py def build(root, generation: str, *, families=None, replace=False, workers=4) -> dict
#               def load(root, generation: str) -> "Index | None"
# census.py     def census(snap, root, index) -> dict
```

**Check**:

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_di_contracts.py
```

All pass. Paste output.

### Step 0.7 - choose the pilot set

**Do** write `scratch/di_<date>/select_pilots.py` that loads the pinned snapshot read-only and, for each category in
02 section 8, finds candidates by exact filters (family code, tier, method prefix, `dup_of`, features status,
`exclusion`, design hash). Use family codes exactly as `/api/explorer/meta` lists them. Output
`docs/evidence/design_intelligence_<date>/pilot_set.json` as a list of `{category, key, design_hash, tier, family,
query_used, why}` with 12-20 entries and explicit `not_found` entries.
**Check**: each key resolves with `s.by_key[key]`; at least categories 1, 2, 4, 6, 7, 11 found. **If** fewer than 12
found: record which and continue (the milestone needs at least 12 opened in the browser, see 07).

### Step 0.8 - blind retrieval cases (before Agent A writes retrieval)

**Do** for 20 findings you expect on pilot horns (use rulebook symptoms), write `scratch/di_retrieval_blind_<date>/cases.yaml`
with `query_text`, `family`, `required_ids` (claims you judge necessary after reading them), `forbidden_ids`
(plausible but out-of-scope claims). Do not give this file to Agent A. It is used once after DI1 (rulebook section 3).

### Step 0.9 - test manifest and agent launch

1. **Do** write the pinned test manifest into RUNLOG:

```text
parent: tests/test_di_contracts.py tests/test_di_service_api.py
A:      tests/test_di_diagnose.py tests/test_di_evidence.py tests/test_di_recommend_plan.py
B:      tests/test_di_lineage.py tests/test_di_operators.py tests/test_di_precedents.py tests/test_di_census.py
C:      tests/test_explorer_improve_gui.py + node --check + browser_check
regression (unchanged files): tests/test_explorer.py tests/test_metrics_acoustic_v2.py tests/test_geometry_*.py tests/test_research_*.py
```

(List the real file names of the regression modules with `Get-ChildItem tests -Filter "test_geometry*"` etc.)

2. **Do** launch Agent A with `03_AGENT_A_BRIEF.md`'s prompt block, Agent B with `04`'s, Agent C with `05`'s, in the
   same message (they own disjoint files). Give each the path of this package and the RUNLOG decisions D-01..D-13.

### Gate G0 (all must be true before agents start)

- [ ] V-01..V-24 recorded; no blocking FAIL.
- [ ] D-01..D-13 recorded.
- [ ] `tests/test_di_contracts.py` passes; stubs exist; examples exist.
- [ ] `pilot_set.json` has >= 12 entries or documented gaps.
- [ ] blind retrieval cases written and withheld.
- [ ] NOTES coordination note appended.

## 4. DI1, DI2, DI3a - agents work in parallel

While they work, you write `refs.py` (ObservationRef and GoalRef, 01 section 4.1-4.2), `service.py`, `http.py`,
`__main__.py`, `tests/di_fixtures.py` and `tests/test_di_service_api.py` against the stubs.

`refs.goal_ref` implementation order (from 01 section 4.2): historical via `launchpad._source` +
`gui.data._scoring_inputs`-equivalent sourcing + `targets.scoring_view.build_scoring_view`; selection via
`explorer.query.normalize`; explicit via the same normalizer plus the DI-only fields `di_slope`, `di_slope_tol`
validated in `http.py`. Do **not** import private GUI helpers at module import time; import inside the function, or
copy the three-line sourcing rule with a comment pointing at `gui/data.py::_scoring_inputs`.

Checkpoints: ask each agent to stop and report after its brief's step 3 (interfaces working on fixtures) and at the
end. At each checkpoint run the review checklist:

- [ ] Only owned files changed: `git status --short` and `git diff --stat` show nothing else from that agent.
- [ ] No import from `tools/`; no solver, mesher or gmsh import on the HTTP path (`test_di_imports_no_solver` passes).
- [ ] Every new function returns typed statuses instead of raising on missing data.
- [ ] No NaN or inf reaches JSON (builders enforce it).
- [ ] Tests use real assertions, no `skip`, `xfail`, widened tolerance or `try/except: pass`.
- [ ] Real terminal output pasted for the agent's tests.
- [ ] Rulebook spot-checks: Agent A - single-bin fail is `incomplete`; censored inside corridor is indeterminate;
      non-CD plane is `not_applicable`; no "healthy" string anywhere (`rg -n -i "healthy|good coverage|passes the target" hornlab_search/design_intelligence`).
      Agent B - mirrors and fidelity pairs never graded as P1-P4; P2 dominance rule exact; negative pairs kept.
      Agent C - Overview tab unchanged; no button without a capability flag; UI params stripped from server queries.

## 5. Integration I1 - wire the service (after A and B pass their own gates)

1. **Do** replace stubs (agents did) and run all DI tests:

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_di_contracts.py tests/test_di_service_api.py tests/test_di_diagnose.py tests/test_di_evidence.py tests/test_di_recommend_plan.py tests/test_di_lineage.py tests/test_di_operators.py tests/test_di_precedents.py tests/test_di_census.py
```

2. **Do** add the `server.py` hunk of 01 section 5. Nothing else in that file.
3. **Do** build the companion index for the pinned generation (CPU; check `tools/night_status.py` first and the
   test-runner lock; do not run during a night or a full suite):

```powershell
Measure-Command { .venv\Scripts\python.exe -m hornlab_search.design_intelligence build-index --gen GEN --workers 4 | Tee-Object -FilePath docs\evidence\design_intelligence_<date>\perf\build_index.log }
```

   **Check**: `runs/explorer/di/GEN/MANIFEST.json` exists; counts are non-zero for lineage edges; refusals listed.
4. **Do** start a private GUI server (never touch 8765), in the background:

```powershell
.venv\Scripts\python.exe -m hornlab_search.gui --port 8799 --no-browser
```

   **Check**: `Invoke-RestMethod "http://127.0.0.1:8799/api/explorer/di/capabilities?gen=GEN"` returns
   `di-capabilities-v1`.
5. **Do** for every pilot key save `improve`, `history` and the first investigation's `precedents` responses to
   `docs/evidence/design_intelligence_<date>/api/<category>__<design_hash>__{improve,history,precedents}.json` with a
   small script that also records HTTP status and elapsed ms.
6. **Do** scientific acceptance review on at least 6 of these (section 6 checklist). Any rule violation goes back
   to the owning agent with the exact JSON pointer.

### Gate G1 (DI1) and G2 (DI2)

- [ ] DI tests pass; regression selection passes with the same count as V-17.
- [ ] Every pilot returns 200 with a typed status; no 500.
- [ ] At least one pilot shows `findings_present` with supported numbers; at least one shows `insufficient_evidence`
      or `unsupported` with exact reasons; the non-CD pilot never gets a CD finding.
- [ ] Retrieval blind run executed once; result recorded honestly with recall@5 and leaks.
- [ ] Census JSON written with every funnel level and exclusion reasons (B).
- [ ] At least one pilot shows a negative or inconclusive precedent alongside a positive one, or the census explains
      why none exists.

## 6. Scientific acceptance checklist (apply to each reviewed pilot JSON)

1. Does every `observed` finding have >= 2 supporting bins, the support numbers and the width basis?
2. Is anything called a violation where the goal had no tolerance or the plane had no target? (must not be)
3. Are hypotheses labelled as hypotheses, with evidence items carrying review status, version and locator?
4. Is any evidence item `applies` while its scope names another family? (must not be)
5. Are HF findings on screen horns accompanied by `MECH_NUMERICAL_DISCRETIZATION` and a `verify_first` item?
6. Are mirrors, fidelity pairs and search descendants kept out of P1-P4?
7. Does each investigation show its rank key, authority and route, and is any inactive knob omitted with a reason?
8. Does the plan list controls, held-constant items, adverse metrics, unknowns and `approval.granted = false`?
9. Do any numbers differ from the stored arrays for the same bins? (must not)
10. Would the termination-overlay lesson be violated (a record-space edit offered as solvable)? (must not)

## 7. DI3b - wire the GUI to the real API and validate in a browser

1. **Do** tell Agent C the server port and GEN; C switches from contract examples to the live API.
2. **Do** after C reports, run:

```powershell
node --check hornlab_search/gui/static/explorer.js
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_explorer_improve_gui.py tests/test_explorer.py
& "C:\Users\hunte\AppData\Local\Programs\Python\Python313\python.exe" tools/gui/browser_check.py --base http://127.0.0.1:8799 --out docs/evidence/design_intelligence_<date>/browser --routes "<three pilot horn routes with tab=improve and tab=history>"
```

   If `browser_check.py` has no width option for 390 and 1440, run it at its defaults and add a manual pass in the
   in-app browser at 390x844 and 1440x900 with screenshots and console logs (05 section 9).
3. **Do** run the milestone demo script in `07_ACCEPTANCE_AND_DELIVERABLES.md` section 1 end to end in the browser on
   one real horn, capturing a screenshot per step.
4. **Do** measure performance (01 section 2 budgets) with `scratch/di_<date>/perf.py`: 3 cold and 20 warm calls per
   route on 3 pilots, plus the existing `/api/explorer/query` with an identical workload before and after the DI hunk
   (compare p95). Save to `perf/`.

### Gate G3 (first milestone)

All items of `07` section 1 and section 2 true. If any is false, record it as an open item; the milestone is not
claimed.

## 8. Close-out for DI0-DI3

1. **Do** write the evidence README (`07` section 3 template) with real outputs and screenshots.
2. **Do** update the spec's section 12 status table (one row per DI package: state, evidence path, date).
3. **Do** prepare, but do not apply to shared files owned by others, these lines for the integrator commit:
   - `docs/INDEX.md`: one line for this package and one for the evidence folder.
   - `docs/CODE_MAP.md`: one entry for `hornlab_search/design_intelligence/` listing its modules (01 section 1).
   - `docs/CONTINUITY.md` newest entry and `docs/ISSUES.md` lines for open items (push rule).
4. **Commit only with explicit owner authorisation**, staging only DI files and the DI `server.py` hunk
   (`git add -p hornlab_search/gui/server.py`). Do not push while the baseline suite is red (spec section 8).
5. Then continue with `06_DI4_DI5_AND_LATER.md`.

## 9. Decision tables for common blockers

| Situation | Do | Do not |
|---|---|---|
| `scoring_view` returns None for a run | goal `unresolved`; offer selection or explicit goal in the GUI | parse the brief with new code |
| Pre-v9 brief without coverage tolerance | coverage findings `incomplete`, reason `no_coverage_tolerance_in_goal` | invent a tolerance |
| Research index missing or stale | evidence from exact claim ids and family cards only; `research_index: missing` in capabilities | rebuild the research index without asking |
| `record_for_design` raises `RecordRefusal` | operator authority `refused` with the code; no geometry preview | fall back to a generic shell |
| Parent seed gate fails (Launchpad refusal) | route `not_supported` with the Launchpad's plain reason; plan stays plan-only | weaken `seed_is_this_horn` |
| Jacobian too slow (> 20 s) | compute authority in the index build for pilot and precedent families; GET reads the cache; else `not_computed` | compute on page load |
| Universal-scoring lane changes `query.py` mid-work | re-run V-14 and the regression selection; adapt DI to their new outputs | edit their code |
| `server.py` conflict with another lane | add only the DI branch; record the hunk in NOTES | reformat or move their code |
| An agent wants a new config key or knob name | refuse; contract gap goes to NOTES (AGENTS rule 3) | allow it |
| A family law or claim seems wrong | NOTES entry with evidence; keep the rule as written | edit the claim or card |
| Same error twice | stop that line, NOTES (section 10), report | a third attempt with a new design |
| Test fails in a file DI did not touch | record it with output; check if it fails on HEAD without DI changes | fix another lane's test or skip it |

## 10. NOTES template (append-only to `NOTES_FOR_SENIOR.md`)

```text
## <YYYY-MM-DD HH:MM> - Design Intelligence <DIx>: <one-line problem>
Context: <step id, file, function>
Evidence: <command> -> <real output, trimmed>
Rule involved: <spec section / rulebook section / AGENTS rule>
What I did: <stopped / applied D-xx / proposed change below>
Proposed change (for the owning lane): <exact diff or text>
Owner decision needed: <yes/no; the question in one sentence>
```

## 11. Status report to the owner (use after each gate)

```text
DI status <date> (HEAD <sha>, generation <GEN>)
Gate: G<n> PASSED | NOT PASSED
Done: <bullets with evidence paths>
Measured: tests <n passed / n failed>, perf p95 <route: ms>, pilots <n opened>, census L6 <n>
Open: <bullets, each with owner and next step>
Decisions needed from you: <numbered, one sentence each, or "none">
Nothing was solved on the GPU, launched, pushed or rewritten.
```
