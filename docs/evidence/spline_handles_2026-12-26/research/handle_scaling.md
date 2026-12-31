# How far may a handle move, and how far apart should handles sit? (2026-12-29)

Owner's question: the movement limit should grow with a handle's distance from the centre of the driver exit, and the handles should sit closer together near the driver. Is there research for a formula? Labels: **M** measured in our stored solves, **P** published and read, **I** our inference.

**Answer** (built on 2026-12-29 as `record_handles_corner_v1`, ledger L29)

> **Correction, 2026-12-29:** the first version of this note took the older handles at their word. Their bump peaks at 0.64 to 0.66 of the value, so "±10 mm" moved the wall about 6.6 mm. All millimetres below are now real movement. Ratios and the power law did not change.

- **Limits: the owner is right.** In the older types every wall handle gets the same limit, ±6.6 mm in the last run. 1 mm does 2 to 4 times as much next to the driver as at the farthest handle, so equal limits are lopsided (M).
- **Spacing: already graded, about 1.5 times per step, not even.** The real gaps: the outer 105 to 115 mm of wall has no handle of its own, the last one only fades out over it, and none sits closer than 47 mm to the driver (M).
- **No paper found gives a millimetre rule for loudspeaker horns.** The principle is well supported, the two numbers below are ours.
- **Do not expect the limits alone to beat 0.71 to 0.76 on FAV-013.** Its last search ended with no handle near a limit (ledger L26). New places are the better bet. Not solved yet.

![Today](../figures/handles_today.png)
![Proposed](../figures/handles_proposed.png)

Turn it yourself: [handles_layout_3d.html](../figures/handles_layout_3d.html).

**Updated the same day:** the proposed diagonal now follows the corner of the horn instead of a fixed 45 degrees. How many lines and at which angles: [guide](../../../knowledge/typologies/handle_lines_guide.md), ledger L28.

## The rule

`R` = straight-line distance from the centre of the driver exit to the handle.

| | Formula | On the working horn, side wall |
|---|---|---|
| Place | `R_i = R_1 x q^(i-1)`, `R_1` = 37 mm, `q` about 1.5 (1.4 to 1.6) | 37, 58, 91, 136, 190 mm, mouth edge 279 |
| Limit | `± 0.10 x R` | 3.7, 5.8, 9.1, 13.6, 19.0, 28 mm |
| First nudge | one third of the limit | 1.2, 1.9, 3.0, 4.5, 6.3, 9.3 mm |

- At 66 mm from the driver the limit equals the old one. Closer handles get less, farther ones more.
- The nudge is 5 to 9 % of the local radius at every place (M), so roughly 10 % of the local area. That is the range where Story found linear predictions to hold.
- `handle_search.py` already measures every knob in twelfths of its own range. Nudges and trust region follow the limits without a code change.

## What our own solves say (M)

72 one-handle test solves, 6 runs, 4 horns. Change of the H and V patterns within 60 degrees, 1 to 12.7 kHz. Data `data/handle_effects.json`.

| Place today | Distance | dB per mm | 1-2 kHz | 8-12.7 kHz |
|---|---:|---:|---:|---:|
| 1 | 50 mm | 0.244 | 0.003 | 0.455 |
| 2 | 78 mm | 0.174 | 0.032 | 0.262 |
| 3 | 119 mm | 0.123 | 0.048 | 0.142 |
| 4 | 171 mm | 0.089 | 0.062 | 0.103 |

- **Effect falls as `R` to the power 0.82 ± 0.03.** Measured as beam width it is 0.64 ± 0.04. A straight proportion is therefore slightly generous at the mouth, never the wrong way round.
- **Strongest against weakest handle at its limit:** 3.7 to 4.9 times apart with equal millimetres, 1.8 to 2.5 times with limits proportional to `R`.
- Local radius, arc length or depth predict it about as well as `R`. `R` is the simplest.
- **Where the two best horns (L24, L26, dense solves) still err in H:** 53 to 55 % of the squared error sits at 10-12.7 kHz, where the first two 45-degree handles act most (12 to 16 deg at the old limit, scaled up from the test nudge). Another 15 to 28 % sits at 0.9-1.6 kHz, where only places 3 and 4 and the mouth edge act (1 to 3 deg at their limits, places 1 and 2 only 0.1). That is why the proposal adds a place at both ends.

