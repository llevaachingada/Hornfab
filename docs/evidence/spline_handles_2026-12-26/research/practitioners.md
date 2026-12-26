# practitioners (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

The talk is found, but the quoted Q&A is not verified. It is a University of Salford webinar by John White, 25 Nov 2026 (youtu.be/nOJUxqNPIAQ), with a second video titled as the final 2.5 minutes of Q&A (youtu.be/KI4gmCmdKXo). I could get no transcript of either. I found no written source for his ear-canal shape, its handle count, optimizer or solve count.

What is documented is his earlier Solana horn. It used a genetic algorithm on tagged Ath formula variables: 350 candidates for v1 and over 4,400 for v2. That is formula knobs, not lofts.

Published practice supports a few smooth curve handles: 4 variables (Krix/Adelaide, Sonavox) up to 13 (Samsung). Nothing I found shows the owner's exact idea, a converged formula horn improved by local spline handles against an equal-budget formula search. The nearest precedents are ATH Gen2 (R-OSSE body, cubic Bezier throat splice) and COMSOL's tweeter tutorial (bounded, filtered displacement from an initial design).

So the displacement-field idea is reasonable but unproven, and White is not a precedent for it: he described building the whole shape from lofts, not displacing a frozen host.

Two local facts matter more. The example horn 633722def7dc is not better than its parent on wobble: worst-plane wobble rose from 2.143 to 2.311 degrees. That evidence also stops at 8 kHz, so it says nothing about 12.7 kHz. Start the proof of concept from 04d3561b8b20 as well, solve to at least 12.7 kHz, and include a same-budget formula control.

## Report

# Lane H: JW Sound, practitioners and patents

Labels: **[measured]** = stored repo result (all simulation). **[published]** = a source I opened. **[snippet]** = seen only in a search-engine summary of a page I could not open, so weaker than published. **[inferred]** = my reading.

## 1. The talk

- [published] Title: "Accelerating Iterative Loudspeaker Design with Boundary Lab". Speaker John White, host Acoustics Innovation Institute, University of Salford, 25 Nov 2026. The abstract covers observation guiding geometry exploration and numerical optimization. The bio says his recent work uses topology optimization and evolutionary algorithms. https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/
- [published] Main video: https://youtu.be/nOJUxqNPIAQ. A second video, https://youtu.be/KI4gmCmdKXo, is titled "Final 2.5 minutes of Q&A from John White".
- **Not verified:** both YouTube pages returned only a title, and I got no captions. The quoted remarks (not topology optimization, jagged output, lofted sections, dragged handles) rest on the task text. A person should listen to the Q&A.
- The bio and the quote are compatible: he works with topology optimization, but says this shape did not come from it. [inferred]

## 2. What White has documented

| Item | Evidence | Label |
|---|---|---|
| Solana v1: basic GA, 350 candidates over 7 generations | `docs/research/typologies/solana_2026-11-01/Solana_DIY_Guide_layout.txt:25-32` | published (author) |
| Solana v2: more advanced GA, over 4,400 unique shapes | same lines | published (author) |
| v2 took 5 days and 12 runs; winner was run Lambda, generation 30, individual 7, score 39.93 on a 0-100 scale | diyAudio Solana thread 439795 | snippet |
| Genes are any tagged variable in an Ath script; SBX crossover from elite parents, plus mutation with "drift" against stagnation | same thread | snippet |
| About 70 s per solve at 3,000-4,000 elements | same thread | snippet |
| The GA grew larger diagonal "knuckles", so ports and drivers moved to the diagonals | same thread | snippet |

