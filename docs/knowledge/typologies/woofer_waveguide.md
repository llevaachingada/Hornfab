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

## Starting sizes

1. Guide mouth width = 25,400 / (horizontal angle x crossover in Hz) metres, but not wider than the front allows. 77 degrees at 825 Hz gives 400 mm.
2. Side wall angle = half the horizontal angle, from the axis. 38 degrees.
3. Depth follows from mouth, cone opening and wall angle. For the 12PR300 that is 57 mm.
4. Spacing = horn half height + cone opening radius + about 19 mm. Closer than that cuts the horn's lower lip, and then the cone must sit about 20 mm behind the ridge that is left.
5. Solve it. Look at 600-1300 Hz.

The patent and magazine rules behind steps 1 and 2 come from horns with small drivers. They ask for more depth than our solves want.

## Traps

- Deeper is not better. The horn plays across the recess, and a deep one disturbs it near 1.3 kHz.
- Vertical is a different job. The guide does not fix it, spacing does.
- The recess moves the woofer back in time: 57 mm is 0.17 ms. Tune the delay again.
- The cone opening must clear the surround and its travel. Take it from the real driver drawing.
- A rigid guide is ordinary wall for the solver. It needs no new surface type. The [feasibility note of 2026-12-12](../../evidence/campaign_rev6_2026-12-12/speaker/S5_woofer_waveguide_feasibility.md) said otherwise.

## Not known yet

Whether the better match gives a better complete speaker (being solved). How it behaves with other base horns, other woofers and real cone breakup.
