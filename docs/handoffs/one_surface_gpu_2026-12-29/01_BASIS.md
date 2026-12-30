# How horn, woofer guide and cabinet work as one speaker, and the best way to tune them

**2026-12-29. Basis for the [run sheet](README.md).** Labels: **S** solved here, **C** calculated, **R** read in the source, **search** seen only in search results, **I** inferred. All simulation.

## In one minute

- **The two drivers meet in the air, not in the wall.** What you hear up and down around the crossover is the sum of two waves. So horn, guide, cabinet and filter have to be judged as one sum.
- **The wall between horn and woofer has the most say in that sum,** more than any other spot on the front (S).
- **One solve can tell what every spot of the wall does** to horn, woofer and their sum. That is the wall map (adjoint, Jacobian). It holds on our body: twelve 10 mm steps landed within 0.035 dB of their prediction (S).
- **Layout first, wall second.** Tucking the woofer under the lip takes the vertical error from 2.4 to 1.4 dB before anything is tuned. The wall map then takes off another third (S).
- **The filter belongs inside the loop, with a true crossover.** Left free, the search cheats: it runs the horn alone and keeps the woofer as a helper.

## How the parts couple

| How | How strong, on our bodies | What follows |
|---|---|---|
| **Sum in the air:** spacing, level, phase | The largest effect from 700 Hz to 1.6 kHz. At 800 Hz, 300 mm are 0.70 of a wavelength, 250 mm are 0.58 (C) | Shape and filter must be solved together |
| **One driver's wall is the other's baffle** | Strongest on the strip between them ([map](../../evidence/one_surface_tuning_2026-12-29/README.md#where-the-blend-is-decided)) (S) | That strip needs its own freedom, and it is judged by the sum, not by horn or woofer alone |
| **The horn's lip in front of the cone** | On our tucked body the woofer's own response stays within 2 dB of the open one, 200 to 1200 Hz. No ringing pocket (S). Under a separate horn, 30 mm closer: it spreads 154 instead of 126 degrees at 800 Hz, and the vertical error still drops from 1.6 to 1.4 dB (S, [solves of the two-way work](https://github.com/llevaachingada/Hornfab/pull/97)) | Tucking helps, but the guide has to give the woofer its pattern back |
| **One driver's sound pressing on the other** | Weak. 16 to 28 dB below its own pressure, 700 to 1200 Hz (S) | Solve each driver alone and add. The filter never has to go into the solver |
| **Space:** lip against basket, mouth against box width | Hard limits | The builder checks them before any solve |

## Who decides what, by frequency

| Band | Decided by | Handle |
|---|---|---|
| 250 to 500 Hz | Box width, woofer | Box size, edges |
| 500 to 800 Hz | Woofer guide, spacing | Guide depth and width |
| **800 Hz to 1.6 kHz** | **Spacing, mouth height, the strip between, the filter** | Layout first, then the wall map |
| 1.6 to 4 kHz | Horn mouth and its edge | Horn wall, outer half |
| Above 4 kHz | Horn wall, still sensitive near the mouth | Keep its frequencies in the goal, on a finer mesh |

## Design rules used, and where they come from

| Rule | Source | Our number |
|---|---|---|
| Set spacing and mouth height first. One mouth holds its angle down to about 25,400,000 / (angle x size in mm) | Keele, as cited in [audioXpress](https://audioxpress.com/article/Understanding-Horn-Directivity-Control) and [US4308932](https://patents.google.com/patent/US4308932A/en) (R) | **Side to side the horn is big enough:** 415 mm hold 80 degrees from 765 Hz, 540 mm from 590 Hz (C). **Up and down it isn't:** 281 mm hold 53 degrees from 1.7 kHz, 365 mm from 1.3 kHz (C). Between 800 Hz and there the woofer has to help |
| Put the nulls outside the coverage angle: close spacing, lower crossover | Parham, [Pi Speakers](https://www.pispeakers.com/Pi_Speakers_Info.pdf) (R). KEF places the bass drivers as close as possible to the coax for the same reason, [Reference paper](https://assets.kef.com/pdf_doc/REF/REF-White-Paper-201219-LR.pdf) (R) | 250 mm in the 500 mm box, 275 mm with the larger horn, woofer tucked under the lip |
| **Let horn and woofer play together to narrow the beam below the horn's own limit** | **Meyer Sound, [US8406445](https://patents.google.com/patent/US8406445) (R).** One 15-inch under a horn, less than 15 inches apart, the horn's lower edge cut out for the woofer's rim. Measured: about 50 degrees vertical from 800 down to 500 Hz. Not improved from 900 Hz to 1.5 kHz with their filters | Same layout, one step further: the lip stays whole, and the wall is tuned where their filter gave up |
| **Steep filters, little overlap,** to keep the nulls narrow | JBL 4430, Smith, Keele, Eargle 1983, [paper](https://pispeakers.com/AES_v31_n6_p408.pdf) (R). The two-way work here found the same: 48 dB per octave | Confirmed for our bodies: at 800 Hz 48 dB per octave gives 0.97 dB where 24 gives 1.17 (S). Meyer's gentle overlap works below 800 Hz, where both drivers are still wide (I) |
| Woofer spacing against mouth height sets a smooth handover, D1 = 0.9 x D2 for two woofers, one above and one below | EAW, [US6118883](https://patents.google.com/patent/US6118883A/en) (R) | Ours has one woofer below, so the rule is only a hint. Spacing against mouth height: 1.07 in the first round, 0.89 tucked, 0.76 with the larger horn (C) |
| Make the whole front the waveguide and hide the woofers behind it | Genelec, [WO2021044078](https://patents.google.com/patent/WO2021044078A2/en) (claims R) | Layout C, kept as the fallback |
| Polar response should vary smoothly and symmetrically through the crossover | [Crossover review](https://iris.univpm.it/bitstream/11566/322173/3/Crossover_networks_a_review.pdf) (R) | That is the goal: one beam pattern from 800 Hz up |

**Meyer's patent was granted in 2013.** It covers a horn and a woofer whose crossover filters control the vertical beam. Have it checked before you sell anything built this way.

## Set-up options, compared

### 1. How to describe the surface

| Option | Good | Bad | Verdict |
|---|---|---|---|
| A few sizes (spacing, depth, mouth, edge) | Clear, buildable, few solves | Can't find the shape of the strip. My six hand-made fronts differed by 0.3 dB, the wall map found 1.0 on the same box (S) | **Use it for the layout** |
| Spline handles per wall | Smooth, known here | Needs one solve per handle, and no handle lives between two walls | Not for this |
| One side curve swept round | Easy to read | Side to side and corners come out by accident | Only as a sketch |
| **Smooth bumps on the finished skin** (vertex morphing), about 180 places, each free in three directions | Every spot can move, zones melt into each other by themselves, the bump radius is the one design handle: it sets how fine the shape may get ([TUM](https://link.springer.com/10.1007/s00158-022-03279-w), search) | Needs the wall map, and shape rules must cover the whole skin. Moving single mesh points without smoothing gives ragged shapes ([Umeå](https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf), R) | **Use it for the tuning.** 42 mm radius |
| Adding or removing material freely (topology) | Finds new ideas | Rough walls, hard to print clean, new solver code | No |

### 2. What to aim at

| Option | Verdict |
|---|---|
| Tune horn and guide apart, each for its own pattern | Misses the sum. This is what we did on 27 December |
| Match the horn to the woofer's spread (`two_way_match_r1`) | Right for a separate horn on a box. On one surface the better sum comes with a **worse** match: 0.8 to 1.9 dB side to side on the tucked body (S). Above 1 kHz the woofer is far down, so its own spread hardly counts. Report both, steer by the sum |
| Sum with one fixed filter | The wall learns to repair a bad filter |
| **Sum with the filter re-fitted inside every step** | **Pick.** Standard practice when some unknowns are easy to solve for: fit them exactly inside, search only the hard ones ([variable projection](https://www.doi.org/10.1088/0266-5611/19/2/201), abstract R) |
| The speaker score `L_spk` | Can't tell good speakers apart, and gave a vertical wobble of 7 to 13 degrees ([review](../one_surface_speaker_2026-12-27/04_SCORING_REVIEW.md)). Read it at the end |

**The goal in the scripts:** at every frequency from 800 Hz up, the level at 22 listening points (up, down, side, diagonal) should follow one fixed beam of 53 x 80 degrees. Up to 2 kHz that is horn and woofer together, from 2.5 to 8 kHz the horn alone, the upper part on a finer mesh. Error = average miss in dB. The filter crosses at 800 Hz, at most 48 dB per octave. One beam for every layout, so layouts can be compared. Throat loading may not fall below the start. Today's scoring stays in force; this is a research measure.

### 3. Which search

| Option | Solves for this job | Verdict |
|---|---|---|
| CMA or Bayesian search | Hundreds for 500 free bumps | No |
| One solve per handle | 500 per step | No |
| **Wall map with all sources in one solve, then a least-squares step** | **1 per step, 3 to 5 steps** | **Pick** |
| Average or worst frequency? | DTU found the worst-frequency goal gives the smoother result over several octaves ([Andersen 2022](https://link.springer.com/article/10.1007/s00158-022-03451-2), R) | Squares first, last step weighted to the worst frequencies |

### 4. Which engine

| Job | Engine | Why |
|---|---|---|
| **Wall maps** | **Boundary Lab, one project with horn, woofer and 23 listening points as sources** | It keeps the wall pressure of every source (`retain: bem_boundary_traces`) and builds the matrix once. Same slopes as our own solver, 0.003 % apart, eight times faster (S) |
| Fine meshes to 12.7 kHz | HornFab's fused GPU path | Handles far larger meshes on 8 GB |
| Box air, port, real motors | Boundary Lab | Only for finalists. The same map also works there, because Boundary Lab moves the drivers for us (I) |
| Looking at it | Boundary Lab's window | The project file opens as it is |

## Traps

| Trap | What it looks like | Guard |
|---|---|---|
| Free filter | Error 0.7, but the woofer sits 14 dB down at the crossover | `--fx` forces equal levels at the crossover, `--slope` caps the steepness at 48 dB per octave |
| Ripples and troughs | A low error on a wall nobody wants to print | `fair` and `calm` in the goal. Together about 0.1 dB |
| The horn's corners run forward | 16 to 34 mm ahead of the top edge | Your rule is built in, at no cost (S) |
| Too large a step | Predicted 0.85, solved 1.09 at 26 mm (S) | 10 mm a step, map again |
| Listening only up, down and sideways | The wobble moves to the diagonal | Six diagonal points are in the goal |
| Coarse mesh flatters the shape | The optimizer can use mesh errors ([DTU](https://link.springer.com/article/10.1007/s00158-022-03451-2), appendix, R) | Every finalist is solved again on a finer mesh |
| **The horn's top octaves drift** | Tuned with ears up to 3.2 kHz, the horn opened from 79 to 89 degrees side to side at 4.6 to 8 kHz (S) | The loop now also hears the horn alone from 4 to 8 kHz on a 7 mm mesh, and it came back to 82 (S). It is a trade: the more those octaves count, the more the crossover pays, about 0.1 dB for `--hf=2` (C). `fine` checks up to 12.7 kHz |
| Walls that get too thin | Nose between horn and guide | `apply_move.py` prints the thickness, 10 mm at least |
