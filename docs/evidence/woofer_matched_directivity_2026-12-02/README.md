# Woofer-matched directivity and installed-system optimization — CPU evidence bundle

Date: 2026-12-02. Baseline: HEAD `238f8b9d`, branch `hornfab-all-2026-11-18`.
Governing handoff: `docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md`.
Boundary Lab pinned at `15f9a89245a9adfec8c2f0006c164953ce381e58` (clean, probed
`BL_CAPABILITY_OK`).

**No physical compute was performed.** No GPU solve, no BEM, no mesher, no Boundary Lab staging or
solve, no campaign, no queue change, no production objective/scoring change, no git mutation. The
only new production-path-adjacent code is two additive, non-imported research modules and one study
tool (see the manifest); nothing in `objective/`, `contracts.py`, `compatibility.py`, `piston.py`,
`crossover_study.py` or `docs/plan/01_CONTRACTS.md` was edited.

## Artifact manifest

| artifact | owner | what it is |
|---|---|---|
| `WP0_COHORT_CENSUS.md`, `census_support.py`, `wp0_cohort_census.json` | parent | frequency-support census of the pinned Explorer generation; the archive's usable-band facts |
| `WP0_EXPLORER_IDENTITY.md` | lane B | raw `response.npz` vs index identity, fold equality, cohort keys, curves-digest gap |
| `WP0_INVENTORY.md`, `wp0_inventory.json` | lane A | exact horn/driver/BL asset inventory: 15 verified assets, 47-case census, driver refusal chain, demo-geometry limitation |
| `WP0_REPLAY.md`, `wp0_replay.json` | lane A | current-code replay of the stored v2 crossover studies: byte-identical on the 3-case set; one explained cross-case aggregate diff; one band-support refusal |
| `WP1_METRIC_EVIDENCE.md`, `wp1_oracle.json` | lane C | `angular_match` research overlay: analytic oracles, legacy bit-parity, adversarial tests |
| `WP1_STUDY_PROTOCOL.md` | parent | cohorts/weights/bands/decision rules fixed **before** the study ran |
| `WP1_STUDY.md`, `wp1_study_level.json`, `wp1_study_slope.json`, `wp1_summary.py`, `wp1_significance.py`, `wp1_empirical_sigma.py`, `wp1_refusals.py`, `wp1_refusals.json` | parent | the level and slope cohorts over 325 / 123 unique archived horns, the per-cohort refusal ledger, and the indeterminate verdict |
| `WP2_TARGET_PROFILE.md`, `wp2_alternatives.py`, `wp2_alternatives.json`, `wp2_brief_diff.py` | lane B + parent | woofer-derived target-profile compiler, `patch_brief` score-identity guard, the 18-case alternatives matrix, and the journey gap |
| `make_manifest.py`, `MANIFEST.json` | parent | sha256 of every artifact plus the input pins (generation, curves digest, BL SHA) |
| `WP3_PREREGISTRATION.md` | parent | the smallest discriminating installed experiment and its authorization ladder |
| `08_SENIOR_ADJUDICATION.md` | parent | the decision: what is accepted, what is blocked, what to spend next |

Code added (all additive; not imported by production paths):

| file | purpose |
|---|---|
| `hornlab_search/system/angular_match.py` | research-only pattern record, `E_level`, `E_slope`, main-lobe transition, overlap weight, case report |
| `hornlab_search/explorer/target_profile.py` | research-only woofer→brief target compiler using existing brief keys |
| `tools/analysis/woofer_match_study.py` | read-only archive study runner |

Tests added: `tests/system/test_angular_match.py` (17), `tests/test_explorer_target_profile.py` (12).

## Scoped validation actually run

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv/Scripts/python.exe -m pytest tests/system/test_angular_match.py tests/system/test_compatibility.py tests/system/test_piston.py tests/system/test_woofer_seed.py tests/system/test_screen_calibration.py tests/system/test_horn_assets.py tests/test_explorer.py tests/test_explorer_size_backfill.py tests/test_explorer_target_profile.py -p no:cacheprovider --junitxml=scoped.xml -q
```

junit counters for the first run: **203 tests, 0 failures, 0 errors, 0 skipped, 13.88 s**, process
exit 0. That run included `tests/test_explorer.py`, which another lane is editing in the same tree.
After the completion pass (7 added `patch_brief` tests) the stable dependency + new-module subset is:

```powershell
.venv/Scripts/python.exe -m pytest tests/system/test_angular_match.py tests/system/test_compatibility.py tests/system/test_piston.py tests/system/test_woofer_seed.py tests/system/test_screen_calibration.py tests/system/test_horn_assets.py tests/test_explorer_target_profile.py -p no:cacheprovider --junitxml=scoped3.xml -q
```
junit counters: **106 tests, 0 failures, 0 errors, 0 skipped, 1.271 s**, exit 0.

Caveat recorded honestly: `tests/test_explorer.py`, `hornlab_search/explorer/build.py`,
`hornlab_search/explorer/query.py`, and several `tests/test_*.py` files are being edited by other
active lanes in the same working tree (uncommitted; discovered during reconciliation — the dirty
set grew from 47 to 72 paths during this session). The runs above passed against the tree at those
moments; they are not claims about those lanes' final state. No file owned by another lane was
edited or reverted by this task.

## Completeness

**Closed by CPU work (this bundle):** WP0 preflight and replay, WP1 overlay + oracle + study, WP2
compiler + score-identity patch + alternatives matrix, WP3 pre-registration, artifact manifest.

**Owner-gated, cannot be closed here:**

1. driver moving profile (cone depth, surround, cap, moving diameter) → every real-driver claim;
2. product-proportion cabinet generator → the 500×300 intent;
3. WP3 GO for the one cabinet-only request (and BL `validate` before it);
4. WP2 wiring in `explorer/launchpad.py` + `gui/server.py` (another lane's files; needs approval);
5. Explorer curves-digest rebuild (owning lane).

**Outcome, stated plainly:** the archive supports a level screen over 325 unique horns and does not
establish that a transition-slope term adds predictive value. The next spend that can change that is
one Boundary Lab cabinet-only solve, not another CPU ranking.

## Reading order

1. `08_SENIOR_ADJUDICATION.md` — verdict, blockers, next spend.
2. `WP0_COHORT_CENSUS.md` — why the archive cannot rank the way a naive plan assumes.
3. `WP1_STUDY.md` — the `E_slope` answer.
4. `WP3_PREREGISTRATION.md` — the experiment to authorize (or not).
