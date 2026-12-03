# 01 - Architecture and contracts

Every schema here is **proposed and internal to the new package**. None of it is a config key, a brief
field or a change to `docs/plan/01_CONTRACTS.md`. The parent freezes these shapes in DI0 step 0.6 as
`hornlab_search/design_intelligence/contracts.py` plus example JSON fixtures. After the freeze a change
needs a version bump (for example `di-diagnosis-v1` to `-v2`) and a note in the spec's status table.

## 1. Where Design Intelligence sits

```
 Browser  #/explorer?horn=KEY&gen=GEN&tab=overview|improve|history&goal=...
   explorer.js  viewHorn()  -> tabs: Overview (existing, unchanged) | Improve (new) | History (new)
        |  GET  /api/explorer/di/capabilities?gen=
        |  GET  /api/explorer/di/improve?gen=&key=&goal=...          (diagnosis + ranked investigations)
        |  GET  /api/explorer/di/precedents?gen=&key=&inv=...        (lazy, per investigation)
        |  GET  /api/explorer/di/history?gen=&key=                   (reverse lineage + forward lineage)
        |  POST /api/explorer/di/plan        {gen,key,goal,inv,...}  (pure: returns plan JSON, writes nothing)
        |  POST /api/explorer/di/preview     {gen,key,op,dose}       (DI4: changed-child geometry, writes nothing)
        |  POST /api/explorer/draft|save-draft {..., experiment_plan} (DI5: existing Launchpad, extended)
        v
 gui/server.py  explorer block: ONE new branch  parts[:2] == ["explorer","di"] -> design_intelligence.http
        v
 hornlab_search/design_intelligence/   (pure functions; no solver, mesher, gmsh, BEM, GPU, job, git)
   contracts.py   vocabularies, DTO builders, canonical JSON, digests, DIError        [parent]
   refs.py        ObservationRef, GoalRef (historical / selection / explicit)          [parent]
   http.py        GET/POST dispatcher: parse, validate, call service, typed errors       [parent]
   service.py     facade: improve(), precedents(), history(), plan(), preview()       [parent]
   __main__.py    CLI: same facade + build-index, census, demo                          [parent]
   diagnose.py    target-relative symptom detection on stored arrays                    [A]
   mechanisms.py  symptom -> candidate mechanism table (versioned, evidence ids)         [A]
   evidence.py    hybrid retrieval: exact ids + research packet + contrary + precedents  [A]
   recommend.py   investigations from findings x mechanisms x operators x precedents     [A]
   plan.py        InterventionPlan builder, S8 spec adapter, markdown card               [A]
   lineage.py     reverse lineage and relationship typing                                [B]
   descriptors.py shared geometry descriptors (record-based) with cache                  [B]
   operators.py   registered operator catalog, knob roles, authority, feasibility        [B]
   precedents.py  precedent retrieval and grading, outcome deltas                        [B]
   census.py      controlled-intervention dataset census                                 [B]
   index_build.py explicit, atomic companion-index builder (CLI only, never on GET)      [B]
        |
        +-- reads: explorer.query (Snapshot, normalize, band_support, corridor_eval), explorer.launchpad
        |          (_source, _catalog, lineage), targets.scoring_view + targets.profile, metrics.acoustic_v2,
        |          metrics.loading, geometry.record/sensitivity/translate/edits, design.params catalog,
        |          dataset.identity_v2, search.outcomes, research.literature, docs/knowledge claims
        +-- writes (only explicit CLI build): runs/explorer/di/<generation>/...  (gitignored, atomic)
```

Rules for the package:

- **Pure and read-only on HTTP.** A GET never builds an index, trains, meshes, writes a config or starts a job.
- **Imports are lazy** inside functions where a module is heavy (`geometry.record`, `research.literature`),
  mirroring how `server.py` imports `explorer` lazily. `tests/test_explorer.py::test_query_path_imports_no_solver`
  has a twin `test_di_imports_no_solver` (parent) that asserts the DI HTTP path imports no solver/mesher.
- **No import from `tools/`.** If a helper from `tools/analysis/*.py` is needed (S7 kNN split, S8 card
  validation), the parent either calls the tool as an offline CLI step in DI6 or extracts a pure helper into
  `hornlab_search/` in a separately reviewed change. Never `sys.path` hacks.
- **No JS acoustics.** All numbers come from the server. The browser only renders.
- **Determinism.** Same inputs give byte-identical JSON (sorted keys, fixed float formatting via
  `contracts.canon()`), so digests are stable and tests can compare bytes.

## 2. Request lifecycle and caching

1. `http.py` parses query or body, rejects unknown fields (same posture as `explorer.query.normalize`),
   enforces limits (body <= 64 KiB, strings <= 512 chars, at most 8 arms, finite numbers only).
