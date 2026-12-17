---
id: KH-045
short_title: Signed body relief trades crossover loading against angular spectral consistency in one five-parent screen cohort
status: unreviewed
kind: empirical_result
statement: >
  In the completed 2026-12-10 five-parent freestanding 36 mm source screen cohort, outward relief had lower
  45-degree-azimuth spectral variation in 41/45 matched signed pairs, whereas inward relief had higher minimum
  normalized throat resistance and lower mean plane-wave reference mismatch in 45/45 pairs; only three
  modified designs lowered canonical Home W1 worst-plane RMS while retaining both target mean angles, all
  on the directional-finish parent. This is a scoped numerical observation, not an established geometry law.
scope:
  families: [sculpted_rosse_dir_v2p, sculpted_rosse_dir_v2f, fav008_roll_v2, beak_v1]
  sources: [SRC-DONG-101121100003568, SRC-GU-101121100039253, SRC-SRIDHAR-1017743JAES20190022, SRC-AES-12743, SRC-AES-12845, SRC-AUDIOHORN-CWS]
  mounting: [free_standing_rolled_return]
  band_hz: [250, 8000]
  units: "mm, dB, degrees, normalized specific impedance"
  conditions:
    - "five exact parent hashes in audit.json; fixed C2 signed radial body windows, not axial lip offsets"
    - "24 sparse bins, 45x91 balloon, idealized round 36 mm source, quarter symmetry, screen fidelity"
    - "historical stack 118fae69, D-11 non-poolable; paired observations only, no independent replication"
    - "diagonal spectral variation arithmetic 1600-8000 Hz; loading proxy 827.75, 900, 1065.04 Hz; W1 profile 816cb3e56efdf5dd"
does_not_apply_when:
  families: [meh, multicell, plughorn]
  contexts:
    - "other source radius, mounting, window locations, amplitude, or geometry not tested"
    - "area-preserving or axial sculpting; these are separate hypotheses"
    - "internal wavefront/HOM causation, actual driver efficiency, nonlinear distortion, perceived sound, or above 8 kHz"
    - "production family rules, search bounds, release qualification, optimizer training, or mixed historical cohorts"
evidence:
  - {relation: supports, ref: "docs/evidence/fold_study_2026-12-10/README.md", locator: "sections 1-4; audit.json", note: "100 saved responses; independent CPU readout, no new solves"}
  - {relation: qualifies, ref: "docs/evidence/fold_study_2026-12-10/RESEARCH_AND_NEXT.md", locator: "sections 1-5", note: "Literature applicability, confounds and falsification protocol"}
  - {relation: qualifies, ref: "docs/knowledge/claims/KH-043_downstream_v_dose_trades_v_for_h.md", locator: "statement and scope", note: "Separate RX area-compensation result; no transfer guarantee"}
  - {relation: qualifies, ref: "docs/evidence/closeout_2026-12-10/cohorts.md", locator: "D-11/R-05", note: "Historical cohort excluded from pooling"}
review: {by: inherited, on: 2026-12-10, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/metrics/home_measurement.py, symbol: measure_home}
  - {path: hornlab_search/metrics/reflection.py, symbol: plane_wave_mismatch}
  - {path: hornlab_search/design/generators/record_body.py, symbol: resolve_grid}
supersedes: []
---

# Provisional result, not design authority

Preserve the A/B parents. Finish V outward 3 mm is the strongest in-window W1 screening lead, not a verified winner. The beak's inward response is a distinct loading contrast, not a Home lead. Equal physical dose is not an equal dimensionless shape change. Counts are dependent, not statistical proof. A/B are not independent typologies. The proposed area-preserving cos(4 phi) basis is an **original hypothesis** to separate mechanisms, with no implementation or launch authorization. See the report for proposed controls and falsifiers. No old claim, family law, scoring weight or bound is superseded.
