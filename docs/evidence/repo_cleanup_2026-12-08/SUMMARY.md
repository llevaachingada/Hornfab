# Repository cleanup inventory — 2026-12-08

Worker H, plan step 2 (`docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md`). Nothing was moved or deleted: this is the sort that must be reviewed before step 3–7.

## Counts

| class | rows | MB | meaning |
|---|---:|---:|---|
| current | 167 | 789.4 | keep exactly where it is (live reader/contract/config/bulk tree) |
| history | 560 | 72.7 | keep, but retire to docs/archive/2026-12 or repoint before removal |
| remove | 437 | 7.9 | plan can delete once any reader is moved; tag pre-cleanup-2026-12-08 is the way back |

Rows: 1164 (1137 file rows, 27 whole-directory rows). Tracked at build: 9368 files; candidate set 1137. Missing on disk: 0.

Class rule: a file read by a test/tool/config/skill/workflow/hash manifest is never `remove`; documentation-only references make a scratch file `history`, not `remove`. Therefore **no doc, plan, handoff, queue spec, evidence file or config is classed `remove`** — the only removes are `scratch/` and root `scratch_*.json`. `remove-with-reader` rows are class `remove` and name the reader they must move with (plan step 6).

## The 20 riskiest `remove` calls

Ranked by size, loadable extension, provenance-looking name, and whether the parent directory is named by live code even though no file is.

| # | file | MB | why it looked unreferenced | empty reference search |
|---:|---|---:|---|---|
| 1 | `scratch/fable_architecture/.evidence/verify_20261117/record_shadow/records.jsonl` | 1.091 | parent `scratch/fable_architecture/.evidence/` cited by 1 live file(s), but none names this file | `scratch/fable_architecture/.evidence/verify_20261117/record_shadow/records.jsonl` (0 hits); stem suppressed (not unique) |
| 2 | `scratch/fable_architecture/space_cards/proposals/20261115T020650Z-screen-22931c/config__space_v1.yaml` | 0.006 | parent `scratch/fable_architecture/space_cards/` cited by 14 live file(s), but none names this file | `scratch/fable_architecture/space_cards/proposals/20261115T020650Z-screen-22931c/config__space_v1.yaml` (0 hits); stem suppressed (not unique) |
| 3 | `scratch/fable_architecture/space_cards/proposals/20261114T015916Z-screen-db8e2f/config__space_v1.report.json` | 0.001 | parent `scratch/fable_architecture/space_cards/` cited by 14 live file(s), but none names this file | `scratch/fable_architecture/space_cards/proposals/20261114T015916Z-screen-db8e2f/config__space_v1.report.json` (0 hits); stem suppressed (not unique) |
| 4 | `scratch/fable_architecture/.n1b/envelope.json` | 0.084 | parent `scratch/fable_architecture/.n1b/` cited by 1 live file(s), but none names this file | `scratch/fable_architecture/.n1b/envelope.json` (0 hits); stem suppressed (not unique) |
| 5 | `scratch/fable_architecture/.n1b/inner.json` | 0.034 | parent `scratch/fable_architecture/.n1b/` cited by 1 live file(s), but none names this file | `scratch/fable_architecture/.n1b/inner.json` (0 hits); stem suppressed (not unique) |
| 6 | `scratch/fable_architecture/.evidence/links/hl__ath_core_petal_hvlaw_v7/links.json` | 0.009 | parent `scratch/fable_architecture/.evidence/` cited by 1 live file(s), but none names this file | `scratch/fable_architecture/.evidence/links/hl__ath_core_petal_hvlaw_v7/links.json` (0 hits); stem suppressed (not unique) |
| 7 | `scratch/validate_night_warmstarts.py` | 0.001 | parent `scratch/` cited by 124 live file(s), but none names this file | `scratch/validate_night_warmstarts.py` (0 hits); stem `validate_night_warmstarts` (0 hits) |
| 8 | `scratch/make_sweep_widen.py` | 0.001 | parent `scratch/` cited by 124 live file(s), but none names this file | `scratch/make_sweep_widen.py` (0 hits); stem `make_sweep_widen` (0 hits) |
| 9 | `scratch/fable_architecture/.n2/config_dump.json` | 0.063 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.n2/config_dump.json` (0 hits); stem `config_dump` (0 hits) |
| 10 | `scratch/fable_architecture/.b1/v9_ten_onset.log` | 0.029 | parent `scratch/fable_architecture/.b1/` cited by 1 live file(s), but none names this file | `scratch/fable_architecture/.b1/v9_ten_onset.log` (0 hits); stem `v9_ten_onset` (0 hits) |
| 11 | `scratch/fable_architecture/.t4/grid_ellipse.json` | 0.012 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.t4/grid_ellipse.json` (0 hits); stem `grid_ellipse` (0 hits) |
| 12 | `scratch/fable_architecture/.e2/sibling_seeds.py` | 0.001 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.e2/sibling_seeds.py` (0 hits); stem suppressed (not unique) |
| 13 | `scratch/fable_architecture/.x3/seeds.py` | 0.001 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.x3/seeds.py` (0 hits); stem suppressed (not unique) |
| 14 | `scratch_s2_seed_fold.json` | 0.001 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch_s2_seed_fold.json` (0 hits); stem `scratch_s2_seed_fold` (0 hits) |
| 15 | `scratch_p12_seed_fold_s2w.json` | 0.001 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch_p12_seed_fold_s2w.json` (0 hits); stem `scratch_p12_seed_fold_s2w` (0 hits) |
| 16 | `scratch/fable_architecture/.n1/results_partial.json` | 0.098 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.n1/results_partial.json` (0 hits); stem `results_partial` (0 hits) |
| 17 | `scratch/fable_architecture/.x4c/corners.json` | 0.083 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.x4c/corners.json` (0 hits); stem suppressed (not unique) |
| 18 | `scratch/fable_architecture/.x2/results.json` | 0.074 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.x2/results.json` (0 hits); stem suppressed (not unique) |
| 19 | `scratch/fable_architecture/.x1/61f368f62761.npz` | 0.058 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.x1/61f368f62761.npz` (0 hits); stem `61f368f62761` (0 hits) |
| 20 | `scratch/fable_architecture/.x1/85b0a4f7b683.npz` | 0.058 | leaf data/script file; neither path nor distinctive stem occurs in any tracked file | `scratch/fable_architecture/.x1/85b0a4f7b683.npz` (0 hits); stem `85b0a4f7b683` (0 hits) |

