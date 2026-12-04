# Design Intelligence continuation checkpoint (2026-12-03)

Branch `hornfab-all-2026-11-18`, starting HEAD `aa17335d`; pinned generation
`20261202T041828Z-9eea76d0b9`. This is a continuation checkpoint, not a G3 acceptance report.
The working tree contained substantial DI and unrelated changes before this continuation.

The nine focused DI backend test modules passed with all five project thread caps. The previous
session's detailed command outputs and scientific review are in
[HANDOFF_02](../../handoffs/design_intelligence/HANDOFF_02_2026-12-03.md); that handoff predates
the current index and its 12-run count is stale.

The prior 19-run index manifest digest was `e6370d04f2c5b462a2a6fd806a3069ac0ab0911acc10e6b08bbec81ef0fda339`.
The [census](census/census.md) documents its bounded 19-run scope: L0 1,143, L1 1,141,
L2 1,103, seven cohorts, L5 7,305 and L6 one independent causal parent group. Neither DI6
threshold is met in this scope. These are not fleet-wide counts.

A fresh read-only historical-goal API check on private port 8800 returned 200 for all 14 Improve
and 14 History calls: three findings-present, eight insufficient-evidence and three no-supported-
findings. No actionable historical-goal investigation was available to exercise precedents; the
positive/negative precedent acceptance item remains open. The fresh raw results are in the local
`scratch/di_2026-12-03/api_recheck/` directory. Blind retrieval remains unvalidated: recall@5
0.1714 and one forbidden leak; do not tune against the burned test set.

DI3b now has live Improve/History wiring, a split `explorer_di.js` module, request cancellation
and generation handling. The focused GUI/Explorer run reported 97 passing tests. A Chromium
interaction probe displayed selection-goal findings at 390 px, expanded hypotheses and opened
History; the first automated sweep at the default 900 ms captured a loading state and one
transient connection error. A six-second sweep reported zero failures across Improve/History,
390/1440 and light/dark for one pilot; the GUI was still changing during that sweep, so it is
smoke evidence, not the required final acceptance. A fresh FAV-001 browser probe confirmed the
unresolved historical goal redirects to `goal=explicit`; printing the panel text then failed on
the Windows console's cp1252 encoding, so the fallback's full interaction still needs review.
Local reports are under `scratch/di_2026-12-03/browser_check/` and
`browser_recheck/`.

G3 remains open pending the complete three-pilot and 14-screenshot browser checks, seven-step demo,
performance comparison and acceptance matrix. Do not represent historical v10/v11 goals as
resolved or this scoped census as a full-fleet result. No GPU solve was started in this continuation.

## Original-plan continuation

The [Design Neighborhoods addendum](../../plan/design_intelligence_2026-12-02/08_DESIGN_NEIGHBORHOODS_INTEGRATION.md)
is acknowledged: its gallery, calibration and provenance additions follow G3 and do not replace
or relax the original DI milestone. The DI2 descriptor interface was already implemented before
this checkpoint; any versioned extension is deferred to the post-G3 work described there.

The next continuation found that the original index did not persist geometric authority: its
tests had populated an in-memory cache and a fresh server could not offer a geometry plan. The
builder now accepts an explicit bounded list of authority keys and persists the measurements
with source, environment, seed, snapshot and manifest checks; missing or stale results abstain.
Dependency versions and the interpreter are pinned, but in-place changes to an installed
dependency without a version change are not detected. The Improve cache also now validates and
keys diagnostic options, and the CLI separates selection-goal fields from diagnosis options.
The quick-detail GUI handler's accidental DI mount was removed. Focused DI and Explorer tests
completed with exit 0 after these changes; full regression and G3 remain open.

The bounded authority build completed in 51.329 s on the same 19-run scope. Its [manifest](perf/MANIFEST_authority_2026-12-03.json)
has digest `fa8555136803c2b3ae095b08a9fb6182f92d72d03d94fe02f3abcf765f998c63`; the
[build output](perf/authority_build_2026-12-03.log) and [new scoped census](census/census_authority_2026-12-03.json)
are recorded. Three requested pilot horns produced tables; the fourth, `50fef832c23a`, refused
because its CAD body uses a different route. A fresh CLI process returned three actionable
registered-knob investigations for [FAV-001 with the documented selection goal](api/01_4140768780f0__improve_selection_authority.json).
This establishes neither a successful matched-precedent demo nor acoustic effect. The census
markdown above describes the preceding index build; its scope and dataset counts remain bounded.

