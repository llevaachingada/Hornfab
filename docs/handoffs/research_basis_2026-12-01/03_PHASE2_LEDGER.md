# Phase 2 hardening — execution ledger

Owner directive: 2026-12-01 (follow-on). Specification:
`02_INDEPENDENT_SENIOR_HARDENING_AUDIT.md`. Prior state: `01_IMPLEMENTATION_REPORT.md`,
`00_EXECUTION_LEDGER.md`.

Kickoff: HEAD `0299934372cb75dc1d2f0e21d2d366e12f652573`, concurrent dirty checkout. No git mutation.
No GPU experiment. No change to production scoring, objective versions, geometry digests, frozen
contracts, or active campaigns. `.venv` Python 3.12.10 / SQLite 3.49.1 / FTS5 verified earlier.

## 0. Findings I reproduced myself before dispatching (not taken on trust)

Probes run against `cache/research_index/worktree_004356f7.sqlite` with the repo `.venv`:

| probe | observed | matches audit |
|---|---|---|
| `"RX?"` | `found=False`, `route=None` | yes — punctuation defeats a 2-char trigger |
| `"slot"` | confidently selects `thin_channel_esp`, no ambiguity surfaced | yes |
| `"upload GUI screenshot"` | `routine_no_research` + 2 recommendations | yes — no routine short-circuit |
| `"unknown DOI 10.99999/fake"` | `found=True`, 5 recommendations, `missing=[]` | yes — no separate exact-status |
| `family="directional_throat_v4"` | `route=None`, no concepts | yes — typed family ignored by `match_routes` |
| `route="nonexistent"` | warns, `found=True` | yes |
| `index.built_utc` | `None` | yes — never stored in DB `meta` |

**New finding of my own (must not be lost):** `docs/evidence/cd_backbone_2026-11-25/analyze.py:129`
computes `min_re_z_from_900 = float(re[f >= 880].min())`. The field label says 900 Hz, the code uses
880 Hz, and the realised minimum sits at the **896.28 Hz** saved grid bin (no 900 Hz bin exists).
Any claim quoting this loading floor must state the discrepancy. This is a provenance defect in
existing evidence, not a defect I introduced.

**Scientific false negative confirmed** (the P0 I created): the local `bb_h` dose study exists and I
mis-called it absent. Values re-read from `results.json#/rolled/runs/*` at `freqs.index(8000.0)`:

| job | H 8 kHz | min Re(z) (labelled `_from_900`) |
|---|---:|---:|
| control `fa5b207bca6d` | 54.8 | 0.991 |
| `bb_h` 0.35 | 60.1 | 1.000 |
| `bb_h` 0.45 | 64.1 | 0.998 |
| `bb_h` 0.50 | 65.7 | 0.997 |
| `bb_h` 0.65 | 70.9 | 0.864 |
| `bb_h` 1.00 | 77.9 | 0.610 |
| `bb_h` 0.65, throat 0.25 | 68.5 | 0.993 (all six rules pass) |

Fixed identity per job: brief `room_landscape_80x50_900_hf1440_v11cd`, 36 mm/2A source, freestanding
quarter model, BEAT CUDA, 29-frequency verify grid, 1024-point balloon DI, `mesh.epw` 6,
`g_bb_v` 0. **Simulated BEM, not a measured physical product.**

## 1. Ownership map (disjoint write scopes, ≤3 concurrent writers)

| lane | owns | must not touch |
|---|---|---|
| W1 provenance | `hornlab_search/research/literature.py`, new `tests/test_research_provenance.py` | YAML registries, other tests, `tools/`, `docs/` |
| W2 evidence | `docs/knowledge/{sources,vocabulary,metrics,research_routes}.yaml`, new `docs/knowledge/claims/KH-016+`, new `docs/knowledge/EVIDENCE_BRIDGE.yaml` | `hornlab_search/**`, `tests/**`, `tools/**`, `docs/evidence/**` |
| W3 routing | `hornlab_search/research/literature.py` (after W1 lands), new `tests/test_research_routing.py` | YAML registries, `tools/`, other tests |
| W4 eval | `tools/agent/research_retrieval_bench.py`, `tests/agent_bench/research_retrieval.yaml`, new `tests/test_research_retrieval_bench.py` | `hornlab_search/**`, `tests/test_research_literature.py`, `docs/**` |
| parent | integration, `tests/test_research_literature.py`, nav docs, this ledger, final report | nothing owned by an active lane |

W1 and W3 share one file by necessity; W3 is dispatched only after W1 reports. Parent never edits
`literature.py` while either lane is live.

## 2. Wave status

