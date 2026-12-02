---
id: KH-031
short_title: The Track C pinch raises throat resistance at 1-2 kHz and lowers it at 2-4 kHz; the 8-12.7 kHz change is not loading
status: unreviewed
kind: empirical_result
statement: >
  On the Track C body (native H waist w/d 0.60-0.75 at z 54-56 mm, H flare-onset delay 25 mm), the normalised throat
  radiation resistance rises at 1-2 kHz from 0.86 (unpinched neutral) to 1.55 (+2.5 dB) and falls at 2-4 kHz from 1.07
  to 0.90, with detrended resistance ripple 0.04 -> 0.21 and a systematic -16 deg transfer phase in 1-2 kHz. At equal
  voltage this is +2.4 dB output and 1.1 dB less drive for equal SPL in 1-2 kHz, and -0.9 dB output in 2-4 kHz. At
  8-12.7 kHz the resistance is unchanged (1.017 -> 1.009) while equal-voltage output drops 2.6 dB, so that band's
  change is a radiation/coverage effect, not a loading effect. At 4-8 kHz neither changes.
scope:
  families: [rx_inspired_continuous_v1]
  sources: []
  mounting: [free_standing_rolled_return]
  band_hz: [300, 8000]
  units: "Re(Z) normalised to rho*c; dB"
  conditions:
    - "bracket driver models only (HF1440-class and HF200-class, Sd 10/12 cm^2 assumed): ratios are meaningful,
      absolute SPL and efficiency are not calibrated"
does_not_apply_when:
  families: []
  contexts:
    - "no measured driver impedance/SPL: absolute values and safe-SPL claims"
    - "bodies without a near-d downstream passage: the 1-2 kHz resistance peak is attached to it"
evidence:
  - relation: supports
    ref: "docs/evidence/hf16k_wp1_loading_2026-12-01/README.md"
    locator: "sec. 2 and 3; loading.json"
    note: "[measured-here, inferred driver]"
  - relation: supports
    ref: "docs/evidence/hf16k_fb_dense_2026-12-01/README.md"
    locator: "row 31 of the 07 handoff; raw vs detrended Re(Z)"
    note: "[measured-here] dense 300-8000 Hz grid"
review: {by: inherited, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: docs/evidence/hf16k_wp1_loading_2026-12-01/analyze_loading.py, symbol: arm_report}
supersedes: []
---
Implication for a crossover: the pinch buys sensitivity at 1-2 kHz and costs a 3.3 dB tilt into 2-4 kHz plus ripple
and phase. It is a design constraint, not an acoustic failure. A measured impedance of one real 36 mm driver on p65 and
on the neutral body would retire the bracket.