2. `refs.observation_ref(snap, key)` resolves the pinned observation. Unknown key -> `DIError("unknown_key")`
   (HTTP 400). Missing generation is already HTTP 404 from `explorer.query.load_snapshot`; do not change it.
3. `refs.goal_ref(...)` resolves the goal (section 4.2). An unresolvable goal is **not an error**: the response
   carries `goal.status = "unresolved"` and diagnosis returns `status = "insufficient_evidence"`.
4. `service.improve()` runs `diagnose` then `recommend` (which calls `operators` and summarised `precedents`).
5. Results are cached in-process: `functools.lru_cache`-style dict guarded by a lock, key =
   `(generation, key, goal_digest, RULEBOOK_VERSION, index_manifest_digest)`, at most 256 entries. No disk cache
   on the HTTP path.
6. Companion index (section 7) is loaded lazily per generation, at most two generations in memory (same as the
   snapshot cache). Absent index -> typed `index: {"status": "missing", "build_command": "..."}`.

Performance budgets (measure in DI3, record in the evidence README; these are targets, not established facts):

| Call | Warm p95 | Cold first call | Notes |
|---|---|---|---|
| `/api/explorer/query` (existing) | within +10 % of the pre-DI baseline on the identical workload | unchanged | DI must not slow search |
| `/di/improve` | <= 1.0 s | <= 3 s | snapshot arrays only; response.npz read only when a rule needs it, LRU 64 |
| `/di/precedents` | <= 1.5 s | <= 4 s | companion index lookups; no fleet scan |
| `/di/history` | <= 0.5 s | <= 2 s | index lookup + existing `launchpad.lineage` |
| `/di/plan` | <= 2.0 s | <= 5 s | may generate a canonical record for the geometry block |
| `/di/preview` (DI4) | <= 3.0 s | <= 8 s | one or two `record_for_design` calls; refuse above 10 s |

## 3. Shared vocabularies (frozen in `contracts.py`)

```python
RULEBOOK_VERSION = "di-rules-v1"
SCHEMAS = {  # every payload carries "schema"
  "observation_ref": "di-observation-ref-v1", "goal_ref": "di-goal-ref-v1",
  "diagnosis": "di-diagnosis-v1", "investigations": "di-investigations-v1",
  "precedents": "di-precedents-v1", "history": "di-history-v1", "plan": "di-plan-v1",
  "preview": "di-preview-v1", "outcome": "di-outcome-v1", "capabilities": "di-capabilities-v1",
  "index_manifest": "di-index-manifest-v1", "census": "di-census-v1"}

FINDING_STATUS = ("observed", "not_observed", "incomplete", "unsupported", "conflict", "not_applicable")
REPORT_STATUS  = ("findings_present", "no_supported_findings", "insufficient_evidence", "refused")
APPLICABILITY  = ("applies", "unknown", "does_not_apply")              # tri-state, never a percentage
STANCE         = ("supports", "contradicts", "context")
REVIEW_STATUS  = ("reviewed", "unreviewed", "superseded", "unknown")   # copied from the claim, never upgraded
EVIDENCE_KIND  = ("claim", "source", "passage", "experiment", "family_card", "family_law", "code_anchor")
RELATIONSHIP   = ("same_physical_response", "response_variant", "fidelity_pair", "search_descendant",
                  "warm_start_descendant", "study_member", "controlled_arm", "hybrid_child",
                  "quasi_controlled_pair", "observational_neighbor", "cross_family_analogy")
PRECEDENT_GRADE = ("P1", "P2", "P3", "P4")                            # definitions in 02 section 5
INVESTIGATION_TYPE = ("verify_first", "collect_data", "registered_knob", "record_edit_preview",
                      "cross_family_seed", "two_parent_hybrid", "no_supported_action")
ROUTE = ("exact_parent_refine", "changed_child_run", "changed_child_preview_only", "s8_hybrid_card",
         "not_supported")
AUTHORITY = ("active", "conditional", "weak", "inactive", "not_computed", "refused")
OUTCOME_DIRECTION = ("toward_target", "away_from_target", "mixed", "inconclusive", "not_measured")
```

`not_observed` means "checked inside the supported part of the band and the symptom was not present". It is
never aggregated into "healthy", "good" or "passes". The GUI wording is fixed in `05` section 6.

Canonical JSON and digests (`contracts.py`):

```python
def canon(obj) -> bytes:     # json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                             #            allow_nan=False).encode("utf-8"); floats rounded with round(x, 9) first;
                             # NaN/inf are a programming error (DIError("nonfinite")), never serialised
def digest(obj) -> str:      # sha256(canon(obj_without("digest","created_utc","id"))).hexdigest()
def short(d: str) -> str:    # d[:16]  (display and ids; the full digest is always stored)
```

