# D-15 brief identity + preflight hardening — close-out ledger (2026-12-10)

Checkout: `C:/Users/hunte/Hrns/hornlab-search`, branch `task/closeout-scorer-queue-2026-12-10`,
HEAD `be6b5eb4` plus the uncommitted fixes described here. No commit, no push, no GPU job, no
solve, no new validation mesh (the routing probe's `run --dry-run` builds the existing screen mesh by
design and is not used as evidence). CPU-only checks; interpreter `.venv/Scripts/python.exe` (3.12.10) importing this
checkout. Working-tree dirt from other lanes (`docs/plan/closeout_2026-12-10/08…`, untracked
`09…/10…`, `docs/evidence/campaign_home_2026-12-11/gate_receipts.jsonl`,
`docs/evidence/fold_study_2026-12-10/`, and the fold-study docs at `docs/CONTINUITY.md`,
`docs/INDEX.md`, `docs/knowledge/**`, `docs/research/README.md`, `docs/evidence/CATALOG.md`,
`docs/knowledge/claims/KH-045_…`) was preserved untouched and is not part of this change set.

## 1. Brief content identity (Phase 3.2 / D-15)

| Claim | Verdict | Evidence |
|---|---|---|
| Canonical helper exists, additive | PASS | `objective/replay.py`: `BRIEF_CONTENT_SCHEMA = "brief-content-v1"`, `brief_content_hash`, `brief_content_payload`, `brief_source_provenance`, `Brief.content_hash()` |
| Resolved content, inherited `extends` included | PASS | payload uses the loader-resolved `raw`; `test_content_identity_tracks_inherited_extends_content` mutates the base file and the child hash moves |
| Independent of relative/absolute spelling and location | PASS | `test_content_identity_ignores_path_spelling_and_location`; same brief copied to `tmp_path` hashes identically |
| Sensitive to target / weights / objective / envelope | PASS | parametrised `test_content_identity_tracks_resolved_fields` + `test_content_identity_tracks_objective_block` |
| Stable under mapping key order | PASS | `test_content_identity_is_stable_under_key_order` |
| Same name, different content distinguishable | PASS | `test_same_name_different_content_is_distinguishable` |
| Source location and source-file bytes kept separate | PASS | `brief_source_provenance`; `test_source_provenance_is_separate_from_content`; live demo: renaming the non-CD brief changed only `brief_source_path`, content hash stayed `af71fa9a…` |
| Legacy `Brief.brief_hash()` unchanged | PASS | pinned `ce69cabf8c99eff4` for the relative home_goal w500 brief; absolute spelling still differs (the documented legacy defect) |
| Legacy 12-char catalog/recipe hashes unchanged | PASS | `design.generated.brief_hash` and `research.sources.brief_hash` keep their rule (docstrings now say LEGACY); `test_legacy_identities_stay_intact` |
| Score/BO identity not rewritten | PASS | `bo/metric_identity.score_payload` still takes `brief_hash` as an opaque token; docstring now forbids swapping it in place |
| Size-policy diagnostic additive | PASS | `campaign_size_policy.describe` keeps `resolved_brief_sha256` bit-for-bit (now labelled `legacy-path-inclusive-v1`) and adds `brief_content_hash`, `brief_content_hash_schema`, `brief_source_path`, `brief_source_sha256`, `brief_source_reason`; `test_size_policy_describe_adds_content_identity_additively` |
| Run provenance additive | PASS | `rundir.write_run_provenance` keeps its field set and adds schema/source fields; new runs now hash the same resolved content as the Brief form (version included) |
| Compatibility decision recorded | PASS | `NOTES_FOR_SENIOR.md` section "2026-12-10 (code agent, Phase 3.2 / D-15)" |

Tests: `tests/test_brief_content_identity.py` (16 cases). No historical identity field was removed or
re-valued; new fields are additive.

**Follow-up correction (same day).** The first landed helper omitted `objective.version` when called
with the production raw dict, so `brief_content_hash(Brief)` and `brief_content_hash(dict)` differed.
The payload now extracts `objective.version` from the resolved block (then `objective_version`, then
the loader default 1), making the Brief and dict forms identical:
`test_brief_object_and_raw_dict_hash_identically` and
`test_blockless_brief_defaults_version_one_for_both_inputs`. New values therefore differ from the
first day's fallback (W400 CD brief `7d952879…`, V2A non-CD brief `0cd6e7fe…`); recorded historical
files are untouched and every legacy field (`Brief.brief_hash`, `resolved_brief_sha256`, the 12-char
catalog hashes, score identity) is preserved.

