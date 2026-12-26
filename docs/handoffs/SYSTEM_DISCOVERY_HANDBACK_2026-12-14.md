# System discovery / CPU workflow - handback to parent, installed science and campaign

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

2026-12-14. Author: CPU discovery lane (G1/G2/G7 -> A1/A2 in
`docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md` §7). Final bounded
release pass completed. **Integration addendum (parent, later on 2026-12-14):** the discovery
slice is now committed on `task/rev55-sci-2026-12-11` as `afc6e975` (API),
`349c74f2` (GUI), `934d4b70` (oracle/runner/receipts) and `cf12ede2` (UI evidence); the two
prerequisites this handback missed (`horn_assets.py` `run_aliases`, `bass_reference.py`
`rectangular_boxes`) landed in another integrator's batch `2209ee71`. See the end of this file and
`SYSTEM_INTEGRATION_STATUS_2026-12-14.md`. Statements below describing the tree as uncommitted are
the historical lane report. HEAD `080be154` below was the pass start, not current HEAD.

## 1. Ownership and files touched in this slice

| file | digest (sha256, first 16) | owner |
|---|---|---|
| `tools/system/archive_pilot_2026_12_14.py` | `c49047d19706e95f` | this lane |
| `docs/evidence/archive_pilot_2026-12-14/README.md` | `ddfd5cee45e5e27b` | this lane |
| `docs/evidence/archive_pilot_2026-12-14/reproduced/pilot_{12,24}.json.gz` | `47c239ad...`, `f73f47df...` | this lane (re-taken at final bytes) |
| `hornlab_search/system/portfolio.py` | `c1b3b564afcc0685` | this lane (archive library) |
| `tests/system/test_portfolio.py` | `afdcd7dcfc59228b` | this lane |
| `docs/evidence/fixed_preview_ui_2026-12-14/` | new (README `427c10e0...`, summary `be28e097...`) | this lane |
| `docs/evidence/archive_discovery_ui_2026-12-14/` | new (README `f68873ee9528df1e...`, summary `7c05a0a6...`) | this lane |
| `hornlab_search/gui/static/hw_new.js` | `a6cfc51e36d749a5` | this lane (UI); review hunk |
| `tests/gui_hw_lifecycle.mjs` | `cf0e873c3fa35f00` | this lane |
| `hornlab_search/gui/server.py` | `9b8298ff0d3f8848` | **parent-owned route hunk** (+11 lines: two fixed-preview routes from the earlier wave, one archive route) |
| `hornlab_search/gui/static/app.js` | `0873e7c56242b171` | **parent-owned** (import + one route line) |

