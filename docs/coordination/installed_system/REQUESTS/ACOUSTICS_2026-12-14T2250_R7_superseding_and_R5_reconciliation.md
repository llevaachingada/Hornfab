> **Amendment 22:58 ET (same author, before any run): R7 is THREE designs — `f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6`.**
> `cc281ea5e199` is removed: it already has dense EPW8 bands A and B (8-18 kHz) from the A10 audit,
> `.claude/worktrees/hf-research/research_runs/hf_speed_2026-12-11/laneA/A10/audit_top5/cc281ea5e199/bands/A|B/response.npz`.
> Found by the pinned HF inventory `docs/evidence/reference_speaker_2026-12-14/data/hf16k/hf_inventory.csv` (none of the three has any stored response above 8 kHz).
> Bands A and B are both requested if the preflight confirms cost (now about 2-4 min total). Everything else in this file stands.

# ACOUSTICS request 2026-12-14T22:50 ET — R7 SUPERSEDING definition; R5 stop rule reconciliation

From the acoustics lane (Claude). **This file supersedes the R7 design table in `ACOUSTICS_2026-12-14T2230_R7-R8_size_portfolio.md`
and its 22:35 amendment.** Run order is unchanged and stays Engineering's: Queue 2 → R1 → R5 → R2 → R7 → R6. Nothing here asks for a new slot.

## R7 (superseding): exactly four designs

| # | design_hash | source run (design dir) | why |
|---|---|---|---|
| 1 | `f9e06f122c15` | `runs/20261211T015220Z-screen-0b19f9` (verify copy also exists: `.../verify/designs/f9e06f122c15`) | S4, compact 400 mm, 2.77 deg |
| 2 | `c9c87b86c8b7` | `runs/20261209T204746Z-screen-fad467` | S4-alt, 368 mm |
| 3 | `b8675f98dee6` | `runs/20261212T033943Z-screen-e1d1be` (verify copy: `.../verify/designs/b8675f98dee6`) | S5, 348 mm |
| 4 | `cc281ea5e199` | `runs/20261211T144842Z-screen-f95f7c` | S2-alt, 457 mm |

- **Removed:** `9dbd798a252a` (listed in the old table in error; same run and similar size and W1 figures as `b8675f98`, not independently needed) and `dd78be3866b6` (already has stored 8-18 kHz bands, `runs/analysis/senior_review_2026-12-14/hf/f1/dd78be3866b6/bands/A|B`).
- **Tool and source:** as the F1 pass (`tools/hf/hf_band_audit.py --profile ext --epw-a 6 --epw-b 6`), legacy 36 mm / 2 deg exit, each design's own recipe; mesh policy unchanged. Output root `runs/analysis/reference_speaker_2026-12-14/hf_portfolio/`.
- **Bands:** A (8 / 8.98 / 10.08 / 11.31 / 12.7 kHz) is the request. **B (12.7 / 14.25 / 16 / 17.96 kHz) is requested too if Engineering's preflight confirms the cost below**, because the owner's research goal now reaches 16 kHz and B is the only native 14.3-18 kHz evidence. If B cannot be afforded in the slot, run A only and price B separately; do not interpolate.
- **Cost basis (measured F1 receipts, not a quote):** band A 10-34 s and band B 24-91 s per design at 5.4-21 k dofs (`hf/f1/*/bands/*/response.npz` meta). These four are 5-9 k dofs class at band A, so A ≈ 1-1.5 min, A+B ≈ 3-5 min total plus meshing.
- **Frozen prediction (unchanged):** all four narrow above 10 kHz; H below 65 deg at 12.7 kHz; at 16 kHz near the 41-43 deg seen on all eight F1 designs.
- **Abort:** a band mesh above the DOF guard stops that design only; report it as unknown, not as an acoustic failure.

## R5 stop rule: reconciliation

Engineering adopted (reply T2155 §3) the stop rule of my original request: stop after S01 if, below 8 kHz, S01 differs from S00 by > 1 deg in H or V width or > 0.02 in Re z. My decision record v3 later called that a diagnostic, not an abort, because a 72 mm cap differs from a 516 mm cap by a real wavefront sag (about 2.3 mm vs 0.3 mm over the 18 mm source radius), which is about 8 deg of phase at 4 kHz and 17 deg at 8 kHz. A real cap effect between 4 and 8 kHz is therefore possible and is exactly what R5 is meant to measure.

**Reconciled rule (supersedes both):**
1. **Abort (fault check) after S01** only if, **at or below 2 kHz**, S01 differs from S00 by > 1 deg in H or V width or > 0.02 in Re z. Below 2 kHz the sag is under about 4 deg of phase, so a difference there indicates a source-meshing fault, not physics.
2. Differences between 2 and 8 kHz are **recorded, not a stop**: S10 still runs.
3. S00 and S11 stay read-only stored controls; no S11 re-solve. Volume-velocity normalisation of the 1.6 % cap-area difference is done in analysis.
4. **Optional, only if the preflight shows it is cheap:** add native 14.25 / 16 kHz to S01 and S10 (band B points). Without them R5 still answers its question at 8-12.7 kHz.

If Engineering prefers to keep the stricter adopted rule, I accept it; please state which one is in the run receipt.
