# DI5–DI8 development checkpoint — 2026-12-05

Scope: owner directed continuation of DI5, DI6, DI7, DI8 as GUI-first development. Existing G3 release HOLD remains. No authorization for index refresh, mesh builds, GPU, jobs, restart or publishing.

## DI5
- Added pinned POST /api/explorer/di/experiment-check, delegating to existing Launchpad build_experiment, re-admitting the plan and materializing only scratch configurations. No save route added or capability promoted.
- Improve plan view now conditionally exposes Check experiment configurations, uses exact raw plan JSON, and displays each arm's identity, validation checks, warnings, YAML and approval digest. Refusal leaves the draft intact; no implicit save or launch. Fixture GUI checks passed; real historical plan request refused stale_plan / unknown_investigation, correctly retaining source authority. No successful live DI5 UI check or actual published arm set yet.

## DI6
- GET /api/explorer/di/model-readiness displays the existing published generation-scoped census and explicitly disables model output. Missing matching census typed unavailable; no retraining, index refresh, model promotion or fleet inference. Existing scoped census reports L2=1103, L6=0, seven cohorts, both thresholds unmet (19 runs). It is historical evidence, not new validation.

## DI7
- See DI7_PILOT_PROPOSAL_2026-12-05.md for exact three candidate refs, observed primary bands, measured archived verify timings, proposed matched controls and equal-budget DI/random/CMA methods, adverse metrics, noise and resource prerequisites. Distinct runs do not establish independent lineage. Draft only; no preregistration or authorization. Proposed 21 screen attempts + up to 12 verify, calibration separate; small CMA budget must be checked for feasibility. Peak VRAM absent for these parents. No solve.

## DI8 (retrospective presentation subset, not prospective QD)
- New design_intelligence/atlas.py and /api/explorer/di/atlas use existing exhaustive rank engine once through private optional callback in explorer/query.py; legacy query does not import atlas or do additional computation by default. Pinned generation and existing filters/rank, two W/H/D axes, 25/50/100/200 mm bins, 24×24 display, missing/outside/unmeasured accounting, actual leading observation and method counts in each occupied cell. No acoustic/geometry equivalence or inferred optimizer superiority. Empty means no eligible ranked observation in cell.
- Explorer Discover observed designs panel, clickable occupied cells, accessible dropdown, exact horn-page link and existing Compare tray, DI6 published evidence panel. Separate from default result ranking and DN approximate grouping. No new CMA-ME/MAE emitters, descriptor policy, S8 composition or acquisitions.
- Real pinned API: width≤500 height≤300 sorted by width -> 11013 ranked, 42 occupied width/height cells at 50 mm. Real browser with same size limits, 700–8000 Hz H70–90/V40–60 corridor ranking by demonstrated share (not requiring every bin meet the goal) -> 5912 ranked, 38 occupied width/height 50 mm cells; 126 occupied depth/height 25 mm cells. Same jobs, zero POSTs/page errors. Desktop and mobile screenshots captured; no subjective design review claimed.

## Evidence / tests
Scratch: scratch/di_wave1_f5eb2a254360428aaa2c46005b80328c/
- di568_tests.xml/log/exit.txt: 143 targeted tests passed, 0 failed/errors/skips. Includes atlas independent ranking oracle, page invariance, unchanged source bytes, axes and refusal tests, existing Explorer/DI API, DI6 census and DI5 transaction tests.
- Subsequent node tests/explorer_improve.mjs: 57 render calls, 17 render functions, 0 fetches; DI5 setup HTML gating, warnings, escape assertions passed. JS syntax checked.
- di8_probe.log, di8_real_atlas.json, di8_smoke.log/exit.txt, di8_atlas_desktop.png and di8_atlas_mobile.png; browser pass. Private read-only server rejects every POST.
- di5_check_refusal.log: actual archived plan correctly refused.
- di7_candidate_findings.json, di7_candidate_findings.log: actual selection-goal findings.
- Whole-tree git diff --check flags pre-existing/concurrent NOTES_FOR_SENIOR.md line 2569 trailing whitespace; not altered by this increment. Scoped checks for our changes separately. Production listener PID 47964 unchanged.

## Next
1. Source changes invalidate exact indexed geometric authority. Obtain explicit bounded refresh authorization after source work settles, then re-admit current plans. Do not weaken cache identity. Complete DI4 runnable route and DI5 save UI only after authority/route accepted. Resolve optional remesh route and controlled-arm provenance adapter; final DI5 real save and CLI dry-run require separate mesh authorization.
2. DI6 remains ineligible in scope; maintain deterministic case-based advisor, expand evidence only with explicit approved scope; no predictive overlay.
3. DI7 finalize and execute only after owner reviews independent parents, fresh matched plans, calibration, resource budget and authorization. No automatic job.
4. DI8 next: acoustic descriptor atlas only with supported consistent band/convention, membership inspection, and separate DN1–3 calibration for representative grouping. New QD emitters and S8 combination research remain evidence-gated. Do not reinterpret physical bins as neighborhoods.
5. G3 remains HOLD, no stage/commit/push, no production restart.
