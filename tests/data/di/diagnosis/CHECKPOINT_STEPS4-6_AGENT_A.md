# Agent A — final checkpoint (steps 4-7: mechanisms verification, evidence, recommend, plan)

Date: 2026-12-03. Status: steps 4-7 complete; **stopped** per the brief. The step-3 checkpoint is
in `CHECKPOINT_STEP3_AGENT_A.md` (same directory).

## Files changed (Agent A ownership only)

1. `hornlab_search/design_intelligence/mechanisms.py` — the rulebook table with verified links
   only (30 kept links carried with per-link stance; 6 dropped links removed, never softened),
   plus the shared `NOT_COUNTED_CODES` tuple.
2. `hornlab_search/design_intelligence/evidence.py` — the five-source union (`evidence_for`
   with the frozen signature plus a `with_packet` gate; `attach` fills hypotheses in place,
   applies the abstain rule and the rulebook ordering), tri-state applicability, copied review
   status, packet advisory labelling, bounded packet/claims/sha caches.
3. `hornlab_search/design_intelligence/recommend.py` — `investigations` per 02 section 6:
   verify_first, collect_data, geometry investigations through the parent-bound callables, the
   lexicographic ranking key, the omitted list, template `why` sentences, `no_supported_action`.
4. `hornlab_search/design_intelligence/plan.py` — `build_plan` (+ `to_markdown`, `to_s8_spec`):
   arms, held-constant, measurement with adverse metrics, acceptance, the parent-mandated verify
   wording, budget from the run's search.ndjson timings, route gaps, provenance without git,
   dose validation, `approval.granted` false, `launch` constant.
5. `tests/test_di_evidence.py` (11 tests), `tests/test_di_recommend_plan.py` (14 tests).
6. `tests/data/di/diagnosis/mechanisms_verification.md` — one line per candidate link.
7. `tests/test_di_diagnose.py` — two assertions updated for the now-attached evidence and the
   abstain rule; the measured-value comment for the loading deficit.

No other file was touched (verified via `git status --porcelain`: the other modified
`design_intelligence` files belong to the parent and Agent B lanes).

## Test commands and real terminal output

Environment: `OMP/OPENBLAS/MKL/NUMEXPR/VECLIB_NUM_THREADS=1`; `.venv\Scripts\python.exe`;
counts from junitxml (pytest's `-q` summary does not print here — HANDOFF_01 deviation 6).

```
.venv\Scripts\python.exe -m pytest tests/test_di_diagnose.py tests/test_di_evidence.py tests/test_di_recommend_plan.py tests/test_di_contracts.py tests/test_di_service_api.py -q -p no:cacheprovider --junitxml=...
  -> JUNIT: {'tests': '112', 'failures': '0', 'errors': '0', 'skipped': '0', 'time': '12.387'}
.venv\Scripts\python.exe -m pytest tests/test_di_*.py + tests/test_explorer.py (all ten DI/Explorer files)
  -> JUNIT: {'tests': '266', 'failures': '0', 'errors': '0', 'skipped': '0', 'time': '27.826'}
```

Breakdown: diagnose 39, evidence 11, recommend/plan 14 (own files); contracts 35, service API 13,
lineage + operators + precedents + census (Agent B) and explorer 94 (unchanged lanes) all pass.

## Mechanisms verification summary

`mechanisms_verification.md`: **31 kept / 6 dropped** across the 37 candidate links of the
rulebook table (02 section 2). Dropped: KH-006 (v11 CD-term identity, not wall angle), KH-009
from WALL_ANGLE (construction-sign claim; its own Limit disclaims beamwidth), KH-024 from
WAIST_POSITION (width relation, not position), the duplicate KH-031 contrary in FLARE_LOADING
(scope enforced by the applicability tri-state), KH-013 from MOUNTING (radiator taxonomy, not
mounting), and the verify-tier-agreement contrary in NUMERICAL (needs the companion index, not
verifiable read-only this session). Kept links carry their verified stance: 23 supports,
5 context/limiting (KH-015, KH-043@position, KH-009@waist-width, KH-016, KH-027), 3 contradicts
(KH-001, KH-028, the termination-overlay negative control). Every kept claim was read through
`research.literature.load_claims` plus the raw files for KH-006/KH-009/KH-013, the three family
cards, `FAMILY_LAWS.md` section 4 and the termination-overlay README.

## Blind-set decision (restated as instructed)

The predeclared blind retrieval floor FAILED (parent's single run on the 20 withheld cases:
required-id recall@5 = 0.1714 vs the 0.80 floor, 1 forbidden-id leak). The set is burned; nothing
was tuned on it and it was never read. Consequences implemented: exact claim ids and family
cards are the PRIMARY evidence source (verified links only); the research packet is SECONDARY and
advisory — every packet-derived item carries `advisory: true`, the packet layer runs only for
findings that drive interventions (observed, counted codes), the packet is never attached to
`MECH_UNKNOWN`, and no new threshold or confidence percentage exists anywhere. The capabilities
endpoint (parent) carries the failed-floor label; the GUI will label evidence advisory.

## Plan wording check (the parent's exact command)

```
rg -n -i "healthy|good|fix|best|guaranteed|optimal|confidence" hornlab_search/design_intelligence/{plan,recommend,evidence}.py
  -> no output; exit code 1 (no matches)
```

The generated verify wording is `"control + the arm that moves most, separate approval"`
(`plan._VERIFY_TEXT`); `approval.granted` stays `False` and `launch` stays
`"never_from_this_object"` (both enforced by `contracts.make_plan`).

## Live integration probe (read-only, CPU only; GEN 20261202T041828Z-9eea76d0b9)

Through the parent's real `refs` + `service.improve` (diagnose -> evidence -> recommend with the
real operators catalog and the precedents closure; no index build, no GPU):