Ids: `F-<short>` finding, `INV-<short>` investigation, `PR-<short>` precedent, `diag-<short>` diagnosis,
`plan-<short>` plan. Each id is the short digest of the object's own canonical content plus
`RULEBOOK_VERSION`, so a rule change produces new ids.

Identity reuse (no new identity formula): `dataset/identity_v2.py` `physical_solve_id`, `implementation_solve_id`,
`analysis_id`, `score_id`, `study_id`. ADR 10.2.2 rule applies: **one physical response = same
`physical_solve_id` AND identical stored curves.** Same design hash at a different tier or with different
response bytes is never a duplicate. A mirror (`dup_of`) is never an extra sample.

Errors: `class DIError(ValueError)` with `code` and `message`. `server.py` already maps `ValueError` to HTTP
400 with `{"error": message}`; `http.py` puts the code first: `"unknown_key: no observation ..."`. Allowed codes:
`unknown_field, bad_value, nonfinite, too_large, unknown_key, unknown_goal, unknown_investigation,
unknown_operator, stale_plan, path_outside_root, unsupported_route`. "Not enough data" is **never** an error;
it is a typed status inside a 200 response.

## 4. DTO schemas (JSON shapes; examples are illustrative values)

### 4.1 ObservationRef

```json
{"schema": "di-observation-ref-v1",
 "generation": "20261202T041828Z-9eea76d0b9", "snapshot_content_identity": "<sha256 from snapshot meta>",
 "key": "runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0", "run": "runs/20261120T185832Z-verify-e5de4a",
 "tier": "verify", "family": "FREEFORM", "method": "verification", "design_hash": "4140768780f0",
 "physical_id": "<from snapshot>", "metrics_sha256": "<from snapshot>", "response_sha256": null,
 "dup_of": null, "resolved_from": null, "physical_id_conflict": false,
 "conventions": {"conv_key": "<features.conv_key>", "distance_m": 10.0, "source_motion": "normal",
                 "z_throat_convention": "<as stored>", "balloon_layout": "<as stored>"},
 "feature_status": "ok", "digest": "<sha256>"}
```

Rules: built only from the pinned `Snapshot` row and its `curves`. If the key is a folded mirror (`dup_of` set),
resolve to the representative and set `resolved_from` to the requested key; the GUI says so. `response_sha256`
stays `null` unless the universal-scoring R2 work has added it to the snapshot (then copy it). Never compute
digests of source files on the HTTP path.

### 4.2 GoalRef

Three kinds. Exactly one is active per request (`goal=historical|selection|explicit`).

```json
{"schema": "di-goal-ref-v1", "kind": "historical_brief", "status": "resolved",
 "source": {"run_config": "runs/.../config.yaml", "config_sha256": "<sha256>",
            "brief_name": "room_landscape_80x50_700_hf1440_v11cd", "brief_sha256": "<sha256 if recorded>",
            "objective_version": 11, "scoring_view": "targets.scoring_view.build_scoring_view"},
 "band_hz": [700.0, 8000.0],
 "coverage": {"plane_h": {"mode": "corridor", "anchors": [[700, 80, 70, 90], [8000, 80, 70, 90]], "basis": "total_angle"},
              "plane_v": {"mode": "corridor", "anchors": [[700, 50, 40, 60], [8000, 50, 40, 60]], "basis": "total_angle"},
              "onset_hz": {"h": 700.0, "v": 1000.0}, "derivation": "profile_corridor|target_plus_tolerance|unknown"},
 "di": {"slope_target_db_per_dec": 0.0, "slope_tolerance": null, "roughness_tolerance": null},
 "loading": {"z_min": 0.7, "band_hz": [700.0, 8000.0]},
 "observation": {"distance_m": 10.0, "width_basis_default": "main_lobe"},
 "mapping": {"status": "historical_exact", "note": "targets are the run's own scored targets"},
 "notes": ["Coverage is TOTAL included angle (KH-011)."], "digest": "<sha256>"}
```

- **historical_brief** (default when resolvable): read the run's `config.yaml` exactly as
  `explorer.launchpad._source` finds it, then take target, objective and weights the way
  `gui/data.py::_scoring_inputs` does, and call `targets.scoring_view.build_scoring_view(...)` with the horn's
  own stored curves. Use its `coverage` window and (v9+) `profile` arrays; never re-parse a brief with new code.
  Pre-v9 target-mode coverage becomes a diagnostic corridor only if the objective block carries a numeric
  tolerance for coverage; then `derivation = "target_plus_tolerance"`. Without one, `derivation = "unknown"` and
  coverage findings are `incomplete` with reason `no_coverage_tolerance_in_goal` (report the deviation, never
  call it a violation). `scoring_view` returning `None` -> `status = "unresolved"`.
