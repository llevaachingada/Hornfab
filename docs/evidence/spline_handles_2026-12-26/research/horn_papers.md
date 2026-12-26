# horn_papers (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

Literature supports trying a smooth local refinement stage after the formula search. No horn paper I opened proves it improves an already well-converged horn. Starts were cones, straight blends, a pyramid or a generic design.

- **Number of controls:** the derivative-free horn studies I could open use 2-4 shape variables. Studies with 16-1,762 variables use gradients. Morgans' third spline control improved beamwidth smoothness only from 3.1% to 2.8%, with 100 solves instead of 50. Handle placement mattered more than count.
- **Stages:** coarse-then-fine beat fine-only in a structural study. The only two-stage 3-D horn example (COMSOL) used one frequency and changed the objective between stages.
- **Curvature or displacement:** the Umeå group combines them: displacement from a reference horn, with its second derivative as the variable. Pure angle variables swing everything downstream, which suits a frozen rim badly. My inference: keep host plus displacement, pin throat and rim, and scale or penalise handles by curvature.
- **Frequencies:** overfitting is documented. A phase plug optimised at 53 frequencies kept deep notches between them; 209 reduced but did not remove them. Morgans saw beamwidth droop above 9 kHz when scoring stopped at 10 kHz.

Two local facts matter most. The example horn 633722def7dc was solved at 24 frequencies ending at 8 kHz, so that run says nothing about 12.7 kHz. Its +3 mm bump improved J (1.989 to 1.953) but worsened wobble, and the study did not promote it. Use its parent 04d3561b8b20 as the control.

The candidate architecture is reasonable, but start with about 4-6 handles, probe them first, and score to at least 12.7 kHz.

## Report

# Lane F: published horn and waveguide shape optimization

**Access labels.** [PDF] = I read the relevant pages. [HTML] = read through the fetch tool's summarizer, so numbers are less certain. [ABS] = search-result abstract only. Downloaded PDFs are in `C:\Users\hunte\.claude\projects\C--Users-hunte-Hrns-hornlab-search\079327df-b351-41e6-bc67-0f9a84407bff\tool-results\`. I had no Python in this lane; everything is reading.

## 1. Source table

