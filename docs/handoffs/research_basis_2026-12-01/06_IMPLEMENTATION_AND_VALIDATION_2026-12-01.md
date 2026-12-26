# Research basis Phase 3 — implementation and validation (2026-12-01)

> **Finished, kept as history.** Search over the research notes. Advice only, it failed its own test. Status checked 2026-12-26: [register](../README.md).

Parent-integrator report. This is an execution record, not another plan. Supersedes the
planning-only `05_SENIOR_COMPLETION_HANDOFF_2026-12-01.md` for what was actually done.

## 0. State at freeze

- Started at HEAD `cebf605b`, branch `hornfab-all-2026-11-18`, 338 dirty paths. Concurrent lanes
  committed `372cb59d`, `82fd3249`, `f0d039c2`, `9f564a7e` and `4adc0af1` during the tranche; HEAD at
  validation was `4adc0af1`. My baseline measurements were re-taken after each move.
- Frozen candidate hashes: `docs/handoffs/research_basis_2026-12-01/candidate_freeze_2026-12-01.json`.
- Ownership: KH-017..031, `sources.yaml` and `vocabulary.yaml` are HF16k-lane-owned and were **read
  only**; corrections were appended to `NOTES_FOR_SENIOR.md`, not overwritten. KH-032..040 were
  reserved to the coverage lane. Three writer lanes max; no writer touched another's files.
- No git mutation by this integrator. No GPU, no paid model, no production scoring/gate/geometry,
  frozen contract or campaign change. No embeddings, database, GUI or M1 schema change.

## 1. What was implemented

### WP1 — evidence bridge is first-class retrieval

`hornlab_search/research/literature.py` (+~1350/−167): split `_bridge_load` and per-edge checkers;
typed v2 edge validation (exact JSON pointer / M1 finding / M1 cell; value at declared precision;
unit; frequency index anchored to the artifact's own `freqs`; LF-normalised or raw artifact SHA256;
declared identity compared to what the artifact exposes; `stale`/`unavailable` status; optional
`legacy.holds` textual check). `query()` now returns `bridge_edges`, `derived_corrections` and
`readiness`; markdown renders a mandatory `## Evidence bridge` block (all edge ids one-line, then
bounded detail and id-only overflow) and never drops them at `--limit 1`. CLI `--require-ready`
exits **4** when the packet is not certifiable (after existing exit 2 unknown-route and 3 stale).

**Production typed edges added by the integrator (additive; no legacy edge or sentence changed):**
six v2 edges on `docs/knowledge/EVIDENCE_BRIDGE.yaml` (schema bumped to `hornfab-evidence-bridge-v2`)
pin the decisive KH-016 numbers to exact cells, their 8000 Hz grid index, units, the LF-normalised
artifact hash `3d21e029…` and the declared mesh/score/source identity: control H 54.8392°, bb_h 0.50
65.6654°, bb_h 1.00 77.9024°, and loading minima 0.9928 / 0.8638 / 0.6103. The two loading failures
are explicitly `contradicts`. Their old sentences survive under `legacy.holds`.

`docs/knowledge/derived/DERIVED_CORRECTIONS.yaml` records `min_re_z_from_900`: scan floor `f >= 880`,
realised bin **896.28 Hz**, label says 900 Hz, computed at `analyze.py:129`, with the LF hash. Immutable
`docs/evidence/**` was not edited; the historical field name remains in claims and packets.

A reproducible crash was found in fresh-tree validation and fixed at the render boundary:
`review: {by: parent, on: 2026-12-01, …}` is parsed by YAML 1.1 with boolean key `True`, so
`json.dumps(sort_keys=True)` raised `TypeError: '<' not supported between 'bool' and 'str'`.
`_packet_jsonable()` coerces non-string keys only when rendering; corpus and index bytes are untouched.

### WP2 / WP4 — sources, families and metrics

