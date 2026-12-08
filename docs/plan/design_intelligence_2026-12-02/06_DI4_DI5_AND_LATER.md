# 06 - DI4 and DI5 (after gate G3), then conditional DI6-DI9

Start only after gate G3 passed and the owner has seen the G3 status report. DI4 and DI5 stay CPU-only. Owners:
DI4 Agent B (geometry) + Agent A (plan integration) + parent (API); DI5 parent (Launchpad, server) + Agent C (GUI).

## 1. DI4 - changed-child geometry preview (no files written)

### 1.1 What a preview proves and does not prove

Proves: the registered operator, applied at a dose, yields a **new design identity** through the same generator and
config route as the parent, passes the family's own validity checks, and moves the wall by a measured amount in
measured places. Does not prove: mesh parity, acoustic effect, manufacturability or product fit.

### 1.2 API

`POST /api/explorer/di/preview` body `{gen, key, op, dose}` returns:

```json
{"schema": "di-preview-v1", "parent": {"...": "ObservationRef"},
 "operator": {"id": "knob:g_a_v_deg", "version": "op-v1"}, "dose": 1.5,
 "child": {"params_change": {"g_a_v_deg": 28.257}, "design_hash": "<from DesignSpace on the child config>",
           "neutral_check": {"zero_dose_hash": "<hash>", "equals_parent": true}},
 "validity": {"family_validate": "pass", "hard_limits": "pass", "inside_source_box": "pass",
              "record": "ok", "size_policy": "deferred_to_DI5"},
 "geometry": {"rms_wall_displacement_mm": 3.1, "max_displacement_mm": 6.8,
              "by_region_mm": {"throat_u0_0.1": 0.0, "mid_u0.1_0.7": 2.2, "mouth_u0.7_1": 4.9},
              "throat_ring_moved_mm": 0.0, "descriptor_deltas": {"v_wall_angle_mouth_deg": 1.4, "mouth_height_mm": 9.8},
              "meridians": {"h": {"parent": [[0, 18.0]], "child": [[0, 18.0]]}, "v": {"parent": [], "child": []}}},
 "warnings": [], "route": {"mode": "changed_child_run", "supported": true, "gap": null},
 "not_claimed": ["mesh parity", "acoustic effect", "product fit"]}
```

### 1.3 How the child identity is computed (knob operators)

1. Parent config: `explorer.launchpad._source` (same as Refine). For generator configs, start from
   `design.json generator.knobs`, exactly as the Launchpad fix recorded in the pipeline plan section 6 (P3).
2. Child config in memory: parent config with `seed_params` (or generator knobs) changed only in `params_change`.
3. The child seed must lie inside the parent run's own bounds. If not: `route.supported = false`,
   `gap = "dose leaves the original search box"`. Never widen bounds silently.
4. `DesignSpace.from_config(child_cfg)` -> seed design -> design hash. This is the child's own identity.
5. **Neutral check**: the same procedure with dose 0 must give exactly the parent hash. If not, the route is not
   exact for this horn: `supported = false`, `gap = "neutral replay does not reproduce the parent"`. This is the same
   exactness the Launchpad seed gate demands; that gate (`seed_is_this_horn`) is **not** changed or reused for the
   child.
6. Family validity: the family's `validate_search_config` or record-body validators, as the generator registry
   dispatches them (`hornlab-generator-family`). A failure is a refusal with the validator's message.

### 1.4 Geometry measurements

`record_for_design` for parent and child; per-point displacement along the canonical record; RMS, max and by
normalised wall position `u`. Warnings (each blocks `changed_child_run` and forces `changed_child_preview_only`):

- `source_boundary_changed`: the throat ring (u = 0) moved by more than 0.01 mm (the source patch would change).
- `upstream_change_for_local_operator`: an operator whose role is `termination_rollback`, `lip_radius` or
  `beak_projection` moved any point with u < 0.6 by more than 0.1 mm (the termination-overlay lesson).
- `inert_dose`: RMS displacement < 0.05 mm (`INACTIVE_MM`): refuse, there is nothing to test.

Record-edit operators (`edit:*`) always return `changed_child_preview_only`, with `edits.validity` results and the
note that the generic shell route did not reproduce archived meshes for two of three hosts. Cross-family seeds
(`xfam:*`) run `translate.match_descriptors` against an owner-approved example config of the target family, report
`ok`, iterations and residual per descriptor, and are preview-only.

### 1.5 Tests (Agent B with the parent)

Zero dose equals the parent hash; nonzero dose differs and moves the wall > 0.05 mm; inert knob refused; dose outside
the box refused; unknown operator refused (`unknown_operator`); record refusal typed; the termination-role upstream
warning fires on a synthetic edit; the throat-ring warning fires; JSON contains no NaN; the call writes nothing (tree
digest before and after, as `test_build_is_read_only_and_atomic` does).

Native mesh parity checks (a real mesher build of parent and zero-dose child, compared byte for byte) are a
separate `native`-category test, run only with the owner's authorisation, never in the standard suite.

### 1.6 GUI (Agent C)

`[Preview geometry]` becomes enabled when capabilities say `preview_post: true` and the item's
`actions.preview` is true. Shows `geometryDiffHtml` with the warnings first, then the delta table and meridian
overlay. The plan view uses the child hash when a preview exists.

## 2. DI5 - experiment setups through the existing Launchpad (never launched automatically)

### 2.1 Design

Extend `explorer/launchpad.py` (parent-owned in this phase) with an experiment path beside the existing drafts:

```python
def build_experiment(root, snap, key, plan: dict) -> dict      # CPU checks, writes scratch only
def save_experiment(root, snap, key, plan: dict, approve_digest: str) -> dict   # transactional save
```

