# Everything in the DSP free: what the speakers can really do

**2026-12-29. Answer: every speaker we have solved works best with a crossover between 400 and 600 Hz, not at 833 Hz. With that, no deep null is left up and down, spacing hardly matters, and the steady, larger horns win.**
Owner, 17:42 ET: crossover, slopes and EQ are easily changed; horn geometry and woofer physics are the hard facts; optimize all of it together for the best complete speaker.

![Whole-speaker maps](../../handoffs/two_way_six_2026-12-29/figures/system_maps.png)

## What went wrong before

The crossover search of December tries preset frequencies near 850, 900 and 1000 Hz. This handoff kept them and judged horns, spacing and cabinets by the result. That created three problems that do not exist at 450 Hz:
a null below the axis, a need for 185 mm spacing, and a horn that has to open like a 12-inch at 800 to 1500 Hz.

![Score against crossover frequency](../../handoffs/two_way_six_2026-12-29/figures/system_sweep.png)

## The finalists

Both over the 12-inch at 280 mm, solved again on a dense grid (51 frequencies from 40 Hz, the usual 28 have only four below 600 Hz). DSP searched on the dense solve. Lower score is better.

| Speaker | Crossover, slopes | Score | Deepest interference inside 60 degrees | Hole | Beam at 12.7 kHz | Driver travel, 100 dB at 1 m |
|---|---|---:|---|---:|---|---:|
| **Long throat, 12-inch** | 455 Hz, 48 / 48 dB per octave | **2.32** | -8 dB, 60 degrees below | 0.6 % | 74 x 54 deg | 0.15 mm |
| same | 490 Hz, 48 / 48 | 2.45 | | 1.0 % | | 0.11 mm |
| **B1, 12-inch** | 440 Hz, 24 / 36 | **2.42** | -9 dB, 60 degrees below | 0.7 % | 70 x 52 deg | 0.09 mm |
| same | 510 Hz, 48 / 48 | 2.51 | -10 dB, 60 degrees below | 1.4 % | | 0.04 mm |
| Tuned W2, 12-inch, for comparison | 610 Hz, 48 / 48 | 2.88 | | 0.8 % | 75 x 54 deg | 0.15 mm |
| Tuned W2 as shown in the afternoon | 833 Hz | 3.29 at its best | **-23 dB, 35 degrees below** | 0.9 % at its best, 9.6 % as shown | | 0.03 mm |

- **B1** = `ff_w29`, `5e0c072158b8`, 472 x 317 x 242 mm outside. It was left out in the morning for being "4 to 6 dB too narrow" near 833 Hz.
- **Long throat** = `spk_lt_load`, 487 x 301 x 247 mm outside. Its lower lip is shaped for a 10-inch; it has not been fitted to the 12-inch.
- **Match with the woofer, half an octave round the crossover:** B1 at 450 Hz 1.2 dB side to side and 2.6 dB up and down. W2 at 600 Hz 0.8 and 3.4 dB. The owner's wish is met because both are wide down there.
- **Position is no longer critical:** B1 scores 2.13 to 2.20 at 250, 280, 310 and 340 mm, and 40 mm further forward.
- **About ten speakers are within 0.15 of each other at the top on the usual 28 frequencies.** Do not read more into that order. [All of them, with the effect of halving and doubling each weight](../../handoffs/two_way_six_2026-12-29/data/system_best.md).

## The hard fact that decides now: the compression driver

| Driver, 1.4-inch exit | Maker's lowest crossover | Best score with it |
|---|---|---|
| Coaxial: B&C DCX464 (110 W midrange, 152 mm across, 78 mm deep), BMS 4594 (132 mm across) | **300 Hz** | 2.3 to 2.5 at 450 to 500 Hz |
| FaitalPRO HF1440 | 700 Hz | about 3.0 at 700 Hz (tuned W3 at 220 mm, usual 28 frequencies) |
| 1-inch drivers, the only ones that fit W1 and W2 | 1000 Hz and up | 4 and worse |

- A coaxial driver has its own second crossover (3.6 to 6.3 kHz) and needs one more amplifier channel or a passive network. **Our solves treat the exit as one ideal piston; they say nothing about that inner crossover.**
- Diaphragm travel assumes a 45 cm2 diaphragm. At 440 to 455 Hz B1 has about 4 dB more in reserve than the long throat because it loads better, at 490 to 510 Hz about 9 dB.
- The makers' ratings are at full PA power. At home the HF1440 might go lower. Nobody here has measured that.

## How it was done

- [system_best.py](../../handoffs/two_way_six_2026-12-29/scripts/system_best.py): both corner frequencies (300 to 2200 Hz), both slopes (12 to 48 dB per octave), delay, gain and polarity are found together, no target frequency. Each channel is made flat first, then one shared EQ.
- **Score** = December's loss (on axis and in the room) + dB lost to interference up and down + roughness of the off-axis curves + constancy of the horn's beam + limits for driver travel and the listening window. Weights are choices. Report measure, never to be ranked against J, F, L or the match score.
- **Checks:** three random starts per speaker, largest difference 0.14. First version measured interference only above 480 Hz, where a 440 Hz crossover could have hidden; the band now starts at 300 Hz and the order stayed. DSP found on 28 frequencies loses about 0.4 when put unchanged on the dense solve, so **search on the dense solve before building.**
- B1 in the fine sweep to 12.7 kHz: 70 to 78 degrees side to side, no closing. The long throat: 73 to 82 degrees.
- [place.py](../../handoffs/two_way_six_2026-12-29/scripts/place.py) puts any horn over either woofer at any place and solves it. `NAME:12:280:0:full` is the dense grid.

## What is left to gain

- On axis the best speakers are within 1 dB, in the room within 1 dB of a straight line, 300 Hz to 8 kHz. Little is left there.
- **The box makes the up-and-down pattern rougher than the horn is:** B1 0.66 dB alone, 1.00 in front of the box. That is the job of a cabinet with rounded or blended edges, not of the horn wall.
- The long throat's lip fitted to the 12-inch, and B1's last octave (70 degrees, target 75).

## Not checked

Real drivers, the coaxial's inner crossover, box air, bass and port. Finer mesh of the two finalists. Above 4 kHz the maps show the horn alone.

## Sources

- DCX464: https://www.parts-express.com/B-C-DCX464-8-1.4-Neodymium-Coaxial-Compression-Driver-8-Ohm-4-Bolt-294-6060 , https://bcspeakers.com/en/products/coaxial_hf/1.4/8/DCX464 . BMS 4594: https://www.toutlehautparleur.com/media/catalog/product/datasheet/bms/4594ND-8+8.pdf . Read from search results, check the data sheets before buying.
- HF1440 and the others: [driver catalogue](../component_library_2026-12-14/README.md) and [1.4-inch drivers for 700 to 900 Hz](../driver_crossover_2026-12-08/README.md).
