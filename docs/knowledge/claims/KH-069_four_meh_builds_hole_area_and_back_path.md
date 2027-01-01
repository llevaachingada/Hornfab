---
id: KH-069
short_title: Four published JW Sound multiple-entry horns use entry holes of 9 to 17 % of cone area near a quarter wave from the throat, and each sends the back of its cones somewhere else
status: supported_with_scope
kind: empirical_result
statement: >
  On the author's own parts, entry-hole area per cone is 17 % (DH350 horn, 6.5-inch), 14 % (JMOD 2.0, 12-inch), 9 % (Solana 2.0, 6.5-inch) and
  about 15 % (SAWMOD 1.03, 5-inch). Hole centres sit 0.18 to 0.29 of a wavelength from the throat plane at the acoustic crossover.
  The back of the cones goes to passive radiators (DH350), to vents that open into the horn corners (JMOD), to a rear-panel port (Solana), or to
  sealed mid cups with the separate woofers reversed into side bays (SAWMOD). Sealing every back is therefore a choice, not a rule.
scope:
  families: []
  sources: ["1-inch and 1.4-inch compression drivers with 5, 6.5 and 12-inch cones"]
  mounting: [enclosed_horn]
  band_hz: [350, 1600]
  units: "percent of cone area Sd, mm from the throat plane, fraction of a wavelength"
  conditions: ["one designer", "geometry measured, acoustics as published by him", "distance counted from the throat plane, not from the diaphragm"]
does_not_apply_when:
  families: []
  contexts:
    - "a proof that these values are optimal: four working designs by one person"
    - "hole area at the cone side and at the horn skin differ: Solana was measured on the cone side, the others at the horn wall"
    - "other makers: Danley does not publish what the back of the cones plays into"
evidence:
  - relation: supports
    ref: "docs/handoffs/meh_research_2026-12-31/measured.txt"
    locator: "all lines"
    note: "[measured-here] with scripts/measure_parts.py on the author's STL and STEP files, which are not in the repo"
  - relation: supports
    ref: "docs/evidence/sawmod_rev103_2026-12-27/README.md"
    locator: "built mesh"
    note: "[measured-here] mid hole about 15 cm2 at our horn wall split, 100 cm2 projected cone area in Boundary Lab's project"
  - relation: supports
    ref: "SRC-JWSOUND-JMOD-2-03"
    locator: "pages 2, 3 and 7"
    note: "[published] bandpass and bass reflex ports, 70 Hz tuning, 500 Hz acoustic crossover"
  - relation: supports
    ref: "SRC-JWSOUND-SOLANA-2-0"
    locator: "pages 2, 3 and 7"
    note: "[published] about 25 l tuned to 70 Hz with one rear port, 1200 Hz acoustic crossover"
  - relation: qualifies
    ref: "SRC-DANLEY-US8284976B2"
    locator: "description, figure 2"
    note: "[published] separate sealed enclosures per band are called generally preferred"
review: {by: parent, on: 2026-12-31, level: checked}
code_anchors:
  - {path: docs/handoffs/meh_research_2026-12-31/scripts/measure_parts.py, symbol: jmod}
supersedes: []
---
Side by side with drawings: [his designs](../../handoffs/meh_research_2026-12-31/01_HIS_DESIGNS.md). Why the big wall bulges carry the holes is an open question with a test plan, not part of this claim: [ripples](../../handoffs/meh_research_2026-12-31/02_RIPPLES_AND_TWO_WAVES.md).
