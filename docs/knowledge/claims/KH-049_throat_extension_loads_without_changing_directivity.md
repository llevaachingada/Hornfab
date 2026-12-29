---
id: KH-049
short_title: A longer, gently opening throat raises low-end loading without changing directivity (ATH author, one horn)
status: unreviewed
kind: empirical_result
statement: >
  The author of ATH connected a 1-inch driver to a 1.4-inch-throat waveguide (ATHEX 460-36, 6 deg entry) through a conical
  extension of roughly 100 mm matched to the entry angle. He reports a simulated throat resistance about ten times higher
  near 700 Hz, a substantial measured gain in low-frequency efficiency without the resonance peaks he expected, and no
  effect on directivity: the pattern stayed that of the 1.4-inch throat. He states that the end diameter of the extension
  sets the high-frequency directivity.
scope:
  families: []
  sources: []
  mounting: []
  band_hz: [700, 20000]
  units: "mm, normalised throat resistance"
  conditions: ["one waveguide, one driver", "resistance simulated, frequency response measured"]
does_not_apply_when:
  families: []
  contexts:
    - "extensions that end in a side-wall constriction (not tested by the source)"
    - "parallel or narrowing extensions (the source expects them to work but had not tried)"
evidence:
  - relation: supports
    ref: "https://at-horns.eu/exar-story.html"
    locator: "A way forward - The curious experiment; The throat plug"
    note: "[published claim] M. Batik, December 2023; page opened 2026-12-16"
  - relation: supports
    ref: "docs/knowledge/GEOMETRY_LOG.md"
    locator: "2026-12-16 12:40 N01-N10, design N04"
    note: "[measured-here] one ideal-source solve: 30 mm longer throat, Re z at 830 Hz 0.22 to 0.60, beam widths within 3 deg to 10 kHz, 6 deg narrower at 12.7 kHz"
  - relation: supports
    ref: "docs/evidence/field_first_2026-12-29/LEDGER.md"
    locator: "L31"
    note: "[measured-here, CPU] wrapped speaker horn, throat 40 mm longer: resistance at 826 Hz 0.13 to 0.37"
  - relation: contradicts
    ref: "docs/evidence/field_first_2026-12-29/LEDGER.md"
    locator: "L31, L32, L36"
    note: "[measured-here, CPU] same change without refitting the wall narrowed H at 12.7 kHz from 78 to 52 degrees, about 0.6 degrees per mm; three adjoint wall steps brought it back to 70 and kept 0.39. So the directivity half of this claim does not carry over to our wrapped horn"
  - relation: qualifies
    ref: "docs/evidence/field_first_2026-12-29/LEDGER.md"
    locator: "L39, L40"
    note: "[measured-here, GPU] on the refitted long-throat horn, 15 and 30 mm more length did NOT narrow the top octave (H at 12.7 kHz 69 to 71 and 68). They lowered the mean H angle (76.2 to 74.5 and 72.8) and raised its wobble. So 0.6 degrees per mm is not a general rule"
review: {by: inherited, on: 2026-12-16, level: not_independently_checked}
code_anchors: []
supersedes: []
---
Our own test is W30 and W31 in the wall-law queue. Replace this claim's status with the result.
