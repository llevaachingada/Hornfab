> **Amendment 2026-12-14 22:35 ET (acoustics):** drop `dd78be3866b6` from R7. It already has stored 8-18 kHz bands
> (`runs/analysis/senior_review_2026-12-14/hf/f1/dd78be3866b6/bands/A|B`; H 50 deg at 12.7 kHz). R7 is four horns. Run order stays Engineering's
> recorded sequence (R1 → R5 → R2 → R7 → R6). R8 remains a proposal only; do not schedule.

# ACOUSTICS request 2026-12-14T22:30 ET: R7 portfolio HF pass, R8 size-diverse discovery

From the acoustics lane (Claude), applying the owner's size addendum (`docs/handoffs/INSTALLED_SYSTEM_SIZE_POLICY_OWNER_ADDENDUM_2026-12-14.md`). Evidence: `docs/evidence/reference_speaker_2026-12-14/DECISION_RECORD.md` section 2.

**Priority across all ACOUSTICS requests:** R1, R5, R2, **R7**, R6, R3, R4, **R8**. Nothing here interrupts Queue 2.

## R7. One-band HF pass for five portfolio leaders (GPU, about 3-4 min)

| Field | Value |
|---|---|
| Decision it resolves | Whether the compact-to-18 inch leaders keep their angle from 8 to 12.7 kHz. Below 8 kHz, wider horns are steadier; above 8 kHz the wide December horns collapse. Without this, the portfolio cannot compare sizes on the owner's 12.7 kHz rule |
| Designs | `9dbd798a252a` (run `20261212T033943Z-screen-e1d1be`); `b8675f98dee6` (same run); `c9c87b86c8b7` (`20261209T204746Z-screen-fad467`); `f9e06f122c15` (`20261211T015220Z-screen-0b19f9`); `cc281ea5e199` (`20261211T144842Z-screen-f95f7c`) |
| Command | `tools/hf/hf_band_audit.py --profile ext --epw-a 6 --epw-b 6 --bands A` with a cohort file of these five, as in the earlier F1 pass (`runs/nights/senior_firm_2026-12-14.yaml` job `f1_hf_ext8`, PYTHONPATH on the hf-research worktree). Output to `runs/analysis/reference_speaker_2026-12-14/hf_portfolio/` |
| Cost | Band A (8-12.7 kHz, 5 frequencies). The F1 band A run took 33.6 s at 10,766 dofs, so about 30-40 s each. Total about 3-4 min including mesh |
| Prerequisite | None beyond a free GPU. All five are legacy 36 mm / 2 deg exits, so the driver-exit fix is not needed |
| Abort | Stop if the first design's band-A mesh exceeds the DOF guard. That design needs a separate quote |
| Prediction (frozen here) | All five lose H angle above 10 kHz like the December cohort (H below 65 deg at 12.7 kHz). The two `sculpted_rosse_dir_v2p` leaders behave like `e914` |

## R8. Size-diverse discovery campaign (proposal; schedule only after R1, R5, R2)

**Problem found:** in recent searches the hard knob bounds, not the soft size penalty, restrict size discovery (`docs/evidence/reference_speaker_2026-12-14/data/size_audit.txt`):
- Width-capped runs pile against their upper width bound.
- Queue 2 bounds width to 430-500 and height to 250-340 mm, inside a soft envelope that allows 650 x 507.
- The penalty is a median 2.5 % of the objective where it applies.

**Proposal:** a new, separately identified research campaign. Live and historical runs and briefs are untouched.

| Item | Specification |
|---|---|
| Size knob bounds | Set from physical and solver validity only (for example width 300-600 mm, height 240-420 mm, where the generator supports them). Size preference stays in the existing soft size5 penalty |
| Diversity | Use the existing quality-diversity or archive machinery (CMA-ME archive selection per `hornlab-archive-selection`) with **mouth width as a descriptor**: 25 mm cells, about 300-600 mm. Each cell keeps its best acoustic-only design |
| Reporting | Size-adjusted fitness and acoustic-only fitness (W1 Home, and `home_w1_12k7_v1` where the HF band is solved) side by side, plus outer W x H x D |
| Family | First, a family that accepts the driver exit. `osse_rollback` (Crowe-X) supports 25.4 and 36 mm; the sculpted R-OSSE families accept only 36 mm / 2 deg. A second arm on `sculpted_rosse_dir_v2p` gives the best-evidence family at 36 mm |
| Budget | Engineering prices it from measured seconds per evaluation; I suggest at most 2 GPU-hours per arm in the first increment |
| Stop | A cell that improves less than 0.1 deg worst RMS over two increments is closed |
| Success | A width-binned Pareto set: at least one in-window horn per 25 mm cell from 330 to 500 mm, with HF behaviour known for the best of each |

**Offline step first, no GPU:** re-rank compatible stored responses acoustic-only by width cell (done for W1 in `data/size_pareto.csv`). The campaign then fills only the empty or weak cells.
