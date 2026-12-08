# First controlled knob pairs (DI7a), written before any solve

2026-12-08. The owner asked to resolve the open DI issues, including the missing measured knob effects.

- **Question:** how much does each knob DI suggests actually change the acoustics, and in which direction?
- **Parents:** `e85cdd7c61f6`, `68001408e339`, `4140768780f0`.
- **Arms:** every knob plan DI suggests under each horn's historical goal (five), with DI's own two doses, plus one
  same-route control per parent. 13 screen solves, sequential, `HORNLAB_GPU_LOCK=refuse`. No arm is added or dropped
  after seeing results. A failed solve is reported, not replaced.
- **Primary metric:** each plan's own metric and band: change in the band mean against the fresh control.
- **Margin:** 1.0 deg for width, 0.02 for loading, 0.25 dB for DI (rulebook floors). Smaller changes are "no measurable effect".
- **Also reported:** the other plane's width in the same band, and mean Re(z) over the lowest octave of the goal band.
- **Noise:** the control is the same design as the archived parent at screen fidelity. Remesh noise is not measured, so
  an effect near the margin is not a finding.
- **Not tested:** whether DI beats random edits or CMA. This only measures knob effects at three points.

## Run it

```powershell
.venv\Scripts\python.exe tools/analysis/di_pair_runs.py --arms docs/evidence/di7_first_pairs_2026-12-08/arms.json --out runs/di7_first_pairs_2026-12-08 run
```

```powershell
.venv\Scripts\python.exe tools/analysis/di_pair_runs.py --arms docs/evidence/di7_first_pairs_2026-12-08/arms.json --out runs/di7_first_pairs_2026-12-08 report
```

The frequency-band mean is the plain average over the stored points that both solves support.