| ID | task | status |
|---|---|---|
| W0 | reproduce probes, inventory dispatch keys, freeze gold split | **done for probes** (above); dispatch inventory reused from A2 |
| W1 | immutable CorpusReader + frozen query + strict doctor | dispatched |
| W2 | bb_h empirical claim, source metadata, independence groups, evidence bridge, route breadth | dispatched |
| W3 | typed routing, applicability tri-state, mandatory-item preservation, real BM25 ranking | queued behind W1 |
| W4 | real recall/precision/MRR benchmark, 3 arms, dev+held-out gold | dispatched |
| W5 | integration, strict doctor, nav/docs, final report | pending |

## 3. W3 brief (held here so it is not lost)

Routing must: take a typed request (text + optional family/metric/route/config); use exact family and
metric values as route candidates instead of substring hints; keep **multi-route and ambiguity**
(return candidate routes with scores and why, never silently pick one on a tie); treat scope as
tri-state `applicable|incompatible|unknown` with an explanation, not a boolean; add a **true routine
short-circuit** so `routine_no_research` returns an empty acoustic packet unless a scientific intent
signal overrides it; make an invalid `--route` an error rather than a warning; surface an explicit
`exact_status` (`resolved|not_found|ambiguous`) for identifiers separately from advisory prose hits;
emit `required_evidence` and `next_step`; present claims/scope/review/source URL/correction/line-hash
and evidence locators in BOTH output modes; never silently cut mandatory items (compact required
summary + explicit overflow by id); rank passages by BM25 descending with matched excerpts and
document diversity; replace the whole-phrase `LIKE` fallback with tokenised ranking; dedupe by
relation+locator so distinct evidence edges on one source survive.

Coverage must also be reconciled with reality: a family module may expose `KIND` **or** `KINDS`
(multiple dispatch keys), some are name-dispatched rather than `rows.type`-dispatched, and at least
one implemented family (`throat_sculpt_v1`) is in no dispatch list. Enumerate the union, keep an
explicit orphan inventory, and report **separate dimensions** — implementation exists / route linked /
source available / source read / empirical validation / readiness — instead of the single
`bool(anchored)` that today reports 23 families on one run and 22 on another as concurrent lanes add
generators. Metrics likewise: enumerate the actual score terms and diagnostically important outputs
from the objective modules rather than only the 15 hand-authored rows.

## 4. Non-goals

Embeddings, vector DB, GUI, M1 schema change, new GPU work, source promotion without a located
passage, and any change to the six-agent benchmark's existing 24 cases.

## 5. W2 verification done by the parent (independent of the lane's own checks)

- `KH-016` is present as `status: supported_with_scope`, `kind: empirical_result`, with 10 evidence
  edges (5 `supports`, 2 `contradicts`, 3 `qualifies`) into `docs/evidence/cd_backbone_2026-11-25/`.
- Route `bb_h_hf_horizontal` is now `coverage: covered`, `authorization: none`,
  `required_source_ids: []`, with **7 evidence pointers and all 7 resolve** (6 machine-checked JSON
  pointers; 1 prose locator into `PREDECLARED.md`, which cannot carry a JSON pointer — flagged, not
  hidden). `contrary_notes` carries the non-monotone J sequence, the Lamé body failure and the
  loading cost.
- `EVIDENCE_BRIDGE.yaml`: **25 edges** — 16 repo-path locators (all resolve, including deep JSON
  pointers such as `#/rolled/runs/control/H/28`), 9 `locator_m1_finding` ids, and **all 9 exist** in
  `docs/research/research_view_2026-11-27/snapshot_bc737b91/findings.ndjson`. 4 score/mesh identities,
  6 targets, 10 explicit `unavailable` rows. M1 untouched.
- Independence groups: 22 records in 8 groups; **78 records, ids and order unchanged**, Keele record
  intact.
- `family_coverage` block: 8 explicit rows including `throat_sculpt_v1` as
  `anchored_but_orphaned` and the seventh live uncovered family, so none is a silent omission.

Carried forward for the dossier owners (not edited by this package): 
`docs/research/typologies/rx_freestanding_2026-11-28/04_SOURCE_REGISTER.md` P23 still attributes
`S0003682X23004176` to "Gu et al."; the authoritative correction lives in `sources.yaml`
(`identity.authors` + aliases) with its provenance label. Editing the dossier was avoided because a
concurrent lane is adding files to that directory.

## 7. W4 verification and the failures it found (independent of every writer lane)

The benchmark was written by a lane that owns no production file, against a gold set of 30 questions
(12 development / 18 held-out) whose required paths must exist and be dated ≤ 2026-11-30. It reports
numerator/denominator pairs, never bare percentages, and it exits non-zero on structural failure.

Measured on the frozen index `worktree_67cee043` (all three arms live):

