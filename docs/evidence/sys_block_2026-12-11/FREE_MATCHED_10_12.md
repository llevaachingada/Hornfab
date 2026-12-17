# Free matched 10in/12in comparison (CPU, pre-registered 2026-12-11)

Source: `system_runs/two_way_library/cases/FAV-*__{10in,12in}/`, 22 existing EPW=6 cases.
Method: `docs/evidence/sys_block_2026-12-11/library_overlay.py`; rules frozen in
`PREREGISTRATION.md` section 6 **before** any metric was computed. Conversion: unit normal
acceleration / `exp(-i w t)` -> 1 m/s velocity / `exp(+j w t)`, applied once.

**Every row below is labelled `fixed_pose_control`, `absolute_spl=false`, D-20
diagnostic only.** No row is a driver swap, a sensitivity, an absolute SPL, a system
merit or a winner. E_level is shape-only (each pattern normalised to its own on-axis
sample); the on-axis level delta is reported separately and is not a sensitivity.

## 0. Verified case identity

Full SHA-256 values are in `FREE_MATCHED_10_12.json`; this table shows the first 16 hex.

| FAV | variant | design hash | mesh sha256 (16) | fields sha256 (16) | n_freqs | n_angles | labels |
|---|---|---|---|---|---|---|---|
| FAV-001 | 10in | 4140768780f0 | a19c9233ae77c026 | 05d576c62f8a9986 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | 4140768780f0 | cd0c0867ef594ee8 | 55f9e49c8b13555e | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | 7d60f705c030 | 6f2e9123b96cef24 | f953802c70bde82a | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | 7d60f705c030 | fac6bef48a471271 | cc6d28c09a4d33d7 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | c6f0d22ff2b0 | 00f45e097e0ecab5 | aa9bba515bebedd0 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | c6f0d22ff2b0 | 3ff131e3142e54ce | eeb96000f26beb2b | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | d5667867185e | 8154fbf7710f8cb7 | 188f157b4224bc76 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | d5667867185e | 63112fa61d8574c4 | 17ab20a13ba2308c | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | bd66cfff0b40 | d9847a0f2f8ba2c1 | 44ec08f5ede10808 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | bd66cfff0b40 | 34a57ae5e89e4363 | f3251d79f86d9feb | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | aa8c16949362 | 43955a82dff9341d | 6933f04051efb23e | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | aa8c16949362 | 57d363fe69e6f94e | 065ebfb08e969c90 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | ce14b43d58c8 | c286cfba0bd2325f | 217b597fe6be541a | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | ce14b43d58c8 | 2d45479149aac65d | 79dccfd91249294a | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | 6a04b927cdaa | e24d2fcac09dcdff | bf16bd427c8442dc | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | 6a04b927cdaa | cdbab39b85cd9df4 | 8540926ad6e015a3 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | ade407ab4ebf | e3ec49ae794bafab | bc072ea21c4eb9db | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | ade407ab4ebf | e5499524f11dd166 | 57ab6210df0fccf2 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | 29362ea758c4 | 9b8ed3db2751570a | e6547046c12237fa | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | 29362ea758c4 | 3bbbb38f689d4b68 | 52da6c1dcf7e0bf2 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | 359540d37d77 | abec0215d6d81044 | 8680915765aadcc3 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | 359540d37d77 | 111c4388ca653f3d | 0409c1e695233357 | 51 | 73 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## Summary (exact ranges; no ranking)

- Case identity: 22/22 cases verified (schema, solved status, EPW=6, distance 10 m, 51 frequencies, 73 angles, merged-mesh sha).
- Width rows: 132 (`valid` 132, censored 0). All 132 requested rows resolved.
- 900 Hz H cone width: 10in 107.7 to 138.5 deg; 12in 99.8 to 124.4 deg.
- 900 Hz V cone width: 10in 128.9 to 153.3 deg; 12in 117.1 to 135.2 deg.
  The 700 Hz rows are evaluated at 712.719 Hz (+0.0260 oct); 900/1200 Hz resolve to 897.97/1198.646 Hz; no interpolation.
