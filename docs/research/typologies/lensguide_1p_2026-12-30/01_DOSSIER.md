# Lensguide and one-parameter wave shaping: the science

Research pass 2026-12-30. Start at the [README](README.md); what it means for our own work is in [02_REPO_INTEGRATION](02_REPO_INTEGRATION.md).

**Labels:** **V** read in the primary text or drawing in this pass. **P** published claim, not checked. **M** result of our project's solver (simulation). **C** calculated here, [evidence](../../../evidence/lensguide_checks_2026-12-30/README.md). **I** inferred. **U** unverified.

## 1. In short

1. A wave has the same beam and the same response at every frequency if it is "one-parameter" (1P): equal pressure everywhere on a front, and fronts evenly spaced. In ordinary space only flat, cylindrical and spherical waves can do that. **V**
2. Lensguide does not break that rule. It steps around it: it splits the wave into channels thinner than half a wavelength and bends each channel **up and down**, out of its own plane. That adds two free quantities at every spot, path length and gap thickness. **V, C**
3. Two conditions, two free quantities. So a perfect 1P wave exists in a horn with curved side walls, at all frequencies at once, with no resonance involved. **C**
4. Real corrugations come close: within 2.0 dB with 6 crests and 0.8 dB with 14 on a 36 mm to 65 degree example, against 12.3 dB without. **C**
5. The product controls **one plane**. The other plane is a flat line source and belongs to the array. A single box with constant H **and** V needs the fanned version of the patent (its Fig. 11), which Celestion has not shown. **V, I**

## 2. What Lensguide is, from its own sources

The brand covers **two devices in series** (booth panel, ISE 2026, photographed by audioXpress). **V**

| Part | Job, in Celestion's words | What the pictures show | Patent figure |
|---|---|---|---|
| **Waveshaper** | "converts the output of the compression driver into rectangular plane waves of constant pressure" | A thin corrugated shell from the driver's ring-shaped exit to a tall flat slot | 5 and 7 |
| **Lensguide** | "uses separate channels to convert the rectangular plane waves into cylindrical waves with wide dispersion" | 13 loose plates, evenly spaced, so 14 channels. Smooth on the centre line. About 6 crests, growing toward the side walls. Plates thin at both ends, thicker between. Outlet edges on an arc | 4c and 10 |

- Crests run **along the wave fronts**, across the travel direction. That keeps the fronts from being stretched sideways. **V**
- Because the plates are thicker between their ends, the gap narrows and widens again while the side walls open. We read that as the "smooth area expansion" on the panel. **I**
- Booth screen: a "typical waveshaper" with standing waves at 1838 Hz next to a "mode-free" one about half as deep, roughly 0.09 against 0.17 m. **V** (screen photo, a simulation by the maker)
- Pitch of the plates: about 12 mm if the stack is as tall as the 165 mm exit of the PXT6000. That puts the gap close to half a wavelength at 20 kHz. **I**

**Published after all (found 2026-12-31):** the makers' 2023 paper has simulated beam and load charts of a 150 degree prototype with 16 channels, steady to about 12 kHz ([findings](../../../handoffs/waveshaper_and_plates_2026-12-30/05_LOOP_PAPER_2023.md)). **Not published:** any measurement, distortion figure or listening report, and nothing on the product itself. The 180 degree demonstration is a maker's statement. Nothing independent was found up to 2026-12-30.

### Is it really this patent?

Yes, by three links, none of them a patent number printed on the product.

1. The 2022 paper by MacDonald, Oclee-Brown and Hargreaves describes "distorting regions of a thin domain, as is disclosed in and protected by GP Acoustics patent GB2588142". **V** (abstract)
2. The Institute of Acoustics' report on the 2024 paper calls the subject "specifically the new 'lensguide' technology", delivered by Lewis MacDonald "from Celestion". **V**
3. The plates in Celestion's own drawings match Figures 4c and 10. **V**

### Patent family, status on 2026-12-30 (Google Patents, not a legal opinion)

First filing GB1914596.0, 2019-10-09. Inventors Jack Oclee-Brown and Mark Dodd. Owner GP Acoustics International.

| Country | Number | Status |
|---|---|---|
| GB | GB2588142B | Granted 2023-05-31 |
| US | US11626098B2 | Granted 2023-04-11, fourth-year fee paid 2026-08-28, listed expiry 2041-10-20 |
| Japan, China | JP7430614B2, CN112653962B | Granted 2024-02-13 and 2024-09-24 |
| Europe | EP3806086A1 | **Intention to grant sent 2026-12-04** |

