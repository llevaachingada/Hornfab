# Independent check of the owner's in-phase delay rule

2026-12-11, Lane B. Tool `tools/analysis/rev6_delay_rule.py` (reviewer only; no solver, no score
edit). JSON: `science/delay_rule_check.json`.

## Rule as implemented for the check

With the project's convention (delay applied to the horn channel, `dsp.delay = exp(-j 2 pi f tau)`):

1. group-delay difference over 600-1600 Hz:
   `tau_gd = d/domega [unwrap(angle(p_horn / p_woofer))]` (fit over all stored bins in the band);
2. in-phase delay at fc, one cycle: `tau_mod = angle(p_horn(fc)/p_woofer(fc)) / (2 pi fc)`;
3. choose the cycle: `k = round((tau_gd - tau_mod) * fc)`, `tau = tau_mod + k/fc`.

No polarity enters here: the owner keeps the pinned LR polarities in the filtered sum, and this rule
aligns the *unfiltered* pressures. The score applies `tau` as the horn delay and still chooses
fc/slope over the pinned set.

## 800 Hz anchors on the stored fields

| case | rule delay ms | one-cycle ms | GD difference ms | k | owner's expected |
|---|---:|---:|---:|---:|---|
| FAV-001__12in | **0.566** | 0.566 | 0.859 | 0 | near +0.55 |
| LEAD-420__12in | **0.552** | 0.552 | 0.985 | 0 | near +0.55 |
| 7b8c0a55d1f3__12in | **0.537** | 0.537 | 0.961 | 0 | near +0.55 |
| HOME-B__10in | **0.539** | 0.539 | 0.889 | 0 | near +0.55 |
| FAV-010__12in | **0.974** | -0.276 | 1.355 | 1 | near +0.97 |

All five land where the owner said they should. FAV-010 is the case that needs the cycle choice:
its one-cycle value is -0.276 ms, and the group-delay difference (1.355 ms) selects +0.974 ms
(one period later, 1.25 ms).

## Synthetic pair with a known delay

Two equal monopoles at 10 m, the horn source advanced by `c*tau`:

| true tau ms | rule delay ms | GD difference ms | k |
|---:|---:|---:|---:|
| 0.55 | 0.548 | 0.550 | 0 |
| 0.97 | 0.967 | 0.970 | 1 |
| 1.80 | 1.794 | 1.800 | 1 |

Recovered within 0.006 ms (the residual is phase interpolation between stored bins), and the
1.80 ms case proves the cycle selection follows the group delay rather than the nearest-to-zero
branch.

## Consequences for the review

- This is the independent reference the new `speaker_l_spk_v2_inphase` implementation must match
  within 0.01 ms on these five cases before I sign the re-score.
- The old three-point ±0.25 ms readout is superseded: its chosen delays sit about a quarter cycle
  from these values, and the EQ masks the on-axis dip that would otherwise expose it.
- The rule is a *diagnostic* in the score's free-delay readout only; no delay search may remain in
  `speaker_v1`.

## Limits

- The fit uses the stored bins in 600-1600 Hz (17 points at 1/12-octave), not a continuous
  measurement; a different band edge would move `tau_gd` by a fraction of a millisecond.
- The phase-centre/absolute delay is a property of the stored solve (unit acceleration, far field);
  no physical driver phase centre is claimed.
