# G3 workflow checkpoint · December 5, 2026

**Release status is HOLD.** A private server running the integrated working tree supports the diagnostic walkthrough through plan download. All four DI endpoints passed their cold and warm budgets. The separate Explorer query p95 missed its regression limit. Reviewed P1 evidence, candidate publication and production deployment also remain open. The [release plan and copy-paste assignments](../../../plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md) cover those items and the later preview/save gates.

## Candidate

Base commit `755f4706d48c6a25d686e31754eeb8bf6f8f0352` on `hornfab-all-2026-11-18`, plus local changes. The optimized research selector reads index metadata to order candidates, then fully validates candidates until it finds the newest usable one. Exact-content freshness and request-local data binding remain in effect. The Improve response adds geometry-record status tied to the selected observation and design. A refused CAD record leaves supported acoustic findings intact. The GUI now overlays a precedent pair's stored H/V curves inside the investigation using the Explorer chart. The shared tray retains its six-horn limit.

The one authorized refresh completed in **54.164 s** on generation `20261202T041828Z-9eea76d0b9`, with the same 19 runs and four keys. Three admitted identities matched the current source exactly, and the fourth retained the identical `cad_body` refusal. Manifest `2928d8868883c68eb586f94f9cd50a9a36dcca4ede51902cdaf215f63523e7c0`. [Authority verification](authority_verification.json).

## 14-point adjudication

| 07 §2 | Candidate evidence | Result |
|---|---|---|
| 1. Explorer ranking | 20 paired loopback queries agreed after removal of the single dynamic latency field. Manifest bytes identical. Original Explorer tests included. [A/B samples](query_network_ab.json) | Content parity passed |
| 2. Historical files | The before/after pilot and snapshot inventory matched on sha256, size and mtime for 104 files. [Inventory](inventory.log) | Passed for the defined scope |
| 3. Read-only GET | DI tree-digest fixture and API tests included in the 559-test selection. [JUnit](integration.xml) | Passed targeted check |
| 4. Typed states | The multicell pilot returns `cad_body`, two observed acoustic findings and two incomplete coverage checks. Category 11 and the historical category-13 record refer to this same key. [Response summary](category_11_summary.json) · [pilot set](../pilot_set.json) | CAD gap fixed; keep pilot coverage limits visible |
| 5. Statement separation | Diagnosis fixtures plus real walkthrough distinguish measured findings, hypotheses and planned measurements. [Demo](demo_verification.json) | Passed tested cases |
| 6. Precedents | No compatible P1/P2 in this scope. P3/P4 are contextual. A named control and six candidate arms now have a review packet. No reviewed negative pair admitted. [Review packet](../control_review/WP3_REVIEW_PACKET_2026-12-05.md) | Open for reviewed controlled evidence |
| 7. Retrieval | Blind recall@5 6/35; one forbidden leak. Advisory status displayed and retained. [Historical evaluation](../README.md#census-and-retrieval) | Honest disclosure; reliability threshold unmet |
| 8. Plan isolation | Download matched the API, digest verified, approval false, launch policy `never_from_this_object`, jobs byte-identical. [Verification](demo_verification.json) | Passed |
| 9. Browser | Eight-step demo, 24 viewport/theme cases, keyboard and race tests, mobile layout, explicit goal and missing/stale state checks. [Matrix](browser_matrix.json) · [detail checks](additional_flows.json) | Passed on private candidate |
| 10. Pilot opens | 14/14 archived keys opened. [Matrix](browser_matrix.json) | Passed; does not cover every archive category |
| 11. Performance | All four DI routes passed. Separate search p95 was 43.508 → 58.901 ms, +35.38% vs +10% limit. [DI timings](route_summary.json) · [query A/B](query_network_ab.json) | Failed search regression |
| 12. Census | 1,143 occurrences, 1,103 usable, seven cohorts, 7,273 contextual pairs, zero compatible pairs and independent controlled parent groups. [Census](new_census.json) | Published; neither ML threshold met |
| 13. Tests | 559 selected cases, zero failures/errors/skips. Full suite retains its known red baseline. [JUnit](integration.xml) | Targeted selection passed |
| 14. Ownership | Unrelated dirty files remain in the one checkout. No staging or publication. [Integrator instructions](../../../plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md#publication-and-decisions) | Release isolation pending |

The first browser matrix found two elements styled as the primary diagnosis summary on the CAD host. Giving the capability note its own banner class preserved the diagnosis landmark and fixed the ambiguity. The complete matrix was rerun with the original assertions. [Final browser log](browser_audit.log).

At 390 px a full six-horn tray still displayed the selected pair inline and preserved all six existing entries. A missing curve produced a readable message, and closing a pending comparison preserved the next plan. The multicell browser page showed its CAD refusal beside two observed acoustic findings. [Additional comparison checks](pair_checks.json) · [replay scripts](replay.zip).

## Measured route performance

Three fresh private HTTP servers, one for each pilot, with the snapshot loaded before requests. Per route, three first requests and 20 warm requests. All 92 returned HTTP 200. The search comparison ran separately against the pre-DI server dispatcher using the same Explorer query code and pinned snapshot. The query medians were 41.717 and 41.444 ms; the candidate had two slow-tail samples at 58.901 and 69.953 ms. The cause remains unverified. [Raw DI calls](routes.jsonl) · [raw search samples](query_network_ab.json).

| DI route | Worst cold / limit, ms | Warm p95 / limit, ms |
|---|---:|---:|
| History | 131.649 / 2,000 | 104.963 / 500 |
| Improve | 1,806.749 / 3,000 | 757.143 / 1,000 |
| Precedents | 806.269 / 4,000 | 783.415 / 1,500 |
| Plan | 854.678 / 5,000 | 854.394 / 2,000 |

## Terminal evidence

```text
tests    : 559
failures : 0
errors   : 0
skipped  : 0
time     : 61.634

archive artifacts 104
changed []

Pilot 1 {'improve': True, 'precedents': True, 'plan': True}
Pilot 2 {'improve': True, 'precedents': True, 'plan': True}
Pilot 3 {'improve': True, 'precedents': True, 'plan': True}

Jobs response byte-identical
Pilots: 14 / 14
Viewport/theme cases: 24 / 24
```

Parity compared the nine outputs to the previous successful integrated pilot run. The known new Improve envelope field was checked separately. Comparison normalized manifest provenance, its derived plan ID and creation time, and verified each actual plan digest before normalization. During edits the old authority correctly abstained on the three pilots until the fresh index was available. A previous frozen corpus remains advisory. No plan acceptance or negative evidence was fabricated.

## What the user can demonstrate

A user can select an archived goal, inspect a finding, open **Earlier experiments**, click **Add both to compare**, read four stored width curves, close the details, and draft and download the plan without reopening the horn or reselecting the goal. JSON copies, screenshots and the verified plan are retained. [Operator walkthrough](../../../plan/design_intelligence_2026-12-02/09_SHIP_PLAN_AND_AGENT_PROMPTS.md#eight-step-operator-walkthrough) · [comparison screenshot](browser/g3_integrated_demo_05_compare.png) · [API captures](api/).

The existing GUI on port 8765, PID 47964 at the probe, returned `plan_post=true`, `preview_post=false` and `draft_from_plan=false`. Its Improve response lacked the new geometry status field. The integrated backend was verified on a private listener. Operations must deploy the matching source, static assets and index together. No production restart, GPU/mesh/solve, saved experiment, job launch, commit or push occurred. [Read-only production probe](production_probe.json).

