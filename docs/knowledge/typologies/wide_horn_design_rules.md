# Wide 80 x 50-60 horns: design rules from our solved horns

- **Status: PROVISIONAL, 2026-12-16.** Associations in 755 solved wide horns at 1-inch scale, plus Keele's published rules. Not controlled tests. Correct it when the matched pairs return and log results in [GEOMETRY_LOG.md](../GEOMETRY_LOG.md).
- For throats read [throat_constriction.md](throat_constriction.md) as well.
- Data and code: `docs/evidence/reference_speaker_2026-12-14/scripts/archive_learn.py`, `data/shape_study/land_X.csv`, `land_Y.csv`.

## Correction, 2026-12-16 12:10 (solved)

**"Keep top and bottom walls straight" was wrong.** The first 15 horns built to it (T01-T15, one solve each) all narrow badly in the midrange: vertical falls to 26-44 degrees at 4-6 kHz and widens again to 55-80 near 10 kHz; horizontal dips to about 60 at 4-6 kHz. The learned model had predicted a steady 51 x 76.
Straight walls with a thin lip are the classic midrange-narrowing shape. The proven horn `088231143735` keeps opening all the way: top wall 14, 19, 25, 30, 34 degrees and side wall 31, 38, 46, 53, 62 at 20, 40, 60, 80, 100 mm.
**Use walls that keep opening from throat to lip, in both planes.** Do not trust the learned model for shapes unlike the archive.

## Start from X08 for a speaker, 2026-12-17 [measured]

Plain X08 (`570524569ede`, an `osse_rollback` horn; same shape as `1b379d0d28e8`) holds H 75-79 and V 52-54 degrees from 3.8 to 12.7 kHz, wobble 2.2 and 4.3. None of the P1 or P3 bodies below does that. It is 475 mm wide and weakly loaded at 830 Hz (R .12).

**Wrapping it round the woofer is a trade:** one solve each, 10-inch at 220 mm.

| Wrap | Loss 833 / 882 / 980 Hz | H wobble | V wobble |
|---|---|---:|---:|
| 30 % | 1.63 / 1.75 / 2.13 | 3.4 | 5.6 |
| 60 % | 1.51 / 1.67 / 2.28 | 5.3 | 7.5 |
| 100 % | 1.45 / 1.63 / 1.90 | 8.4 | 10.1 |
| 60 %, 15 % top and bottom pinch | 1.44 / 1.63 / 2.01 | 3.0 | 6.3 |
| 60 %, shorter body (439 mm wide, 172 deep) | 1.39 / 1.54 / 1.76 | 5.2 | 8.7 |

More wrap improves the crossover and spoils the beam. The pinch recovers most of the beam. The shorter body has the best crossover so far. The two are not yet combined on purpose. The 12-inch speakers have no good setting near 980 Hz (loss 3.4-5).

## Words

- **Outer mouth:** the overall size, lip included.
- **Working mouth:** where the wall first reaches 60 degrees from the axis. This is what controls the beam. Always report both; a fat lip can hide a small mouth.
- **Lead:** how much further forward the top and bottom lips reach than the side lips.

## Rules

| Problem | What to do | Evidence |
|---|---|---|
| Uneven vertical angle | Make top and bottom walls longer than the sides | Lead 0 to 64 mm goes with 2.3 degrees less wobble, the strongest factor found |
| Vertical too wide at 2 kHz | More **working** height. Thin top and bottom lip | Working height 155 to 216 mm: 21 degrees tighter. Outer height alone: no effect |
| Vertical narrowing above 10 kHz | Avoid a sudden late flare; open steadily instead. **Not** straight walls, see the correction | More late flare (11 to 18 degrees) goes with 5 degrees worse in the archive |
| Midrange narrowing, 1.5-2.5 kHz | Do not widen the working mouth. Add flare **outside** it, on the sides only | Working width 167 to 242 mm: dip 4 degrees deeper. Outer width 250 to 353 mm: 3.6 degrees better |
| Uneven horizontal angle | Side walls reach full angle by about 30 mm half-width | Wall angle there 34 to 40 degrees: 2.8 degrees less wobble |
| Weak loading, 1-1.5 kHz | Keep the passage small over the first 30-60 mm | Smaller area at 30 mm: Re z up about 0.2 of a typical 0.68 |

The learned model predicts horn families it has not seen well for vertical width at 2 kHz, loading and width at 1.2 kHz (R2 0.7-0.9), and weakly for the rest (R2 0.15-0.45). It contains no horns with a throat pinch.

## Keele, US4308932 (read 2026-12-16)

- Wall angle = 0.9 x beam angle. Mouth = 25,000 / (wall angle x lowest frequency), metres, for each plane separately. The narrower plane needs the **larger** mouth.
- Straight walls would end at mouth / 1.5; the rest is extra flare, which reduces midrange narrowing.
- His 80 x 36 degree example: the narrow-plane walls are 815 mm long, the wide-plane walls 299 mm, starting from an 18 mm gap. **The extra length is at the throat end.** A smooth side-wall pinch does the same job.
- Keele's numbers are a scoped starting estimate (KH-001), not a limit.

Low vertical control limit by his rule (25,400 / angle x height, outer height as best case): 180 mm tall gives 2.8 kHz at 50 degrees and 2.4 kHz at 60; 210 mm gives 2.4 and 2.0 kHz. Low horns lose vertical control earlier; that is the price of closer woofer spacing.

## Known good wide horns (exact shape scaled to a 1-inch exit)

| Design | Outer mm | Working mm | Angles (wobble) | Note |
|---|---|---|---|---|
| `088231143735` (v2p) | 322 x 211 | 195 x 177 | 76 (1.7) x 51 (2.3) | best; lead 31 mm, corners reach 43 mm past the top |
| `dbacccabc687` (v2p) | 254 x 162 | 171 x 120 | 72 (5.8) x 57 (5.3) | smallest useful one |
| `2376a1d5e4c5` (v2) | 275 x 183 | 173 x 142 | 83 (4.1) x 65 (6.3) | 111 mm deep |

Their stored data stops at about 11 kHz real; 16 kHz solves are queued as P1-P5.

## Trap

A pinch uses about 35 mm of side wall before the wall can open, which pushes the sides forward. On a wide, low mouth, let the sides open quickly and keep opening, or the sides will overtake the top and bottom.
