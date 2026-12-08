# Design Intelligence DI0-DI3 evidence (2026-12-03)

HEAD at Session 3 start 9a464d87 | hornfab-all-2026-11-18 | generation 20261202T041828Z-9eea76d0b9 | di-rules-v1 | index manifest 674836f00a7e50be

**G3 NOT PASSED. Partial checkpoint.** Read [HANDOFF_03](../../handoffs/design_intelligence/HANDOFF_03_2026-12-03.md) for the 14-point acceptance matrix and stop rule. The earlier [continuation checkpoint](CONTINUATION_2026-12-03.md) records extensive prior work and supersedes the initial 12-run scope. CPU/read-only archived data; no GPU, solve, mesh build, job launch, historical rewrite or push in this session.

## Built before this session
DI contracts/refs/service/http/CLI; diagnosis/mechanisms/evidence/recommend/plan; lineage/descriptors/operators/precedents/census/index_build; live explorer.js and explorer_di.js Improve/History; two server.py DI dispatcher hunks. No production code change attributed to this session without Agent C report.

## Commands and real output
Targeted pytest under all five thread caps (see scratch/di_2026-12-03/session3_targeted.log):
```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider -m 'not slow and not gpu and not crosscheck and not native' tests/test_di_contracts.py tests/test_di_service_api.py tests/test_di_diagnose.py tests/test_di_evidence.py tests/test_di_recommend_plan.py tests/test_di_lineage.py tests/test_di_operators.py tests/test_di_precedents.py tests/test_di_census.py tests/test_explorer_improve_gui.py tests/test_explorer.py tests/test_gui_hw_lifecycle.py --junitxml=docs/evidence/design_intelligence_2026-12-02/session3_targeted.xml
```
Terminal output and XML counters:
```text
........................................................................ [ 24%]
........................................................................ [ 49%]
........................................................................ [ 73%]
........................................................................ [ 98%]
....                                                                     [100%]
tests    : 292
failures : 0
errors   : 0
skipped  : 0
time     : 32.752
```
[JUnit](session3_targeted.xml). No full suite claim. Prior regression output and DI gates are in earlier handoffs, not re-run here.
Private capability GET returned di-capabilities-v1, index ok, research stale, recall_at_5 0.1714, forbidden_leaks 1, plan_post true, preview_post false, draft_from_plan false.
Parent browser log (actual elapsed ms including browser operations):
```text
01_open 832 ok
02_historical_unresolved TimeoutError: locator.waitFor: Timeout 90000ms exceeded; 170 x locator resolved to hidden <div data-di-findings=""></div>
03_selection_diagnosis 7331 ok
04_contextual_precedents 12107 ok
05_compare 1029 ok
06_investigations 1158 ok
07_plan_draft 6708 ok
```
Exact JSON-line stdout in scratch/di_2026-12-03/session3_owner_demo.log. Counterexample API JSON captured; final screenshot not verified. Browser quality acceptance not complete.
Plan digest command output:
```text
download_api_equal True digest 932c5fdf1b567afb66bc999625789711b457df5d706cc9d7c69104b539b589d9 recorded 55f9837c0148e789a7914fbdfbb7bd3a7740343ce439f61a576684a6904041e4 approval {'required': 'owner', 'granted': False}
```
This discrepancy must be adjudicated; previous continuation reported a match. No integrity claim.

## Pilot evidence
| category | key | status | findings/investigations/precedents | notes |
|---|---|---|---|---|
| 1 | 4140768780f0 | historical insufficient_evidence | 0 checks | v11 unsupported, [API](api/session3_demo_02_historical_unresolved_improve.json) |
| 1 | 4140768780f0 | selection findings_present | 4 observed; registered knob investigations, P4 10 unmeasured | [API](api/session3_demo_03_selection_diagnosis_improve.json) |
| 4 | ec561c920d47 | historical response captured | no browser screenshot verified | [API](api/session3_demo_08_counterexample_improve.json) |
14 archived pilot API reads previously succeeded; not a fresh 14-horn browser test.