Claim 1 is a **design method** in eight steps, claim 8 a waveguide made by it. A separate Lensguide or Planar eXit filing was not found under GP Acoustics, Dodd or Oclee-Brown. Their newer filing US20250168563A1 covers a vented voice-coil former, not the exit.

## 3. Why it works

### 3.1 The rule (Putland)

Gavin Putland's thesis is the foundation, and the author offers it free. **V** (chapters 4 and 5 read)

- If the pressure depends on one coordinate `xi`, then two things must hold: `|grad xi| = 1` and `laplacian(xi)` depends on `xi` alone.
- In plain words: **fronts are evenly spaced everywhere, and every part of a front spreads at the same rate.**
- If that works at one frequency it works at all of them (his 4.2.4).
- In ordinary space only parallel planes, coaxial cylinders and concentric spheres pass (his 5.4). "No subtle cases remain to be discovered."
- **The oblate spheroidal waveguide is not 1P.** It is "approximately 1P". Geddes claimed otherwise in 1989 and withdrew it in 1993 (his 5.7). Our OSSE family is built on that profile, so the same holds there. **I**
- **Of the three, only the cone gives constant directivity far away in both planes** (his 5.6). A cylindrical wave is controlled in one plane; the other "will be dominated by diffraction".

### 3.2 The way round it

Squeeze the wave between two walls closer than half a wavelength. Almost nothing can vary across the gap, so the wave lives on a surface, and that surface may be bent. Putland's theorem is about flat space. A corrugated surface is not flat for the wave: distances along it are longer than they look from above.

For a gap `h`, with `s` along the surface: `div_s( h grad_s p ) + k^2 h p = 0`. Pick any set of fronts on the flat drawing. Let `g` be the spacing of neighbouring fronts at a point and `w` the width of a small strip of front there. Then `p` depends on the front number alone, **at every frequency**, exactly when: **C**

| Condition | What you build | Our word | MacDonald's word | Patent step |
|---|---|---|---|---|
| `stretch x g` is the same all along a front | Corrugate where fronts are too close. Stretch is 1 or more | Path | "stretch" | 6 |
| `h x w` is the same all along a front, or splits into (front) x (strip) | Thicken the gap where the strip is narrow | Area | "flare" | 8 |

These are Putland's two conditions moved onto a bent surface. We tested them: 0.00 dB and 0.0 degrees across the front from 1 to 20 kHz (check 1).

**What follows from it**

- **Angle and loading come apart.** The curve of the front sets the beam. The area law `h x w` along the path is free. The patent says so directly. **V** In our check, however, filling a throat with plates did **not** help below 1 kHz (check 9).
- **No wavelength appears in the design.** That is why it is broadband, unlike slits, resonators and most metamaterials.
- **At low frequency the fronts can be read from Laplace's equation**, a very cheap calculation. The patent finds them that way, by reasoning from the walls, or from a solve with a wavelength 10 to 100 times the channel width. **V**

### 3.3 Path debt: how much bending a horn needs

When a wall turns outward, the centre path becomes longer than the wall path. For fronts shaped like circular arcs that meet the wall squarely: **C**

`path debt = L_axis - L_wall = integral over the turn of (b / 2) x sec^2(theta / 2) d(theta)`, with `b` the half width where the wall turns.

If the whole turn happens at the driver exit it is simply `b x tan(theta / 2)`:

| Exit | 50 degrees | 80 degrees | 100 degrees | 180 degrees |
|---|---|---|---|---|
| 1 inch | 2.8 mm, 30 kHz | 4.6 mm, 19 kHz | 5.9 mm, 14 kHz | 12.7 mm, 7 kHz |
| **36 mm** | 4.0 mm, 21 kHz | **6.6 mm, 13 kHz** | 8.4 mm, 10 kHz | 18.0 mm, 5 kHz |
| 1.5 inch | 4.2 mm, 20 kHz | 6.9 mm, 12 kHz | 8.9 mm, 10 kHz | 19.1 mm, 5 kHz |
| 2 inch | 5.6 mm, 15 kHz | 9.2 mm, 9 kHz | 11.8 mm, 7 kHz | 25.4 mm, 3 kHz |

