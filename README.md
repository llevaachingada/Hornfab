# HornFab

HornFab is a tool for designing and optimizing loudspeaker horns and waveguides. It combines parametric geometry, boundary element simulation (BEM) and a searchable library of solved designs.

![Horn Explorer showing horn geometries and horizontal and vertical beamwidth curves](docs/images/readme/horn-explorer.jpg)
*[Horn Explorer preview](https://github.com/llevaachingada/Hornfab/pull/91)*

- Optimize horn profiles with CMA-ES and Bayesian optimization.
- Compare directivity, frequency response and throat impedance across designs.
- Model compression driver response using stored acoustic loads.
- Evaluate driver placement, horn and woofer interaction, and crossover settings.
- Export horn geometry as STEP files.

HornFab uses **BEAT Engine** from [JWSound’s Boundary Lab](https://github.com/JWSound/boundary-lab) through [our fork](https://github.com/llevaachingada/hornlab-beat-bem/blob/38e5b1f8ca840ebf6351c54611a08fedb1a0750f/VENDORING.md) of [HornLab’s solver package](https://github.com/m3gnus/hornlab-beat-bem).

[Setup](docs/guides/BETA_QUICKSTART.md) · [Geometry catalog](docs/reference/TYPOLOGIES.md) · [Explorer data](docs/guides/EXPLORER_DATA_BUNDLE.md) · [AGPL-3.0-or-later](LICENSE)