The empty search is the same query used for the whole inventory: `rg --json --hidden --no-ignore -F -f _reference_tokens.tmp ` over all tracked text files, where the pattern file contained the exact path (and its unique stem). The scan is case-sensitive and excludes only `.git`, `__pycache__`, images and this output directory.

## Files I could NOT prove unreferenced

`remove` relies on filename search. 86 loadable files sit under a directory that live code/tools/configs name even though the file itself is never named; a directory-level citation cannot prove the individual file is unused. Some of these citations are writer destinations (e.g. `senior_plan_evidence.py` writes `.evidence/`), which do not prove a reader either — treat them as unproven, not as proof of use:

- `scratch/` — cited by `.agents/skills/hornlab-render/SKILL.md`, `.agents/skills/hornlab-shape-check/SKILL.md`, `.claude/skills/hornlab-render/SKILL.md`:
  - `scratch/make_sweep_widen.py`
  - `scratch/validate_night_warmstarts.py`
- `scratch/fable_architecture/.evidence/` — cited by `tools/analysis/senior_plan_evidence.py`:
  - `scratch/fable_architecture/.evidence/links/atlas__ath_core/links.json`
  - `scratch/fable_architecture/.evidence/links/atlas__core_law/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__ath_core_petal_hvlaw_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v8/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v9/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__ath_twinray380_landscape_v8/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__biradial_es_style_smooth_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__biradial_es_style_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__crowe_x_osse_cd_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__crowe_x_square_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__es_style_rollback_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__ext_throat_hvlaw_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__klangfilm_lame_curved_v1_c200/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__lecleach_hv_landscape_smooth_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__lecleach_iwata_ar_landscape_smooth_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__lecleach_iwata_ar_landscape_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/hl__osse_rrect_fold_warm_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/klangfilm_hv__a0_exact_incumbent_control/links.json`
  - `scratch/fable_architecture/.evidence/links/klangfilm_hv__a1_h_only_single_axis/links.json`
  - `scratch/fable_architecture/.evidence/links/klangfilm_hv__a2_v_only_single_axis/links.json`
  - `scratch/fable_architecture/.evidence/links/klangfilm_hv_core__b3_soft/links.json`
  - `scratch/fable_architecture/.evidence/links/p80x60__ath_core14_corelaw_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/p80x60__ath_core_14in_home700_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/rf__section_axial_home_smooth_v8/links.json`
  - `scratch/fable_architecture/.evidence/links/rf__section_axial_home_v7/links.json`
  - `scratch/fable_architecture/.evidence/links/sab__lecleach_ctrl/links.json`
  - `scratch/fable_architecture/.evidence/links/sab__lecleach_fc540/links.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/ath_core14_corelaw_v7_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/ath_tritonia_landscape_v9_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/control_v7_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/crowe_panel_es600_v7_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/ext_throat_hvlaw_cov_v7_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/klangfilm_lame_curved_v1_c200_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/klangfilm_lame_curved_v1_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_ctrl_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_fc540_T_narrow_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_fc540_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_iwata_ar_landscape_smooth_v7_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/osse_rrect_fold_warm_v7_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/rosse_rect_cd_v7_r120_w1.json`
  - `scratch/fable_architecture/.evidence/search_preflight_20261118/rosse_rect_cd_v7_r50_refine_w1.json`
  - `scratch/fable_architecture/.evidence/translate.json`
  - `scratch/fable_architecture/.evidence/verify_20261117/record_shadow/records.jsonl`
  - `scratch/fable_architecture/.evidence/verify_20261117/record_shadow_recent/records.jsonl`
  - `scratch/fable_architecture/.evidence/verify_20261117/record_shadow_recent/summary.json`
- `scratch/fable_architecture/.n1b/` — cited by `tools/analysis/crowe_mesh_truth.py`:
  - `scratch/fable_architecture/.n1b/biradial_limit.json`
  - `scratch/fable_architecture/.n1b/envelope.json`
  - `scratch/fable_architecture/.n1b/inner.json`
  - `scratch/fable_architecture/.n1b/inner_summary.json`
  - `scratch/fable_architecture/.n1b/lecleach_box.json`