The second number is where the debt reaches a quarter wavelength. For 90 degrees it gives 16, 11 and 8 kHz for 1, 1.5 and 2 inch. Harman's 2026 application states that control is lost at about 16, 12 and 8 kHz for those sizes. **V** So the table is a fair rule of thumb for **where trouble starts**. It is not a beam predictor for open horns (check 10).

**Turn the wall while the passage is narrow and the debt stays small.** That is probably also why a pinch can work: it does the turning at a smaller `b`. **I**

### 3.4 Bend it or carry it: the finding that matters most for us

Harman's application (Voishvillo and Thony, published 2026-05-28) takes the simpler road: make the wave convex **at the driver exit** with unequal phase plug channels, 5 mm at a 38 mm exit. The text calls it a significant improvement. **V**

Their own Figures 4 and 8 are more careful. The convex case lifts the far off-axis levels toward 20 kHz, but its -6 dB beam between about 10.5 and 14 kHz is **narrower** than the flat case, roughly 40 degrees against 55 to 70. **V** (read off the plots, so approximate)

Three separate calculations agree on this: Harman's own, our 3D solver, and a round-horn check made here.

| Calculation | Exit | Flat front | Convex front |
|---|---|---|---|
| Our R5, 3D solver **M** | 36 mm, 2 degree wall, 12.7 kHz | 63 degrees | **48** |
| Round-horn check **C** | same wall | 63 | **49** |
| Round-horn check **C** | 38 mm exponential, 14 kHz | 61 | **39** |

It is a zone, not a law. Below the first ring mode a convex front is a few degrees wider. At 11 and 12 kHz the 38 mm horn gains, and from 14 kHz up our two R5 throats differ by 6 degrees or less, either way.

**Why, most likely (I).** A 36 mm throat carries its first ring-shaped cross mode from 11.6 kHz up ([KH-018](../../../knowledge/claims/KH-018_round_exit_modal_bracket_psi01.md)). A curved front is a flat front plus that mode. The two travel at different speeds, so after about 20 mm the curve has turned into "loud at the rim", which beams. It fits that a curved front changes almost nothing below that mode. In a thin channel with corrected paths the curve is held in place by the geometry.

**So the front must be carried in thin channels until the wall has nearly finished turning.** On the R5 side wall that takes 20 to 30 mm (check 7). This is the real difference between Lensguide and a curved phase plug.

## 4. Building one: the recipe

Restated from US11626098B2. **V** Our own numbers are marked.

1. **Choose the fronts** at inlet and outlet: flat, arc, ring. At least one is wider than a wavelength; both are thinner than one.
2. **Choose length and area law** for the loading you want.
3. **Draw a smooth starting channel** and its middle surface.
4. **Mark three or more fronts** along it. Keep them further apart than the gap is thick, and close enough that crests stay low.
5. **Find the front shapes** between: by reasoning, by Laplace, or by a low-frequency solve.
6. **Corrugate between each pair** so every path between them is equally long. Crests follow the fronts. Tallest where fronts are closest: the inside of a bend, the side walls of an opening horn, the centre line where walls turn inward.
7. **Give it thickness** by offsetting the middle surface to both sides.
8. **Correct the thickness** so the area grows as chosen, evenly along each front.
9. **Repeat** on the corrected shape: the fronts moved a little.
10. **Fine tune** crest height, spacing and edges on the outlet response.

MacDonald's version runs steps 5 to 8 as an automatic loop with "stretch" and "flare" as the error signals and checks with a full wave solve at the end. **V**, dissertation read in full later the same day: [findings](../../../handoffs/waveshaper_and_plates_2026-12-30/03_DISSERTATION_FINDINGS.md), [our rebuild](../../../evidence/macdonald_method_checks_2026-12-30/README.md).

### Reference cases to test any implementation against

| Case | Expected | Source |
|---|---|---|
| **Bend**, inner radius 100 mm, 50 mm wide, 5 mm gap, 90 degrees | Stretch = outer radius / own radius, so 1.5 at the inside. Cross mode from 3.43 kHz | **V, C** |
| Same, no correction / one crest / five crests | rms error 3.7 / 6.6 / 1.3 dB from 3.4 to 20 kHz | **C**, patent agrees in words |
| Same, five crests | 17 mm tall at the inside. One crest would be 86 mm and double the front length | **C**. Patent prints "195 %" and later "95 %" for that one crest; 95 % extra fits |
| **Exponential horn**, inlet 35.5 mm wide at 18.5 degrees, outlet 375 mm at 60 degrees, 362 mm long, 5 mm gap, 9 fronts | Uncorrected: 15 dB difference at 10 kHz. Corrected: within 1 dB to 20 kHz. High-pass -6 dB at 220 Hz | **V**, not rerun here |
| **Flat to cylinder**, `z = w + e^(bw) / b`, half inlet `b0`, half angle `theta`, `b = theta / b0` | Largest wall stretch `1 / cos(theta/2)`: 1.064 at 80 degrees, 1.103 at 100, 1.414 at 180. Steepest crest slope `theta / 2` | **C** |
| Same, 36 mm in, half angle 40, outlet radius 110 mm | Two exact quantities: 0.00 dB. Six crests: 2.0 dB or less | **C** |

