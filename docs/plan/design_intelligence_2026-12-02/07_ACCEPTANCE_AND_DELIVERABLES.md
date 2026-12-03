# 07 - Acceptance, demo script and deliverables

## 1. First-milestone demo script (gate G3; CPU only, real archived horns)

Run on the parent's private GUI server (D-12) in a real browser. One screenshot per step into
`docs/evidence/design_intelligence_<date>/browser/demo_NN_<step>.png`, and the matching API JSON into `api/`.
Use pilot category 1 (FAV-001) or 2 unless they lack findings; record which horn was used and why.

| Step | Do | Must be visible | Evidence |
|---|---|---|---|
| 1. Find and open | Explorer search (guided or form) that returns the horn; open its card | horn page, Overview tab unchanged, generation pinned in the URL | screenshot, the URL |
| 2. Identify the target | Improve tab; goal "What this horn was optimised for" | brief name, band, H/V corridor (total angle), distance, objective version, width basis; the note that it is the horn's own brief | screenshot; `improve.json` `goal` block |
| 3. Diagnose | read findings | at least one `observed` finding with bins and support, or a typed "not enough data" with the exact reason; caveats; checks run of possible | screenshot; `improve.json` `diagnosis` |
| 4. Precedents | expand "Earlier experiments" on the top geometry investigation | grade labels, at least one row moving away or too small to tell if any exists (else the census explains why none), compatibility ticks | screenshot; `precedents.json` |
| 5. Compare | "Add both to compare" on one precedent pair; open the Explorer compare tray | overlaid curves of parent and child from stored data | screenshot |
| 6. Recommend | read the investigation list | verify-first item when applicable; one specific registered knob or edit with order key, authority, route, doses, trade-offs; omitted list | screenshot |
| 7. Plan | "Draft experiment plan"; download JSON | arms with control, held-constant list, adverse metrics, acceptance margin (or unknown), budget, provenance digests, "nothing runs" | screenshot; `plan-<digest12>.json`; recompute the digest with the CLI and paste both |

Also show one counter-example horn (legacy-only or non-CD) where the Improve tab correctly refuses to diagnose a
plane or the whole horn, with the reason.

## 2. Gate G3 acceptance matrix

| # | Criterion | How to check | Pass |
|---|---|---|---|
| 1 | Existing Explorer ranking unchanged | same pinned generation and query before and after the DI hunk; `manifest` export byte-identical; `tests/test_explorer.py` count equals V-17 | [ ] |
| 2 | No historical artifact or score changed | `git status --short runs` shows nothing new outside `runs/explorer/di/`; no file under `runs/<run>/` modified (spot-check mtimes of pilot runs) | [ ] |
| 3 | GET routes write nothing | tree digest test in `tests/test_di_service_api.py` | [ ] |
| 4 | Typed missing states | pilot JSON for categories 4, 6, 11, 13, 14 show `unsupported`, `incomplete` or `not_applicable` with reasons | [ ] |
| 5 | Evaluated, predicted, hypothesis, measurement separated | no `expected` field in findings; hypotheses labelled; no prediction in any observation row | [ ] |
| 6 | Precedent honesty | mirrors and fidelity pairs absent from P1-P4; negatives shown | [ ] |
| 7 | Retrieval honesty | blind run recall@5 and leak count recorded; GUI says "advisory" if below the floor | [ ] |
| 8 | Plans are not launchable | `approval.granted = false`, fixed `launch` string, no job created during the demo (`/api/jobs` list unchanged) | [ ] |
| 9 | Browser quality | browser_check exit 0 or each failure explained; 390 and 1440; light and dark; keyboard; no console errors; race test | [ ] |
| 10 | 12-20 pilot horns opened | per-pilot table with status and timing | [ ] |
| 11 | Performance | p95 numbers recorded against 01 section 2 budgets; Explorer query regression within +10 % | [ ] |
| 12 | Census published | `census.json` and `census.md` with all funnel levels and the DI6 threshold statement | [ ] |
| 13 | Tests | all DI tests and the regression selection pass; outputs pasted; nothing skipped or loosened | [ ] |
| 14 | Ownership | `git status` shows only DI-owned files plus the single `server.py` hunk from this lane | [ ] |

## 3. Evidence README template (`docs/evidence/design_intelligence_<date>/README.md`)