**Live matrix (13 configs).** For all nine W400 configs, the three follow-ons, and the staged P3
`v2a_fit.yaml`, `brief_content_hash(Config.brief) == brief_content_hash(brief_from_config(path))`.
Extracted versions 11 / 7 / 4 as appropriate; content IDs: W400 `7d952879…`, V2A non-CD
`0cd6e7fe…`, P3 W500 `d5f27c72…`, legacy ATH `efffcf7d…`; source-file sha prefixes
`1889ee16…` (W400) / `40cf659e…` (V2A non-CD) / `f289e93c…` (P3 W500) / `b0884ca7…` (legacy ATH).
The W400, W500 and non-CD briefs are therefore
three distinct score identities.

**Historical provenance caveat.** Existing `runs/*/provenance.json` entries written before this
correction carry the old fallback value under `brief_content_hash`; new entries use the canonical
value and add `brief_content_hash_schema: brief-content-v1`. A resumed run will therefore mix the
two value schemes under one key. Historical files are not rewritten; readers must key on the schema
field (or on a run-start event) rather than assuming one value scheme per file.

## 2. Preflight, A/B and batch gate

| Claim | Verdict | Evidence |
|---|---|---|
| Brief identity is content, not name | PASS | `_arm_identity` stores `brief_content` from `objective.replay.brief_content_hash`; name only in the report |
| Generator identity, source, fidelity, start, optimizer, budget compared | PASS | nested identities now include the seed design hash, a canonical full generator-block hash, target/weights when no brief is present, the full optimizer block (`algorithm`, `restarts`, `fitness`, `warm_start`, `sigma0`, `popsize`, `tolfun`, `infeasible_penalty`), and the solver fields `dof_per_triangle`/`gmres_tol`/`cuda_fused`/`timeout_s`; registry digest remains where the family exposes it |
| `job_kind` from the production, links-aware dimension count | PASS | `_check_job_kind` uses `cma.free_search_keys`; global preflight over the 9 configs reports `optimization (9/5/8/4)` for the four CMA arms and `seed_baseline (0)` for the five single designs |
| Zero-dim + search intent is HARD | PASS | `single_design_search_budget` for budget>1/restarts/qd/surrogate/warm_start/prefetch; the legitimate controls (budget 1) stay INFO |
| Pair classification and warnings | PASS | `pair_kind` precedence `seed_baseline` → `seed_variance_replication` → `cross_family_benchmark` → `cross_brief_diagnostic` → `matched_ab` → `unmatched`; every non-matched pair still WARNs. Four live pairs report `seed_baseline` + `ab_seed_baseline` WARN, exit 0 (exit 1 under `--strict`) |
| Batch reports every artifact incl. load failures | PASS | mixed valid + missing and mixed valid + malformed YAML: valid table printed, `### load failures` lists the path/error, `Result: exit 2`; `yaml.YAMLError` is caught in both the batch and `--ab` loads |
| Globs supported without changing literal order | PASS | expansion only when the literal path is absent; `test_literal_path_wins_over_glob_expansion` |
| Exit codes preserved | PASS | 0 ok; 1 HARD/strict WARN; 2 load failure |
| Directivity file-brief branch actually parses | PASS (fixed during audit) | pre-existing missing `import yaml` in `_load_brief_raw` silently disabled the check for `brief_file:` briefs; fixed and pinned by `test_file_brief_branch_is_readable` |
| Actual routing, not preflight inference | PASS | `hornlab-search search` on the pinned v2p control: exit 2, `search REFUSED ... zero free dimensions`; night `kind: search` with the same config: exit 2, `ZERO-DIM job ... search REFUSED`; night `kind: command` with `run --config ... --mode screen`: exit 0; `run --dry-run`: exit 0, `dry-run OK: no solver was launched` (the dry-run builds the screen mesh by design, 0.8 s CPU; not a validation) |

Tests: `tests/test_search_preflight_ab.py` (25 cases), plus the focused set below.

Known limits (documented, not hidden): `search.links` is not itself an identity field (its
dimension effect is); `--samples > 0` still samples the unreduced `DesignSpace` on links configs
(pre-existing); `_write_stream` only falls back to backslash-escaped output when the console cannot
represent a character (normal output is byte-identical).

