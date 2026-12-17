# Throat-loading score experiment, 2026-12-16 (night)

Status: **experiment, not adopted**. Existing scores and ids are unchanged. Owner direction 21:38; background in the [senior handoff](../../handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md).

## Formula

`m(f) = |(z - 1)/(z + 1)|^2`; `L` = log-frequency mean of `m` over 650-5600 Hz, weight `1 + 2 exp(-0.5 (log2(f/1025)/0.55)^2)` (smooth emphasis on about 700-1500 Hz).
New score = old score - resistance deficit (2/3) - resonance guard + **8 L**. Directivity, top-octave hold, 10-inch match, angle and size terms are untouched. No gate.

- Ids: `home_nest_load_12699_w10_v60_v1`, `home_nest_load_12699_w10_v50_v1`. Never rank against other ids.
- Code: [load_match.py](scripts/load_match.py) (formula, `_x18` frequency mapping, R and X report), [load21.py](scripts/load21.py) (score and runner), `tests/test_load_match_experiment.py`.
- Missing or uncovered impedance costs the maximum, L = 1. The old score did the opposite: the same horn scored 3.03 without impedance and 4.05 with it.

## Why 8 and not 1, 2 or 4

Replay of 1,705 stored horns; comparisons use the 1,509 with a known frequency scale (`_x18` mapped back).

- The old loading terms already act like about 3 per unit of L on weakly loaded horns (1.2-4.8 by group). Weights 1 and 2 push less than the old score; 4 is about equal.
- Inside one search the middle half of horns spans only 0.035-0.054 of L. At weight 8 that is about 0.3-0.4 points, the price of about 1 degree of H and V wobble. At 2 it is about a quarter of a degree.
- On already loaded horns the old terms go flat at R 0.5; L keeps paying.
- Weights 1-8, with or without emphasis, changed the winner in none of six single groups; doubling or quadrupling the old weight changed two. **Replay cannot choose the weight**: the old searches hardly visited loaded horns that also hold width. The weight is a judgement from the exchange rate above.
- Grid check: the 21 solved frequencies give the same L as the 28-30 point solves (error 0.0007, maximum 0.009, 1,170 horns). Not tested against a truly dense sweep, so a narrow resonance could still hide.

## Two 50-horn test searches

Start = best horn of the old search under the new score. The P3 test finished its 50 (98 tries). The wide test was stopped at 30 by the pinned-knob guard: `q` sat on its 1.4 limit.

| | score | other terms | L | R / X 830 Hz | R 1 kHz | H, wobble | H 12.7 kHz | V, wobble |
|---|---:|---:|---:|---|---:|---|---:|---|
| wide P1 body, start | 6.91 | 4.22 | .337 | .22 / .71 | .27 | 79, 3.8 | 70 | 52, 5.3 |
| wide P1 body, best of 30 (#9) | **6.58** | 4.54 | .256 | .36 / .81 | .40 | 72, 2.7 | 66 | 46, 5.9 |
| P3 body, start (#109) | **6.16** | 3.06 | .388 | .12 / .52 | .20 | 78, 3.3 | 78 | 64, 5.3 |
| P3 body, best new (#83) | 6.53 | 3.61 | .365 | .15 / .54 | .22 | 75, 5.2 | 75 | 62, 5.0 |

- Wide body: a real gain, R at 830 Hz up by 60 %. It costs 7 degrees of H and 6 of V coverage.
- P3 body: no better horn. The old search did not improve on #109 in its last 100 horns either.
- X rose with R on the wide body. L says the match still improved; a real driver has not been checked.
- A model fitted to 215 P3-type solves predicts L and 12.7 kHz width very well (held-out R2 1.00, 0.96) and the rest moderately (0.73). Its five picks gave 6.24-7.30: better loading (L .336-.364) and V 58-61, but a worse woofer match.

## What moves loading (linear fit, one standard deviation of each knob)

- Narrower V and corner angles: L -.02 to -.03 each, but V drops 4-5 degrees and 12.7 kHz H drops 0-2.
- A wall that opens faster at the driver (`open`): L -.015 to -.032. On P3 it costs no top-octave width.
- Added throat: L -.014 per 2.6 mm on P3, -.032 per 9 mm on the wide body, about -3 degrees at 12.7 kHz each.

## Wall rule corrected

- Clean re-solves of three folded horns: score 4.05/4.07, 4.37/4.35, 6.16/6.22. Loading identical. A fold behind the lip hardly matters.
- My clean-wall rule refused 36 of the 98 tries of the P3 test. New families [hf_family_c.py](scripts/hf_family_c.py) and [wide_family_c.py](scripts/wide_family_c.py) keep a 3 mm wall that still folds and log it. The wide `q` limit is 1.0 (was 1.4, pressed on).

## Limits

- Plane-wave reference proxy. Not driver efficiency, excursion or sensitivity. No compression driver was modelled.
- Loading is still weak on every horn here: R at 830 Hz is .12-.38.
- One seed per search, no matched control search at weight 0.

## Running next

`load21c_p3_60` (250), `load21c_wide_50` (250, from #9), `load21c_x08_d60` and `load21c_x08_e1` (200 each), all with the new score, replacing the four unstarted old-score searches.
