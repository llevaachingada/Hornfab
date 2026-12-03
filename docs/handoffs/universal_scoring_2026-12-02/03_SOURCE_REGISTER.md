# Starter literature and software evidence register

2026-12-02. These are source leads verified against publisher/official project pages and indexed abstracts in the external search pass. Full papers/paid standards were not independently read for this handoff; agents should retrieve the applicable full text, cite equations/pages and test transferability. Do not treat abstracts as verification of implementation formulas. Reuse existing local knowledge catalog, family cards and claim registry; check corrections and counterevidence. This list is a launch point, not an assertion that every method is appropriate.

## A. Horn and directivity research

| ID | Source | Relevance / caveat |
|---|---|---|
| A01 | [Batík, ATH technical site](https://at-horns.eu/) and [OSSE profile](https://at-horns.eu/osse.html) | Published geometry principles, not a universal objective. |
| A02 | [ATH Gen2](https://www.at-horns.eu/gen2.html) and [ATH CORE](https://www.at-horns.eu/core.html) | Reference designs, source and mounting assumptions, report directivity/loading together. Inspect simulation configuration before cross-validation. |
| A03 | [Geddes, Acoustic Waveguide Theory (1989), JAES](https://aes.org/publications/elibrary/elibrary-page/?id=6078) | Limits of plane-wave horn theory; waveguide design scope. |
| A04 | [Keele, What's So Sacred About Exponential Horns? (1975)](https://aes.org/publications/elibrary-page/?id=2394) and [author archive](https://dbkeele.com/technical-papers-2/) | Coverage control, midband narrowing and lobing, classic CD work. Do not apply aperture heuristic universally. |
| A05 | [Kolbrek, Horn Theory: An Introduction](https://www.grc.com/acoustics/An-Introduction-to-Horn-Theory.pdf) | Technical tutorial; source lead, not peer-reviewed proof of every assumption. Read relevant parts for impedance units and wavefront scope. |
| A06 | [Sridhar, Tylka & Choueiri, Generalized Metrics for Constant Directivity (2019)](https://3d3a.princeton.edu/publications/generalized-metrics-constant-directivity) | Key source: multiple CD metrics and comparisons, not a preference regression. Extract exact definitions and conditions. |
| A07 | [Same authors, Metrics for Constant Directivity (2016)](https://3d3a.princeton.edu/publications/metrics-constant-directivity) | Earlier development: contour Fourier analysis, spectral deviations, thresholding, DI standard deviation and polar correlation. Distinguish 2019 revisions. |
| A08 | [Princeton measured loudspeaker directivity survey/data](https://3d3a.princeton.edu/loudspeaker-directivity-ongoing-experimental-survey) | Independent measured impulse responses and metric tables; useful code reference, not a horn-only validation cohort. |
| A09 | [Xiao, Gu, Li & Yang, Shape Optimization of Waveguides for Improving the Directivity of Soft Dome Tweeters (2025), AES 10205](https://aes.org/publications/elibrary/elibrary-page/?id=22841) | Experimental modal/FEM optimization of off-axis spectral behavior. Read objective equations and compare actual constraints; dome results do not generalize directly to deep CD horns. |
| A10 | [Shape optimization of acoustic horns for improved directivity control and radiation efficiency based on the multimodal method (2021), JASA](https://pubmed.ncbi.nlm.nih.gov/33765791/) | Simultaneous efficiency and directivity trade-off; extract objective components, scaling and domain restrictions. |
| A11 | [Gu, You & Shen, Multimodal-based shape optimization of rectangular horns for improved radiation efficiency and directivity control (2025), JASA](https://pubmed.ncbi.nlm.nih.gov/40928147/) | Distinct directivity and efficiency terms; ablation of objective terms. |
| A12 | [Directivity of horns mounted in finite enclosures: A multimodal formulation (2024)](https://doi.org/10.1121/10.0025389) | Contrary evidence to pooling mounting conditions; enclosure changes directivity. |
| A13 | [Gu et al., Shape Optimization of Rectangular Horns for Directivity Control in Finite Enclosures (2026), JAES](https://aes.org/publications/elibrary/elibrary-page/?id=23139) | Explicit installed conditions and coupled modal/BEM method. |
| A14 | [Makarski, On the Velocity Distribution at the Interface of Horn Driver and Horn (2004)](https://aes.org/publications/elibrary/elibrary-page/?id=12743) and [higher-order modes companion](https://aes.org/publications/elibrary/elibrary-page/?id=12845) | Source-model applicability; ideal source is not real driver behavior. |
| A15 | [Di Cola & Doldi, Horn's Directivity Related to the Pressure Distribution at Their Mouth (2000)](https://aes.org/publications/elibrary/elibrary-page/?id=9124) and [directivity anomalies follow-up (2001)](https://aes.org/publications/elibrary/elibrary-page/?id=9893) | Mouth field magnitude/phase and radiation anomalies; potential diagnostic, not inferable from limited polars. |

## B. Measurement and loudspeaker software

| ID | Source | Relevance / caveat |
|---|---|---|
| B01 | [ANSI/CTA-2034-B (2024)](https://www.cta.tech/standards/ansicta-2034-b/) | Full residential speaker response/directivity/output measurement; verify licensed weighting clauses and A/B differences. |
| B02 | [IEC 60268-21:2018](https://webstore.iec.ch/en/publication/28687) | Broader acoustic output measurement terminology and conditions. |
| B03 | [AES56 polar radiation](https://aes.org/project-status/aes56-r/) and [AES-5id resolution](https://aes.org/publications/standards-store/?id=5) | Angular/frequency measurement documentation and resolution guidance; check current status. |
| B04 | [Olive, Multiple Regression Model for Predicting Loudspeaker Preference, Part II (2004)](https://aes.org/publications/elibrary/elibrary-page/?id=12847) | Empirical listening regression for full systems. Read Part I and later validation; do not transplant coefficients to horn-only response. |
| B05 | [Olive patent disclosure](https://uspto.report/patent/app/20050195982) | Detailed model definitions and sample-dependent performance; patent is not independent replication. |
| B06 | [Spinorama measurement guide](https://www.spinorama.org/docs/01_intro.html) | Secondary implementation reference and scope cautions; find exact calculation code for test oracle. |
| B07 | [Klippel NFS manual](https://docs.klippel.de/db-lab/latest/directivity-roomcorrection/nfs/nfs.html) | Coordinate/reference conventions and extrapolation to far field; distinguish radius-dependent outputs. |
| B08 | [VituixCAD 3 manual](https://kimmosaunisto.net/Software/VituixCAD/VituixCAD_help_30.html) and [v2 manual](https://kimmosaunisto.net/Software/VituixCAD/VituixCAD_help_20.html) | Spatial response and crossover workflow; check plane-based approximations vs full sphere and exact averaging methods. |
| B09 | [AKABAK official](https://randteam.de/AKABAK3/Index.html), [introduction](https://randteam.de/AKABAK3/AKABAK-Introduction.html) | Electro-mechano-acoustic subdomain modeling, radiation visualization; do not assume a universal quality scorer. |
| B10 | [Boundary Lab repo](https://github.com/JWSound/boundary-lab), [physical system model](https://github.com/JWSound/boundary-lab/blob/main/docs/Physical%20System%20Model.md), [model assumptions](https://github.com/JWSound/boundary-lab/blob/main/docs/Model%20Assumptions.md) | Explicit reusable complex transfer channels and input weights; cross-check current pinned fork and package identity. |
| B11 | Hornresp and ABEC documentation: locate authoritative versioned help files locally or from developer site; compare model/assumptions, impedance and radiation outputs. | Not independently retrieved in this pass. Do not fabricate exact feature claims. Also locate Floyd Toole primary listening/room research, Schuhmacher waveguide papers and AES75/IEC 60268-22 as needed. |

## C. Decision science and search

| ID | Source | Relevance / caveat |
|---|---|---|
| C01 | [Wierzbicki, A mathematical basis for satisficing decision making (1982)](https://doi.org/10.1016/0270-0255(82)90038-0) | Reference point achievement scalarization foundation. Existing Explorer's Chebyshev aligns; confirm exact variant and loss monotonicity. |
| C02 | [Fifty years of multi-objective optimization and decision-making (2025)](https://doi.org/10.1016/j.ejor.2025.06.012) | Survey of mathematical and evolutionary methods, useful bibliography for reference point and Pareto comparisons. |
| C03 | [Derringer & Suich, Simultaneous Optimization of Several Response Variables (1980)](https://doi.org/10.1080/00224065.1980.11980968), [NIST desirability](https://itl.nist.gov/div898/handbook/pri/section5/pri5522.htm) | Threshold-shaped desirability; zero collapse and subjective calibration. |
| C04 | [MathWorks goal attainment](https://www.mathworks.com/help/optim/ug/fgoalattain.html) | Practical attainment formulation; trace original Gembicki reference from bibliography. |
| C05 | [pymoo decision-making tutorial](https://pymoo.org/getting_started/part_3.html) | ASF implementation and normalization examples; not a reason to import another library. |
| C06 | [Resolving Rank Reversal in TOPSIS](https://doi.org/10.15388/24-infor576) and [MCDA taxonomy](https://doi.org/10.1016/j.omega.2020.102261) | Contrary evidence: cohort-dependent normalization can change ranks when alternatives are added; use fixed targets/tolerances. |
| C07 | [Hansen CMA-ES overview](https://www.cmapx.polytechnique.fr/~nikolaus.hansen/cmaesintro.html) | Rank invariance for strictly monotonic objective transforms, not for change in actual preferences/feasibility. |
| C08 | [Mouret & Clune, Illuminating search spaces by mapping elites (2015)](https://arxiv.org/abs/1504.04909) | MAP-Elites diversity and quality tradeoff; archive stores selected elites, not all samples. |
| C09 | [Fontaine et al., CMA-ME](https://arxiv.org/abs/1912.02400) and [Fontaine & Nikolaidis, CMA-MAE](https://arxiv.org/abs/2205.10752) | Quality-diversity methods; descriptor space/quality policy define retained designs. |
| C10 | [pyribs docs](https://docs.pyribs.org/en/stable/) and [CMA-MAE upgrade](https://docs.pyribs.org/en/latest/tutorials/cma_mae.html) | Implementation choices; use pinned version and existing HornFab integration. |
| C11 | [BoTorch multi-objective documentation](https://archive.botorch.org/docs/multi_objective) | qLogNEHVI, qLogNParEGO and associated APIs; validate installed version and objective parity. |
| C12 | [BoTorch BOPE / EUBO](https://botorch.org/docs/tutorials/bope) | Pairwise outcome preferences; separate from factual metrics and need actual user comparisons. |
| C13 | [BoTorch multi-fidelity KG](https://botorch.org/docs/tutorials/multi_fidelity_bo) and [discrete fidelity](https://botorch.org/docs/tutorials/discrete_multi_fidelity_bo) | Cost-aware sampling, only if lower fidelity predicts high fidelity. |

## D. Data and software engineering

| ID | Source | Relevance / caveat |
|---|---|---|
| D01 | [OpenMDAO driver recording](https://openmdao.org/newdocs/versions/latest/features/recording/driver_recording.html) | Separates case recording and later analysis; inspect recording inputs/outputs, not only objectives. |
| D02 | [DuckDB Parquet docs](https://duckdb.org/docs/stable/data/parquet/overview) | Column projection/filter pushdown; benchmark against existing NumPy/NPZ before adoption. |
| D03 | [DuckDB indexing](https://duckdb.org/docs/current/guides/performance/indexing) | Storage ordering and zonemaps; not proof of faster corridor queries. |

## Research completion rules

For each new claim record source ID, exact title/authors/year, URL/DOI, access level (full text, abstract, preview, official documentation), page/equation, applicability, contraindications, local implementation anchor, validation test, status and recommendation. Search primary sources for the older original references (Gembicki, Toole, Hornresp/ABEC, Schuhmacher) and explicitly search criticism, failures, cross-validation and alternative definitions. Do not use citations to make subjective tolerances look scientifically calibrated. If source access is unavailable, report gap, do not guess or use source fragments as full-text proof. Integrate verified new claims into the existing repo research registry only after approval.
