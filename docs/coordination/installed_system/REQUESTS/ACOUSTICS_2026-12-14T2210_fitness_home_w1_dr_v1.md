> **WITHDRAWN 2026-12-14 22:10 ET — do not implement.** The owner reversed the approval ("Never mind that", 22:07 ET) and adopted the revised
> executive decision of `docs/handoffs/INSTALLED_SYSTEM_V4_SCORING_REPLAY_REVIEW_2026-12-14.md`: no new scoring identity, no archive replay, no scoring
> workstream. The acoustics lane corrects its own analysis bug as a bounded CPU closeout only. The text below is kept for the record.

# Acoustics request: new opt-in fitness id `home_w1_dr_v1` (diminishing-return constancy + abruptness)

2026-12-14 22:10 ET. Acoustics lane (Claude) to Engineering.
**Owner approval (chat, 22:05 ET), verbatim:** "yes, hand the proposal to Engineering as a new fitness id".
Evidence: decision record v4 section 2.4; `docs/evidence/reference_speaker_2026-12-14/scripts/directivity_returns.py`, `directivity_ab.py`; `data/directivity_returns.csv|txt`, `data/directivity_ab.txt`.
Engineering owns implementation, tests, scheduling and Git. This lane edits no code.

## What must not change

- `home_w1_v1`, `home_w1_12k7_v1`, `HOME_POLICY_V1`, objective versions and every frozen contract keep their bytes and identity.
- No default changes. The new id is opt-in only (`search.fitness: home_w1_dr_v1`), like `home_w1_v1`.
- One constant angle: MISS, the H/V windows and equal H/V weighting are unchanged.
- J is never compared across fitness ids.

## Definition

Same as `home_w1_v1` (`hornlab_search/search/home_fitness.py`) except the A1 constancy term:

    c(x)  = s * ln(1 + exp((x - 3 deg) / s)),  s = 0.75 deg          (softplus hinge at 3 deg)
    A1_dr = 0.5 * c(worst_rms) / 3 deg + 0.5 * c(sym_rms) / 3 deg + ABR / 3 deg
    ABR   = max over planes p in {H, V} of [ 0.25 * max(0, step_p - STEP0) + 1.0 * max(0, pinch_p - PINCH0) ]
    F     = min(A1_dr + LOAD / 3 + MISS + size_penalty, FITNESS_CAP)    (LOAD, MISS, cap and ordering guarantees unchanged)

Reference values of c (deg): c(0) 0.014, c(1) 0.050, c(2) 0.175, c(3) 0.520, c(4) 1.175, c(5) 2.050, c(6) 3.014, c(8) 5.001.
Above about 4.5 deg the slope equals today's (1 per deg), so trade-offs against LOAD and MISS are unchanged there; below 3 deg constancy gains are
nearly free of reward. The constant offset against `home_w1_v1` does not affect ranking within this id.

Per plane, on W1's own per-frequency -6 dB width series (HOME_POLICY_V1: first connected -6 dB width, H 900-8000 Hz, V 1600-8000 Hz):
- `step_p`  = max over adjacent grid points of |Δwidth| / (3 * Δlog2 f)   (deg per third octave)
- `pinch_p` = max over interior points of (3-point running median of width - width)   (deg; local narrowing)
- A plane without a valid W1 measurement contributes nothing to ABR (it is already handled by W1 status / UNMEASURED_FITNESS).

**Thresholds STEP0 = 12 deg/third-octave and PINCH0 = 3.6 deg are provisional.** They are the 90th percentiles of the ≤ 3 deg group in my replay,
which used a symmetric-average -6 dB width (Spearman 0.99 with W1 worst RMS, but not W1's width series). Before freezing the id, recompute both as
the 90th percentiles of `w1_worst_rms_deg <= 3` horns in the 989-horn sample (ids in `data/directivity_returns.csv`, 24-point grids) using W1's widths,
and record the values in the id's definition. Weights 0.25 and 1.0 stay as given (untuned; the A/B below used them).

New terms to store (report-only unless named above): `fit_A1_dr`, `fit_c_worst`, `fit_c_sym`, `fit_abr`, `w1_{h,v}_step_deg_per_third_oct`,
`w1_{h,v}_pinch_deg`, and `fit_A1` from `home_w1_v1` for side-by-side reading. Step and pinch depend on grid density: store the grid id and rank
only within one grid, as for W1 today.

## Acceptance before any search uses it

1. Unit tests: c monotone and matching the reference values to 1e-3; ABR = 0 for a constant-width series; a synthetic single-point pinch of 6 deg
   gives pinch 6 and a pinch contribution to ABR of 2.4; `home_w1_v1` values byte-identical before and after.
2. Reproduction on the 989-horn sample: top 25 / 50 unchanged against `home_w1_v1` order and top 100 overlapping ≥ 95; within 3-5 deg, Spearman
   of `home_w1_dr_v1` with my `erdi_rough` ≥ 0.6 (mine: 0.67 vs 0.21 for RMS). Report any departure rather than tuning to meet it.
3. Full replay on all W1-valid stored responses (CPU, no GPU): per-grid rank changes, the 20 largest movers each way, and how many 3-5 deg horns
   enter each width band's top 10.
4. Owner review: design cards with H and V directivity maps for the 10 largest movers up and 10 down (owner judges by plots). Freeze only after that.

## Not requested

No new campaign. Using the id in a search is a separate decision after step 4. If adopted, a `home_w1_12k7` counterpart would be a further id.