## 3. Geometry packet

Location: `scratch/closeout_queue_2026-12-10/geometry/`.

| Claim | Verdict | Evidence |
|---|---|---|
| Nine configs load and pass size policy | PASS | `campaign_size_policy --config <yaml>` exit 0 ×9, shared `admission_id ef891c31…` |
| Seed design hashes unchanged by text corrections | PASS | v2p `18a5c25adb1e`; crowe_x `fc403b07466a`; biradial `56aeac1d883a`; v2a `ec6090705597`; ref equals the v2a seed |
| Biradial naming corrected | PASS | `name`/description say landscape (seed 364 W × 310 H); filename keeps the historical label with an explicit note; corner caveat (h_rm 175 / v_rm 180 may be portrait) stated |
| Budgets resolved | PASS | v2p 160, crowe_x 100, biradial 100, v2a 100, controls 1 |
| Controls are seed baselines, not A/B arms | PASS | report/config headers/queue say `seed_baseline`; `--ab` warns `ab_seed_baseline` |
| V2A labelled Home-goal hypothesis | PASS | strict-CD brief unchanged in the 8; report labels it a hypothesis, not a like-for-like CD arm |
| Non-CD reference prepared separately | PASS | `briefs/home_two_way_80x50_room700_noncd_ref.yaml` (objective v7, content hash `0cd6e7fe…`) + `configs/crowe_v2a_compact_w400_noncd_ref.yaml` (same physical seed `ec6090705597`); cross-brief diagnostic, never raw-J ranked |
| v2p scope documented honestly | PASS | narrow FAV-010 refinement (W370-399/H300-365); the handoff's W350-399/H280-375 exploration was not used |
| Crowe-X expansion / ATH s1/s2 resolved | BLOCKED (documented) | exact missing authorisations and required full-mesh/DOF validation in report §5.1; no follow-on config invented |
| Queue specification | PASS | `QUEUE_w400_2026-12-10.yaml`: 5 `kind: command` seed baselines first, then 4 `kind: search` arms; `HORNLAB_GPU_LOCK: refuse`; `watchdog: false` on the four exploration searches; `--dry-run` exit 0, 9 jobs |
| Mesh status | PASS (inherited) | no new mesh validation; earlier screen/verify evidence retained only because the design hashes are unchanged. The routing probe's `run --dry-run` mesh is not evidence |

### 3.1 Follow-on configurations (created and geometry-only validated)

| Config | Free dims | Seed hash | Geometry-only sample | Budget | Class | Status |
|---|---|---:|---|---:|---|---|
| `configs/followon/v2p_broad_w400_cma.yaml` | 9 | `18a5c25adb1e` | 81/96 valid, 15 refused (W<=H corners + apex) | 200 | W400 v11-J optimization arm | HOLD: mesh + queue |
| `configs/followon/crowe_x_expanded_w400_cma.yaml` | 7 | `fc403b07466a` | 96/96 valid | 140 | W400 v11-J optimization arm | HOLD: mesh + queue |
| `configs/followon/ath_native_s1s2_research.yaml` | 2 | `b930c6c35b14` | 96/96 valid (`resolve_geometry`) | 100 | legacy objective-v4 ATH research | RESEARCH-ONLY |

All three: size policy exit 0, `search_preflight --samples 0` exit 0 with the stated free dimensions.
Parent re-ran `--samples 96 --geometry-only` on the two rows arms and reproduced the counts exactly
(v2p 81 valid / 15 refused, predicted 168.75 valid of 200; crowe_x expanded 96/0).
Parent spot-checks reproduced the Crowe-X neutral-parity numbers exactly (`sf_amt=0`
374.4943×259.0523×183.1697; `r_lip=0` 324.5148×232.3431×183.0; axisymmetric 346.6867×346.6867×183.0)
and the seed extents 352.5919×254.0386×183.1946. The compact `shape_check` 346×248 and the rows
`envelope_extents` 352.59×254.04 are the same seed with identical knobs: inner mouth versus
inner + 3 mm shell per side, not a design change. No validation mesh was run (the routing probe's
dry-run mesh is not counted); the two optimization arms'
full-box mesh/DOF evidence is pending, and the ATH arm is not Home-comparable (one native wall
angle).

## 4. Agent workflow

