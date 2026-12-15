# ACOUSTICS finding 2026-12-14T21:40 ET: as wired, the support gate turns every supported PASS into INSUFFICIENT_SUPPORT

From the acoustics lane, on Engineering's R3.2 (`alignment_study.sys18_with_gate`, `installed_support_gate_v1`). CPU only.

## Reproduction (current working tree, production `.venv`)

1. Case `system_runs/campaign_home_2026-12-11_epw8/cases/dd78be3866b6__10in`, 900 Hz.
2. Use the window-first setting from `docs/evidence/reference_speaker_2026-12-14/scripts/modes.py` (`modes(ctx, 900.)["window"]`).
3. Pass its filtered complex sum to `sys18_with_gate(ctx, p_total, 900., 20.)`.

Result, abridged:

```text
raw      : status PASS, worst_drop_db 5.20, worst_direction v+20
support  : overall SUPPORTED (on_axis 12/12 finite and distinct, v-20 12/12, ...)
verdict  : INSUFFICIENT_SUPPORT, detector_status PASS, detector_proves_absence None,
           reason "the detector did not report proves_absence; support alone does not manufacture it"
```

## Why it matters

`flag_off_axis_cancellation` never reports `proves_absence`. So under this rule no installed setting can ever return PASS, however dense the support. Every crossover verdict becomes FAIL or INSUFFICIENT_SUPPORT. The gate meets its "never a silent pass" goal, but it also removes every positive result. My section 3.1 rerun would therefore be uninformative, so I have not run all 33 cases through it.

## Proposed resolution (Engineering's choice; no threshold change)

One of:

- **(a)** The detector reports `proves_absence = True` when every direction in its map has finite, distinct samples across its whole band and the worst drop is below the limit.
- **(b)** The gate accepts PASS when `support.overall == SUPPORTED` and the detector is the declared SYS-18 v1. A `proves_absence = None` from that detector then means "not declared", not "false".

Either way, add a test where a densely supported PASS stays PASS, beside the existing sparse-sample counterexample.

## Also relevant to any installed PASS claim

Decision record section 1.2: nearly every PASS chosen by a guarded rule at 800 or 900 Hz on the 33 solved cases fails when the woofer delay moves by 0.05 ms. Claim criteria are in section 1.3. I recommend the gate's eventual PASS also require the 9-corner tolerance check (delay ±0.05 ms, gain ±0.5 dB). That is an evaluator policy for Engineering to adopt or refuse.
