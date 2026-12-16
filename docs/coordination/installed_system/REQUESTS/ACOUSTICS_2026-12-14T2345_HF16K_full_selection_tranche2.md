# ACOUSTICS request 2026-12-14T23:45 ET — HF16K full diverse selection: tranche 2 (18 designs) + the complete ledger

From the acoustics lane (Claude). Completes the HF16K selection of the owner's handoffs. Tranche 1 = the calibration cohort (9) + aperture test
(`2e92fec2ee09`, band B) in `ACOUSTICS_2026-12-14T2300_HF16K_calibration_cohort.md`. **Tranche 2 should run only after tranche 1 has been read**
(Acoustics will say within one session whether the calibration changes the list). Engineering schedules; R1 → R5 → R2 → R7 → R6 first.

## Pinned inputs and method (all CPU, read-only, no shared index written)
- Generation: senior W1 replay `full.csv` sha256 prefix `b41f5e9e8281372d`; HF inventory of 2,544 observations / 610 hashes (`data/hf16k/hf_inventory.csv`).
- Pool: 8,318 unique W1-valid horns within 5 deg of both angle windows, worst RMS ≤ 8 deg (no 3 deg cutoff, no size limit) → preselection 582
  (≤ 60 per family, ≤ 8 per run, composite of RMS, loading, width) → contract-v2 geometry descriptors (H/V half-widths at z = 5-70 mm, wall angles,
  mouth, depth; record route, forward branch only) → exact-duplicate test (4 aliases found) → within-family farthest-first (48) → curated to 28
  (rules and every reason in `scripts/hf16k_final.py`). Families with measured HF collapse (v2p, 31 designs; rolled, 3) are limited to rows outside
  the measured cluster. `directional_parent_*` already has 34 HF results and is used as a mechanism reference, not re-solved.
- Files: `data/hf16k/ledger_all.csv` (582 considered, reason per row), `selection_v1.csv` (48 algorithmic), `final_selection_v1.csv` (28 with full fields:
  run, design path, recipe + digest, family, source, mounting, grid, W1 H/V mean/RMS, size, loading, 5.5-8 kHz trend, HF and installed evidence,
  throat geometry, reason, new information), `selection_v1_gallery.png` when rendered.
- **No design in the 28 has any stored response above 8 kHz.**

## Tranche 2 manifest
`docs/evidence/reference_speaker_2026-12-14/hf16k/cohort_hf16k_tranche2_v1.json` (schema `hf18k_cohort_v1`; all 18 source paths verified).
Groups: beak 1, osse_rollback 3, rolled 1, rolled_rect 1, native OSSE 1, rect R-OSSE 1, meridians 2, v2 3, v2f 1, v2p 2 (sizes/lineages outside the
measured cluster), v2p_midbody 1, v2p_throat 1.

## Bands, fidelity, cost
Bands A + B, `--profile ext --epw-a 6 --epw-b 6` (the calibration showed two-point screens hide vertical collapses; see the T2300 amendment).
Cost basis (F1 receipts, not a quote): ≈ 45-120 s per design for A + B at 5-11 k dofs; the 567-651 mm horns are the largest. 18 designs ≈ 15-35 GPU-min.
Dense confirmation (A10's EPW8 19 + 14 point profile) only for designs that keep ≥ 60 deg H at 16 kHz or show a vertical dip, priced separately.

## What it can show
A family-by-family map of 12.7-16 kHz behaviour relative to each horn's own plateau, the size and V-opening dependence within families, and which
roots (if any) beat the 41-43 deg ceiling of the v2p / Crowe-X / rolled families: the input for the 6-10 HF-aware optimisation seeds.
