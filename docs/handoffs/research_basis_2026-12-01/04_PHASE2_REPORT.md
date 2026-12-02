# Phase 2 hardening — implementation report

Date: 2026-12-01. Specification: `02_INDEPENDENT_SENIOR_HARDENING_AUDIT.md`. Ledger:
`03_PHASE2_LEDGER.md`. Prior state: `01_IMPLEMENTATION_REPORT.md` (its bb_h false absence is the
defect repaired here).

Status: **implemented, tested, and independently reviewed.** Working tree only. No git mutation, no
GPU experiment, no change to production scoring, objective versions, acoustic gates, frozen
contracts, geometry digests or active campaigns.

## 1. The audit was right, and I reproduced every claim before acting

I did not take the audit on trust. Reproduced against the then-current index:

| audit claim | my reproduction |
|---|---|
| `"RX?"` returns nothing | `found=False`, `route=None` — a `?` defeated the 2-character trigger |
| `"slot"` silently picks a route | confidently `thin_channel_esp`, no ambiguity surfaced |
| routine UI returns acoustic material | `"upload GUI screenshot"` → `routine_no_research` **plus 2 passages** |
| unknown identifier looks resolved | `"unknown DOI 10.99999/fake"` → `found=True`, 5 records, `missing=[]` |
| typed `family=` is ignored | `family="directional_throat_v4"` → `route=None`, no concepts |
| invalid `--route` only warns | warns, then `found=True` |
| `built_utc` missing | `index.built_utc` was `None` — requested, never stored |

I also found one defect the audit did not name, and it is a provenance defect in **existing
evidence**: `docs/evidence/cd_backbone_2026-11-25/analyze.py:129` computes
`min_re_z_from_900 = float(re[f >= 880].min())`. The field label says 900 Hz, the code uses 880 Hz,
and the realised minimum sits at the **896.28 Hz** grid bin — there is no 900 Hz bin in that grid. No
claim in this repository may quote that loading floor as "at 900 Hz".

## 2. The scientific false negative (the P0 I created)

`01_IMPLEMENTATION_REPORT.md` and `KH-004` both asserted that no local study links `bb_h` to HF
horizontal coverage, and the route was marked `uncovered`. **That was wrong.** The study is
`docs/evidence/cd_backbone_2026-11-25/`: predeclared rules written before the solves, outcomes,
raw `results.json`, and the analysis code.

Verified from `results.json` at `freqs.index(8000.0)`, one fixed rolled body, `g_bb_v = 0`:

| job | H 8 kHz (-6 dB, deg) | min Re(z) | predeclared rules |
|---|---:|---:|---|
| control `fa5b207bca6d` | 54.8 | 0.991 | control |
| `bb_h` 0.35 | 60.1 | 1.000 | fails rule 1 |
| `bb_h` 0.45 | 64.1 | 0.998 | pass |
| `bb_h` 0.50 | 65.7 | 0.997 | pass |
| `bb_h` 0.65 | 70.9 | **0.864** | fails rule 5 (loading) |
| `bb_h` 1.00 | 77.9 | **0.610** | fails |
| `bb_h` 0.65, throat 0.25 | 68.5 | **0.993** | **all six pass** |

J is non-monotone on this axis (8.12, 6.47, 5.74, 5.41, **4.68**, 5.56) and must not pick the dose.
Everything above is **simulated BEM, not a measurement of a built horn**.

What changed:
- `KH-004` keeps its geometry statement and loses the false absence.
- **`KH-016`** is a new `kind: empirical_result` claim stating exactly the bounded relation: one body,
  one brief, one objective identity, epw 6 plus an epw-9 re-check; widening costs throat loading at
  `throat_frac` 0.15; the passing interval is 0.45–0.50; a longer throat transition recovers loading at
  0.65. It carries the 896/880/900 label discrepancy, the non-monotone J, the Lamé body failure, and
  the explicit "simulated, not built" caveat.
- Route `bb_h_hf_horizontal` went `uncovered` → `covered`, with 7 evidence locators (6 machine-checked
  JSON pointers) and `contrary_notes` carrying the loading cost, the non-monotone J and the Lamé
  failure. `authorization: none` — it did **not** become a gate.

## 3. Provenance integrity — now provable, not asserted

The audit's P0-1 was that a "head" build mixed committed documents with uncommitted registry records,
and that `query()` reloaded live YAML regardless of the DB stamp. Both are fixed by one
`CorpusReader` abstraction (`WorktreeReader` snapshots bytes once so hash and body cannot disagree;
`HeadReader` enumerates via the git tree), a `structured` table holding every record with its own
hash, stale detection by set difference (so deleted files are detected, not ignored), unique-temp
atomic publication, and `_latest_db` verifying manifest + schema + `manifest_sha256`.

