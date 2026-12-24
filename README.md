# HornFab

HornFab searches for loudspeaker horn geometries that meet a specified coverage pattern, driver exit diameter and size envelope. It generates and meshes each candidate, runs a boundary element simulation (BEM), and stores the geometry, radiation pattern and complex throat impedance for comparison across runs.

We’re using it to design a two-way loudspeaker with a compression driver and a direct-radiating woofer. The current work is split between optimizing the horn itself and matching its radiation to the woofer through the crossover.

The acoustic solver comes from [JWSound’s Boundary Lab](https://github.com/JWSound/boundary-lab). We use its **BEAT Engine** through [our fork](https://github.com/llevaachingada/hornlab-beat-bem/blob/38e5b1f8ca840ebf6351c54611a08fedb1a0750f/VENDORING.md) of [Magnus’s HornLab package](https://github.com/m3gnus/hornlab-beat-bem).

![Horn Explorer with horizontal and vertical beamwidth curves beside each simulated horn](docs/images/readme/horn-explorer.jpg)

*Horn Explorer, [development preview](https://github.com/llevaachingada/Hornfab/pull/91). Each card pairs a solved geometry with its horizontal and vertical −6 dB beamwidth curves.*

## Searching the horn library

Our [80° × 50° brief](docs/evidence/home_goal_2026-12-08/README.md) calls for a horn no wider than 500 mm and a crossover around 900 Hz. We evaluate horizontal coverage from 900 Hz to 8 kHz and vertical coverage from 1.6 to 8 kHz. Below 1.6 kHz we want the vertical pattern to open up smoothly toward the woofer’s coverage.

The [December 8 archive analysis](docs/evidence/home_goal_2026-12-08/steady_first.py) used log-frequency averages of the −6 dB beamwidth. Two examples from that screen are shown below.

| Horn | Width × height × depth | Mean horizontal beamwidth | Mean vertical beamwidth | Vertical at 900 Hz |
| --- | --- | ---: | ---: | ---: |
| `48a606bb82e8` | 400 × 330 × 251 mm | 76° | 54° | 108° |
| `9df2eed7d038` | 500 × 390 × 292 mm | 82° | 53° | 92° |

The two horns have nearly the same vertical coverage above 1.6 kHz. At the crossover they differ by 16°. In one cabinet simulation the 12-inch woofer covered about 118° vertically at 900 Hz. The smaller horn comes closer there and leaves more room to reduce driver spacing. The next check is the summed vertical response through the crossover, including the off-axis nulls.

Explorer can rank stored horns against a new coverage target without running the solver again. The [GUI update](https://github.com/llevaachingada/Hornfab/pull/91) adds filtering by near-duplicate, run or geometry family. A saved design can seed a new search with different parameter bounds.

## Generating and optimizing horns

The [geometry configuration](examples/osse_baseline.yaml) defines a starting profile, fixed dimensions and search bounds. A [brief](examples/briefs/hifi_90x60_1in.yaml) specifies the acoustic targets and constraints shared across a campaign. For example, an OSSE search can vary length, flare angle and aspect ratio at a fixed throat diameter. A [freeform search](examples/freeform_sculpt.yaml) can move the wall control points independently along the horizontal and vertical sections.

| Method | How HornFab uses it |
| --- | --- |
| CMA-ES | Evaluates a population of geometries and updates the search distribution from their rankings. `search` runs one configuration. `campaign` runs several families against the same brief. |
| [Bayesian optimization](docs/guides/BAYESIAN_STUDIES_RUNBOOK.md) | Fits a model to compatible prior evaluations with BoTorch, then proposes new parameter sets for BEM evaluation. Predictions and their uncertainties can be reviewed before launching the solves. |

Both methods use the same geometry, meshing and simulation code. The [objective version](docs/knowledge/SCORING_REFERENCE.md) and brief determine how the acoustic results are weighted. Scores from different objectives aren’t directly comparable.

![Single horn view with the mesh, profile sections and horizontal, vertical and diagonal directivity maps](docs/images/readme/horn-detail.jpg)

*Horn detail, development preview. The profile sections and polar maps show where coverage changes with frequency. This screening run sampled 18 frequencies up to 8 kHz.*

We re-solve selected horns on finer meshes and denser frequency grids. A screen ending at 8 kHz leaves high-frequency narrowing above that point unknown. Coarse spacing can also miss [narrow resonances in the throat load](https://github.com/llevaachingada/Hornfab/blob/68da44aa25885c4cb41631961640dded2aa39f36/docs/research/THROAT_RESONANCE_2026-12-24.md).

## Compression driver and horn

The standalone horn solve applies unit normal acceleration at the throat. It gives us the radiation pattern and acoustic load for that geometry. We inspect both resistance and reactance, particularly around the intended crossover.

The [compression driver model](hornlab_search/driver/compression.py) applies a lumped electromechanical model to the stored load. This lets us estimate on-axis SPL, electrical impedance and diaphragm excursion for several drivers with the same exit diameter from one horn solve. These estimates are separate from the geometry optimization.

## Horn and woofer integration

The [assembly preview](hornlab_search/system/component_assembly.py) combines the complex pressure fields of separately solved components. Placement, delay, polarity, gain and crossover filters can be changed on the CPU without remeshing. We use it to compare the summed response and vertical lobing across candidate layouts.

The preview omits scattering from the shared baffle and interaction between the components. Evaluating those effects requires an installed BEM solve with the horn, woofer and cabinet in their actual positions.

## Running HornFab locally

The local web interface and CLI share the same run directories. Git contains the code and configuration files. Explorer reads a separate index of simulation results, so it starts empty on a fresh checkout. See [Explorer data](docs/guides/EXPLORER_DATA_BUNDLE.md) and the [archive manifest notes](docs/evidence/HF_UPLOAD_2026-12-24.md).

<details>
<summary>Windows setup and example CMA-ES run</summary>

For a new Windows checkout with Git and Python 3.12, run this in PowerShell. Our GPU simulations also use Julia 1.12 via juliaup and a recent NVIDIA driver. See the [toolchain notes](TOOLCHAIN.md) and [first-run guide](docs/guides/BETA_QUICKSTART.md).

```powershell
git clone https://github.com/llevaachingada/Hornfab.git
Set-Location Hornfab
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,crosscheck,bayes,qd]"
.\.venv\Scripts\hornlab-search.exe doctor
.\.venv\Scripts\hornlab-search.exe gui
```

Open [localhost:8765](http://127.0.0.1:8765). The command-line program is called `hornlab-search`.

### Example search

From the repository root in PowerShell, mesh the OSSE seed and check the mesh size against the configured limit. This step runs without starting the acoustic solver.

```powershell
$hf = ".\.venv\Scripts\hornlab-search.exe"
$config = "examples\osse_baseline.yaml"
& $hf run --config $config --dry-run
```

This example has a 1.4-inch exit and targets 75° × 45° from 700 Hz to 5.5 kHz. Its loading weight is zero, so throat loading does not affect the ranking. To run a 60-evaluation CMA-ES search on the configured CUDA backend, use the following command.

```powershell
& $hf search --config $config --budget 60
```

Use the run directory printed by the search in place of `<run-dir>`. Generate the HTML report, then re-solve the three highest-ranked designs at verification settings.

```powershell
& $hf report "<run-dir>"
& $hf verify --run "<run-dir>" --top 3
```

Run one GPU job at a time. For STEP export, install the optional `cad` extra and see `hornlab-search export-step --help`.

</details>

[Geometry catalog](docs/reference/TYPOLOGIES.md) · [Parameter reference](docs/reference/PARAMETERS.md) · [Code map](docs/CODE_MAP.md) · [Project atlas](https://llevaachingada.github.io/Hornfab/atlas/)

The [pinned dependencies](pyproject.toml) include HornLab’s [waveguide mesher](https://github.com/m3gnus/hornlab-waveguide-mesher), [plotting tools](https://github.com/m3gnus/hornlab-plots) and optional [Bempp solver](https://github.com/m3gnus/hornlab-bempp-bem) for cross-checks.

HornFab is licensed under [AGPL-3.0-or-later](LICENSE).