- Cone E_level(10in,12in) over [700,1600] Hz: H 2.033 to 2.212 dB; V 2.116 to 2.391 dB (15 stored frequencies, 73 directions, null fraction 0).
- Horn-channel control E_level(10in,12in): 0.1565 to 0.2884 dB. Non-zero: the horn geometry/placement is the same but the cabinet cutout and cone differ, so the horn channel is not bit-identical. Treat this as a confound flag, not a correction.
- Raw on-axis ripple (LR4 900 Hz): polarity +1 6.122 to 39.64 dB; polarity -1 3.49 to 20.31 dB. Raw, no mask.
- Vertical cancellation p90: polarity +1 3.256 to 7.796 dB; polarity -1 3.792 to 7.525 dB.
- Balloon total DI at 897.97 Hz: polarity +1 -25.08 to 11.2 dB; polarity -1 -2.321 to 11.99 dB.
- Declared cone velocity: 0.08181 to 0.2683 m/s (horn at 1.0 m/s; level-match declaration, not a sensitivity).
- Refusals: 0.

The polarity rows are a declared pair, not a polarity search or a recommendation. A
positive-polarity row is not a winner and a lower-ripple row is not a better speaker:
this diagnostic names no optimum and ranks no FAV.

## 1. Cone-channel -6 dB width

Requested 700/900/1200 Hz; evaluated at the nearest stored frequency within +/-1/24
octave (no interpolation). `censored` is a sampled-range lower bound, never 180 deg.

