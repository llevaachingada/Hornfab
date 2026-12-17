# Queue review and change of course, 2026-12-17 00:30

Owner direction 23:47 and 23:50: the horn shapes in the queue are wrong, pause what is not trusted, put complete horn-plus-woofer solves first, keep the horns that wrap round the woofer, at most 60 solves per search.

## What the sections showed

![sections](figures/queue_sections_2026-12-17.png)

| Horn | Top reaches | Sides | Corners | Centreline of top and bottom | Decision |
|---|---:|---:|---:|---|---|
| P3 searches | 78 mm | 92 | 124 | bulges out 4 to 22 mm | dropped |
| Wide body | 104 | 104 | **253** | bulges out 3 to 46 mm (plus-shaped) | dropped |
| X08 wrapped round the woofer | 190 | 190 | 190 | nearly flat; bottom pinches up at the woofer | **kept** |

- Causes: the corner angle was free to fall to -24 degrees, which stretched the corners forward, and the `open` knob could push the side centreline out, the reverse of a throat pinch. The score contains no shape term, so nothing objected.
- The shape rules were already written down ([throat_constriction.md](../../knowledge/typologies/throat_constriction.md) rules 2 and 4). The searches were not checked against them. That was the failure.
- Ten unstarted jobs were removed and saved in `data/paused_jobs_2026-12-16_2350.yaml`. `load21c_p3_60` was stopped at 154 tries.

## What the patents say (text read, drawings not)

| | Wall pair squeezed at the throat | Longer wall pair |
|---|---|---|
| [US4308932A](https://patents.google.com/patent/US4308932A/en) Keele, JBL: 80 x 36 degrees | left and right, 18 mm gap | top and bottom, 815 mm against 299 |
| [US4187926A](https://patents.google.com/patent/US4187926A/en) Altec Manta-Ray | left and right, parallel | top and bottom, from the driver |
| [US7044265B2](https://patents.google.com/patent/US7044265B2/en) Krix (partly read) | left and right | top and bottom (inferred) |

- **Longer top and bottom: confirmed.**
- **Which walls pinch:** these three squeeze the left and right walls. None describes a centreline bulge on the top and bottom, and none claims a loading gain from the squeeze. [US7686129B2](https://patents.google.com/patent/US7686129B2/en) (Klipsch) has raised shapes, but in the corners.
- So both are tested as single changes on X08: `pin_tb` (top and bottom centreline in, owner's sketch) and `pin_s` (left and right in near the throat).

## The horn that was overlooked

Unwrapped X08 (`1b379d0d28e8`) alone: H 75-79 degrees and V 52-54 from 3.8 to 12.7 kHz, wobble 2.2 and 4.3. It never had the high-frequency narrowing that the P1 and P3 searches chased. Its complete-speaker search had stopped after 8 designs. Weak points: 475 mm wide, and resistance at 830 Hz only .12.

## First results, 00:45: the top and bottom pinch works

One solve each, 10-inch, 220 mm spacing, 60 % wrap. Lower is better.

| Change | J | Loss 833 / 882 / 980 Hz | H, wobble | V, wobble |
|---|---:|---|---|---|
| none (control) | 2.56 | 1.51 / 1.67 / 2.28 | 78, 5.3 | 53, 7.5 |
| **top and bottom centreline in, 15 %** (`pin_tb`) | **2.22** | 1.44 / 1.63 / 2.01 | 80, 3.0 | 55, 6.3 |
| left and right in near the throat, 20 % (`pin_s`) | 2.95 | 1.56 / 1.69 / 2.01 | 80, 9.4 | 53, 7.5 |
| top and bottom 20 mm further forward (`lead`) | 2.98 | 1.59 / 1.73 / 2.15 | 78, 7.2 | 50, 9.6 |

- The owner's pinch improves every number except mean V (55 against 53) and holds H at 77-79 degrees from 6 to 12.7 kHz.
- Loading barely moves: R at 830 Hz .13 against .12. Its benefit here is directivity and the woofer match.
- The lead moves the speaker's horn 15 mm further forward as well, so this is not a clean test of the front edge.

## Overnight result, 60 speakers (07:10)

| Speaker | J | Loss 833 / 882 / 980 Hz | Horn W x H x D | H, wobble | V, wobble |
|---|---:|---|---|---|---|
| **wrap051** | **2.03** | 1.44 / 1.62 / 2.07 | 466 x 293 x 186 | 79, 2.0 | 56, 5.0 |
| **wrap054**, narrower | 2.06 | 1.33 / 1.47 / 1.89 | 440 x 276 x 178 | 79, 2.1 | 56, 6.5 |
| wrap052, best crossover match of the top 20 | 2.27 | 1.32 / 1.43 / 1.82 | 445 x 274 x 175 | 79, 3.9 | 54, 8.0 |
| wrap027, best 12-inch | 2.84 | 1.74 / 1.99 / 3.78 | - | - | - |

All of the best use a partial wrap (about 0.57-0.73) and a top and bottom pinch of 12-16 %.

**Correction:** the 200 Hz-8 kHz solves did not run overnight. The step was added to the runner after it had started. They were started at 07:30 for eleven 10-inch and two 12-inch speakers (`sloop_<id>_full8k`, about 2 minutes each). A first attempt at 07:12 was rejected by the case check because the record named the 4 kHz box mesh; those cases are in `_rejected`.

To see them: GUI, Horn + woofer, Installed, search `wrap` or `full8k`. The page now shows horizontal and vertical maps, beam width and a 3D balloon with the crossover solved for that speaker.

## Running now

[wrap_speakers.py](scripts/wrap_speakers.py): up to 60 complete speakers, X08 wrapped round a 10- or 12-inch woofer. Box, woofer and horn in one model at 28 points, 300-4000 Hz; the same wrapped horn alone to 12.7 kHz; crossover, delay, gain, slope and polarity solved near 833, 882 and 980 Hz. 17 single-change designs first. The best are then solved as one model from 200 Hz to 8 kHz at 22 points ([full_band.py](scripts/full_band.py)).

Results: `runs/wrap_speakers_2026-12-17/STATUS.md`. J is not comparable with `speaker_loop` values, because it now uses the wrapped horn's own response. The loading-score searches are not continued.