- The final Solana geometry is an OS-SE formula with superformula and morph (`docs/research/typologies/SOLANA_WAVEGUIDE_2026-11-01.md:19-38`). Which values were genes is unknown.
- **Boundary Lab shows no optimizer.** The README, release titles and notes, docs folder listing and the first page of pull requests (#75-#99) mention none. A third-party evaluation calls it an analysis tool with no candidate generation, sweep or ranking (https://github.com/timini/horn-simulation/issues/78). Shape generation is delegated to Ath4. His loft optimizer, if separate, was not found in public.
- [snippet] A Boundary Lab thread page mentions spline curves exported to Fusion 360 and auto-lofted. The author and tool were not identifiable, so do not attribute this to White.

**Consequence [inferred]:** as quoted, White's loft builds the *whole* shape from sections and guide lines. The candidate architecture moves a *frozen host*. His remark supports smooth low-dimensional handles, not warm-start displacement.

## 3. Curve-handle precedents

| Source | Handles | Optimizer and goal | Limits |
|---|---|---|---|
| Krix/Adelaide US20080059132A1 (2008) https://patents.google.com/patent/US20080059132A1/en | B-spline meridian, "four independent parameters" | EGO/Kriging on FEM or BEM; minimizes std(beamwidth)/mean(beamwidth) | Axisymmetric example. Says separate H and V parameterization is possible. |
| Samsung/Bezzola US11012773B2 (2021) https://patents.google.com/patent/US11012773B2/en | Cubic Beziers at V, H and 45 degrees; "up to 13 design parameters" | One routine for H and V together; smooth off-axis, wide coverage, 2-20 kHz | Shallow wide tweeter guide, not an 80x50 horn. Optimizer not named in the text read. |
| Sonavox US12581231B2 https://patents.google.com/patent/US12581231B2/en | Two middle Bezier nodes, 4 variables | Nelder-Mead chosen; maximizes SPL at 0 and 45 degrees, 2-20 kHz | Coaxial; not a constant-angle goal |
| Harman/Werner US8548184B2 (priority 2002) https://patents.google.com/patent/US8548184B2/en | Throat, mouth and 4 control curves (B-spline allowed), least-energy surface | None; construction only | The closest match to "sections plus guide lines" |
| JAX-BEM, Salford, arXiv 2604.21431 (2026) https://arxiv.org/html/2604.21431 | Spline control points, count not stated | L-BFGS with automatic gradients, 20 frequencies 4-18 kHz | Started from a plain cone; 948-element quadrant; about 100 GB memory; no printed validation |

- The Krix patent rejects gradients because remeshing makes them hard to compute. JAX-BEM shows they are now possible, at high memory cost.
- The Krix objective measures smoothness only and does not hold a target angle. It must not replace the owner's rule of one angle per plane plus wobble.
- In JAX-BEM the smooth edge termination contributed most of the gain. R-OSSE already has a rolled mouth, so that gain is probably already taken here. [inferred]
- [snippet] Morgans' thesis reports an optimum within 50 function evaluations. The thesis page returned 403.
- Samsung and Sonavox are listed as active. I did not read the claims for legal scope.

## 4. Starting from an existing design

- **ATH Gen2 adapters. [published, local mirror]** mabat, 2026-02-25: control points of a throat curve are typed into Ath as `Throat.Ext.Ctrl`, with the split at x0 = 41 mm (`reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/source/page-1001.html:6246-6271`). [snippet] The original R-OSSE is cut near the throat and joined by a cubic Bezier; six numbers give three points. This is a real formula-plus-local-spline hybrid, but built as a driver adapter, not shown as an optimization gain.
- **COMSOL tweeter dome and waveguide tutorial. [published]** Starts from a traditional design, lets the boundary move with a filter radius and a displacement setting, uses a minimax objective and gradient optimization (MMA). It optimizes on few frequencies and checks on many (PDF pp. 4, 8, 9, 11-12). On-axis SPL ends within 3 dB. It is 2D axisymmetric and also reshapes the dome. https://www.comsol.com/model/download/1509221/models.opt.tweeter_shape_optimization.pdf
- **DTU, Nielsen thesis 2021. [published, abstract only]** Free-form deformation with element-quality constraints gives "smooth and uncomplicated designs", 90 Hz-10 kHz. It is a compact speaker with an acoustic lens, not a horn, and DTU-funded, not B&O or Dynaudio. https://backend.orbit.dtu.dk/ws/files/247994513/Thesis_Daniel_Gert_Nielsen.pdf
- **DTU, Andersen et al.** BEM with Bernstein deformation, comparing average and worst-case goals. Known here only through the repo's note (`docs/handoffs/HORNFAB_ASYMMETRIC_INTEGRATION_RESEARCH_ADDENDUM_2026-12-15.md:68`), because the PDF exceeded the fetch limit. Cabinets, not horns.
- **Purifi SPK16. [published, undated]** Optimizes waveguide and coherer together for constant DI from 1.5 to at least 18 kHz. Fast 2D optimization is corrected by 3D targets over a few rounds. Shows simulated and measured data. Parameter count and algorithm not given. The 2D shortcut does not transfer directly to an 80x50 horn. [inferred] https://purifi-audio.com/blog/tech-notes-1/spk16-reference-design-12
- **QSC.** [snippet] Smolen and Halley, JAES 68(12), 2020: CAD-parametrized 3D horn, FEA/BEM, scripted optimization, measured non-axisymmetric prototype. [published] The LEAF white paper says its horizontal flare used a variation of that method (p. 2). It also warns that uneven throat area acts like a low-pass filter, typically above 8-10 kHz (p. 3). That concerns narrow line-array channels; treat it as a reason to monitor area, not a limit for a 36 mm throat.

**Gap [unknown]:** no source found compares "formula optimum plus local handles" with "same extra solves on formula knobs".

## 5. Topology optimization

- [published] Christensen (audioXpress): a fuzzy density field gives no clear geometry, and results should be exported and re-simulated as solids. This supports the concern behind White's remark. He also shows a waveguide phase plug he says traditional methods would not have found. https://audioxpress.com/article/simulation-techniques-acoustic-topology-optimization-for-vibroacoustics-applications
- Bezzola's AES paper 19772 compares parameter, shape and topology optimization on a waveguide and two phase plugs [snippet; full text blocked]. It is the best single paper to obtain.

## 6. Evidence against the idea

1. **mabat, 2023-04-27:** R-OSSE already spans conical to exponential, and he believes an optimizer could reach any reasonable DI slope with it (`.../source/page-614.html:11160-11183`). Opinion, not a test.
2. **The repo's own local-edit test [measured].** `docs/evidence/fold_study_2026-12-10/README.md:37`: 5 of 90 fixed radial edits lowered worst-plane wobble, and none did on leaders A or B. These were single fixed doses, not an optimizer, so combinations remain untested.
3. **The example horn is not a wobble improvement [measured]** (`docs/evidence/fold_study_2026-12-10/audit.json:77-95, 893-911`; README line 41 says "no promotion"):

| | H angle / wobble | V angle / wobble | Worst wobble | J (v11) |
|---|---|---|---|---|
| Parent 04d3561b8b20 | 77.47 / 1.770 | 50.84 / 2.143 | 2.143 | 1.989 |
| 633722def7dc | 76.91 / 1.569 | 50.32 / 2.311 | 2.311 | 1.953 |

   Degrees; H over 900-8000 Hz, V over 1600-8000 Hz, screen fidelity. H improved, V got worse.
4. **Band [measured]:** that study solved 24 frequencies from 250 to 8000 Hz (README line 20). It cannot support any 12.7 kHz claim.
5. **Diagonal handles are risky [measured]:** on parent B, a 12 mm outward diagonal edit improved the 45-degree metric but raised V wobble from 1.96 to 6.84 degrees and J to 8.481 (README line 40).

## 7. Implications for the architecture [inferred]

- **Size:** 9-12 handles sits inside published practice. Samsung's three meridians (0, 45, 90 degrees) correspond to three even azimuth modes under quarter symmetry: constant, cos 2phi, cos 4phi. Three modes times three or four wall positions gives 9-12.
- **Keep the frozen host.** `record_body.py` already returns the exact host at zero edit (`hornlab_search/design/generators/record_body.py:157-159, 237-238`). Bounded, filtered displacement matches the COMSOL pattern.
- **Test the throat zone separately.** ATH Gen2 is the only formula-plus-spline precedent found, and it acts in the first 41 mm. The fold study's edit window began no earlier than 42 mm (README line 25), so it left that zone untouched.
- **Optimizer:** published low-dimensional work uses Kriging/EGO, Nelder-Mead or GA. White's 4,400 solves are not a budget to copy.
- **Required control:** the same number of extra solves on the original formula knobs from the same host. Without it a gain cannot be credited to the handles.
- **Start from both** 04d3561b8b20 and 633722def7dc. Optimize on few frequencies, verify on a dense set to at least 12.7 kHz, and report H and V angle and wobble separately.

## 8. Searched, nothing usable

- **JBL M2:** Sprinkle and Devantier are credited. Mix describes design intent (no straight lines, side knuckles for pattern near 10 kHz) but no optimizer or iteration count. Sprinkle's US9924249B2 describes no numerical optimization. "Thousands of iterations" is unsupported.
- **Genelec:** general optimization wording in search summaries only.
- **B&C, 18Sound, RCF, KEF, Dutch & Dutch, Klippel, B&O, Dynaudio, Fraunhofer:** no opened source describes spline or free-form waveguide optimization. The MacDonald/Oclee-Brown paper sits behind a login.
- **fluid, augerpro, DonVK, tmuikku, Ro808:** no relevant post retrieved. The searches were limited, so this is not proof of absence.

## Key claims

- (unknown) The talk is John White's University of Salford webinar of 25 Nov 2026, but the quoted Q&A remarks about lofted sections and dragged handles could not be verified.
  - https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/ gives date, host, bio and links to youtu.be/nOJUxqNPIAQ and youtu.be/KI4gmCmdKXo. Both YouTube pages returned titles only; no transcript obtained.
- (published) White's documented optimized horn, Solana, came from a genetic algorithm over 350 shapes (v1) and more than 4,400 shapes (v2), and its final geometry is an Ath formula shape, not a loft.
  - docs/research/typologies/solana_2026-11-01/Solana_DIY_Guide_layout.txt:25-32 (author guide) and docs/research/typologies/SOLANA_WAVEGUIDE_2026-11-01.md:19-38 (published Ath pins).
- (published) Published curve-handle waveguide optimizations use few variables: 4 (Krix/Adelaide, Sonavox) up to 13 (Samsung), so 9-12 handles is within practice.
  - https://patents.google.com/patent/US20080059132A1/en (four independent parameters, EGO/Kriging); https://patents.google.com/patent/US12581231B2/en (four Bezier variables, Nelder-Mead); https://patents.google.com/patent/US11012773B2/en ('up to 13 design parameters', meridians at V, H and 45 degrees).
- (measured) The example horn 633722def7dc is not a wobble improvement on its parent: worst-plane wobble rose from 2.143 to 2.311 degrees while J fell from 1.989 to 1.953.
  - docs/evidence/fold_study_2026-12-10/audit.json:77-95 (parent: H 77.47/1.770, V 50.84/2.143) and :893-911 (example: H 76.91/1.569, V 50.32/2.311); README.md:41 says no promotion.
- (measured) The evidence behind the example horn stops at 8 kHz and cannot support a 12.7 kHz claim.
  - docs/evidence/fold_study_2026-12-10/README.md:20 states 24 frequencies, 250-8000 Hz, screen fidelity.
- (measured) Simple fixed local edits rarely helped: 5 of 90 lowered worst-plane wobble, and none did on the leading parents A and B. Optimized combinations were not tested.
  - docs/evidence/fold_study_2026-12-10/README.md:25 (18 fixed radial arms per parent, not an optimizer) and :37 (counts).
- (published) A formula body with a local spline zone already exists in practice: ATH Gen2 adapters use throat control points with the split at x0 = 41 mm. They serve as driver adapters, with no optimization gain shown.
  - reference/ath_benchmark_2026-11-30/FORUM_2026-11-30/source/page-1001.html:6246-6271 (mabat, 2026-02-25). The detail that an R-OSSE is cut and joined by a cubic Bezier comes from a diyAudio search summary only.
- (published) The closest published pattern to a bounded displacement field on a finished design is COMSOL's tweeter tutorial: filtered boundary movement from an initial design, minimax objective, few optimization frequencies and a denser check. It is 2D axisymmetric.
  - https://www.comsol.com/model/download/1509221/models.opt.tweeter_shape_optimization.pdf, pp. 4, 8, 9, 11-12 (read as PDF pages).
- (unknown) No source found compares a converged formula horn plus local handles with the same number of extra solves on the formula knobs, so the proof of concept needs that control.
  - Negative result across the patents, papers, forum mirror and web searches in this lane; several key sources were blocked.
- (inferred) White's described method builds the whole shape from lofts, whereas the candidate architecture displaces a frozen host, so his result is not a precedent for warm-start refinement.
  - Task-supplied Q&A paraphrase compared with hornlab_search/design/generators/record_body.py:157-159 and 237-238 (zero edit reproduces the host).
- (measured) Diagonal handles need tight guarding: a 12 mm outward diagonal edit improved the 45-degree metric but raised vertical wobble from 1.96 to 6.84 degrees.
  - docs/evidence/fold_study_2026-12-10/README.md:40 (parent B, diagonal out12, J 8.481).

## Gaps

- No transcript of either Salford video. The Q&A wording, the ear-canal waveguide, its handle count, optimizer and solve count are unverified; someone should listen to youtu.be/KI4gmCmdKXo and the end of youtu.be/nOJUxqNPIAQ.
- diyAudio returned 403 to direct fetches. Boundary Lab, Solana and most ATH thread details marked snippet come from search summaries, not opened posts. The one locally mirrored Boundary Lab page (page 25) had no optimization content.
- Reddit is blocked to the search tool. Instagram and Facebook posts by JW Sound were not opened. No AudioScienceReview evidence surfaced.
- AES papers 19772 (Bezzola) and 21009 (Smolen/Halley), ResearchGate, the DTU landing page and the Adelaide library returned 403. The Andersen DTU manuscript exceeded the size limit, and the IOA MacDonald/Oclee-Brown paper needs a login.
- The figure of about 50 function evaluations for Morgans' horn optimization comes from a search summary only.
- Patents were read through a page-summarizing fetch tool; the last part of the Samsung, Krix and Harman/Sprinkle pages was not read. Patent claims were not reviewed for legal scope; Samsung US11012773B2 and Sonavox US12581231B2 are listed as active.
- The Krix patent summary lists five quantities (throat radius, length, mouth radius, x1, x2) but calls them four independent parameters; I did not resolve which is fixed or normalized.
- Which Solana values were optimized genes is unknown.
- Boundary Lab source code was not searched for a hidden optimizer; only the README, releases, docs listing, issues and the first page of pull requests were checked.
- No opened source on spline or free-form waveguide optimization was found for Genelec, B&C, 18Sound, RCF, KEF, Dutch & Dutch, Klippel, B&O, Dynaudio or Fraunhofer. The searches were limited, so this is not proof of absence.
- I did not check whether either example horn has a stored solve above 8 kHz.
