> **Raw research, saved word for word** as the research agent delivered it on 2026-12-27. Not edited. What our own solves say about it, with corrections, is in
> [the evidence folder](../../evidence/one_surface_2026-12-27/README.md); the short version to work from is the [woofer waveguide card](../../knowledge/typologies/woofer_waveguide.md).

# Woofer-area waveguide: starting points, sizing and rules

2026-12-27. Read-only research. No solves were run.

**Labels.** [measured] maker or lab data. [calculated] my arithmetic. [paper], [patent], [maker's claim]. [testimony] forum or practitioner opinion. [solved] this repo's simulation. [inferred] my own reasoning. Chart values are read by eye, about ±10 %.

**Words.** H is horizontal, set by the left and right walls. V is vertical, set by the top and bottom walls. "Beam" is the full angle between the -6 dB points.

## 1. Conclusion first

- **Worth testing, but only sideways, and only if the guide uses nearly the full front width.**
- The gap is real. Five 12-inch speakers with plain fronts 369-406 mm wide are 98-121 degrees wide at 800 Hz. The horn is 77. [measured]
- Guides do narrow a 12-inch. The closest pair shares maker, 406 mm box and 2 kHz crossover. The guide took H from about 115 to 88 degrees at 800 Hz, and from about 120 to 62 at 1 kHz. [measured; the woofers may differ]
- **Size:** the usual rule asks for a 400-437 mm mouth. Start at 466 mm, equal to the horn mouth. Side walls 35 degrees off axis, about 90 mm deep, edge radius about 52 mm. [calculated, inferred]
- **Leave out the top wall.** It pushes the woofer away from the horn. Two JBL stacked speakers with four-sided guides, crossed at 850 Hz, fall to 36-42 degrees V near crossover. [measured]
- Best case, the level mismatch 38 degrees off axis drops from about 2.3-3.6 dB to 0-1.5 dB. [calculated]
- **Biggest risk:** every measured guide I found is four-sided, and the one whose depth I could judge is about 200 mm deep. I found no measurement of a shallow, side-only guide on an 8-15 inch cone.
- A plain flat front under the same horn must be the control. It may be good enough.

## 2. Starting parameters (825 Hz, 12-inch, 77 degrees H)

Names are plain descriptions, not config keys.

| Parameter | Start | Range | Rule and scaling | Source | Label |
|---|---|---|---|---|---|
| Guide mouth width | 466 mm | 400-500 | W = 25,000/(0.9·B·f). Halve f or B, double W. Not set by cone size. Capped by cabinet width | Keele patent | [patent]; matching the horn mouth is [inferred] |
| Top wall | none | none | Any height here adds spacing | JBL PD6212 | [measured] |
| Bottom wall | none | none, or same angle as sides | Does not add spacing | none found | [inferred] |
| Side wall angle off axis | 35° | 30-45° | 0.45 x H coverage | Keele patent | [patent] |
| Depth | 93 mm | 0-120 | Formula 3.4. Grows with mouth, shrinks with bigger cones and wider coverage | geometry | [calculated] |
| Opening at cone | 283 mm (check drawing) | 275-300 | Follows the driver. 15-inch: about 355 mm, check. No step or pocket | audiohorn.net | [testimony] |
| Clearance over surround | 12 mm | 8-20 | Must exceed the driver's full mechanical travel | repo accepted 12.5 mm in one pose | [inferred] |
| Side lip radius | 52 mm | 25-80 | R ≥ c/(8f) | Linkwitz | [calculated] |
| Flat land outside the lip | 17 mm | 0-17 | At a 500 mm mouth the lip is the cabinet edge | repo plan | [inferred] |
| Centre spacing | 250 mm | 250-300 | Formula 3.5 | JBL 1983 | [calculated] |
| Crossover | 825 Hz, LR4 | 750-1000 | Above the mouth limit (708-774 Hz at 466 mm), below the cone limit (3.3) | rules below | [calculated] |
| Horn lip over woofer | flush | 0-70 mm forward | See section 6, item 6 | repo | [solved] |

## 3. Sizing rules

### 3.1 What sets the woofer's beam

Textbook disc in an endless wall: B = 2·asin(0.705·c/(D·f)). D in m, f in Hz, c = 343 m/s.
**Example:** D = 0.26, f = 825 gives 1.13. Above 1 means the level never falls 6 dB, even at 90 degrees. This cone alone reaches 77 degrees only at 1494 Hz.

| Hz | 260 mm disc [calculated] | 330 mm disc [calculated] | Five plain 12-inch boxes, H [measured] |
|---|---|---|---|
| 600 | never | never | 117-125 (at 630 Hz) |
| 800 | never | 133 | 98-121 |
| 1000 | 137 | 94 | 85-120 |
| 1200 | 102 | 75 | 77-111 (at 1250 Hz) |

- Real boxes are narrower than the disc at 600-800 Hz because the front is finite and its edges re-radiate.
- Three lab tests of 12-inch drivers on small baffles predict about 101 degrees at 825 Hz. [measured, scaled]
- Edge narrowing should peak where the front is about one wavelength wide: 416 mm at 825 Hz. A 500 mm flat front would peak near 690 Hz, then widen again. [inferred] Only two of the five sheets show this dip, so the rule is weak.
- JBL found a 15-inch an "even match for a 100° by 100° horn" at 1 kHz. [paper, 1983]
- Disagreement: one educator puts a front-loaded 12-inch at about 90 degrees at 500-800 Hz. [testimony] The five sheets do not support that.

### 3.2 Mouth width

W = 25,000/(0.9·B·f) [patent], or W = 25,400/(B·f) [audioXpress]. W in m, B in degrees, f in Hz. Both are empirical. They assume walls in that plane near 0.9·B.
**Example:** 77 degrees at 825 Hz gives 437 mm or 400 mm.

**Reliability.** For a 406 mm mouth the second form predicts 125/99/78/63 degrees at 500/630/800/1000 Hz. Two 12-inch guide speakers show 120-128/97-105/75-88/62-63. [measured] For a 629 mm mouth it predicts 101 degrees at 400 Hz. The sheet states 100.

Mouth width in mm, first form (multiply by 0.91 for the second):

| H coverage | 600 Hz | 700 | 825 | 1000 | 1200 |
|---|---|---|---|---|---|
| 60° | 772 | 661 | 561 | 463 | 386 |
| 77° | 601 | 515 | 437 | 361 | 301 |
| 90° | 514 | 441 | 374 | 309 | 257 |

A 500 mm front holds 77 degrees down to 660-720 Hz, 90 degrees to 565-620 Hz, and 60 degrees only to 850-930 Hz. [calculated]

### 3.3 Upper limit from the cone

Walls cannot widen a cone that already beams: f_high = 0.705·c/(D·sin(B/2)). For 77 degrees that is 1494 Hz (260 mm) or 1177 Hz (330 mm). [calculated] Most of the plain 12-inch boxes reach 77 degrees at about 1.25-1.6 kHz. [measured] A bigger cone needs less guide and leaves a smaller window.

### 3.4 Wall angle and depth

- Angle off axis φ = 0.45·B = 35 degrees. [patent]
- Why it matters: two Community guides sold as 60 and 90 degrees narrow to 40 and 47. JBL's 600 mm, 90-degree guide holds H at 88-110 from 500 Hz to 2 kHz. [measured] I blame steep walls. [inferred]
- Depth with a rolled lip: L = [(W - Dt)/2 - R·cosφ]/tanφ + R·(1 - sinφ). Dt is the opening, R the lip radius. Geometry only. [calculated]
- **Example:** W 466, Dt 283, R 52 gives 93 mm. A 437 mm mouth gives 72 mm, a 500 mm mouth 118 mm. A 15-inch with a 355 mm opening and 500 mm mouth gives 65 mm.
- Very shallow guides (20-80 mm): no large-cone measurement found, and no published minimum depth. Below about 50 mm (1/8 wavelength) expect little more than a flat front. [inferred]
- KEF puts a "shallow waveguide" round a small coaxial driver to shadow the cabinet edge, but shows only tweeter data. [maker's claim]

### 3.5 Vertical

Two equal in-phase sources: V beam = 2·asin(c/(3·d·f)), d in m.
**Example** at 825 Hz: 250 mm spacing gives 67 degrees, 300 mm gives 55. A guide 437 mm tall forces about 374 mm, which gives 43. [calculated]

- Check that fits: the JBL PD6212 spacing is about 470 mm, scaled from its drawing. The formula gives 33 degrees at 850 Hz. The two 850 Hz sheets show 36-42.
- Check that does not fit: JBL AM5212/95 shows 60-70 degrees where the formula gives about 30. Filter phase and lobe tilt also matter.
- I found no source saying a woofer guide helps V at crossover. The repo's woofer and horn are already roughly matched there. [solved]
- In a non-circular guide each plane follows its own mouth size. One EV horn holds H from 500 Hz but V only from 1.5 kHz. [maker's data, snippet only]

### 3.6 How far the match must hold

With LR4 the drivers differ by 80·log10(f/fc) dB. They stay within 14 dB from about 550 to 1250 Hz. Match the beams there. Over-narrowing higher up is mostly hidden. [calculated]

### 3.7 Side effects

- **Gain and ripple:** the matched pair shows 101 against 96 dB sensitivity, but ±5 against ±3.5 dB response. [measured] A shallow guide should lift the axis only about 1.5 dB near 800 Hz. [inferred]
- **Depth resonance:** c/(4L) gives 922 Hz for 93 mm. The open mouth lowers it, perhaps to about 450 Hz. [inferred, weak]
- **Timing:** a 93 mm recess is 0.27 ms, or 80 degrees of phase at 825 Hz. Refit the delay. [calculated]
- **Distortion and excursion:** no measurement found.

## 4. What real products and builds did

Maker charts read by eye unless marked. Beams are at 800 Hz / 1 kHz.

| Speaker (sheet date) | Cone | Guide mouth W x H x depth, mm | Crossover | H beam | V beam |
|---|---|---|---|---|---|
| JBL AM5212/95 | 12 | none, 369 front | 1.4 kHz | 121 / 107 | - / 94 |
| JBL AM7212/66 | 12 | none, 369 front | 1.6 kHz | 110 / 103 | not read |
| JBL AWC129 (2012) | 12 coax | none, 402 front | 1.5 kHz | 98 / 85 | same |
| Community R.5COAX99T (2006) | 12 coax | none, 406 front | 2 kHz | 115 / 120 | 105 / 95 |
| Community R.5COAX66 (2009) | 12 coax | none, 406 front | 2 kHz | 105 / 92 | 102 / 90 |
| Community R.5-99Z (2006) | 12 coax | 406 x 406, depth not given | 2 kHz | 88 / 62 | 88 / 62 |
| Community R.5-66MAX (2016) | 12 coax | 406 x 406 x about 200 (from cutaway) | 900 Hz | 75 / 63 | 76 / 64 |
| Community R1-66Z (2009) | 12 coax | 629 x 629, box 756 deep | 1.2 kHz | 50 / 42 | similar |
| JBL PD6212/95 | 12 stacked | 600 x 600, box 706 deep | 850 Hz | 97 / 100 | 40 / 42 |
| JBL PD6212/64 (2014) | 12 stacked | 600 x 600, box 706 deep | 850 Hz | 71 / 75 | 70 / 36 |
| JBL PD6212/66 | 12 stacked | 600 x 600, box 706 deep | 1.3 kHz | 72 / 63 | 62 / 55 |
| JBL 4430 (1983 paper) | 15 stacked | none | about 1 kHz | 100 / 75 | - / 32 |
| JBL M2 (2013) | 15 stacked | none; horn made wide instead, 120 x 100 [snippet] | 800 Hz | - | - |
| Altec 9864A | "16-inch" horn-loaded | cabinet 643 x 800 x 648 [snippet] | 1 kHz | 70 at 500 Hz [maker's claim] | 50 at 500 Hz [maker's claim] |

**DIY:** I found no build on an 8-15 inch cone with published before and after polars. A 2009 HTGuide thread only plans one. Its rule was cone area about equal to guide mouth area. [testimony] One diyAudio snippet reports an ultra-shallow printed guide on a compression driver measuring about 45 degrees where 90 was expected. [testimony, snippet only]

## 5. Alternatives compared

| Option | Benefit | Cost or limit | Source |
|---|---|---|---|
| Flat front, 370-406 mm | Simple, closest spacing | 98-121° at 800 Hz | five sheets [measured] |
| Flat front 500 mm or wider, big round edges | Control starts lower. Grimm LS1 off-axis power is 4-5 dB down at 500 Hz-1 kHz | A 77 x 53 horn needs about 10.5 dB. Too wide shifts narrowing too low | Grimm [measured], audiohorn.net [testimony] |
| Four-sided guide | Proven narrowing | V collapses when stacked | PD6212 [measured] |
| Side walls only | Keeps spacing | Unproven. Sound can leak up and down | [inferred] |
| Slot or aperture plate | Makes the woofer look narrower | That **widens** H, the wrong way here. Edge reflections can resonate | US9693141B2 [patent] |
| Slotted solid cover (JBL RBI) | Smooth wall for the treble, loads the cone | No pattern numbers | US7134523B2 [patent] |
| Phase plug | "Smoother transition" to the horn | Ring-shaped sources narrow sooner | PD6212 [maker's claim], EAW |
| Woofers either side of the horn | d&b Q7 holds 40° V to 400 Hz | Two drivers | d&b [maker's claim] |
| Two woofers side by side | Narrows H | "Excessively narrow" for two 15s in a wide horn | audiohorn.net [testimony] |
| Cardioid vents | Less rear output at low frequencies | Fades to the cone's own pattern higher up. No numbers given | Fulcrum [maker's claim, part snippet] |
| Cross at 1.2-1.4 kHz | Plain 12-inch is 77-111° there | V only 34° at 1.3 kHz with 300 mm spacing | sheets [measured], [calculated] |
| Let the horn widen near crossover | JBL M2 and QSC fit the horn to the woofer | Conflicts with the one-constant-angle rule | [maker's claim] |
| 15-inch cone | 94° at 1 kHz by itself | Spacing about 340 mm | [calculated], repo |

## 6. What can go wrong, and negative evidence

1. **Too narrow above crossover.** R.5-99Z drops to 47 degrees near 1.6 kHz. R.5-66MAX, crossed at 900 Hz, stays about 55-66 from 1 to 10 kHz. Cross low. [measured]
2. **V collapse** if the guide has a top wall (3.5).
3. **Ripple.** R.5-99Z peaks near 300 Hz and dips near 800 Hz. The maker's DSP flattens the later R.5-66MAX on axis.
4. **The match may not pay.** In this repo, improving the woofer match from 4.0 to 1.0 dB did not lower the speaker score below 1 kHz. [solved]
5. **Good speakers skip it.** JBL (4430, M2) and QSC match the horn to a plain woofer.
6. **The horn above may matter more.** The repo's 12-inch is 102-106 degrees H at 900 Hz under flush horns, but 141 under a horn set 70 mm forward. [solved] The horns differ too, so the cause is [inferred].
7. **The recess can hurt the horn.** JBL's patent says cones "form a recess" that upsets treble passing over it. Genelec's patent describes resonances in the space in front of hidden woofers. [patent]
8. **My comparison is imperfect.** Drivers differ, most examples are coaxial with a horn blocking the cone's centre, and charts are small.

## 7. What the repo already knows

| Fact | Path |
|---|---|
| Woofer-guide pilot declined on 12 December. Tools had no non-moving flare surface. Widening the surround fakes a bigger cone | /home/user/Hornfab/docs/evidence/campaign_rev6_2026-12-12/speaker/S5_woofer_waveguide_feasibility.md:8-28, 40-46 |
| 12-inch at 900 Hz: 102 H x 131 V, and 106 x 122 over 11 cases | /home/user/Hornfab/docs/evidence/queue_audit_2026-12-11/SENIOR_REVIEW_2026-12-11.md:16-19 and /home/user/Hornfab/docs/evidence/explorer_live_2026-12-08/AUDIT_RECHECK.md:45-48 |
| Solves before 14 December were flush only | /home/user/Hornfab/docs/evidence/installed_integration_2026-12-14/README.md:37 |
| 141 H under the forward horn (159-166). Better match, no better score (152). V roughly matched, mismatch is H (414-415). 10 mm more spacing costs about 0.3 dB (419) | /home/user/Hornfab/docs/evidence/reference_speaker_2026-12-14/DECISION_RECORD.md |
| 60 horns all met a 3 dB match. Only 2 held within 10 dB at ±25° V (unreviewed screen) | /home/user/Hornfab/docs/knowledge/claims/KH-046_home_crossover_match_vs_spacing_screen.md |
| The Keele rule is a heuristic, not a gate | /home/user/Hornfab/docs/knowledge/claims/KH-001_keele_mouth_heuristic.md |
| Three 12-inch lab tests | /home/user/Hornfab/docs/research/woofer_measurements_2026-12-08/TWELVE_INCH.md:13-17 |
| One-surface plan: woofer area is zone 4, horn lip must be the cabinet edge, 315 mm frame clashes with the horn lip | /home/user/Hornfab/docs/handoffs/one_surface_speaker_2026-12-27/03_PLAN.md:32, 36, 97 |

KH-050 and KH-051 (wall lead and pinch) come from compression-driver horns. Do not carry them over to a cone guide.

## 8. Open questions for simulation, ranked

Needs first: a separate non-moving flare surface with the cone area unchanged. The one-surface README (line 68) says AGENTS.md forbids a new solver or mesher. Report angle and wobble for H and V, 550-1250 Hz.

1. Does a side-only guide beat a flat front? Compare flat 420 and 500 mm with mouth 466, depth 93, same horn above. This is go or no-go.
2. How much depth is needed? Try 0, 30, 60, 93, 120 mm.
3. How much does the horn lip change the woofer beam, flush against 70 mm forward?
4. Mouth 437, 466, 500 mm, and lip radius 25, 52, 80 mm.
5. Wall angle 30, 35, 45 degrees. Watch 1-1.6 kHz for over-narrowing.
6. Does the guide still work at 250 mm spacing, with its top cut away for the horn?
7. Does a 15-inch need a guide at all?
8. Real cone shape against a flat disc, plus on-axis ripple and load.

## 9. Sources

Web pages came through a tool that returns extracts, so they are marked "read in part". Refused: Reddit (both addresses), diyAudio, Audio Science Review, AVS Forum, Erin's Audio Corner, Stereophile, AES library, gedlee.com, jblpro.com. Forum coverage is therefore thin.

- Community R.5-99Z sheet: https://tmppro.com/documents/42984.pdf (read in full)
- Community R.5COAX99T sheet: https://tmppro.com/documents/42292.pdf (read in full)
- Community R.5COAX66 sheet: https://www.fullcompass.com/common/files/14559-CommunityR5COAX66SpecsSheet.pdf (read in full)
- Community R.5-66MAX sheet: https://www.fullcompass.com/common/files/29062-CommunityR566MaxLoudspeakerSpecSheet.pdf (read in full)
- Community R1-66Z sheet: https://www.markertek.com/Attachments/Specifications/Community/R1-66Z-Specifications.pdf (read in full)
- Community R-Series brochure, cutaway: https://www.fullcompass.com/common/files/29064-CommunityRSeriesBrochure.pdf (read in part)
- JBL AWC129 sheet: https://www.fullcompass.com/common/files/16938-AWC129Datasheet.pdf (read in full)
- JBL PD6212/64 sheet: https://www.fullcompass.com/common/files/36543-PD621264SpecSheet.pdf (read in full)
- JBL PD6212/66 sheet: https://www.fullcompass.com/common/files/36542-PD621266SpecSheet.pdf (read in part)
- JBL PD6212/95 sheet: https://goknight.com/content/documentation/JBL_PD6212_95.v3.pdf (read in part)
- JBL AM5212/95 sheet: https://www.fullcompass.com/common/files/35945-AM521295SpecSheet.pdf (read in part)
- JBL AM7212/66 sheet: https://www.fullcompass.com/common/files/35852-JBLAM721266SpecSheet.pdf (read in part)
- Smith, Keele, Eargle, JAES 1983 (JBL 4430/4435): https://pispeakers.com/AES_v31_n6_p408.pdf (read in part)
- JBL M2 brochure: https://linkwitzlab.com/M2_Brochure_Jan2013.pdf (read in part)
- JBL M2 coverage data: https://spinorama.org/speakers/JBL%20M2/ErinsAudioCorner/index_eac.html (snippet only)
- Keele horn patent US4308932A: https://patents.google.com/patent/US4308932A/en (read in part)
- audioXpress, Understanding Horn Directivity Control: https://audioxpress.com/article/Understanding-Horn-Directivity-Control (read in part)
- Harman aperture patent US9693141B2: https://patents.google.com/patent/US9693141B2/en (read in part)
- JBL RBI patent US7134523B2: https://patents.google.com/patent/US7134523B2/en (read in part)
- Genelec patent US11026017B2: https://patents.google.com/patent/US11026017B2/en (read in part)
- EAW Technology Guide: https://eaw.com/wp-content/uploads/2020/12/Technology_Guide.pdf (read in part)
- QSC directivity-matched transition: https://blogs.qsc.com/live-sound/qsc-directivity-matched-transition-technology-explained/ (read in part)
- d&b Q7: https://www.dbaudio.com/global/en/products/heritage/q7/ (read in part)
- Fulcrum passive cardioid: https://www.fulcrum-acoustic.com/education/passive-cardioid-technology (read in part)
- Fulcrum, Inside Passive Cardioid: https://www.fulcrum-acoustic.com/wp-content/uploads/2019/10/6_Inside-Passive-Cardioid-Loudspeaker-Technology.pdf (snippet only)
- Grimm LS1 white paper: https://www.grimmaudio.com/wp-content/uploads/speakers.pdf (read in full)
- KEF Reference white paper: https://assets.kef.com/pdf_doc/REF/REF-White-Paper-201219-LR.pdf (read in part)
- Linkwitz, diffraction: https://www.linkwitzlab.com/diffraction.htm (read in part)
- Skogberg thesis on cabinet diffraction: https://www.linkwitzlab.com/Fitz/Loudspeaker%20Cabinet%20Diffraction.pdf (read in part)
- audiohorn.net, directivity match: https://audiohorn.net/sciences/directivity-match/ (read in part)
- audiohorn.net, medium waveguide: https://audiohorn.net/medium-waveguide/ (read in part)
- audiohorn.net, dual woofer: https://audiohorn.net/guide/dual-woofer-mtm/ (read in part)
- ProSoundWeb, Size Matters: https://www.prosoundweb.com/the-vault-size-matters/ (read in part)
- Altec 9864A manual: https://www.manualsdir.com/manuals/723402/altec-lansing-duplex-9864a.html (read in part)
- Altec 9864A dimensions: https://manualmachine.com/alteclansing/9864a/1492792-user-manual (snippet only)
- EV HP64M/HP640 horns: https://products.electrovoice.com/binary/HP64M_Horn_EDS.pdf (snippet only)
- HTGuide woofer-guide thread: https://htguide.com/forum/printthread.php?pp=50&t=33529 (read in part)
- diyAudio, Ultra Shallow Waveguides: https://www.diyaudio.com/community/threads/ultra-shallow-waveguides.306425/ (snippet only)