| FAV | variant | plane | requested Hz | evaluated Hz | delta oct | width deg | status | labels |
|---|---|---|---|---|---|---|---|---|
| FAV-001 | 10in | H | 700 | 712.719 | +0.0260 | 139.690 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 10in | H | 900 | 897.97 | -0.0033 | 107.680 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 10in | H | 1200 | 1198.65 | -0.0016 | 143.895 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 10in | V | 700 | 712.719 | +0.0260 | 149.901 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 10in | V | 900 | 897.97 | -0.0033 | 131.527 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 10in | V | 1200 | 1198.65 | -0.0016 | 140.962 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | H | 700 | 712.719 | +0.0260 | 127.211 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | H | 900 | 897.97 | -0.0033 | 99.804 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | H | 1200 | 1198.65 | -0.0016 | 111.135 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | V | 700 | 712.719 | +0.0260 | 142.777 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | V | 900 | 897.97 | -0.0033 | 118.063 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | V | 1200 | 1198.65 | -0.0016 | 105.774 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | H | 700 | 712.719 | +0.0260 | 135.744 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | H | 900 | 897.97 | -0.0033 | 113.717 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | H | 1200 | 1198.65 | -0.0016 | 142.299 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | V | 700 | 712.719 | +0.0260 | 147.182 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | V | 900 | 897.97 | -0.0033 | 133.538 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | V | 1200 | 1198.65 | -0.0016 | 142.962 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | H | 700 | 712.719 | +0.0260 | 124.645 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | H | 900 | 897.97 | -0.0033 | 104.047 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | H | 1200 | 1198.65 | -0.0016 | 111.474 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | V | 700 | 712.719 | +0.0260 | 141.236 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | V | 900 | 897.97 | -0.0033 | 120.517 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | V | 1200 | 1198.65 | -0.0016 | 110.875 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | H | 700 | 712.719 | +0.0260 | 133.456 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | H | 900 | 897.97 | -0.0033 | 116.867 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | H | 1200 | 1198.65 | -0.0016 | 140.148 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | V | 700 | 712.719 | +0.0260 | 143.281 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | V | 900 | 897.97 | -0.0033 | 136.109 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | V | 1200 | 1198.65 | -0.0016 | 142.670 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | H | 700 | 712.719 | +0.0260 | 122.863 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | H | 900 | 897.97 | -0.0033 | 105.931 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | H | 1200 | 1198.65 | -0.0016 | 111.796 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | V | 700 | 712.719 | +0.0260 | 139.483 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | V | 900 | 897.97 | -0.0033 | 119.383 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | V | 1200 | 1198.65 | -0.0016 | 112.915 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | H | 700 | 712.719 | +0.0260 | 134.807 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | H | 900 | 897.97 | -0.0033 | 115.699 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | H | 1200 | 1198.65 | -0.0016 | 138.728 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | V | 700 | 712.719 | +0.0260 | 148.140 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | V | 900 | 897.97 | -0.0033 | 132.300 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | V | 1200 | 1198.65 | -0.0016 | 138.611 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | H | 700 | 712.719 | +0.0260 | 123.327 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | H | 900 | 897.97 | -0.0033 | 105.719 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | H | 1200 | 1198.65 | -0.0016 | 110.700 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | V | 700 | 712.719 | +0.0260 | 142.009 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | V | 900 | 897.97 | -0.0033 | 117.079 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | V | 1200 | 1198.65 | -0.0016 | 109.247 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | H | 700 | 712.719 | +0.0260 | 138.949 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | H | 900 | 897.97 | -0.0033 | 111.977 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | H | 1200 | 1198.65 | -0.0016 | 138.619 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | V | 700 | 712.719 | +0.0260 | 152.393 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | V | 900 | 897.97 | -0.0033 | 130.515 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | V | 1200 | 1198.65 | -0.0016 | 138.803 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | H | 700 | 712.719 | +0.0260 | 126.260 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | H | 900 | 897.97 | -0.0033 | 103.838 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | H | 1200 | 1198.65 | -0.0016 | 108.981 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | V | 700 | 712.719 | +0.0260 | 143.770 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | V | 900 | 897.97 | -0.0033 | 119.364 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | V | 1200 | 1198.65 | -0.0016 | 105.626 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | H | 700 | 712.719 | +0.0260 | 143.845 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | H | 900 | 897.97 | -0.0033 | 126.388 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | H | 1200 | 1198.65 | -0.0016 | 141.484 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | V | 700 | 712.719 | +0.0260 | 146.395 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | V | 900 | 897.97 | -0.0033 | 153.307 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | V | 1200 | 1198.65 | -0.0016 | 153.308 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | H | 700 | 712.719 | +0.0260 | 135.683 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | H | 900 | 897.97 | -0.0033 | 107.915 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | H | 1200 | 1198.65 | -0.0016 | 103.828 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | V | 700 | 712.719 | +0.0260 | 147.120 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | V | 900 | 897.97 | -0.0033 | 135.183 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | V | 1200 | 1198.65 | -0.0016 | 115.354 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | H | 700 | 712.719 | +0.0260 | 135.548 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | H | 900 | 897.97 | -0.0033 | 114.207 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | H | 1200 | 1198.65 | -0.0016 | 131.117 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | V | 700 | 712.719 | +0.0260 | 143.654 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | V | 900 | 897.97 | -0.0033 | 138.750 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | V | 1200 | 1198.65 | -0.0016 | 135.698 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | H | 700 | 712.719 | +0.0260 | 122.961 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | H | 900 | 897.97 | -0.0033 | 106.903 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | H | 1200 | 1198.65 | -0.0016 | 107.089 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | V | 700 | 712.719 | +0.0260 | 139.877 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | V | 900 | 897.97 | -0.0033 | 122.048 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | V | 1200 | 1198.65 | -0.0016 | 114.242 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | H | 700 | 712.719 | +0.0260 | 111.626 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | H | 900 | 897.97 | -0.0033 | 131.098 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | H | 1200 | 1198.65 | -0.0016 | 128.206 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | V | 700 | 712.719 | +0.0260 | 146.353 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | V | 900 | 897.97 | -0.0033 | 128.896 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | V | 1200 | 1198.65 | -0.0016 | 124.207 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | H | 700 | 712.719 | +0.0260 | 106.156 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | H | 900 | 897.97 | -0.0033 | 124.435 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | H | 1200 | 1198.65 | -0.0016 | 102.653 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | V | 700 | 712.719 | +0.0260 | 137.662 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | V | 900 | 897.97 | -0.0033 | 123.794 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | V | 1200 | 1198.65 | -0.0016 | 103.858 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | H | 700 | 712.719 | +0.0260 | 132.585 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | H | 900 | 897.97 | -0.0033 | 119.451 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | H | 1200 | 1198.65 | -0.0016 | 126.023 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | V | 700 | 712.719 | +0.0260 | 123.984 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | V | 900 | 897.97 | -0.0033 | 138.542 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | V | 1200 | 1198.65 | -0.0016 | 126.570 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | H | 700 | 712.719 | +0.0260 | 122.029 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | H | 900 | 897.97 | -0.0033 | 107.694 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | H | 1200 | 1198.65 | -0.0016 | 109.636 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | V | 700 | 712.719 | +0.0260 | 122.140 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | V | 900 | 897.97 | -0.0033 | 124.257 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | V | 1200 | 1198.65 | -0.0016 | 114.622 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | H | 700 | 712.719 | +0.0260 | 112.088 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | H | 900 | 897.97 | -0.0033 | 138.467 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | H | 1200 | 1198.65 | -0.0016 | 121.770 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | V | 700 | 712.719 | +0.0260 | 149.396 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | V | 900 | 897.97 | -0.0033 | 134.670 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | V | 1200 | 1198.65 | -0.0016 | 120.285 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | H | 700 | 712.719 | +0.0260 | 108.360 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | H | 900 | 897.97 | -0.0033 | 124.236 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | H | 1200 | 1198.65 | -0.0016 | 102.266 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | V | 700 | 712.719 | +0.0260 | 139.769 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | V | 900 | 897.97 | -0.0033 | 122.394 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | V | 1200 | 1198.65 | -0.0016 | 107.296 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | H | 700 | 712.719 | +0.0260 | 130.589 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | H | 900 | 897.97 | -0.0033 | 114.883 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | H | 1200 | 1198.65 | -0.0016 | 132.765 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | V | 700 | 712.719 | +0.0260 | 124.790 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | V | 900 | 897.97 | -0.0033 | 138.034 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | V | 1200 | 1198.65 | -0.0016 | 133.617 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | H | 700 | 712.719 | +0.0260 | 120.712 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | H | 900 | 897.97 | -0.0033 | 105.451 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | H | 1200 | 1198.65 | -0.0016 | 113.801 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | V | 700 | 712.719 | +0.0260 | 124.033 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | V | 900 | 897.97 | -0.0033 | 124.161 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | V | 1200 | 1198.65 | -0.0016 | 119.148 | valid | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 2. E_level(10in, 12in)