One slip in the patent: it says that at 3.4 kHz "the wavelength is equal to the duct width". For 50 mm it is the **half** wavelength.

## 5. Knobs and working ranges

| Knob | Range | Why | Source |
|---|---|---|---|
| Gap | 2 to 15 mm, better 5 to 12, about 7. **Where there are ripples: 5.4 mm or less for 16 kHz, and a ripple length of at least 5 to 7 gaps** ([KH-065](../../../knowledge/claims/KH-065_thick_gap_shortens_ripple_path.md)) | Below half a wavelength at the top: 8.5 mm for 20 kHz, 10.7 for 16 kHz. The patent notes ripple from a quarter wavelength on | **V, C** |
| Crests along the path | About one per 1 to 2 wavelengths at the top frequency | 29 mm pitch gave 1.3 dB to 20 kHz, 19 mm gave 0.8 | **C** |
| Crest shape | Straight flanks with rounded tops, 5 mm radius in the patent | A crest top adds no path, so keep it under half a wavelength long | **V** |
| Spacing | Uneven spacing is allowed and worth trying | Even spacing gave a 10 dB spike in the 180 degree case | **V, I** |
| Wall slope | 20 degrees at 80 degrees coverage, 25 at 100, 45 at 180, for a gentle horn | Shorter devices need more | **C** |
| Thickness change along a front | 6 % at 80, 10 % at 100, 41 % at 180 | Follows the stretch | **C** |
| Plate thickness | 1.5 mm or more for our mesher | Tapered ends, or the blocked area reflects | **I** |

## 6. Weak points

- **One plane only.** A flat 165 mm tall front is 36 degrees high at 4 kHz, 11 at 12.7 and 9 at 16. **C** Good for an array, wrong for our one-constant-angle rule. A single box needs the fan of Fig. 11, with a second path debt in V. Its ring-shaped front is only nearly 1P; the patent calls the error small at limited angles. **V**
- **It trusts its input.** It keeps the front it is given. A driver exit that is not flat and even goes straight through. Real 1.4-inch exits stop being flat pistons near 13 to 14 kHz ([KH-017](../../../knowledge/claims/KH-017_driver_exit_not_piston_above_transition.md)).
- **Wall losses.** Small at 5 mm and above, serious at 1 to 2 mm (check 12). They grow with path length and with the root of frequency. In resonant slits, losses can dominate the result (Moleron, Daraio). **V** (abstract)
- **Air distortion.** A slowly growing passage keeps the level high for longer. At 140 dB, 100 mm of straight channel at 10 kHz adds about 2 % second harmonic; at 120 dB, 0.2 %. **C** Meyer's patent limits such channels to about three wavelengths at the top frequency for this reason. **V**
- **Cost.** "Extended high frequency control" but "higher manufacturing costs" (Institute of Acoustics report on the 2024 talk). **V**
- **Equal paths are not enough.** The Umea group notes that equal path lengths do not by themselves prevent resonances inside a phase plug. **V** That is why the area condition is there.
- **The mouth is still a mouth.** Where the front leaves the last wall it diffracts as before.

## 7. How others solved the same problem

