# Proposal: a low, wide 1.4-inch horn that sits close to a 12-inch

**Status: set aside, 2026-12-29 evening. Only useful if the crossover has to stay at 700 Hz or higher.** With a crossover near 450 Hz the horn does not need to sit close ([why](../../evidence/free_dsp_2026-12-29/README.md)). Nothing solved, nothing built. Parent integrator: the lead session of the [two-way handoff](../two_way_six_2026-12-29/README.md).
Why: [the up-and-down null](../../evidence/vertical_null_2026-12-29/README.md) goes away with distance, not with wall tuning. A low mouth lets the horn sit closer.

![Slices and wall lines](../two_way_six_2026-12-29/figures/low_wide_shapes.png)

## The horn

| | Proposal | Why |
|---|---|---|
| Width | 350 mm (340 to 380) | Owner's range |
| Height | 190 to 200 mm | Every 10 mm less height is about 5 mm less spacing |
| Depth | 130 to 150 mm | 15 to 20 mm more throat than the start, for loading |
| Driver | 1.4-inch exit (36 mm), HF1440 | The only single-diaphragm 1.4-inch driver in our library rated from 700 Hz. The others start at 800 to 1000 Hz |
| Place | 185 to 190 mm above the 12-inch, 135 to 140 mm ahead of the box | Closest legal place on today's box with 11.5 mm clearance (calculated). W3 stops at 220 mm |
| Crossover | 750 Hz | 700 Hz is the very bottom of the driver's rating |
| Angles | 80 degrees wide, **55 to 60 high** | A 190 mm mouth will probably not hold 50 (see "What could go wrong") |

## It does not start from zero

The archive already has five clean low horns of this size, all with a 36 mm exit, all from the run `20261030T064105Z-screen-1206a5`. **Solved to 8 kHz only, never with a woofer.**

| Start | Size W x H x D, mm | Closest to the 12-inch | Misses the 12-inch side to side, 560 to 1200 Hz | Resistance at 750 Hz | Side to side / up and down at 8 kHz |
|---|---|---:|---:|---:|---|
| **`5eaf55c8e385`** | 350 x 195 x 131 | 185 mm | 0.9 dB | **0.41** | 53 / 51 deg, closing |
| `1f61e74ce934` | 339 x 185 x 125 | 185 mm | **0.8 dB** | **0.41** | 53 / 52 deg, closing |
| **`500f4e165eb9`** | 348 x 193 x 132 | 195 mm | 1.3 dB | 0.29 | **82 / 51 deg** |
| `64f3f4152233` | 342 x 196 x 121 | 185 mm | 1.2 dB | 0.24 | **83 / 55 deg** |
| `2c29a3f9653a` | 384 x 208 x 123 | 185 mm | 1.4 dB | 0.24 | 74 / 54 deg, steadiest overall |
| for comparison: tuned W3 | 327 x 252 x 203 | 220 mm | 1.1 dB | 0.37 | 78 / 51 deg |
| for comparison: tuned W2 | 261 x 223 x 202 | 210 mm | 0.3 dB | 0.31 | 77 / 54 deg |

**Start from two of them:** `5eaf` loads and matches best but its beam closes at the top; `500f` holds the beam but loads less. One wall step moved W3 from 52 to 67 degrees at 12.7 kHz, so `5eaf` may be repairable. That is a hope, not a result.

**What has to change on either one:**
1. A rolled lip of 15 to 20 mm. They end in a sharp flat edge today.
2. Top and bottom reach further forward than the sides, corners back (owner's shape rules). Today all edges end at the same depth.
3. The lower lip follows the 12-inch's circle.
4. Throat 15 to 20 mm longer, checked with a fine sweep (new throat rule).

## What it should bring

Estimated from stored fields, ideal 48 dB per octave filters: interference inside 40 degrees **-1.3 to -1.8 dB** at 750 Hz, against -2.8 dB for W3 at 220 mm with the same method.
**Use this for the order only.** The method is too kind: W3 at 220 mm solves at -6.3, not -2.8. A fair expectation is a few dB better than W3 at 220 mm. Numbers and check: `../two_way_six_2026-12-29/data/low_wide.json`, script `low_wide.py`.

## What could go wrong

- **The driver does not fit behind it on today's box.** The horn's axis is only 15 mm above the box top, and an HF1440 is 124 mm across and 75 mm deep. It needs a step in the top front of the cabinet: about 135 mm wide, 52 mm down, 95 mm back, 0.7 litre. **W3 at 220 mm has the same problem, smaller:** axis 50 mm above the top, 15 to 20 mm of step. Our solves do not contain the driver body.
- **It will shade the 12-inch.** W3 at 220 mm made the woofer spread wider and cost 1.1 dB of match side to side. The low horn hangs over the cone just as far. The match numbers above are against a 12-inch that is not shaded, so they will get worse.
- **Up and down stays wider than 50 degrees.** The stored low horns run 55 to 61 on average.
- **Side to side it cannot match the 12-inch as well as W1 and W2** (0.3 dB). Wider mouths narrow earlier.
- **Loading at 700 Hz is lower than W3's** (0.28 against 0.36). Another reason for 750 Hz.
- All of this is without real driver data.

## Plan, if the owner says go

| Step | What | Shapes | GPU |
|---|---|---:|---|
| 1 | `5eaf` and `500f` alone to 12.7 kHz with the fine sweep. Pick one | 2 | 3 minutes |
| 2 | Lip, front edge, lower lip, longer throat. Shape check first, each solved alone | 6 to 8 | 8 minutes |
| 3 | Best one as complete speaker at 185 to 190 mm, box with the step for the driver | 2 | 6 minutes |
| 4 | Show the owner the up-and-down maps. **Stop here for a decision** | | |
| 5 | Wall map, one step, half and full size, speaker again | 3 | 25 minutes |

**Worth continuing after step 3 only if:** interference inside 40 degrees is better than W3's solved -6 dB, the match with the 12-inch is no worse than W3's at 220 mm (2.5 dB side to side, 800 to 1500 Hz), and the beam is still at 70 degrees or more at 12.7 kHz.

## Sources

- Driver ratings: [component library](../../evidence/component_library_2026-12-14/README.md); HF1440, 0.7 kHz: https://www.prosoundweb.com/faitalpro-hf1440/
- Body sizes: HF1440 124 mm across, 75 mm deep: https://www.parts-express.com/FaitalPRO-HF1440-Neodymium-Compression-Horn-Driver-8-Ohm-4-Bolt-294-1077 . Others are larger: BMS 4594ND 132 mm, Eminence N314T 145 mm. Read from search results, not from the drawings. **Check the [data sheet](https://faitalpro.com/products/files/HF1440/8/HF1440_datasheet_8.pdf) before building the step.**
- Everything else: our own solves, named above.
