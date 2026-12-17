---
id: KH-046
short_title: In the selected 60-horn crossover screen angular matching did not ensure wide vertical integration
status: unreviewed
kind: empirical_result
statement: >-
  In the 2026-12-11 exploratory CPU screen of 60 saved horn design hashes, at 900 Hz all 60
  modeled 12-inch pairings met the provisional 3 dB RMS isolated-pattern mismatch in each plane
  and the 3 dB worst-loss limit within +/-10 degrees vertical, but only two met the 10 dB
  worst-loss limit within +/-25 degrees; only one passed all provisional pairing checks.
scope:
  families: []
  sources: []
  mounting: [free_standing_horn_plus_approximate_piston]
  band_hz: [636.4, 1272.8]
  units: "dB, mm, degrees (full horn width; signed observation angle), Hz"
  conditions:
    - "60 selected hashes from Explorer snapshot 20261211T140811Z-95790024b1; 54 screen, 6 verify; selection not random or independent"
    - "nominal 315 mm frame, 522 cm2 Sd, existing TWELVE_INCH_FACTOR measurement-informed approximation; modeled spacing=(stored horn height+315)/2+10 mm"
    - "saved complex pressure normalized on axis; log-frequency interpolation; ideal acoustic LR4; worst of both placement signs; one octave around 900 Hz"
    - "H mismatch sampled at absolute angles 10-40 degrees, V 10-25 degrees; thresholds exploratory, not approved acceptance rules"
does_not_apply_when:
  families: [meh]
  contexts:
    - "claiming full-system installed radiation, physical measurements, absolute SPL, distortion or certified product performance"
    - "assuming another woofer, baffle, phase basis, driver spacing, crossover or geometry is equivalent"
    - "using these exploratory descriptors as canonical W1, or generalizing to the whole archive"
    - "claiming Klangfilm wins universally or that lower crossover is always better"
evidence:
  - relation: supports
    ref: docs/evidence/home_system_synthesis_2026-12-11/crossover_audit_60horns.csv
    locator: "woofer_in=12, mode=900; columns H_mismatch_db, V_mismatch_db, worst_pm10_db, worst_pm25_db, Re_z; 60 rows"
    note: "derived CPU-screen output, not raw acoustic solve; saved output reviewed, independent method replay pending"
  - relation: qualifies
    ref: docs/evidence/home_system_synthesis_2026-12-11/README.md
    locator: "Assumptions and interpretation"
    note: "scope, derived data hashes, legacy beamwidth and coarse-grid limitations"
  - relation: qualifies
    ref: docs/evidence/home_next_2026-12-09/SNAPSHOT.md
    locator: "Installed system simulations"
    note: "different installed cases show deep dips; not a matched validation of this approximation"
  - relation: qualifies
    ref: docs/knowledge/claims/KH-038_crossover_raw_vs_masked_and_same_case_null.md
    locator: "The same-case null rule"
    note: "unmasked same-case sampled evidence required; no null absence from different or sparse cases"
review: {by: inherited, on: 2026-12-11, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/system/quick_two_way.py, symbol: "beam_model / TWELVE_INCH_FACTOR"}
  - {path: hornlab_search/system/piston.py, symbol: piston_directivity}
  - {path: hornlab_search/system/combine.py, symbol: "coherent system synthesis (preferred validated implementation)"}
supersedes: []
---

# KH-046: angular match is not combined vertical coverage

The scoped result motivates separate geometry-spacing and coherent system metrics. Near-axis success and H/V amplitude matching are not sufficient evidence for wide vertical coverage; lower horn height may help. It does not establish an optimal system or hard height limit. Four short Klangfilm controls deserve follow-up but lack demonstrated high-band CD quality and installed validation. Reuse the canonical W1, installed and crossover tools, rather than register this exploratory cost. Full WHY and next experiment: [home-system design rationale](../../research/home_system_synthesis_2026-12-11/README.md). No authorization.

### 2026-12-16 scope note
[Fixed-filter X08 replay](../../evidence/reference_speaker_2026-12-14/data/xo220/replay_x08_fixed.json) illustrates the importance of raw off-window nulls. This is a distinct ideal-source pair, not a revision to the earlier counts or review status.