Required **uncommitted prerequisite not authored here** (see §10): `hornlab_search/system/
bass_reference.py` `1a27ce40595d7367` (+666 lines, `rectangular_boxes`). HEAD `fixed_preview.py`
already calls `bass.rectangular_boxes`, so HEAD alone cannot run the preview path; this file must
land before or with commit 2. Other working-tree modifications (`fixed_preview.py`, `placement/
preview.py`, `horn_assets.py`, `types.py`, the default spec's four comment lines) are **not**
required by this slice (verified in a clean tree, §10).

Not touched, as instructed: `search/speaker_fitness.py`, `system/calibration.py`,
`system/crossover_study.py`, `system/speaker_solve.py`, dispatch/cache authorization, campaign
scheduling/S3/fitness, freestanding placement policy. No GPU, solve, stage, native mesh, install, job,
push or live-server restart was performed.

## 2. Completed evidence

### 2.1 Archive Pareto receipts (items 2-3)

- `front_bruteforce_full_group_candidates` is now **measured PASS**, not inferred:
  `preview_archive(include_candidates=True)` exposes the producer's own rows and each group's front
  is compared with `portfolio.bruteset_front` over them. **16/16 groups (654 rows / 4,410 candidates)
  and 20/20 groups (968 rows / 8,946 candidates), 0 mismatched, 0 stray, fronts identical to the
  one-shot.**
- Population is reproducibly pinned: `--from-receipt` reloads the exact run/design/asset list and
  rejects any observation whose bytes no longer hash to the recorded digest. The two reproduction
  claims are kept separate: **N=12 is an exact replay** (same `output_sha256` `96fa5cbf…c14e`);
  **N=24 is front agreement under one accepted input change** (counts, groups and all 20 fronts are
  row-identical, but the receipt hash differs because one observation digest moved and was accepted
  with `--accept-observation-drift`). N=24 is not a byte-identical replay and is not cited as one.
  The `reproduced/` receipts were re-taken in this pass at the final `portfolio.py` bytes; N=12 still reproduces `96fa5cbf…c14e`, so the discovery-wrapper changes did not alter the evaluator.
- Row accounting reconciles the two numbers the handoff asked about:

  | quantity | N=12 | N=24 | key |
  |---|---|---|---|
  | front rows | 654 | 968 | one row per surviving candidate per group |
  | distinct rows | 624 | 938 | `(driver, placement, hz, axes)`; observation not part of identity |
  | duplicate rows | 30 | 30 | same candidate reported by two observations, ties kept |
  | distinct assemblies | 234 | 377 | `placement` = box `assembly_sha256` |
  | per-group assembly sum | 624 | 938 | same assembly can appear in several groups |

- The synthetic fixture pilot (`docs/evidence/freestanding_archive_pilot_2026-12-14/`) is explicitly
  separated in the real pilot's §10; its 108-pair counts belong to two synthetic assets only.

### 2.2 Fixed-preview release evidence (item 1)

Durable receipt: `docs/evidence/fixed_preview_ui_2026-12-14/` (summary.json, three screenshots,
exact script). Isolated server port 8799 / PID 23004 (same process as the discovery receipt), real
HTTP, 19 drivers, **0 job POSTs** (the only other POST, `/api/hw/fixed-asset`, is a read-only exact
lookup), HTTP 400 on an unknown design, cancel aborts, no overflow or page errors at 390/768/1440.
Controls remain in `docs/evidence/fixed_preview_controls_2026-12-14/` (legacy flush: 438 panel
placements / 1,752 pairs / mouth 211.24 mm; freestanding: 1,314 poses / 5,256 pairs).

### 2.3 Deterministic cohort and read-only discovery UI (items 4-6)

- `portfolio.select_cohort(root, n, scan_limit, deadline)` - deterministic `archive_cohort_v1`:
  existing `select_diverse_assets` round-robin over `(family, brief)`, asset-id order, one
  occurrence per `design_hash`, no RNG; returns exact sources, observation digests,
  `inventory_sha256` and `policy_sha256`; refuses out-of-range `n` or a window that cannot supply
  it. The optional `deadline` (absolute `time.monotonic()`) charges inventory+selection to the
  caller's budget. `scan_limit=None` is retained for explicit internal research.
- `portfolio.archive_discovery(root, body)` - one bounded preview (freestanding, `limit=8`,
  single-flight lock) inside **one cooperative deadline** that starts before inventory selection;
  the preview receives only the remaining time. Public inputs are bounded: `n` 1-24, `limit` 1-64,
  `batch_size` 1-24, `budget_s` 5-900, `scan_limit` 1-2000 (no `None`, no unbounded value). It
  **fails closed** if any digest selected during cohort discovery differs from the digest actually
  evaluated, if a selected row could not be re-read, or if the input set collapsed. Returns a compact
  report without evidence payloads; no job, no write.
- `#/hw/discover` page (third mode in Horn + woofer): 8/12/24 presets, exact cohort sources, per-group
  fronts with driver/XO/spacing/F3/footprint/worst-plane/source, refusals, policy digests, explicit
  "no job was created" status and a cancel control.
- Live isolated receipt: `docs/evidence/archive_discovery_ui_2026-12-14/` - 8 observations, 623
  rendered rows, 8/8 observations have a source row, all 7 distinct front observations resolve to a
  `run/design/asset_id`, exactly 1 discovery POST per width, **0 `/api/jobs` POSTs**, 0 other writes,
  no overflow/errors at 390/768/1440. Request echo `n=8, limit=8, batch_size=3, budget_s=120,
  scan_limit=200`. Server refusals: `n=25`, `n=0`, missing spec -> 400.
- Node lifecycle: `node tests/gui_hw_lifecycle.mjs` exit 0 (mount, 12/24 switch, error banner,
  cancel discards a late payload, zero job posts). Focused slice set: **76 passed** (18 of them in
  `test_portfolio.py`). Integrated §10 gate at the final bytes: **526 passed, 3 skipped, exit 0**
  with `HORNLAB_REQUIRE_CAPABILITIES=1` (the 3 skips are the gated real-Boundary-Lab staging tests).
- Scaling: 24 stays the cap. Measured case for a later 64 in
  `docs/evidence/archive_discovery_ui_2026-12-14/SCALING_PROPOSAL.md` (24 -> 20.9 s, 26 groups;
  projection ~36 s / ~0.8 GiB at 64; GUI stays at 24).

## 3. Handback A - Boundary Lab producer provenance (to installed science D0/D1/G3)

**Finding:** the terminal gate requires a top-level `producer_commit` that Boundary Lab never writes.
It is therefore unsatisfiable, not merely conservative.

- Producer schema (BL checkout `15f9a89`, `docs/advanced/BEAT Run Provenance.md`): results carry
  `diagnostics.engine_provenance` with `repository_revision` (engine checkout HEAD or null),
  `repository_dirty`, `source_files_sha256`, `source_sha256`.
- Headless manifest (`src/blab/headless.py:427-455`): `schema: boundary-lab-headless-result` plus
  `engine_runs: []`, each result appending its `engine_provenance`; speaker-package manifests
  preserve `provenance.engine_runs`. There is no `producer_commit` key anywhere.
- Our reader: `calibration.py:202` `TERMINAL_PRODUCER_COMMIT_FIELD = "producer_commit"`, read at
  `:333`, refusal text at `:1400` ("Boundary Lab 0.5.0 does not write it").
- Retained artifacts: the two stored manifests under `system_runs/system/bl_ref_case/` are dated
  2026-11-18 and have no `engine_runs` key (the feature postdates them), so today's refusal is
  still correct on the bytes.

**Recommendation (not implemented here):** bind identity to `engine_runs[*]` -
require a non-empty `engine_runs`, read `source_sha256` as the content identity and
`repository_revision` as the revision, record `repository_dirty`, and refuse
`..._PRODUCER_PROVENANCE_MISSING` only when the hashed artifact has none. Keep the byte binding and
the reader-pin-as-metadata rule unchanged. A synthetic identity test proves parsing only; all
transfer/voltage/passive/support checks stay separate.

## 4. Handback B - Installed-reuse authority (to campaign S)

**Finding:** `speaker_fitness.verified_cache_decision` (`:444`) gates on a non-empty `authorized_by`
string (`:487-490`). Nothing in the repository is a trusted grant authority, so the string is
**attribution, not authority**. No production caller wires it; the campaign path passes no guard and
is textually unchanged.

**Recommendation:** keep unattended dispatch disconnected. If a production route ever exists, bind to
an owner-written grant file that names the request digest and case dir (verified byte-wise), not a
caller string. The readiness doc (§7, campaign S row) already directs attribution-only.

## 5. Handback C - In-place run rewrites break pinned identities (to campaign A + parent)

Between 2026-12-14 08:21 and 12:39 another lane rewrote:

- **11 `runs/*/run.json`** files, and
- **301 design-level files** (`response.npz`, `mesh.msh`, `design.json`, `status.json`) across **15**
  run directories (including `runs/analysis` and `runs/senior_verify_2026-12-14`).

Consequence found while pinning the N=24 pilot: observation
`20261211T160728Z-screen-b0a825/a9ecc7dd6b35` changed `observation_digest` from `ae9863fb…` to
`f1f4a8b5…` because `run.json` (08:56:46) and `config.yaml` (08:22:58) were rewritten; its
design/mesh/response bytes were untouched and the 20 group fronts are row-identical. The reproduced
receipt records this in `pinned_drift`; `--accept-observation-drift` is required to proceed.

**Recommendation:** treat run-level files as immutable after a receipt (append-only corrections or a
sidecar), and make any cache/checkpoint binding state whether it covers run metadata or only design
bytes. Otherwise pinned replays, observation-keyed checkpoints and B2 verified keys can silently miss.
This lane changed no run file.

## 6. Handback D - Capability matrix traces (parent + R) - corrected 2026-12-14

Retained invocation: production `.venv`, full offline matrix, `-n 6 --dist loadscope`,
`HORNLAB_GPU_LOCK=refuse`, `HORNLAB_BL_REAL_TESTS=0`, BLAS/XLA thread caps at 1. The retained log
is `%TEMP%\matrix_prod.txt` (341,646 bytes, 2026-12-14 11:53:40, sha256
`a5187348adfa08324b3099db06e5e1953e23e57f2a7014d09bc773d5fd3c37c0`); the exit record is
`%TEMP%\matrix_exit.txt` = `MATRIX_EXIT=1`. Verbatim summary line:

```
60 failed, 8224 passed, 36 skipped, 6 warnings, 4 errors in 761.69s (0:12:41)
```

This **corrects the earlier handback** (it said 8,225 passed / 61 failed / 3 errors). The 64
non-passing outcomes split as follows:

- **62 capability** (58 failures + all 4 errors): `capability_missing` /
  `metric_engine_unavailable` in 13 metric-study/BO modules. The 4 errors are the
  `test_bo_metric_constraints.py` module fixture (`fit_metric_model` returns `unavailable`).
- **1 data-dependent**: `test_home_fitness_support.py:384` expects 127 saved cohort responses and
  finds 669 (`runs/` is present locally and gitignored); assertion text `assert 669 == 127`.
- **1 live-lock collision, not a code failure**: `test_search_cli.py:55` asks `verify` for exit 1
  and gets 3. Captured stderr on the retained log: `GPU busy: hunte running "hornlab-search run
  ... --mode verify ..." (pid 33140) since 2026-12-14T11:41:03`. A concurrent GPU solve held
  `runs/.gpu.lock` while the matrix ran with `HORNLAB_GPU_LOCK=refuse`, and `verify` refused with
  exit 3. With the **same** refuse policy and no live holder the test passes today:
  `1 passed in 0.59s` (no lock file present). So the precise condition is refuse **and** a live
  holder, not the environment variable alone.
- Zero failures touch the system-discovery files.

**Bayesian lane correction.** The earlier statement that no `bayes-venv` exists is **withdrawn**.
The sanctioned lane is `C:\Users\hunte\Hrns\oc-wt\bo-study\bayes-venv\Scripts\python.exe`; an
independent check on 2026-12-14 imported the canonical checkout with Torch 2.14.1+cpu, BoTorch
0.18.1 and GPyTorch 1.15.2, and 14 selected BO tests passed there. This lane installed nothing and
proposes no new environment. The 62 capability outcomes above are therefore a **lane-composition
fact** (production `.venv` has no Torch/BoTorch), not a missing dependency and not a discovery
release blocker. Do not install BoTorch into production `.venv`; run those modules in the
sanctioned lane.

## 7. Exact commands run

```powershell
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'
$env:HORNLAB_GPU_LOCK='refuse'; $env:HORNLAB_BL_REAL_TESTS='0'

# reproduced receipts (pinned)
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 12 `
  --from-receipt docs/evidence/archive_pilot_2026-12-14/pilot_12.json.gz --out scratch/archive_reproduced_2026-12-14
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 24 `
  --from-receipt docs/evidence/archive_pilot_2026-12-14/pilot_24.json.gz `
  --accept-observation-drift --out scratch/archive_reproduced_2026-12-14

# focused slice gate (final bytes)
.venv\Scripts\python.exe -m pytest -o addopts="" -q -rs -p no:cacheprovider `
  -m "not native and not gpu and not slow and not crosscheck" `
  tests/system/test_portfolio.py tests/system/test_fixed_preview.py `
  tests/system/test_gui_hw_new.py tests/test_gui_hw_lifecycle.py
node tests/gui_hw_lifecycle.mjs

# integrated §10 gate (final bytes; 526 passed, 3 skipped, exit 0)
.venv\Scripts\python.exe -m pytest -o addopts="" -q -rs -p no:cacheprovider `
  -m "not native and not gpu and not slow and not crosscheck" `
  tests/system/test_fixed_preview.py tests/system/test_preview_identity.py `
  tests/system/test_rectangular_enclosure.py tests/system/test_installed_basis_audit.py `
  tests/system/test_bass_reference.py tests/system/test_woofer_seed.py `
  tests/system/test_compatibility.py tests/system/test_gui_hw_new.py `
  tests/test_gui_hw_lifecycle.py tests/system/test_angular_match.py `
  tests/system/test_stage_plan.py tests/system/test_stage_packet_verification.py `
  tests/system/test_freestanding_e2e.py tests/system/test_bl_stage.py `
  tests/system/test_crossover_study.py tests/system/test_dsp_complex.py `
  tests/system/test_funnel.py tests/system/test_portfolio.py `
  tests/system/test_calibration.py tests/test_rev6_speaker_fitness.py `
  tests/test_rev6_speaker_score.py tests/test_metrics_acoustic_v2.py `
  tests/system/placement tests/system/test_horn_assets.py

# isolated live checks (server on 8799, production .venv, owner 8765 untouched)
node scratch/live_discovery_browser_2026-12-14/live_check.cjs
node scratch/live_preview_browser_2026-12-14/live_check.cjs

# canonical matrix (read-only classification; no dependency change)
.venv\Scripts\python.exe -m pytest -o addopts="" -q -p no:cacheprovider `
  -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope
```

## 8. Proposed scoped commits (parent stages; this lane does not commit)

1. `test(system): full-group Pareto oracle and row accounting for the archive pilot` -
   `tools/system/archive_pilot_2026_12_14.py`, `docs/evidence/archive_pilot_2026-12-14/{README.md,reproduced/*}`.
2. `feat(system): deterministic archive cohort and read-only discovery API` -
   `hornlab_search/system/portfolio.py`, `tests/system/test_portfolio.py`. **Prerequisite:** the
   uncommitted `hornlab_search/system/bass_reference.py` (`rectangular_boxes`) must already be in
   the tree; HEAD `fixed_preview.py` calls it and fails without it (§10).
3. `feat(gui): read-only archive discovery page` - `gui/static/hw_new.js`, `gui/static/app.js`,
   `tests/gui_hw_lifecycle.mjs`, plus the **parent-owned** `gui/server.py` hunk (`+11` lines at
   `:1041`).
4. `docs(evidence): fixed-preview and archive-discovery isolated UI receipts` - the two new evidence
   directories (screenshots included; largest file 1.05 MB, under the 10 MiB gate).

Shared index docs (`docs/INDEX.md`, `docs/CATALOG.md`, `CONTINUITY`, `ISSUES`, `ACTIVE_STATE`) are
**not** edited here; the parent owns them and can cite these receipts. The parent-owned plan line
`HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md:41` still carries the old
`8225 passed / 61 failed / 3 errors` report; §6 above supersedes it.

## 9. Remaining work / not tested

- No live restart of the owner's GUI (PID 10592, 8765) - owner decision; both new pages 404 until it
  restarts.
- The 64-observation cap is **not** raised; proposal only.
- Saved user specs are not selectable on the discover page (committed example spec only).
- `archive_discovery`'s explicit-observations path returns front rows without source names
  (digest prefix only); the cohort path is the supported one.
- Cancellation is client-side: abort discards the late payload, but the server finishes its bounded
  CPU call. No job or write results.
- No acoustic, installed-authorization or buildable-pose claim anywhere in this slice.

## 10. Clean-checkout dependency set (verified, not assumed)

A `git archive HEAD` tree plus **only** these files was tested in
`%TEMP%\discovery_clean`:

1. this slice's source/test files (`portfolio.py`, `server.py`, `app.js`, `hw_new.js`,
   `test_portfolio.py`, `gui_hw_lifecycle.mjs`, the pilot runner);