**Review finding and correction:** the earlier P3 builder grouped descriptor records even when
their grid and convention fields were absent, and precedent DTOs marked compatibility fields true
without checking them. The corrected builder attaches the snapshot metadata and requires known,
matching family, convention and grid. The new [manifest](perf/MANIFEST_corrected_2026-12-03.json)
is `f010ee984ca55b089713d42b75bb5260517c34cf5d9fbc7d64a47f3148c99eda`; its [census](census/census_corrected_2026-12-03.json)
reports L4/L5 7,279 candidates (6 P1, 0 P2, 7,273 P3), and L6 remains one independent causal
parent group. Earlier P3 counts and the earlier precedent/plan demo are superseded. The rebuild
took 46.979 seconds; three authority tables were available and the same CAD host refused.
The corrected live workflow and its compatibility displays still require verification.

The subsequent P1/L5 review supersedes the immediately preceding census: the [final bounded
census](census/census_final_2026-12-03.md) records L4 7,273 contextual P3 candidates, L5 0 and
L6 0. The snapshot does not establish matching brief identity for those candidates; this is
unknown, not proof of incompatibility. Six explicit-control candidates are refused P1 promotion
until reviewed matched-control evidence is established. The final focused run has [289 tests,
zero failures, errors or skips](focused_tests_2026-12-03.xml). A corrected live selection-goal
browser workflow reached P4 analogies, Compare and a downloaded plan; no causal precedent or
historical v11 goal was demonstrated. A fresh final-index browser check returned 200 for Improve,
precedents and plan, displayed 10 P4 analogies with `not_measured` outcomes and accurately marked
the first verify/screen comparison's incompatible fields. Compare displayed both curves and the
plan downloaded with no browser errors. [Improve](api/fav001_final_improve.json),
[precedents](api/fav001_final_precedents.json), [plan](api/fav001_final_plan.json). The downloaded
plan matched the API response; recomputing `contracts.digest(plan, _extra_exempt=("plan_digest",))`
gave the recorded `fb250d43ca7001211afd74ea45dfdf71cdfe22845facb446add29232856e9dd3`;
`approval.granted` was false. This is a selection-goal workflow, not the required historical-goal
and matched-controlled-precedent milestone demo.

The milestone's historical-goal blocker is concrete: `targets/scoring_view.py` explicitly supports
objective versions 1 through 9, while the three seed-valid favorite pilots use v11 and therefore
return `unresolved`. The controlling plan assigns scoring-view changes to the scoring lane; no
alternate brief parser or invented tolerance was added here. A scoring-lane extension must derive
and test v10/v11 display truth against the actual versioned scorer before that demo can claim the
historical target. Separately, P1 promotion needs a reviewed matched-control evidence contract;
the existing explicit-control adapters alone do not establish it. These two limitations are not
fixed by the selection-goal/P4 demonstration.

Performance remains a failed/open gate. In three isolated fresh servers (all five thread caps),
the first FAV-001 selection Improve after capabilities readiness took 31.31, 31.11 and 31.14 s,
above the 3 s cold target. Warm p95 was 110.5 ms for FAV Improve, 117.3 ms for FAV History,
472.77 ms for its precedents and 192.85 ms for its plan; see [raw samples](perf/perf_final_2026-12-03.jsonl).
These are not independent cold measurements for every route and pilot. A comparable pre-DI
Explorer query baseline was not captured, so the +10% regression criterion is not established.

The research-freshness review found that cross-request claim, packet and Improve caches lacked a
complete source-revision key. DI now shares claims and each finding's packet within a request and
does not reuse those unverified evidence results across requests. With that change, a limited
isolated check measured 2.886 s and 4.695 s for two warm repeats; that is not a p95, but both
exceed the 1 s target. The earlier warm cached timings above describe superseded code. A safe
revision-keyed cache needs a separately reviewed design and measured validation. The final
[focused test output](focused_fresh_tests_2026-12-03.xml) is 291 passed, zero failures, errors or
skips. The [current bounded index and census](census/census_final_2026-12-03.md) were rebuilt
after the source change; fresh CLI Improve exposed two dose-supported FAV investigations.

A fresh-server browser smoke after that rebuild returned 200 for Improve, precedents and plan,
showed ten P4 analogies with unmeasured outcomes and the verify/screen mismatch, drew both
Compare curves, and downloaded the plan with no console or page errors. Current evidence:
[Improve](api/fav001_fresh_improve.json), [precedents](api/fav001_fresh_precedents.json),
[plan](api/fav001_fresh_plan.json). The downloaded plan matches the response; recomputed digest
`55f9837c0148e789a7914fbdfbb7bd3a7740343ce439f61a576684a6904041e4` matches its stored digest,
and approval remains false. This smoke does not complete the prescribed historical-goal demo.
