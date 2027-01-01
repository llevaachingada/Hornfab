# Research brief: two parts, one joint

2026-12-30. Start page: [README](README.md). What was tried: [01](01_WHAT_WAS_TRIED.md).
Labels: **V** read in a source. **S** our simulation. **C** calculated here. **I** inferred, test it. **Q** open question.

**How to use this page:** it holds questions, leads and starting numbers. It is not an answer. Where a lead turns out wrong, say so and replace it.

**Update 2026-12-31:** the dissertation and the [2023 paper](05_LOOP_PAPER_2023.md) are read. It answers Q2, A1, A2, A4, A5, B1, B3 and most of B7 ([list](03_DISSERTATION_FINDINGS.md#questions-of-the-brief-answered)). Sections 4 and 5 below are replaced by [04_PLAN](04_PLAN.md). Still open: Q4, A3 nose, A6 distortion, A7 seam and mounting, B2, B5.

## 1. The joint: how to separate the parts

The natural cut is the slot: Part A ends there, Part B begins there. Each side can then be designed and tested alone, like two trades working to one interface drawing.

| Item on the joint drawing | Starting value | Where from |
|---|---|---|
| Front shape | Flat, or curved to 50 degrees up and down | **Q1** |
| Slot size | 165 x 20 mm at Celestion. Ours about 95 x 20 mm if curved | **V**, **I** |
| Smooth bow across the whole slot | Under a quarter wavelength, 5 mm at 16 kHz. L-Acoustics reports under 4 mm for its DOSC part | **V**, [WST paper](https://www.l-acoustics.com/wp-content/uploads/2026/06/Wavefront_Sculpture_Technology_convention.pdf) |
| Step between neighbouring channels | Under 1 mm. At 1 mm our beam broke up at 18 kHz | **S** |
| Level along the slot | Not critical for the beam: 1 dB between channels, or edges 3 dB quieter, hardly showed | **S** |
| Area and its growth at the cut | Same on both sides, no jump | **I** |

| # | Question | Why it matters |
|---|---|---|
| **Q1** | Flat slot, curved slot, or flat slot with plates that also delay the outer channels? | It decides both parts, see the table below |
| **Q2** | How do published works test such a part **alone**? What do they put at its end? | MacDonald judges evenness across the outlet before any horn is added. We need the exact test |
| **Q3** | When may the parts be solved separately and then combined? | Reflections travel back through the joint. Look for multi-port or mode-matching descriptions of each part |
| **Q4** | Can Part A be bought? | A driver with a rectangular exit would remove half the job |

**Three slot options for our 50 degrees up and down** (path numbers **C**, straight lines from a point, the exit's own size ignored)

| Way | Path difference inside Part A | Extra path in the outer channels of Part B | Note |
|---|---|---|---|
| Flat slot 165 mm, plates level | 32 mm at 90 mm depth | none | Celestion. **Does not give 50 degrees:** one box beams 11 degrees up and down at 12.7 kHz |
| **Curved slot, about 95 mm tall, plates fanned** | 3 mm at 85 mm depth **from a point; about 8 mm from a real 40 mm ring** | small | Patent Figures 6 and 11 |
| Flat slot, plates delay the outer channels | 32 mm, or bought | 18 mm for 165 mm tall, 10 mm for 95 | Would fit a bought driver with a flat slot |

A flat slot of 95 mm would need 12 mm from a point. **Checked with real geometry, and the first conclusion was wrong:** from a 40 mm ring, after shaping, the flat 95 mm slot needs about 5 mm of extra path and the curved one about 8. Both end near 3 dB after one pass. Curved stays my lean because it brings the 50 degrees with it, not because it is easier.

## 2. Part A, the waveshaper

**What we know:** core inside a shell, both rippled, thin gap. Starts from a ring. The patent chose its middle surface "to minimise path length variation, and width variation" between inlet and outlet, then found the fronts with a low-frequency solve and added ripples only where needed (Figure 5). **V**

| Family | Idea | Read first |
|---|---|---|
| Cone plug with shell | Equal shortest paths around a core. The classic DOSC part | US5163167A, WST paper |
| Rippled thin shells | Path **and** area corrected | US11626098B2 Figures 5 to 7, US10382860B2 |
| One tall bump | Unequal paths over a "dune" | FR2890481A1 |
| Split passages | Halve every channel that gets too wide | US9571923B2, US8761425B2, US6668969B2 |
| Driver with a rectangular exit | No waveshaper left to design | PXT6000, US11877120B2, US6744899B1 |

| # | Question |
|---|---|
| A1 | Which family fits a 36 mm round exit, 400 Hz to 16 kHz, 3D printing? Compare path, area, depth, parts |
| A2 | How is the first core shape computed? Look for the "design surface" step in the thesis and the 2022 to 2024 papers |
| A3 | What does the core's nose do to a round exit that is not flat above about 13 kHz ([KH-017](../../knowledge/claims/KH-017_driver_exit_not_piston_above_transition.md))? |
| A4 | How thin must the gap be, and what happens where the two sheets meet? A 20 mm slot is wider than half a wavelength above 8.6 kHz **C** |
| A5 | Which area growth loads the driver at 400 to 600 Hz without ringing? Our slow tube rang at 800 to 1000 Hz **S** |
| A6 | Losses and distortion in thin gaps at real level. Meyer limits such channels to about three wavelengths **V** |
| A7 | How is the core held and centred, and where may a seam go? Not visible in the photos |

Starting numbers, **C**: half wavelength 10.7 mm at 16 kHz and 8.6 at 20. Growth from a 1.4-inch exit to 165 x 20 mm over 90 mm acts like an exponential horn with a 360 Hz cut-off, to 95 x 20 mm over 85 mm like 200 Hz.

## 3. Part B, the plates

**What we know:** the theory, ripple counts and working ranges are in the [dossier](../../research/typologies/lensguide_1p_2026-12-30/01_DOSSIER.md#5-knobs-and-working-ranges). An equal-path construction works on paper ([shape.py](scripts/shape.py)).

| # | Question |
|---|---|
| B1 | How many channels? At 16 kHz the gap must stay under 10.7 mm. About 10 channels of 5 degrees on a 95 mm arc **C** |
| B2 | In a fan the gap grows outward, so the area condition cannot be met everywhere. The patent calls the effect tolerable level shading. How much is that for 50 degrees? |
| B3 | Ripple count, height and **uneven spacing.** Even spacing gave a 10 dB spike in our 180 degree check |
| B4 | Plate edges: how thin, how long a taper, and what does a blunt 1.5 mm edge cost? No source found |
| B5 | How far behind the slot do the plates begin? Celestion leaves a clear smooth stretch **V** |
| B6 | Where may the plates end, and what happens when the slices join again? |
| B7 | Is the plate part worth it at all if the slot is only 20 mm wide? Compare with plain walls opening from the slot. **Ask this early** |

## 4. Optimization: what to use when (replaced by [04_PLAN](04_PLAN.md#which-model-when))

| Level | Model | Good for | Speed | Cannot see |
|---|---|---|---|---|
| 1 | Path and area bookkeeping | First shape, thousands of tries | milliseconds | Waves |
| 2 | Laplace or 100 Hz solve on the middle surface | Front shapes, the "stretch" and "flare" errors of MacDonald's loop | seconds | Cross waves, thickness |
| 3 | Thin-channel wave model ([lens2d.py](../../evidence/lensguide_checks_2026-12-30/scripts/lens2d.py)) | Evenness across the outlet to 20 kHz | seconds | Plate edges, joining |
| 4 | Full 3D of one part with an open end | The real evenness and impedance | minutes | The horn |
| 5 | Both parts and the horn | Beam, load, woofer match | tens of minutes, half model | Driver, print errors |

Questions: does the metric loop (2) alone reach the target, as its authors say? When does an adjoint pay off? Bernland and Berggren used one on phase plugs; our own page for open walls is [`docs/knowledge/ADJOINT_METHOD.md`](../../knowledge/ADJOINT_METHOD.md) on `main`. Which score: path error first, then level, then impedance? Which numbers stop the loop?

## 5. Workflow to confirm or replace (replaced by [04_PLAN](04_PLAN.md#in-ten-lines))

| Step | Question | Pass |
|---|---|---|
| 1 | Do we agree what the parts are? | Owner approves a marked-up picture |
| 2 | Do we understand the published method? | One published case per part repeated within its stated error. Candidates: the patent's exponential horn, 1 dB to 20 kHz; Figure 7, a fraction of a dB against 3 dB |
| 3 | Which slot, which driver, make or buy? | Owner decides on one page with two or three options |
| 4 | Part A alone | Joint table met to 16 kHz in levels 1 to 4 |
| 5 | Part B alone, fed with a perfect slot wave | Curved front met to 16 kHz |
| 6 | Together, then walls and mouth, then the 12-inch | Beam 80 x 50, steady; load; match |
| 7 | Print and measure | See below |

**Something useful early (I).** Print Part A alone and move a small microphone along the slot, **just outside it**: MacDonald warns that a microphone inside a thin channel disturbs the wave. Level and phase from 1 to 16 kHz show whether the principle works with a real driver. Compare with the same part simulated in the open room. Second idea: buy a driver with a rectangular exit and build only Part B. Weigh both.

## 6. Reading list

### Opens for an agent (checked 2026-12-30)

| Source | Read so far | Use it for |
|---|---|---|
| [US11626098B2](https://patents.google.com/patent/US11626098B2/en) GP Acoustics | Full | Both parts. Reread Figures 5 to 7 and 11 with their text |
| [Wavefront Sculpture Technology](https://www.l-acoustics.com/wp-content/uploads/2026/06/Wavefront_Sculpture_Technology_convention.pdf), Urban, Heil, Bauman, 2001 | Passages on flatness and DOSC | Limits at the slot, how a waveshaper was measured |
| [Discussion of WST](https://www.int.uni-rostock.de/fileadmin/user_upload/publications/spors/2015/Schultz_et_al_AESC_WST_discussion.pdf), Schultz and others, 2015 | One passage | Criticism and derivation of the quarter-wave rule |
| [Shape optimization of a compression driver phase plug](https://people.cs.umu.se/martinb/downloads/Papers/BeWaBe19.pdf), Bernland, Wadbro, Berggren, 2019 | Abstract | Optimizing narrow channels with an adjoint |
| [A better compression driver?](https://arxiv.org/pdf/2403.17963), Berggren and others, 2024 | Sections | The same with losses included |
| [Putland's thesis](https://hal.archives-ouvertes.fr/tel-01546159/document) | Chapters 4 and 5 | Why both conditions are needed |
| [Stacked modulated geodesic lens](https://intra.kth.se/polopoly_fs/1.1201662.1666597712!/Geodesic_Lens_Array_TAP_FINAL.pdf), KTH | Sections | A built and measured folded lens, in radio |
| [US5163167A](https://patents.google.com/patent/US5163167A/en) Heil, [US10382860B2](https://patents.google.com/patent/US10382860B2/en) Harman, [US9571923B2](https://patents.google.com/patent/US9571923B2/en) Harman, [FR2890481A1](https://patents.google.com/patent/FR2890481A1/en) Weyant | Excerpts | Part A families. **Read in full** |
| [US11877120B2](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11877120) Voishvillo, driver with rectangular exit | Cover only, scanned pages | Make or buy, round to slot inside the driver |
| [US6744899B1](https://patents.google.com/patent/US6744899) slot-shaped throat | Not read | Same |
| US9392358 and CN105244019 | Not read, named in the GP patent as earlier tries | Prior art |

### The owner has to download these (sites refuse automated reading)

| Priority | Paper | Page | Why |
|---|---|---|---|
| **Done** | MacDonald, dissertation, Salford 2022 | [record](https://salford-repository.worktribe.com/output/1319650/metric-based-optimisation-of-acoustic-lenses-and-waveguides) | Supplied by the owner, [read in full](03_DISSERTATION_FINDINGS.md) |
| 3 | MacDonald, Oclee-Brown, Hargreaves, 2022, *Metric based development of acoustic lenses and waveguides* | [record](https://salford-repository.worktribe.com/output/1318281/metric-based-development-of-acoustic-lenses-and-waveguides) | Short version of the dissertation, no longer urgent |
| 2 | MacDonald and others, Reproduced Sound 2024, *Iterative metric-based waveguide optimisation* | [IOA](https://www.ioa.org.uk/conference-proceeding/reproduced-sound-2024/l-macdonald-j-oclee-brown-m-dodd-j-hargreaves-iterative-metric-based-waveguide-optimisation) | Later version of the 2023 paper. Useful if it says how corrections are averaged along a ripple |
| **Done** | Same title, AES 155, 2023 | [AES 22300](https://aes2.org/publications/elibrary-page/?id=22300) | Supplied by the owner, [read in full](05_LOOP_PAPER_2023.md) |
| 2 | Dodd, Oclee-Brown, AES 153, 2022 | [AES 21894](https://aes.org/publications/elibrary-page/?id=21894) | The 1P waveguide idea by the inventors |
| 3 | Dodd, Oclee-Brown, compression driver phase plugs with concentric channels | [IOA file, 404 for an agent](https://www.ioa.org.uk/system/files/proceedings/m_dodd_j_oclee-brown_a_new_methodology_for_the_acoustic_design_of_compression_driver_phase-plugs_with_conce.pdf) | Why equal paths alone are not enough |

Put downloaded papers in `scratch/papers/`, which git ignores. **This repo is public, ask the owner before committing one.** The two already read are in the [library](library/README.md). Then raise the read level in [sources.yaml](../../knowledge/sources.yaml).

### Search terms for Part A

waveshaper, wave shaping waveguide, isophase or isophasic waveguide, planar wave adapter, circular to rectangular acoustic transition, ring to slot, line array high-frequency waveguide, path length equalisation, plane wave generator, phase plug, ribbon emulator, coherent slot source.

## 7. Traps in the literature

- "Equal path length" is often only the **shortest** path, a ray idea. The area condition is what stops resonances.
- Maker claims are not results. Celestion's 2023 paper has simulated beam and load charts of a 150 degree prototype. No measurement, and nothing on the product itself.
- Line array limits assume many boxes. For one box the beam at each frequency is the test.
- A paper about an open horn does not transfer to a thin channel, and the other way round ([KH-010](../../knowledge/claims/KH-010_thin_channel_not_open_horn.md)).