- FAV-001, selection goal: evidence attached per mechanism (MOUNTING 6 items, MOUTH_APERTURE
  5 + 1 contrary incl. KH-001, FLARE_LOADING 5 + 1, TERMINATION 6-8 items with the negative
  control on the contrary side); recommend reaches the geometry gate (MOUTH_APERTURE roles) and
  the REAL catalog answers `authority: not_computed` for every knob (no companion index this
  session — D-11), so all operators are listed under `omitted` with
  "authority not in the companion index" and the response is `no_supported_action`. Typed and
  correct for the no-index state.
- Screen-tier FREEFORM horn: verify_first first, two collect_data items (band support), no
  geometry items (the host has no design.json; the catalog returns nothing).
- `service.plan` on a synthetic geometry investigation builds the DTO, markdown and S8 spec; on
  the live FAV-001 state there is no geometry investigation, so no plan (typed).

Measured timings (cold first call per horn): FAV-001 improve 3.79-4.0 s; the screen horn 0.68 s;
identical repeat 0.0005 s (service cache). Budget note for the parent: the 01 section 2 budget
(`<= 3 s cold`) is exceeded on the first call per horn with 2 observed counted findings, by (a)
the advisory packet layer (each `literature.query` re-reads the corpus, ~0.75 s per finding, not
my file to cache) and (b) Agent B's cold host build in `operators_for` (~1.9 s, cached
afterwards). Within my ownership I already: scoped the packet to intervention-driving findings,
kept the packet off `MECH_UNKNOWN`, added bounded packet/claims/sha caches (warm evidence call
0.178 s -> and repeat calls after that are cache hits). Residual options are cross-lane (a
packet-side cache in the research lane, or dropping the advisory layer entirely) — flagged, not
actioned.

## Open cases

1. The cold-call budget overrun above (cross-lane: packet re-read cost + operators host build).
   Warm/repeat calls are within budget via the service cache.
2. `evidence_for`'s frozen signature carries only `family` on the horn side, so claims that
   DECLARE a mounting or a non-ideal source scope stay `unknown` (never upgraded). If the parent
   wants the `applies` tier reachable for those, extend the signature with a horn-context
   parameter (mounting class from the row's `size.scope`, source class from the recorded
   conventions) — recorded as a request, not improvised.
3. The family-component joins rest on recorded bases only (OSSE<->osse, R-OSSE<->*rosse*,
   ath_reference exact, DIRECTIONAL_SCULPT<->directional_*/rx_inspired*/sculpted_rosse* via the
   directional_sculpt_rx card and the claims' own "directional-sculpt v2 kernel" statements);
   FREEFORM and '?' stay unknown (generic grid family). A recorded registry mapping from archive
   family codes to generator KINDs would tighten this — cross-lane request.
4. `to_s8_spec` emits `config: null` for the six experiment roles: configs are materialized by
   the offline card tool, never by DI. If the owner wants parent sources pre-identified, that is
   DI4 preview territory.
5. The plan's `provenance.code.package_git_sha` is `null` with a note: git is never called on the
   DI path (01 section 1), so the illustrative example's git sha cannot be produced there.
