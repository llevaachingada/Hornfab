---
id: KH-047
short_title: The first five solved true-pinch 1-inch horns are narrower at 12.7 kHz than the best unpinched one
status: unreviewed
kind: empirical_result
statement: >
  Five 1-inch horns with a native side-wall constriction (narrowest half-width 5.2-8.6 mm; R-OSSE law, rectangular
  mouth, about 263 x 222 mm; 8 ideal-source BEM solves each, 3 knobs, not converged) have a horizontal -6 dB width of
  57-65 deg averaged over 11.3-12.7 kHz and a vertical width of 72-100 deg at 16 kHz. The converged unpinched v2p horn
  88a8041e88b8 has 69 deg horizontal in the same band. Body and throat differ together, so the constriction is not shown
  to be the cause.
scope:
  families: [directional_parent_v1, sculpted_rosse_dir_v2p]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [900, 16000]
  units: "deg, mm, real 1-inch frequencies"
  conditions: ["ideal piston source", "solved as exact 36 mm enlargements", "not converged"]
does_not_apply_when:
  families: []
  contexts:
    - "a matched pair with and without the constriction (W04 against W01, queued)"
    - "horns with the top and bottom walls longer than the sides"
evidence:
  - relation: supports
    ref: "docs/knowledge/GEOMETRY_LOG.md"
    locator: "2026-12-16 25 true-pinch horns"
    note: "[measured-here] runs/variants25_2026-12-16, designs 01-05"
  - relation: qualifies
    ref: "docs/knowledge/claims/KH-024_hf_h_width_tracks_realised_waist_width.md"
    locator: "statement"
    note: "different body and 36 mm exit; there a narrower waist widened 12.7-16 kHz"
  - relation: supports
    ref: "docs/knowledge/GEOMETRY_LOG.md"
    locator: "2026-12-16 12:40 N01-N10, designs N01-N03 against P1"
    note: "[measured-here] matched body: pinch changes H at 12.7 kHz from 62 to 64 deg and at 16 kHz from 52 to 42-43 deg"
review: {by: inherited, on: 2026-12-16, level: not_independently_checked}
code_anchors:
  - {path: docs/evidence/reference_speaker_2026-12-14/scripts/variants25.py, symbol: V}
supersedes: []
---
Provisional. Replace with the matched result when the wall-law queue has run.
