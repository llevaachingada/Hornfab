# W400 close-out handoff — 2026-12-11

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

Canonical checkout `C:/Users/hunte/Hrns/hornlab-search`, branch
`task/closeout-scorer-queue-2026-12-10` (tracks `origin`). This document is the next-agent entry
point; it assumes no prior conversation. Full evidence is in
`docs/evidence/closeout_2026-12-10/D15_AND_PREFLIGHT_LEDGER_2026-12-10.md`.

## 1. What is in the tree now

### Code (all tested)

| Area | What changed |
|---|---|
| `hornlab_search/objective/replay.py` | `brief_content_hash` (schema `brief-content-v1`), `brief_content_payload`, `brief_source_provenance`, `Brief.content_hash()`. Hashes the fully resolved brief minus loader metadata `path`/`config`; unwraps `{config,brief}`; extracts `objective.version`; inline briefs report no source path. Legacy `Brief.brief_hash()` is untouched and still path-inclusive. |
| `hornlab_search/search/rundir.py` | Provenance keeps its fields and adds `brief_content_hash_schema`, `brief_source_path`, `brief_source_sha256`, `brief_source_reason`. |
| `hornlab_search/search/campaign_size_policy.py` | Keeps `resolved_brief_sha256` bit-for-bit (labelled `legacy-path-inclusive-v1`); adds `brief_content_hash`, schema and source fields. `admission_id` remains size-policy-only. |
| `hornlab_search/bo/metric_identity.py`, `design/generated.py`, `research/sources.py` | Docstrings only: these remain LEGACY identities; do not swap the new hash into them. |
| `tools/search_preflight.py` | `job_kind` (links-aware), HARD `single_design_search_budget`, content/generator/seed-hash/source/solver/optimizer identities, pair kinds, per-artifact load failures, globs, exit 0/1/2, `yaml.YAMLError` handling. |
| `tests/test_brief_content_identity.py` | 16 tests. |
| `tests/test_search_preflight_ab.py` | 25 tests. |

Focused suite (14 files): **180 passed, exit 0**. `ruff` clean on the three changed Python files.
The full offline suite was not run; run it before release if the branch is to be merged.

### Geometry packet (force-added despite `/scratch/` being ignored)

`scratch/closeout_queue_2026-12-10/geometry/`

- `briefs/home_two_way_80x50_xo900_w400_v1.yaml` — W400 v11 strict-CD brief
  (content `7d952879…`). Byte-identical tracked copy:
  `examples/briefs/home_w400_2026-12-11/home_two_way_80x50_xo900_w400_v1.yaml`.
- `briefs/home_two_way_80x50_room700_noncd_ref.yaml` — V2A non-CD reference (v7, content
  `0cd6e7fe…`).
- Nine configs: four optimization arms (`v2p`, `crowe_x`, `biradial`, `crowe_v2a`), four
  `budget: 1` seed baselines, one non-CD reference. Budgets 160/100/100/100; controls 1.
- `configs/followon/`: `v2p_broad_w400_cma.yaml` (9 DOF, budget 200, geometry-only 81/15),
  `crowe_x_expanded_w400_cma.yaml` (7 DOF chosen by measured activity, budget 140,
  geometry-only 96/0), `ath_native_s1s2_research.yaml` (2 DOF `s1`/`s2`, legacy ATH v4 brief,
  research-only, `resolve_geometry` 96/0).
- `GEOMETRY_REVIEW_2026-12-10.md`, `FOLLOWON_GEOMETRY_2026-12-10.md`,
  `SUCCESSOR_QUEUE_MAPPING_2026-12-10.md`.
- `QUEUE_w400_2026-12-10.yaml` — inactive 9-job spec: 5 `kind: command` baselines first, 4
  `kind: search` arms, `watchdog: false` on searches, `HORNLAB_GPU_LOCK: refuse`. Dry-run exit 0.

No successor queue YAML was created on purpose: a P3-only YAML would duplicate the staged F
campaign; a W400-J/W500-F mix would mix score identities. See mapping §9.

### Workflow

- Geometry prompt (both `.opencode/oh-my-opencode-slim.json` and the umbrella mirror) now requires
  whole-set verification, family-card references and exact commands.
- Project `orchestrator_append.md` routes queue-bound artifact sets to independent review and marks
  seed baselines as `kind: command`.
- `hornlab-search-economy` skill (`.claude` source + `.agents` mirror via
  `tools/agent/sync_skills.py`) covers baseline vs A/B, identity/budget equivalence, preflight ≠
  authorization. Plugin `doctor` exit 0.

## 2. Identity and comparison rules (do not violate)

- `brief_content_hash` is the content identity; `admission_id` is size policy only; do not use
  `resolved_brief_sha256` (path-inclusive) for identity.
- W400 brief `7d952879…`, W500 P3 brief `d5f27c72…`, canonical Home goal `752322463e35…`,
  V2A non-CD `0cd6e7fe…`: different score identities. Never rank or pool J across them.
- W400 configs optimize v11 **J**. The staged P3 campaign optimizes `home_w1_v1` **F** (D-21,
  opt-in). J and F are different optimization identities; use `terms.J_v11` for J in F runs.
- Promotion requires measured solved-mesh W < 400 mm; the exploration envelope (product x1.30) is
  not a hard product-box rejection.
