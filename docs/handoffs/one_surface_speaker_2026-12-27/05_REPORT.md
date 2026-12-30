# Report: the one-surface speaker so far

**2026-12-27. Simulation only, nothing printed or measured. 0 GPU hours used.** What comes next: [06 Next session](06_NEXT_SESSION.md). Details, files and data: [evidence page](../../evidence/one_surface_2026-12-27/README.md).

> **Correction, 2026-12-29.** "Proportions are the big lever, not the details" was only half right. My six hand-made fronts hardly differed, but a wall map that lets every spot of the front move takes off about half of the error on the same box, with woofer and horn where they are. Layout B is now built and solved.
> My earlier numbers also let the filter do anything it liked. The new ones use a true crossover at 800 Hz. **Go to the [run sheet](../one_surface_gpu_2026-12-29/README.md) and the [new results](../../evidence/one_surface_tuning_2026-12-29/README.md).**

## In one minute

- **You were right about the morph.** Horn and woofer guide share one skin, but they are still two shapes with a step between them.
- **You were right about the vertical blend.** It is weak in all six shapes. Between 900 and 1500 Hz the up-and-down beam is about 2.5 dB off a steady one, and no filter can fix that.
- **Proportions are the big lever, not the details.** Woofer closer, or horn mouth taller. On paper that takes the error from 2.0 to about 1.1 dB. Rounding, blending and the guide moved it by 0.3 dB at most.
- **Your wider box is the right move, if the horn grows with it.** A wider flat front alone makes things worse.
- **The woofer guide works side to side.** It matches the woofer to the horn. It cannot fix up and down.
- **Boundary Lab can be the base.** Our speaker opens in it, solves in it, and gives the same answer as our engine within 0.0004 dB.
- **What we did in the wrong order:** we took a finished horn and hung a woofer under it. Next time the whole side view comes first.

## Why it is not one surface yet

![Side cut through the speaker with the sound wave at 800 and 1200 Hz](../../evidence/one_surface_2026-12-27/side_cut.png)

At 800 Hz the two waves merge nicely, bottom to top. At 1200 Hz the horn's wave curls round the nose, and the woofer's wave runs into it. That nose with the step behind it is where the morph should be.

The reason is in the builder. It makes the horn, makes the guide, then fills the strip between them. That strip is 9 mm wide and drops 57 mm. It has no shape handles and no goal of its own.

## Why up and down does not blend

![Beam maps for the woofer guide shape: horn alone, woofer alone, both](../../evidence/one_surface_2026-12-27/isobars_guide.png)

Bottom right is the one to look at: the finished speaker, up and down. The white holes at 40 to 60 degrees sit right at the crossover, and there is a side lobe below the axis from 900 Hz to 1.5 kHz, only 6 to 9 dB down. The other shapes look the same ([picture](../../evidence/one_surface_2026-12-27/isobars_shapes.png)).

I tested the suspects one by one. The number is how far the vertical beam is off one steady beam, in dB, with the best possible filter at every frequency.

| Suspect | Test | Result | Guilty? |
|---|---|---|---|
| The filter | Any level and phase, freely chosen at every frequency | About 2 dB still left | No |
| Edges, blend, guide | Six complete shapes | 1.9 to 2.2 dB, all much the same | No |
| Size of the flat front | Front made taller, then taller and wider | Worse: 2.3 becomes 2.7 and 2.6 | No |
| **Spacing** | Woofer at 250 mm instead of 300 | 800-1000 Hz: 2.1 becomes 1.1 | **Yes** |
| Cutting the horn's lip to get there | Same shape | 1.5-2 kHz: 1.2 becomes 2.4. Eats the whole gain | **Yes** |
| **Height of the mouth** | One solve with a horn 30 % larger, mouth 361 mm tall | 2.3 becomes 1.8 | **Yes** |

The rows use slightly different frequency lists, so compare inside a row only.

## The map: spacing against mouth height

![Table of spacing against mouth height, coloured by error](../../evidence/one_surface_2026-12-27/proportions.png)

This costs no solve. I move and scale the fields we already have. Two real solves back it: the taller mouth came out at 1.83 dB where the map said 1.82, and the 250 mm shape matched below 1 kHz, where its cut lip does not matter.