| Design | Idea | What it leaves open |
|---|---|---|
| Slant plates, obstacles (Kock and Harvey, 1949) | Longer path or slower sound behind the horn | Reflections, one plane. **U**, abstract not reached |
| US5163167A Heil, L-Acoustics, 1992 | Thin sheet passage, equal **shortest** paths. Says it improves with frequency, "particularly" below 15 cm wavelength | A ray rule. No area condition, so standing waves lower down |
| US6668969B2 Meyer | Separate equal tubes, kept short | Discrete outlets |
| US7278513B2 Harman | Plates inside the horn, also "folded or saw-toothed" | Paths only |
| **FR2890481A1 Weyant, 2005** | One thin undivided passage between two shells with a **dune-shaped bump** that gives unequal paths | The closest older idea. GP's Fig. 3b and our check 3 show the weakness of one tall bump |
| US8761425B2, US8588450B2 Bosch / EV | Equal paths **and** equal expansion in every cell | Separate cells, so steps between them |
| US9571923B2 Harman | Split a channel in two whenever it gets wider than half a wavelength. Aims for front errors under a quarter wavelength | Paths and area by cell |
| **US10382860B2 Harman** | Smooth undulating shells, equal paths "in a plurality of planes", ring to slot | Very close to the Celestion waveshaper. The parts read do not tie the crests to the fronts |
| **US11626098B2 GP Acoustics** | Many crests **along the fronts**, path and area corrected together | One plane, cost |
| US20260149917A1 Harman | Convex front at the driver exit | See 3.4 |

Read level: excerpts, except the GP patent (full) and the 2026 Harman application (text up to its area equations, and all plots).

## 8. The same idea in other fields

- **Microwave geodesic lenses are the same device.** Rinehart (1948) bent two parallel plates into a dome so that path length did the work of a lens material. Newer ones **fold** the profile to make it flat: KTH, Ericsson and ESA built one for 56 to 62 GHz with a plate gap of 0.8 mm. **V** They report of an earlier folded lens that rounding the folds cuts reflections at the price of some path error, and that folding saved 40 % of the height. **V** This is an independent, built and measured proof of the principle, in radio.
- **Transformation optics** turns "bend the space" into a recipe. Bend a duct and the needed speed ratio is outer radius over own radius, which is exactly the corner stretch above. **C, I**
- **Curved thin shells** steer bending waves the same way, shown on 3D-printed parts (Mazzotti and others, 2022). **V**
- **Coiled-space metamaterials** also lengthen paths, but strongly, through narrow zigzags near resonance. They are narrowband and lossy. Lensguide needs only 6 to 41 % extra path by our numbers, which is why it stays broadband. **I**
- **Shape optimization with an adjoint** (Berggren and others, 2024) designed phase plug channels with wall losses included. It is the general tool; metric loops are the cheap one. **V**

## 9. How practitioners judge such parts

- Evenness of level **across the outlet** of the part itself, before any horn is added: even push in, plain load out, loudest minus quietest point from 1 to 20 kHz (MacDonald, dissertation p. 85). **V**
- Front error under a quarter wavelength at the top frequency (Harman US9571923B2, citing the L-Acoustics array criteria). **V**
- Then beam against frequency, and response at every angle inside the coverage.
- **No independent listening or measurement of Lensguide was found.** Forum talk on fins and curved-front plugs in horns is thin and mixed: one builder reports that a gap did more than the fins, another that the exit front matters only near wavelengths the size of the throat. **U** (search excerpts only; the forum blocks automated reading)

## 10. Corrections to the launch brief

The owner's brief was a good map. These points changed after reading the sources.

| Brief said | Found |
|---|---|
| Lensguide is one internal structure | Two devices share the name: the shell and the plate stack |
| GB2588142, 2021 | Filed 2019-10-09, published 2021-04-21, granted 2023-05-31 |
| EP3806086A1 is the European counterpart | Right, and not granted yet: intention to grant 2026-12-04 |
| The 2023 AES paper cites the patent | The quoted wording is in the abstract of the **2022** paper. The 2023 abstract cites it too, read 2026-12-31 |
| "Metric based development" covers triangular and sinusoidal corrugations | That sentence belongs to MacDonald's **thesis** (Salford, 2022). The paper is a separate conference item, DOI 10.25144/14152 |
| Lensguide keeps 1P where horns cannot | True inside the thin channels. Outside them the wave is an ordinary one |
| It "breaks" the trade between directivity and response | Celestion's claim, no data published. The physics supports it for one plane |
| Planar eXit is a patented parallel development | Celestion says patented. No separate filing found. The shell looks like this family's Fig. 5 and 7 (inferred) |
| Search term "mode-matching and edge-diffraction models" | That phrase is audioXpress describing the industry in general, not Lensguide |

## 11. Not settled

- Does anything of this survive a real driver above 13 kHz? Needs a measured exit front.
- How much do plate edges, print roughness and joints cost? Not in any source found.
- Can one insert serve H and V with different path debts? Drawn in the patent, no data.
- Full texts of the 2022 and 2024 papers. The dissertation and the 2023 paper have been read. If the owner can download the others, put them in `scratch/papers/`, which git ignores, and raise the read level in [sources.yaml](../../../knowledge/sources.yaml).