- Historical provenance entries keep the old fallback `brief_content_hash`; new entries add
  `brief_content_hash_schema`. A resumed run can mix both under one key. Do not rewrite history.

## 3. Verification evidence

- 12/12 configs size-policy exit 0; `search_preflight --samples 0` over all 12 exits 0
  (7 optimization, 5 seed baselines, no WARN/HARD).
- Four control/CMA pairs: `pair_kind: seed_baseline` + `ab_seed_baseline` WARN (strict would exit 1).
- Actual routing: `hornlab-search search` on a pinned config exits 2; night `kind: search` exits 2;
  night `kind: command` + `run --config … --mode screen` exits 0; `run --dry-run` exits 0 with no
  solver (it builds the screen mesh by design).
- A/B identity false negatives are fixed and pinned: generator-block changes (`span`, `n_phi`,
  `n_s`, `wall_thickness`), no-brief target, `sigma0`, `popsize`, and `fitness` all warn;
  bounds-only remains `matched_ab`.
- Malformed YAML is a reported load failure (exit 2), not a traceback.
- Independent `horn-verifier`: two audit rounds, final **PASS**; no forbidden edits or tolerance
  relaxation.
- Design hashes: v2p `18a5c25adb1e`, crowe_x `fc403b07466a`, biradial `56aeac1d883a`, v2a/ref
  `ec6090705597`, ATH `b930c6c35b14`. Inherited mesh evidence is valid only for these unchanged
  seeds; the new boxes and any optimized designs are unmeshed.

## 4. Open decisions (owner / parent)

1. **Budget ruling.** W400: v2p 160 vs the 09 continuation's 15–30 valid trial; 100/100/100 vs
   120/120/80; hyb 185/165 vs the staged 150. Record the decision in
   `docs/plan/closeout_2026-12-10/01_DECISIONS.md` and update any queue before launch. Do not
   average.
2. **D-21 / successor identity.** If the W400 arms are to join the P3 **F** successor, create
   explicit W400+F variants (new identities) or record an owner exception to keep them as
   separate v11-J. Do not edit the J configs in place.
3. **V2A.** Hold, or explicitly isolate the strict-CD Home-goal hypothesis; the non-CD reference is
   a diagnostic (no constancy block) and is never raw-J ranked.
4. **Mesh authorization.** Full-mesh `search_preflight --samples 96` (no `--geometry-only`) plus
   `shape_check` screen/verify/final is pending for `v2p_broad` and `crowe_x_expanded`; ATH needs a
   legacy-cohort decision. Do not reuse seed evidence for optimized designs.
5. **Stale GPU lock.** `runs/.gpu.lock` names pid 39788 (no live process) and P1 is interrupted.
   Removal/restart is not authorized here; reconcile the controller state first.
6. **Brief path.** Scratch and `examples/briefs/home_w400_2026-12-11/…` are byte-identical; choose
   the tracked path for any future queue/provenance. Changing `brief_file` changes only the source
   path, not the content hash.
7. **Queue release.** `QUEUE_w400_2026-12-10.yaml` is inactive; the P3 night is staged, not
   executed. No launch is authorized by this handoff.

## 5. Reproduce

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv/Scripts/python.exe -m pytest tests/test_brief_content_identity.py tests/test_search_preflight_ab.py tests/test_tools_search_preflight.py tests/test_run_provenance.py tests/test_campaign_size_policy.py tests/test_search_zero_dimensions.py tests/test_obj_replay.py tests/test_brief_truth_replay.py tests/test_bo_metric_identity.py tests/test_bo_config_pool.py tests/test_research_provenance.py tests/test_directivity_guard.py tests/test_owner_rule_constant_angle.py tests/test_studies_v11_bayes_admission.py -q -p no:cacheprovider
.venv/Scripts/python.exe tools/search_preflight.py --samples 0 "scratch/closeout_queue_2026-12-10/geometry/configs/*.yaml" "scratch/closeout_queue_2026-12-10/geometry/configs/followon/*.yaml"
.venv/Scripts/python.exe tools/run_campaign_night.py --night scratch/closeout_queue_2026-12-10/geometry/QUEUE_w400_2026-12-10.yaml --dry-run
.venv/Scripts/python.exe -m hornlab_search.search.campaign_size_policy --config scratch/closeout_queue_2026-12-10/geometry/configs/v2p_compact_w400_cma.yaml
```

## 6. Do not

- Do not launch a GPU job, remove the lock, restart the GUI, or edit the executed/staged campaign
  in place.
- Do not rank J across briefs/objective versions, or F against J.
- Do not weaken the constant-angle rule, preflight gates, family limits or tolerances.
- Do not revert the concurrent fold-study/GUI/queue-lane working-tree changes; they are not part
  of this packet.
- Do not add a new family or objective version for this cleanup.

## 7. Where the evidence lives

- `docs/evidence/closeout_2026-12-10/D15_AND_PREFLIGHT_LEDGER_2026-12-10.md` — claim-by-claim
  ledger, command log, artifact hashes, compatibility note, blockers.
- `scratch/closeout_queue_2026-12-10/geometry/` — configs, briefs, report, follow-on doc, mapping,
  queue spec (committed but under the ignored scratch tree; use `git add -f` for future edits).
- `NOTES_FOR_SENIOR.md` — D-15 compatibility decision and the provenance resume hazard.
