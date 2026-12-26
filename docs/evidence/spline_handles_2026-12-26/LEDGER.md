# Evidence ledger: spline handles

Append only, newest **last**. Correct an old entry with a new dated line. Numbers need a path. Format: what, why, how, result, verdict, next.

## L1 - 2026-12-26 13:20-13:46 - Audit and research
- **Why:** owner asked if finished horns should be tuned with spline handles, as the Boundary Lab author described.
- **How:** 8 read-only agents and 2 checkers. The owner found that too many; later steps are done inline.
- **Result:** [FINDINGS.md](FINDINGS.md). 73 claims confirmed, 18 corrected, 2 not checkable.
- **Verdict:** worth one controlled test. Start from the parent `04d3561b8b20`, not `633722def7dc`, and judge to 12.7 kHz.

## L2 - 2026-12-26 13:35 - Do small edits add up? (stored solves, no GPU)
- **Why:** if yes, a model needs about one solve per handle, not 25.
- **How:** `scripts/linearity_beamwidth.py`, `scripts/linearity_pressure.py` on `docs/evidence/fold_study_2026-12-10/audit.json`.
- **Result:** H + V bumps add up within 5-7 % at 3 mm on 5 horns. A complex-pressure model from 3 solves ranks the rest at 0.94-0.98 to 6 mm, wobble error 0.08-0.16 deg.
- **Verdict:** use a linear pressure model, not CMA. Valid to 8 kHz only.

## L3 - 2026-12-26 13:44 - Handle geometry prototype (CPU)
- **How:** `scripts/handles_proto.py`, 5 x 3 handles on the parent.
- **Result:** zero is bit-identical. The owner's +3 mm bump is matched to 0.11 mm rms, 0.46 mm at worst. 300 of 300 random settings to +-8 mm pass the fold checks. Not meshed yet.
- **Verdict:** build it, with 12 handles moved closer to the driver, where high frequencies react most.
- **Next:** PLAN step 2.
