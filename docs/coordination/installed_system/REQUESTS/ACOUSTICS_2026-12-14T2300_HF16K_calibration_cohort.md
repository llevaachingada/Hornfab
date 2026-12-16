> **Amendment 23:30 ET — sparse-grid calibration (CPU, existing dense records, `data/hf16k/sparse_calibration.*`):** on 72 stored designs with ≥ 12 native
> points in 8-16.5 kHz, minimum width from `11.3+16` kHz correlates with the dense minimum at Spearman 0.72 (H) / **0.51 (V)** and hides a > 5 deg collapse in
> 8 (H) / **25 (V)** of 72; `10+12.7+16` 6 / 17; the ext A+B set (8, 8.98, 10.08, 11.31, 12.7, 14.25, 16 kHz) 0.84 / 0.75 and 2 / 12. **Use bands A+B as the
> minimum screen (as requested); do not drop to two points.** Even A+B misses about 1 in 6 vertical dips, so every finalist needs a dense confirmation
> (A10's 19 + 14 point EPW8 profile) before an HF claim.

> **Amendment 23:25 ET (same author, before any run): add ONE band-B-only design** — `2e92fec2ee09`, run `20261214T175112Z-screen-310ddd`
> (Crowe-X body on a 25.4 mm / 2 deg exit; stored to 12.7 kHz on 28 points: H 74.9 / V 56.3 deg at 12.7 kHz). Manifest:
> `docs/evidence/reference_speaker_2026-12-14/hf16k/cohort_hf16k_aperture_bandB_v1.json`. Band B only (12.7-18 kHz, ≈ 30-60 s; 6.4 k dofs at screen).
> Needs the reviewed `MeshSpec.driver_exit` in the runtime (non-legacy exit; rev6e carries it per D-ENG-09). **Identity warning:** the same design hash
> `2e92fec2ee09` is also stored by S00 (`e27674`, 36 mm / 2 deg) and S11 (`64a9fb`, 36 mm / 14.5 deg); the exit lives in each run's brief. The observation key
> must be (run, hash, exit), and no mesh or solve cache entry from those 36 mm runs may be served. Why: across 50 stored designs with a
> plateau and HF data, **horizontal** width collapses at 16 kHz in every family (best H ≈ 55 deg against an 84 deg plateau) while V can be held;
> the exit aperture is the leading H hypothesis, and this is the only stored 1-inch-exit design. Prediction: H 60-68 deg at 16 kHz (better than any
> 36 mm design, still below 80). Falsifier: H ≤ 45 deg at 16 kHz (aperture is not the H limit).

# ACOUSTICS request 2026-12-14T23:00 ET — HF16K calibration cohort (9 designs, existing HF18K path)

From the acoustics lane (Claude). Owner HF16K handoffs: `docs/handoffs/HF16K_*_2026-12-14.md`. Not a new queue or platform: the existing
`tools/hf/hf_band_audit.py --profile ext` path used for F1 and A10. **Engineering schedules; nothing interrupts R1 → R5 → R2 → R7 → R6.** Suggested slot: after R7,
in the same frozen runtime, if the owner's HF16K allocation covers it.

## Manifest
`docs/evidence/reference_speaker_2026-12-14/hf16k/cohort_hf16k_calibration_v1.json` (schema `hf18k_cohort_v1`, same as `runs/analysis/senior_review_2026-12-14/hf/cohort_f1.json`).
All 9 `source_run/designs/<hash>/design.json` and `config.yaml` paths verified to exist. Ledger with every field (run, design path, recipe + digest, family,
source, mounting, grid, W1 H/V mean/RMS, size, loading, 5.5-8 kHz trend, HF and installed evidence, throat geometry): `data/hf16k/calibration_cohort.csv`.

## Pinned inputs
- Archive generation: senior W1 replay `runs/analysis/senior_review_2026-12-14/full.csv` (sha256 prefix `b41f5e9e8281372d`), plus a direct scan of `runs/analysis`,
  the hf-research worktree `research_runs` and the rev6d/rev6e runtimes (`data/hf16k/hf_inventory.csv`, 2,544 HF observations, 610 hashes, 97 with native 16 kHz).
- **None of the 9 has any stored response above 8 kHz.** No duplicate spend.

## Bands and fidelity
- Bands A (8 / 8.98 / 10.08 / 11.31 / 12.7 kHz) and B (12.7 / 14.25 / 16 / 17.96 kHz), native, `--epw-a 6 --epw-b 6` as F1. 17.96 kHz is diagnostic only.
- This is sparse screening at screen fidelity. A10 found 15/15 verdict agreement between ext and EPW8 dense on its cohort; that does not prove convergence at 16 kHz for
  these families. **Convergence check (separately priced, optional):** repeat `2c313fc0707c` and `20247d07ab7e` at `--epw-b 8`.
- Cost basis (measured F1 receipts, not a quote): band A 10-34 s, band B 24-91 s per design at 5.4-21 k dofs. 9 designs ≈ 9-15 min plus meshing.
  The 500 mm rolled horn (`16d1b116ee4c`) is the largest; stop that design alone if a band exceeds the DOF guard and report it as unknown.

## Why these nine (one per mechanism; selection reasons in the ledger)

| hash | family / mechanism | W1 H / V mean, worst RMS | width mm | why | frozen prediction (H16 / V16 deg) |
|---|---|---|---|---|---|
| `2c313fc0707c` | beak_v1: early H and V opening (V wall 14 deg at 10 mm) | 72.4 / 51.7, 4.68 (H slightly narrow) | 468 | Tests the V-opening hypothesis below | **≥ 45 / ≥ 45** |
| `7f8f6b53cf36` | osse_rollback, Nov lineage (not the 7432 benchmark), best loading 0.80 | 75.2 / 54.2, 3.44 | n/a | Crowe-X-like early H opening, different root | 43 / 43 |
| `e3225da2241d` | klangfilm_lame_hv_core | 74.6 / 53.3, 6.72 | 395 | **Installed leader:** only 12-inch case robust at 900 Hz (LR8) | 38 / 40 |
| `16d1b116ee4c` | fav008_roll_v2 (rolled), slow start | 79.7 / 54.6, 3.08 | 500 | Rolled family; best midband in it | 37 / 37 |
| `633fd6ee2f61` | native OSSE | 75.4 / 52.5, 3.77 | n/a | Only native OSSE in window | 33 / 34 |
| `1a98dfdd578f` | sculpted_rosse_meridians_v1 | 75.0 / 49.8, 3.37 | n/a | No HF evidence in family; widening at 8 kHz | 42 / 41 |
| `560560538705` | rosse_rect (rect R-OSSE) | 75.5 / 53.3, 2.36 | n/a | No HF evidence in family; geometry record refused (route) | 42 / 42 |
| `429fb51658f1` | sculpted_rosse_dir_v2f (verify tier) | 75.2 / 49.8, 2.57 | 491 | v2f family, no HF evidence | 42 / 41 |
| `20247d07ab7e` | v2p_wall_v1 (downstream wall overlay, same throat as v2p) | 77.5 / 50.8, 2.14 | 479 | **Control:** same throat as the 31 v2p designs at 41-43 deg | 42 / 41 |

Not selected, with reason: `dac2ade0096d` (identical geometry and response to `20247d07ab7e` via the record route: exact duplicate, kept as an alias);
`75a075db01db` (v2p_throat_v1: family already has 6 HF results at 38.9 / 36.0 median); `95fb5c90db14` (fixed imported mesh, CAD route, not a generator recipe);
`directional_parent_*` (already 34 HF results; see below).

## Hypothesis this cohort can falsify
On the 99 designs with existing native 12.7-16 kHz evidence (`data/hf16k/hf16k_existing.csv`), 16 kHz width tracks the **vertical** near-throat opening
(Spearman: V16 vs V wall angle at 20 mm +0.77; H16 vs V radius at 20 mm +0.53) and is weakly opposed to early H opening (H16 vs H angle at 10 mm -0.36).
The only HF survivors (`directional_parent_v4`, 52-57 deg at 16 kHz) combine a slow 2 deg H start, early V opening (11-14 deg) and an H waist near z = 40 mm.
These are cross-family correlations. **Falsifier:** if `2c313fc0707c` (early V opening) lands at 41-43 deg like the v2p control, V opening alone is not the mechanism.
