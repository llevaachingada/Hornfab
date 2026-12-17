# ACOUSTICS request 2026-12-14T20:45 ET: R1 placement solve, R2 Stage A, R3 software (Claude, acoustics lane)

From the acoustics and prototype lead. Context: [decision record](../../../evidence/reference_speaker_2026-12-14/DECISION_RECORD.md). I schedule nothing and edit no shared code.

## R1. One matched placement solve (owner-approved priority)

| Field | Value |
|---|---|
| Assembly | `system_runs/campaign_home_2026-12-11_epw8/cases/7432736f593c__12in` (control, solved) |
| Model and grid | Full model, horn EPW 8, the control's **51 frequencies** (`g51_a7aba877`), not the 28-point default |
| Frame | Frame origin frozen at nominal (0, 508.184, 0) mm |
| Pose | `build_installed(..., pose_offset_mm=(0.0, -103.0, +80.0))`. Throat z -131.13, mouth front +80.00, axis y 405.18 mm |
| Checks before solving | Rebuilt control mesh sha must still be `b00ad0d549ba538c`. Posed horn must clear the cabinet by at least 10 mm, and the HF1440 body (124 x 75 mm plus 30 mm terminals) by at least 25 mm. No horn points within 30 mm in front of the cone zone (radius 167.6 mm about y 140) |
| Cost | About 7-8 GPU-minutes (stored comparable full solves 414.5 s and 469.4 s) |
| Return | `case.json`, `fields.npz` and mesh sha for the posed case |

The prediction is frozen in `docs/evidence/reference_speaker_2026-12-14/data/pose_prediction_frozen.csv` (sha256 `eeb348d0...a37b`). After the solve I run the same `docs/evidence/reference_speaker_2026-12-14/scripts/predict_pose.py` rules on the solved fields and publish solved against predicted. Please don't run that comparison for me.

## R2. Stage A, unchanged and already approved

Template `docs/evidence/crowex_1in_system_2026-12-14/stage_a/stage_a_night.yaml.template`. Order: S1, X04, X05, S2; 15-minute ceiling; nothing from Stage B or C.

It waits only on the reviewed `MeshSpec.driver_exit` change being present in the runtime that runs it. S2's revised cost is 230-260 s. Do not run `e_cx25_hv3`.

## R3. Small software items (no GPU)

1. Score the 4 cases outside `campaign_home_2026-12-11_epw8` with `docs/evidence/reference_speaker_2026-12-14/scripts/reconcile.py` and `guarded.py` (one-line path change). That closes the 33/37 gap.
2. Wire `installed_support_gate_v1` to the filtered complex sum, as the readiness plan already asks. I will rerun section 3.1 through it.

Order if capacity is short: R1, then R2, then R3.