- **selection** (`goal=selection`): built from the Explorer query fields the user arrived with (`band_lo`,
  `band_hi`, `h_lo`, `h_hi`, `v_lo`, `v_hi`, `max_gap_oct`, `width_basis`, `load_threshold`). Validated with
  `explorer.query.normalize` so the vocabulary and limits are identical to search. `mapping.status =
  "selection_only_not_an_objective"`. The GUI must say "your search filters, not what this horn was optimised for".
- **explicit** (`goal=explicit`): the same fields typed in the Improve tab's requirement form, plus optional
  `di_slope`, `di_slope_tol`. `mapping.status = "pending_universal_scoring_R4"` until the universal-scoring
  lane's mapping gate (its R4, `06_ORCHESTRATOR_ADJUDICATION.md` section 7) lands; then call that function and
  copy its `exact|approximate|unsupported` per-criterion statuses. DI never maps preferences to a brief itself.

Diagnosis works for all three kinds. **Launching** a search against a new target (selection or explicit) is
refused until R4 provides the mapping and the owner approves; DI5 drafts use the historical brief only.

### 4.3 DiagnosticReport and Finding

```json
{"schema": "di-diagnosis-v1", "rulebook": "di-rules-v1", "id": "diag-<short>",
 "observation": {"...": "ObservationRef"}, "goal": {"...": "GoalRef"},
 "inputs": {"curves": {"grid": "g07", "n_freqs": 29, "f_min": 300.0, "f_max": 8000.0},
            "width_basis": "main_lobe", "width_basis_reason": "features ok",
            "response_npz": {"used": false, "path": null}},
 "status": "findings_present",
 "checks": [{"rule": "R-COV", "plane": "h", "status": "ran"},
            {"rule": "R-LOAD", "status": "skipped", "reason": "goal has no z_min"}],
 "findings": [{"...": "Finding"}], "caveats": [{"code": "FIDELITY_SCREEN_ONLY", "text": "..."}],
 "summary": {"checks_possible": 9, "checks_run": 7, "observed": 2, "not_observed": 3, "incomplete": 1,
             "unsupported": 1, "not_applicable": 2}}
```

```json
{"id": "F-<short>", "code": "COV_V_NARROW", "rule": "R-COV", "plane": "v", "position": "interior",
 "band_hz": [6300.0, 9500.0],
 "bins": [{"f_hz": 6300.0, "value": 38.2, "lo": 40.0, "hi": 60.0, "state": "fail", "censored": false}],
 "measure": {"unit": "deg", "worst_deviation": -6.4, "mean_deviation": -3.1, "n_bins": 3,
             "n_indeterminate": 0, "octave_span": 0.59},
 "support": {"edge_gap_oct": {"lo": 0.0, "hi": 0.0}, "max_internal_gap_oct": 0.33, "max_gap_policy_oct": 0.5,
             "supported": true},
 "method": {"width_basis": "main_lobe", "metric_method": "acoustic_v2.0", "drop_db": 6.0},
 "status": "observed",
 "hypotheses": [{"...": "Hypothesis"}],
 "missing": []}
```

```json
{"mechanism_id": "MECH_WAIST_POSITION", "label": "Waist position along the throat",
 "kind": "proposed_mechanism", "applicability": "unknown",
 "applicability_reason": "KH-042 scope is the directional-throat V5 p60 parent; this horn is FREEFORM",
 "evidence": [{"ref": "KH-042", "kind": "claim", "stance": "supports", "review": "unreviewed",
               "version": "<sha256 of claim file bytes at index build>",
               "locator": "docs/knowledge/claims/KH-042_waist_position_dominates_at_fixed_depth.md",
               "scope_match": {"family": false, "source": true, "band": true}}],
 "contrary": [], "alternatives": ["MECH_NUMERICAL_DISCRETIZATION", "MECH_UNKNOWN"],
 "required_to_test": ["same-route control", "same source bracket", "verify-fidelity repeat"]}
```

### 4.4 Investigation list

