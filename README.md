# HornFab

HornFab is a work in progress for designing and comparing loudspeaker horns. We’re building a library of horn shapes and their acoustic simulations, with a particular interest in how a horn loads a compression driver and how it works with a woofer in a two-way speaker.

The acoustic solver comes from [JWSound’s Boundary Lab](https://github.com/JWSound/boundary-lab). We use its **BEAT Engine** through [our fork](https://github.com/llevaachingada/hornlab-beat-bem/blob/38e5b1f8ca840ebf6351c54611a08fedb1a0750f/VENDORING.md) of [Magnus’s HornLab package](https://github.com/m3gnus/hornlab-beat-bem). We’re grateful to both projects for making this work possible.

![HornFab showing a horn, its horizontal and vertical sections, and simulated horizontal, vertical and diagonal coverage](docs/images/readme/horn-detail.jpg)

*Preview of the [new interface](https://github.com/llevaachingada/Hornfab/pull/91). This horn ranked first in its run. We asked for 80° horizontal coverage and got about 72° from 900 Hz to 8 kHz. The simulation stops there.*

## What we’re working on

One of our [two-way design briefs](docs/evidence/home_goal_2026-12-08/README.md) calls for roughly 80° horizontal by 50° vertical coverage in a horn no wider than 500 mm. We’d like to cross to the woofer around 900 Hz.

A taller horn can hold its vertical coverage down to a lower frequency, but it also puts more distance between the two drivers. How much height is worth giving up to bring them closer together?

- **Compression driver and horn.** How does the flare near the throat affect acoustic loading? Does the horn keep its coverage at the top of the driver’s range?
- **Horn and woofer.** How closely do their radiation patterns match near the crossover? What happens to the combined response as you move above or below the speaker’s axis?

## Finding and comparing horns

We use **CMA-ES** to vary the dimensions of a horn over successive generations. We’re also experimenting with **Bayesian optimization** to choose what to simulate next based on earlier results. We keep the simulation settings and response curves with each shape so we can go back and compare designs when the brief changes.

[Horn Explorer](https://github.com/llevaachingada/Hornfab/blob/68da44aa25885c4cb41631961640dded2aa39f36/docs/evidence/gui_refresh_2026-12-24/explorer_after.jpg) lets you compare stored results. In the preview, you can hide near-duplicates or show one horn per run and compare horizontal and vertical beamwidth before opening a design.

## Trying it out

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

## Getting involved

We’d especially like to hear from anyone who has built and measured a horn. If you can share the profile, driver model, measurement distance and a few off-axis curves, please [open an issue](https://github.com/llevaachingada/Hornfab/issues). A case where the simulation and measurements disagree would be particularly useful.

For code contributions, see the [contributing guide](CONTRIBUTING.md) and [guide to the source](docs/START_HERE.md). The [pinned dependencies](pyproject.toml) include HornLab’s [waveguide mesher](https://github.com/m3gnus/hornlab-waveguide-mesher), [plotting tools](https://github.com/m3gnus/hornlab-plots) and optional [Bempp solver](https://github.com/m3gnus/hornlab-bempp-bem) for cross-checks.

HornFab is licensed under [AGPL-3.0-or-later](LICENSE).
