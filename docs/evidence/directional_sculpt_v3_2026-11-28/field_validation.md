# Archived field observation parity and near-wall control

2026-11-28, HornLab Windows checkout, CPU-only replay of archived quarter-domain
FREEFORM design `fed761193da7`. The source is the archived ideal 25.4 mm driver
interface with normal source motion and tag 2. The archived solver metadata
records `beat_cuda` and omits the capture version. The replay used installed
`hornlab-bempp-bem 0.2.0` at `8e6910602ece9abb2e9ce0db7a637f4bedf17f53`,
`bempp-cl 0.4.2`, and the CPU Numba fallback.

## Finite-radius cuts

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMBA_NUM_THREADS='2'
.venv/Scripts/python.exe -B tools/analysis/field_observation_validation.py runs/m3_wp5a/hv/traces.npz --response runs/m3_wp5a/hv/run/designs/fed761193da7/response.npz --frequency-hz 1025.99 4091.79 7567 12000 --shell-wall-mm 3 --out runs/directional_sculpt_v3_2026-11-28_field/archive_observation.json
```

[measured] Replay exited 0. The result block omits startup warnings and blank lines.

```text
1025.99 Hz @ 2 m | 2.4406084e-06 dB | 0.00013003195794255434 deg | PASS
4091.79 Hz @ 2 m | 1.3646032e-05 dB | 0.00090353906456837 deg | PASS
7567 Hz @ 2 m | 5.8789782e-05 dB | 0.0010290374839927443 deg | PASS
12000 Hz @ 2 m | 0.000242795 dB | 0.0017402465768764058 deg | PASS
```

The checks use the saved response's 2 m radius and original H/V coordinates,
with exact matches to the frequency grid of both the trace and response. The
parity criterion is below 0.1 dB over all samples and below 1° where the
reference is within 30 dB of the strongest H/V sample at that frequency. The
results establish agreement with the archived finite-radius observations.
Asymptotic radiation, independent physical validity, off-axis interior fields,
and RX geometries still require separate evidence.

The JSON records points, frequencies, source motion, tag areas, symmetry, trace
order, and replay package identities. Its NPZ companion keeps the complex
archived and reconstructed observations and the complex near-wall samples.

| Archived input | SHA-256 |
|---|---|
| `runs/m3_wp5a/hv/traces.npz` | `fc7ba754f920d06e6f5d23ff1d3fc5499aafc2c04143c5f6c04a79f29216e601` |
| `runs/m3_wp5a/hv/run/designs/fed761193da7/response.npz` | `2b24cb0da74e62c663eb5b61d09ea5d429ee23a6cb9b246406b97ce21e23997f` |
| `runs/m3_wp5a/hv/run/designs/fed761193da7/mesh.msh` | `0b70ab284ca19a4f7c346ea52c8668ee4a1f2cc3670c6c85c53c67d78a52a31c` |

## Geometry-classified near-wall extinction

The closed mirrored mesh passes edge incidence and consistent orientation
checks. A signed solid-angle winding sum classifies the normal offsets before
the pressure is evaluated. A sample needs one winding-zero point in air and
one winding-one point within the closed boundary. The sampled rigid faces are
in the central 30–70% axial range of the archived geometry, away from its rear
and rim and excluding the source tag. The fractions of the declared 3 mm wall
thickness set the normal offsets. Their ratios to the local median longest
triangle edge are recorded in the JSON. The winding method follows
[Jacobson et al.](https://igl.ethz.ch/projects/winding-number/) and the
[Van Oosterom–Strackee triangle solid angle](https://pubmed.ncbi.nlm.nih.gov/6832789/).

[measured] Each offset retained all 32 geometry-classified pairs. The table
shows median, p90 and maximum of `|p_enclosed| / |p_air|` at the lowest and
highest replay frequencies, rounded from the JSON. The intermediate two
frequencies and face IDs are in the machine-readable record.

| Nominal normal offset (mm) | 1025.99 Hz median / p90 / max | 12000 Hz median / p90 / max |
|---:|---:|---:|
| 0.4 | 0.135 / 0.218 / 0.226 | 0.135 / 0.279 / 0.740 |
| 0.8 | 0.0141 / 0.0414 / 0.0499 | 0.0178 / 0.162 / 0.687 |
| 1.2 | 0.00181 / 0.0204 / 0.0278 | 0.00266 / 0.199 / 0.802 |
| 1.5 | 0.00149 / 0.0546 / 0.0729 | 0.00170 / 0.318 / 1.268 |

Moving inward reduces the median residual, while the 12 kHz tail stays
large. Normal offset is measured from the sampled face centroid and can
approach the opposite wall. The ratio can also rise where nearby air pressure
is low. The current replay provides no universal near-wall exclusion distance.
Actual clearance to both walls, adaptive quadrature or mesh refinement, and an
independent reference or flux balance still need testing before attributing
interior field behavior or CWS effects.

## Regression checks

```powershell
.venv/Scripts/python.exe -B -m pytest -o addopts='' tests/test_field_observation_validation.py -q -p no:cacheprovider
```

```text
....                                                                     [100%]
4 passed in 0.21s
```

An explicit 10 m override of the 2 m archived response exited 1 before field
evaluation. The final exception line is reproduced below.

```text
ValueError: requested distance 10 m disagrees with archived 2 m
```