```json
{"schema": "di-investigations-v1", "diagnosis": "diag-<short>",
 "items": [{"id": "INV-<short>", "type": "registered_knob", "addresses": ["F-<short>"],
   "mechanism_ids": ["MECH_WALL_ANGLE_PLANE"],
   "operator": {"id": "knob:g_a_v_deg", "version": "op-v1", "family": "FREEFORM", "knob": "g_a_v_deg",
                "unit": "deg", "role": "wall_angle_v", "parent_value": 26.757,
                "doses": [-1.5, 1.5], "dose_basis": "target 3 mm RMS wall displacement from the Jacobian",
                "hard_lo": null, "hard_hi": null, "source_span": [20.0, 40.0]},
   "authority": {"status": "active", "rms_mm_per_unit": 42.0, "evaluated_at": "parent"},
   "feasibility": {"route": "changed_child_run", "parent_seed_gate": "pass", "size_policy": "pass",
                   "feasible_unit_step": {"plus": 0.20, "minus": 0.15}, "notes": []},
   "precedents": {"by_grade": {"P1": 0, "P2": 3, "P3": 11, "P4": 0},
                  "by_direction": {"toward_target": 2, "away_from_target": 1, "inconclusive": 0, "mixed": 0}},
   "expected": {"direction": "two_sided_test", "tradeoffs": ["H width 2-4 kHz may change (KH-043 analogue)"]},
   "contrary_count": 1, "cost_class": "screen_solves:4",
   "rank_key": {"evidence": 2, "precedent": "P2", "authority": "active", "route": "changed_child_run",
                "contrary": 1, "cost": 4},
   "why": "plain sentence built from the fields above", "actions": {"precedents": true, "preview": false,
   "plan": true, "draft": false}}],
 "omitted": [{"operator": "knob:g_k", "reason": "inactive at this point (0.02 mm RMS per unit)"}]}
```

`actions` is how the GUI avoids fake buttons: an action is shown enabled only when `true` and the capability
endpoint (4.8) says the route exists in this build.

### 4.5 PrecedentSet and PrecedentRef

```json
{"schema": "di-precedents-v1", "for": {"key": "...", "investigation": "INV-<short>"},
 "index": {"status": "ok", "manifest_digest": "<sha256>", "generation": "..."},
 "items": [{"id": "PR-<short>", "relationship": "quasi_controlled_pair", "grade": "P2",
   "parent": {"key": "...", "design_hash": "...", "tier": "screen", "run": "..."},
   "child": {"key": "...", "design_hash": "...", "tier": "screen", "run": "..."},
   "edit": {"operator": "knob:g_a_v_deg", "delta": {"g_a_v_deg": 2.0},
            "dominance": {"dominant_unit_step": 0.10, "max_other_unit_step": 0.004},
            "realized": {"status": "not_computed"}},
   "compatibility": {"family": true, "conv_key": true, "grid": true, "tier": true, "brief_sha": true,
                     "mesh_policy": "unknown", "solver_sha": "unknown"},
   "outcome": {"plane": "v", "band_hz": [6300.0, 9500.0], "metric": "main_lobe_v_deg", "unit": "deg",
               "delta_by_bin": [1.2, 2.8, 3.1], "delta_mean": 2.37, "direction": "toward_target",
               "margin_basis": "noise floor unknown; direction only"},
   "source": {"kind": "optimizer_samples", "manifest": null},
   "similarity": {"descriptor_distance": 0.08, "scale": "shared-descriptor z-units"},
   "conflicts": []}],
 "excluded": [{"reason": "conv_key mismatch (2 m vs 10 m)", "n": 41}],
 "counts": {"positive": 2, "negative": 1, "inconclusive": 0}}
```

Negative and inconclusive precedents are always returned; the GUI shows them in the same table.

### 4.6 InterventionPlan (plan only; DI3 writes nothing)

