# Woofer waveguide: shaping the front round a 10 to 15 inch cone

- **Status: PROVISIONAL, 2026-12-27.** Our own simulations plus maker data. Nothing printed or measured. Belongs to the one-surface speaker, where horn, woofer area and box are one skin.
- Sources: [research, 38 sources, raw](../../research/typologies/WOOFER_WAVEGUIDE_RESEARCH_2026-12-27.md) · [our solves](../../evidence/one_surface_2026-12-27/README.md)
- Tools: `sizing.py` suggests sizes, `one_body.py` builds the body, both in `docs/evidence/one_surface_2026-12-27/scripts/`.

## What it is for

A 12-inch cone on a flat front spreads far wider than an 80 degree horn at 700-900 Hz. The guide sets the cone back and gives it side walls, so both beams narrow together across the crossover.
It does not make either one hold 80 degrees down there. For that, the front would have to be wider.

## Rules that hold in our solves (12-inch, 500 mm front, FAV-013 tuned horn above)

| Rule | Value | Backed by |
|---|---|---|
| **Set the cone back 50-75 mm** | Mismatch with the horn 0.15-0.19 dB, against 0.98 with a flat front | 20 solved shapes |
| **Do not go past about 90 mm** | At 100 mm the woofer is 62 degrees at 1300 Hz and the horn's own beam widens to 98 | Same |
| Mouth of the guide about as wide as the horn mouth | 330 to 414 mm gave 0.25 to 0.18 dB | Same. In a wider box not tested yet |
| Side walls do the work | Leaving out the bottom slope costs 0.02 dB and keeps the horn cleaner at 1300 Hz | Same |
| No tall top wall | It pushes the woofer away from the horn. 9 mm is enough | Geometry, and maker data on stacked speakers |
| Lip radius and corner shape | Small effect. Round is slightly better | Same |
| A wider flat front is no cure | 580 mm: 150 degrees at 825 Hz, worse than 500 mm | One solve |

## Starting sizes for any base horn

`sizing.py` does steps 1 to 4 for a horn, a woofer, a crossover and a box width. `fit_guide.py` does all five in about 3 minutes.

1. **Guide mouth = horn mouth**, or as wide as the front allows. Check: the mouth holds its angle down to about 25,400,000 / (angle x width in mm) Hz. 77 degrees and 414 mm give 800 Hz. Take that as the loose end: in our solves this horn is still 92 degrees wide at 800 Hz and settles near 1.5 kHz.
2. **Side walls = half the horn's horizontal angle**, from the axis. 38 degrees for a 77 degree horn.
3. **Depth follows** from mouth, cone opening and wall angle. 64 mm for the 12PR300 under FAV-013 tuned. Never more than about 0.18 of the crossover's wavelength (75 mm at 825 Hz) without a solve.
4. **Spacing** = horn half height + cone opening radius + about 19 mm. Closer than that cuts the horn's lower lip, and then the cone must sit about 20 mm behind the ridge that is left.
5. **Solve three depths**, 0.6, 1 and 1.45 times the suggestion, and take the best between 0.73 and 1.45 x crossover.

| Tried on | Suggested depth | Mismatch, flat front to guide |
|---|---:|---:|
| X08, 12-inch, 825 Hz | 75 mm | 1.29 to 0.13 dB |
| Twin-ray 380, 12-inch, 900 Hz | 41 | 0.92 to 0.27 |
| Handle horn beak8, 12-inch, 900 Hz | 42 | 0.63 to 0.20 |
| FAV-013 tuned, 10-inch, 900 Hz | 69 | 1.52 to 0.10 |
| Keele bi-radial, 10-inch, 1000 Hz | 59 | 1.85 to 0.62. Better at 85 mm: 0.23 |
| FAV-013 tuned, 15-inch, 700 Hz | 21 | 0.58 to 0.34. The horn is too narrow for a 15 |
| FAV-013 x 1.23, 15-inch, 650 Hz | 80 | 0.94 to 0.08 |
| FAV-013 x 0.80, 10-inch, 1000 Hz | 45 | 0.98 to 0.09 |

**How horn, guide and crossover pull on each other**

| You change | Then |
|---|---|
| Crossover down | Horn and guide mouth must grow by the same factor (`--fit` scales the horn), the depth grows with them |
| A bigger cone in the same mouth | Less room for side walls, a shallower guide, less effect. A cone as wide as the horn gets no guide |
| A horn that narrows quickly above the crossover | Go deeper than suggested, up to a quarter wavelength |
| A wider horn angle | Flatter side walls, so a shallower guide |

The patent and magazine rules behind steps 1 and 2 come from horns with small drivers. They ask for more depth than our solves want.

## Traps

- Deeper is not better. The horn plays across the recess, and a deep one disturbs it near 1.3 kHz.
- **Vertical is a different job, and the guide does not do it.** With the best possible filter the finished speaker is 1.9 dB off a steady vertical beam with a guide, 2.1 without. Spacing and mouth height decide that ([map](../../evidence/one_surface_2026-12-27/README.md#what-limits-the-vertical-beam)).
- At 57 mm deep the woofer's beam jumps from 78 to 114 degrees near 1.5 kHz, likely a resonance of the recess [inferred]. Keep the woofer well down by then.
- The recess moves the woofer back in time: 57 mm is 0.17 ms. Tune the delay again.
- The cone opening must clear the surround and its travel. Take it from the real driver drawing.
- A rigid guide is ordinary wall for the solver. It needs no new surface type. The [feasibility note of 2026-12-12](../../evidence/campaign_rev6_2026-12-12/speaker/S5_woofer_waveguide_feasibility.md) said otherwise.

## Not known yet

**Answered on 2026-12-27:** in the finished speaker, with a filter tuned for the beam, the guide takes the horizontal wobble from ±6.7 to ±4.0 degrees and leaves the vertical one as it was.

**Added on 2026-12-29: run the guide under the horn's lip.** With `fold=1` in `one_body.py` the woofer slides up behind the horn's whole lip, and the guide's top comes back to the lip from behind. Same horn, same 500 mm box, spacing 300 to 250 mm, 65 mm deep: the up-and-down error of the finished speaker drops from 2.4 to 1.4 dB, after tuning the whole front to about 1.0. No ringing from 200 to 1200 Hz. Keep 10 mm of material behind the nose and 8 mm between woofer basket and horn ([results](../../evidence/one_surface_tuning_2026-12-29/README.md)).

Still open: real cone breakup, a printed and measured guide. Of the 38 sources, I checked the two closest maker sheets myself (Community R.5-99Z with a guide, R.5COAX99T without): their charts agree with the research within its stated 10 %.
