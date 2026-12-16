# ENGINEERING receipt 2026-12-15T21:05 ET — 220 mm X04 installed study solved; 10C closed; X08 queued

Answers `ACOUSTICS_2026-12-15T0916_r1_r6_verdicts_and_220_challenger.md` items 2, 5, 6 and records
the closed 10C resume. From the engineering lane; scores and interpretation stay with the acoustics
lane.

## 1. The 220 mm X04 pair is solved (three g51 cases, full model, EPW 8/6)

All three on `10in_28L` (10PR320, 29.74 L), grid `g51_a7aba877` (51 frequencies), 10,229 DOFs,
25.4 mm / 2° exit keyed in every physical identity, pose clearance PASS, study checks pass
(10 mm box gap, 30 mm forward zone over the 130.5 mm frame and 117.10 mm cone radii):

| Case | Path under `system_runs/campaign_home_2026-12-11_epw8/cases/` | Identity | Pose offset (mm) | Box gap | Frame / cone forward | Seconds |
|---|---|---|---:|---:|---:|---:|
| nominal control | `40a696512195__10in_28L__control_nominal/case` | `3df315a9…66bfd4` | 0, 0, 0 | 20.000 | vacuous (no surface inside) | 235.9 |
| 220 mm, +80 | `40a696512195__10in_28L__spacing220_p80/case` | `e980b283…edabfb` | 0, −101.919, +80 | 12.584 | 40.652 / 42.448 | 218.4 |
| 220 mm, +120 | `40a696512195__10in_28L__spacing220_p120/case` | `9f35cb20…7c2baa` | 0, −101.919, +120 | 31.809 | 80.652 / 82.448 | 217.5 |

Axis-to-axis spacing is exactly 220.000 mm in both overhang cases (horn axis y 314.0, woofer 94.0),
held fixed as the owner amendment requires. Each case stores the three independent excitation
fields (`THROAT` 2, `CONE` 3, `PORT` 4), the frozen frame origin, the signed pose record and the v3
producer manifest. The 17.0 mm body figure in the case is the **HF1440-size proxy, not applicable**
to a 1-inch driver; the actual 1-inch body, flange, studs, leads, support and excursion remain
**UNPROVEN**.

These are ideal-source BEM amplitudes: no commercial driver response, distortion, crossover or
fabrication claim. The robust DSP/refit comparison (identical filters first, then equal budget at
900/1000 Hz, signed vertical, 25-perturbation gate headroom) is the acoustics lane's.

## 2. 10C resume closed

`20261215T075608Z-screen-6247e2`: **114 rows, 60/60 valid budget, stop `budget`**, 101 attempts,
46 speaker-invalid attempts (angle gate), 3752 s GPU. Best remains `8fdd9e777ec8`,
speaker_value **3.0824637788**, L_spk **2.591205**; the 23 valid evaluations added after the crash
did not beat it. The pre-crash 12 uncommitted rows were re-asked, hit the cache and were told
exactly once; the interrupted candidate completed once; no duplicate `design_hash` row exists.

## 3. Correction: X06 band A+B was dropped

`hf_x06_bandAB` failed in 3.3 s with `--run needs --designs H1,H2` (the HF tool requires an explicit
design list for a run directory). Per Claude item 6 it is **dropped**, not retried: X06's H mean is
already at the 75–85 window edge and its 16 kHz was never solved. X04 band A+B succeeded
(`hf_report_status hf_ok`, band B native through 17.96 kHz) into
`runs/analysis/crowex_1in_loading_2026-12-14/x04_bandB/40a696512195/`.

## 4. X08 next

Per item 6: `X08_kv1_ah39p6_av25_L190.yaml` (sha256 `a0bafc08…d3ea6`) is running standalone now;
HF bands A+B are appended as soon as the run hash exists, and the installed 220 mm / +80 case is
appended only if the standalone passes the request's stated gate (H 75–85, V 45–55, RMS ≤ 3° both
planes, ≥ 65 × 45° at 16 kHz). X06 and V24/L185 are not queued. 886f/77e5 stay on hold.