- `scratch/fable_architecture/space_cards/` — cited by `examples/typologies/b6_2026-11-19/hl__ext_throat_hvlaw_v7__b6_v10_s1.yaml`, `examples/typologies/b6_2026-11-19/hl__ext_throat_hvlaw_v7__b6_v10_s2.yaml`, `examples/typologies/b6_2026-11-19/hl__osse_rrect_fold_warm_v7__b6_v10_s1.yaml`:
  - `scratch/fable_architecture/space_cards/proposals/20261114T015916Z-screen-db8e2f/config__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/20261114T015916Z-screen-db8e2f/config__space_v1.yaml`
  - `scratch/fable_architecture/space_cards/proposals/20261114T220720Z-screen-88d19c/config__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/20261114T220720Z-screen-88d19c/config__space_v1.yaml`
  - `scratch/fable_architecture/space_cards/proposals/20261114T223630Z-screen-86e077/config__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/20261114T223630Z-screen-86e077/config__space_v1.yaml`
  - `scratch/fable_architecture/space_cards/proposals/20261115T020650Z-screen-22931c/config__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/20261115T020650Z-screen-22931c/config__space_v1.yaml`
  - `scratch/fable_architecture/space_cards/proposals/a0/a0__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/a1_h_only_single_axis/a1_h_only_single_axis__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/a2_v_only_single_axis/a2_v_only_single_axis__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/atlas__ath_core/atlas__ath_core__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/atlas__core_law/atlas__core_law__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/b3_soft__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__ath_core_petal_hvlaw_v7/hl__ath_core_petal_hvlaw_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__ath_tritonia_landscape_v7/hl__ath_tritonia_landscape_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__ath_tritonia_landscape_v8/hl__ath_tritonia_landscape_v8__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__ath_tritonia_landscape_v9/hl__ath_tritonia_landscape_v9__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__ath_twinray380_landscape_v8/hl__ath_twinray380_landscape_v8__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__biradial_es_style_smooth_v7/hl__biradial_es_style_smooth_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__biradial_es_style_v7/hl__biradial_es_style_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__crowe_x_osse_cd_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__crowe_x_square_v7/hl__crowe_x_square_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__es_style_rollback_v7/hl__es_style_rollback_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__ext_throat_hvlaw_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__klangfilm_lame_curved_v1_c200/hl__klangfilm_lame_curved_v1_c200__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__lecleach_hv_landscape_smooth_v7/hl__lecleach_hv_landscape_smooth_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__lecleach_iwata_ar_landscape_smooth_v7/hl__lecleach_iwata_ar_landscape_smooth_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__lecleach_iwata_ar_landscape_v7/hl__lecleach_iwata_ar_landscape_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/hl__osse_rrect_fold_warm_v7__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/osse_rrect_fold_warm_v7_w1/osse_rrect_fold_warm_v7_w1__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/rf__section_axial_home_smooth_v8/rf__section_axial_home_smooth_v8__space_v1.report.json`
  - `scratch/fable_architecture/space_cards/proposals/rf__section_axial_home_v7/rf__section_axial_home_v7__space_v1.report.json`

257 removes have a non-unique stem (e.g. `results.json`/`results.md`, `links.json`/`links.md`, generic `.log`), so no stem token could be used; only their full path was searched. A bare-stem mention could not be attributed to one of these, so they remain unproven. Grouped by stem:

- `20261114T015916Z-screen-db8e2f` (1): `scratch/fable_architecture/space_cards/20261114T015916Z-screen-db8e2f.md`
- `20261114T220720Z-screen-88d19c` (1): `scratch/fable_architecture/space_cards/20261114T220720Z-screen-88d19c.md`
- `20261114T223630Z-screen-86e077` (1): `scratch/fable_architecture/space_cards/20261114T223630Z-screen-86e077.md`
- `20261115T020650Z-screen-22931c` (1): `scratch/fable_architecture/space_cards/20261115T020650Z-screen-22931c.md`
- `a0` (1): `scratch/fable_architecture/space_cards/a0.md`
- `a1_h_only_single_axis` (1): `scratch/fable_architecture/space_cards/a1_h_only_single_axis.md`
- `a2_v_only_single_axis` (1): `scratch/fable_architecture/space_cards/a2_v_only_single_axis.md`
- `a7_inspect` (2): `scratch/fable_architecture/.x3c/a7_inspect.py`, `scratch/fable_architecture/.x3c/a7_inspect.txt`
- `a7_probe` (1): `scratch/fable_architecture/.x3c/a7_probe.py`
- `a7_wl_parity` (2): `scratch/fable_architecture/.x3c/a7_wl_parity.py`, `scratch/fable_architecture/.x3c/a7_wl_parity.txt`
- `acoustic` (2): `scratch/fable_architecture/.x4/acoustic.log`, `scratch/fable_architecture/.x4/acoustic.py`
- `allocation` (1): `scratch/fable_architecture/.x5/allocation.json`
- `analyze` (1): `scratch/fable_architecture/.n1/analyze.log`
- `ath_core14_corelaw_v7_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/ath_core14_corelaw_v7_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/ath_core14_corelaw_v7_w1.json`
- `ath_tritonia_landscape_v9_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/ath_tritonia_landscape_v9_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/ath_tritonia_landscape_v9_w1.json`
- `atlas__ath_core` (1): `scratch/fable_architecture/space_cards/atlas__ath_core.md`
- `atlas__core_law` (1): `scratch/fable_architecture/space_cards/atlas__core_law.md`
- `augment` (1): `scratch/fable_architecture/.x3/augment.txt`
- `batch0` (4): `scratch/fable_architecture/.evidence/proposals_run/batch0.err`, `scratch/fable_architecture/.evidence/proposals_run/batch0.log`, `scratch/fable_architecture/.evidence/space_cards_run/batch0.err`, `scratch/fable_architecture/.evidence/space_cards_run/batch0.log`
- `batch1` (4): `scratch/fable_architecture/.evidence/proposals_run/batch1.err`, `scratch/fable_architecture/.evidence/proposals_run/batch1.log`, `scratch/fable_architecture/.evidence/space_cards_run/batch1.err`, `scratch/fable_architecture/.evidence/space_cards_run/batch1.log`
- `batch2` (4): `scratch/fable_architecture/.evidence/proposals_run/batch2.err`, `scratch/fable_architecture/.evidence/proposals_run/batch2.log`, `scratch/fable_architecture/.evidence/space_cards_run/batch2.err`, `scratch/fable_architecture/.evidence/space_cards_run/batch2.log`
- `build` (2): `scratch/fable_architecture/.n1b/build.log`, `scratch/fable_architecture/.x4c/build.log`
- `classify` (1): `scratch/fable_architecture/.n2/classify.json`
- `component_check` (1): `scratch/fable_architecture/.n1/component_check.log`
- `conditionals` (5): `scratch/fable_architecture/.x4/conditionals.py`, `scratch/fable_architecture/.x4/conditionals.txt`, `scratch/fable_architecture/.x4c/conditionals.json`, `scratch/fable_architecture/.x4c/conditionals.log`, `scratch/fable_architecture/.x4c/conditionals.txt`
- `config__space_v1` (4): `scratch/fable_architecture/space_cards/proposals/20261114T015916Z-screen-db8e2f/config__space_v1.yaml`, `scratch/fable_architecture/space_cards/proposals/20261114T220720Z-screen-88d19c/config__space_v1.yaml`, `scratch/fable_architecture/space_cards/proposals/20261114T223630Z-screen-86e077/config__space_v1.yaml`, `scratch/fable_architecture/space_cards/proposals/20261115T020650Z-screen-22931c/config__space_v1.yaml`
- `config__space_v1.report` (4): `scratch/fable_architecture/space_cards/proposals/20261114T015916Z-screen-db8e2f/config__space_v1.report.json`, `scratch/fable_architecture/space_cards/proposals/20261114T220720Z-screen-88d19c/config__space_v1.report.json`, `scratch/fable_architecture/space_cards/proposals/20261114T223630Z-screen-86e077/config__space_v1.report.json`, `scratch/fable_architecture/space_cards/proposals/20261115T020650Z-screen-22931c/config__space_v1.report.json`
- `control_v7_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/control_v7_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/control_v7_w1.json`
- `corners` (3): `scratch/fable_architecture/.x4c/corners.json`, `scratch/fable_architecture/.x4c/corners.log`, `scratch/fable_architecture/.x4c/corners.txt`
- `crowe_panel_es600_v7_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/crowe_panel_es600_v7_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/crowe_panel_es600_v7_w1.json`
- `envelope` (3): `scratch/fable_architecture/.n1b/envelope.json`, `scratch/fable_architecture/.n1b/envelope.log`, `scratch/fable_architecture/.x1/envelope.py`
- `ext_throat_hvlaw_cov_v7_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/ext_throat_hvlaw_cov_v7_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/ext_throat_hvlaw_cov_v7_w1.json`
- `extended` (2): `scratch/fable_architecture/.x3/extended.py`, `scratch/fable_architecture/.x3/extended.txt`
- `extra` (1): `scratch/fable_architecture/.a3/extra.log`
- `generated_geometry` (2): `scratch/fable_architecture/.x4/generated_geometry.log`, `scratch/fable_architecture/.x4/generated_geometry.py`
- `generated_geometry_extra` (2): `scratch/fable_architecture/.x4/generated_geometry_extra.log`, `scratch/fable_architecture/.x4/generated_geometry_extra.py`
- `generated_geometry_fifth` (2): `scratch/fable_architecture/.x4/generated_geometry_fifth.log`, `scratch/fable_architecture/.x4/generated_geometry_fifth.py`
- `geometry` (2): `scratch/fable_architecture/.x4/geometry.log`, `scratch/fable_architecture/.x4/geometry.py`
- `geometry_fifth` (2): `scratch/fable_architecture/.x4/geometry_fifth.log`, `scratch/fable_architecture/.x4/geometry_fifth.py`
- `head_error` (2): `scratch/fable_architecture/.a3/head_error.json`, `scratch/fable_architecture/.a3/head_error.log`
- `hl__ath_core_petal_hvlaw_v7` (1): `scratch/fable_architecture/space_cards/hl__ath_core_petal_hvlaw_v7.md`
- `hl__ath_tritonia_landscape_v7` (1): `scratch/fable_architecture/space_cards/hl__ath_tritonia_landscape_v7.md`
- `hl__ath_tritonia_landscape_v8` (1): `scratch/fable_architecture/space_cards/hl__ath_tritonia_landscape_v8.md`
- `hl__ath_tritonia_landscape_v9` (1): `scratch/fable_architecture/space_cards/hl__ath_tritonia_landscape_v9.md`
- `hl__ath_twinray380_landscape_v8` (1): `scratch/fable_architecture/space_cards/hl__ath_twinray380_landscape_v8.md`
- `hl__biradial_es_style_smooth_v7` (1): `scratch/fable_architecture/space_cards/hl__biradial_es_style_smooth_v7.md`
- `hl__crowe_x_square_v7` (1): `scratch/fable_architecture/space_cards/hl__crowe_x_square_v7.md`
- `hl__es_style_rollback_v7` (1): `scratch/fable_architecture/space_cards/hl__es_style_rollback_v7.md`
- `hl__ext_throat_hvlaw_v7` (1): `scratch/fable_architecture/space_cards/hl__ext_throat_hvlaw_v7.md`
- `hl__klangfilm_lame_curved_v1_c200` (1): `scratch/fable_architecture/space_cards/hl__klangfilm_lame_curved_v1_c200.md`
- `hl__lecleach_hv_landscape_smooth_v7` (1): `scratch/fable_architecture/space_cards/hl__lecleach_hv_landscape_smooth_v7.md`
- `hl__lecleach_iwata_ar_landscape_smooth_v7` (1): `scratch/fable_architecture/space_cards/hl__lecleach_iwata_ar_landscape_smooth_v7.md`
- `hl__lecleach_iwata_ar_landscape_v7` (1): `scratch/fable_architecture/space_cards/hl__lecleach_iwata_ar_landscape_v7.md`
- `inner` (4): `scratch/fable_architecture/.n1b/inner.json`, `scratch/fable_architecture/.n1b/inner.log`, `scratch/fable_architecture/.x4c/inner.json`, `scratch/fable_architecture/.x4c/inner.log`
- `inner_summary` (2): `scratch/fable_architecture/.n1b/inner_summary.json`, `scratch/fable_architecture/.x4c/inner_summary.json`
- `inner_wall` (3): `scratch/fable_architecture/.n1/inner_wall.json`, `scratch/fable_architecture/.n1/inner_wall.log`, `scratch/fable_architecture/.n1/inner_wall.py`
- `inner_wall2` (1): `scratch/fable_architecture/.n1/inner_wall2.log`
- `jacobian` (1): `scratch/fable_architecture/.x2/jacobian.py`
- `klangfilm_lame_curved_v1_c200_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/klangfilm_lame_curved_v1_c200_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/klangfilm_lame_curved_v1_c200_w1.json`
- `klangfilm_lame_curved_v1_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/klangfilm_lame_curved_v1_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/klangfilm_lame_curved_v1_w1.json`
- `labels` (3): `scratch/fable_architecture/.x4c/labels.json`, `scratch/fable_architecture/.x4c/labels.log`, `scratch/fable_architecture/.x4c/labels.txt`
- `learning` (1): `scratch/fable_architecture/.x3/learning.txt`
- `lecleach_box` (2): `scratch/fable_architecture/.n1b/lecleach_box.json`, `scratch/fable_architecture/.n1b/lecleach_box.log`
- `lecleach_ctrl_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_ctrl_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_ctrl_w1.json`
- `lecleach_fc540_T_narrow_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_fc540_T_narrow_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_fc540_T_narrow_w1.json`
- `lecleach_fc540_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_fc540_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_fc540_w1.json`
- `lecleach_iwata_ar_landscape_smooth_v7_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_iwata_ar_landscape_smooth_v7_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/lecleach_iwata_ar_landscape_smooth_v7_w1.json`
- `lineage` (1): `scratch/fable_architecture/.x5/lineage.md`
- `links` (68): `scratch/fable_architecture/.evidence/links/atlas__ath_core/links.json`, `scratch/fable_architecture/.evidence/links/atlas__ath_core/links.md`, `scratch/fable_architecture/.evidence/links/atlas__core_law/links.json`, `scratch/fable_architecture/.evidence/links/atlas__core_law/links.md`, `scratch/fable_architecture/.evidence/links/hl__ath_core_petal_hvlaw_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__ath_core_petal_hvlaw_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__ath_core_petal_hvlaw_v7/links.png`, `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v8/links.json`, `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v8/links.md`, `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v9/links.json`, `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v9/links.md`, `scratch/fable_architecture/.evidence/links/hl__ath_tritonia_landscape_v9/links.png`, `scratch/fable_architecture/.evidence/links/hl__ath_twinray380_landscape_v8/links.json`, `scratch/fable_architecture/.evidence/links/hl__ath_twinray380_landscape_v8/links.md`, `scratch/fable_architecture/.evidence/links/hl__biradial_es_style_smooth_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__biradial_es_style_smooth_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__biradial_es_style_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__biradial_es_style_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__crowe_x_osse_cd_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__crowe_x_osse_cd_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__crowe_x_osse_cd_v7/links.png`, `scratch/fable_architecture/.evidence/links/hl__crowe_x_square_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__crowe_x_square_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__es_style_rollback_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__es_style_rollback_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__es_style_rollback_v7/links.png`, `scratch/fable_architecture/.evidence/links/hl__ext_throat_hvlaw_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__ext_throat_hvlaw_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__ext_throat_hvlaw_v7/links.png`, `scratch/fable_architecture/.evidence/links/hl__klangfilm_lame_curved_v1_c200/links.json`, `scratch/fable_architecture/.evidence/links/hl__klangfilm_lame_curved_v1_c200/links.md`, `scratch/fable_architecture/.evidence/links/hl__klangfilm_lame_curved_v1_c200/links.png`, `scratch/fable_architecture/.evidence/links/hl__lecleach_hv_landscape_smooth_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__lecleach_hv_landscape_smooth_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__lecleach_iwata_ar_landscape_smooth_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__lecleach_iwata_ar_landscape_smooth_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__lecleach_iwata_ar_landscape_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__lecleach_iwata_ar_landscape_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__lecleach_iwata_ar_landscape_v7/links.png`, `scratch/fable_architecture/.evidence/links/hl__osse_rrect_fold_warm_v7/links.json`, `scratch/fable_architecture/.evidence/links/hl__osse_rrect_fold_warm_v7/links.md`, `scratch/fable_architecture/.evidence/links/hl__osse_rrect_fold_warm_v7/links.png`, `scratch/fable_architecture/.evidence/links/klangfilm_hv__a0_exact_incumbent_control/links.json`, `scratch/fable_architecture/.evidence/links/klangfilm_hv__a0_exact_incumbent_control/links.md`, `scratch/fable_architecture/.evidence/links/klangfilm_hv__a1_h_only_single_axis/links.json`, `scratch/fable_architecture/.evidence/links/klangfilm_hv__a1_h_only_single_axis/links.md`, `scratch/fable_architecture/.evidence/links/klangfilm_hv__a2_v_only_single_axis/links.json`, `scratch/fable_architecture/.evidence/links/klangfilm_hv__a2_v_only_single_axis/links.md`, `scratch/fable_architecture/.evidence/links/klangfilm_hv_core__b3_soft/links.json`, `scratch/fable_architecture/.evidence/links/klangfilm_hv_core__b3_soft/links.md`, `scratch/fable_architecture/.evidence/links/klangfilm_hv_core__b3_soft/links.png`, `scratch/fable_architecture/.evidence/links/p80x60__ath_core14_corelaw_v7/links.json`, `scratch/fable_architecture/.evidence/links/p80x60__ath_core14_corelaw_v7/links.md`, `scratch/fable_architecture/.evidence/links/p80x60__ath_core14_corelaw_v7/links.png`, `scratch/fable_architecture/.evidence/links/p80x60__ath_core_14in_home700_v7/links.json`, `scratch/fable_architecture/.evidence/links/p80x60__ath_core_14in_home700_v7/links.md`, `scratch/fable_architecture/.evidence/links/rf__section_axial_home_smooth_v8/links.json`, `scratch/fable_architecture/.evidence/links/rf__section_axial_home_smooth_v8/links.md`, `scratch/fable_architecture/.evidence/links/rf__section_axial_home_smooth_v8/links.png`, `scratch/fable_architecture/.evidence/links/rf__section_axial_home_v7/links.json`, `scratch/fable_architecture/.evidence/links/rf__section_axial_home_v7/links.md`, `scratch/fable_architecture/.evidence/links/sab__lecleach_ctrl/links.json`, `scratch/fable_architecture/.evidence/links/sab__lecleach_ctrl/links.md`, `scratch/fable_architecture/.evidence/links/sab__lecleach_fc540/links.json`, `scratch/fable_architecture/.evidence/links/sab__lecleach_fc540/links.md`, `scratch/fable_architecture/.evidence/links/sab__lecleach_fc540/links.png`
- `margins_sampled` (3): `scratch/fable_architecture/.x4c/margins_sampled.json`, `scratch/fable_architecture/.x4c/margins_sampled.log`, `scratch/fable_architecture/.x4c/margins_sampled.txt`
- `normal_check` (2): `scratch/fable_architecture/.n1/normal_check.log`, `scratch/fable_architecture/.n1/normal_check.py`
- `osse_rrect_fold_warm_v7_w1` (3): `scratch/fable_architecture/.evidence/search_preflight_20261118/osse_rrect_fold_warm_v7_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/osse_rrect_fold_warm_v7_w1.json`, `scratch/fable_architecture/space_cards/osse_rrect_fold_warm_v7_w1.md`
- `parameter_study` (2): `scratch/bo_m0/s10/fixtures/degraded/parameter_study.json`, `scratch/bo_m0/s10/fixtures/full/parameter_study.json`
- `parity` (1): `scratch/fable_architecture/.e1/parity.json`
- `pinned` (3): `scratch/fable_architecture/.x4c/pinned.json`, `scratch/fable_architecture/.x4c/pinned.log`, `scratch/fable_architecture/.x4c/pinned.txt`
- `range_movement` (3): `scratch/fable_architecture/.x4c/range_movement.json`, `scratch/fable_architecture/.x4c/range_movement.log`, `scratch/fable_architecture/.x4c/range_movement.txt`
- `records` (2): `scratch/fable_architecture/.evidence/verify_20261117/record_shadow/records.jsonl`, `scratch/fable_architecture/.evidence/verify_20261117/record_shadow_recent/records.jsonl`
- `rematerialize_crowe_panel` (2): `scratch/fable_architecture/.x4c/rematerialize_crowe_panel.json`, `scratch/fable_architecture/.x4c/rematerialize_crowe_panel.log`
- `rematerialize_klangfilm` (2): `scratch/fable_architecture/.x4c/rematerialize_klangfilm.json`, `scratch/fable_architecture/.x4c/rematerialize_klangfilm.log`
- `rematerialize_lecleach` (2): `scratch/fable_architecture/.x4c/rematerialize_lecleach.json`, `scratch/fable_architecture/.x4c/rematerialize_lecleach.log`
- `rematerialize_rosse_rect` (2): `scratch/fable_architecture/.x4c/rematerialize_rosse_rect.json`, `scratch/fable_architecture/.x4c/rematerialize_rosse_rect.log`
- `replay` (4): `scratch/fable_architecture/.a3/replay.log`, `scratch/fable_architecture/.e1/replay.py`, `scratch/fable_architecture/.e3/replay.py`, `scratch/fable_architecture/.s1/replay.py`
- `replay_proxy` (1): `scratch/fable_architecture/.a3/replay_proxy.log`
- `report` (2): `scratch/fable_architecture/.a9/report.py`, `scratch/fable_architecture/.s1/report.py`
- `results` (5): `scratch/fable_architecture/.a3/results.json`, `scratch/fable_architecture/.e1/results.json`, `scratch/fable_architecture/.e3/results.json`, `scratch/fable_architecture/.x2/results.json`, `scratch/fable_architecture/.x3/results.txt`
- `rf__section_axial_home_smooth_v8` (1): `scratch/fable_architecture/space_cards/rf__section_axial_home_smooth_v8.md`
- `rf__section_axial_home_v7` (1): `scratch/fable_architecture/space_cards/rf__section_axial_home_v7.md`
- `rosse_bypass` (3): `scratch/fable_architecture/.x4c/rosse_bypass.json`, `scratch/fable_architecture/.x4c/rosse_bypass.log`, `scratch/fable_architecture/.x4c/rosse_bypass.txt`
- `rosse_rect_cd_v7_r120_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/rosse_rect_cd_v7_r120_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/rosse_rect_cd_v7_r120_w1.json`
- `rosse_rect_cd_v7_r50_refine_w1` (2): `scratch/fable_architecture/.evidence/search_preflight_20261118/rosse_rect_cd_v7_r50_refine_w1.err`, `scratch/fable_architecture/.evidence/search_preflight_20261118/rosse_rect_cd_v7_r50_refine_w1.json`
- `seeds` (1): `scratch/fable_architecture/.x3/seeds.py`
- `separate` (1): `scratch/fable_architecture/.n1/separate.log`
- `sibling_seeds` (2): `scratch/fable_architecture/.e2/sibling_seeds.py`, `scratch/fable_architecture/.e2/sibling_seeds.txt`
- `source_fidelity` (2): `scratch/bo_m0/s10/fixtures/degraded/source_fidelity.json`, `scratch/bo_m0/s10/fixtures/full/source_fidelity.json`
- `summarize` (2): `scratch/fable_architecture/.e1/summarize.py`, `scratch/fable_architecture/.x2/summarize.py`
- `summary` (2): `scratch/fable_architecture/.a3/summary.txt`, `scratch/fable_architecture/.evidence/verify_20261117/record_shadow_recent/summary.json`
- `terms` (1): `scratch/fable_architecture/.a3/terms.log`
- `u1` (2): `scratch/fable_architecture/.u1/u1.json`, `scratch/fable_architecture/.u1/u1.log`
- `walls0` (2): `scratch/fable_architecture/.evidence/space_cards_run/walls0.err`, `scratch/fable_architecture/.evidence/space_cards_run/walls0.log`
- `walls1` (2): `scratch/fable_architecture/.evidence/space_cards_run/walls1.err`, `scratch/fable_architecture/.evidence/space_cards_run/walls1.log`
- `watchdog` (1): `scratch/fable_architecture/.x5/watchdog.json`
- `ws_test` (1): `scratch/fable_architecture/.a3/ws_test.log`