## Demo (partial)
| Step | screenshot | JSON / limitation |
|---|---|---|
| 1 | [Open](browser/demo_01_open.png) | [query](api/session3_demo_01_open_query.json), [obs](api/session3_demo_01_open_obs.json) |
| 2 | not captured | [historical unresolved](api/session3_demo_02_historical_unresolved_improve.json), empty findings selector |
| 3 | [Selection diagnosis](browser/demo_03_selection_diagnosis.png) | [improve](api/session3_demo_03_selection_diagnosis_improve.json), selection not historical |
| 4 | [Contextual precedents](browser/demo_04_contextual_precedents.png) | [precedents](api/session3_demo_04_contextual_precedents_precedents.json), P4 analogies only, 0 positive/negative |
| 5 | [Compare](browser/demo_05_compare.png) | [query](api/session3_demo_05_compare_query.json), browser comparison rendered |
| 6 | [Investigations](browser/demo_06_investigations.png) | same selection Improve response |
| 7 | [Draft plan](browser/demo_07_plan_draft.png) | [API](api/session3_demo_07_plan_draft_plan.json), [download](api/session3_demo_plan-55f9837c0148.json); digest discrepancy |
| counterexample | not verified | [API](api/session3_demo_08_counterexample_improve.json) |

## Census and retrieval
[Final scoped census](census/census_final_2026-12-03.md): 19 runs; L0 1143, L1 1141, L2 1103, L3 seven cohorts, L4 7273 contextual P3, L5 0, L6 0; DI6 thresholds not met in scope. Not fleet-wide.
Blind required-id recall@5 6/35 = 0.1714; one forbidden leak; advisory only. Burned set, do not tune.

## Performance
Prior continuation (not new controlled measurements): Improve cold 31.31/31.11/31.14 s vs <=3 s; freshness-corrected warm repeats 2.886/4.695 s vs <=1 s p95 target (not a p95). Earlier warm cached measurements superseded by freshness correction. Full fresh 3-cold/20-warm per route/pilot matrix incomplete. Existing Explorer query comparison unavailable: 8765 already serves DI, so cannot stand in for pre-DI baseline. [Prior timing evidence](perf/perf_final_2026-12-03.jsonl).

## Capability and limitation matrix