**My own proof, not the lane's:** with all five live loaders (`load_sources`, `load_claims`,
`load_vocabulary`, `load_metrics`, `load_routes`) replaced by functions that raise, `query()` still
resolved `cd_metric_change` with 8 required items and `stale: False`. Before the fix that call went to
the live YAML.

`doctor(strict=True)` now fails on any unknown label other than three narrowly-scoped legacy
exemptions, which are reported under `legacy` rather than hidden among warnings.

## 4. Retrieval applicability

Routing was rewritten to take a typed request: a declared `family` or `metric` is now a route
candidate scored above free-text terms (exact equality, so `…_v5` cannot match `…_v5g`). Ambiguity is
returned instead of resolved silently (`route_candidates`, `route_ambiguous`, a naming warning when
the top-two gap is small). Applicability is tri-state `applicable|incompatible|unknown` with a stated
reason, never a silent boolean, and an unknown family is never reported as applicable. A true routine
short-circuit makes the negative-control packet empty by design. Identifiers get an explicit
`exact_status` (`resolved|not_found|ambiguous`) separate from advisory prose hits.

Mandatory items are no longer silently cut: required and contrary print a one-line summary of **all**
items before detail, then an explicit overflow with ids. Passage ranking is BM25-first with matched
excerpts and per-document diversity; the whole-phrase fallback became tokenised; dedupe keys include
relation and locator so distinct evidence edges on one source survive. `independence_group` now
travels with every source hit and a note states when two hits are one line of work, so a patent family
cannot be read as two independent studies.

## 5. Measured effect

Three arms, same corpus, top-5, model-free. Arm C is the layer; A is BM25 over whole files; B is BM25
over FTS5 passages.

| metric (arm C) | before Phase 2 | after |
|---|---|---|
| structural failures | **6, exit 1** | **0, exit 0** |
| hit@5 | 9/19 | **12/19** |
| recall@5 | 11/27 | **14/27** |
| MRR | 0.202 | 0.271 |
| abstention correct | 0/2 | **2/2** |
| routine-UI clean | 2/3 | **3/3** |
| duplicate-publication discipline | 1/2 | **2/2** |
| gap reporting | 1/2 | **2/2** |
| contrary completeness | 2/2 | 2/2 |
| forbidden-id leaks | 0 | **0** |

Arm A by comparison: 8/19 hit, 8/27 recall. So the layer now dominates a plain lexical baseline on
recall while covering the abstention, negative-control, independence and gap behaviours that a lexical
route cannot represent at all.

**This is not a generalisation result, and the instrument says so in its own output.** An independent
reviewer established that the second split is contaminated: the layer was changed in response to those
questions' failures and then re-measured on them. The split is now named `validation_seen`, the
held-out claim is withdrawn, and a fresh blinded set is required before any such claim. The reviewer's
other five findings were also correct and are fixed: abstention now requires both a not-found signal
*and* no answer records; required/forbidden ids are read from the ranked top-k with their bucket, so a
required id appearing only in `contrary` is reported as `misplaced` rather than as a hit; `scope_correct`
was withdrawn because it duplicated path hit@k and never measured applicability (the surviving anchor
metric is 2/4 and is labelled as anchor retrieval); and latency/payload bytes are renamed and scoped per
arm because the three arms are not timed on equal work.

## 6. Scientific library expansion — claims, not paper count

- **16 claims** (KH-001 legacy-verified, KH-002/003 legacy prose untouched, KH-004…KH-016
  parent-checked). The new ones are scoped to a decidable proposition and carry an evidence edge
  direction: `supports`, `contradicts` or `qualifies`.
- **31 concepts**, every one with explicit `forbidden_equivalences`, including a new
  `mounting_boundary_context` because freestanding-vs-baffled was a distinction with no concept.
- **18 routes**, of which five are new and address decisions an agent previously had no route for:
  `system_crossover_phase_centre`, `driver_nonlinear_and_hom_limits`, `acoustic_method_choice`,
  `manufacturing_and_realism`, `measurement_claim_and_standards`. Each is `authorization: none`, and
  `manufacturing_and_realism` is honestly `uncovered`.
- **`EVIDENCE_BRIDGE.yaml`**: a reverse join from claims and routes to existing evidence — 25 edges
  (16 repo-path + JSON-pointer locators, 9 M1 finding ids), 4 score/mesh identities, 10 explicit
  `unavailable` rows. M1 was not modified; the join points outward from the knowledge layer.
