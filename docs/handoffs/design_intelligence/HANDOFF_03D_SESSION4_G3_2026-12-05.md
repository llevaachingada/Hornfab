# Session 4 prerequisite checkpoint · December 5, 2026

**G3 remains open. DI4, DI5, the DI6 baseline, and GPU pilot preregistration remain gated.**
The branch is `hornfab-all-2026-11-18` at `755f4706d48c6a25d686e31754eeb8bf6f8f0352`.
This is a continuation of [the G3 handoff](HANDOFF_03C_RESUME_2026-12-05.md). See the
[capability and limitation matrix](../../evidence/design_intelligence_2026-12-02/README.md#capability-and-limitation-matrix)
and [fresh measurements](../../evidence/design_intelligence_2026-12-02/g3_session4/).

## Performance and integrity

| Route | Checkout warm p95 (ms) | Isolated prototype warm p95 (ms) | Budget (ms) |
|---|---:|---:|---:|
| History | 118.881 | 96.295 | 500 |
| Improve | **1280.047** | 870.865 | 1000 |
| Precedents | 1239.665 | 863.757 | 1500 |
| Plan | 1366.985 | 976.787 | 2000 |

Each run used the same loopback HTTP harness and pinned generation `20261202T041828Z-9eea76d0b9`.
There were 92 successful requests per run, with 20 warm samples per route across three archive
pilots. All cold-first budgets passed. The two route runs were sequential, so the observed latency
difference includes machine variability. On the checkout, only Improve still misses its warm
budget. The fresh Explorer query network A/B was within budget at +3.81% p95, with byte-identical
manifest exports and equal query payloads after removing the top-level timing field. The separate
direct dispatcher measurement was −10.73% p95. The prior +12.16% direct measurement remains on record.

The isolated prototype reused the corpus path list within one pinned request and cached successful
YAML parses by exact input text, with a bounded cache and a defensive copy of each result. The
profile attributed 0.529 s to YAML parsing, 0.423 s to corpus freshness, and 0.261 s to repeated path
listing in one instrumented Improve request. These are overlapping profile costs. The prototype
passed canonical payload parity for Improve, Precedents and Plan on all three pilots, excluding
Plan's `created_utc`. The bridge check passed same-size/same-mtime replacement, mutation isolation,
corruption and deletion. Actual terminal output follows.

```text
Pilot 1 {'improve': True, 'precedents': True, 'plan': True}
Pilot 2 {'improve': True, 'precedents': True, 'plan': True}
Pilot 3 {'improve': True, 'precedents': True, 'plan': True}
Bridge same-size/same-mtime replacement, caller mutation, corruption and deletion: PASS
..........................                                               [100%]
26 passed in 11.25s
```

The prototype lives at `scratch/di_g3_session4_2026-12-05/prototype.py` and ran only in the
dedicated benchmark and verification processes. Installing a change in the package requires
another authorized 19-run/four-key authority refresh because authority is bound to the package
source hash. The existing refresh authorization was for the previous publication. The checkout
source, companion index, and live GUI processes were left intact. The 104 prior inventory artifacts
all matched by hash and size, and `git status --short -- runs` returned no entries.

## Browser replay and remaining acceptance

The eight browser steps completed on private port 8813 with no console errors. The FAV-001 search
card opened in the pinned generation, its historical v11 goal resolved, and four stored curves
appeared in Compare. The plan download equalled the API result and its digest recomputed to
`68b4785aed99606eea8efa44ce0649e691badf509b5a5aed5e46af1a07305082`.
The plan had `approval.granted = false` and `launch = never_from_this_object`. The jobs response
was byte-identical before and after. Eight screenshots were copied and size-checked individually.
The [plan view](../../evidence/design_intelligence_2026-12-02/g3_session4/browser/g3_session4_demo_07_plan_draft.png)
and [counterexample](../../evidence/design_intelligence_2026-12-02/g3_session4/browser/g3_session4_demo_08_counterexample.png)
were visually inspected. The counterexample refuses because the source run config is missing, so
this demonstrates a missing-config refusal. The earlier 14-horn and 24-case browser matrix remains
the broader browser coverage. Matching replay API captures and raw test logs are in scratch.

The checkout selection used the pinned `.venv\Scripts\python.exe`, all five thread caps at 1,
and the offline marker filter `not slow and not gpu and not crosscheck and not native`.
The selection covered contracts, service/API, diagnosis, evidence, recommendation/plan, lineage,
operators, precedents, census, Improve GUI, Explorer, research provenance and both scoring-view
test files. `scratch/di_g3_session4_2026-12-05/targeted.xml` records the exact test IDs.

```text
.................                                                        [100%]
377 passed in 42.27s
```

| G3 criterion | Current evidence |
|---|---|
| 1. Explorer equivalence | Fresh network payload and manifest parity, +3.81% p95. |
| 2. Archive integrity | 104 artifacts match prior hash and size inventory. |
| 3. Read-only routes | Selected DI API offline tests passed. |
| 4. Typed missing states | Partial. Category 11 is absent from the pinned cohort. Historical v11 has real examples, and v10 has fixtures only. |
| 5. Statement separation | Prior six-report check and fresh visible distinction between findings and expectations. |
| 6. Precedent honesty | Partial. Contextual evidence displayed, with zero reviewed compatible pairs and no measured negative pair to demonstrate. |
| 7. Retrieval honesty | Advisory. Frozen blind recall@5 was 0.1714 with one forbidden leak. |
| 8. Plan isolation | Browser plan digest, unapproved flag, and unchanged jobs verified. |
| 9–10. Browser and pilot coverage | Fresh eight-step replay plus prior 24-case matrix and 14 archived opens. |
| 11. Route performance | Improve still exceeds budget on the checkout. All four warm measurements passed in one isolated prototype run. |
| 12. Census | Published for 19 runs. No compatible pair or independent controlled parent group. |
| 13. Tests | 377 targeted DI, Explorer, research and scoring tests passed. Full suite remains red at baseline. |
| 14. Ownership | Existing dirty source preserved and nothing staged. Publication still requires isolating the DI-owned changes. |

## Resume conditions

- Authorize a fresh bounded authority refresh after an integration patch and its tests are ready.
  Rerun route timings and representative browser flows against the integrated source and refreshed
  index. The prototype timings are experimental evidence only.
- Supply or approve a bounded search scope for real category-11 and legacy validation artifacts,
  and reviewed matched-control manifests with explicit control identities and setup provenance.
  Contextual neighbors cannot establish those relationships.
- The [bounded census](../../evidence/design_intelligence_2026-12-02/census/census_final_2026-12-03.md)
  still falls below both DI6 thresholds. The forward gate needs 300 comparable responses from at
  least 10 independent runs and two campaigns within one cohort. The delta gate needs at least 20
  independent compatible parent groups for one operator role, with zero currently admitted.

No commit or push, refresh, mesh build, solve, experiment save, job launch, or GUI restart took
place in this checkpoint. The final lane close-out and any GPU pilot decision follow G3 and DI4/DI5.
