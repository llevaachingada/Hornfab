# Corrected bounded census, 2026-12-03

Generation `20261202T041828Z-9eea76d0b9`; [manifest](../perf/MANIFEST_fresh_2026-12-03.json)
`674836f00a7e50be0734058af4e22ce6ede7d24989a1691cf0be7e4d570b6498`;
[full census JSON](census_fresh_2026-12-03.json). Scope is 19 runs, not the full fleet.

| Level | Count | Meaning |
|---|---:|---|
| L0 | 1,143 | Raw scoped occurrences |
| L1 | 1,141 | Representative physical responses |
| L2 | 1,103 | Usable curves and features |
| L3 | 1,103 | L2 rows in seven convention/grid cohorts |
| L4 | 7,273 | P3 contextual neighbor candidates; no admitted P1/P2 |
| L5 | 0 | Candidates with every required compatibility check established |
| L6 | 0 | Independent compatible P1/P2 parent groups |

All 7,273 P3 candidates lack a verified matching brief SHA in the snapshot; zero at L5 means
the required compatibility is **not established**, not that every pair is physically incompatible.
Six explicit-control candidates were refused P1 promotion because the adapters do not establish
the required reviewed matched-control evidence. Their source manifests remain available; the
index currently records aggregate refusal counts rather than candidate identities. P3 remains
contextual, not causal. Neither predeclared forward nor delta ML threshold is met in this scope;
retain the deterministic case-based advisor.

Three of four requested seed-verified pilot horns produced bounded geometric-authority tables.
The fourth (`50fef832c23a`) refused because its CAD body takes a different route. The build took
48.083 seconds; [output](../perf/authority_build_fresh_2026-12-03.log).
