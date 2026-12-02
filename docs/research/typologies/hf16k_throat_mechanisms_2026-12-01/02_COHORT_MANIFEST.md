# 02 — HF16K Cohort Manifest (2026-12-01)

WP1 deliverable of the HF16K throat-mechanisms program (see `README.md`).  
Frozen: **2026-12-01**.  Config scope: 4–16 kHz diagnostic solves, `solve.freq_grid lo_hz:4000 hi_hz:16000 points_per_octave:12`.

---

## Purpose

This manifest records every config that is part of the HF throat-mechanisms cohort: its provenance
(native run + best design hash), generator family, scoring brief, mesh parameters, and dry-run mesh
stats at the target EPW.  Scores (J) from HF configs are **not comparable across briefs**; the
`__xband16k_diag` suffix in every brief name marks HF-only diagnostic identity.

---

## Section A — New S0 controls (2026-12-01)

Frozen single-point evals of the best-scoring design from each parent run, extended to 4–16 kHz.
All in `examples/typologies/hf16k_cohort_2026-12-01/`.  Dry-run executed 2026-12-01; none exceeded
the 24 000 dof cap; no EPW5 versions required.

| # | Config name | Config file | Parent run (short) | Best hash | Generator type | Brief (suffix omitted) | EPW | Triangles | DoFs (screen) | Cap OK |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `hf16k_s0__crowe_x__e6` | `hf16k_s0__crowe_x__e6.yaml` | 20261120T084006Z-screen-fc4e18 | `4140768780f0` | FREEFORM / osse_rollback | 80x50_700_v11cd | 6 | 34 331 | 17 430 | ✓ |
| 2 | `hf16k_s0__beak__e6` | `hf16k_s0__beak__e6.yaml` | 20261126T134417Z-screen-73885f | `6a04b927cdaa` | FREEFORM / sculpted_rosse_meridians_v1 | 80x50_900_v11cd_open115 | 6 | 44 538 | 22 573 | ✓ |
| 3 | `hf16k_s0__extthroat__e6` | `hf16k_s0__extthroat__e6.yaml` | 20261120T075520Z-screen-a342b2 | `e85cdd7c61f6` | OSSE (pure, ext throat) | 80x50_700_v11cd | 6 | 31 988 | 16 309 | ✓ |
| 4 | `hf16k_s0__v4dir__e6` | `hf16k_s0__v4dir__e6.yaml` | 20261130T195424Z-screen-62fb14 | `4a10d495da36` | FREEFORM / directional_throat_v4 | 80x50_700_v11cd | 6 | 16 435 | 8 419 | ✓ |
| 5 | `hf16k_s0__v4dir_b__e6` | `hf16k_s0__v4dir_b__e6.yaml` | 20261130T201408Z-screen-8b3e45 | `48c97d108a59` | FREEFORM / directional_throat_v4 | 80x50_700_v11cd | 6 | 16 417 | 8 409 | ✓ |
| 6 | `hf16k_s0__v4dir_ctrl__e6` | `hf16k_s0__v4dir_ctrl__e6.yaml` | 20261130T204547Z-screen-8dd0dc | *(no knobs)* | FREEFORM / directional_parent_v1 | 80x50_700_v11cd | 6 | 17 414 | 8 920 | ✓ |
| 7 | `hf16k_s0__rolled__e6` | `hf16k_s0__rolled__e6.yaml` | 20261125T185314Z-screen-5194ae | `aa8c16949362` | FREEFORM / rolled_family_rect_bb_v1 | 80x50_900_v11cd_open115 | 6 | 26 900 | 13 684 | ✓ |

**Notes — Section A**

- `hf16k_s0__crowe_x__e6`: native brief `room_landscape_80x50_700_hf1440_v11cd`; `dof_cap_screen/verify/final` all 24 000.
- `hf16k_s0__beak__e6`: native brief `room_landscape_80x50_900_hf1440_v11cd_open115`; `dof_cap_screen` 24 000, `dof_cap_verify/final` 8 900.  Highest dof count in cohort (22 573); still 6 % below cap.
- `hf16k_s0__extthroat__e6`: pure OSSE (no grid), 32-param freeze.  Seed derives from `cd11c__ext_throat_hvlaw`.
- `hf16k_s0__v4dir__e6` / `v4dir_b__e6`: directional_throat_v4 with E6_replay parent_spec; EPW reduced from native 8 → 6 for HF; `rear_res_factor 1.5` preserved; `dof_cap_verify/final` 8 900 (native).  v4dir_ctrl is the unmodified E6_replay parent (no knobs), matched baseline.
- `hf16k_s0__rolled__e6`: hybrid mode, n_phi 65 / n_s 128; `rear_res_factor 1.5`; all dof_caps 24 000.

---

## Section B — Previously frozen cohort members

These configs existed before 2026-12-01.  Dry-run executed 2026-12-01 to confirm mesh stats.

