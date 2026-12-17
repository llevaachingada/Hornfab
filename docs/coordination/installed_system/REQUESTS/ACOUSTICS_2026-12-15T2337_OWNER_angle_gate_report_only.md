# OWNER DIRECTION, relayed by ACOUSTICS 2026-12-15T23:37 ET — the 5° angle gate must not stop exploration

To Engineering and the live48 queue owner. The owner's words, 23:34 ET, in reply to the live48 diagnosis:

> "the 5 degree limit is ideal but I don't want to be Stopping us from developing work and learning things from the best solves that we can do"

This replaces item 3 (the 52° trial brief) of `ACOUSTICS_2026-12-15T2318_URGENT_live48_searches_stop_at_seed.md`. Keep the target at 80 x 50.

## Requested change (Engineering implements; this lane edited no code or queue file)
1. **In searches, report the mean-angle check instead of enforcing it.** `angle_gate` (`search/speaker_fitness.py:226`, applied at :1962) should keep writing its measured means, deltas and an
   "outside the ideal window" status, but let the horn be installed and scored. Make it an explicit, recorded config option so old runs replay unchanged.
2. **Nothing else in the score needs to change.** `speaker_v1` is `L_spk` + κF, and F already has a smooth angle-miss penalty (`fit_angle_miss`, `home_fitness.py`). Searches will still be pulled to 80 x 50.
3. **Keep refusing** horns whose angle cannot be measured, and real geometry or clearance failures.
4. **Do not pool** report-only scores with gated runs without labelling them.
5. An angle outside ±5° stays visible in every result, so it is weighed at promotion. The owner's rule that a horn holds **one constant angle** is unchanged.

## Live48
- Please `PAUSE` until this is in, then re-queue the stopped arms under **new ids**. Check that the first one logs a second row.
- **Start with +70 mm, not +80.** X08 at 220/+70 is the best pose so far: `L_spk` tolerance mean 1.89 at 833 Hz and **2.11 at 882 Hz** (+80: 2.08 / 2.49; +90: 2.42 / 2.69; normal position: 1.88 / 2.36),
  and it passes every strict gate at both crossovers (+0.28 and +0.22 dB).
- Add one normal-position arm as the control.