50 removes are content-addressed (hash-named), so a loader could construct the name from content and no text search could see it. These are the strongest residual risk; check `.x1/` cache semantics before deleting:

- `scratch/fable_architecture/.x1/009818fb4119.npz`
- `scratch/fable_architecture/.x1/05a1bffad6cc.npz`
- `scratch/fable_architecture/.x1/11a1763a653b.npz`
- `scratch/fable_architecture/.x1/1f2c025e1dff.npz`
- `scratch/fable_architecture/.x1/320c10cf1173.npz`
- `scratch/fable_architecture/.x1/360ffe954f38.npz`
- `scratch/fable_architecture/.x1/43eabb4113e6.npz`
- `scratch/fable_architecture/.x1/4e16c26f0799.npz`
- `scratch/fable_architecture/.x1/531e03fdb5bf.npz`
- `scratch/fable_architecture/.x1/58e0f292d349.npz`
- `scratch/fable_architecture/.x1/61f368f62761.npz`
- `scratch/fable_architecture/.x1/64efc34b7396.npz`
- `scratch/fable_architecture/.x1/650f87fa1a8b.npz`
- `scratch/fable_architecture/.x1/6d23eca8f816.npz`
- `scratch/fable_architecture/.x1/75ff51c58278.npz`
- `scratch/fable_architecture/.x1/76f878093441.npz`
- `scratch/fable_architecture/.x1/7b0a1988625d.npz`
- `scratch/fable_architecture/.x1/7e22e804bc3e.npz`
- `scratch/fable_architecture/.x1/7f4c515cedd0.npz`
- `scratch/fable_architecture/.x1/83d33cb3dd2f.npz`
- `scratch/fable_architecture/.x1/85b0a4f7b683.npz`
- `scratch/fable_architecture/.x1/8805a83f7270.npz`
- `scratch/fable_architecture/.x1/8b49f8ad73cc.npz`
- `scratch/fable_architecture/.x1/8b531f92dffe.npz`
- `scratch/fable_architecture/.x1/90338f8832d6.npz`
- `scratch/fable_architecture/.x1/9108f5b0e1f1.npz`
- `scratch/fable_architecture/.x1/97cbdcdd86a7.npz`
- `scratch/fable_architecture/.x1/98a610d17793.npz`
- `scratch/fable_architecture/.x1/997986cf3726.npz`
- `scratch/fable_architecture/.x1/9e4d7afd80fc.npz`
- `scratch/fable_architecture/.x1/9f7b158c831d.npz`
- `scratch/fable_architecture/.x1/a5f929375535.npz`
- `scratch/fable_architecture/.x1/a8d5ad7fb365.npz`
- `scratch/fable_architecture/.x1/ab3fef48e380.npz`
- `scratch/fable_architecture/.x1/b14d8cb61b15.npz`
- `scratch/fable_architecture/.x1/bc5133036598.npz`
- `scratch/fable_architecture/.x1/c179623fa28d.npz`
- `scratch/fable_architecture/.x1/c535bbf5e771.npz`
- `scratch/fable_architecture/.x1/ca45f6c2289c.npz`
- `scratch/fable_architecture/.x1/ccbf70e0a622.npz`
- `scratch/fable_architecture/.x1/cdcc7e8dd9bd.npz`
- `scratch/fable_architecture/.x1/d6c86f488d7c.npz`
- `scratch/fable_architecture/.x1/d79e4618ee8f.npz`
- `scratch/fable_architecture/.x1/d99b73012d8e.npz`
- `scratch/fable_architecture/.x1/dacf41ec773b.npz`
- `scratch/fable_architecture/.x1/e52435b09614.npz`
- `scratch/fable_architecture/.x1/e5c0a19b262c.npz`
- `scratch/fable_architecture/.x1/e8b25b5b5016.npz`
- `scratch/fable_architecture/.x1/f9255dd45f77.npz`
- `scratch/fable_architecture/.x1/fb3d83637f1c.npz`

