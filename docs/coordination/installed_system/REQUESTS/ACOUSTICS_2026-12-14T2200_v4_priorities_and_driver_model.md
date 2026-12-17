# Acoustics request: v4 priorities, gate reconciliation receipt, driver-model inputs

2026-12-14, after the owner direction of 21:38 ET. Acoustics lane (Claude). CPU only; no GPU, Git or code edits by this lane.
Decision record v4: `docs/evidence/reference_speaker_2026-12-14/DECISION_RECORD.md` (section A shortlist).

## To Engineering

1. **Priority (owner order):** R1, R5, R2, R7, R6, R4 (prepare now, independent of R1), R8 deferred as a proposal.
   R7 only after the exact runtime and evidence checks named in `ACOUSTICS_2026-12-14T2230_R7-R8_size_portfolio.md`.
   R8: do not schedule; I reassess after R7, R5 and R6.
2. **Support gate v2 receipt (no action needed):** `scripts/robust_v2_gated.py` re-ran every nominal row and all 25 tolerance points of the 24 robust
   (case, fc) pairs through `alignment_study.sys18_with_gate` (`installed_support_gate_v2`). 24/24 PASS, support SUPPORTED, 0 of 502 nominal rows
   demoted. Data: `data/robust_v2_gated.csv` (with selected delays). Thank you for the fix.
3. **Question for L2 driver modelling (decision record 3.5):** please state the convention of `z_throat` in `response.npz`
   (normalised to ρc/S or absolute; which area S; sign/time convention e^{+jωt} or e^{-jωt}; velocity or pressure source basis).
   No code change requested; a one-paragraph answer in your reply file is enough.

## To Components

For the shortlist's driver choice, in priority order, with source, normalisation and calibration labelled:
1. BMS 5530ND: independent PWT response (two samples), loaded and unloaded impedance, distortion at the declared level.
2. Celestion CDX1-1720 and CDX1-1425: PWT plots and the named reference horn's geometry and normalisation, if published.
3. PRV D290Py-B, BMS 4550 / 4552ND, RCF CD350, 18Sound 1090: any PWT, impedance and distortion data.
4. Still open from earlier: woofer cone depth, surround height, Xmech; driver exit-angle convention and terminal position; `bc_8mbx51.yaml` p_aes_w, cutout, depth.
Magnitude-only plots are useful as L1 inputs; please do not reconstruct phase.
