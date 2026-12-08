# HornFab GUI and Design Intelligence release plan
December 5, 2026 · local integration candidate on `hornfab-all-2026-11-18`

The user should be able to find a solved horn, understand its target and measured problem, inspect related evidence, compare curves and take the next supported action without losing the horn or goal. The current endpoint of that journey is a downloadable, unapproved experiment plan. Geometry preview and saving a runnable setup are later release gates. The full HornFab application needs its own cross-route acceptance record.

## Candidate and handoff

Read the [workflow checkpoint](../../evidence/design_intelligence_2026-12-02/g3_workflow/README.md) first. It identifies the actual source, test selection, authority index, latest timings, browser results and remaining decisions. The [capability matrix](../../evidence/design_intelligence_2026-12-02/README.md#capability-and-limitation-matrix), [acceptance contract](07_ACCEPTANCE_AND_DELIVERABLES.md), [science rules](02_SCIENCE_RULEBOOK.md), [DI4/DI5 design](06_DI4_DI5_AND_LATER.md) and [WP3 review packet](../../evidence/design_intelligence_2026-12-02/control_review/WP3_REVIEW_PACKET_2026-12-05.md) supply the definitions.

| Priority | Remaining outcome | Completion evidence |
|---|---|---|
| P0 | Adjudicate G3 on the integrated checkout | All 14 rows linked to exact evidence. The route budget table and human review status are in the checkpoint. |
| P0 | Make the candidate distributable | Isolated staged ownership, standard offline result and triage, exact source/asset/index pairing and restore procedure. |
| P0 for changed-copy release | Implement and validate DI4 then DI5 | Three real preview pilots, exact parent and child gates, transaction and crash tests, per-arm dry-runs, unchanged jobs. |
| P1 | Resolve gaps in historical evidence | Named human review per WP3 pair. A real archived v10 case or a documented coverage limit. Retain advisory retrieval and show failures honestly. |
| P1 | Qualify the rest of the GUI | Route, backend, accessibility and failure-state matrix for the candidate. The existing Explorer matrix covers only part of the application. |
| Later | ML, GPU pilot, optional Discover/provider/Neighborhoods | Conditional on evidence, separately scheduled and separately authorized where required. |

Start slices 2, 3 and 4 together after the initial ownership check. Run benchmarks without parallel test or browser loads. The parent handles Git, authority publication and gate decisions. For a limited diagnostic release, the owner must explicitly decide its advertised scope and applicable release policy. DI4/5 still require the original G3. No limited release is assumed here.

## Operating rules for every slice

Use the single canonical checkout and PowerShell. Before every test or benchmark set the five thread variables below; run Python through the project venv. No dependencies, GPU work, solves, mesh builds, launches, changes to old runs/scores, manual lock changes or production GUI restart. No edits to the frozen contract or new generator/knob registrations. No destructive cleanup. Keep at most three writers on disjoint files. If the same error occurs twice, append the command and error to NOTES_FOR_SENIOR.md and stop the affected execution session. Preserve the original claims and failures. For evidence runs use a private loopback server, fresh scratch output and existing reviewed CPU scripts; check that no benchmark or full-suite run is already active.

```powershell
Set-Location 'C:/Users/hunte/Hrns/hornlab-search'
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
$env:VECLIB_MAXIMUM_THREADS='1'
git branch --show-current
git rev-parse HEAD
git status --short --branch
git diff --cached --stat
Get-NetTCPConnection -LocalPort 8765 -State Listen | Select-Object LocalAddress,OwningProcess
```

## Whole-application smoke matrix

Expand this matrix to one row per actual route/alias in `hornlab_search/gui/static/app.js::ROUTES`. Record a console log, visible user outcome, expected API status/payload identity and owner per failure. Validate the ordinary zero-data experience and selected real archived records. Use isolated fixtures for writes or dangerous transitions.

| Surface | User task and evidence required |
|---|---|
| Overview, Home, Status, Runs, Campaigns | Open summary, follow a real run and campaign link, preserve filters/back navigation, distinguish empty/error/loading. Compare visible identity and counts to the corresponding GET. |
| Run detail, Verify, Compare, archive, 3D, balloon, evolution, UMAP | Open stored assets and paired views for the same tier/design. Verify legends, units, absent assets, stale selection and keyboard return. Confirm no mesh/solve fallback runs. |
| Explorer, Overview, Improve, History, Compare tray | Complete the eight-step walkthrough below; check historical, selection and explicit goals and legitimate refusals. Verify copied/downloaded bytes, digest and job invariance. |
| Bayes studies, study tabs, method board, old analysis URLs | Open an actual study, cross tabs, follow old deep links and navigate rapidly. Check correct study ID and root, disposal of polling, accessible charts and honest missing-data rows. Use fixtures for propose/execute/write. |
| Briefs, Compose, Launch, Typologies, Sandbox, Glossary, Analysis, Elites | Open and read real or empty state, inspect data-driven labels, route guards and form validation with fixtures. Inspect command/preview only through a non-executing adapter. Verify destructive controls need a separate user action. |
| Horn + woofer overview, cases, case detail, crossover, screens, compare, readiness, new/launch | Navigate from a listed case to its detail and back. Test missing IDs, stale responses, controlled forms and preserved selected case. Inspect mutating workflows with fake writers/jobs only. |
| Backend and deployment | Trace each surface into the owning route. Check unsupported method/ID, malformed payload, stale source, missing asset, concurrency, changed capability and error recovery. On the private server observe static asset/API agreement, same generation across requests and startup with fixture data absent. |

A load-only smoke is insufficient for forms, downloads, comparisons, persisted setups or background polling. Give an issue the highest priority when it can launch unexpectedly, overwrite data, misidentify a horn, promote a prediction to an observation or silently save an incomplete set. A broken happy path or unexplained scientific result blocks the affected feature. Record cosmetic defects separately with the tested viewport and route.

## Copy-paste agent assignments

Each block is a complete assignment. A child reads the common operating rules in this file before starting. The parent owns all handoffs and exact Git staging.

### Start the work with one prompt

```text
Model: GPT-6.1 Terra, high. Act as the release coordinator in C:/Users/hunte/Hrns/hornlab-search.
Read AGENTS.md and docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md. Follow the operating rules. Read the linked workflow checkpoint before running anything.
The DI route budgets and CAD refusal have evidence. Start with the failed Explorer query p95, the WP3 human review packet and whole-GUI smoke inventory. Dispatch the appropriate blocks below to disjoint owners, at most three writers, or execute sequentially. For the search tail, use the investigation under Verification commands. Source parity and equal medians alone cannot close that check.
Keep the gate table current, attach actual terminal/browser outputs and report any isolated blocker with evidence. Submit the adjudication to a senior or the owner. This G3 recovery session ends with its gate report. Later slices require their stated dependencies.
```

### 1. Establish the candidate and the release boundary

```text
Model and effort: Parent integrator · GPT-6.2 Astra, high
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: Start here. Read the checkpoint in this plan before assigning code.
Own the release ledger and writing assignments.
Read AGENTS.md, docs/START_HERE.md, the main DI spec §12, the newest DI handoff, 01, 02 §§4–7, 06 and 07 in this folder.
Run the preflight commands in this plan.
Record branch, HEAD, git diff --stat, staged changes, live listener identity, pinned generation, scope and exact manifest digest.
Compare these with the verified checkpoint.
Identify overlapping dirty hunks by path and function. Refer ambiguous hunks to their lane owner; continue independent files.
Count and name the currently routed app surfaces from ROUTES in gui/static/app.js.
Record user task, module, API, route, read/write behavior, test, browser state and owner for each.
Assign slices 2–4 concurrently when file ownership permits.
Do not mark a route covered because its shell loaded.
Return this inventory and one short critical path.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

### 2. Make the comparison evidence reviewable

```text
Model and effort: Evidence preparer · GPT-6.1 Terra, medium; decisions by named human reviewer
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: Start alongside slices 3 and 4. The evidence packet already exists.
Open docs/evidence/design_intelligence_2026-12-02/control_review/WP3_REVIEW_PACKET_2026-12-05.md and the linked archive. Own only that evidence folder during preparation.
For each of the six arms, resolve the exact observation keys, role, control, response bytes, source motion and patch, mounting, mesh policy, frequency/angle grid, brief, solver and runtime revision.
Bind each finding to a path and digest.
Check git diff between the two recorded package SHAs and whether historical worktree state can actually be established. Explicitly separate cv100.
Record accept/reject/insufficient beside each pair, with unknowns left visible for reviewer.
Only a human records their own signed review.
Give the reviewer a table to complete once, including negative outcomes.
For real v10, use the known bounded search record; first request a specific archived run/brief from the owner or a named additional search scope.
Use refs.goal_ref and the existing scoring view on the archived config; save the resolved provenance or a typed refusal.
A v10 fixture remains a fixture.
Return evidence and outstanding decisions even if all six arms remain ineligible.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

### 3. Close backend correctness and latency gaps

```text
Model and effort: Backend implementer · GPT-6.1 Terra, high; senior review of changes to identity
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: Start with current route results in this plan. Skip optimization for routes already inside budget unless a regression reproduces.
Own DI evidence/backend performance tests and approved research implementation paths; coordinate service.py with parent.
Trace http.get/post → service.improve / precedents / plan → diagnose → evidence.attach → research.literature.query plus operators.catalog_for.
Compare the actual loopback request with direct calls. Profile one cold and one warm actionable pilot.
Use the exact same resolved goal and investigations before and after.
Inspect index candidate selection, corpus file enumeration and hashing, repeated per-request authority or ranking work.
Optimize only the measured dominant repeated work. Pin data within a request, preserve selection order including ties/corrupt/newest candidates, read exact bytes for freshness and return independent mutable structures.
Test same-length/same-mtime edits, add/delete/corrupt sources/index, overlapping requests, stale generation, failed response versus later recovery.
Require canonical parity for diagnosis, investigations, precedents and plan, explicit exception for documented additive fields.
Recompute unmodified plan digest first.
Preserve query/rank ordering and advisory label.
Run the targeted PowerShell selection below.
Submit exact files/diff/tests, initial profile and before/after samples.
Leave the final serial benchmark to slice 5; no refresh in this slice.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

### 4. Verify the real user journey and the rest of the GUI

```text
Model and effort: GUI verifier · GPT-6.1 Terra, medium
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: Start alongside evidence/backend work. Use read-only routing and isolated fixtures for mutating UI.
Own gui/static/explorer*.js and Explorer GUI tests when fixes are needed.
Use the existing overview, chart and tray components.
On a private loopback App, find FAV-001 in results, open Overview, choose Improve, inspect historical goal, select the demo goal, select a finding, inspect a hypothesis, open Earlier experiments, compare two stored horns inline, close, draft and download a plan, then inspect History. Assert identity and selected goal survive comparisons.
Test repeated rapid pair clicks, Close while loading, full six-item tray, missing curves, stale generation vs missing horn, advisory retrieval, CAD refusal alongside two observed findings, loading and DI charts, disabled capabilities, return focus and clipboard failure/recovery.
Test 390 and 1440 widths in both themes, an intermediate tablet width, keyboard navigation and back/forward.
Record screenshot and matching API payload for each demo step.
Also exercise the route groups in the whole-app table below on realistic records and an empty checkout fixture.
Inspect page errors, HTTP responses, SVG labels, usable keyboard landmarks, overflow, and values actually loaded.
Audit mutating paths with fake job/config adapters in temp fixtures. Log a failing route, exact steps, severity and owner for anything outside your files.
Do not change unrelated pages under this assignment.
Return route coverage and errors individually.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

### 5. Adjudicate the first release gate

```text
Model and effort: Parent integrator · GPT-6.2 Astra, high
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: Run after scientific and source changes settle. This session ends at G3 even if it passes.
Own proofs, the DI facade/router and release ledger.
If reviewed evidence exists, implement a narrowly versioned reviewed-artifact adapter with the evidence lane: verify source digest, control/arm identities, exact compatibility and allowed roles at ingestion, then use the same accepted pair set for lookup, counts and census.
Cover accept/reject/unknown, tampering, swapped roles, duplicates, mirrors, fidelity-only and negative/mixed outcomes.
With no approved review keep the explicit refusal and document it.
Confirm the exact four authority keys and all 19 original runs. The one refresh listed in this plan is consumed once performed; request a new explicit authorization only if source changes require another rebuild.
Use the documented builder with explicit --runs and --authority-keys and --replace, never a bare fleet build.
Verify three exact identities and unchanged fourth refusal and 104 archive identities.
Run cold/warm and query A/B serially, with ordinary application response semantics; run browser and tests separately from benchmark. Fill all fourteen rows of 07 §2 with pass/fail/unsupported, artifact and owner, including missing pilot categories and scientific evidence. Where 07 allows a census explanation for absent negative rows, record the zero yield and ask the gate owner to adjudicate the outstanding precedent requirement. Never convert missing review into P1 or a passing scientific claim.
Give the owner the report; record GO/HOLD.
If any required check fails, end the session at G3.
If G3 passes, end this G3-recovery session and hand the next session slice 6.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

### 6. Implement DI4 changed-copy preview

```text
Model and effort: Geometry implementer · GPT-6.1 Terra, high; parent owns HTTP; GUI owner in parallel
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: Future session only after G3 passes and the owner has seen the G3 report.
Follow 06 §1. Parent owns http.post preview and service.preview. Geometry owner implements the pure CPU operator/preview logic and tests.
GUI owner wires the existing geometryDiffHtml renderer against the documented contract.
Pass the selected observation, generation, registered operator and finite dose; reconstruct the actual parent through launchpad._source including archived generator knobs.
Demonstrate zero-dose identity on the same generation path as Refine; keep Refine code exactly as it was.
Derive and validate a separate child hash. Enforce the actual source search bounds and family hard validity.
Use the canonical record to measure RMS, max and by-wall position.
Cover zero vs real dose, <0.05 mm inert refusal, >0.05 mm real change, >0.01 mm throat movement and >0.1 mm movement at u<0.6 for the named termination roles.
Test refused CAD, unknown operator, illegal dose, NaN/inf, no writes and unchanged historical bytes. Record-space edits and approved cross-family translations stay preview-only; show residuals and confounds before measurements.
Flip preview capability only when the route and item support it.
Compare real parent/child identities and warnings in three pilot browsers.
Run DI and original Explorer tests and deliver exact source/tests/raw outputs for the DI4 commit. Native builds require separate authorization.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

### 7. Save DI5 experiment setups atomically

```text
Model and effort: Parent implementer · GPT-6.2 Astra, high for filesystem transaction; Terra, medium for UI
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: After accepted DI4. Design the transaction before assigning the UI.
Follow 06 §2. Own explorer/launchpad.py for build_experiment and save_experiment plus parent-owned existing draft/save-draft dispatcher.
Preserve all old draft/study/lineage behavior.
Revalidate the plan server-side against its pinned source and authoritative preview, recompute the canonical digest, and bind approval to the ordered YAML and brief bytes. Self-rehashing an edited browser plan must not grant approval.
Build each arm via the existing load_config/DesignSpace route. Control must reproduce parent hash, each treatment its own preview hash; apply resolved size policy.
Unique request scratch, create exclusively, manifest last, cleanup only files this request created.
Simulate both a caught write failure and process death before manifest; discover/report incomplete sets on restart.
Exercise same-plan simultaneous saves with synchronized workers and adjacent different plans.
Verify v1 lineage plus v2 controlled-arm links, digest mismatches, path confinement and fresh/retry/conflict results on Windows.
GUI shows per-arm checks, digest and explicit Save experiment setups. Saving returns an inventory and opens the existing one-arm preview/confirm flow only through separate user action.
Test a spy rejecting every job start; run all original draft/save/study/lineage tests unchanged.
Save one real permitted plan and use the per-arm CLI --dry-run in this plan, recording each real output and unchanged jobs.
Return justified DI5 acceptance and any recovery work.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

### 8. Decide release readiness across GUI and backend

```text
Model and effort: Release integrator · GPT-6.2 Astra, high; Terra, medium for read-only smoke
Repository: C:/Users/hunte/Hrns/hornlab-search (PowerShell, one checkout).
Read docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md, especially Operating rules and Verification commands. Follow AGENTS.md.
Start condition: Use the full route inventory now; apply release steps only when all required gates for the claimed release pass.
Own docs/status, packaging proof and staged-diff review.
Run exact candidate targeted tests, broader read-only GUI matrix and the standard offline suite under the five caps if a slot is free. Triage each failure against recorded baseline by test name and cause; assign owning lane; do not weaken it.
Keep separately prohibited native/GPU work listed as pending unless independently authorized.
Prove full-data and missing-data entry points using existing fixtures/CI packaging and identical source identities; a new recipient needs a matching archive and companion index.
Verify assets and matching API capabilities on a private candidate server, including a stale-client/deployment mismatch, safe recovery and no writes from a read-only visit.
Document how a release owner deploys matching source/static assets/index and rolls back to the prior matched versions; the running 8765 instance is owner-controlled.
Publish the census verdict (zero compatible parent groups at this checkpoint), numerical data gaps and thresholds from 02 §7.
When appropriate, write the DI7 proposal per 06 §4 using real family benchmarks, solve count, GPU-minutes and peak memory; include equal-budget random edits and CMA, prespecified success/failure and stop conditions. Mark needs owner authorisation.
Keep optional DI8/9, Design Neighborhoods and research model overlays separately scheduled.
Update spec §12, capability matrix, final HANDOFF_04, INDEX, CODE_MAP, CONTINUITY and ISSUES.
Use exact published SHAs and state which claims were verified on which build.
Apply publication policy below.
Report GO/HOLD, residual issues, reviewer decisions and rollback contact.
Return files owned, terminal output, linked evidence, verified behavior, failures and decisions. Workers leave commits and pushes to the parent.
```

## Verification commands and fixtures

### Parallel frontend assignments for the two gated milestones

```text
Model: GPT-6.1 Terra, medium. DI4 frontend worker in C:/Users/hunte/Hrns/hornlab-search.
Start only in the DI4 session after the G3 report passes. Read AGENTS.md, 09_SHIP_PLAN_AND_AGENT_PROMPTS.md operating rules, 05_AGENT_C_GUI_BRIEF.md and 06_DI4_DI5_AND_LATER.md §1. Own only gui/static/explorer_di.js, tests/explorer_improve.mjs and agreed DI4 browser fixtures. In parallel, the geometry worker owns computation and the parent owns the API. Use the DI4 response example agreed with both as your fixture. Show Preview geometry only when the item and capability allow it. Preserve generation, horn, goal, operator and dose in the request. Render warnings first via the existing geometry renderer, followed by the measured wall deltas, the two identities and the route restriction. Check zero dose, supported changed copy, refused CAD, stale generation, superseded request and preview-only edits. On refusal keep the investigation open and provide its specific reason. Test keyboard, 390/1440 widths and both themes; finish the real three-pilot run after the API integrates. Save payloads and screenshots. No file writes by the route, job calls, mesh builds or acoustic claims. Return the diff and exact outputs to the parent.
```

```text
Model: GPT-6.1 Terra, medium. DI5 frontend worker in C:/Users/hunte/Hrns/hornlab-search.
Start after DI4 acceptance and the parent has confirmed the DI5 build/save response shape. Read AGENTS.md, 09_SHIP_PLAN_AND_AGENT_PROMPTS.md operating rules and 06_DI4_DI5_AND_LATER.md §2. Own only gui/static/explorer_di.js, tests/explorer_improve.mjs and agreed UI fixtures. Render each arm's role, dose, child identity, checks and output names before enabling Save experiment setups. Preserve the exact approval digest returned by the backend; edits or a stale response require re-preview. On double click allow only one in-flight save; handle server conflict and incomplete-set reports truthfully. After success list each saved arm and its existing Launchpad destination. Test no launch on open, preview, save, retry, reload or cancel. In temporary fixtures assert that a launch would need the existing separate one-arm preview/confirm flow. Demonstrate save only on the one real pilot plan approved for slice 7. Preserve legacy Refine and v1 lineage behavior. Return keyboard and responsive evidence, changed files, and raw test output.
```

### Cross-team defects and advisory search

```text
Model: GPT-6.1 Terra, medium per independently owned GUI defect; senior science review for retrieval.
Work in C:/Users/hunte/Hrns/hornlab-search. Read AGENTS.md and the operating rules in docs/plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md. Start from a specific failed route row from slice 4. Record the concrete user task, fixture identity, reproduction, expected API contract, actual payload and UI state. Trace the owning router, service and view. If the API is wrong, fix its owning backend and add a narrow contract regression. If the payload is correct, fix the view lifecycle, formatting or action handler. Coordinate before editing another owner's files. Validate the same failing case, an adjacent success, navigation back and an appropriate missing/error case. Use fixture-only jobs/writers for write-capable paths. Submit the owning diff and logs to the integrator. Repeat on the next independent defect. A blank page with HTTP 200 still fails.
For evidence retrieval, keep current results explicitly advisory. Inspect exact-ID routing, applicability, contrary evidence, corpus/index freshness and forbidden-ID handling in design_intelligence/evidence.py and research/literature.py with unblinded development fixtures. Keep measured observations separate from text evidence. Before a new reliability claim, the evaluator freezes 20 fresh independent cases with required and forbidden IDs, unseen by the implementer. Run once and publish required-ID recall@5 and forbidden leaks. Promotion needs recall@5 >= 0.80 AND zero leaks under rulebook §3. Keep the old 6/35 with one leak as historical regression evidence. Improving advisory search is a parallel follow-up while correct disclosure already meets the retrieval-honesty requirement.
Return one issue/result per route, exact tests, known limits and supporting artifacts. The parent alone publishes.
```

Run the preflight and five thread caps above in the same PowerShell process as the tests. Keep the current checkout and index intact. The selected tests use temporary repositories for write cases. Record the exact test filenames, exit code and JUnit counts.

```powershell
$testPaths = Get-ChildItem tests -File | Where-Object { $_.Name -match '^test_(di_|explorer|research_|scoring_view|gui_hw_lifecycle)' } | ForEach-Object FullName
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider -m 'not slow and not gpu and not crosscheck and not native' @testPaths
node --check hornlab_search/gui/static/explorer.js
node --check hornlab_search/gui/static/explorer_di.js
git diff --check
```

The wider offline suite uses the repository marker selection and six workers. The historical full baseline is red. Capture full output, actual test IDs, exit code and comparison with baseline. Inspect affected tests before execution for real side effects. Leave native/GPU certification to its authorized owner.

```powershell
.venv\Scripts\python.exe -m pytest -m 'not slow and not gpu and not crosscheck and not native' -n 6 --dist loadscope -p no:cacheprovider
```

**Browser and benchmark reproduction.** The [ten-script replay bundle](../../evidence/design_intelligence_2026-12-02/g3_workflow/replay.zip) contains the measurement and private-browser drivers, including the tray-capacity and delayed-comparison regressions. Output paths resolve inside the extracted folder. It contains no builder or launcher. Run from the checkout root with the five caps above. The browser drivers expect this workstation’s existing Playwright installation and Chromium. On another host, point the import at an already installed Playwright driver. Provision the compatible archive and index before replay.

```powershell
$replay = Join-Path (Resolve-Path scratch) ('di_release_' + [guid]::NewGuid().ToString('N'))
Expand-Archive -LiteralPath docs/evidence/design_intelligence_2026-12-02/g3_workflow/replay.zip -DestinationPath $replay
foreach ($step in @('route_perf','query_network_ab','browser_session','verify_demo','run_audit','pair_server')) {
    .venv\Scripts\python.exe "$replay/$step.py" *> "$replay/$step.log"
    if ($LASTEXITCODE -ne 0) { Get-Content "$replay/$step.log" -Tail 25; throw "Failed: $step" }
}
$routes = Get-Content "$replay/route_summary.json" -Raw | ConvertFrom-Json
$query = Get-Content "$replay/query_network_ab.json" -Raw | ConvertFrom-Json
$routes | ConvertTo-Json -Depth 4
$query | Select-Object regression_pct,manifest_byte_equal,query_equal_except_top_level_latency
$demo = Get-Content "$replay/demo/verification.json" -Raw | ConvertFrom-Json
if (!$demo.search_card -or $demo.compare_curves -ne 4 -or @($demo.steps).Count -ne 8) { throw 'Demo evidence incomplete' }
if (@('improve','history','precedents','plan') | Where-Object { !$routes.$_.pass }) { throw 'DI route budget failed' }
if ($query.regression_pct -gt 10 -or !$query.manifest_byte_equal -or !$query.query_equal_except_top_level_latency) { throw 'Explorer query gate failed' }
```

Run the search measurement after the diagnostic investigation below. Browser, diagnostic and benchmark work should occupy separate time slots. The four DI routes and the independent search check have separate acceptance results.

**Search regression investigation comes first.** The current reference is server dispatch at `9a464d87`. Both sides use the current Explorer query implementation and the same pinned snapshot; the dispatcher adds a DI-only branch. The latest 20-pair result has near-identical medians, but two slower candidate requests determine the p95. That observation does not establish the cause. Retain the failed samples. Trace handler wall time, query time and response serialization separately, then run a same-revision A/A control and interleaved A/B with swapped listening order, identical query and a predeclared sample count. Record machine load before the run. A/A can identify harness variance; it cannot replace the original 20-pair A/B requirement. Run the contract test again only after diagnosis, without selective deletion of outliers. If the same failure repeats, report and stop under the repo rule. Existing DI route budgets already passed in this candidate.

**DI5 dry-run.** Use the returned manifest to identify the actual YAML of each *solved* arm. Inspect CLI help first and use the result from the saved set; never execute a command assembled from plan prose. One command per actual arm, with the five caps in the shell:

```powershell
.venv\Scripts\hornlab-search.exe run --config $armYamlPath --dry-run
```

Set `$armYamlPath` to the verified manifest entry for that arm. Save stdout, exit code, data/brief hash and identity. Check jobs before and after. A refusal or missing run config is actionable evidence.

## Eight-step operator walkthrough

1. In Explorer open the archived verify-tier FAV-001 horn `4140768780f0`. Overview shows the selected design hash and its stored response. The pinned generation in the URL is `20261202T041828Z-9eea76d0b9`.
2. Open **Improve → What this horn was optimised for**. Read the reconstructed v11 brief, reported band, horizontal/vertical total angles and measurement basis. A missing source config yields an unresolved historical goal.
3. Choose **My search filters** on the example selection link below. Click a measured finding and **Show numbers**. Check the band, support and units. A hypothesis is a proposed explanation. The evidence search is advisory.
4. On the lip-radius investigation open **Earlier experiments**. Read the relationship, grade, compatibility and observed outcome. A P4 row is a cross-family analogy; it cannot establish the direction of an intervention.
5. Choose **Add both to compare**. Compare the solid and dashed horns in the inline stored-beamwidth plot and read the two design IDs. Both also enter the shared tray if it has space. **Close details** returns focus to the investigation. Keep the same goal.
6. Inspect the investigation’s proposed knob, dose, trade-offs, omitted items and data gaps. **History** shows lineage; use the same Improve tab/goal when returning. Record absence of provenance explicitly.
7. Choose **Draft experiment plan** and **Download plan (JSON)**. Identify baseline, control, treatment doses, metrics, uncertainties and budget. The downloaded bytes must match the plan API. Approval stays false; jobs stay unchanged.
8. Repeat on the missing-config and multicell examples. The former explains why a historical goal cannot be reconstructed. The latter keeps stored acoustic observations visible and explains the refused CAD geometry record. Use the matching private server during validation. The permanent local URLs assume that the owner has deployed a matching backend.

[Open the FAV-001 selection](http://127.0.0.1:8765/#/explorer?gen=20261202T041828Z-9eea76d0b9&horn=runs%2F20261120T185832Z-verify-e5de4a%2Fdesigns%2F4140768780f0&tab=improve&goal=selection&band_lo=700&band_hi=8000&h_lo=70&h_hi=90&v_lo=40&v_hi=60) · [Missing historical config](http://127.0.0.1:8765/#/explorer?gen=20261202T041828Z-9eea76d0b9&horn=runs%2F20261129T003650Z-sculpt-relief%2Fdesigns%2F483d32688c2f&tab=improve&goal=historical) · [Multicell example](http://127.0.0.1:8765/#/explorer?gen=20261202T041828Z-9eea76d0b9&horn=runs%2F20261025T112519Z-screen-c6b2d8%2Fdesigns%2F50fef832c23a&tab=improve&goal=historical).

## Publication and decisions

- **G3** requires the 14-row acceptance report, the seven-step demo plus counterexample, and a report to the owner. Sign off internal demo, diagnostic release and full geometry/setup release separately. This plan records release work; it grants no deployment permission.
- **Branch** is `hornfab-all-2026-11-18`. The owner authorized per-part commits and fast-forward pushes when the conditions are met. Stage owned new files by explicit path; use `git add -p` for shared logs and server changes. Inspect `git diff --cached --stat` and the actual staged diff. A foreign staged hunk, inseparable shared hunk, repeated hook failure or a behind branch requires the specified stop/report. Fetch origin, then `git status -sb` before pushing. Never force, merge to main or bypass hooks. The DI runbook holds pushes while the baseline suite is red. A separate owner decision is required to change that release rule.
- **Scientific reviewer** supplies evidence-based decisions on WP3 pairs and, if available, a real v10 example. Conditional ML stays off: a forward cohort needs 300 comparable responses, ten independent runs and two campaigns. A delta model needs 20 independent compatible parent groups for one role; the six candidate arms here share one parent.
- **Operations owner** schedules any production deployment or rollback. Keep prior source/static assets and the companion index as a matched set; inspect their source, snapshot and manifest digests first. Never restart production during this lane.
- **GPU owner** considers a pre-registration only after DI4/DI5 and a separately authorized pilot decision. No solve or new model forms part of this release verification.
