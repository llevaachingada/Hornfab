---
id: KH-038
short_title: In the horn+woofer study the raw unmasked crossover ripple is primary, and a null may only be ruled out in the same case
status: supported_with_scope
kind: empirical_result
statement: >
  In the 2026-11-30 horn+woofer crossover study the reported best points carry a raw unmasked
  crossover-band ripple that is one to two orders of magnitude larger than their masked value - P1
  (`xo800|LR4|pos|g-21.00|d-0.500`) 21.763746 dB raw against 0.376672 dB masked, P3
  (`xo800|LR4|pos|g-18.00|d-0.500`) 14.261579 dB against 0.419827 dB, and the sparse new case
  (`dedea434`, `g-16.00|d+0.000`) 0.732324 dB unmasked but supported by only four stored samples in
  the nominal band - so the masked value is a diagnostic and never the achieved ripple, all three
  rankings have an EMPTY `admissible_rows` list, and the absence of a deep null may only be assessed
  in the SAME case, mesh and observation with identical source basis and fixed DSP with frequency
  points either side, never by pointing at a different case.
scope:
  families: []
  body: "system study cases 98b4310e (P1), 7dee2536 (P3) and dedea434 (new driver case)"
  sources: []
  mounting: [horn_plus_woofer, simulated_system]
  band_hz: []
  units: "dB (ripple, cancellation, seat variation); ms (relative delay); dB (channel gain)"
  conditions:
    - "these are saved SIMULATION fields from a system study, not measured SPL of a built system"
    - "every scored row is LR4 only and polarity +1 only, with delays -0.5 / 0 / +0.5 ms (465 rows per case); at 800 Hz 0.5 ms is 144 deg, so the delay grid is not a time alignment"
    - "both reported optima sit on the delay boundary, so no interior optimum is established"
    - "the sparse case's nominal window contains four stored frequencies and none at the crossover itself"
does_not_apply_when:
  families: []
  contexts:
    - "quoting a masked ripple as the crossover ripple that was achieved"
    - "calling a min-ripple point usable, admissible or a winner (admissible_rows is empty in all three)"
    - "inferring that a null is not a property of a speaker because another case lacks it"
    - "using these numbers as a measured level match or as absolute SPL"
    - "ranking cases across different drivers, geometry, poses or calibrations"
evidence:
  - relation: supports
    ref: system_runs/system/crossover_study_2026-11-30/crossover_study_case-98b4310e.json
    locator: "#/points[point_id='xo800|LR4|pos|g-21.00|d-0.500']/metrics: xo_ripple_raw_db 21.763746206248207, xo_ripple_db 0.3766724062476037, xo_ripple_null_masked true, seat_variation_db 7.9125748, vertical_cancel_p90_db 9.0771127, null_flag.status SCREEN_ONLY, nulls[0].freq_hz 632.5 (resolved false)"
    note: "[measured-here] read directly from the saved case JSON, not from the report prose"
  - relation: supports
    ref: system_runs/system/crossover_study_2026-11-30/crossover_study_case-7dee2536.json
    locator: "#/ranking/best_point 'xo800|LR4|pos|g-18.00|d-0.500'; that point's metrics: xo_ripple_raw_db 14.261578640815177, xo_ripple_db 0.41982723516751363"
    note: "[measured-here] second case, same raw-vs-masked pattern"
  - relation: qualifies
    ref: system_runs/system/crossover_study_2026-11-30/crossover_study_case-dedea434.json
    locator: "#/ranking/best_point 'xo800|LR4|pos|g-16.00|d+0.000'; metrics xo_ripple_raw_db = xo_ripple_db = 0.7323244054109637 with four stored samples inside the nominal band"
    note: "[measured-here] a clean raw number that proves nothing: four samples cannot exclude a narrow dip"
  - relation: supports
    ref: docs/handoffs/HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01.md
    locator: "P0-1 (raw vs masked, empty admissible_rows, sparse-window sample list); P0-2 (LR4/polarity/delay grid, 144 deg at 800 Hz, boundary optima); P0-4 ('A PASS with sparse samples is not proof of no null', masking of neighbours); P0-5 (same-case null rule)"
    note: "the corrective handoff states the rule; the JSON above is the data it is stated about"
  - relation: qualifies
    ref: docs/evidence/horn_woofer_system_2026-11-30/README.md
    locator: "the earlier favourable reading of the same study"
    note: "the earlier README narrative and the JSON disagree on admissibility; the JSON wins for the numbers"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: system_runs/system/crossover_study_2026-11-30/crossover_study_case-98b4310e.json, symbol: "points[].metrics.xo_ripple_raw_db / xo_ripple_db / xo_ripple_null_masked / ranking.admissible_rows"}
  - {path: docs/handoffs/HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01.md, symbol: "P0-1..P0-5 corrective findings"}
supersedes: []
---

# KH-038: raw ripple is primary; a null is ruled out only in the same case

## Evidence class

[measured-here] on saved **simulation** artifacts (`system_runs/system/crossover_study_2026-11-30/`).
The numbers below were re-read from the case JSON in this pass; they are not a measurement of a built
system, not an absolute SPL, and not a listening result. The study's own fields label the crossover
physics `SCREEN_ONLY`.

## The raw/masked gap is the finding

| Case | Best point | raw ripple | masked ripple | in-band stored samples |
|---|---|---:|---:|---:|
| P1 `98b4310e` | `xo800|LR4|pos|g-21.00|d-0.500` | **21.763746 dB** | 0.376672 dB | 8 |
| P3 `7dee2536` | `xo800|LR4|pos|g-18.00|d-0.500` | **14.261579 dB** | 0.419827 dB | 8 |
| new `dedea434` | `xo800|LR4|pos|g-16.00|d+0.000` | 0.732324 dB | 0.732324 dB | 4 |

The masking flag (`xo_ripple_null_masked: true`) is set on the first two, and the mask removes
neighbouring samples around a null. A masked 0.377 dB therefore says "the stored grid, after removing
the points near the null, is smooth". It does not say the crossover is smooth. The sparse case is
the mirror image: an honest raw number from four samples inside a band is not evidence of absence.

**`admissible_rows` is empty in all three JSONs.** The heading "best point" in the report does not
mean usable, admissible or winner; the artifacts say `winner_is: crossover alignment only - never a
speaker ranking`.

## Coarse grid is not an alignment search

All 465 rows per case are LR4, polarity `+1`, delays `-0.5 / 0 / +0.5 ms`. At 800 Hz, 0.5 ms is
144 degrees. Both reported optima sit **on the delay boundary**, so no interior optimum is
established and no claim about "correct polarity" can be made from these rows. A widened gain range
does not fix either problem.

## The same-case null rule

An earlier reading argued a 1077 Hz dip "is not a speaker property" because a bracketed new case
showed no dip there. That inference is invalid: different driver, geometry/pose, calibration and
only four samples. To rule out a null you must re-evaluate **the same case, same mesh, same
observation, identical source basis, fixed DSP, with stored frequency points on both sides of the
suspected null** — and even then a sparse grid can hide a narrow dip. The artifacts here store
`632.5 Hz` and `2081.4 Hz` nulls as `resolved: false` with explicit bracket notes: the study does not
interpolate them, and neither may a claim.

## Forbidden inferences

- masked ripple == achieved crossover ripple.
- min-ripple point == usable / admissible / winner.
- "no dip in case B" == "no dip in case A".
- "0.73 dB raw" == "clean crossover" (four samples).
- simulated system fields == measured SPL, measured level match, or compliance with a standard.
- any comparison across the three cases as if they shared driver, geometry, pose and calibration.