General caveat: a tool can build a path at run time from parts (`REPO / "scratch" / ...`). I searched literal paths and distinctive stems, not dynamic joins. Writers (e.g. `tools/analysis/senior_plan_evidence.py` writing `scratch/fable_architecture/.evidence/`) are not readers and do not block deletion; readers that join parts would be missed.

## Plan keep-in-place list, and how it was classed

| plan keep item | inventory treatment |
|---|---|
| evidence | `docs/evidence/` whole-tree `current` (3,326 files, 372.6 MB) |
| research | `docs/research/` whole-tree `current` (724 files, 96.8 MB) |
| knowledge hub | `docs/knowledge/` whole-tree `current` (84 files) |
| preregistrations / negative results | inside `docs/evidence/` and `docs/research/`; those trees stay |
| favorites | `docs/favorites/` whole-tree `current` |
| every brief and config | `examples/` whole-tree `current`; queue configs individually `current` or `history`, never `remove` |
| `docs/plan/00`–`09` | `current` (00–10 + README are explicit keeps; 11–13 and design_intelligence are `current` because live code/skills cite them) |
| history | `docs/history/` whole-tree `current`; `manifest.json` untouched |
| anything in a hash manifest | every manifest hit is `current`, including `docs/queue/rolled_readiness_2026-11-15/*` (hashed in `docs/research/typologies/audit_2026-11-15/manifest.json`) |

