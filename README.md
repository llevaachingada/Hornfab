# HornFab

HornFab is a local web application and command-line tool for designing, simulating and optimizing loudspeaker horns and waveguides. Each search adds to a library of horn geometries and acoustic simulations that can be compared across projects.

![Horn Explorer showing horn geometries and horizontal and vertical beamwidth curves](docs/images/readme/horn-explorer.jpg)
*[Horn Explorer preview](https://github.com/llevaachingada/Hornfab/pull/91)*

## Horn optimization

A search starts with a parametric horn profile, a driver exit diameter and a set of design targets. The variables can range from horn length and mouth aspect ratio to individual control points along the horizontal and vertical wall profiles.

HornFab meshes each candidate and uses the boundary element method (BEM) to calculate its radiation pattern and complex throat impedance. CMA-ES adjusts the geometry over successive generations. [Bayesian studies](docs/guides/BAYESIAN_STUDIES_RUNBOOK.md) use compatible results from earlier runs to propose which shapes to simulate next.

## Working with saved simulations

- **Horn Explorer** filters designs by size and geometry family, compares beamwidth and directivity across frequency, and ranks existing designs against a new coverage target.
- **Compression driver modeling** uses the stored throat impedance to estimate SPL and diaphragm excursion for drivers with the same exit diameter.
- **Loudspeaker simulation** combines saved acoustic fields to preview driver spacing, delay and crossover filters. A separate installed simulation accounts for interactions between the horn, woofer and cabinet.

Selected designs can be re-simulated at higher resolution and exported as STEP files.

HornFab uses **BEAT Engine** from [JWSound’s Boundary Lab](https://github.com/JWSound/boundary-lab) through [our fork](https://github.com/llevaachingada/hornlab-beat-bem/blob/38e5b1f8ca840ebf6351c54611a08fedb1a0750f/VENDORING.md) of [HornLab’s solver package](https://github.com/m3gnus/hornlab-beat-bem).

[Setup](docs/guides/BETA_QUICKSTART.md) · [Geometry catalog](docs/reference/TYPOLOGIES.md) · [Explorer data](docs/guides/EXPLORER_DATA_BUNDLE.md) · [AGPL-3.0-or-later](LICENSE)