| Change | Verdict | Evidence |
|---|---|---|
| Geometry prompt requires whole-set verification, family-card references, exact commands | PASS | identical added sentence in `.opencode/oh-my-opencode-slim.json` and `Hrns/.opencode/oh-my-opencode-slim.json` (verified equal after the canonical-root prefix) |
| Orchestrator routes queue-bound artifact sets to independent review; seed baselines use `kind: command` | PASS | `.opencode/oh-my-opencode-slim/orchestrator_append.md` project-rules block |
| Search-economy skill covers baselines, identity/budget A/B, preflight ≠ authorization | PASS | `.claude/skills/hornlab-search-economy/SKILL.md`; `tools/agent/sync_skills.py` mirror regenerated; `--check` exit 0 |
| Plugin config still valid | PASS | `doctor` exit 0 in project and umbrella scopes |

## 5. Command log (exact interpreter: `.venv/Scripts/python.exe`)

| # | Command (abridged paths) | Exit | Observed |
|---|---|---|---|
| 1 | `pytest tests/test_brief_content_identity.py tests/test_search_preflight_ab.py tests/test_tools_search_preflight.py tests/test_run_provenance.py tests/test_campaign_size_policy.py tests/test_search_zero_dimensions.py tests/test_obj_replay.py tests/test_brief_truth_replay.py tests/test_bo_metric_identity.py tests/test_bo_config_pool.py tests/test_research_provenance.py tests/test_directivity_guard.py tests/test_owner_rule_constant_angle.py tests/test_studies_v11_bayes_admission.py -q -p no:cacheprovider` | 0 | 180 passed |
| 2 | `tools/search_preflight.py --samples 0 "scratch/.../configs/*.yaml" "scratch/.../configs/followon/*.yaml"` | 0 | 12 artifacts; 7 `optimization`, 5 `seed_baseline`; no WARN/HARD |
| 3 | `tools/search_preflight.py --samples 0 --ab <control> <cma>` ×4 | 0 each | `pair_kind: seed_baseline`; `ab_seed_baseline` WARN; `--strict` would exit 1 |
| 4 | `tools/search_preflight.py --samples 0 <valid> <missing-or-malformed>` | 2 | valid table + `### load failures` + `Result: exit 2`; malformed YAML no longer tracebacks |
| 5 | `python -m hornlab_search.search.campaign_size_policy --config <yaml>` ×9 | 0 ×9 | shared `admission_id ef891c31…` |
| 6 | `tools/run_campaign_night.py --night scratch/.../QUEUE_w400_2026-12-10.yaml --dry-run` | 0 | 9 jobs: 5 command baselines then 4 search arms |
| 7 | `DesignSpace.from_config(load_config(p)).seed.hash()` ×9 | 0 | v2p `18a5c25adb1e`, crowe_x `fc403b07466a`, biradial `56aeac1d883a`, v2a/ref `ec6090705597` |
| 8 | `tools/agent/sync_skills.py --check` | 0 | 17 skills match |
| 9 | plugin `doctor` (project + umbrella) | 0 | preset `ollama-cloud-flash` valid |
| 10 | `.venv/Scripts/hornlab-search.exe search --config scratch/.../v2p_compact_w400_control.yaml --runs-dir <temp>` | 2 | `search REFUSED ... zero free dimensions`; no run subdirectory; the empty runs root was removed |
| 11 | `tools/run_campaign_night.py --night <pinned-as-search>.yaml --dry-run` | 2 | `ZERO-DIM job pinned_as_search: search REFUSED ...` |
| 12 | `tools/run_campaign_night.py --night <pinned-as-command-run>.yaml --dry-run` | 0 | command job accepted with `run --config ... --mode screen` |
| 13 | `.venv/Scripts/hornlab-search.exe run --config <pinned> --mode screen --dry-run` | 0 | `dry-run OK: no solver was launched` (screen mesh built, 0.8 s, by design) |
| 14 | `tools/search_preflight.py --samples 0 --ab <crowe_x base> <span: half>` | 0 | `pair_kind: cross_family_benchmark`; WARN names `generator.block_hash` d307… != f161… |
| 15 | `tools/search_preflight.py --samples 0 --ab <v2p J> <same + fitness: home_w1_v1>` | 0 | `pair_kind: unmatched`; WARN `optimizer.fitness: 'home_w1_v1' != ''` |

## 6. Remaining issues, decisions and release blockers

