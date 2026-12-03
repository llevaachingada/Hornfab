# Recovered prompts from the December 2 screenshots

Transcribed from nine images supplied by the owner; duplicated screens have been consolidated. Original wording, spelling and terminology are retained where legible. Line wrapping is normalized. Bracketed notes indicate missing/cropped material, not reconstructed original words. The second task's introductory text is not visible. The screenshots show prompts, not the results of those prompts.

## A. Original owner request (IMG_0023)

> I want you to think about our scoring and brief configuration etcetera and see if there are any ways that we can try to aggregate or simplify this or make it more flexible without rescoring things every time there is a someone else to change a parameter on what they're looking for should we try to consolidate all the different V version briefs into maybe a smaller group of them than rescore everything once ? I also want to make things adaptable and flexible for future briefs or scoring matrices is there a way that we can kind of universalize this as the scoring has developed across the project and is needed for different use cases I want you to look at our research basis and do outside web search on similar software or optimizer tools and look at white papers and see what we can do here to make this more universal and be able to compare stuff apples to apples better and also make sure our scoring is actually the best

[Bottom obscured by usage-limit panel; the last line may continue.]

## B. External literature/software research task (IMG_0015–17, IMG_0020–22)

This is an external literature/software research task (use WebSearch / web fetching; you may also skim C:/Users/hunte/Hrns/hornlab-search/docs/knowledge/README.md for context only). Read-only.

Context: we run a BEM-based loudspeaker horn / waveguide shape optimizer (families OSSE, R-OSSE, ICW, freeform; CMA-ES, CMA-ME quality-diversity, Bayesian optimization). Each solved design stores complex pressure polars (H/V and sometimes full sphere) vs frequency plus throat impedance. We score designs with a scalar objective J built from terms like: beamwidth corridor vs frequency, directivity index level/slope, polar smoothness / no multi-lobe, horn loading onset (Re(z/rho c)), off-axis cancellation near crossover, size penalty. Different users/use cases have different "briefs" (band, target coverage, crossover, size), and today changing a brief means re-scoring/re-searching. We want: (a) a universal, extensible scoring framework, (b) apples-to-apples comparison across briefs, (c) re-scoring without re-solving, (d) assurance our metrics are state of the art.

Research and report with citations/URLs (concise, <= 1500 words):

1. How similar tools define waveguide/horn quality metrics: ATH (Marcel Batik, at-horns) and its "directivity" targets; Earl Geddes' waveguide papers / polar map metrics; VituixCAD directivity/power response; Hornresp; AKABAK/ABEC; Klippel; CTA-2034-A / ANSI spinorama (listening window, early reflections, sound power, DI, PIR); Sean Olive's 2004 preference model (NBD, LFX, SM, PIR slope) and later work on predicting preference from spin data; Keele's constant directivity and beamwidth definitions (-6 dB); AES papers on waveguide optimization with BEM (e.g. "optimization of waveguides", Schuhmacher, Kolbrek "horn theory" and horn loading metrics, "Directivity optimization of loudspeaker waveguides" etc.); any published 'directivity smoothness' or 'polar map uniformity' metrics.
2. Multi-objective / preference methods that decouple solving from preference: storing a decomposed metric vector and articulating preferences a posteriori; achievement scalarizing functions / augmented Chebyshev with reference points (Wierzbicki); desirability functions (Derringer-Suich); MCDA (TOPSIS); Pareto archives; preference learning (BoTorch preferential BO / EUBO); multi-fidelity. Which of these suit "many briefs, one archive".
3. Normalization for apples-to-apples comparison across different targets: scoring as deviation from a target in perceptual units (dB, degrees, octaves), percentiles vs cohort, 'goal attainment' (Gembicki), utopia/nadir normalization.
4. Feature-store / re-scoring patterns in engineering design optimization (e.g. storing simulation outputs and computing objectives as views; surrogate-assisted rescoring).
5. A short recommended "state-of-the-art checklist" of metrics a horn objective should include, noting which are perceptually validated vs heuristic.

[Visible beginning of final line: “Return findings with URLs. Flag anything …”; remainder cropped.]

## C. Repository inventory task (IMG_0018–19)

[Opening cropped.]

1. Find every brief file (grep for 'brief' YAML files, e.g. examples/**/brief*.yaml, *.brief.yaml, briefs/ folders, docs/knowledge briefs). For each distinct brief give: path, name (Home700, Home400A, Home400B, HF16K, compact 80x50, ATH reference, etc.), objective_version it targets, the frequency band(s), target coverage angles / beamwidth corridor, DI targets, crossover frequency, size envelope / size policy fields, weights. Produce a compact table. Count how many briefs exist and how many are near-duplicates (differ only by band / angle / weight).
2. Objective version history: find docs describing objective versions v1..v11 (docs/knowledge, docs/plan, docs/research, ADRs). Summarise what changed per version and why (one line each) and which runs use which version (counts if a doc records them).
3. Research basis for the scoring terms: docs/knowledge/README.md and family cards, any research notes citing literature (Geddes, Olive/Toole, CTA-2034, Spinorama, directivity index, beamwidth, polar map smoothness, ATH/Batik, Keele, horn loading). List which terms are literature-grounded vs ad-hoc/empirical, with file refs.
4. The size policy (docs/knowledge/SIZE_POLICY.md) and how it interacts with scoring (penalty vs gate).
5. Any existing docs that already propose consolidating briefs, a canonical yardstick (e.g. "Home700 V11 canonical", "one common yardstick"), comparability problems ("not comparable across briefs"), or preference/MCDA ideas (augmented Chebyshev in docs/plan/HORN_EXPLORER_ADR_2026-12-01.md sections 10-11).
6. The owner's use cases: home living-room horn (700 Hz XO, 1.4in CD), HF16K, compact R-OSSE 80x50, multi-entry horns, system/woofer work. Where are they documented (docs/ACTIVE_STATE.md etc.)?

[End of visible task. Any subsequent instructions are unavailable.]

## Corrections for the replacement brief (not transcription)

- Do not assume all historical records have complex phase or a recoverable angular grid; inspect actual artifact capabilities.
- Treat the CTA-2034-B (2024) standard as the newer reference, with A as historical compatibility.
- dB, degrees, and octaves are interpretable engineering units, not intrinsically calibrated perceptual utilities.
- Verify the actual registered objective versions; the visible v1..v11 wording is historical scope, not a claim about current HEAD.
- The local December 2 Explorer ADR already documents a working feature extraction and preference layer. Investigate residual gaps instead of rebuilding it.
