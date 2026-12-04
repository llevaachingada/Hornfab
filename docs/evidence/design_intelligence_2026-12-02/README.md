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
| Capability | Status | Evidence | Known limitation |
|---|---|---|---|
| Pinned archived Improve | partial | FAV-001 selection; historical refusal | not every pilot opened in browser |
| Historical v9+ profiles | partial | prior v9 API evidence | v10/v11 unresolved |
| Pre-v9 historical targets | partial | prior pilot JSONs | no invented tolerance; incomplete when absent |
| Selection/explicit goals | partial | selection FAV-001 browser | explicit not fully exercised this session; mapping pending |
| Coverage/censoring/support | partial | selection JSON | finite radius, legacy basis on non-feature rows |
| Detached lobes (cuts) | partial | earlier category 13 review | balloon lobe arrays absent |
| DI slope/roughness | partial | previous focused tests | only with actual goal targets/tolerances |
| Loading deficit/onset | partial | selection report | onset only with explicit goal limits |
| Source-limit caveat | partial | prior diagnosis tests | requires recorded radius |
| Evidence retrieval | partial | capabilities advisory | blind floor failed; scope unknown where missing |
| Reverse lineage/descendants | partial | prior live History/API | sidecars and warm starts; browser pass incomplete |
| P1 controlled precedents | unsupported in scope | corrected census | matched control not established |
| P2 same-search pairs | unsupported in scope | corrected census | no admitted compatible pairs |
| Geometric authority/doses | partial | selection investigations | geometry not acoustic effect; three pilot tables |
| Record-edit operators | unsupported for execution | omitted list, capabilities | DI4 preview pending |
| Experiment plans | partial | API/download, approval false | canonical digest discrepancy, no launch |
| Changed-child preview | unsupported | capabilities false | DI4 not started |
| Experiment setups via Launchpad | unsupported from DI | capabilities false | DI5 not started |
| ML forward/delta models | unsupported in scoped census | L6=0 | thresholds unmet; no fleet conclusion |

## Open items
See HANDOFF_03, including scoring-view ownership, plan digest discrepancy, P1 controls, freshness-safe performance, complete browser/keyboard/race evidence, and explicit stop rule. No milestone commit or push.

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