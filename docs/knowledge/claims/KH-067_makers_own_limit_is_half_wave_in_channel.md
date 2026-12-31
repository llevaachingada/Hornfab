---
id: KH-067
short_title: Celestion's own optimized wave-shaper and fin horn holds to 12 to 13 kHz in simulation, about where its 14 mm channels are half a wavelength wide
status: supported_with_scope
kind: empirical_result
statement: >
  In the 2023 paper by the patent's inventors and Celestion, an optimized wave-shaper with a 16-channel corrugated horn for a 1.4-inch
  driver keeps 150 degrees and an even driver load up to about 12 kHz. Above that load and beam turn irregular, which the authors put
  down to channel thickness. The channels are about 14 mm, half a wavelength at 12.2 kHz.
scope:
  families: []
  sources: [SRC-AES-22300]
  mounting: [internal_to_driver_or_lens]
  band_hz: [500, 15000]
  units: "Hz, degrees at -3 dB, normalised throat impedance"
  conditions: ["simulation only, lossless", "flat baffle", "line array slot about 225 mm tall", "sizes read off the figures"]
does_not_apply_when:
  families: []
  contexts:
    - "thinner channels: the authors say control goes higher with them"
    - "the product: its measured behaviour is not published"
evidence:
  - relation: supports
    ref: "SRC-AES-22300"
    locator: "pages 5 to 8, Figures 7 to 12, section 8.2"
    note: "[published, full text read] simulation by the makers; only the synopsis was peer reviewed"
  - relation: supports
    ref: "docs/handoffs/waveshaper_and_plates_2026-12-30/05_LOOP_PAPER_2023.md"
    locator: "Their numbers"
    note: "[calculated] 225 mm over 16 channels is 14 mm; half wavelength 14 mm at 12.2 kHz. The link between the two is inferred"
review: {by: parent, on: 2026-12-31, level: checked}
code_anchors: []
supersedes: []
---
For 16 kHz every channel must stay well under 10.7 mm. Working number in the [plan](../../handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md): 8 mm, and 5.4 where it is rippled.