- Primary research legally acquired: Morgans 2005 PhD thesis chapters 1–4 and 5–8 (DSpace MD5s
  `28fbd7ff…`/`ed0c395c…` verified) and the 2007 ICSV14 BEM/source-superposition paper. Binaries and
  extracted text live in an ignored `sources/` directory. `docs/research/source_acquisition_2026-12-01/
  SOURCE_ACQUISITION.md` records URL, identity, SHA256/MD5, rights, availability, access level and
  reviewed sections. It also verifies the EGO venue correction (*Optimization and Engineering*,
  DOI 10.1007/s11081-007-9029-8) and the source-superposition **near-field** caveat from primary
  metadata. Salford (403 Cloudflare) and RWTH (JS-only landing) remained inaccessible; no paywall
  was paid or shared.
- Nine claims KH-032..040 authored from code and measured evidence only; each has a decidable
  proposition, scope and forbidden inferences. The lane corrected its own brief: beak/fav008/terminal
  have **unanalysed solved runs**, not "no solve", and says so. `metrics.yaml` 15 → 34 linkage-only
  rows with code anchors; 15 remain declared unanchored gaps rather than being fabricated.
- Science verification of KH-017..031 found the KH-018 prose error is deeper than the handoff said:
  the shipped WP16 RHS is the `J₀(2.4048 r/r₀)` Dirichlet surrogate (~0.6967 overlap with the true
  (0,1) mode), not the eigenfunction; `J₀(0)=1`, radial node at `r/R≈0.6276`. Eleven further scope/
  number corrections and two `sources.yaml` defects were appended for the owning lane. The five
  "dropped" refs were already present; nothing was restored or overwritten.

### WP3 / WP5 — independent blind evaluation

`tests/agent_bench/research_blind_v1.{yaml,qrels.json,README.md}` was authored by an evaluator that
did not write the layer: 38 natural questions (14 pilot-unseen, 24 confirmatory; 11 mechanical / 27
human-adjudicated), hash-pinned (`eda31762…` / `4e28ea12…`), all required paths inside the declared
corpus and verified to exist, no KH-017..040 untracked claim as a key. `tools/agent/research_retrieval_bench.py`
gains `--cases`, `--split`, a durable pilot re-run guard, hash gates, `per_case_failures[]`, split in
the header and Wilson intervals. The 30-case regression set is unchanged.

## 2. Exact validation results

```
doctor (after typed edges)   → ok; 31/31 edges checked (6 typed ok, 25 legacy textual,
                                24 legacy ok, 1 derived correction); 0 errors, 0 warnings
doctor --strict              → "strict": true, "warnings": []
pytest (9 research modules)  → 210 passed, exit 0, -p no:cacheprovider (BLAS caps set); 46 in the literature module
link check (docs/knowledge + docs/research) → checked 131 relative links; broken=0; exit 0
fresh HEAD archive extract    → 7081 files; build --source-mode head ok; pinned query ok
fresh-tree --json query       → no crash after _packet_jsonable fix
query --require-ready --limit 1 → exit 4; certifiable=false; 7 contradictory-edge blockers,
                                  23 bridge edges and 1 derived correction in the packet
default 30-case regression    → exit 0; arm C 11/19 hit, 13/27 recall, 2/2 abstention
opencode debug skill          → hornlab-find / hornlab-typology-research discoverable; 12/12 wrappers
```

`git archive HEAD | tar -x` through PowerShell's native pipe corrupts the tar; use
`git archive -o <file> HEAD` then `tar -xf <file> -C <dir>`.

### Blind benchmark (single run, no tuning before or after)

Command: `research_retrieval_bench.py --cases tests/agent_bench/research_blind_v1.yaml --split all --json`
→ **exit 1** (failure condition triggered). Output:
`docs/handoffs/research_basis_2026-12-01/blind_benchmark_v1_run.json`.

| arm | hit@5 | recall@5 | precision@5 | MRR |
|---|---:|---:|---:|---:|
| rg_skill (whole-file lexical) | 23/32 (0.719) | 27/51 (0.529) | 27/160 | 0.501 |
| bm25_passage | 19/32 (0.594) | 26/51 (0.510) | 26/160 | 0.432 |
| **exact_route_evidence (layer)** | **6/32 (0.188)** | **7/51 (0.137)** | 7/160 | 0.151 |