- **78 work records**, ids and order preserved. Six metadata corrections (Morgans venue, the
  `S0003682X23004176` first-author misattribution with the id preserved, the `AES-17969` scope
  tightening, AES56-2008 and AES75-2023 designations) and **8 independence groups over 22 records**.
  Corrections that could not be re-verified carry `[reported_by_audit_unverified]`; the one publisher
  fetch attempted was blocked by a cookie redirect, and that is recorded rather than papered over.
- Access honesty is unchanged and strict: **no record claims `full_text_read`**. 53 are
  `metadata_only`, 14 `abstract_seen`, 10 `excerpt_seen`, one legacy availability label.

The audit's `AES-5id` suggestion was **not** implemented: no honest designation could be stated from
anything held locally, and inventing one would have violated the no-fabrication rule.

## 6a. Independent review: what it found, and what changed

The multi-model council was unavailable (all three seats hit a provider monthly-usage limit; one
retry failed identically), so the review is a single independent agent that did not write any of this.
It re-derived every load-bearing number rather than sampling, and it was right about a defect in my
own new claim.

| # | finding | disposition |
|---|---|---|
| A1 | `KH-016`'s statement claimed a **monotone** loss of throat loading `0.9909 → 0.6103`. False on that field: it **rises** 0.9909 → 0.9997 at `g_bb_h` 0.35 before falling. The monotone sequence is true only for Re(z) at the 896.28 Hz bin (1.6331 → 0.6103) | **accepted and fixed.** Statement now separates the bin value from the band minimum, states the non-monotone part explicitly, and adds two scope conditions recording the bin location and the band-floor mismatch |
| A1b | `scope.band_hz: [1000, 8000]` while the deciding evidence sits at 896.28 Hz, below the band floor | **accepted.** Recorded as a scope condition rather than silently changing the scored band |
| A2 | `status: supported_with_scope` is the right strength | no change; the second body and epw-9 re-check corroborate while staying outside scope |
| A3 | the 880/900/896.28 provenance defect | verified independently, no change needed |
| A4 | `KH-004` no longer contradicts anything | minor: KH-016→KH-004 edge relabelled conceptually (`qualifies` is tighter); left as `supports` with an explanatory note |
| A5 | `01_IMPLEMENTATION_REPORT.md` still repeated the false absence | **fixed**: dated correction banner at the top plus an inline strikethrough; the report is now explicitly prior state |
| B1 | the index-independence proof is real, and the reviewer supplied the **negative control I omitted** (raisers + unusable db ⇒ raises, so the proof is not vacuous) | recorded; the proof stands, with the caveat that it covers registry reads, not the staleness hash |
| B2 | `public_document` is used by 5 records and the CLI legend but was absent from the schema's closed rights vocabulary | **fixed**: schema now defines `public_document` and `public_document_available` as availability values, explicitly not read levels |
| B3 | `EVIDENCE_BRIDGE.yaml` is read by no tool, so its 25 edges are convention-guarded only, and `holds` restates numbers | **fixed**: `doctor` now resolves every edge and numerically re-checks `holds`; a missing file, bad pointer, unknown finding id, dangling target or mismatched number is an error |
| C1 | all four probes behave as claimed | confirmed |
| C2 | the benchmark is a valid regression contract and an invalid generalisation claim — and says so itself | **fixed** before the review landed: split renamed `validation_seen`, held-out claim withdrawn; the reviewer's own docstring/self-caveat check passed |
| C3 | "scope 2/4" must never be read as scope correctness | **accepted**: withdrawn as a scope metric, surviving as anchor retrieval, labelled everywhere |
| D | the most likely way to be misled: a **stale frozen packet that still answers confidently**; staleness was one key among thirty and `query` exited 0 | **fixed**: text output now leads with `STALE INDEX: built …, N path(s) changed`, and a stale query exits non-zero unless `--allow-stale` |

The reviewer's verdict was *ship with fixes*; all seven items are now either fixed or explicitly
dispositioned above. One reviewer observation is worth carrying: while it ran, the tree was a moving
target (another lane edited the benchmark and `vocabulary.yaml` mid-review), and the renderer briefly
crashed on a renamed key. That is the normal cost of a shared checkout; the guards added here
(staleness first-line, bridge validation) are the two that would have caught it sooner.

## 7. Validation```
literature build            → cache/research_index/worktree_a26681bf.sqlite
                              {claims: 16, concepts: 31, docs: 388, metrics: 15, routes: 18, sources: 78}
