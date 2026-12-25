# Horn resonances: what the solves show, what the scores count, what to decide

Date 2026-12-24. Owner question: "I think that we are maybe not scoring or displaying or considering resonances in the
horn solves as much as we should." Status: the display is built; the scoring part is a **proposal**, nothing is adopted.

## Answer

The hunch is right for scoring and display. The broad, most audible resonances were in the data all along.

| Question | Finding |
|---|---|
| Do the solves show resonances? | The broad ones, yes. On 32 horns with a fine sweep the normal 18 frequencies put the throat load at most 0.9 dB off. A narrow one between two points would be missed |
| Did the app show them? | Only as an unexplained line on the throat chart. Not on cards, lists or compare, and not sortable |
| Do the scores count them? | No. Home scores v7, v10 and v11: rank correlation between score and swing is +0.03, -0.05 and +0.04. Only v6 (loading horns) has a term, the spread of the resistance, and that also charges a load that merely rises |
| Did a check give false comfort? | Yes. "Ripple in throat loading: not seen" was printed for solves that could never show one. The check needs points 1/10 octave apart; 539 of 64,891 solves have that |
| Does fixing it cost constant beam width? | No conflict found. Rank correlation with the home fit is -0.01 over 25,636 horns; of the 200 best home fits, 198 swing under 1 dB |

The worst case found is a search winner of 2026-11-15 (`6fd58e6d9fd1`): its throat load falls from 3.39 to 0.49 between 700
Hz and 1.1 kHz, 8.4 dB. Its score of 3.97 says nothing about that. Number 12 of the same run swings 1.8 dB and scores 4.88.

## What "load swing" is

The largest fall of throat resistance after an earlier peak, in dB, from 700 Hz to 8 kHz (`metrics/throat_swing.py`).

- **Why resistance:** at a given cone speed the acoustic output follows it, so a fall in dB is a fall in output.
- **Why a fall:** a horn that keeps rising to its plateau reads 0. A peak followed by a dip is what reflections make.
- **Why from 700 Hz:** the lowest scoring floor of the home briefs. Every horn has a hump at its own cut-off; counted
  from 500 Hz, 27% of horns would read 3 dB or more, from 700 Hz 18%. A peak below 700 Hz is named, not counted.
- **Missing data:** no number, and the reason. Never zero.
- **What it is not:** proof of an echo, a location, a pass mark, or an audibility limit. A few flares peak on their own.

## What the archive says

Reproduce with `tools/analysis/throat_swing_report.py`; [full output](../evidence/throat_resonance_2026-12-24/README.md).
Copy used: the published data of 2026-12-24, 25,636 of 73,878 solves readable. The owner's PC should read more.

| Measured | Result |
|---|---|
| Swing across the archive | median 1.0 dB; 18% of horns at 3 dB or more; 5% at 6 dB or more |
| Search winners at 3 dB or more | v7: 18%, v10: 26%, v11: 6%. OSSE winners v7: 32%, free-form winners v7: 7% |
| What reaches the output with a driver | about two thirds: 2.6 dB of load becomes 1.7, 7.3 becomes 4.5. 32 **inferred** 1.4-inch drivers, not a measured one |
| The experimental loading cost L (2026-12-16) | follows the swing weakly (rank correlation +0.39 or -0.21, depending on the sample). It charges a resistance of 0.5 and of 2 the same, 0.111, so it cannot tell "even but low" from "peak and dip" |
| Beam width hidden between the normal points | the bigger blind spot: 17 of 32 finely swept horns had a miss over 5 degrees, up to 16. The widest one sat near 2 kHz on 11 of them and near 7 kHz on 5: between the 1763 and 2269 Hz points, and between 6218 and 8000 Hz |

**Replay of a soft term** on 133 finished home searches: pick by `score + w x max(0, swing - 1.5 dB)`. Nothing re-solved.

| w | Picks that change | The 22 winners at 3 dB or more | Their score | Beam wobble of the new picks |
|---:|---:|---|---:|---|
| 0.25 | 29 of 133 | 4.9 -> 3.5 dB | 0.5% worse | unchanged (median) |
| 0.5 | 39 of 133 | 4.9 -> 3.0 dB | 2.1% worse | unchanged (median) |
| 1.0 | 49 of 133 | 4.9 -> 2.9 dB | 11.1% worse | unchanged (median) |

On the 14 searches since 2026-12-14 it hardly matters: 13 winners already swing 2.5 dB or less. The other, `pair21_lean_open`,
goes from 4.4 to 3.3 dB for +0.02 of score, and its beam changes too: wobble 1.8 degrees better in H, 1.8 degrees worse in V.

## What the literature says

