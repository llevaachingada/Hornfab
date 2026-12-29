# Findings so far (2026-12-29, work in progress)

Labels: **M** measured in our own test (simulation, round horns), **C** calculated, **P** published, **I** inferred, **?** not checked yet.

## Answer so far

1. **The literal version does not work.** A chosen beam continued back toward the driver has no surface that a rigid wall can sit on, except near the mouth at the top of the band. (M, C)
2. **Fitting the wave and the wall together does work** for one frequency, in about 5 seconds and without a solver, and an independent solver confirms it. With one wall for seven frequencies it gets part of the way. (M)
3. **The strongest form of the idea is to send the wanted beam back through the real horn.** The wave going out and the wave sent back, both read on the wall, tell how the sound changes for a move of every wall point. Checked against real wall moves: 0.01 % error for a smooth bump. (M)
4. **It removes the reason gradients were put off.** The HF18K plan (C4) said they need BEAT shape derivatives with singular terms. For rigid walls they do not: two surface pressures are enough. (M on round horns, ? in 3D)
5. So far the field-first start did **not** find a horn family that ordinary starts miss. It cut the number of solves in some runs. The start shape decides the family. (M)

## Why the literal version fails

A rigid wall must stop the air at every moment of the cycle, not only on average. In plain words, **two sets of lines must meet the wall at a right angle at the same time: the wavefronts, and the lines of equal loudness.**

- The energy flow lines give the first for free. They exist everywhere.
- The second fails wherever the beam gets quieter across the wall. A beam that is 6 dB down at its edge always does.
- Count of conditions: a wall is one free curve (or surface). A rigid wall asks for two conditions per frequency. So a picked field has almost never a wall, and every extra frequency adds two more. (C)
- The leak that is left on the best energy line is about (loudness slope across the wall) / (k r). It falls with frequency and with distance from the driver. (C, M)

80 degree beam, waves up to order 6, share of the air speed that would cross the wall (M, `scripts/e1.py`):

| Frequency | 25 mm from the source point | 50 mm | 100 mm | 150 mm | 250 mm |
|---|---:|---:|---:|---:|---:|
| 1.0 kHz | 49 % | 49 % | 22 % | 38 % | 33 % |
| 2.0 kHz | 49 % | 22 % | 37 % | 30 % | 20 % |
| 4.0 kHz | 22 % | 37 % | 24 % | 17 % | 11 % |
| 8.0 kHz | 37 % | 24 % | 13 % | 9 % | 5 % |
| 12.7 kHz | 29 % | 16 % | 8 % | 6 % | 3 % |

At 1 kHz the field continued back to 25 mm is also about 2,000 times stronger than a plain spherical wave: the "amplifies small errors" problem in numbers.

**Exact exceptions (P, Putland 1993):** only flat, cylindrical and spherical waves keep the same rigid walls at all frequencies. That means tubes, wedges and cones. Everything else is a compromise over frequency. So an 80 x 50 cone is already the perfect field-first answer in the middle of the horn. What is left to design is the two ends: the throat at high frequency and the mouth at low frequency. (I)

**Where simple pictures hold (C):** below k r of about 1 the air moves like slow flow and any flow line can be a wall (wind-tunnel contractions are designed that way). Above k r of about 10 rays hold. For the 36 mm throat (r = 18 mm) those limits are 3 kHz and 30 kHz, so the throat is in neither zone in the top two octaves. For a 300 mm mouth they are 0.36 and 3.6 kHz.

**Throat waves (C):** in a 36 mm round throat only a flat wave travels below 5.6 kHz. With left-right and up-down symmetry the next pattern starts at 9.3 kHz and the ring pattern at 11.6 kHz. So the throat has very few degrees of freedom. A bare 36 mm piston in a baffle is 64 degrees wide at 12.7 kHz.

## The method that works: send the wave back

For a rigid wall, moving a wall patch outward by d changes the sound at a listening angle by

`change = sum over the wall of d x (k^2 p q - slope(p) . slope(q))`

- `p` is the wall pressure when the driver plays. BEAT already returns it (`surface_traces=True`).
- `q` is the wall pressure when a small source at the listening position plays into the silent horn. By reciprocity it is the wanted beam travelling back to the driver.
- `slope` is the change of pressure along the wall. No solver derivative and no new mesh are needed.
- One factorization per frequency serves all listening angles.
- **For throat resistance `q` is `p` itself.** So a map "where to move the wall for more loading at 841 Hz" costs nothing beyond one ordinary solve. (C, M on round horns)

Accuracy (M, `scripts/t3.py`, `t6b.py`): smooth 0.2 mm bumps, 0.01 % at 1 and 4 kHz and 0.2 to 0.3 % at 12.7 kHz away from the driver edge; whole chain from wall knobs to beam in dB, 0.1 to 1 % per knob on most knobs.

