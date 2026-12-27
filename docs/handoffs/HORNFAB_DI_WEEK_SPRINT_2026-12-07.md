# HornFab Design Intelligence delivery sprint | December 7-11, 2026

> **Replaced, do not follow.** By COLLABORATOR_HANDOFF_2026-12-08. Status checked 2026-12-26: [register](README.md).

> **Superseded 2026-12-08** by [COLLABORATOR_HANDOFF_2026-12-08.md](COLLABORATOR_HANDOFF_2026-12-08.md). Kept as background.

Status: proposed implementation sprint for owner adoption. Friday December 11 is a target, not a promise or permission to execute. Four working days Tue-Fri remain. This is the execution slice of HORNFAB_PRODUCT_COMPLETION_ROADMAP_2026-12-07.md Wave 0, not a replacement scientific spec. AGENTS.md, dated owner amendments, frozen contracts and current acceptance rules prevail. Parent may advance independent offline work while approvals are pending. No release-policy waiver, native mesh, GPU solve, refresh, commit, publication or production restart is authorized by this document alone.

## 1. Friday deliverable
Required: a reproducible local private-server candidate supporting Find -> Improve/History -> explicit goal -> evidence-ranked investigation -> digest-pinned plan -> changed-child preview -> scratch configuration checks on the three known pilot horns. Preserve exact parent identity, selected generation and goal settings, typed refusals, controls, warnings, and no automatic run. Owner can follow one clear walkthrough without hand-editing YAML or asking an agent to reconstruct plans. Negative outcome is valid; absence of admissible recommendation is explained, never faked. The three-host acceptance target requires actual admitted plans on each, or explicitly mark target incomplete with reason.
Stretch, only after separately authorized native work and applicable G3/limited-release adjudication: one eligible clean changed-child experiment saved transactionally through GUI, exact per-arm CLI mesh dry-run and reverse lineage/provenance, no actual solver launch. Full G3 release is a separate decision. If G3 remains HOLD, label local preview candidate, not shipped. No dependency on DI6/DI7/DI8/DI9 completion, new typology, new optimizer, full fleet rebuild, approximate neighborhood equivalence or physical system integration.

## 2. Verified starting point (Dec 7 read-only check)
HEAD 755f4706, branch hornfab-all-2026-11-18 tracks origin, shared dirty checkout; prior local DI continuation remains uncommitted. Untracked code includes design_intelligence/{atlas,geometry_preview,neighborhoods}.py, explorer/experiment_setup.py and tests/test_di5_experiment_setup.py, tests/test_di_neighborhoods.py. Preserve before additional work. Do not assume every dirty hunk belongs to DI.
Evidence: docs/evidence/design_intelligence_2026-12-02/g3_workflow/README.md (559 selected tests, 14/14 real keys, four DI budgets passed; query p95 43.508 -> 58.901 ms fails +10% limit); scratch/di_g3_parallel_2026-12-05/FUNCTIONAL_CONTINUATION_2026-12-06.md and DI5_WORKFLOW_CONTINUATION_2026-12-06.md (239 DI tests before final arm guard; 54 focused after, not additive; 3 real previews and 7 scratch config arms pass; 0 public admitted knob plans). No complete final suite after latest guard. Existing all-package hash in operators.authority_identity invalidates authority on unrelated Python edit; indexed_authority compares the whole identity. User review identifies 10 unrelated source changes since refresh; audit exact current entries rather than assume absent. Fix invalidation before refresh. Older G3 acceptance and status documents are stale about DI4/5 being unstarted.
Exact generation 20261202T041828Z-9eea76d0b9, content identity 9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c. Previous authority manifest 2928d8868883c68eb586f94f9cd50a9a36dcca4ede51902cdaf215f63523e7c0. Do not presume valid after edits. Recover the original explicit 19 runs/four keys and command from evidence/manifest, not memory or broad glob.
Pilots:
- runs/20261120T185416Z-verify-9d392f/designs/e85cdd7c61f6: OSSE extended throat, historical L_mm +1 -> 4590694a7b32.
- runs/20261120T185520Z-verify-fec2a6/designs/68001408e339: OSSE fold, L_mm -1 -> 349ad865ebfb.
- runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0: FAV001 FREEFORM, lip +/-1 -> fc9b00ca7879 / be940e018fce; upstream change warning blocks runnable route. These doses are preview/materialization evidence, not scientifically approved treatments. Fresh authority and plan must select actual eligible arms.
- Fourth authority key: CAD refusal pilot runs/20261025T112519Z-screen-c6b2d8/designs/50fef832c23a; preserve cad_body refusal and independent acoustic findings.

