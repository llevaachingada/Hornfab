# DI RUNLOG - 2026-12-02 (Session 1: M0 + DI0)

- Role: DI parent orchestrator (Session 1). Branch `hornfab-all-2026-11-18`, HEAD `0834d152a8fbbd19f8217ba5160b5d499d03a672`.
- Interpreter `.venv\Scripts\python.exe`; thread caps set in every terminal.
- Live GPU night in progress (not ours, not touched): `horn6h_2026-12-02`, job `fav008_v1_size5_interior`, GPU lock HELD by pid 7956 since 2026-12-02T20:46:17. CPU lane lock free. `runs/.locks/test_runner_full.lock` absent.

## M0 - publish the planning package

```
git rev-parse HEAD; git branch --show-current; git status --short
0834d152a8fbbd19f8217ba5160b5d499d03a672
hornfab-all-2026-11-18
(dirty set = other lanes: gui/server.py, gui/static/*.js hw_*, data_hw*, FAVORITES.yaml,
tests/gui_hw_lifecycle.mjs + untracked HW/queue/typology files; recorded, not touched)
```

**DEVIATION (recorded, not improvised):** the planning package is ALREADY published as commit
`0834d152` "docs(explorer): publish design intelligence and six-hour discovery handoffs"
(2026-12-02 20:39, pushed; branch in sync 0/0 with origin). `git show --stat 0834d152` contains:
the nine-file package `docs/plan/design_intelligence_2026-12-02/` (9 files), the spec
`HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md` (142 lines), `docs/INDEX.md` +3,
`docs/CODE_MAP.md` +3, `docs/CONTINUITY.md` +7, `docs/ISSUES.md` +6, `docs/ACTIVE_STATE.md` +5.
The `NOTES_FOR_SENIOR.md` hunk "## 2026-12-02 - Design Intelligence execution package written
(plan only; no code)" is present in the committed tree (NOTES working tree is clean).
Therefore Step A requires NO new commit; a duplicate publication commit would be wrong.
Nothing was implemented by that commit; DI0-DI9 remain proposed.

## Step 0.1 - baseline facts

```
git log --oneline -15
0834d152 docs(explorer): publish design intelligence and six-hour discovery handoffs
cf9c3405 feat(agents): raise explorer thinking level and harden the displayName guard
3afb4386 fix(agents): stop displayName from rejecting the project config at runtime
dc04b060 fix(explorer): close the WP2 score-identity gap and pin the evidence manifest
9f50b43f docs(handoff): correct loading-deficit mapping and cohort counts from lane A audit
fb2c8f7b docs(logs): correct integrated passed count to 6993 and confirm ribs root cause
270c4d31 feat(explorer): canonical comparison columns, ledger artifact identity and Gate 3 pilot
0eb2e2b3 docs(logs): record integrated suite result and ribs provisioning blocker
42d9f01c docs: record handoff notice correction for push gate
582d219b docs(handoff): correct CI status at publication
d90c269f docs(handoff): publish collaborator handoff with red-CI notice
d6c8baf5 test(infra): remediate December 2 suite failures and add native category
ca869f4c feat(agents): activate six HornFab specialists and five grounding skills
30066924 feat(system): woofer-matched directivity CPU evidence and research overlay
739fd18c test(fixtures): commit hash-locked minimal runs bundle for offline CI
```

- Plan-HEAD delta: the package was written against `238f8b9d`; HEAD is `0834d152` (newer). Commits
  after `238f8b9d` touching reused code (`git log 238f8b9d..HEAD -- hornlab_search/explorer
  hornlab_search/geometry hornlab_search/targets hornlab_search/research
  hornlab_search/gui/static/explorer.js hornlab_search/gui/server.py`): `270c4d31`
  (explorer comparison columns/ledger identity), `dc04b060` (WP2 score-identity patch_brief/
  brief_diff in explorer/target_profile.py), `3afb4386`/`cf9c3405` (agent config only),
  `0834d152` (docs only). The spec's "latest reconciliation" header (lines 3-10) already
  adjudicates `270c4d31`+`dc04b060`: reuse `explorer/target_profile.py::patch_brief/brief_diff`;
  do not write a second goal compiler; historical scoring view stays
  `targets/scoring_view.py::build_scoring_view`. Recorded; no decision changed.

## Step 0.2 - live server (read-only, never restarted)

