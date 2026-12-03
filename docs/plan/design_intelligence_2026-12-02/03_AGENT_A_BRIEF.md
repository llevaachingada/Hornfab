# 03 - Agent A brief: acoustic diagnosis, evidence, recommendations and plans

## Paste this prompt to start Agent A

```text
You are Agent A of the HornFab Design Intelligence lane, working in the canonical checkout
C:/Users/hunte/Hrns/hornlab-search (no worktree, no git commands that change anything).
Read, in this order and no more: AGENTS.md; docs/plan/design_intelligence_2026-12-02/README.md;
01_ARCHITECTURE_AND_CONTRACTS.md sections 1-6; 02_SCIENCE_RULEBOOK.md (all); this brief
(03_AGENT_A_BRIEF.md). Then read the code named in this brief's "Code to reuse" table.
You own ONLY these files: hornlab_search/design_intelligence/{diagnose,mechanisms,evidence,recommend,plan}.py,
tests/test_di_diagnose.py, tests/test_di_evidence.py, tests/test_di_recommend_plan.py, tests/data/di/diagnosis/**.
The parent owns contracts.py, refs.py, service.py, http.py; Agent B owns lineage/descriptors/operators/
precedents/census/index_build; Agent C owns the GUI. Do not edit anything else. If you need a change in
another file, write the exact request in your report.
Apply the science rulebook literally. Where it is silent, return a typed `unsupported` or `incomplete`
status and list the case in your report; do not invent a rule, threshold, config key or knob name.
CPU only: no solver, mesher, GPU, job or network. Interpreter: .venv\Scripts\python.exe with the AGENTS thread caps.
Never skip a test, never widen a tolerance, never write "healthy", "good" or "passes" in output text.
Stop and report after step 3, and again at the end, with real pytest output pasted.
Decisions already taken by the parent: <paste D-01..D-13 from RUNLOG>.
```

## Mission

Turn one pinned observation plus one explicit goal into: (1) target-relative findings with support, method and
typed statuses; (2) candidate mechanisms as hypotheses with evidence for and against; (3) a short ranked list of
investigations; (4) a reproducible experiment plan that is never launched. Everything deterministic. No LLM.

## Code to reuse (read before writing)

| Need | Reuse | Notes |
|---|---|---|
| band support | `explorer/query.py::band_support`, `_public_support` | same `max_gap_oct` semantics |
| corridor maths, censoring | `explorer/query.py::_corridor_rows`, `corridor_eval` and ADR 11.1.4 | do not reimplement; call per plane with a one-plane `q` when possible; if the private signature does not fit, ask the parent for a small public wrapper |
| stored arrays | `Snapshot.curve(i)` | key names in 01 section 4 and 02 section 1 |
| v9+ profile interpolation | `targets/profile.py::profile_value`, `profile_onset_hz` | hold end anchors, no extrapolation |
| historical goal arrays | parent's `refs.goal_ref` output | you read GoalRef, never the brief |
| DI roughness | `objective/scalar_v9.py` formula (lines ~525-548) or the universal-scoring R3 helper if present (decision D-03) | equality test required |
| loading deficit, onset, ripple | `metrics/loading.py::integrated_deficit`, `sustained_onset_bounded`, `ripple_flags` | derived max gap = 1.5 x median delta-log2 f |
| main lobe semantics | `metrics/acoustic_v2.py::main_lobe` docstring | censored = lower bound |
| claims | `research/literature.py::load_claims`, `query` | `query(text, root=..., family=..., metric=...)` returns a packet with `readiness` |
| outcome categories | `search/outcomes.py` constants | for failed or refused arms in plans |
| S8 card spec shape | `tools/analysis/hypothesis_cards.py` docstring and `ROLES` | read only; never import |

## Steps

### Step 1 - `diagnose.py`

Implement `diagnose(snap, root, obs_ref, goal, *, options=None) -> dict` returning `di-diagnosis-v1` through the
parent's builders in `contracts.py`. Internal structure (one small function per rule):

```text
_inputs(snap, obs_ref)            -> arrays, width basis, feature status, conventions
_rule_support(arrays, goal, opts) -> support dict + caveats
_rule_cov(arrays, goal, plane)    -> list[Finding] (episodes, isolated bins, not_observed, not_applicable)
_rule_lobe(arrays, goal)          -> list[Finding]
_rule_basis(arrays, goal)         -> list[Finding] (method notes)
_rule_di(arrays, goal)            -> list[Finding]
_rule_load(arrays, goal, conv)    -> list[Finding]
_rule_ripple(arrays, goal)        -> list[Finding]
_rule_size(obs, goal)             -> list[Finding] (trade-off)
_caveats(obs_ref, arrays, goal)   -> list[Caveat]
_status(findings, checks)         -> report status per 02 section 1
```

Rules are exactly those in 02 section 1. Every rule appends a `checks` entry (`ran` or `skipped` with reason).
`options` may carry `max_gap_oct` and `width_basis` overrides from the explicit goal; record the values used.

### Step 2 - tests for diagnosis

`tests/test_di_diagnose.py` builds tiny snapshots with the same fixture approach as `tests/test_explorer.py::repo`
(through `tests/di_fixtures.py` from the parent) and covers **every row** of the gold fixture table in 02 section 8,
plus:

- the vectorised corridor result for one fixture equals the scalar oracle already used in `test_explorer.py`;
- DI roughness equals the v9 formula on a hand-computed array (linear DI gives 0.0 exactly);
- loading deficit equals `integrated_deficit` on the analytic fixture of the scoring adjudication section 8
  (deficit 0.6236 with coverage 1.0, and 0.2079 with coverage 0.3333; confirm the numbers by running the function);