| Capability | Current checkout | Evidence and boundary |
|---|---|---|
| Pinned archived Improve | Works in the tested pilot scope | Archive keys and goals remain pinned. Missing inputs produce a refusal or incomplete findings. [Browser demo](g3_session4_integrated/verification.json) |
| Historical v9+ profiles | Partial archive coverage | Prior v9 evidence, v10 fixtures, and two real v11 reconstructions. Real v10 validation remains open. [Scoring verification](../../handoffs/design_intelligence/HANDOFF_03C_RESUME_2026-12-05.md#real-archive-and-scientific-review) |
| Pre-v9 historical targets | Works where the archive supplies the goal inputs | A missing historical tolerance yields incomplete coverage checks. [Multicell pilot](g3_session4_integrated/category_11_summary.json) |
| Selection and explicit goals | Verified for diagnosis | Both goals were exercised in the browser. Conversion to a runnable brief remains pending R4. [Browser actions](ui_readiness/additional_flows.json) |
| Coverage, censoring and support | Works with supported arrays | Finite observation radius and legacy width conventions are shown when applicable. [Browser demo](g3_session4_integrated/verification.json) |
| Detached lobes | Works for stored cuts | The snapshot lacks full-balloon lobe arrays. [Multicell pilot](g3_session4_integrated/category_11_summary.json) |
| DI slope and roughness | Conditional on targets and tolerances | Covered by the targeted diagnosis selection. [Test output](g3_session4_integrated/integration.log) |
| Loading deficit and onset | Conditional on impedance and goal limits | Onset requires an explicit goal limit. [Test output](g3_session4_integrated/integration.log) |
| Source-limit caveat | Conditional on source radius | Emits the caveat when the archive records the supporting input. [Test output](g3_session4_integrated/integration.log) |
| Evidence retrieval | Advisory | Frozen blind recall@5 is 0.1714 with one forbidden leak. [Scientific review](../../handoffs/design_intelligence/HANDOFF_03C_RESUME_2026-12-05.md#real-archive-and-scientific-review) |
| History, reverse lineage and descendants | Works where provenance exists | Results depend on captured sidecars and warm starts. Improve and History passed the current mobile/desktop and light/dark checks. [Browser matrix](ui_readiness/browser_matrix.json) |
| Precedents and Compare | Contextual comparisons work inline | Both stored horns appear in the selected investigation. The 19-run scope admits zero compatible P1/P2 pairs. [Comparison](g3_workflow/pair_checks.json) · [census](g3_workflow/new_census.json) |
| Geometric authority and doses | Partial | Three exact identities verified. On the private candidate the fourth CAD host exposes its typed refusal alongside two measured findings. [Workflow checkpoint](g3_workflow/README.md) |
| Record-edit operators | Planned preview-only route | DI4 is gated. Record edits have no generic run path. [DI4 spec](../../plan/design_intelligence_2026-12-02/06_DI4_DI5_AND_LATER.md#1-di4---changed-child-geometry-preview-no-files-written) |
| Experiment plan draft and download | Works in the tested scope | The download and browser copy handler preserved the API bytes, the exported digest verified, approval was false, and jobs were unchanged. [Browser actions](ui_readiness/additional_flows.json) |
| Changed-child geometry preview | Gated | DI4 endpoint has an explicit unsupported response and the UI action is unavailable. [Implementation status](../../plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md#12-implementation-status-maintained-by-the-parent-integrator) |
| Experiment setups from a DI plan | Gated | DI5 has no save flow yet. Existing exact-parent Refine remains available through its own Launchpad identity check. [DI5 spec](../../plan/design_intelligence_2026-12-02/06_DI4_DI5_AND_LATER.md) |
| ML forward and delta models | Scoped threshold not met | No baseline or GUI model. The census covers 19 runs. [Census](g3_session4_integrated/new_census.json) |
| GPU pilot, Discover and optional provider | Deferred | DI7 requires separate owner authorization after DI4/DI5. DI8/DI9 are later options. [Later work](../../plan/design_intelligence_2026-12-02/06_DI4_DI5_AND_LATER.md) |
| Design Neighborhoods | Separate post-G3 proposal | The planning addendum keeps neighborhood UI and prospective provenance off the G3 critical path. [Addendum](../../plan/design_intelligence_2026-12-02/08_DESIGN_NEIGHBORHOODS_INTEGRATION.md) |

## Open items
The [current adjudication](g3_workflow/README.md) and [ship plan](../../plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md) supersede the historical open-item lists below. Search p95, reviewed controlled comparisons, release ownership and deployment remain open. All four DI route budgets passed in the integrated check.

## Session 3 resumed - current checkpoint (supersedes earlier stop)

**G3 NOT PASSED.** This is a tested partial DI3 checkpoint, not the first milestone release. The earlier stop record is retained as history.

- Plan integrity fixed by preserving original server JSON text on download/copy: JS reserialization collapsed integral float tokens. The final download is byte-identical to the API, independently verifies the existing digest, approval is false, launch is never_from_this_object, and jobs-list SHA256 is unchanged. See [verification](api/session3_final_plan_verification.json).
- Added per-action latest-response guards, keyboard close/focus restoration, and removed redundant fresh Improve computation in precedents. No frozen contract changes.
- 460 targeted tests pass (0 fail/error/skip); final GUI/Explorer selection 97 pass. Full suite remains known red; not run. [JUnit](session3_resume_full_targeted.xml), [final GUI JUnit](session3_resume_close_gui.xml).
- [Browser matrix](browser/session3_matrix_report.json): 24/24 automated real Chromium route/viewport/theme cases; 14/14 archived pilots opened with correct IDs, no unexpected console errors or horizontal overflow. [Keyboard](browser/session3_keyboard_report.json), [close/focus/download](browser/session3_final_interaction.json), [stale](browser/13_stale_generation_1440_light.png), [race](browser/14_race_1440_light.png). All 14 named captures present; expected 404 for stale generation. Exact Python browser_check unavailable in pinned environment; existing JS driver used, not a full manual visual review. No dependency installation.
- Archived response SHA prefixes all match the original pilot manifest: [identity report](api/session3_pilot_response_identity.json). Current mtimes recorded; original paired mtime baseline unavailable.
- [Selection findings](browser/02_findings_1440_light.png), [contextual precedents](browser/05_contextual_precedents_1440_light.png), [verified plan](browser/demo_07_verified_plan_final.png), [historical refusal](browser/08_historical_refusal_1440_light.png), [counterexample](browser/demo_08_counterexample.png). Selection demo completed; historical FAV-001 goal and measured controlled precedent steps remain unmet.
- [Refreshed census](census/census_session3_resume.json): same 19 runs, L0=1143, L1=1141, L2=1103, 7 cohorts, 7273 contextual P3, L5=L6=0. No fleet claim; DI6 thresholds not met. [Manifest](perf/MANIFEST_session3_resume.json), rebuild 96.951 s with no solve or mesh build.
- Blind retrieval remains advisory: recall@5 0.1714, one leak; do not tune burned cases.
- Explorer paired direct dispatcher benchmark: same pinned snapshot, pre-DI server from 9a464d87 loaded in memory; query identical excluding latency_ms, raw manifest serialization identical. p95 100.193 -> 101.748 ms (+1.55%), within +10% budget; not a network A/B. [Samples](perf/session3_resume_query_ab.json).
- Actual loopback HTTP timing: three isolated processes, one per pilot, first route request after snapshot load; 20 warm rounds across three pilots. Not one new process per cold route. [Raw](perf/session3_resume_routes.jsonl), [summary](perf/session3_resume_route_summary.json).

| Route | Cold ms (three) | Warm p95 ms | Cold / warm budget ms | Result |
|---|---|---:|---|---|
| History | 131.441 / 89.467 / 99.291 | 156.984 | 2000 / 500 | PASS |
| Improve | 4940.325 / 6705.497 / 4437.720 | 6884.695 | 3000 / 1000 | FAIL |
| Precedents | 4405.303 / 7358.353 / 4386.240 | 7139.313 | 4000 / 1500 | FAIL |
| Plan | 4443.948 / 7612.508 / 4220.213 | 6859.205 | 5000 / 2000 | FAIL |

### Pilot browser opens (historical goals, not all diagnosable)
\r\n| Category | Design | Historical diagnosis status | Browser ms | Correct horn / errors |\r\n|---|---|---|---:|---|\r\n| 1 | 4140768780f0 | Not enough to diagnose | 3056 | True / 0 |\r\n| 2 | e85cdd7c61f6 | Not enough to diagnose | 326 | True / 0 |\r\n| 3 | 68001408e339 | Not enough to diagnose | 318 | True / 0 |\r\n| 4 | ec561c920d47 | Not enough to diagnose | 320 | True / 0 |\r\n| 4 | 622f8752ace7 | Not enough to diagnose | 323 | True / 0 |\r\n| 4 | 86144f4da13c | Not enough to diagnose | 325 | True / 0 |\r\n| 6 | 483d32688c2f | Not enough to diagnose | 325 | True / 0 |\r\n| 7 | 00826f071b24 | Nothing we could check shows a problem | 840 | True / 0 |\r\n| 8 | 0248b4e07553 | Findings present | 2367 | True / 0 |\r\n| 9 | 0008188abb5b | Nothing we could check shows a problem | 1861 | True / 0 |\r\n| 10 | 29ebfa225ea2 | Nothing we could check shows a problem | 845 | True / 0 |\r\n| 13 | 50fef832c23a | Findings present | 2888 | True / 0 |\r\n| 14 | bf573c342187 | Findings present | 3934 | True / 0 |\r\n| 15 | 7cde3f089975 | Not enough to diagnose | 207 | True / 0 |\r\n

## 2026-12-05 revalidation (local evidence, not milestone release)

See [HANDOFF_03 addendum](../../handoffs/design_intelligence/HANDOFF_03_ADDENDUM_2026-12-05.md) for the updated G3 matrix, owner decisions and exact terminal evidence. Parent real Chromium replay captured all 8 steps, zero console errors, with historical v11 correctly refused; 9/12 checks run against the explicit selection (4 observed, 3 not observed, 2 incomplete); ten unmeasured analogies, four compare polylines. [Fresh report](browser/dec05_owner_report.json), [plan](api/dec05_owner_plan-69325a6fee4b.json), [counterexample](browser/dec05_owner_demo_08_counterexample.png). Plan bytes and canonical digest verified, approval false, jobs hash equal. Agent C did not return a report and was stopped; manual review remains incomplete. Exact browser_check unavailable in pinned venv, no dependency change. Prior full timing matrix remains failed; no new controlled route matrix. Prior capability matrix remains applicable except that plan digest is now verified twice, and 14 actual pilot opens and 24 automated browser cases were recorded by the previous checkpoint. G3 remains NOT PASSED. No new commit/push.


## 2026-12-05 DI3c stabilization attempt (local, patch held)

[HANDOFF_03C](../../handoffs/design_intelligence/HANDOFF_03C_2026-12-05.md) records cumulative G3 adjudication. Exact Python313 browser_check now ran on the original private GUI: 24/24 passed, exit 0. Manual review and post-integration demo remain open. Parent's companion-index reuse patch passed 629 offline tests, exit 0, and canonical real-horn direct-finding parity; 110 artifact hash/mtime pairs matched. Package-wide authority identity invalidated on source edit, so patch preserved in scratch and only its two owned files restored. Restored-source probe recovered three precedent and two plan actions. No deployed source changes. Prior capability matrix remains applicable with plan digest already verified and baseline automated browser validation now complete; no new causal pairs, historical reconstruction, performance pass or retrieval promotion. No new commit/push. G3 NOT PASSED.

## 2026-12-05 DI3c resume (local, source changes applied)
[Handoff](../../handoffs/design_intelligence/HANDOFF_03C_RESUME_2026-12-05.md); [curated evidence](di3c_finish/). 718 selected tests pass, 104 historical/snapshot files unchanged, bounded 19-run/four-key refresh 96.777 s, 3 valid authority entries plus unchanged CAD refusal. Real v11 FAV-001 and OSSE target anchors/onsets verified; v10 fixtures only. 14/14 archived opens, 24/24 browser matrix and exact checker, 8/8 demo, keyboard retry and race pass; plan digest and jobs unchanged. [Route timing](di3c_finish/route_summary.json): warm p95 410/2529/2551/2659 ms History/Improve/Precedents/Plan, all cold-first budgets pass but three warm budgets fail. [Paired network query](di3c_finish/query_network_ab.json) manifest/query equal, -12.15% p95; [dispatcher](di3c_finish/query_ab.json) +12.16% retained. Census L5=L6=0, retrieval advisory. G3 NOT PASSED, DI4/5 held; no stage/commit/push.

## Session 4 G3 recheck (2026-12-05)

The checkout passed 377 targeted tests and the fresh eight-step browser replay. Its Improve warm
p95 was 1280.047 ms against the 1000 ms budget. History, Precedents and Plan met their budgets.
An isolated research reuse prototype reached 870.865 ms for Improve and preserved canonical
payloads across three pilots. Integration requires a fresh bounded authority refresh. Category 11
and reviewed matched controls remain unavailable in the pinned scope. G3 remains open and DI4/5
are held.
[Handoff](../../handoffs/design_intelligence/HANDOFF_03D_SESSION4_G3_2026-12-05.md) ·
[checkout timings](g3_session4/route_summary.json) ·
[prototype timings](g3_session4/prototype_route_summary.json) ·
[browser verification](g3_session4/verification.json) ·
[screenshots](g3_session4/browser/).

## Session 4 authorized continuation (2026-12-05)

The research optimization is integrated locally and the authorized 19-run/four-key authority
refresh verified three exact identities and one identical CAD refusal. The validation selections
passed 379 and 166 tests. All eight browser steps passed and all 104 inventoried archive files
matched. Integrated warm p95 remained above budget for Improve (1773 ms) and Precedents (1892 ms).
The archive audit located the category-11 multicell horn and six WP3 review candidates. Improve
still omits the typed CAD refusal and none of the six candidates is admitted as a reviewed pair.
The refreshed census meets neither ML threshold. G3 remains open.
[Continuation](../../handoffs/design_intelligence/HANDOFF_03E_SESSION4_G3_REFRESH_2026-12-05.md) ·
[authority check](g3_session4_integrated/authority_verification.json) ·
[route summary](g3_session4_integrated/route_summary.json) ·
[browser verification](g3_session4_integrated/verification.json).

## UI readiness recheck (2026-12-05)

Improve now selects the stored DI or loading chart for the relevant finding. On mobile the chart
follows the expanded finding. On tablets it follows the summary. Plans focus their heading on open
and provide close controls at both ends with focus restoration. Missing horns in an available
generation get a distinct message from a missing generation.

```text
123 passed in 17.96s
Jobs response byte-identical
Pilots: 14 / 14
Viewport/theme cases: 24 / 24
```

The private browser recheck covered both tabs, historical, selection and explicit goals, keyboard
navigation, history navigation, delayed-response protection, mobile plan layout, and controls for
missing horns and stale generations. The targeted browser checks exercised the loading chart,
responsive placement, plan focus and close controls, and gated preview/save visibility. The plan
download matched the API bytes and passed canonical digest verification. A browser-local clipboard
stub confirmed that the copy handler supplies the same bytes. The DI chart has a rendering
regression check. The existing exact-parent Launchpad regressions ran in the 123-test selection.
The existing authority artifact reverified after the static UI edits. No verification job was triggered.
[Browser matrix](ui_readiness/browser_matrix.json) ·
[Additional browser actions](ui_readiness/additional_flows.json) ·
[Authority recheck](ui_readiness/authority_after_ui.json) ·
[Targeted tests](ui_readiness/ui_regression.log).

G3 remains open. The integrated warm HTTP p95 misses are 1773 ms versus 1000 ms for Improve and
1892 ms versus 1500 ms for Precedents. The exact CAD authority refusal still needs an Improve
presentation, and the bounded scope admits no reviewed matched-control pairs. Real v10 archive
coverage remains open. DI4/DI5, the GPU pilot, and later increments retain their gates. The scoped
DI6 census does not justify an ML baseline. The full suite retains its red baseline status and
the working tree still contains local unpublished changes. [G3 checkpoint](../../handoffs/design_intelligence/HANDOFF_03E_SESSION4_G3_REFRESH_2026-12-05.md).