| Source | Read | What it supports |
|---|---|---|
| Toole 2015, JAES 63(7/8) | text | The audible sign of a resonance is the bump in the response: "it is the spectral bump that is the most reliable indicator of audibility". Broad ones matter most. High resolution, "e.g., 1/20-octave", is needed to find and correct them. A transducer resonance can be corrected with a matched filter if its frequency and Q are known |
| Noreland et al. 2010, UMINF 10.1 | text | "For a loudspeaker it is desirable to reduce resonances ... perceived as a coloring of the signal." They minimise reflection at 31 frequencies, 12 per octave. Filters can counteract resonances, but each system has to be tuned |
| Kolbrek 2008, audioXpress | text | "A horn with strong reflections will have large variations in throat impedance." Directivity control often comes "at the expense of driver loading" |
| Post and Hixson 1994, Univ. of Texas | text | Measured: an abrupt mouth gives larger ripples; a tractrix mouth gives "a more monotonic throat impedance" and a smoother response |
| Aarts 2026, arXiv 2610.20371 | sections | The load ripples "because the mouth reflects part of the wave", and "the ripple depends strongly on the mouth model" |
| Toole and Olive 1988, JAES 36(3) | abstract | Thresholds depend on frequency, Q, level and programme. No dB limit is taken from it here |

Limits and counter-evidence:

- With DSP, a broad on-axis bump of a horn is largely correctable. That argues for a soft preference, not a rejection.
- A resonance can help a driver at one frequency (2026-12-16 handoff, section 3). High resistance is not harmful in itself.
- Higher-order modes in the throat are a different mechanism. Load swing does not measure them, and what I found on their
  audibility was forum debate, so no claim is made.
- The model is a rigid, lossless horn with a uniform cap for a source. Real walls and drivers damp or shift peaks.

## Built now (display only)

- Horn, run and compare pages: the number, where it falls from and to, marked on the throat chart, with the widest gap
  between solved points. The score table says when no term measures it.
- Runs list: a sortable column. Run page: "evenest load" among the better-scoring half, if at least 1 dB better than the winner.
- Explorer: sort, "load swing at most" filter, table column, card fact.
- Design check: says what part of the band it could see, or "can't check" with the point spacing.

## Decisions for the owner

| | Proposal | Cost | Why |
|---|---|---|---|
| **1** | **Sweep finalists finely** before choosing: `solve: {freq_grid: {lo_hz: 500, hi_hz: 8000, points_per_octave: 24}}`, 97 points | about 2 minutes of GPU per horn at 4,000 to 5,000 unknowns (1.27 s per frequency, median of 1,410 logged solves) | Shows narrow resonances and the hidden beam-width events. The setting exists. The Verify button does not set it, and its 25 or so points, about 5 per octave, are hardly finer than a search |
| **2** | **Add a soft swing term under a new score name**: `0.5 x max(0, swing - 1.5 dB)`. No gate, no change to old scores | one A/B: two searches, same start, seed and budget, on a family whose winner swings 3 dB or more (`pair21_lean_open`: 4.4 dB). 150 solves each is about 2 hours in all | The replay above. A search that aims for it should do better than picking afterwards; that is untested |
| 3 | Append 2000 and 7053 Hz to the `grid.screen_extra_hz` list of new search briefs | 2 of 20 frequencies, about 10% more time | Partial: horns with a hidden miss over 5 degrees fall from 53% to 34% (47% with 7053 Hz alone, 41% with 2000 Hz alone). Creates a new frequency grid, so old and new runs do not mix |

Suggested order: 1, then 2. The 2026-12-16 handoff asks for dense tests before any penalty beyond the mean loading cost, and
decision 1 supplies them. Pass rule for 2, set before the run: the winner's swing falls by 1.5 dB or more, its held angles stay
in the window, and neither plane wobbles more than 0.5 degree worse. Otherwise the term is dropped.
[Earlier plan for time-domain checks on finalists](TIME_DOMAIN_RINGING.md) builds on the same sweep.

## Sources

- Toole 2015, The Measurement and Calibration of Sound Reproducing Systems: https://linkwitzlab.com/Toole-Room%20calibration.pdf
- Noreland, Udawalpola, Seoane, Wadbro, Berggren 2010: https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf
- Kolbrek 2008, Horn Theory, part 1: https://audioXpress.com/assets/upload/files/kolbrek2884.pdf
- Kolbrek 2008, Horn Theory, part 2: https://audioXpress.com/assets/upload/files/kolbrek2885.pdf
- Post and Hixson 1994, A Modeling and Measurement Study of Acoustic Horns: https://audioroundtable.com/misc/post_hixson_horns.pdf
- Aarts 2026, Continued fractions and passive ladder networks for acoustic impedances: https://arxiv.org/abs/2610.20371
- Toole and Olive 1988, The Modification of Timbre by Resonances: https://aes.org/publications/elibrary-page/?id=5163