On-axis-normalised magnitude, band [700, 1600] Hz, stored samples only,
`system/angular_match` defaults (log2-frequency trapezoid x angle-interval trapezoid).
The horn channel is a **control** (same horn/placement); a non-zero control is a confound
flag, not a correction.

| FAV | channel | plane | E_level dB | n_freqs | n_dirs | null fraction | accepted | labels |
|---|---|---|---|---|---|---|---|---|
| FAV-001 | woofer | H | 2.0500 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | horn | H | 0.1643 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | woofer | V | 2.1938 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | horn | V | 0.1966 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | woofer | H | 2.0678 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | horn | H | 0.1618 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | woofer | V | 2.2001 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | horn | V | 0.2055 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | woofer | H | 2.0611 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | horn | H | 0.1619 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | woofer | V | 2.1829 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | horn | V | 0.2160 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | woofer | H | 2.0331 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | horn | H | 0.1565 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | woofer | V | 2.1790 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | horn | V | 0.2099 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | woofer | H | 2.0567 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | horn | H | 0.1625 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | woofer | V | 2.2187 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | horn | V | 0.2027 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | woofer | H | 2.1025 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | horn | H | 0.2347 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | woofer | V | 2.3913 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | horn | V | 0.2884 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | woofer | H | 2.0432 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | horn | H | 0.1745 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | woofer | V | 2.1500 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | horn | V | 0.2650 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | woofer | H | 2.2123 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | horn | H | 0.1794 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | woofer | V | 2.3022 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | horn | V | 0.1998 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | woofer | H | 2.0996 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | horn | H | 0.1797 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | woofer | V | 2.1161 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | horn | V | 0.2455 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | woofer | H | 2.1574 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | horn | H | 0.1900 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | woofer | V | 2.2385 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | horn | V | 0.2070 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | woofer | H | 2.1097 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | horn | H | 0.1996 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | woofer | V | 2.1343 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | horn | V | 0.2323 | 15 | 73 | 0.0000 | True | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 3. Horn + cone raw sum at the declared cone velocity (LR4 900 Hz)