- no output string contains "healthy", "good" or "passes" (`json.dumps(report).lower()` check);
- identical inputs give byte-identical `canon(report)`.

### Step 3 - checkpoint

Report: files changed, test output, the list of gold fixtures and their statuses, any rule you could not implement
with existing functions. Wait for the parent.

### Step 4 - `mechanisms.py` and `evidence.py`

1. Encode the mechanism table of 02 section 2 as a frozen tuple of dicts:
   `{id, label, symptoms: [(code, positions)], families: [...], roles: [...], candidate_support: [...],
   candidate_contrary: [...], kind: "geometry"|"setup"|"numerical"|"unknown"}`.
2. **Verify every candidate evidence link**: open the claim file or card, read its proposition, scope and forbidden
   inferences. Keep the link only if it bears on the mechanism. Write `mechanisms_verification.md` into
   `tests/data/di/diagnosis/` with one line per link: kept or dropped, and why (quote at most 15 words).
3. `evidence.py::evidence_for(finding, mechanism_id, *, root, family, precedents)` performs the five-source union of
   02 section 3 and returns evidence items `{ref, kind, stance, review, version, locator, excerpt, applicability,
   applicability_reason, scope_match}`.
   Query templates (fill from the finding):

| Finding code | Template |
|---|---|
| `COV_H_NARROW`, `COV_V_NARROW` | `"{family} horn {plane_word} beamwidth narrower than target {lo}-{hi} Hz {position}"` |
| `COV_H_WIDE`, `COV_V_WIDE` | `"{family} horn {plane_word} beamwidth wider than target {lo}-{hi} Hz {position}"` |
| `LOBE_DETACHED_*` | `"{family} horn detached side lobe off-axis {lo}-{hi} Hz mouth termination"` |
| `LOAD_DEFICIT`, `LOAD_ONSET_LATE` | `"{family} horn throat loading Re(z) below {threshold} {lo}-{hi} Hz"` |
| `REZ_RIPPLE` | `"{family} horn throat impedance ripple reflection {lo}-{hi} Hz"` |
| `DI_*` | `"{family} horn directivity index slope roughness {lo}-{hi} Hz"` |

   `plane_word` is "horizontal" or "vertical". Cache packets by `(text, family, metric, index digest)` in a module
   dict (bounded to 512 entries).
4. Applicability per 02 section 3. Unknown stays unknown. Copy review status.
5. `tests/test_di_evidence.py`: unit tests with three copied claim files in a tmp root (one applies, one other-family,
   one with missing scope) proving the tri-state; a test that a mechanism with no surviving evidence is omitted
   except numerical, source-limit and unknown; a test that negative precedents (fake list) become `contradicts`;
   one integration test against the real repo that `KH-001` is attached as contrary for `MECH_MOUTH_APERTURE`
   (only if your verification kept that link).

### Step 5 - `recommend.py`

`investigations(snap, root, diagnosis, *, operators_fn, precedents_fn) -> di-investigations-v1`.

1. Build `verify_first` and `collect_data` items per 02 section 6.
2. For each `observed` finding: hypotheses -> geometry roles -> `operators_fn(snap, root, obs_ref, roles)` (Agent B)
   -> keep operators with authority `active` or `conditional`; put others into `omitted` with the reason.
3. For each kept operator: `precedents_fn(...)` summary (Agent B's `summary_for`), contrary count from evidence,
   route from the operator's feasibility, cost class from the arm count.
4. Sort by the lexicographic key of 02 section 6; keep at most 3 geometry items; build `why` sentences from fields
   only (template sentences, no free generation).
5. Tests with fake `operators_fn` and `precedents_fn`: ordering follows the key exactly; inactive knob omitted with
   reason; screen-tier HF finding yields `verify_first` first; no item for `incomplete` findings except
   `collect_data`; `no_supported_action` appears when nothing qualifies.

### Step 6 - `plan.py`

`build_plan(snap, root, diagnosis, investigation, *, doses=None, include_remesh_arm=None) -> di-plan-v1`.

- Arms, held-constant list, measurement, adverse metrics, acceptance, fidelity, budget and pre-registration exactly
  as 02 section 6. Doses default to the operator's proposed doses; caller doses must lie inside the operator's
  feasible steps and hard limits, else `DIError("bad_value")`.
- Treatment arm `design_hash` is `"unknown_until_DI4"` unless the parent's DI4 preview function exists and returns
  one (06 section 1).
- Budget: median screen solve seconds for the family from `search.ndjson` timing fields if present (read with the
  same tolerant JSON-lines reader the archive uses); else `null` with basis text.
- `to_markdown(plan) -> str`: a human card (hypothesis, arms table, measurement, acceptance, unknowns, provenance).
- `to_s8_spec(plan) -> dict | None`: for `two_parent_hybrid` only; emits the JSON spec shape documented in
  `tools/analysis/hypothesis_cards.py` (parents, identity, expected_band_hz, trade_off, unknowns, features,
  constraints, experiments with the six roles). Never import the tool.
- Tests: digest stable across runs and dict orders; `created_utc` excluded from digest; doses outside feasible steps
  refused; `approval.granted` is always false; `launch` is the fixed string; markdown contains every arm.

### Step 7 - final report

Files, full test output for your three test files, `mechanisms_verification.md`, open cases (rule gaps), and the
time each `diagnose` call took on the parent's fixture repo.

## Acceptance for Agent A (gate G1 contributions)

- All gold fixtures produce the expected statuses; no false "violation" without a tolerance.
- No string implying health or quality; no confidence percentages.
- Hypotheses separated from observations; every evidence item has version, locator and review status.
- Recommendations follow the lexicographic key; omitted operators are listed with reasons.
- Plans are deterministic, never launchable and carry controls, adverse metrics and unknowns.
- No existing file changed.
