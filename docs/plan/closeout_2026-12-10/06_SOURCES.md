# 06 - Sources (access levels and scope)

E1-E18 are carried from the senior decision packet (section 6) with the packet author's access
levels. E19-E33 come from the 2026-12-10 web pass (a delegated Sonnet research agent; the
author re-checked the claims used in `01_DECISIONS.md` against the agent's report and dropped the
ones that rested on abstract-only reading). **No standard's normative clause is held locally; no
compliance claim may be made.** Local research index route `measurement_claim_and_standards`
reports coverage *partial* (four standards at metadata level, rights restricted).

Access levels: **full** (full text read), **partial**, **abstract**, **citation** (metadata or
algorithm from secondary description), **experiential** (practitioner forum posts read; not peer
reviewed).

| ID | Source | Access | Supports | Does not establish |
|---|---|---|---|---|
| E1 | Reproducible Builds, "Definitions" (reproducible-builds.org/docs/definition) | full (packet) | Same source + environment + instructions -> bit-identical artifacts | This repo's family-version policy |
| E2 | Lamb & Zacchiroli, "Reproducible Builds", arXiv:2104.06020 | full (packet) | Independent rebuild as the trust mechanism | A digest scheme |
| E3 | Cawley & Talbot, JMLR 11:2079-2107, 2010 | abstract + summary (open access) | Selection bias when selection and evaluation share data | The 20-design / 90% gates |
| E4 | Rubin missing-data taxonomy (MCAR/MAR/MNAR) | citation | Non-reconstructable rows are not ignorably missing | The local cause |
| E5 | ACM artifact-evaluation practice | citation | Documented, reproducible environment | A one-interpreter mandate |
| E6 | AES-5id-1997 (r2003), polar data resolution | packet: full public reprint; 2026-12-10 web pass: abstract only | -6 dB-from-reference beamwidth; state angular/frequency resolution and range | Compliance with a current edition |
| E7 | JBL Technical Note Vol.1 No.17, polar data | full (packet) | Envelope vs -6 dB-from-axis definitions differ; state which | A unique correct definition |
| E8 | ANSI/CTA-2034-B | citation | Scope only | Any clause |
| E9 | IEC 60268-21 | citation | Scope only | Any clause |
| E10 | Allison, JAES 22(5), 1974, room boundaries | full (packet) | Boundary proximity changes radiated power | A clearance value |
| E11 | Vanderkooy, enclosure diffraction, JAES 2013 (as indexed) | citation | Enclosure edges radiate/diffract | A blend radius |
| E12 | Geddes, "Acoustic Waveguide Theory", JAES 37(7/8), 1989 | citation | Waveguide theory; mouth termination as a separate problem | A geometry law for this repo |
| E13 | Keele, AES preprint 1038, 1975 | citation | CD horn lineage | A universal CD target |
| E14 | Sacks et al., Statistical Science 4(4), 1989 | citation | Computer-experiment design | Project thresholds |
| E15 | NIST SP 800-34 Rev.1 | citation (landing page) | Tested restore as the contingency control | Deletion authority |
| E16 | ISO 14721 (OAIS) | citation | Fixity information | A runbook |
| E17 | GitHub Docs, `on.workflow_dispatch` | full (packet) | Dispatch requires the workflow on the default branch | Anything else |
| E18 | W3C PROV-O | citation | Entity/activity/agent provenance vocabulary | A schema here |
| E19 | Klippel GmbH, "Directional Radiation Characteristics" (klippel.de know-how page) | full | Coverage angle = angle enclosed by the -6 dB points of the polar | DI formulas quoted second-hand by the agent (not used) |
| E20 | D. B. Keele Jr., "Understanding Horn Directivity Control", audioXpress (also ProSoundTraining reprint, 2010) | full | Empirical mouth-size rule f ~ K/(theta x size), K about 25 000 deg*m*Hz, for CD horns | A hard limit for other typologies (KH-001) |
| E21 | Meriam & Kraige, *Engineering Mechanics: Statics* | citation | COM inside support polygon; stability margin practice | A loudspeaker-specific margin |
| E22 | Wikipedia, "Acoustic lobing" | full (encyclopedic) | Spacing vs wavelength governs lobing | Precise limits |
| E23 | V. Dickason, *Loudspeaker Design Cookbook* | citation | <= 1 wavelength spacing rule of thumb | A design guarantee |
| E24 | T. Akenine-Moller, "Fast 3D Triangle-Box Overlap Testing", J. Graphics Tools 6(1):29-33, 2001; C. Ericson, *Real-Time Collision Detection*, 2005 | citation (algorithm) | 13-axis separating-axis overlap test; closest-feature distance | A library choice |
| E25 | diyAudio threads "Geddes on Waveguides" and "Acoustic Horn Design - The Easy Way (Ath4)" (E. Geddes, M. Batik posts) | experiential | Mouth termination is critical; roll-back radius about lambda/4 at the lowest controlled frequency | A published sizing law |
| E26 | RFC 8493, "The BagIt File Packaging Format", 2018 | full | SHA-256 payload manifests; fixity check | Restore procedure |
| E27 | MLflow tracking (source commit/git tags), SLSA v1.x provenance | search summary | Per-run commit and dirty-state capture is standard practice | Field names for this repo |
| E28 | Geddes (diyAudio) on directivity matching at crossover; F. Toole, *Sound Reproduction* | experiential / citation | Match woofer and horn directivity near the crossover | A target for this objective |
| E29 | S. Marburg, "Six boundary elements per wavelength: is that enough?", J. Comput. Acoust. 10(1), 2002 | citation | The 6-per-wavelength rule is a floor with frequency-dependent error | A tolerance for this solver |
| E30 | COMSOL Acoustics Module user guide, BEM meshing section (6.3) | full | Mesh-resolution guidance; refine to check convergence | Our calibration |
| E31 | N. Hansen, "The CMA-ES Tutorial", arXiv:1604.00772; Auger & Hansen, IPOP-CMA-ES, CEC 2005 | partial / citation | Restarts with increasing population; step-size behaviour | Budgets for this problem |
| E32 | D. Eriksson et al., "Scalable Global Optimization via Local Bayesian Optimization" (TuRBO), NeurIPS 2019 | abstract | Trust-region local BO for higher-dimensional problems | That TuRBO beats CMA-ES here |
| E33 | Purifi Audio tech note 14, acoustic centre and lobing | partial | Acoustic centre is frequency dependent | A delay value |