![Effect against distance](../figures/handle_effect_vs_distance.png)

## Sources

| Source | What it says | Counts for | Limit |
|---|---|---|---|
| [Story 2006](https://sites.arizona.edu/sapl/files/2023/10/StoryTuning2006_0.pdf), JASA 119(2), eq. 5, 9, p. 716-717 | In a duct, resonance shift follows the area change **relative to the local area**. Linear prediction holds to about 10 % area change. Parts under 1 cm² are changed on a logarithmic scale, so they cannot close up | limits | Vocal tract, resonances, not beam angle |
| [Kasolis 2012](https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf), p. 1 | Some places on a design boundary are far more sensitive than others, and equal treatment starts ragged shapes | limits | Says it, gives no rule |
| Moré 1978, as described in [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html) `x_scale` and [Jang 2025](https://arxiv.org/pdf/2509.16320), app. B | Scale each variable by the inverse of its measured effect, so equal steps have similar effect | limits | General optimization. The 1978 paper itself was not opened |
| [Jang 2025](https://arxiv.org/pdf/2509.16320), sec. 4.2, app. B | Fusion-reactor boundary shapes, all variables tuned at once: equal scaling did clearly worse than scaling by measured effect, and a fixed rule known in advance beat both | limits by a simple rule | Preprint, not acoustics |
| [Dyson 1962](https://nvlpubs.nist.gov/nistpubs/jres/66d/jresv66dn1p1_a1b.pdf), p. 4-5 | Wide-band antennas: element size and spacing share one ratio, spacing grows linearly with distance from the apex, the active zone moves toward the apex as frequency rises | spacing and limits | Radio antennas, an analogy |
| [Anderson 2015](https://ntrs.nasa.gov/citations/20190001784), p. 3-4 | Even placement is likely suboptimal. Add controls where measured sensitivity is highest, keep neighbours regular | spacing | Airfoils, with gradients |
| Morgans 2005 thesis, sec. 7.5.2 (local copy) | Constant-beamwidth horn with two controls, starting 1/8 and 2/3 of the way from throat to mouth | spacing | Both controls had the same travel. No reason given |
| [Zeng 2009](https://ntrs.nasa.gov/api/citations/20090026965/downloads/20090026965.pdf), p. 6-7 | Radio horn tuned with 20 **evenly** spaced points. Authors say fewer would do if the places could move | against, partly | Even spacing also worked, at 20 points |
| Braden 2006 thesis, sec. 4.3.2, p. 57-59 | Brass bores: give each variable its own range and step in shares of it | how we already search | No distance rule |

- **How close is too close?** Handles alternating in and out closer than a quarter wavelength cannot send sound anywhere new. That is 7 mm at 12.7 kHz (textbook grating argument, I). The proposal starts at 18 to 23 mm.
- **Ideal scaling holds only partly.** In a perfect cone the frequency a place acts on would fall as 1/`R`. Ours falls more slowly, 7.8 to 4.5 kHz from 50 to 171 mm, because high frequencies still touch the outer wall (M).

## Checks and warnings

- **It builds.** On the working horn, 5 mm wall, shell mode `grid`: 40 of 40 random shapes at ±10 %, 35 of 40 at ±15 % (with the diagonal on the corner; 36 of 40 with it at 45). All handles at zero return the host exactly. About half of the random shapes break an owner shape rule, as with today's handles (19 of 40), so the bulge and lead costs stay on.
- **±10 % is about what the best horn used.** The best FAV-013 moved the 45-degree wall 5.0 mm out at 51 mm and 6.5 mm at 81 mm, 10 % and 8 %. Its follow-up run moved at most 1.5 %. From a raw horn use ±15 %, or freeze and restart halfway.
- **The mouth edge would also move in and out.** That is new and changes the horn's width and height. The size cost has to stay on.
- **Use it:** `scripts/corner_config.py OLD_CONFIG NEW_NAME [--share 0.10]` puts the new handles on any host of this folder.
- **Cost:** 21 handles, so 22 solves before the first step. About 40 to 50 in total if it goes like the earlier runs (I). The cap is 60.
- Everything here is simulation with a flat source.

## Repeat it

```powershell
.venv\Scripts\python.exe docs\evidence\spline_handles_2026-12-26\scripts\handle_layout.py --fold-test
```

Add `--effects` to read the stored test solves again (needs `runs/`, which is not in git).