```json
{"schema": "di-plan-v1", "id": "plan-<short>", "plan_digest": "<sha256>", "status": "draft_unapproved",
 "created_utc": "2026-12-03T10:00:00Z", "rulebook": "di-rules-v1",
 "parent": {"...": "ObservationRef"}, "goal": {"...": "GoalRef (historical only for DI5 drafts)"},
 "investigation": "INV-<short>",
 "hypothesis": {"statement": "Changing g_a_v_deg moves V main-lobe width in 6.3-9.5 kHz",
                "mechanism_ids": ["MECH_WALL_ANGLE_PLANE"], "predicted_direction": "unknown_sign",
                "falsifier": "No arm moves the band mean by more than the acceptance margin"},
 "operator": {"...": "as in 4.4"},
 "arms": [
   {"role": "baseline_stored", "identity": {"design_hash": "...", "physical_id": "..."}, "solve": false},
   {"role": "same_route_control", "params_change": {}, "expected_design_hash": "<parent>", "solve": "only_if_route_differs"},
   {"role": "treatment", "dose": -1.5, "params_change": {"g_a_v_deg": 25.257}, "design_hash": "unknown_until_DI4"},
   {"role": "treatment", "dose": 1.5, "params_change": {"g_a_v_deg": 28.257}, "design_hash": "unknown_until_DI4"},
   {"role": "remesh_noise", "dose": 0.15, "optional": true, "why": "no calibration evidence for this family"}],
 "held_constant": ["source", "mounting", "mesh_policy", "frequency_grid", "brief", "objective_version",
                   "observation_distance", "solver_sha"],
 "measurement": {"primary": {"metric": "main_lobe_v_deg", "plane": "v", "band_hz": [6300.0, 9500.0]},
                 "adverse": [{"metric": "main_lobe_h_deg", "band_hz": [2000.0, 4000.0]},
                             {"metric": "load_deficit", "band_hz": [700.0, 2000.0]}]},
 "acceptance": {"margin": "max(2 x noise_floor, 1.0 deg)", "noise_floor": null,
                "noise_floor_source": "remesh_noise arm|calibration evidence|unknown"},
 "fidelity": {"screen": "all arms", "verify": "control + best arm only, separate approval"},
 "budget": {"solves": 4, "gpu_minutes_estimate": null, "basis": "unknown: no timing record found"},
 "route": {"mode": "changed_child_run", "supported": false, "gap": "DI4 not done"},
 "evidence": ["KH-043", "PR-<short>"], "unknowns": ["sign of effect", "noise floor"],
 "provenance": {"generation": "...", "snapshot_content_identity": "...", "index_manifest_digest": "...",
                "code": {"rulebook": "di-rules-v1", "package_git_sha": "<git rev-parse HEAD at build>"}},
 "approval": {"required": "owner", "granted": false}, "launch": "never_from_this_object"}
```

`plan_digest` covers everything except `created_utc`, `id` and `plan_digest`. A plan with an unknown design hash
for a treatment arm is valid as a **plan**; it cannot become a DI5 draft until DI4 fills the hash.

### 4.7 History

```json
{"schema": "di-history-v1", "key": "...", "index": {"status": "ok|missing|stale", "build_command": "..."},
 "came_from": {"launchpad": {"...": "existing launchpad.lineage() payload or null"},
               "warm_start_sources": [{"run": "...", "design_hashes": ["..."]}]},
 "descendants": [{"relationship": "search_descendant", "run": "...", "n_observations": 120,
                  "best_key": "...", "setup": "examples/explorer/....yaml", "setup_changed": false}],
 "same_geometry": [{"relationship": "fidelity_pair", "key": "...", "tier": "verify"},
                   {"relationship": "same_physical_response", "key": "..."},
                   {"relationship": "response_variant", "key": "...", "solver_sha": "..."}],
 "experiments": [{"manifest": "docs/evidence/.../ledger.json", "role": "control", "experiment_id": "..."}]}
```

### 4.8 Capabilities

`GET /api/explorer/di/capabilities?gen=` returns what this build supports so the GUI never shows a dead control:

```json
{"schema": "di-capabilities-v1", "rulebook": "di-rules-v1",
 "goals": ["historical", "selection", "explicit"], "rules": ["R-COV", "R-LOBE", "..."],
 "routes": {"exact_parent_refine": true, "changed_child_run": false, "changed_child_preview_only": false,
            "s8_hybrid_card": false},
 "index": {"status": "ok", "generation": "...", "built_utc": "..."},
 "research_index": {"status": "ok|missing|stale"}, "plan_post": true, "preview_post": false, "draft_from_plan": false}
```

## 5. HTTP surface

All routes live under `/api/explorer/di/` and honour `gen` exactly like the existing Explorer routes
(pinned; no silent fallback to CURRENT).

| Method and path | Params or body | Returns | Writes |
|---|---|---|---|
| GET `capabilities` | `gen` | 4.8 | nothing |
| GET `improve` | `gen`, `key`, `goal` in `historical,selection,explicit`; for selection or explicit the Explorer query fields in 4.2; optional `width_basis` | `{"goal","diagnosis","investigations"}` | nothing |
| GET `precedents` | `gen`, `key`, `inv` (INV id from the same `improve` response) and the same goal fields; or `op` plus `finding` | 4.5 | nothing |
| GET `history` | `gen`, `key` | 4.7 | nothing |
| POST `plan` | `{gen, key, goal: {...}, inv, doses?: [..<=4], include_remesh_arm?: bool}` | 4.6 | nothing |
| POST `preview` (DI4) | `{gen, key, op, dose}` | `di-preview-v1` (06 section 1) | nothing (no scratch) |

`inv` ids are recomputed server-side from the same pinned inputs; a stale or unknown id is `DIError("unknown_investigation")`.
POST bodies over 64 KiB are refused (`too_large`). Every string field is length-limited; every number must be
finite; `op` must be a catalog id returned by the same server; paths are never accepted from the client.