## 3. Rules and command baseline
Read AGENTS.md; docs/START_HERE.md; current ACTIVE_STATE, CONTINUITY/ISSUES top and NOTES_FOR_SENIOR tail; knowledge README, FAMILY_LAWS and relevant cards. Controlling DI spec docs/plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md and execution package 01,02,06,07,09; master roadmap Wave 0; exact latest handoffs. Use existing skills. One checkout, at most three disjoint writers, parent owns shared interfaces and Git. No new dependencies, solver/mesher, frozen contract, invented keys, old scores or source artifacts rewritten; no touch locks or port 8765. No destructive cleanup, worktrees, git add -A, force push, --no-verify or merge main. No test skipping/loosening. Stop twice on same error and log exact evidence. Parent checks active writers and queues before any changes. Use private loopback server with explicit source/static asset identity. No test launches physical jobs.
PowerShell:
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
.venv/Scripts/python.exe tools/night_status.py --since-hours 48
```
Exact DI baseline (do not wildcard test_di*.py, includes unrelated directional tests):
```powershell
$tests=@(Get-ChildItem tests/test_di_*.py | ForEach-Object {$_.FullName})+@('tests/test_di5_experiment_setup.py')
.venv/Scripts/python.exe -m pytest $tests -m 'not slow and not gpu and not crosscheck and not native' -p no:cacheprovider -o addopts='' -q
node --test tests/explorer_improve.mjs
```
For final candidate use existing 09 explicit broader selection plus newly discovered authority/DI5/atlas/neighborhood tests. Record JUnit, actual log, exit, exact SHA and dirty fingerprint. Scoped suites do not equal full suite. Known full baseline 6993 passed/45 skipped/5 missing-ribs failures in bayes-venv; complementary main venv lacks BO. No dependency install absent owner. Full offline adjudication with existing sanctioned interpreters and baseline comparison only when quiet; native category separate. Run browser and timing workloads serially if benchmarking. Do not prioritize tuning; existing G3 timing fail stays recorded unless retested or owner formally changes gate.

## 4. Task ledger (parent creates on start, one per sprint)
Place durable ledger and receipts in docs/evidence/design_intelligence_2026-12-02/dec11_sprint/ (new directory, no old evidence replaced). Columns: ID, priority, owner, exact files/hunks, dependency, status READY/ACTIVE/VERIFIED/BLOCKED/DEFERRED, start/end SHA and tree identity, acceptance, receipt path, owner decision. Record date and real evidence after each task. This table initializes the ledger; never turn planned dates into claims. Parent serializes integration. Workers can prepare fixtures/read-only evidence early; never overlap writes.
| ID | Priority | Owner | Depends | Acceptance |
|---|---|---|---|---|
| S00 | P0 | Parent | none | ownership inventory, local preservation commit if approved, stale status corrected, baseline outputs |
| S01 | P0 | A | S00 | versioned dependency authority, conservative capture, mutation tests, no refresh |
| S02 | P0 | B | S00 | exact plan admission/control review fixtures, pilot data and refusals, no historical rewrite |
| S03 | P0 | C | S00 | browser harness, user walkthrough, stale/request/error and compare/recipe-card checks |
| S04 | P0 | Parent | S01-03 | final integrated source and DI tests; no active writers on authority closure |
| S05 | P0 | Parent | S04 + owner GO | one bounded 19-run/four-key refresh; verified identity and refusal |
| S06 | P0 | Parent+C | S05 | three real public plan/check journeys with screenshots, no job changes |
| S07 | P0 | Parent | S06 | final broad targeted tests, G3 checklist + limited-candidate decision, docs and receipts |
| S08 | stretch | B+parent | S05 + separate native GO + applicable G3 decision | parent/neutral mesh parity and changed-arm route proof, approved bounded CPU native only |
| S09 | stretch | Parent+C | S08 | eligible save endpoint/UI, transaction/approval/recovery/lineage validation, one explicit approved save, no launch |
| S10 | P1 nonblocking | B | S02 | recover brief identity where provable, separate forward/local/delta census readiness, no training |

## 5. Daily critical path (target dates, not guarantees)
Tuesday Dec 8: parent ownership inventory and explicit local checkpoint decision. Reconcile the untracked source, prior tests, notes and docs; stage only verified lane hunks. Record G3 HOLD. Update DI4/5 status to built locally/gated, do not mark release. A implements authority dependency design + mutation tests. B prepares three host plans and six-arm control-review evidence without editing authority code. C prepares actual browser route/fixture matrix and concise operator walkthrough. Parent first obtains real delegation smoke evidence; if backend unavailable execute sequentially instead of claiming subagents.
Wednesday Dec 9: A lands final versioned authority implementation and tests; B/C deliver independent fixtures/GUI fixes. Parent integrates, reruns all DI including final arm guard, freezes relevant source, obtains one explicit refresh authorization, reuses exact scope from prior manifest. Refresh at most once after code settles. Verify old version refusal and 3+1 authority entry outcomes. If closure cannot be proven, leave authority refused and report blocker; no broad hash bypass or repeated refresh loop.
Thursday Dec 10: parent and C run three public journeys (not internal _prepare), fix real interaction defects without modifying geometry dependency closure unless required. Verify explicit selection/legacy/main-lobe options, exact plan bytes, control/child hashes, per-arm check and ready_to_save=false until route admitted; generation invalidation, stale plan, unknown op, CAD refusal, unsupported remesh, rapid navigation and keyboard/mobile. If authority-affecting source changes, stop and document new owner decision; do not claim old index valid. Optional B native session only with owner GO and applicable gate adjudication; first parent/zero-dose parity, then changed arms. Do not hold Friday demo hostage to optional native.
Friday Dec 11: no new feature work. Re-run full DI plus wider integration tests after last patch; browser proof and evidence inventory, exact job/history invariance, current source/static identity. Adjudicate all 14 rows of G3; preserve open human review, latency and full baseline as applicable. Owner explicitly chooses limited local preview release or continued private candidate; no automatic production deployment/push. If native stretch passed, demonstrate one transaction-safe approved save and per-arm mesh check with evidence. Otherwise leave disabled and write exact next native task. Present walkthrough, short list of remaining gates, and next product roadmap wave.

## 6. Copy-ready worker A prompt (authority and index)
You own S01 in the canonical checkout. Read sprint sections 2-4, DI 06/07/09 and latest evidence. Parent allocates operators.py/index_build.py and dependency-capture seam/tests after overlap check. Existing authority_identity hashes all package Python sources. Replace with versioned, deterministic dependency-scoped identity obtained in clean process on actual supported authority route. Include seed/config/brief, Python binary/version, distribution/version and native/resource inputs, relevant geometry/generator/record/sensitivity/config/catalog/validation dependencies and lazy/dynamic imports. Do not rely on sys.modules alone: prove dependency coverage or conservatively include/reject unknown dependencies, including new modules, runtime code and registration effects; avoid unrelated imports from web/GUI. Keep authority table identity, manifest digest, snapshot bytes, seed gate and path checks strict. Capture per-authority source manifest with deterministic relative paths/content hashes and verify on reuse; missing files, changed dependencies, unknown schema, incomplete capture or unavailable environment refuse. Include test for addition of a dependency, geometry edit, config/brief/version drift, GUI or unrelated route edit, legacy v1 authority refusal and repeated clean capture determinism. Exercise actual geometry authority route CPU-only without mesh; no publication or refresh. Return exact commands/results, changed paths, dependency audit and limitations. If capture can't safely distinguish imports, report and preserve fail-closed behavior rather than trade correctness for convenience.

## 7. Copy-ready worker B prompt (scientific and plan validation)
You own S02 and nonblocking S10; no writes to A or C files. Parent assigns exact tests/evidence files; read DI science rulebook and WP3 review packet, DI5 provenance handoff, recent scratch and exact pilot artifacts. Verify plan eligibility, distinct treatment identities, parent control and held constants; test duplicate/inert/out-of-box, wrong source, changed operator/goal and malformed recovery manifests. Do not treat old scratch plans as admitted. Prepare actual pilot selections and explicit refusal list for parent browser check. FAV001 lip warns upstream; don't force run. Review historical pair provenance; only named human may sign control acceptance. Recover effective brief identities only from captured settings, not guesses or rewritten archives. Report separate eligibility for forward acoustic prediction, local sensitivity, controlled delta; don't train or run solver. S10 is nonblocking and may be deferred to next week. Native S08 is separate owner authorization, not included in this prompt. Return evidence, tests and exact outstanding gates.

## 8. Copy-ready worker C prompt (user journey and GUI)
You own S03 and S06 browser harness/GUI as parent assigns: explorer_di.js, scoped render/browser tests, only agreed explorer.js/css hunks; parent owns shared server and launchpad. Read DI 05/06/07/09, latest browser scripts and December 6 continuation. Reuse existing UI; no second workflow or design-system rewrite. On private candidate exercise Find -> selected horn -> Improve/History -> explicit target -> investigation -> public plan -> Preview -> Check experiment configurations. Keep exact goal and generation, raw JSON digest, warnings and preview-only status. Explicitly omit unsupported remesh only at user's choice. Test compare, six-item tray, recipe card member navigation, stale generation, CAD/missing, unknown operator, malformed response, rapid navigation, keyboard, 390/1440 and themes. No real save or jobs. Before fresh authority use fixtures and truthful refusal; after parent refresh repeat on all three exact pilots. Record real requests/statuses, actual plan/config identities, screenshots and no unintended POST/jobs. Refusal does not count as successful full pilot. No GUI auto run. Return exact outputs and operator walkthrough.

## 9. Friday acceptance checklist / report template
Required before claiming core target complete:
- [ ] verified local checkpoint and owner-scoped diff preserved; new docs registered on authorized commit
- [ ] authority version/dependency regression tests pass, unrelated GUI edit does not invalidate, geometry edit does
- [ ] one explicitly authorized bounded refresh, exact 19 runs/four keys, three valid current-source records and CAD refusal
- [ ] all three public journeys from Improve to configuration check completed on pinned archive; actual plans and digests, not scratch bypass
- [ ] parent and child identity, neutral geometry, warning/refusal, control and treatment params, exact brief and size-policy checks
- [ ] no auto save/run, jobs and historical artifact inventories unchanged within audited scope
- [ ] final DI and wider targeted test outputs plus JS/browser evidence after last change
- [ ] visible provisional status; G3 14-point adjudication, no promotion of unreviewed precedents or failed retrieval
- [ ] one documented walkthrough and remaining gate/owner decisions
Stretch: [ ] authorized native parent/neutral and changed mesh proof; [ ] eligible public save and explicit approval/transaction/lineage tests; [ ] real approved save and per-arm CLI dry-run, no solve.
Report CORE COMPLETE / PARTIAL with failed items, then STRETCH COMPLETE / HELD, then G3 PASS / HOLD or explicit owner limited-scope decision. Do not use generic "done." If only two of three host public paths pass, report 2/3, not pass. No change to historic scientific thresholds. Preserve 239/54 previous scope distinctions.

## 10. Owner decision packet (request once, separately scoped)
Before S00: local commit only, no push. Before S05: one 19-run/four-key refresh after fingerprint passes. Before S08: exact host/arm CPU native mesh permission, no BEM/GPU. Before S09: explicit approved experiment save and release gate decision. Friday: local preview-only limited scope vs full G3; timing criterion amendment only if owner explicitly makes it, not implied by deprioritization. Deployment/push require distinct permission. If no GO, continue unrelated offline work and return a truthful held capability. No need to authorize GPU or machine learning this week.

## 11. Parent kickoff prompt
Act as the HornFab DI sprint integrator. Read this file in full, the product roadmap Wave 0 and the controlling DI documents. Reground in actual HEAD and dirty ownership, create the single task ledger, request only scoped owner decisions needed, and execute S00-S07 in dependency order. Delegate A/B/C on disjoint files or execute sequentially if backend unavailable. Do not write another plan. Friday Dec 11 target is a demonstrably usable preview/config-check workflow with exact receipts, not all DI research completed. Native/save stretch only when separately approved. Preserve G3 HOLD if any acceptance requirement remains. Reuse existing code and scripts; no broad redesign, fleet rebuild or unrelated work. Report exact tests, public browser outcomes, blockers and next task after each checkpoint. Parent owns Git/authority publication/approval and stops feature expansion Friday. No automatic jobs or production restart.