Horn = 1.0 m/s; cone velocity declared by on-axis level match at the stored frequency
nearest 900 Hz. Raw on-axis ripple over the stored samples in [900/sqrt2, 900*sqrt2];
no mask. Vertical cancellation p90 uses the `crossover_study` energy-deficit definition.
The polarity -1 row is a declared secondary diagnostic, not a polarity search. The
balloon DI uses sin(theta) weights from the actual stored direction vectors, never
equal-area defaults. This is a nominal per-input sum, not a speaker.

| FAV | variant | polarity | v_cone m/s | xo eval Hz | raw ripple dB | n | vert cancel p90 dB | balloon DI dB | labels |
|---|---|---|---|---|---|---|---|---|---|
| FAV-001 | 10in | +1 | 0.130737 | 897.97 | 21.753 | 12 | 4.343 | -5.760 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 10in | -1 | 0.130737 | 897.97 | 5.375 | 12 | 7.352 | 11.643 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | +1 | 0.096705 | 897.97 | 24.784 | 12 | 3.668 | -10.116 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | 12in | -1 | 0.096705 | 897.97 | 4.721 | 12 | 7.035 | 11.994 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | +1 | 0.260653 | 897.97 | 21.042 | 12 | 4.335 | -7.372 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 10in | -1 | 0.260653 | 897.97 | 4.847 | 12 | 7.525 | 11.469 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | +1 | 0.192252 | 897.97 | 25.652 | 12 | 3.630 | -12.383 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | 12in | -1 | 0.192252 | 897.97 | 4.081 | 12 | 6.951 | 11.798 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | +1 | 0.159647 | 897.97 | 26.217 | 12 | 4.052 | -12.254 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 10in | -1 | 0.159647 | 897.97 | 5.684 | 12 | 7.072 | 11.425 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | +1 | 0.116789 | 897.97 | 39.637 | 12 | 3.256 | -25.078 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | 12in | -1 | 0.116789 | 897.97 | 4.977 | 12 | 6.886 | 11.807 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | +1 | 0.262690 | 897.97 | 21.191 | 12 | 4.358 | -4.813 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 10in | -1 | 0.262690 | 897.97 | 5.047 | 12 | 7.341 | 11.462 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | +1 | 0.193091 | 897.97 | 22.198 | 12 | 3.690 | -8.077 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | 12in | -1 | 0.193091 | 897.97 | 4.218 | 12 | 6.941 | 11.861 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | +1 | 0.268338 | 897.97 | 16.919 | 12 | 4.896 | -0.097 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 10in | -1 | 0.268338 | 897.97 | 4.413 | 12 | 7.065 | 11.421 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | +1 | 0.200665 | 897.97 | 18.032 | 12 | 4.323 | -1.776 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | 12in | -1 | 0.200665 | 897.97 | 3.670 | 12 | 7.120 | 11.774 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | +1 | 0.204070 | 897.97 | 26.376 | 12 | 3.977 | -15.577 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 10in | -1 | 0.204070 | 897.97 | 4.238 | 12 | 6.659 | 10.294 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | +1 | 0.146325 | 897.97 | 35.898 | 12 | 3.534 | -24.602 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | 12in | -1 | 0.146325 | 897.97 | 3.883 | 12 | 6.274 | 10.650 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | +1 | 0.228192 | 897.97 | 16.407 | 12 | 5.668 | 5.134 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 10in | -1 | 0.228192 | 897.97 | 3.705 | 12 | 5.299 | 10.113 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | +1 | 0.174727 | 897.97 | 15.880 | 12 | 5.397 | 4.596 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | 12in | -1 | 0.174727 | 897.97 | 3.490 | 12 | 5.639 | 10.613 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | +1 | 0.221764 | 897.97 | 7.952 | 12 | 7.510 | 10.127 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 10in | -1 | 0.221764 | 897.97 | 14.258 | 12 | 3.792 | 3.318 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | +1 | 0.164157 | 897.97 | 6.681 | 12 | 6.265 | 10.496 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | 12in | -1 | 0.164157 | 897.97 | 14.136 | 12 | 3.884 | 3.944 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | +1 | 0.109491 | 897.97 | 9.889 | 12 | 4.197 | 2.440 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 10in | -1 | 0.109491 | 897.97 | 8.164 | 12 | 6.293 | 10.044 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | +1 | 0.081811 | 897.97 | 9.329 | 12 | 3.965 | 3.683 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | 12in | -1 | 0.081811 | 897.97 | 7.091 | 12 | 5.644 | 10.163 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | +1 | 0.223836 | 897.97 | 6.723 | 12 | 7.796 | 10.509 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 10in | -1 | 0.223836 | 897.97 | 19.682 | 12 | 4.182 | -2.321 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | +1 | 0.157414 | 897.97 | 6.122 | 12 | 6.636 | 11.205 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | 12in | -1 | 0.157414 | 897.97 | 20.309 | 12 | 3.835 | -0.898 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | +1 | 0.151043 | 897.97 | 13.786 | 12 | 3.819 | -0.127 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 10in | -1 | 0.151043 | 897.97 | 7.196 | 12 | 6.282 | 10.492 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | +1 | 0.111859 | 897.97 | 12.840 | 12 | 3.460 | 1.537 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | 12in | -1 | 0.111859 | 897.97 | 6.196 | 12 | 5.630 | 10.596 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 4. On-axis level delta (10in minus 12in)