`server.py` change (parent only, single hunk, inside the existing `head == "explorer"` GET branch and the
existing `post()`):

```python
if parts[:2] == ["explorer", "di"]:
    from ..design_intelligence import http as DIH
    return DIH.get(self.root, snap, parts[2:], q)          # GET; snap already pinned above
# and in post():
if head == "explorer" and parts[:2] == ["explorer", "di"]:
    from ..design_intelligence import http as DIH
    return DIH.post(self.root, parts[2:], body or {})
```

`server.py` currently carries an uncommitted 42-line hunk from another lane. The parent adds only these lines,
records the exact hunk in `NOTES_FOR_SENIOR.md`, and stages only this hunk at commit time (`git add -p`).

## 6. GUI architecture (summary; full design in `05`)

- Same route `#/explorer?horn=KEY&gen=GEN`; new UI-only params `tab`, `goal`, `g_*` (explicit requirement
  fields), `inv`, `pr`. `serverQuery()` in `explorer.js` must strip all of them (today it strips `view` and `horn`)
  because the strict query API refuses unknown fields. The "Back to results" link removes them too.
- `viewHorn()` keeps today's markup as the **Overview** tab panel byte-for-byte in behaviour; Improve and History
  panels load lazily on first open and are cached per `(gen, key, goal)` for the page's lifetime.
- Every fetch carries a sequence token and an `AbortController`; a response whose `(gen, key, goal)` no longer
  matches the URL is dropped. This is the "latest-request guard".
- No new JS file unless `explorer.js` would exceed ~1,600 lines; then `explorer_di.js` is allowed with the parent's
  agreement, loaded from `index.html` (another shared file: parent edits that one line).

## 7. Companion index (generation-pinned, explicit build)

Location: `runs/explorer/di/<generation>/` (gitignored with `runs/`). Builder: `python -m
hornlab_search.design_intelligence build-index --gen <generation> [--families A,B] [--workers 4]`.

| File | Content | Built from |
|---|---|---|
| `MANIFEST.json` | schema, generation, snapshot content identity, input digests (claims dir listing digest, evidence manifests digests, launchpad sidecars digest), code identity (`git rev-parse HEAD`, rulebook, sampler and descriptor versions), counts, built_utc, builder argv | all below |
| `lineage.json.gz` | typed edges `{src_key, dst_key|dst_run, relationship, evidence, compat}` | snapshot rows, `run.json` (`config_path`, `warm_start`), `examples/explorer/*.explorer.json`, study links, reviewed experiment manifests |
| `pairs.json.gz` | P1/P2 candidate pairs with knob deltas in unit coordinates and per-bin outcome deltas | lineage + snapshot curves + run `config.yaml` bounds |
| `descriptors.json.gz` | per design hash: shared descriptors, sampler and descriptor versions, refusal codes | `geometry.record.record_for_design` + `geometry.sensitivity.shared_descriptors` |
| `census.json` | the funnel and per-family/operator tables (02 section 7) | all above |