2. the **uncommitted prerequisite** `hornlab_search/system/bass_reference.py` `1a27ce40…`
   (`rectangular_boxes`). Without it: `5 failed, 67 passed, 3 skipped` (all five failures
   `AttributeError: module 'hornlab_search.system.bass_reference' has no attribute
   'rectangular_boxes'`); with it: `72 passed, 3 skipped`, node lifecycle exit 0.
3. no other working-tree modification was needed: `fixed_preview.py` `90ced196…`, `placement/
   preview.py` `79b894a8…`, `horn_assets.py` (`run_aliases`), `types.py` (`driver_exit`) and the
   four added comment lines in `examples/systems/two_way_80x50_700_research.yaml` are **not**
   required. The default spec's working copy is `afd1c199…`; the HEAD copy is `ca3e37b3…` and
   parses identically (comments only).

Runtime dependencies not in git: the production `.venv` (pinned HornLab packages, no BoTorch) for
pytest and the GUI; a local `runs/` tree for any *real* archive preview (all tests synthesize their
own fixtures); Node plus the machine-local Playwright/Edge cache for the two browser checks. The
pilot receipts additionally need the exact run directories named inside them, which is why
`--from-receipt` pins the population instead of re-selecting from a changed inventory.

## 11. Parent integration addendum (2026-12-14, after this handback)