```
Invoke-RestMethod http://127.0.0.1:8765/api/explorer/meta | ConvertTo-Json -Depth 3
"generation": "20261202T041828Z-9eea76d0b9",
"content_identity": "9eea76d0b9769b02d471a91d964735d87329b42cc86f97774539b5f6470de81c",
"schema": "horn_explorer_snapshot_v2",
"query_schema": "horn_explorer_query_v2", "corridor_schema": "corridor-v2",
scan_stats: tiers 1486, occurrences 65405; feature_stats: computed 0, cached 49222, status ok 49222
families: ["?", "DIRECTIONAL_SCULPT", "FREEFORM", "ICW", "OSSE", "R-OSSE", "ath_reference"]
```

- **GEN = `20261202T041828Z-9eea76d0b9`** (the same older generation named in the spec
  reconciliation; `curves_sha256=null` in that generation => DI0 must independently verify raw
  response bytes for the bounded pilot, per spec reconciliation bullet 2).

## Step 0.3 - V-01..V-24 (PASS / FAIL / DIFF, real output)

- V-01 PASS: `Test-Path hornlab_search\design_intelligence` -> `False` (no blocking collision).
- V-02 PASS: `git status --short -- hornlab_search/explorer hornlab_search/gui/static/explorer.js` -> empty.
- V-03 PASS (noted): `git diff --stat -- hornlab_search/gui/server.py` -> exactly 42 insertions
  (the HW lane's request-builder block; warning "CRLF will be replaced by LF" is pre-existing).
- V-04 PASS: app.css / index.html clean.
- V-05 PASS: S-1 on FAV-001 `4140768780f0` -> curve keys include `main_lobe_h_deg`, `re_z_throat`,
  `outside_peak_h_db` (full: bw_h_deg, bw_v_deg, di_db, di_fullsphere_db, freqs_hz, grid,
  main_lobe_h_censored, main_lobe_h_deg, main_lobe_v_censored, main_lobe_v_deg, outside_peak_h_db,
  outside_peak_v_db, re_z_throat). features: status ok, acoustic_v2.0, conv_key 04050540f2f7,
  distance_m 10.0, source_motion normal (recorded), loading_onset_hz 1351.11 valid.
- V-06 **DIFF**: `gui.data._cfg_scoring_view(runs/20261120T185832Z-verify-e5de4a)` -> None.
  Root cause verified: `targets/scoring_view.py::_SUPPORTED_VERSIONS = (1..9)`; FAV-001 is
  objective version **11** -> `build_scoring_view` returns None. A v9 run
  (`runs/20261117T190640Z-screen-643de7`) returns a full dict (coverage dict, profile dict). A v1
  run returns None (no objective block). Version census (top-level runs/): 466 v1, 7 v2, 85 v3,
  123 v4, 7 v5, 12 v6, 269 v7, 4 v9, 79 v10, 585 v11. So the historical goal is resolvable via
  `build_scoring_view` for v1-9 objective runs only; v10/v11 (664 runs) resolve to
  `status="unresolved"`. Applied decision-table row 1 (goal unresolved; no new goal compiler).
  **NOTES-worthy owner gap** (see NOTES entry below): most modern runs are v11; spec assumed the
  historical scoring view covers them. Nothing changed in scoring code (other lane's file).
- V-07 PASS: `launchpad._source` on 3 pilot keys -> each resolves a run `config.yaml` path; FAV-001
  params list starts ['grid'], OSSE keys e85cdd7c61f6 / 68001408e339 expose az_* / L_mm / a0_deg /
  a_deg / aspect_ratio etc.
- V-08 **DIFF**: `literature query ...` exit 3, index **STALE** (built 2026-12-02T03:10:46Z, 1
  path(s) changed since; packet produced with FROZEN values). Per decision table: never rebuild
  another lane's index; DI carries `research_index: stale` in capabilities and uses exact claim
  ids + family cards. Claims load (S-4): **44 claims, 2 passages? -> `(44, 2)`** (claims >= 44
  PASS, KH-001..KH-044 present).
- V-10 PASS: `record_for_design(space.seed, cfg)` -> `SurfaceRecord`, **0.108 s** (budget <= 10 s).
- V-11 **PASS with caveat**: `sensitivity.jacobian(space, cfg, seed_unit(space))` ->
  **13.458 s, 9 knobs** (PointJacobian with col_rms_mm, col_max_mm, cosines, desc, failed, keys,
  singular_values, surface, x); `sensitivity.feasible_steps(...)` -> **28.986 s**. 13.5 s < 20 s so
  D-11 default stands, but a full parent authority+feasibility evaluation costs ~42.5 s cold:
  DI3 authority must come from the companion index, not GET (01 section 2 already says index).
  Exact call sequence recorded for Agent B below.
- V-12 PASS: 52 files under runs/ contain `"warm_start"` in run.json (warm-start edges exist).
- V-13 PASS: 0 `*.explorer.json` sidecars under examples/explorer (allowed; no launchpad
  descendants yet).
- V-14 **DIFF (decides D-03/D-04)**: R2 LANDED - `curves_sha256` in explorer/build.py:452,467 and
  verified on load in explorer/query.py:130. R3/R4 NOT exposed in explorer (only v9 weighted-key
  names inside the new `explorer/target_profile.py` patch_brief module; no `load_deficit` or
  `mapping` route). Live GEN 20261202T041828Z-9eea76d0b9 predates the bind (`curves_sha256=null`,
  per meta and the spec reconciliation) -> `response_sha256` stays null for the live generation;
  D-03: diagnose.py calls the existing formula functions with an equality test; D-04: folded
  mirrors resolve to the representative with FOLDED_MIRROR, `response_sha256` null.
- V-15 PASS: no `*card*.json` / `*surrogate_validation*` artifacts found (S7/S8 not yet used; none
  expected).
- V-16 PASS: `docs/evidence/directional_campaign_2026-11-30/` contains ledger.jsonl, ledger.csv,
  descriptor_cache.json, hf_gate_v4_sweep.txt, summary.md.
- V-17 PASS (count DIFF vs plan text): 94 tests, 0 failures, 0 errors, 0 skipped, 10.3 s
  (junitxml `scratch/di_2026-12-02/v17.xml`; plan said "68 at write time" - features work grew it;
  the regression baseline is **94**). NOTE: pytest's `-q` summary line is suppressed in this
  environment (only progress dots reach stdout); counts come from junitxml. Not fixed here.
- V-18 PASS: node v26.0.0; `node --check explorer.js` syntax OK.
- V-19 PASS: browser_check.py help shows `--widths`, `--themes`, `--settle-ms`, `--timeout-ms`
  (`--widths` EXISTS; 390/1440 widths supported).
- V-20 PASS: `python -m hornlab_search.gui --help` accepts `--port`, `--no-browser` (plus
  --root/--runs/--study-root/--analysis-dir/--system-store).
- V-21 **DIFF (decides D-08)**: a recorded source radius exists where the brief records it:
  `mesh/build.py:419 source_cap_radius_mm(cfg)` -> `source_radius_mm`; `config.py:392`
  `driver.exit_radius_mm` (validated in (0,100) mm); `config.py:1445` OSSE/R-OSSE/ICW pin r0_mm to
  `driver.exit_radius_mm`; `config.py:1907` typed target carries `driver_exit_radius_mm`;
  `config.py:2139` `source.cap` explicit radius or 0.0 for auto/absent. D-08 CHANGED: use the
  recorded `driver.exit_radius_mm` / `source.cap` from the run config when present; emit
  `SOURCE_RADIUS_UNKNOWN` only when neither is recorded/it is auto/0 (never guess).
- V-22 PASS (fact confirmed): a v4-era run (`runs/20261013T053716Z-screen-d627d9`) target block has
  flat `coverage_h_deg: 75.0` / `coverage_v_deg: 45.0` and the objective weights block carries NO
  numeric coverage tolerance -> pre-v9 target-mode coverage corridors are
  `derivation="unknown"`, coverage findings `incomplete` with reason
  `no_coverage_tolerance_in_goal` (never a violation).
- V-23 PASS (absent confirmed): S-1 curve keys contain no `lobe_out`/`islands` -> R-LOBE balloon
  part `skipped` reason `no_balloon_arrays`.
- V-24 PASS: `pyproject.toml` has `testpaths = ["tests"]`, `pythonpath = ["."]` ->
  `tests/di_fixtures.py` can reuse `tests/test_explorer.py` builders via plain imports.

## Step 0.4 - concurrent lanes

Active lanes at 2026-12-02 ~21:00-22:00: (1) HW/systems GUI lane - owns the `gui/server.py` 42-line
hunk, `gui/static/hw*.js`, `app.js`, `data_hw*.py`, `tests/gui_hw_lifecycle.mjs`, HW tests and the
hw_native_gui_redesign evidence folder; (2) operator lane - live GPU night `horn6h_2026-12-02`
(fav008_v1_size5_interior; queue YAMLs dirty under docs/queue/ and examples/typologies/); (3)
woofer-matched directivity + universal scoring lanes - committed; their outputs are consumed
read-only; (4) test-infra lane - committed (native category, test_runner); (5) research/HF16K -
owns claims KH-017..031, sources.yaml, vocabulary.yaml; literature index currently STALE (1 path
added by someone else; not rebuilt by DI). None of them owns any DI-owned file. The one shared file
DI will later touch is `gui/server.py` (one dispatcher branch) - already coordinated in the NOTES
note above.

## Step 0.5 - decisions D-01..D-13

- D-01 applied: package path `hornlab_search/design_intelligence/` (V-01 False).
- D-02 applied: GoalRef `explicit` mapping stays `pending_universal_scoring_R4` (V-14: no mapping
  gate in explorer); new-target launch refused; DI5 drafts use the historical brief only.
- D-03 applied: R3 exposure absent (V-14) -> diagnose.py calls the existing formula functions
  (`objective/scalar_v9` DI roughness helper if a pure function; `metrics.loading.integrated_deficit`)
  with an equality test; never a new formula.
- D-04 applied (changed by V-14): R2 code landed but the live generation is unverified
  (curves_sha256=null) -> folded mirrors resolve to the representative with `FOLDED_MIRROR`;
  `response_sha256` stays null for GEN 20261202T041828Z-9eea76d0b9; the bounded pilot independently
  verifies raw response bytes instead (spec reconciliation bullet 2).
- D-05 applied: `max_gap_oct = 0.5`, recorded per result, user-changeable in the explicit goal form.
- D-06 applied: `main_lobe` width basis when features ok, else legacy with caveat.
- D-07 applied: no plan persistence in DI3 (download JSON only); DI5 uses Launchpad sidecars.
- D-08 CHANGED by V-21: use recorded `driver.exit_radius_mm` / `source.cap` from the run config
  when present; `SOURCE_RADIUS_UNKNOWN` only when neither is recorded (never guess a radius).
- D-09 applied: extend `explorer.js`; split to `explorer_di.js` only above ~1,600 lines.
- D-10 applied: evidence folder `docs/evidence/design_intelligence_2026-12-02/` with
  api/, browser/, census/, perf/, README.md.
- D-11 applied with measurement: V-11 Jacobian 13.458 s (< 20 s) -> preview is NOT forced to
  explicit-only; but authority+feasibility costs ~42.5 s cold -> DI3 uses the companion index for
  authority (already the plan in 01 section 2); feasible_steps timing recorded for Agent B.
- D-12 applied: DI3 test server port first free from 8799/8800/8801; never 8765/8766.
- D-13 applied: companion index scope = operator-catalog families + pilot horns + candidate
  precedents; `--all` only with owner approval.

## Step 0.7 - pilot set

`scratch/di_2026-12-02/select_pilots.py` (read-only; snapshot + exact filters) ->
`docs/evidence/design_intelligence_2026-12-02/pilot_set.json`: **14 pilots found, all keys
resolve with `s.by_key`**, 4 documented gaps (categories 5, 11, 12, 16 as `not_found` with the
exact query used). Categories found: 1 (FAV-001), 2, 3, 4 (x3 legacy OSSE hashes), 6
(DIRECTIONAL_SCULPT `483d32688c2f`), 7 (screen/verify collision), 8 (2 m R-OSSE), 9 (2 m ICW),
10 (bo_study), 13 (censored), 14 (loading non-valid), 15 (ath_reference).

- Gap 5: no directional verify parent in the live generation (WP3 arms are in the HF16K evidence
  tables, not this snapshot; Agent B must use synthetic gold fixtures for them).
- Gap 11: no CAD-multicell or ported run exists in the pinned generation (`rg` over
  `runs/*/config.yaml` for ports/ported/multicell/plughorn/cad matched only comments; snapshot
  families are exactly ["?", DIRECTIONAL_SCULPT, FREEFORM, ICW, OSSE, R-OSSE, ath_reference]).
  RecordRefusal tests will use synthetic fixtures. **Owner-relevant**: category 11 of 02 section
  8 cannot be drawn from this generation.
- Gap 12: no features-ok row has `outside_peak_*` above -6.0 (no detached-lobe row in-band).
- Gap 16: V-13 = 0 `*.explorer.json` sidecars (no launchpad descendants yet).

Raw-response identity verification (spec reconciliation bullet 2): `pilot_set.json` records an
independent `response_npz_sha256_16` (sha256 of raw response.npz bytes) per pilot, labelled as
the pilot identity evidence because the live generation predates `curves_sha256` binding
(meta `curves_sha256=null`). The snapshot's own `response_digest` is a digest of the four
extracted curve arrays, not file bytes; do not compare them.

## Step 0.8 - blind retrieval cases (written and WITHHELD)

`scratch/di_retrieval_blind_2026-12-02/cases.yaml`: 20 cases (B-01..B-20), each with
`query_text`, `family`, `required_ids`, `forbidden_ids`, derived from rulebook symptoms on the
pilot families and the real claim ids (KH-001..KH-044 verified to exist in
docs/knowledge/claims/). NOT committed (scratch/); never shown to Agent A. Used once after DI1.
Predeclared floor: required-id recall@5 >= 0.80, zero forbidden leaks; below that the GUI labels
evidence "advisory: retrieval not validated".

## Step 0.9 - test manifest (pinned; agent launch is Session 2, NOT done here)

```text
parent: tests/test_di_contracts.py tests/test_di_service_api.py
A:      tests/test_di_diagnose.py tests/test_di_evidence.py tests/test_di_recommend_plan.py
B:      tests/test_di_lineage.py tests/test_di_operators.py tests/test_di_precedents.py tests/test_di_census.py
C:      tests/test_explorer_improve_gui.py + node --check + browser_check
regression (unchanged files): tests/test_explorer.py tests/test_metrics_acoustic_v2.py
  tests/test_geometry_record.py tests/test_geometry_sensitivity.py tests/test_geometry_edits.py
  tests/test_geometry_translate.py tests/test_research_literature.py tests/test_research_routing.py
  tests/test_research_provenance.py tests/test_research_snapshot.py
```

## Step 0.6 - contracts frozen (code)

Written (parent-owned): `hornlab_search/design_intelligence/__init__.py` (docstring: purpose,
read-only guarantees), `contracts.py` (vocabularies of 01 section 3 + goal/mapping/bin-state/
knob-role vocabularies, `canon`, `digest`, `short`, `DIError`, and validated builders
make_observation_ref / make_goal_ref / make_finding / make_diagnosis /
make_investigation_item / make_investigations / make_precedent_item / make_precedents /
make_history / make_plan / make_capabilities / make_index_manifest / make_census /
make_outcome / make_preview; every builder refuses NaN/inf, unknown top-level keys, values
outside the vocabularies; plan cannot be approved or launchable), minimal parent `http.py`
stub (import-safe; real dispatcher Session 2), stubs for A
(diagnose, mechanisms, evidence, recommend, plan) and B (lineage, descriptors, operators,
precedents, census, index_build) with the EXACT frozen signatures of runbook step 0.6, raising
NotImplementedError("owned by Agent X"); `tests/data/di/contract_examples/*.json` - 13
examples (12 schemas + finding), each produced BY its own builder so it round-trips
byte-identically; `tests/test_di_contracts.py` (35 tests incl. `test_di_imports_no_solver`).

```
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_di_contracts.py
-> (progress 35 dots)  [100%]; junitxml scratch/di_2026-12-02/di_contracts.xml:
   tests=35 failures=0 errors=0 skipped=0
```

Notes: pytest's `-q` summary line does not print in this environment (only dots); counts come
from junitxml. Two iteration fixes along the way (not test changes): builders now accept the
stored `digest`/`id` keys, and the NaN probe is injected into an existing float field.

## Gate G0 checklist

- [x] V-01..V-24 recorded; no blocking FAIL (V-01 False = free; V-06/V-08/V-14/V-17-count/V-21
      are DIFFs with decisions applied, none blocking).
- [x] D-01..D-13 recorded (D-08 changed by V-21; D-04 recorded applied-with-generation-caveat).
- [x] tests/test_di_contracts.py passes (35/35); stubs exist; 13 example JSONs exist.
- [x] pilot_set.json has 14 entries (>= 12) with 4 documented gaps.
- [x] blind retrieval cases written (scratch/di_retrieval_blind_2026-12-02/cases.yaml) and
      withheld.
- [x] NOTES coordination note appended (plus the V-06 build_scoring_view gap entry).