This is known mathematics (P): shape gradients for sound-hard walls, used for horns by Bangtsson, Noreland and Berggren since 2003 and by Schmidt, Wadbro and Berggren 2016. New for us is that it fits our present tools.

**What it could change here (I, not tested):** `handle_search.py` spends one solve per handle to learn what each handle does (13 to 16 solves per horn, again when it stalls). The wave sent back gives the same table for all handles, or for hundreds of wall points, from one horn.

## Options

| # | Option | What it is | Evidence so far | Main risk | Needs |
|---|---|---|---|---|---|
| 0 | **Limit map** | For a given mouth and throat size, the best constant beam any wave could make, before any wall | C, not run | Tells what is impossible, gives no shape | CPU, no solver |
| A | **Wave and wall together** (joint fit) | Sum of simple waves plus one wall, least leak over all frequencies | Works at 1.5 and 4 kHz, partly at 8 and 12.7; one wall for seven frequencies gives +-7 to 11 degrees | Stops in the family of its start; 3D needs a new tool | Owner's word on hard rule 2 |
| B | **Send the wave back** (reciprocity) | Outgoing and returned wave on the wall say where to push it | Best of the test: 79 +-3 degrees, 80 at 12.7 kHz, 11 to 29 solves | Local method, 3D not proven | Returned-wave solves in BEAT or Bempp |
| C | **Flow lines and rays** | Mouth from rays, throat from slow flow; hyperbola = oblate spheroidal waveguide | Used as start "hyperbola" in the test | Known shapes only; wrong in the throat | Nothing new |
| D | **Split at a hand-over surface** | Throat designed with its two or three wave patterns, mouth designed separately | Not run | Reflection between the two halves | CPU tool |
| E | **Optimal transport** | Map driver energy to the 80 x 50 target as lens designers do | No acoustic use found (P search) | One bounce and point source only | Skip unless a reflector or lens is added |

**Leaning (I):** B as the working method, with starts from A, C and the archive to reach different families; option 0 first because it is cheap and settles arguments such as "can a 36 mm exit hold 80 degrees at 12.7 kHz". On the round test it can: 80 degrees with a mild waist.

## Precedents

| Field | Same idea | What happened | Read |
|---|---|---|---|
| Nanophotonics, Lu and Vuckovic, "objective-first design", 2012-13 | Choose the wanted light field first, let the physics be violated, then find the structure with the least violation | Works for many devices; the group later moved to gradient methods | abstract and search, full text downloaded, ? |
| Seismic imaging, van Leeuwen and Herrmann 2013 | Fit the wave to the data first and relax the wave equation, to escape wrong local answers | Fewer local traps, one tuning weight is the hard part | search, ? |
| Inverse scattering, Kirsch and Kress | Fit the wave, then find where the wall condition holds | Works, but less accurate than step-by-step methods; needs the joint form | outside report, verified there |
| Gyrotron launchers, KIT | Correct the wall until the returned and outgoing waves match | Built and measured, 96 % of the wanted beam | outside report, verified there |
| Optical waveguides, wavefront matching, NTT | Forward and backward wave set the edge of the guide, seven wavelengths at once | Built and measured, 1250 to 1650 nm with under 0.2 dB loss for one device | search |
| Nonimaging optics, Winston and Welford 1979; US4237332 | Mirror on a line of energy flow | Gives the hyperbola, the same curve as the Geddes oblate spheroidal waveguide (I) | search, patent downloaded, ? |
| Constant-beam sonar and CBT arrays, Rogers and Van Buren 1978 | Spherical cap, quieter toward the edge | Beam nearly the same at all frequencies above a cutoff | search |

## Ideas to keep

1. **Loading map now.** Existing solve plus `surface_traces=True` gives the wall map for throat resistance. Could answer how to win back FAV-013's 0.43 at 841 Hz.
2. **Returned wave without touching the solver:** the fork already takes several vibrating tags at once (`velocity_sources`, up to 8). A small vibrating patch a few metres away in the mesh is a source at a listening position.
3. **Cleaner:** an incoming-wave right-hand side in the BEAT fork. Same matrix, new right-hand side only.
4. **Free phase.** The beam target is loudness only. The phase of the far field is free and is a large freedom that a field-first fit should use.
5. **Loading as part of the field.** Ask the field at the throat to be a flat wave without reflection. Then beam and loading are one target.
6. **CBT cap as a target for the wave across the mouth**, stretched to 80 x 50. No published 80 x 50 version was found.
7. **A field-first score:** compare the complex wave across the mouth with the wanted one. It carries more information than the -6 dB angle.