## Known-reader check (the four names in the plan)

- `tests/test_bo_data.py` — `scratch/bo_m0/r0|s0/...` — **not tracked** in this worktree and `skipif`-guarded; no inventory row, nothing to move.
- `tests/test_tools_analysis_parameter_study.py` — `scratch/bo_m0/b2|r0|s0/...` — same: untracked and skip-guarded.
- `tests/test_brief_truth_replay.py` — prefers committed `docs/evidence/home_crowe_v9_offline_2026-11-17/`; the `scratch/home_v9_offline_2026-11-17` fallback is absent, and the tests are skip-guarded.
- `hornlab_search/gui/data.py` — scans `docs/data` and `scratch/gate_audit_*` at run time; no tracked `scratch/gate_audit_*` exists.

**Reader the plan missed:** `tests/test_gui_views_analysis_m1.py:23` reads `scratch/bo_m0/s10/fixtures/{full,degraded}/{parameter_study,source_fidelity}.json` with a hard assert (no skip). Those four files are `remove-with-reader`: move them to `tests/fixtures/` and update the test in step 6, or the offline suite fails.

## Judgement calls and assumptions

1. A code/docstring **citation** of a doc or scratch path counts as a blocker (`current`), not as proof of a runtime read. This errs toward keeping files: it is why 25 plan files, 12 handoffs and 64 queue files are `current` rather than `history`.
2. Citations from one scratch file to another count as documentation, so 259 fable-architecture files are `history`. They can be deleted as a cluster once the 12 `current` fable files are rehomed; deleting the cluster alone would orphan only scratch-internal links.
3. Root `scratch_*.json` are `remove` even though one stale findability inventory mentions them: an inventory row is not a reader. They are the only non-`scratch/` removes.
4. The four test readers named in the plan point at untracked local scratch and are `skipif`-guarded. The tracked fixture reader the plan missed is listed below and is the only `remove` that will break the suite if moved without its test.
5. Queue files hashed by `docs/research/typologies/audit_2026-11-15/manifest.json` are `current` because the plan says anything in a hash manifest stays.
6. The plan measured 8,873 tracked files; this checkout has 8,896 (23 more, mostly new evidence added after that measurement). All 8,896 are covered by a row.
7. If the owner prefers the plan's "delete and point readers at the tag" approach over archiving, the 265 `history` scratch rows are that delete-with-link-repair set; they are separated from `remove` so the decision is explicit rather than implied.