Unit-acceleration drive, so this is **not a sensitivity** and not a motor comparison.

| FAV | channel | plane | requested Hz | evaluated Hz | delta dB | labels |
|---|---|---|---|---|---|---|
| FAV-001 | woofer | H | 700 | 712.719 | -3.4619 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | woofer | H | 900 | 897.97 | -2.6629 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-001 | woofer | H | 1200 | 1198.65 | -3.4072 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | woofer | H | 700 | 712.719 | -3.3873 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | woofer | H | 900 | 897.97 | -2.6754 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-002 | woofer | H | 1200 | 1198.65 | -3.2836 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | woofer | H | 700 | 712.719 | -3.3512 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | woofer | H | 900 | 897.97 | -2.7664 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-003 | woofer | H | 1200 | 1198.65 | -3.1539 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | woofer | H | 700 | 712.719 | -3.4503 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | woofer | H | 900 | 897.97 | -2.7177 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-004 | woofer | H | 1200 | 1198.65 | -3.1778 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | woofer | H | 700 | 712.719 | -3.5448 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | woofer | H | 900 | 897.97 | -2.5591 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-005 | woofer | H | 1200 | 1198.65 | -3.1827 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | woofer | H | 700 | 712.719 | -3.1287 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | woofer | H | 900 | 897.97 | -3.0089 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-006 | woofer | H | 1200 | 1198.65 | -3.8618 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | woofer | H | 700 | 712.719 | -3.4853 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | woofer | H | 900 | 897.97 | -2.4434 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-007 | woofer | H | 1200 | 1198.65 | -2.5694 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | woofer | H | 700 | 712.719 | -3.5283 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | woofer | H | 900 | 897.97 | -2.6528 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-008 | woofer | H | 1200 | 1198.65 | -2.4118 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | woofer | H | 700 | 712.719 | -3.4839 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | woofer | H | 900 | 897.97 | -2.6654 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-009 | woofer | H | 1200 | 1198.65 | -1.8460 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | woofer | H | 700 | 712.719 | -3.4629 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | woofer | H | 900 | 897.97 | -3.1192 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-010 | woofer | H | 1200 | 1198.65 | -2.1534 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | woofer | H | 700 | 712.719 | -3.4100 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | woofer | H | 900 | 897.97 | -2.7050 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |
| FAV-011 | woofer | H | 1200 | 1198.65 | -2.0510 | `fixed_pose_control`; `absolute_spl=false`; D-20 diagnostic only |

## 5. Refusals

| FAV | variant | operation | error | token | detail | labels |
|---|---|---|---|---|---|---|
| — | — | — | — | — | no refusals | — |

## 6. Scope statement

No winner, no ranking, no admissible crossover row and no absolute SPL is produced by
this diagnostic. It is a matched woofer/cabinet variant comparison (D-20 diagnostic
only) and cannot substitute for the GPU block's J1-J8 gates. A standalone J remains
incomplete system merit.
