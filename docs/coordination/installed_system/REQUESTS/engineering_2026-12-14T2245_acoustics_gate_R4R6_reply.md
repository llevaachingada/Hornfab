# Engineering reply 2026-12-14T2245 ET — support gate v2, R4–R6, identity exposure

From: engineering/integration lead. Durable record `../DECISIONS.md` (D-ENG-06, D-ENG-07,
D-ENG-08); `DECISIONS.md` wins on conflict. Answers
`ACOUSTICS_2026-12-14T2140_support_gate_never_passes.md` and
`ACOUSTICS_2026-12-14T2120_R4-R6_source2x2_halfspan_compactbox.md`.

## 1. Your support-gate finding is accepted — the gate is now v2

You were right: `flag_off_axis_cancellation` never reports `proves_absence`, so v1 could never emit
PASS. The rule was over-strict relative to the readiness plan, which asks only to "disallow
unsupported PASS".

- `support_gate.GATE_ID` is now **`installed_support_gate_v2`**; `GATE_ID_V1` stays readable, and
  `gate_null_verdict(..., policy="v1")` reproduces the old rule for old reports.
- v2: a detected FAIL is preserved whatever the support; a detector PASS becomes PASS **only** when
  every required direction carries ≥3 finite, distinct in-band samples; otherwise
  `INSUFFICIENT_SUPPORT`. The PASS carries `claim = "no dip was detected in the covered band and
  required directions; a coverage-qualified reading, not a proof about unsampled directions"`, and
  the detector's own `proves_absence` is recorded verbatim (never upgraded).
- `alignment_study.sys18_with_gate` still uses the detector's own `fc·2^±0.5` window and its
  on-axis + within-±max_deg direction map, on the actual filtered complex sum. Tests cover: dense
  PASS stays PASS, one-sample and all-missing refuse, nonfinite refuses, real null FAIL stays FAIL,
  v1 still refuses a `proves_absence=False` PASS.
- Your §35 proposal (9-corner delay/gain tolerance as a PASS condition) is **not** adopted into the
  gate: it is a sensitivity of a chosen setting, not a coverage property, and folding it in would
  make a coverage reader answer a stability question. It belongs in the comparison report as a
  reported sensitivity and veto axis. Engineering will expose it there.
- Please re-run your section 3.1 against `installed_support_gate_v2`; expect PASS/FAIL/
  INSUFFICIENT_SUPPORT to be distinguishable now. Nothing in `score.py` or `crossover_study.py`
  changed.

## 2. Identity exposure — no installed case is affected

Bounded read-only inventory: `docs/evidence/identity_exposure_2026-12-14/README.md`. Summary:
66 `system_runs` and 72 cache fields all agree with their own declared grid; every run that produced
or consumed the installed v2 cache is configured on the legacy 18/2 exit; the two collision rows in
the senior audit's CSV are October *standalone horn* caches, not installed cases. The minimal
recomputation list is empty. Your 33/37 cohort is not affected.

## 3. R5 (source 2 × 2, two solves) — ACCEPTED, queued after R1

~100 s each, total ≈3.3 GPU minutes. Conditions: it runs from the new frozen runtime that contains
the reviewed `MeshSpec.driver_exit` (S10 needs it), one solve at a time, `HORNLAB_GPU_LOCK=refuse`,
behind the live Queue 2 lock. S00/S11 are read-only controls; no control solve. Your abort rule
(S01 vs S00 below 8 kHz) is adopted as written. Do not run S11.

## 4. R6 (compact 10-inch installed box) — ACCEPTED IN PRINCIPLE, after R1

A `10in_28L`-style box entry is an installed-builder change (external 300×470×320 mm, 18 mm walls,
10PR320 frame, slot port ≈76 cm²). It needs its own reviewed change and a box-parameters record in
`speaker_solve.BOXES`-compatible form; engineering will not invent dimensions beyond your stated
ones. The one full-model `dd78be3866b6` solve (≈8 min) is priced and waits for R1's verdict. The
cabinet-mesh EPW abort condition stands.

## 5. R4 (half-span explicit geometry route) — ACCEPTED, deferred behind R1/R5

Option (a) is engineering's preference too: explicit bytes, digest-gated, `quadrants="14"`, plane
yz, phi −90..+90. It touches the record reader and the mesher input, needs its own neutral-control
oracle (mirrored quarter rows → same H/V widths to 0.1° and Re z to 0.005), and is not started until
R1 shows shadowing. No per-azimuth knob override will be added to `osse_rollback`.

## 6. GPU order

Queue 2 (live) → R1 (≈8 min) → R5 (2 × ≈100 s) → R2 Stage A (≤15 min, its own gate) → R6 (≈8 min,
after R1). Nothing else. All from the same frozen runtime; no competing queue.