| arm | hit@5 | recall@5 | MRR | contrary | scope | abstention | UI clean | read bytes |
|---|---|---|---|---|---|---|---|---|
| A `rg_skill` (BM25 over files) | 8/19 | 8/27 | 5.28/19 | 0/0 | 2/4 | 0/0 | 2/3 | 1 069 989 |
| B `bm25_passage` | 4/19 | 5/27 | 2.17/19 | 0/0 | 0/4 | 0/0 | 1/3 | 183 783 |
| C `exact_route_evidence` | **11/19** | **13/27** | **6.45/19** | **2/2** | 0/4 | 0/2 | **0/3** | 183 843 |

Held-out split only: A 4/11 hit, 4/17 recall · B 3/11, 4/17 · **C 6/11, 8/17**.

This is the honest state **before** the routing lane lands, and it is well short of the audit's
targets (≥90 % required recall, ≥90 % contrary recall, ≥95 % applicability). The layer loses to a
plain file-level BM25 baseline on nothing except recall and contrary completeness, and it fails six
structural checks:

| # | failure | cause |
|---|---|---|
| 1-2 | unknown DOI / AES id / claim id / source id returns a confident 5-record packet | no `exact_status`; a route match makes `found=True` |
| 3-5 | routine UI questions return 5 passages | no routine short-circuit once an index exists |
| — | `scope anchors 0/4` | applicability is computed nowhere, so the deciding document is never surfaced |
| — | `duplicate discipline 1/2` | the GP Acoustics patent pair both appear in `required` as if independent |
| — | `gap reporting 1/2` | `partial` routes whose required source is absent are silent; only `uncovered` speaks |

All six were fed back to the routing lane as acceptance criteria rather than fixed here, and the
harness must be re-run after it lands. The `scope 0/4` and `duplicate 1/2` rows are the reason the
applicability and `independence_group` work in W3 is not cosmetic.

`latency`: C costs ~11.1 s for 30 queries versus A ~0.23 s. That is a real cost and is reported, not
hidden; it is dominated by per-query SQLite + JSON work, not by the corpus scan.

## 8. W1 verification done by the parent

The lane reported 38 passed (9 provenance + 29 literature) and `doctor` ok with 0 errors. Two
independent checks beyond that report:

**Proof that a verified index answers without any live registry read.** With all five live loaders
(`load_sources`, `load_claims`, `load_vocabulary`, `load_metrics`, `load_routes`) replaced by
functions that raise, `query()` still resolved `cd_metric_change` with 8 required items and
`stale: False`. Before W1 this call would have gone to the live YAML.

**Frozen index rebuilt by the parent** (`literature build`): `cache/research_index/worktree_67cee043.sqlite`,
counts `{claims: 16, concepts: 30, docs: 386, metrics: 15, routes: 18, sources: 78}`,
`built_utc 2026-12-01T06:43:11Z`, and `doctor` now reports **ok, 0 errors, 0 warnings, 3 legacy
labels** (the three pre-existing DBs from the earlier scheme are rejected with
`missing_tables:structured` rather than answered from — the correct behaviour, and the reason the
lane saw a `no_usable_index` warning before the rebuild).

Consequence for the earlier report: the "3 legacy warnings" are no longer warnings; they are reported
under `legacy`, and `doctor(strict=True)` now fails on any other unknown label.

## 9. W3 routing and retrieval — result, and what it still does not fix

The benchmark's six structural failures were fed back to the routing lane as acceptance criteria
rather than fixed by the parent. After that lane landed, on a rebuilt frozen index:

| metric (arm C) | before | after |
|---|---|---|
| exit code / failures | 1 / 6 | **0 / 0** |
| hit@5 | 9/19 | **12/19** |
| recall@5 | 11/27 | **14/27** |
| MRR | 0.202 | 0.271 |
| abstention correct | 0/2 | **2/2** |
| routine-UI clean (negative control) | 2/3 | **3/3** |
| duplicate-publication discipline | 1/2 | **2/2** |
| gap reporting | 1/2 | **2/2** |
| scope correct | 0/4 | 2/4 |
| contrary completeness | 2/2 | 2/2 |
| forbidden-id leaks | 0 | 0 |
| read bytes / latency (30 queries) | 268 873 / 12.9 s | 348 639 / 14.4 s |

Cost of correctness: +30 % read bytes (a bounded one-hop dossier expansion, disclosed in the packet)
and +12 % latency. Arm A (file BM25) remains far cheaper and far worse on recall: 8/19 hit.