Publication: write into `runs/explorer/di/.tmp-<uuid>/`, fsync, then `os.replace` the directory name to
`<generation>/` (if it exists, refuse unless `--replace`, which renames the old one to `<generation>.old-<utc>`
first). Single writer: `runs/explorer/di/.build.lock` (create-exclusive; refuse when present; print the holder PID;
never delete another holder's lock). Mirrors `explorer/build.py` (`_write_gz_json`, lock and atomic publish).
Rebuild is incremental through a cache file `runs/explorer/di/descriptor_cache.json.gz` keyed by
`(design_hash, generator code identity, SAMPLER_VERSION, DESCRIPTOR_VERSION)`.

Bounded work rule: the descriptor pass runs only for families the operator catalog supports plus pilot horns and
their candidate precedents, unless `--all` is given. Record wall time, RSS and counts in `MANIFEST.json`.
Never run it while a GPU night or a full test suite is running (check `tools/night_status.py` and the test-runner
lock `runs/.locks/test_runner_full.lock`).

## 8. Cross-software intersection map

| System | DI reads | DI writes | Owner / lane | Contract pin | If absent or changed |
|---|---|---|---|---|---|
| Explorer snapshot and query (`explorer/query.py`, `build.py`) | rows, curves, features, `normalize`, `band_support`, `corridor_eval` | never | Explorer (committed) | `horn_explorer_snapshot_v2`, `horn_explorer_query_v2`, `corridor-v2` | refuse with `unknown_key`; never re-derive corridor maths |
| Explorer GUI (`gui/static/explorer.js`) | - | Improve, History tabs | Agent C | 05 | Overview must keep working |
| Launchpad (`explorer/launchpad.py`) | `_source`, `_catalog`, `lineage`, `build_draft` checks | DI5 only: experiment-draft extension | parent (DI5) | `horn_explorer_launchpad_v1`, new `_v2` sidecar | DI3 is plan-only |
| GUI server (`gui/server.py`) | - | one dispatcher branch | parent | section 5 | coexist with the HW lane's hunk |
| Run detail API (`/api/run/<id>/design/<hash>`, `L.design_api`) | polar arrays for isobar previews | never | existing | as served | GUI shows "unavailable" text |
| Sandbox preview (`/api/preview-shape/<config>`, `gui/data.py::preview_shape`) | 2D and 3D geometry for configs in the config list | never | existing | as served | DI4 uses `record_for_design` instead when the horn's config is not listed |
| Jobs (`gui/jobs.py`: kinds `dry-run`, `run`, `search`, `verify`) and `/api/preview` | GPU-busy flag, exact command | never directly; DI5 GUI calls existing preview then jobs after a confirm | existing | allow-listed kinds | no new job kind |
| Studies (`studies/service.py`, `/api/explorer/bayes-study`) | study links on rows | never | existing | `bo-study-v1.1` | DI does not create studies |
| Targets (`targets/scoring_view.py`, `profile.py`, `spec.py`) | historical goal reconstruction | never | scoring lanes | `01_CONTRACTS.md` section 11 | goal `unresolved` |
| Metrics (`acoustic_v2`, `loading`, `beam_shape`, `spectral`, `reflection`) | pure functions | never | metrics owners | `acoustic_v2.0` and dataclasses | rule `skipped` with reason |
| Objective versions (`objective/versions.py`) | version list for labels | never | frozen | never rank J across versions | - |
| Identity (`dataset/identity_v2.py`) | id functions, `compatibility()` | never | existing | Rev2 section 6 | - |
| Outcomes (`search/outcomes.py`) | category vocabulary for failed or refused arms | never | frozen set | `bo-study-v1.1` section 8 | - |
| Warm start (`search/warmstart.py`, `run.json.warm_start`) | lineage edges | never | existing | B.1 record | edge absent |
| Geometry (`geometry/record.py`, `sensitivity.py`, `translate.py`, `edits.py`) | records, descriptors, Jacobian, feasible steps, translation seeds, record edits (preview) | never | geometry owners | `record-v2.0`, `desc-v1.0` | `RecordRefusal` -> typed `refused` |
| Generators (`design/generators/*`, `family_registry.py`, `record_body.py`) | host validity, knob adapters | never (new operator = separate authorised lane) | generator owners | `hornlab-generator-family` | operator `unsupported_host` |
| Parameter catalog (`design/params`, `gui/static/param-catalog.v1.json`) | labels, units, hard limits, summaries for knob roles | never | existing | documented flag | role `unknown` |
| Research (`research/literature.py`, `docs/knowledge/**`) | `query()`, `load_claims()`, evidence bridge | never (durable findings go through the claims workflow by a human) | research lane; KH-017..031 owned by HF16K lane | `RESEARCH_BASIS_SCHEMA_2026-12-01.md` | `research_index: missing` -> exact claim ids only |
| S7 (`tools/analysis/surrogate_validation.py`) | offline only, DI6 | rows file for its CLI | analysis | `surrogate_validation` schema v1 | DI6 stays case-based |
| S8 (`tools/analysis/hypothesis_cards.py`) | offline only | spec JSON for its CLI (two-parent plans) | analysis | `ROLES` six-role set | two-parent plans stay plan-only |
| Favorites (`docs/favorites/FAVORITES.yaml`) | starred designs for pilot set and a star badge | never | owner | `hornlab-favorites-v1` | - |
| Universal scoring lane (R2 fold fix, R3 descriptors, R4 mapping gate) | when landed: `response_sha256`, DI roughness, load deficit exposure, mapping | never | that lane | its adjudication sections 7-8 | DI uses section 6 fallbacks of `02` |
| Acoustic integrity lane (`LoadingMeasurementSpec`, `ReflectionMeasurementSpec`) | specs only when the response declares them | never | that lane | `13_ACOUSTIC_INTEGRITY` | loading or reflection rules `skipped` |
| HW / systems GUI | nothing | nothing | HW lane | - | no interaction |
| Night queue, GPU lock | `tools/night_status.py` before heavy CPU index builds | never | operators | AGENTS GPU hygiene | do not build the index during a night |
| Test runner (`tools/agent/test_runner.py`), CI | targeted runs | never edit (other lane's untracked file) | infra lane | `TEST_TARGETING_2026-12-01.md` | run pytest directly with caps |
| Browser check (`tools/gui/browser_check.py`) | screenshots and checks | evidence folder only | tooling | its CLI | manual screenshots with console logs |