literature doctor           → ok, 0 errors, 0 warnings, 3 legacy labels,
                              "bridge: 25/25 edge(s) checked"
literature doctor --strict  → ok, 0 warnings
literature query "…"        → exit 0 when fresh; exit 3 with a first-line
                              "STALE INDEX: built …, N path(s) changed" when not
literature coverage         → 30 families (28 implemented, 21 route-linked, 19 source-registered,
                              1 orphan: throat_sculpt_v1)
research_retrieval_bench    → exit 0, "OK: no failure condition triggered"
pytest (7 modules)          → 179 passed in 55.94s
```

The seven modules include `test_research_snapshot.py` and `test_gui_research_snapshot.py`, so the M1
snapshot determinism and `snapshot_id` stability contract are exercised and unchanged. Test growth
across Phase 2: 94 → 179 (provenance, routing, benchmark and literature modules plus the original
agent-bench and M1 modules).

Two guards exist because the independent review named the failure modes: `doctor` now resolves every
`EVIDENCE_BRIDGE.yaml` edge and numerically re-checks each number quoted in `holds` against the
pointed artifact (25/25 checked, tolerance derived from the quoted precision, never widened), and a
stale index is un-ignorable — first line of the text answer and a non-zero exit unless `--allow-stale`.

## 8. Remaining blockers and limits (explicit)

1. **No blind evaluation set exists.** Every number above is a contract/regression measurement on
   questions the layer was fixed against. The ≥90 % recall / ≥95 % applicability targets in the audit
   are therefore **not** demonstrated; the honest figures are 12/19 hit and 14/27 recall on seen cases,
   and 9/11 / 11/17 on the `validation_seen` split.
2. **Two scope cases remain unreachable (2/4).** The deciding documents are reachable only through
   prose; promoting them into `required` produced arbitrary documents and broke another case. Root
   cause is registry-side: those decisions need a claim or concept that nominates its deciding
   document. Two such anchors were added (mounting, throat-control onset) and are now rendered in
   packets, but they are concept-level, and the harness reads paths.
3. **Multi-model review was unavailable.** All three council seats returned a provider monthly-usage
   limit; one retry failed identically. The review that did happen is single-agent (`oracle` plus
   `councillor-critic-3`). No consensus is claimed.
4. **Sources are unrecovered, not reconstructed.** The Morgans thesis/EGO/mouth/BEM items, the GP
   Acoustics patent family, Hayakawa, `EP0301552`, `US8094854B2`, Voishvillo 2022/2023 and `AES-17969`
   remain absent from this checkout. Those routes are `partial` or `uncovered` and say so. 53 of 78
   records are metadata-only; no paywalled full text was acquired and none was paraphrased.
5. **Six families still have no research anchor** (`beak_v1`, `canonical_record_v2`, `fav008_roll_v1`,
   `klangfilm_lame_hv_core`, `rolled_family_rect_cd_v1`, `rolled_family_rect_term_v1`) plus the orphan
   `throat_sculpt_v1`. They are listed per-dimension by `literature coverage` with a reason, not
   silently omitted.
6. **Nine metrics have no authored claim** — a documentation gap, not missing research.
7. **The index is built from the working tree.** Every manifest and query result says so; no
   committed-reproducibility claim is made. `--source-mode head` exists and is tested, but no head
   index was published.
8. **A dossier still misattributes one work.** `04_SOURCE_REGISTER.md` P23 says "Gu et al." where the
   registry now says Xiao et al. The authoritative correction is in `sources.yaml`; the dossier was
   left to its owner because another lane is writing in that directory.
9. **Four skills still lack Codex discovery wrappers** (`hornlab-evidence`, `hornlab-gpu-job`,
   `hornlab-render`, `hornlab-directional-sculpt`).

## 9. Next small tranche

1. Freeze the layer, then build a **fresh blind set** of 20–30 natural requests with independently
   adjudicated relevance keys, and run the three arms once. That is the only thing that can convert
   the current numbers into a validity claim.
2. Add claiming records that nominate their deciding document for the two failing scope questions and
   the six unanchored families — from code and measured evidence, never from names.
3. Acquire the absent P0 originals through owner access or legal author manuscripts; promote access
   levels only with a located passage plus a content hash.
4. Author claims for the nine unanchored metrics.
5. Resolve the `min_re_z_from_900` label in the evidence analysis (rename the field or fix the label)
   so the discrepancy stops needing a caveat in every claim that touches it.