## 12. Sources

Read level and hashes are in [sources.yaml](../../../knowledge/sources.yaml). All opened 2026-12-30.

| Source | Read | URL |
|---|---|---|
| Oclee-Brown, Dodd, *Acoustic waveguides*, US11626098B2 | Full, with drawings | https://patents.google.com/patent/US11626098B2/en |
| Same, EP3806086A1, legal events | Status | https://patents.google.com/patent/EP3806086A1/en |
| Putland, *Modeling of Horns and Enclosures for Loudspeakers*, PhD, Queensland | Chapters 4 and 5 | https://hal.archives-ouvertes.fr/tel-01546159/document |
| Celestion, Lensguide at ISE 2026 | Full | https://celestion.com/our-news/celestion-unveils-patented-lensguide-technology-at-ise-2026/ |
| Celestion, LensGuide at InfoComm 2026 | Full | https://celestion.com/our-news/celestion-to-showcase-breakthrough-lensguide-technology-at-infocomm-2026/ |
| audioXpress, February 2026, with booth photos | Full | https://audioxpress.com/news/celestion-unveils-next-generation-waveguide-innovation-with-patented-lensguide-technology |
| audioXpress, June 2026, PXT6000 | Full | https://audioxpress.com/news/celestion-unveils-latest-speaker-waveshaper-technology-breakthroughs |
| MacDonald, Oclee-Brown, Hargreaves, Reproduced Sound 2022 | Abstract | https://doi.org/10.25144/14152 |
| MacDonald and others, Reproduced Sound 2024 | Title; report below | https://doi.org/10.25144/24004 |
| Institute of Acoustics, Reproduced Sound 2024 report | Section | https://www.ioa.org.uk/bulletins/2025-march-april-acoustics-bulletin/reproduced-sound-2024 |
| MacDonald and others, AES 155, No. 146, 2023 | **Full**, owner-supplied PDF | https://aes.org/publications/elibrary-page/?id=22300 |
| Dodd, Oclee-Brown, AES 153, Express Paper 14, 2022 | Search excerpt | https://aes.org/publications/elibrary-page/?id=21894 |
| MacDonald, dissertation, Salford 2022 | **Full**, owner-supplied PDF | https://salford-repository.worktribe.com/output/1319650/metric-based-optimisation-of-acoustic-lenses-and-waveguides |
| Voishvillo, Thony, US20260149917A1 | Text up to the area equations, all plots | https://patents.google.com/patent/US20260149917A1/en |
| GP Acoustics, *Compression drivers*, US20250168563A1 | Abstract and part | https://patents.google.com/patent/US20250168563A1/en |
| Heil, US5163167A | Excerpts | https://patents.google.com/patent/US5163167A/en |
| Weyant, FR2890481A1 | Excerpts | https://patents.google.com/patent/FR2890481A1/en |
| Spillmann and others, US10382860B2 | Excerpts | https://patents.google.com/patent/US10382860B2/en |
| Spillmann, Riemersma, US9571923B2 | Excerpts | https://patents.google.com/patent/US9571923B2/en |
| Brawley, US7278513B2 | Excerpts | https://patents.google.com/patent/US7278513B2/en |
| Bosch, US8761425B2 and US8588450B2 | Excerpts | https://patents.google.com/patent/US8761425B2/en |
| Meyer, US6668969B2 | Excerpts | https://patents.google.com/patent/US6668969B2/en |
| Castillo-Tapia and others, stacked modulated geodesic lens, IEEE TAP 2022 | Sections | https://intra.kth.se/polopoly_fs/1.1201662.1666597712!/Geodesic_Lens_Array_TAP_FINAL.pdf |
| Mazzotti and others, geodesic lenses for elastic waves, 2022 | Sections | https://arxiv.org/pdf/2203.08266 |
| Berggren and others, *A better compression driver?*, 2024 | Sections | https://arxiv.org/pdf/2403.17963 |
| Moleron, Serra-Garcia, Daraio, 2015 | Abstract | https://arxiv.org/pdf/1511.05594 |

**Refused automated reading, so not read:** AES library, Salford repository (the dissertation came from the owner), ResearchGate, Institute of Acoustics paper pages (login), Southampton repository (Oclee-Brown's thesis), diyAudio (browser check).