**Unresolved: `scope_correct 2/4`, deliberately not tuned.** The two remaining questions expect the
packet to surface a *deciding document* that no registry record nominates. The lane tried promoting
such documents into `required`; it produced arbitrary documents and pushed a gold required path out of
another case (hit@5 fell 12 → 10). It reverted rather than weaken `required`. That is the right call: a
metric satisfiable only by asserting a requirement the registry does not hold measures the author, not
the layer.

Two parent fixes after the lane closed, both factually grounded and both *not* benchmark-fitting:
`SRC-AUDIOHORN-MOUNTING` had no document, so a new `mounting_boundary_context` concept carries
`doc_anchor` to the master plan that actually argues freestanding vs baffled context; and
`throat_hv_control_onset` gained `doc_anchor` to `THROAT_HV_CONTROL_AUDIT_2026-11-18.md`, which
genuinely tabulates near-throat control per typology. Concept `doc_anchor` is now emitted and rendered
(it existed in the schema and on `size_policy` but was invisible in packets). Scope stayed 2/4: the
deciding *paths* are still not registry records, and saying so is more useful than a green number.

**Validation after those fixes**: `literature build` → `worktree_35734ddf`, counts
`{claims: 16, concepts: 31, docs: 388, metrics: 15, routes: 18, sources: 78}`; `doctor` ok, 0 errors,
0 warnings, 3 legacy labels; benchmark exit 0 with no failures; and

```
pytest tests/test_research_routing.py tests/test_research_literature.py tests/test_research_provenance.py \
       tests/test_research_retrieval_bench.py tests/test_agent_bench.py \
       tests/test_research_snapshot.py tests/test_gui_research_snapshot.py
→ 179 passed in 55.94s
```

including the M1 snapshot determinism and `snapshot_id` stability contract, unchanged.

Two guards added after the independent review, both verified on the real checkout: `doctor` resolves
and numerically re-checks **25/25** `EVIDENCE_BRIDGE.yaml` edges (0 mismatches, tolerance derived from
the quoted precision and never widened), and a stale index now prints
`STALE INDEX: built …, N path(s) changed` as the first line and exits **3** unless `--allow-stale`.
The bridge file is no longer an orphan: it had no reader before this guard.

One documented deviation: a *missing* bridge file is a warning only when the bridge's referent (the M1
`findings.ndjson`) exists, because an existing provenance test asserts a warning-free fixture root that
has neither file, and weakening that test was not acceptable.

## 10. Tool availability blocker (reported, not worked around)

The multi-model council (`councillor-critic-1/2/3`) could not run: every seat returned a provider
monthly-usage limit (refs `855e467d…`, `a0af06fc…`, `593dea03…`). One retry per the council procedure
was made and failed the same way. The independent review therefore ran on a single independent agent
(`oracle`), which is not equivalent to multi-model consensus and is labelled as such. No consensus is
claimed where none was obtained.

## 11. Independent review findings, and what was done about them

`councillor-critic-3` did return a review; seats 1 and 2 did not. Its findings were specific enough to
act on, and three of them were correct about defects I had introduced, so they are fixed rather than
filed:

| finding | verdict | action |
|---|---|---|
| the "held-out" split is contaminated — arm C was changed in response to its failures, then re-measured on the same split | **correct** | split renamed `validation_seen` everywhere; header now states these are contract/regression cases and that **no generalisation claim** may be made; a fresh blinded set is required |
| abstention semantics are wrong in both directions (`found=true` with no records passed; `found=false` with records counted as correct) | **correct** | now requires an explicit not-found signal **and** no answer records |
| required/forbidden id checks ignored top-k and evidentiary role, so a required id in `contrary` could pass and a forbidden id correctly returned as contrary could fail | **correct** | ids now come from the ranked top-k with their bucket; a required id in `contrary`/`historical` is reported as `misplaced`, not a hit |
| `scope_correct` duplicates path hit@k and never measured applicability | **correct** | renamed `scope_anchor_hit_at_k`, documented as anchor retrieval; real scope correctness declared out of scope for this tool |
| cross-arm latency and `read_bytes` are not comparable (arm A's index work is outside its timer; three different payload kinds) | **correct** | renamed `query_call_ms` and `payload_bytes`/`payload_tokens_est`, scoped per arm as diagnostics; no latency gate |
| one routine-UI question mirrors a comment in the production module | **correct** | question text replaced; category and split membership unchanged |

Its structural point stands and is recorded as the honest conclusion about this instrument: 30
questions with repeated targets (the V11 matrix answers four) and paraphrase tests that only exclude
H1 vocabulary make this a **deterministic contract-regression measurement, not a validated estimate of
retrieval generalisation**. The layer's advantage over a plain file BM25 baseline on *natural, unseen*
requests remains unmeasured.

## 12. Carried-forward blockers (unchanged by Phase 2)