Required-source recall@5 **13/16 = 0.8125** (Wilson95 0.570–0.934), **below** the predeclared 0.90
floor → harness reports "no pass claim". Applicability (0.95 floor) was **not mechanically scored**:
27 cases are human-adjudicated. Layer strengths did hold: contrary completeness 2/2, out-of-corpus
2/2, gap reported 28/36; one forbidden source id was presented by the layer (1/2). 83 per-case
failures: 68 missing_path, 8 gap_not_reported, 4 out_of_corpus_not_flagged, 2 missing_required_id,
1 forbidden_id_presented.

Diagnostic (read-only, not a fix): the unseen phrasing "The loading field is called
min_re_z_from_900. Which frequency does the failing dose's minimum actually sit at…" misroutes to
`cd_metric_change`, so KH-016 never reaches top-5 even though the derived correction is rendered.
Two direct spot checks confirm the split: "What does the p65 source bracket establish above 10.7 kHz?"
also misroutes (`internal_reflection_crossover`), while "How should a horn and woofer crossover be
calibrated for phase centre?" correctly selects `system_crossover_phase_centre` and returns an honest
`partial` coverage note (raw vs masked ripple, empty `admissible_rows`, LR4/polarity/delay-only scope).
This is the seen-question/unseen-question generalisation gap the earlier reports warned about. The
pilot re-run guard now marks the set used; **no tuning was performed and none may be claimed blind**.

## 3. Honest status

- **Structurally complete**: bridge consumed by query, typed assertions verified, sources/families/
  metrics mapped with explicit gaps, docs/skills/portability validated, M1 and production untouched.
- **Scientifically not yet certified**: the blind set fails the predeclared recall floor and the
  layer is materially worse than a plain lexical baseline on unseen engineering questions. It is
  usable as an advisory index with explicit gaps, but it is **not** yet demonstrably dependable for
  grounded engineering decisions by another agent. Do not promote it to a release gate.
- Unresolved science: the HF16k RHS surrogate question (rerun at 3.8317?) is a solver-lane decision;
  near-field limits of source superposition; four claims rest on unanalysed solved runs; 15 metric
  rows and several families remain honest gaps; Salford/RWTH full texts remain unrecovered.
- No embeddings, database or GUI was added; none is demonstrated necessary. The next legitimate step
  is a **new** independently authored blind set after a routing fix, never a re-run of this one.

## 4. Independent review and disposition

An independent reviewer that did not write the layer verified all nine frozen hashes, re-derived the
six typed cells to four decimals, confirmed the M1 reverse join is read-only and that the LF hash is
the basis recorded by M1 itself, checked packet non-truncation at `--limit 1`, spot-checked the new
claims and metric rows against code, and confirmed the blind keys are hash-pinned and outside the
corpus. Verdict: **SHIP-WITH-LIMITATIONS** — the bridge/typed-checker/acquisition layer is real and
hash-honest, but "complete" is **structurally true only** because the blind retrieval result fails
its own floor and loses to `rg`.

Disposition of its ranked defects (all fixed, no blind-set re-run):

1. HIGH — blind generalisation failure: accepted, cannot be fixed by tuning a burned set; recorded
   above and left as the release blocker.
2. MODERATE — checker did not reconcile a pointer's trailing array index with `frequency_index`;
   a pointer to cell 16 could assert 8 kHz falsely. Fixed in `literature.py` with
   `bridge_frequency_index_mismatch` and a regression test (pointer index must equal the measure's
   index). All six shipped edges were already internally consistent.
3. MODERATE — KH-037's cited `literature.py:3001-3005` was wrong; corrected to `:3973-3974` and
   `:4014-4027` in both the evidence edge and the body.
4. MINOR — KH-040 omitted `metric_composite_v1` from the closed six-item `PROPOSAL_POLICIES`;
   corrected to `:55-56` with all six items. KH-039's "unfbaffled" typo corrected.

Post-fix re-validation: focused literature tests 46 passed; all nine research modules **210 passed,
exit 0**; `doctor` 31/31 edges (6 typed OK), 0 errors/warnings; `doctor --strict` clean; 131 links,
0 broken. The reviewer's remaining minor observations (one legacy edge without a numeric assertion,
cosmetic bool-key rendering difference between frozen/live paths) are recorded, not silently changed.
The reviewer explicitly refused to certify any claim that the blind run improves retrieval, any
"certifiable" KH-016 packet (contradictory edges block readiness by design), or the KH-037 citation
as originally written; all three are now consistent with that refusal.