1. **Budget conflict (owner decision).** `docs/plan/closeout_2026-12-10/09_SENIOR_ORCHESTRATOR_CONTINUATION.md`
   §P3 says Crowe-X 120, biradial 120, V2A 80 and a 15–30 v2p trial; this packet retains v2p 160
   (current directive) and 100/100/100 for the others. The queue is not active.
2. **v2p sigma0 = 0.07** still has no run history; the handoff asks for a 15–30 valid trial.
3. **Crowe-X expansion** and **native ATH s1/s2** are now explicit follow-on configs
   (`scratch/closeout_queue_2026-12-10/geometry/configs/followon/`) with geometry-only evidence
   (`FOLLOWON_GEOMETRY_2026-12-10.md`). Full-mesh/DOF validation and queue authorization remain
   holds; the native ATH arm is research-only and not Home-comparable.
4. **Non-CD reference identity.** It keeps the inherited v7 law's `f0 = 700 Hz`; the filename no
   longer claims 900. Its screen grid is 18 points (v11 W400: 24), so cross-brief comparison must
   use shared frequencies or verify/final, never screen `physical_id` equality.
5. **V2A generator envelope.** `crowe_hv_area_aspect_v1.materialize()` still reads the raw product
   envelope even with `enforce: false`; the pinned reference is inside, the exploratory ceiling is
   not exercised by V2A. Existing generator behavior, unchanged.
6. **Preflight sampling on links configs** still uses the unreduced `DesignSpace` (pre-existing).
7. **Scratch is gitignored.** The geometry packet will not appear in `git status`; stage/copy it if
   it is to be committed.
8. **No queue release.** No GPU launch is authorized; the queue spec is a validated, inactive draft.
9. **Score-identity split (successor queue).** The W400 configs optimize v11 J; the staged P3
   campaign optimizes `home_w1_v1` F (D-21 opt-in; the MANIFEST's "every new search uses F" is
   scoped to that campaign). J and F are different optimization identities and the W400 and W500
   briefs are different score identities: never pool or rank them. A successor queue must pick one
   identity, or add explicit W400+F variants (new identities), rather than mixing rows.
10. **Stale GPU lock confirmed, not removed.** `runs/.gpu.lock` names pid 39788
    (`n420_2964_fit`, started 21:24 ET); no such process is alive. Removal is not authorized.
    Reconcile the controller/lock state before any future queue.

## 7. Artifact hashes (sha256[:16])

| Artifact | sha256[:16] |
|---|---|
| `hornlab_search/objective/replay.py` | `CCC2450F550F0A76` |
| `hornlab_search/search/rundir.py` | `8B258E2EA49112F5` |
| `hornlab_search/search/campaign_size_policy.py` | `2384DCD3071A8952` |
| `hornlab_search/bo/metric_identity.py` | `FB75B3DDB9EEBFDE` |
| `hornlab_search/design/generated.py` | `2648D70F4873C484` |
| `hornlab_search/research/sources.py` | `FA1F58135A2D2614` |
| `tools/search_preflight.py` | `C96A0B548674B872` |
| `tests/test_brief_content_identity.py` | `D59B265FD03D6350` |
| `tests/test_search_preflight_ab.py` | `3B4023676DBCDB63` |
| W400 brief (`briefs/home_two_way_80x50_xo900_w400_v1.yaml`) | `1889EE16D456A490` |
| V2A non-CD brief (`briefs/home_two_way_80x50_room700_noncd_ref.yaml`) | `40CF659E593B6EEE` |
| `GEOMETRY_REVIEW_2026-12-10.md` | `89E3E9F985749F34` |
| `FOLLOWON_GEOMETRY_2026-12-10.md` | `A276A60691341F6F` |
| `QUEUE_w400_2026-12-10.yaml` | `03A30BB973316B44` |
| `configs/followon/v2p_broad_w400_cma.yaml` | `8BDA600F2B5BFFED` |
| `configs/followon/crowe_x_expanded_w400_cma.yaml` | `D1F7102917F4B7FB` |
| `configs/followon/ath_native_s1s2_research.yaml` | `9DC9F86BD788190A` |
| `SUCCESSOR_QUEUE_MAPPING_2026-12-10.md` | `B957917ABFB4D716` |

Hashes are recomputed after the final edit. No successor queue YAML was created (decision recorded in
the mapping, section 9: a P3-only YAML would duplicate the staged F campaign; a W400-J/W500-F mix
would mix score identities).
