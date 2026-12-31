# One-surface speaker: what is known

**2026-12-27. Answer: it can be modelled with what we have, but not over the full band in one mesh.** The hard parts are a zoned surface that always meshes cleanly, and solve size. The physics coupling already exists in Boundary Lab. Background for the [kickoff](README.md), not a design.

Labels: **read** = paper or file opened, **abstract**, **maker** = manufacturer's claim, **inferred** = our reasoning.

> **Corrections, later on 2026-12-27** ([proof](../../evidence/one_surface_2026-12-27/README.md#boundary-lab)):
> - Joining a compression driver to a horn **is** there: the example `Multi_region_SAWMOD` has one on a waveguide throat.
> - A left-right **half** speaker is possible in a project, and through a plugin that declares itself reduced. Only their own box generator needs the whole model.
> - Real motors without an inside air mesh work in the author's open pull request 98.
> - "Merging mouth and woofer to win back spacing" was the right hunch: spacing and mouth height set the vertical beam, surface details hardly do.

## 1. What Boundary Lab gives

| Topic | Fact | Basis |
|---|---|---|
| Idea | "Boundary Lab represents a loudspeaker as one physical system rather than as a collection of independent BEM, FEM, and lumped-element simulations." | read |
| Solve | Outside air as a surface solve (BEM), box air as a volume solve (FEM), drivers as lumped motors, all coupled | read |
| Zones | Named mesh groups. For the solver each is rigid, moving, or an interface. Our five zones fit, because most of them are simply "rigid" with different names | read, fit inferred |
| Joining | Several meshes can be stitched into one outside surface, with a tolerance in mm. The result must be closed, open edges only on symmetry planes | read |
| Sealed woofer | No interface needed. Cone front in the outside mesh, cone back in the air mesh, one motor | read |
| Port | Needs an interface with identical nodes on both sides. Flat opening is the safe choice | read |
| Compression driver | The example ends in a plane-wave tube. Joining one to a horn was not seen | read |
| Symmetry | None, left-right, or both. Woofer below horn allows left-right only | read, second part inferred |
| Not modelled | Vibrating panels, cone breakup, passive radiators, nonlinear behaviour | read |
| Closest examples | `Ath+Mesh_2WayIntegrated` (horn stitched into a cabinet, crossover 2.5 kHz), `MultiAth+Mesh_3WayIntegrated`, `2x12_CRAM` (with measurements) | read |
| Optimizer | None in code, docs or releases. Its author's webinar page mentions topology optimization and evolutionary algorithms | read |

Its diyAudio thread and the webinar recording could not be opened from here. Paste useful parts if you have them.

## 2. Published work closest to the idea

| Work | What moved | Result and cost | Lesson |
|---|---|---|---|
| Andersen et al. 2022, DTU (read) | Outside of a woofer-only cabinet, starting from a sphere. 98 variables, exact gradients | Under 1 dB variation from on axis to 70 degrees, 2 to 5 kHz. 4 to 6 days on 18 cores. Worse than the start above 5 kHz and at 1 kHz | Cabinet shape is a real lever, inside the band you optimize only |
| van der Sluis 2026, TU Delft thesis (read) | Edge rounding, then panel shape, with panel vibration | About 717 variables, 1.28 hours per step | Surfaces crossing themselves were a failure mode |
| Hipperson et al. 2026, JAX-BEM (read) | Horn profile with splines, 4 to 18 kHz | 948 elements took about 100 GB for 20 frequencies | Gradient route is memory-hungry today |
| Bokhari et al. 2023 (read) | Inside of a bandpass box | Layouts needed simplifying to be buildable | Free-form results need build rules from the start |
| Gu, You, Shen 2026 (abstract) | Horn profile inside a finite box | Prototype agreed with simulation | Horn and box can be treated together |
| Keele 1973 (read in part) | Mouth size against the space it radiates into | Best mouth size depends on that space | Mouth and cabinet are one problem |

No whole two-way speaker optimized this way was found.

## 3. Ways to describe one zoned surface

| Way | Variables | Good | Bad | Without gradients? |
|---|---:|---|---|---|
| **Lofted sections and profile splines** | 10-30 | Smooth by construction, easy to build | New mesh every time | **Yes, best start** |
| **Smooth handles over a finished surface** | 10-50 | Same mesh, small steps, our proven method | Only near the start shape. Mesh can distort | **Yes, best for tuning** |
| CAD patches with shared edges | 30-200 | Native CAD | Smooth joints are hard | Only if heavily linked |
| Free-form cage | 20-100 | Used by DTU | Zone limits are awkward | Few active points |
| Topology or level set | thousands | New shapes | Poor to build | No |

All ratings are inferred. Our own data point: 12 to 15 handles took 27 to 41 solves per horn.

## 4. Does the cabinet shape matter enough?

**For**

- Edge radius starts to work above about 1/8 wavelength. A 1/2 inch radius only helps above 3.4 kHz (Linkwitz, read). At 800 Hz that means about 54 mm.
- Cabinet shape alone evened out 2 to 5 kHz (DTU, read).
- Solving a box alone and with the horn installed gave a woofer that differed by 1.5 dB and 36 degrees of phase. Parts solved apart do not add up to the speaker ([record](../../evidence/component_assembly_2026-12-16/README.md), measured, simulation).
- Wrapping the lip round the woofer gave our best complete speaker (measured, simulation).

**Against**

- A horn keeps its high frequencies off the edges, so blending matters mostly near crossover (inferred).
- No measurement was found of a full blend against a large roundover.
- DTU's optimized shape got worse outside the band it was optimized for.
- Driver spacing causes up/down lobing, and no surface shape removes that.

## 5. Products that already look like this

| Product | What it does | Basis |
|---|---|---|
| Genelec "The Ones" | The whole curved front is the waveguide. Woofers sit behind it. Cast aluminium | maker, magazine |
| JBL M2 | 15-inch and compression driver, crossover at 800 Hz, horn shaped into the front | maker |
| JBL PRX900 | Moulded 12 and 15-inch two-ways | maker |
| Dutch & Dutch 8c | Front trim is the waveguide, side vents shape the woofer's pattern | magazine |
| Ath enclosures | Rounded or chamfered box, but the "front baffle is always assumed flat" | read |

Genelec is the closest match to the idea. The JBL M2 is the closest match to the driver plan.

## 6. Solve size

| Fact | Number | Basis |
|---|---|---|
| Speaker with box air, 18 and 12 mm mesh, 28 frequencies | 141 s, 7.8 GB | measured on the owner's card |
| Same, box air off | 108 s | measured |
| 13,570 surface points with box air | out of memory | measured |
| Half speaker, graded mesh, to 4 / 8 / 12.7 kHz | about 4,600 / 11,200 / 24,500 points | inferred |

So 4 kHz fits easily, 8 kHz is at the limit, and 12.7 kHz does not fit. Splitting by band is not optional on this card.

## 7. Building it

- **Printed:** any shape, in sections, or as shells that get filled.
- **CNC plywood:** any curve, heavy, much sanding.
- **Moulded:** only pays off in quantity.
- Rules the optimizer needs from day one: minimum wall, minimum box volume, flat driver seats with screw depth, space for the compression driver, split lines, largest outer size.

All inferred. The owner knows this side better than the sources do.

## Sources

All opened 2026-12-27 unless marked.

- Boundary Lab, code, docs and examples (read): https://github.com/JWSound/boundary-lab
- Salford webinar page (abstract): https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/
- Andersen et al. 2022 (read): https://backend.orbit.dtu.dk/ws/portalfiles/portal/296069309/SMO_Manuscript_PRA_accepted_final_edit.pdf
- van der Sluis 2026 (read): https://repository.tudelft.nl/record/uuid:fa520ca7-50e6-4916-bb06-1b4b1f4da5b3
- Hipperson et al. 2026, JAX-BEM (read): https://arxiv.org/pdf/2604.21431
- Bokhari et al. 2023 (read): https://pmc.ncbi.nlm.nih.gov/articles/PMC10692115/
- Gu, You, Shen 2026 (abstract): https://aes.org/publications/elibrary-page/?id=23139
- Keele 1973 (read in part): https://audioroundtable.com/misc/Optimum_Horn_Mouth_Size.pdf
- Linkwitz, diffraction (read): https://www.linkwitzlab.com/diffraction.htm
- waveopt, waveguide optimizer with cabinet solves (project page read): https://github.com/gooey-audio/waveopt
- Ath 4.8.2 user guide (read): https://at-horns.eu/release/Ath-4.8.2-UserGuide.pdf
- Genelec enclosures (maker): https://www.genelec.com/key-technologies/minimum-diffraction-enclosure-technology
- Genelec 8351 review (magazine): https://www.soundonsound.com/reviews/genelec-8351a
- JBL M2 (maker): https://jblpro.com/en-US/products/m2
- JBL PRX900 (maker): https://jblpro.com/en/product_families/prx900-series
- Dutch & Dutch 8c review (magazine): https://www.soundonsound.com/reviews/dutch-dutch-8c
- Our own solves: [E28 and E29](../../evidence/boundary_lab_integration_2026-12-25/README.md), [December speakers](../../evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md)
