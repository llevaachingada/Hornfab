# 04 Sources: what was read, how deeply, what it supports

2026-12-31. **Full** = the whole text. **Sections** = the parts that matter here. **Abstract** = summary or search result only, so treat it as a pointer. No paper or patent text is stored in this repo.

## Shape tuning in acoustics

| Source | Read | What we take from it |
|---|---|---|
| [Andersen, Cutanda Henríquez, Aage, Kook 2022, loudspeaker cabinets for uniform directivity](https://backend.orbit.dtu.dk/ws/portalfiles/portal/296069309/SMO_Manuscript_PRA_accepted_final_edit.pdf) | Full | The closest published work to the one-surface front. Boundary elements plus a simple driver model, 98 handles, 4 to 6 days per run. Aiming at the worst frequency gave the widest and smoothest result |
| [Hipperson, Hargreaves, Cox 2026, JAX-BEM](https://arxiv.org/pdf/2604.21431) | Full | Differentiating the whole solver works on a horn, but 948 elements and 20 frequencies took about 100 GB. The authors call checking the slopes their most important open work |
| [Takahashi and others 2021, isogeometric boundary elements](https://arxiv.org/pdf/2105.04456) | Sections | The same wall formula as ours, in 3D, with B-spline control points as handles |
| [Berggren and others 2024, compression driver](https://arxiv.org/pdf/2403.17963) | Sections | 4,933 variables. Tuned for most power it kept resonances. Tuned to follow the ideal response it lost them |
| [Bernland, Wadbro, Berggren 2019, phase plug](https://people.cs.umu.se/martinb/downloads/Papers/BeWaBe19.pdf) | Sections | First step of the same lesson |
| [Bokhari and others 2023, box interior](https://www.nature.com/articles/s41598-023-46170-4.pdf) | Sections | Compute the modules once, change only the inside in the loop |
| [Schmidt, Wadbro, Berggren 2016, 3D horn](https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf) | Sections | Large 3D horn tuning with returned waves |
| [Noreland and others 2010, built horn](https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf) | Sections | They printed and measured it. About 0.2 mm tolerance after sanding, and small errors did little harm |
| [Bonnetier, Brito-Pacheco, Dapogny, Estevez 2025, where to add a source or patch](https://arxiv.org/pdf/2502.19510) | Sections | Two fields multiplied at a wall spot give the effect of a small patch there. Worked out for sound with an absorbing patch. Our port with a chamber behind it is the next step, not theirs |
| [Anderson, Aftosmis 2015, NASA, handles that refine themselves](https://ntrs.nasa.gov/api/citations/20190001784/downloads/20190001784.pdf) | Sections | Start with few handles, add the ones with the largest slope, refine when progress falls to 20 % of its best rate |
| [Luce and others 2023, returned waves plus automatic slopes](https://arxiv.org/pdf/2309.16731) | Abstract | Same split as ours: solver outside, everything else differentiated |
| [Hiptmair, Paganini, Sargheini 2015](https://www.doi.org/10.1007/S10543-014-0515-Z) | Abstract | Inside a volume mesh the volume form of the slope is more exact |
| [Jesudasan 2020, knot insertion](https://qmro.qmul.ac.uk/xmlui/handle/123456789/72768) | Abstract | More B-spline handles without changing the shape |
| [Lu and others 2023, subdivision surfaces](https://eld.bl.uk/catalog/100172176305_0x000001) | Abstract | One control cage for the CAD and for the sound |
| [Born against Rytov, TU Berlin course](https://commit-web.commit.tu-berlin.de/en/book/rfi/chapter/ch05/section/s05) | Abstract | When to extrapolate the logarithm, when the plain field |

**Not found in this search:** a paper that tunes shape and crossover of a two-way together with returned waves, and any paper that optimizes a multiple-entry horn. `tune_surface.py` does the first already. That is worth knowing if you ever publish.

## Ports, chambers, reciprocity

| Source | Read | What we take from it |
|---|---|---|
| [Harman US7134523, slots in front of midranges](https://patents.google.com/patent/US7134523B2/en) | Sections | 0.2 to 0.4 inch between plug and cone, foam of 60 to 100 pores per inch, two slots per driver. Listed as expired |
| [Danley US8284976, Synergy](https://patents.google.com/patent/US8284976B2/en) | Sections | Entry section no larger than a circle one wave round, lower driver below its first notch. Listed as active to November 2029 |
| [Danley US6411718, Unity](https://patents.google.com/patent/US6411718B1/en) | Sections | Quarter-wave rule. Listed as expired |
| [US6985836, acoustic transfer vectors](https://patents.google.com/patent/US6985836) | Abstract | One table per listener that turns any vibration of a surface into sound. The port map is its cousin |
| [Dodd, Oclee-Brown, phase plugs with concentric channels](https://www.ioa.org.uk/system/files/proceedings/m_dodd_j_oclee-brown_a_new_methodology_for_the_acoustic_design_of_compression_driver_phase-plugs_with_conce.pdf) | Abstract | Place exits so chamber modes are not excited |
| [JW Sound, DH350 multiple-entry horn](https://www.jwsound.live/designs/dh350based-multiple-entry-horn) | Full page | A built and measured small one, with its weaknesses named |
| [Salford webinar on Boundary Lab](https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/) | Page | The tool we use is taught and maintained outside this project |

## Two-way, drivers

| Source | Read | What we take from it |
|---|---|---|
| [B&C DCX464](https://www.bcspeakers.com/en/products/hf-driver/1-4/8/DCX464) | Full page, 2026-12-31 | Mid section 300 Hz to 5.5 kHz, recommended crossover 300 Hz |
| [audioXpress bench test of the DCX464 with its horn](https://audioxpress.com/article/test-bench-b-c-speakers-dcx464-high-power-coaxial-compression-driver-and-horn) | Sections | Prototype horn 445 mm deep, mouth 597 x 445 mm |
| [FaitalPRO HF1440 data sheet](https://faitalpro.com/products/files/HF1440/8/HF1440_datasheet_8.pdf) | Sections | Lowest crossover 700 Hz, 124 mm across, 75 mm deep |
| [Meyer Sound US8406445](https://patents.google.com/patent/US8406445B1/en) | Full, with claims | Spacing first, then a cut-out in the horn's lower edge that follows the woofer's rim. Horn and woofer overlap below the horn's own cut-off and hold the beam together. Listed as active to December 2030 |
| [JBL 4430 paper, Smith, Keele, Eargle 1983](https://pispeakers.com/AES_v31_n6_p408.pdf) | Full | 15-inch in the open, 1000 Hz crossover, 0.4 m spacing, holes at +-25 degrees, horn angle matched to the woofer at the crossover |
| [JBL M2](https://jblpro.com/en/products/m2) | Maker page | 15-inch, 800 Hz crossover |
| [JBL PD6212/95](https://jblpro.com/en/products/pd6212-95) | Maker page | 12-inch, 90 x 50 degrees, 850 Hz crossover |
| [PURIFI on delay, acoustic centre and lobes](https://purifi-audio.com/blog/tech-notes-1/time-phase-alignment-acoustic-center-lobing-etc-14) | Full | How to find the acoustic centre and why the lobe leans when the delay is wrong |

Patent status is Google's, not legal advice.

## Our own work, read at fixed commits

`main` 5fbc447d, pull request 97 at 8d9062ab, 95 at da9b8754, 96 at 407c8953, 98 at 14376849. The links with the evidence sit at the end of [01](01_ONE_METHOD.md), [02](02_ONE_SURFACE.md) and [03](03_MULTIPLE_ENTRY.md).
