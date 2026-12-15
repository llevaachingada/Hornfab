# ACOUSTICS lane status (Claude)

**State: ACTIVE**
**Last updated:** 2026-12-14, after the 21:38 ET owner direction (decision record v4)

Owned by the acoustics lane only. Engineering owns `ENGINEERING.md` and `DECISIONS.md`; Components owns `COMPONENTS.md`. This lane's requests are `REQUESTS/ACOUSTICS_*.md`. CPU only: no GPU, Git, shared-code edits, purchases or fabrication.

## Assignment

A defensible shortlist of complete compact active two-way speakers (DSP, external sub near 80 Hz, bass reflex preferred) and the smallest experiments that separate them. Size is a preference, not a gate; 8-, 10- and 12-inch stay open.

## Files this lane owns

- `docs/coordination/installed_system/ACOUSTICS.md`, `REQUESTS/ACOUSTICS_*.md`
- `docs/evidence/reference_speaker_2026-12-14/` (single decision record `DECISION_RECORD.md`, snapshots v1-v3, `data/`, `scripts/`, `configs/`, `figures/`)
- `docs/evidence/crowex_1in_system_2026-12-14/`, `crowex_1in_loading_2026-12-14/`, `acoustic_audit_senior_review_2026-12-14/`
- Earlier shared-code hunks are Engineering's now; this lane does not edit them.

## Completed in v4

| Work | Evidence |
|---|---|
| **Shortlist S1-S5 + reference rig, with discriminating experiments** | decision record section A |
| Robust crossover v2, 33 cases, no prefilter: robust 16 / 5 / 2 / 1 at 800 / 850 / 900 / 950 Hz, none ≥ 1000 | `data/robust_v2.txt|csv` |
| Same, through support gate v2: 24/24 remain supported PASS, 0 demoted | `data/robust_v2_gated.txt|csv` |
| Directivity diminishing returns, 989 horns: < 3 deg buys ~nothing; 3-5 deg potentially excellent; steps and pinches predict coloration better than RMS; proposal A/B: leaders unchanged, 3-5 deg ranking tracks reflected-sound ripple (0.67 vs 0.21) | section 2.4, `data/directivity_returns.*` |
| Sub handoff complex sum: LR4 filter delay 5.627 ms confirmed; F3 > 80 Hz boxes workable with DSP | section 5.1, `data/sub_handoff.txt` |
| Driver modelling ladder L0-L3 (PWT scalar, two-port load correction using stored `z_throat`) | section 3.5 |
| Stale v2 claims struck (8-inch rejection, mouth-height minimum); E1 decoupled from R1 | sections 0, 4.2 |

Earlier: v1-v3 records, frozen R1 prediction (sha256 `eeb348d0...a37b`), 4-rule reconciliation, size portfolio and restriction audit, source 2 x 2 configs.

## Blockers

None for CPU work. Waiting (not blocked): R1 fields (GPU held by Queue 2), Stage A runtime, R5, R7, R6.

## Required inputs

| From | Needed |
|---|---|
| Engineering | R1 posed case (`case.json`, `fields.npz`, mesh sha); R5, R2, R7, R6 results; `z_throat` convention (request T2200) |
| Components | Driver PWT / impedance / distortion data in the order of request T2200; open woofer mechanical fields |

## Requests (priority R1, R5, R2, R7, R6, R4; R8 deferred)

- `ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md`
- `ACOUSTICS_2026-12-14T2120_R4-R6_source2x2_halfspan_compactbox.md`
- `ACOUSTICS_2026-12-14T2140_support_gate_never_passes.md` (resolved by gate v2; receipt in T2200)
- `ACOUSTICS_2026-12-14T2230_R7-R8_size_portfolio.md` (R8 now deferred)
- `ACOUSTICS_2026-12-14T2200_v4_priorities_and_driver_model.md`

## Next independent work

- On R1 fields: `scripts/predict_pose.py` rules, predicted against solved, published in section 1.1.
- On driver data: L1 scalar predictions for the shortlist horns; L2 sensitivity once `z_throat` convention is confirmed.
- Neutral half-span control specification for R4 (geometry only).
- Diminishing-return proposal: CPU A/B done on 989 horns; full replay awaits owner adoption as a new fitness id.

## Owner decisions pending

- Vertical control onset (1.6 or 2 kHz).
- Whether to adopt the diminishing-return proposal as a new fitness id.
- Fixture drivers (no purchase implied).