**How to read it:** every step up or to the left helps, until about 0.9 dB, where it flattens. We sit at the worst end of the useful range.

**A correction.** Earlier today I had a simpler sum that said layout hardly matters. It assumed the horn's mouth is filled evenly. It is not: the wave fades towards the lips, so the mouth acts smaller than it is. Do not reuse that sum.

## What that means for your ideas

| Your idea | What the numbers say |
|---|---|
| One surface, two zones, each tuned for its driver | Yes. And the zone between them needs its own handles and its own goal |
| Focus on 250 to 4000 Hz | Yes. The hard part is 900 to 1500 Hz, just above the crossover |
| Wider box, guide gets wider | Yes, with a wider and taller horn. The 30 % larger horn in a 650 mm box is also better side to side (0.9 to 0.6 dB) and loads the driver about 0.6 dB better |
| Woofer sinks deeper | Yes, for a reason I had missed: a woofer that sits back can slide **up behind the horn's floor**. At 57 mm deep it could sit 247 mm from the horn axis, not 300, with the lip whole [calculated, not built] |

![Side views of today and three layouts to compare](../../evidence/one_surface_2026-12-27/layouts.png)

**My pick to try first is B**, the larger horn with the woofer tucked under it. Our builder cannot make that shape, because its front may not fold back under the lip. That is one more reason to start over with one curve.

## What works and stays

| Result | Number |
|---|---|
| Woofer guide, side to side | Mismatch with the horn 1.0 becomes 0.1 dB. 50 to 75 mm deep, not more |
| Same recipe on other horns and cones | Right depth in 4 of 5 cases, 10 to 15 inch |
| The same guide in the finished speaker, filter tuned for the beam | Horizontal wobble ±6.7 becomes ±4.0 degrees |
| Rounded edges instead of sharp ones, 1.2 to 8 kHz | Horizontal wobble 4.5 becomes 2.5 degrees |
| Best filter for the beam so far | Vertical 53 degrees ±5.7, horizontal 80 ±4.0 (guide shape, crossover to 4 kHz). It runs the compression driver down to about 580 Hz, so its travel needs a check |

## Boundary Lab

![The one-surface speaker open in Boundary Lab's own window](../../evidence/one_surface_2026-12-27/boundary_lab_window.png)

| Test today | Result |
|---|---|
| Our speaker as a Boundary Lab project | Opens with no warnings: 422 x 500 x 950 mm, ten named zones, left-right half model |
| Same speaker, their engine against ours, both drivers, both planes | Within 0.0004 dB at 500, 800 and 1200 Hz |
| Real motors on both drivers, box closed behind the woofer | Works in the author's newest, unreleased version ([pull request 98](https://github.com/JWSound/boundary-lab/pull/98)). Driver motion within 0.006 dB of our own calculation |

The last row settles how to count loading. With motors in the model it shows up as real things: dB from the horn, ohms, millimetres of travel.

**Try it yourself:** in Boundary Lab 0.5.1 open [`speaker.blab.json`](../../evidence/one_surface_2026-12-27/boundary_lab/speaker.blab.json), keep the `.msh` file next to it, press Solve. The crossover is already in the channels.

## What we set up the wrong way round

| We did | Better |
|---|---|
| Started from a finished horn | Start from the side view of the whole speaker: mouth height, spacing, depth |
| Judged the match side to side | Judge up and down first. That is where it fails |
| Left the zone between as filler | Give it handles and a goal |
| Tuned the filter for the room score | Tune it for the beam. The vertical wobble fell from about ±7 to 13 down to ±5 to 6 degrees by that alone |
| Used Boundary Lab as a check at the end | Make its project file the master from day one |

## What you can trust, and what not

- **Solid:** the solver (matches the stored GPU solves and Boundary Lab), the order of the suspects, the map near the two checked points.
- **Paper only:** every other number in the map, layouts A and B, and the 247 mm.
- **Unknown:** what a real morph adds on top. We only know what a bad one costs, about 0.5 dB.
- **Not real yet:** stiff cones, guessed compression driver values, no box air, no port, no microphone.

**Counted honestly:** 47 coarse guide shapes, 6 complete speakers (4 to 8 kHz, 2 to 4 kHz), 4 test bodies and a handful of engine checks. All on a cloud CPU. Two of the eight planned shapes (0 and 4) were never solved.