## Commands run (re-runnable)

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
Set-Location C:/Users/hunte/Hrns/hornfab-cleanup
python docs/evidence/repo_cleanup_2026-12-08/build_inventory.py

# fixed-string candidates + unique distinctive stems
git ls-files -z   # candidate set + unique token stems
rg --json --hidden --no-ignore -F -f docs/evidence/repo_cleanup_2026-12-08/_reference_tokens.tmp -g '!.git' -g '!**/__pycache__/**' -g '!*.pyc' -g '!docs/evidence/repo_cleanup_2026-12-08/**' -g '!*.png' -g '!*.jpg' -g '!*.jpeg' -g '!*.gif' -g '!*.webp' -g '!*.ico' -g '!*.npz' -g '!*.npy' -g '!*.pdf' -g '!*.stl' -g '!*.obj' -g '!*.glb' -g '!*.zip' -g '!*.bin'
# per-directory referrer counts (26 bulk-directory tokens)
rg --json --hidden --no-ignore -F -f docs/evidence/repo_cleanup_2026-12-08/_dir_tokens.tmp .
# parent-directory citation check for remove candidates (29 bucket tokens)
rg --json --hidden --no-ignore -F -f docs/evidence/repo_cleanup_2026-12-08/_bucket_tokens.tmp hornlab_search tools tests drivers .github .claude .agents .opencode examples conftest.py pyproject.toml
```

The scan reads the working tree, which was clean apart from this output directory (`git status`: only `?? docs/evidence/repo_cleanup_2026-12-08/` and one ignored `tools/agent/__pycache__/`). It does not read untracked `runs/`, `dataset/`, `system_runs/` or `.venv`; those are off limits per the plan.

Machine-readable detail: `references.json` (every reference, every row) and `INVENTORY.csv` (1164 rows).