- **Prerequisite correction.** §10 said only `horn_assets.py` was needed; the independent CPU
  verifier found both `horn_assets.py` (`run_aliases`, required by committed
  `gui/data_hw_new.py:233`) and `bass_reference.py` (`rectangular_boxes`, required by committed
  `fixed_preview.py:154`), plus `tests/system/test_rectangular_enclosure.py` and the
  `test_horn_assets.py` alias test. Those landed in `2209ee71` (another integrator's mixed batch).
  `placement/preview.py` and its test also landed there; `system/fixed_preview.py` (surface
  predicate/predicate_run) remains uncommitted and is **not** required by the discovery routes
  (clean-checkout verification passes without it).
- **Commits.** `afc6e975` (portfolio API + tests, including the refusal-vs-drift fix found on the
  populated clean-tree fixture), `349c74f2` (GUI routes/page + lifecycle), `934d4b70` (oracle test,
  pilot runner, pinned receipts, spec comment bytes), `cf12ede2` (fixed-preview and discovery UI
  receipts). Evidence and clean-tree verification: `docs/evidence/discovery_integration_2026-12-14/`
  and `SYSTEM_INTEGRATION_STATUS_2026-12-14.md`.
- **Clean checkout at `cf12ede2`** (`git archive HEAD` + real run
  `runs/20261211T014352Z-screen-2709d2`): focused 13-module gate **188 passed, 3 skipped**; node
  lifecycle exit 0; `/api/hw/assets` 200/17 assets, `/api/hw/fixed-asset` 200,
  `/api/hw/fixed-preview` 200/19 drivers, `/api/hw/archive-discovery` cohort 200 with an honest
  refusal on a mesh-less fixture run and 200 (1 observation / 3 groups / 378 pairs / 93 front rows
  / 31 assemblies) with only the real run.
- **Disclosed limitation.** `preview_identity.observation_digest` includes the resolved absolute
  run path, so the archive receipts' digests are canonical-checkout bound; the N=12 exact replay
  and N=24 equivalent-front result stand in the canonical checkout, while another path yields
  different digests for the same bytes. No digest change was made (it would orphan the receipts).