- One config per solved arm: the parent's own run config snapshot (historical brief embedded, exactly what
  `load_config` replays), `seed_params` (or generator knobs) = the arm's params; the standard size5 envelope written
  into the draft's own brief copy when a v11+ brief predates it, as `build_draft` already does.
- Names: `<source name>__exp_<plan_digest[:12]>__<role><index>`; scratch in `runs/explorer/drafts/<uuid>/` (unique
  per request, fixing the shared-name scratch collision noted in the spec).
- Checks per arm: `load_config` succeeds; **child seed gate**: `DesignSpace.from_config` seed hash equals the arm's
  hash from the DI4 preview (control arm: equals the parent hash); `campaign_size_policy` validation of the resolved
  config; the plan's `plan_digest` recomputes identically from the plan body.
- Approval digest: sha256 over `plan_digest`, every arm's YAML bytes and brief bytes, in arm order. The GUI shows it;
  `save_experiment` refuses if the recomputed digest differs (`stale_plan`).
- Transactional save: write all arm files into `examples/explorer/.tmp-<uuid>/`, verify bytes and hashes, move each
  into `examples/explorer/` with exclusive create (refuse to overwrite), write the manifest
  `<name prefix>.experiment.json` last. On any failure remove what this call created and report. A set without its
  manifest is shown by `lineage` as `incomplete`.
- Sidecar per arm `<name>.explorer.json` with schema `horn_explorer_launchpad_v2`: `parent_key`,
  `parent_design_hash`, `generation`, `plan_digest`, `arm_role`, `arm_index`, `child_design_hash`, `yaml_sha256`,
  `brief_sha256`, `operator {id, version, params_change}`, `created_utc`. `launchpad.lineage()` accepts v1 and v2; v2
  links are `controlled_arm` edges for Agent B's index.
- Launch: unchanged. Each arm is launched separately with the existing `/api/preview` (`kind: "dry-run"` first for the
  CPU preflight, then `kind: "run"`, which evaluates the seed design once) and `/api/jobs` after a confirm, one GPU
  job at a time. The GUI never queues several arms.

### 2.2 Tests

Saving never calls `/api/jobs` (no implicit launch); the control arm reproduces the parent hash; each treatment arm
reproduces its preview hash; a plan edited after preview is refused (`stale_plan`); two concurrent saves of the same
plan produce one set and one clean refusal; a simulated crash between arm files leaves no half set without a flag;
paths are validated under `examples/explorer/`; all existing `test_draft_*`, `test_save_*`, `test_study_spec_*` and
`test_lineage_*` tests still pass unchanged; the existing Refine seed gate is byte-identical in code.

CPU preflight evidence: for one real pilot plan, run `.venv\Scripts\hornlab-search.exe run --config <arm.yaml> --dry-run`
for each arm (the same argv the `dry-run` job kind builds in `gui/jobs.py`) and paste the output. Do not launch.

### 2.3 Outcomes (after the owner runs arms)

When arm runs exist, the next index build links them through v2 sidecars. `precedents` computes a
`di-outcome-v1` per arm: `{plan_digest, arm_role, arm_index, identity (design, physical, metrics digests), fidelity,
measurement deltas versus control in the plan's band, adverse metric deltas, outcome category from
search/outcomes.py for failed or refused arms, changed_plan flag, review: "unreviewed"}`. Outcomes are derived and
stored in the index only. A human reviews them into an experiment manifest under `docs/evidence/` before they count
as P1. No automatic causal claim.

## 3. DI6 - conditional machine learning (Agent B, CPU, no new dependency)

Proceed only if the DI2 census meets a planning threshold of rulebook section 7. Steps:

1. Freeze manifests: data rows (export in the S7 `surrogate_validation` row format plus per-band target columns),
   features (shared descriptors with versions), split (grouped by run and lineage), models and metrics, each with a
   digest, committed to the evidence folder before evaluation.
2. Baselines first: no change, nearest precedent, family mean. Then CPU kNN (S7's), ridge, gradient-boosted trees if
   already installed (check, never install), GP from the existing BO stack if its dependencies exist.
3. Evaluate once on the held-out groups: per-band MAE, sign accuracy for deltas, interval coverage and width,
   false-actionable-advice rate, worst-group error, abstention rate, all with group counts.
4. Publish the result whether positive or negative. A model overlay appears in the GUI only after a separate owner
   review, labelled "model expectation", withheld outside the validated domain, and never ranked with observations.

## 4. DI7 - prospective pilot (owner authorisation required; GPU)

Pre-register in `docs/evidence/design_intelligence_pilot_<date>/PREREGISTRATION.md` before any solve: 2-3 independent
parent geometries; per parent a same-route control and 2-3 arms from DI5 plans; the primary metric and band;
adverse metrics; acceptance margin from measured noise; fidelity (screen all, verify control and best); per-arm hard
stop; total solve count, GPU-minutes and VRAM from real benchmarks; and comparison arms of equal budget: random legal
edits of the same operators, and the existing CMA refine. Follow `hornlab-gpu-job` and `hornlab-night-queue`. Report
verified gain per solve and per compute-hour, valid yield and calibration, including negative outcomes.

## 5. DI8 and DI9 - later and optional

- DI8 Discover: a quality-diversity atlas over user-chosen physical descriptors using the existing CMA-ME/MAE archive
  and emitters; empty cells are "not explored", never "impossible"; typed operator combinations proposed through the
  same plan contract. Composition of operators requires tested interactions (two-parent S8 cards first).
- DI9 Optional provider adapter: a natural-language goal -> GoalRef translator and an evidence summariser that can
  only call the same DI endpoints. No code execution, no hidden objective change, no job start, no private data sent
  without owner approval. Evaluate against the deterministic advisor on a fresh blind set at equal cost before any
  adoption.