```markdown
# Design Intelligence DI0-DI3 evidence (<date>)

HEAD <sha> · branch <name> · generation <GEN> · rulebook di-rules-v1 · index manifest <digest16>
CPU only. No GPU job, solve, mesh build, launch, push or historical rewrite.

## What was built
<modules and routes, one line each, with file links>

## Commands and real output
<each command, then its output in a text block; long outputs trimmed with "... N lines elided ..." markers>

## Pilot horns
| category | key | status | findings | investigations | precedents (P1/P2/P3/P4, +/-/?) | improve ms | notes |

## Demo (07 section 1)
<step table with screenshot links>

## Census headline
L0 <n> · L1 <n> · L2 <n> · L5 by relationship <...> · L6 <n> · DI6 thresholds met: <yes/no, which>

## Retrieval blind run
required-id recall@5 <x/y> · forbidden leaks <n> · verdict <advisory | validated>

## Performance
| route | cold ms | warm p50 | warm p95 | budget | ok |

## Capability and limitation matrix
<section 4 table>

## Open items
<each with owner and next step>
```

## 4. Capability and limitation matrix (fill with real results)

| Capability | Status (works / partial / unsupported) | Evidence | Known limitation |
|---|---|---|---|
| Open any pinned archived horn in Improve | | | |
| Historical goal reconstruction (v9+ profiles) | | | |
| Historical goal for pre-v9 target-mode briefs | | | tolerance often absent |
| Selection and explicit goals | | | mapping to a new brief pending universal-scoring R4 |
| Coverage findings with censoring and support | | | finite radius; legacy basis on non-feature rows |
| Detached-lobe findings (cuts) | | | balloon lobes not in snapshot arrays |
| DI slope and roughness findings | | | only with goal targets and tolerances |
| Loading deficit and onset | | | onset only for explicit goals |
| Source-limit caveat | | | needs a recorded source radius |
| Evidence retrieval with contrary items | | | advisory until the blind floor passes |
| Reverse lineage and descendants | | | depends on sidecars and warm-start records |
| P1 controlled precedents | | | only from reviewed manifests |
| P2 same-search pairs | | | rare in CMA runs; common in sweeps |
| Geometric authority and doses | | | geometric, not acoustic |
| Record-edit operators | | | preview only (termination overlay) |
| Experiment plans | | | not launchable; design hash unknown until DI4 |
| Changed-child preview (DI4) | | | |
| Experiment setups via Launchpad (DI5) | | | |
| ML forward or delta models (DI6) | | | conditional on census |

## 5. Census report template (`census/census.md`)

```markdown
# Controlled-intervention dataset census (<date>, generation <GEN>)

| Level | Count | Notes |
|---|---|---|
| L0 raw occurrences | | |
| L1 physical responses | | conflicts: n |
| L2 usable curves + features | | |
| L3 cohorts (conv_key x grid) | n cohorts | largest 5 listed below |
| L4 pairs: P1 / P2 / P3 / fidelity | | |
| L5 compatible pairs | | |
| L6 independent parent groups | | |

Per family x operator role (L5 and L6), per source motion and distance, per tier.
Largest exclusion reasons with counts.
DI6 planning thresholds: forward model <met in cohorts ...|not met>; delta model <met for roles ...|not met>.
Conclusion in one paragraph, including what data would change it.
```

## 6. Final deliverables checklist (from the assignment)

- [ ] Working code: `hornlab_search/design_intelligence/` modules, the `server.py` hunk, `explorer.js` tabs.
- [ ] Targeted regression tests: the DI test files and the regression selection, with pasted output.
- [ ] Real archived-horn examples: `pilot_set.json` and the `api/` JSON per pilot.
- [ ] Browser screenshots: the 14 named in `05` section 9 and the 7 demo steps.
- [ ] Actual terminal output: in the evidence README and RUNLOG.
- [ ] Capability and limitations matrix: section 4 filled.
- [ ] Controlled-intervention dataset census: `census/census.json` and `census.md`.
- [ ] Spec status table (spec section 12) updated with dates and evidence links.
- [ ] INDEX, CODE_MAP, CONTINUITY and ISSUES lines prepared for the integrator commit.
- [ ] NOTES entries for every stop, contract gap and cross-lane request.

## 7. Spec status table format (maintain in the spec's section 12)

| Package | State | Date | Evidence | Open items |
|---|---|---|---|---|
| DI0 | not started / in progress / gate passed / blocked | | | |

States are factual: "gate passed" only with the gate checklist ticked and evidence linked.