| Source | Parameterization, variables | Start | Optimizer, solves | Objective, band | Geometry | Failure modes / notes |
|---|---|---|---|---|---|---|
| Morgans thesis 2005, local text (stands in for the 2008 EGO paper) | Cubic spline, 2 or 3 controls; 4 variables with throat radius and length | Space-filling samples, no parent | Kriging/EGO: 50 solves (2 variables), 100 (3) | Beamwidth SD / mean, 3.1-10 kHz in 400 Hz steps | Axisymmetric | Multiple local minima; re-entrant flange; high-frequency droop; 60° missed with length and throat fixed |
| Kasolis 2012 [PDF](https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf) | Angles between segments; 16, 32, 64 | Not stated on the pages read | Gauss-Newton trust region, regularization stepped 1 to 1e-8 | Reflection; single frequencies, or 21 at 1/12 octave (466-1480 Hz) | Planar 2-D | 200 Hz design becomes resonator-like and poor off its design frequency |
| Noreland 2010 [PDF](https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf) | Second derivative of the distance from a conical reference horn; 231 | Conical reference | `lsqnonlin` with adjoint | Reflection; 31 frequencies at 1/12 octave, 1.6-9.05 kHz | Axisymmetric, built and measured | 0.2 mm errors: under 2% impedance effect to 6.5 kHz, up to 8% near 8 kHz |
| Schmidt 2016 [PDF](https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf) | Every surface node; 1,762 | Linear blend, circle to ellipse | Smoothed steepest descent, 1,789 steps, 57,248 CPU hours | Reflection only, pulse to about 9 kHz | 3-D quarter | Node clustering; horn grows longer unless the mouth is fixed |
| JAX-BEM 2026 [PDF](https://arxiv.org/pdf/2604.21431) | Spline controls on the axial profile; count not stated | Simple conical horn | L-BFGS; iterations not stated | 70x50°, 20 log frequencies, 4-18 kHz | 3-D quadrant, 948 elements | Out-of-coverage level rose at some frequencies; gradients not rigorously validated |
| COMSOL rectangular horn [PDF](https://doc.comsol.com/6.4/doc/com.comsol.help.models.aco.rectangular_horn_shape_optimization/models.aco.rectangular_horn_shape_optimization.pdf) | Stage 1 Bernstein scaling along z; stage 2 free-shape walls | Pyramid | MMA, 20-iteration limit | On-axis, then off-axis SPL, one frequency | 3-D | Stage 2 essentially rotated the horn |
| COMSOL axisymmetric horn [HTML](https://doc.comsol.com/6.4/doc/com.comsol.help.models.aco.horn_shape_optimization/horn_shape_optimization.html) | 8th-order Bernstein | Cone | MMA, 50-iteration limit | On-axis SPL at 5 kHz | Axisymmetric | About +1 dB on axis, deep nulls elsewhere |
| Öğüç, Okyar, Khajah 2026 [HTML](https://www.mdpi.com/2227-7390/14/13/2329) | 1 or 2 B-spline controls (2 or 4 variables) | Initial horn profile, or best sweep point | Parameter sweep, then Nelder-Mead | Reflection at one of 280-780 Hz | 2-D | Nelder-Mead from the initial horn stayed in its local basin |
| NURBS/PHT-spline 2022 [PDF](https://arxiv.org/pdf/2210.04480) | 1 or 2 control points (2 or 4 variables) | Straight flare | About 20-45 iterations | Reflection at one frequency | Planar 2-D | Solutions disagreed with references at 780 Hz |
| Sonavox US 12,581,231 [PDF](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12581231) | Cubic Bézier, 2 free nodes (4 variables) | Hand-set nodes | Nelder-Mead | Mean SPL at 0° and 45°, 2-20 kHz, 1/6 octave | Axisymmetric tweeter horn | One node finished on its lower bound |
| Bernland 2019 phase plug [PDF](https://people.cs.umu.se/martinb/downloads/Papers/BeWaBe19.pdf) | Level-set nodal values | Generic three-channel plug | Levenberg-Marquardt, 27-54 iterations; BFGS converged poorly | SPL, 53 then 209 frequencies, 0.625-10 kHz | Axisymmetric | Notches between design frequencies; odd shapes |
| Bokhari 2023 cabinet [HTML](https://pmc.ncbi.nlm.nih.gov/articles/PMC10692115/) | Material density on a 280x320 grid | Empty chamber | MMA with penalty continuation | Output power, 20-100 Hz | Hybrid 2-D/3-D | Narrow channels; starts near a local minimum for the lowest bands |

**Correction for the brief:** "PS-NM" means *parameter sweep* then Nelder-Mead, not particle swarm.

## 2. How many spline controls?

- **Published:** every derivative-free *horn* study I opened stays at 2-4 variables. Larger counts all rely on gradients.
- **Published:** Morgans at 260 mm length went from S = 3.1% (2 controls, 50 solves) to 2.8% (3 controls, 100 solves). He judged the geometry difference probably below production tolerance (`Morgans_2005_Thesis_ch5-8.txt:5857-5933`).
- **Published, placement beats count:** at 235 mm length and two variables each, one free point gave S = 9.1%, while two controls sliding on fixed lines gave 3.9% (same file, 5242-5243 and 5332-5340).
- **Published counter-view:** Kasolis says a handful of controls "somewhat defies the purpose" of shape optimization and can miss good shapes. That assumes cheap gradients. The same paper found 16, 32 and 64 segments gave nearly identical wide-band horns, so useful freedom saturated by 16.
- **Inference:** 8-12 residual handles under CMA-ES exceeds published horn precedent, though it matches HornFab's usual knob count. Start with about 4-6: two or three wall stations each for H and V. Add diagonal modes only if a probe shows an effect.

**Limit on wall handles.** With throat and length fixed, Morgans' spline horns settled at 47-50° and could not reach 60° (5332-5340, 5955-5960). Local handles may reduce wobble without being able to move the mean angle. Keep one or two global size or angle knobs available. This is axisymmetric evidence.

## 3. Few controls, then more?

- **Published, structural mechanics:** [Bandara et al.](https://ar5iv.labs.arxiv.org/html/1510.02719) [HTML] optimize a coarse control mesh and refine at each minimum. Progressive refinement gave the largest cost reduction; fine-only stuck in a poor local minimum. This is the closest precedent for improving a converged coarse design, but it is not acoustics.
- **Published, horns:** COMSOL's Bernstein-then-free-shape example is the only staged 3-D horn I found. The objective changed between stages, so its gain cannot be credited to added freedom.
- **Published:** Kasolis uses the same idea through regularization, starting strong and relaxing.
- **Published reasoning:** Noreland notes that small deviations have no first-order effect at an unconstrained optimum, but generally do when constraints are active. **Inference:** a formula optimum is optimal only inside its formula, so off-formula modes may still have a useful slope. Plus/minus probes of each mode test this cheaply.
- **Negative result across sources:** I found no controlled horn study of "converged formula horn, then local splines, scored on beam angle". The proof of concept would be new evidence, not a replication.

## 4. Curvature or displacement?

- **Published:** raw vertex displacement gives ragged shapes. Kasolis cites Bängtsson 2003 for this and names two causes: uneven sensitivity along the wall, and weak penalties on small ripples.
- **Published:** curvature variables do not forbid ripples; they make ripples expensive to reach. Bernland says the same of smoothing: it is a change of variables that acts as preconditioning, and the Tikhonov penalty is what regularizes.
- **Published:** in Kasolis' scheme, changing one angle rotates essentially all later segments. On a baked horn that would move the rim and roll (inference).
- **Published middle route:** Noreland uses displacement from a reference horn, with its second derivative as the variable. Schmidt pins throat and mouth edges to zero displacement.
- **Inference for the candidate architecture:** "exact host + smooth displacement field, zero = host" fits this practice. Three additions follow:
  1. Pin position and slope at the throat; pin the rim, or give it its own handle.
  2. Scale each handle by the curvature change it causes, not equal millimetres.
  3. Add a small bending penalty and relax it between stages.
- **Published warning:** splines alone do not guarantee a clean surface. JAX-BEM Fig. 5 shows a visibly scalloped, lobed rim, although our local report calls the termination smooth. Azimuth needs its own low-order limit.
- **Published warning:** remeshing at each design adds numerical noise that can disturb the optimizer (Kasolis p. 2). Keep grid topology fixed across edits.

## 5. Frequency sampling and overfitting

| Study | Density | Outcome |
|---|---|---|
| Bernland | 53 points over 4 octaves (about 13/octave), then 209 (about 52/octave); checked at 417 | Low-output notches between design points; weaker but present at 209. Matching an ideal curve beat maximizing SPL |
| NURBS/PHT, Figs 18 and 22 | 1 frequency | Read by eye: tuned at 280 Hz, 2 variables stay near or below 0.05 reflection above about 250 Hz; 4 variables give a deeper notch at 280 Hz but rise to 0.1-0.2 around 400-800 Hz |
| Kasolis | 21 points at 12/octave | Smooth, low reflection across the band |
| Noreland | 31 points at 12/octave | Computed reflection at or below 2% in band, except possibly at 1.6 kHz |
| Morgans | 400 Hz steps, 3.1-10 kHz | Beamwidth decays above 9 kHz; he advises scoring to the highest frequency of interest (4320-4325, 4468-4473) |

- Extending Morgans' score to 12 kHz reduced the droop, but S was 4.8% against 4.0% and the mean fell to 53° (4455-4465). That compares unconstrained with constrained runs, so it is not a clean trade-off measurement.
- Phase plugs resonate more sharply than open horns, so Bernland's density is a warning, not a requirement.
- **Measured locally:** the example horn's grid has 24 frequencies, 250-8000 Hz, about 5 per octave, with 7000 then 8000 Hz last.
- **Inference:** score to at least 12.7 kHz and preferably beyond it, use about 12 points per octave where wobble is judged, and re-solve finalists on shifted frequencies the optimizer never saw. More handles need more frequencies, not fewer.

## 6. Directivity against loading

- **Published:** Noreland (p. 3), citing Udawalpola & Berggren, says axisymmetric flare changes control directivity only at a serious transmission cost, and expects real 3-D shapes to be needed.
- **Inference:** report throat loading beside angle and wobble in the proof of concept.

## 7. Topology optimization

White's remark is consistent with the literature. [Yedeg 2016](https://webapps.cs.umu.se/uminf/reports/2016/012/part1.pdf) [PDF] says material-distribution methods tend to create thin and scattered structures in acoustic devices. Bokhari needed a filter plus penalty and got narrow channels. **Against:** Bernland argues that large freedom is what separates polishing an existing design from finding a new one, and Bokhari did produce working cabinets.

## 8. Local evidence that changes the plan

- **Measured, screen fidelity:** `C:\Users\hunte\Hrns\hornlab-search\docs\evidence\fold_study_2026-12-10\README.md:31,41`. Parent 04d3561b8b20: H 77.47° ± 1.77, V 50.84° ± 2.14, J 1.989. The V +3 mm child 633722def7dc: J 1.953, wobble worse, "no promotion". Its H and V means are not in that table.
- **Measured:** across five parents, 9 of 90 fixed bumps lowered J and 5 of 90 lowered worst wobble (line 37). None did so for this parent.
- **Measured, incomplete:** the G4 family added 8 smooth wall amplitudes to 13 body knobs. After 27 of 260 solves the untouched seed still led, 0.685 against 0.774 (`C:\Users\hunte\Hrns\hornlab-search\docs\evidence\campaign_rev6_2026-12-12\science\G4_WALL_SEGMENT.md:14-24`). Searching both groups together means it does not isolate the wall handles.
- **Probable error in our library:** `C:\Users\hunte\Hrns\hornlab-search\docs\research\typologies\RETURNED_LIP_CD_BACKBONE_WEB_REPORT_2026-11-25.md:23,130` credits Bängtsson 2003 with 8th-order Bernstein polynomials. That matches COMSOL's example; Noreland and Kasolis attribute second-derivative smoothing to Bängtsson. The original was not opened.

## 9. What this suggests for the proof of concept (inference)

1. Host: 04d3561b8b20 re-solved to at least 12.7 kHz, with 633722def7dc as a comparison arm.
2. Probe 4-6 pinned, curvature-scaled modes at plus and minus one step. Stop if none reduces H or V wobble.
3. Search only the responsive modes with body knobs frozen, then free one or two global knobs.
4. Run a matched-budget control that continues the formula search. Without it, any gain could simply be extra solves.
5. Judge on mean angle and wobble for H and V plus loading, using held-out frequencies.

## Key claims

- (measured) The example horn 633722def7dc was solved at 24 frequencies from 250 to 8000 Hz, so this run holds no evidence about holding the angle to 12.7 kHz.
  - C:\Users\hunte\Hrns\hornlab-search\runs\20261210T152135Z-screen-619e73\designs\633722def7dc\metrics.json:81-106,200 lists the grid; the last points are 7000 and 8000 Hz
- (measured) The +3 mm vertical bump that defines 633722def7dc improved legacy J from 1.989 to 1.953 but made W1 wobble worse than its parent 04d3561b8b20, and the study did not promote it.
  - C:\Users\hunte\Hrns\hornlab-search\docs\evidence\fold_study_2026-12-10\README.md:31 and :41; screen fidelity, single cohort
- (published) The derivative-free horn shape studies that could be opened use only 2-4 shape variables; the studies with 16 to 1,762 variables use gradients.
  - Morgans thesis ch.7 (2-4); https://www.mdpi.com/2227-7390/14/13/2329 (2 or 4); US 12,581,231 (4, Nelder-Mead); against Kasolis 2012 (16-64), Noreland 2010 (231), Schmidt 2016 (1,762). Smolen/Halley, Barbieri and Ummidivarapu could not be opened, so this is not exhaustive
- (published) In the one opened study that optimizes constant beamwidth directly with spline controls, going from 2 to 3 controls improved smoothness only from 3.1% to 2.8% while solves rose from 50 to 100.
  - C:\Users\hunte\Hrns\hornlab-search\docs\research\source_acquisition_2026-12-01\sources\Morgans_2005_Thesis_ch5-8.txt:5857-5933; axisymmetric, simulation only
- (published) With throat radius and length fixed, spline wall controls gave smooth beamwidth but could not reach the 60 degree target, settling at about 47-50 degrees. Local handles may fix wobble without being able to move the mean angle.
  - Morgans_2005_Thesis_ch5-8.txt:5332-5340 and 5955-5960; axisymmetric, so transfer to a 3-D horn is inferred
- (published) Optimizing at discrete frequencies can hide problems between them: a phase plug optimized at 53 log-spaced frequencies over 0.625-10 kHz kept low-output notches in between, reduced but still present with 209 frequencies.
  - Bernland, Wadbro, Berggren 2019, pp. B195-B196, Figs 5-6, checked at 417 points: https://people.cs.umu.se/martinb/downloads/Papers/BeWaBe19.pdf. Phase plugs resonate more sharply than open horns
- (published) Beamwidth drooped above 9 kHz when the objective stopped at 10 kHz, and Morgans advises scoring up to the highest frequency of interest.
  - Morgans_2005_Thesis_ch5-8.txt:4029, 4320-4325, 4455-4473
- (published) The Umea group's practice is displacement from a reference horn with the second derivative as the design variable, and in 3-D zero displacement at the throat and mouth edges. This supports a host-plus-displacement architecture with pinned ends and curvature-based scaling.
  - Noreland 2010 p.5: https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf; Schmidt 2016 p. B930 eq. 29: https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf. Applying it to record_body.py is inference
- (inferred) No opened horn paper shows local spline refinement improving an already converged formula horn on beam angle. The nearest precedent is a structural study where coarse-to-fine refinement beat both coarse-only and fine-only optimization.
  - Starts in section 1 of the report are cones, straight blends, a pyramid or generic designs; Bandara et al. https://ar5iv.labs.arxiv.org/html/1510.02719 (read through the fetch summarizer)
- (measured) HornFab's own closest test does not yet support wall handles: 8 smooth wall amplitudes searched with 13 body knobs left the untouched seed best after 27 of 260 solves (F 0.685 against 0.774).
  - C:\Users\hunte\Hrns\hornlab-search\docs\evidence\campaign_rev6_2026-12-12\science\G4_WALL_SEGMENT.md:14-24; incomplete, and it does not isolate the wall variables
- (published) Spline controls alone do not guarantee a clean 3-D surface: the JAX-BEM 70x50 degree result has a visibly scalloped rim and higher out-of-coverage level at some frequencies.
  - https://arxiv.org/pdf/2604.21431 p.4 Fig. 5 (shape judged by eye) and text of section 4.3; the number of control points is not stated

## Gaps

- Bangtsson 2003 not opened (publisher 403, Uppsala report link redirects to a general page). Its content here comes from Kasolis 2012 and Noreland 2010.
- Udawalpola and Berggren 2008 and the Udawalpola thesis not opened (403, 404, access denied). The directivity-against-efficiency finding rests on search abstracts and Noreland's description; variable count and frequencies are unknown.
- Smolen and Halley 2019/2020 not opened (AES 403). Only the abstract was seen; parameter count, optimizer and solve count are unknown. This is probably the closest industrial precedent and worth buying.
- Gu, You and Shen 2025 and 2026 (rectangular horns with constant H and V angles) not opened (cookie page, 403). Number of variables unknown; the most relevant missing directivity source.
- Andersen, Cutanda Henriquez, Aage and Kook 2022 not opened (file over the 10 MB fetch limit, Springer 503). Abstract only: spherical free-form deformation with Bernstein polynomials, comparing averaged, weighted and minimax multi-frequency objectives, gains between 1 and 5 kHz. No separate tweeter-waveguide paper by this group was found.
- Barbieri 2013, Ummidivarapu 2020, Wadbro and Berggren 2006 and Christiansen were seen only as abstracts, metadata or search summaries. The Morgans 2008 journal paper was replaced by the local thesis text.
- Oguc 2026, Bokhari 2023, Bandara 2015 and the COMSOL axisymmetric page were read through a summarizer. Two passes over Oguc gave inconsistent values for the 4-variable 400 Hz case, so no exact figure is quoted.
- CROWE_HV_AREA_ASPECT_RESEARCH_V2, its V2A addendum and docs/plan/HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md were searched for relevant lines, not read in full. docs/knowledge/SOURCES.md was not opened; matching entries were found in docs/knowledge/sources.yaml.
- The number of frequencies per octave needed for reliable beamwidth wobble on an open 3-D horn up to 12.7 kHz is unknown. The 12 per octave suggestion comes from reflection studies.
- Whether the G4 run was resumed past 27 solves was not established; the GEOMETRY_LOG search returned no G4 entry.
- The JW Sound Q&A was not looked up; its content is taken from the task brief.
