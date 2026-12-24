# HornFab

HornFab is a Python application for parametric loudspeaker horn design, acoustic simulation with the boundary element method (BEM) and numerical optimization. It has a local web interface and a command-line interface, `hornlab-search`.

You can define a horn profile, vary its geometry against a coverage target, and compare the resulting radiation patterns and acoustic impedance at the throat. We’re building a searchable library of these simulations so we can reuse a horn with different compression drivers, woofers and crossover settings.

The acoustic solver comes from [JWSound’s Boundary Lab](https://github.com/JWSound/boundary-lab). We use its **BEAT Engine** through [our fork](https://github.com/llevaachingada/hornlab-beat-bem/blob/38e5b1f8ca840ebf6351c54611a08fedb1a0750f/VENDORING.md) of [Magnus’s HornLab package](https://github.com/m3gnus/hornlab-beat-bem). We’re grateful to both projects for making this work possible.

![Horn Explorer with horizontal and vertical beamwidth curves beside each simulated horn](docs/images/readme/horn-explorer.jpg)

*Horn Explorer in the [GUI development branch](https://github.com/llevaachingada/Hornfab/pull/91). Blue and orange show horizontal and vertical −6 dB beamwidth versus frequency. “No near-copies” hides similar results from the search.*

## Horn design and optimization

A configuration file specifies the starting geometry, which dimensions can change, their bounds, the mesh and the solver settings. A separate brief lets you apply the same acoustic targets and size constraints to several horn families.

- **Geometry.** The [OSSE example](examples/osse_baseline.yaml) fixes the throat diameter and varies parameters including length, flare angle and aspect ratio. The [freeform example](examples/freeform_sculpt.yaml) varies control points along the horizontal and vertical wall profiles. See the [geometry catalog](docs/reference/TYPOLOGIES.md) and [parameter reference](docs/reference/PARAMETERS.md).
- **Simulation.** HornFab generates a surface mesh and runs BEAT Engine at the selected frequencies. Results include polar responses, beamwidth, directivity index, on-axis response and complex throat impedance.
- **CMA-ES.** The optimizer samples a population of shapes, evaluates them against a [weighted objective](docs/knowledge/SCORING_REFERENCE.md) and adjusts the parameter distribution for the next generation. Use `search` for one configuration or `campaign` to compare families under a common brief.
- **Bayesian optimization.** [Studies](docs/guides/BAYESIAN_STUDIES_RUNBOOK.md) fit a model to compatible evaluations from earlier runs. You can inspect the proposed dimensions and prediction uncertainty before committing GPU time. BoTorch fits the model on the CPU. Proposed horns go through the same mesh and BEM evaluation as a CMA-ES candidate.

## Working with saved results

In Explorer, filter by size and horn family, inspect the response curves and select candidates for comparison. The [updated Explorer](https://github.com/llevaachingada/Hornfab/pull/91) also lets you show one result per run or family. This helps when a search has converged on dozens of variations of the same profile.

![Single horn view with the mesh, profile sections and horizontal, vertical and diagonal directivity maps](docs/images/readme/horn-detail.jpg)

*Development preview. This 497 mm wide horn ranked first out of 300 candidates in its run. Its horizontal beamwidth was about 72° against an 80° target. The vertical beamwidth opened to 108° at 900 Hz.*

For our [80° × 50° two-way design](docs/evidence/home_goal_2026-12-08/README.md), that last figure matters because we’re looking at a crossover near 900 Hz. We compare the horn and woofer at those frequencies before deciding whether to change the mouth height, driver spacing or crossover.

The score depends on the brief and objective version. Check the frequency range and mesh resolution before comparing runs. The example above ends at 8 kHz. To check for narrowing above that, re-solve the shortlisted geometry with a mesh and frequency grid that cover the higher band.

## Compression drivers and two-way systems

| Calculation | Inputs and results |
| --- | --- |
| Horn loading | The standalone BEM solve uses an ideal source at the throat. Inspect resistance and reactance versus frequency to see how the acoustic load changes with the horn profile. |
| Compression driver response | The [lumped driver model](hornlab_search/driver/compression.py) uses the stored throat impedance to estimate level and diaphragm excursion. You can compare drivers with the same exit diameter without repeating the horn solve. These estimates are reported separately from the geometry search. |
| Crossover preview | The [assembly preview](hornlab_search/system/component_assembly.py) sums the complex fields of compatible, separately solved components. Change placement, gain, delay, polarity or filters and inspect the combined response on the CPU. |
| Installed response | The preview omits scattering from the shared baffle and interaction between components. Checking those effects requires a separate BEM solve of the horn, woofer and cabinet in their installed positions. |

## Installation

[Browse the project atlas](https://llevaachingada.github.io/Hornfab/atlas/) without installing anything. **A fresh clone starts with an empty Explorer.** Ask the maintainer for the [Explorer data bundle](docs/guides/EXPLORER_DATA_BUNDLE.md) to browse a sample of previous runs.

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

## Example search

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

## Getting involved

We’d especially like to hear from anyone who has built and measured a horn. If you can share the profile, driver model, measurement distance and a few off-axis curves, please [open an issue](https://github.com/llevaachingada/Hornfab/issues). A case where the simulation and measurements disagree would be particularly useful.

For code contributions, see the [contributing guide](CONTRIBUTING.md) and [guide to the source](docs/START_HERE.md). The [pinned dependencies](pyproject.toml) include HornLab’s [waveguide mesher](https://github.com/m3gnus/hornlab-waveguide-mesher), [plotting tools](https://github.com/m3gnus/hornlab-plots) and optional [Bempp solver](https://github.com/m3gnus/hornlab-bempp-bem) for cross-checks.

HornFab is licensed under [AGPL-3.0-or-later](LICENSE).