## Claims the web pass made that this plan does **not** adopt

- "All of CTA-2034, IEC 60268-21 and Klippel use the first-crossing definition": only the Klippel
  page was read in full; the standards were abstract-only. Plan cites Klippel and AES-5id only.
- "Crossover typically 1.8-2.5 kHz for an 80 x 50 horn": that assumed a 5-6 inch woofer; the
  owner's design is a 10-12 inch woofer at about 900 Hz. Not applicable.
- "V constancy from about 2.5 kHz": that assumed a 200 mm mouth; the Home leaders are 313-344 mm
  tall. With the real heights the same rule gives 1.45-1.60 kHz (D-05).
- A Klippel DI formula from coverage angles was reported second-hand; not used.

## Local sources read for this plan

`AGENTS.md`; `docs/handoffs/SENIOR_DECISION_PACKET_2026-12-10.md`;
`docs/handoffs/INTEGRATION_HANDOFF_2026-12-10.md` sections 2-6; `docs/ACTIVE_STATE.md`; newest
`docs/CONTINUITY.md` and `docs/ISSUES.md` entries; `NOTES_FOR_SENIOR.md` tail;
`docs/evidence/home_goal_2026-12-08/README.md`; `docs/evidence/home_integrated_2026-12-10/README.md`
and `READOUT.md`; `docs/handoffs/acoustic_intelligence_2026-12-09/WP7A_PLACEMENT_REGRESSION_PLAN.md`
sections 2 and 7; `docs/knowledge/claims/KH-001_keele_mouth_heuristic.md`;
`hornlab_search/metrics/home_measurement.py`; `hornlab_search/explorer/score_evidence.py`;
`hornlab_search/system/crossover_study.py::_phase_alignment_seed`; `hornlab_search/config.py`
mounting parse; `hornlab_search/search/cma.py` run start; `hornlab_search/search/rundir.py`;
`tools/geometry/rows_bb_replay_parity.py --help`; `tools/agent/test_runner.py --help`;
`.github/workflows/install-check.yml`; `runs/nights/reseed_home_2026-12-08_runner_stdout.log`
(TuRBO failures); `tools/night_status.py` output.