| # | Config name | Config file (relative to hornlab-search/) | Parent / source | Generator type | Brief (suffix omitted) | EPW | Triangles | DoFs (screen) | Cap OK |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 | `p2_q10__hf16_e6` | `runs/p2_v11_finalists_2026-12-01/configs/p2_q10__hf16_e6.yaml` | fav010_p01_q10 (FAV-010 mrnp01 OFAT q10 point) | FREEFORM / sculpted_rosse_dir_v2p | 80x50_700_v11cd_size5 | 6 | 36 791 | 18 664 | ✓ |
| 9 | `v04_hthroat__g_z22_e50_r17p5__hf16_e8` | `examples/typologies/v04_hthroat_2026-12-01/v04_hthroat__g_z22_e50_r17p5__hf16_e8.yaml` | v04 throat (z22, exp50, r17.5) | FREEFORM / sculpted_rosse_dir_v2p_throat_v1 | 80x60_700_v11cd_home400B | 8 | 26 585 | 13 523 | ✓ |
| 10 | `v07_hthroat__g_z22_e50_r17p5__hf16_e8` | `examples/typologies/v04_hthroat_2026-12-01/v07_hthroat__g_z22_e50_r17p5__hf16_e8.yaml` | v07 throat (z22, exp50, r17.5) | FREEFORM / sculpted_rosse_dir_v2p_throat_v1 | 80x60_700_v11cd_home400B | 8 | 28 208 | 14 339 | ✓ |

**Notes — Section B**

- `p2_q10__hf16_e6`: this config was used as the derivation template for the Section A S0 controls (derivation pattern: add `solve.freq_grid`, change `target.band_hi_hz` and `brief.target.band_hi_hz` to 16 000, append `__xband16k_diag` to `brief.name`).  Brief is `room_landscape_80x50_700_hf1440_v11cd_size5__xband16k_diag` (size5 soft penalty; not the same identity as the 80x50 v11cd closed brief).
- `v04_hthroat` / `v07_hthroat` configs: use `room_landscape_80x60_700_hf1440_v11cd_home400B__xband16k_diag` — a **different brief** (80×60 coverage, home400B size policy) from both the 80x50 v11cd and the 80x50_900 open115 identities used in Section A.  J scores not comparable with Section A.  EPW 8 (native v04/v07 throat design cadence); no EPW6 version exists.
- Design hashes for Section B members: not recorded in this manifest; see native run best.json and the `description:` field of each config for provenance.

---

## Cross-cohort brief identities

| Brief short label | Full brief name | f0 Hz | H cover | V cover | Size policy |
|---|---|---|---|---|---|
| 80x50_700_v11cd | `room_landscape_80x50_700_hf1440_v11cd` | 700 | 60–90 pref 80 | 40–60 pref 50 | hard 600×480×480 |
| 80x50_700_v11cd_size5 | `room_landscape_80x50_700_hf1440_v11cd_size5` | 700 | 60–90 pref 80 | 40–60 pref 50 | soft penalty; hard at 1.10× |
| 80x50_900_v11cd_open115 | `room_landscape_80x50_900_hf1440_v11cd_open115` | 900 | 60–90 pref 80 | 40–60 pref 50 | open 1.15× |
| 80x60_700_v11cd_home400B | `room_landscape_80x60_700_hf1440_v11cd_home400B` | 700 | 60–90 pref 80 | varies | home400B |

**All HF diagnostic variants append `__xband16k_diag` and are NOT rankable against their native counterpart or across rows of this table.**

---

## Mesh summary

All screen dry-runs at f_max 16 000 Hz, throat res_mm 1.786, mouth res_mm 3.573.  Cap is `dof_cap_screen: 24 000`.

| Config (short) | EPW | DoFs | DoF/Cap | Status |
|---|---|---|---|---|
| crowe_x | 6 | 17 430 | 73 % | OK |
| beak | 6 | 22 573 | 94 % | OK |
| extthroat | 6 | 16 309 | 68 % | OK |
| v4dir | 6 | 8 419 | 35 % | OK |
| v4dir_b | 6 | 8 409 | 35 % | OK |
| v4dir_ctrl | 6 | 8 920 | 37 % | OK |
| rolled | 6 | 13 684 | 57 % | OK |
| q10 | 6 | 18 664 | 78 % | OK |
| v04+waist | 8 | 13 523 | 56 % | OK |
| v07+waist | 8 | 14 339 | 60 % | OK |

No EPW5 fallback required for any member.  All quadrants `'1'` (yz+xz symmetry).

---

## Reproducibility checklist

- [x] All 7 Section A configs written at `examples/typologies/hf16k_cohort_2026-12-01/`
- [x] All 7 Section A configs confirmed via `--dry-run --mode screen`; dofs recorded above
- [x] Section B configs confirmed via `--dry-run --mode screen`; dofs recorded above
- [ ] GPU screen solves for Section A configs (requires GPU; not run as of this manifest freeze)
- [ ] Design hash verification for Section B members (see each config's description field)
- [ ] WP2 source-bracket solves (Psi01 BEM; pending)

---

**Frozen by:** HornLab research team  
**Date:** 2026-12-01  
**Status:** WP1 cohort definition complete; GPU solves pending

## Verification by the parent agent (2026-12-01 ~14:20 EST)
Each Section-A S0 config reproduces its native run's best design: the config's `generator` (or `grid`) block is
byte-equal to the native run's `config.yaml`, and every `seed_params` value equals the best design's knob in
`runs/<run>/designs/<best>/design.json` (0 mismatches over 93 knobs; no best-design knob missing from the seed).
Best hashes: crowe_x `4140768780f0`, beak `6a04b927cdaa`, **extthroat `e85cdd7c61f6`**, v4dir `4a10d495da36`, v4dir_b
`48c97d108a59`, v4dir_ctrl (E6) `64d805b58ad1`, rolled `aa8c16949362`. Source block seen as 18 mm / 2 deg on crowe_x and
beak (others inherit the same driver block via their briefs - confirm per config before solving).
NOT done by the sub-agent: per-parent H/V throat meridians and an explicit source-block table (do before WP3/WP4 transfer
to a non-v2p family). No solves launched; queue the S0 controls only per `04_HANDOFF_2026-12-01.md` step 4.
