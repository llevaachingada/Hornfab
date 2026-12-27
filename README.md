# HornFab

HornFab designs loudspeaker horns and waveguides by what they do to sound. You set the goal: how wide the sound should spread, over which frequencies, which driver it bolts to and
how big it may be. HornFab shapes candidates, simulates each one in 3D on the graphics card, scores it, and keeps every result in a library you can search.

It works two ways that share one library: as a **panel inside [Boundary Lab](https://github.com/JWSound/boundary-lab)**, and as a **local app in your browser**. There is also a command line.

![Horn Explorer: solved horns with their horizontal and vertical beam width over frequency](docs/evidence/gui_refresh_2026-12-24/explorer_after.jpg)

## What it does

| Step | What happens |
|---|---|
| **Goal** | Coverage such as 80 x 50 degrees, the frequency band, the driver exit, the size you would accept |
| **Horn type** | 76 parametric types: OS-SE, R-OSSE, Ath-style, Le Cléac'h, bi-radial, rolled and folded mouths, classic flares, hybrids |
| **Search** | CMA-ES changes the shape over many generations. [Bayesian studies](docs/guides/BAYESIAN_STUDIES_RUNBOOK.md) learn from earlier solves |
| **Simulate** | Each shape is meshed and solved with the boundary element method (BEM): beam width, directivity index, throat load |
| **Score** | One number, `J`, lower is better. It only means something within one goal and one score version |
| **Check and build** | The best are solved again at finer resolution, then exported as STEP files for CAD or printing |

## Boundary Lab and HornFab

Boundary Lab is the main window for finishing a speaker. HornFab plugs into it. Boundary Lab's own files are not changed.

![The HornFab panel in Boundary Lab: a bi-radial horn on sliders, solved and scored](docs/evidence/boundary_lab_integration_2026-12-25/images/panel_type_solved.png)

| In Boundary Lab you can | |
|---|---|
| **Open** | Any stored horn that fits the link, your starred horns, last night's best five with their plots, or a new horn from 60 of the 76 types |
| **Change** | Move the sliders, pick one of 15 goals, press Boundary Lab's own Solve button |
| **Combine** | Put the horn on Boundary Lab's vented box, or open a whole HornFab speaker with its real woofer and crossover |
| **Get back** | HornFab's score in the panel. The solve is saved in the HornFab library |

[Install and use the link](docs/guides/BOUNDARY_LAB_LINK.md) · [how it was tested](docs/evidence/boundary_lab_integration_2026-12-25/README.md)

## The browser app

`hornlab-search gui` opens it at `http://127.0.0.1:8765`. Looking around never starts a solve.

| Page | Use it to |
|---|---|
| **Explorer** | Search every solved horn by size, type and the angle it really holds. Compare up to six |
| **Runs** and horn pages | See a run's goal, its horns, isobars, 3D balloon, throat load and score, with a button to open the horn in Boundary Lab |
| **Solved speakers** | Whole two-way speakers: horn, woofer and box solved together, with crossover |
| **Quick two-way**, **Crossover tuner** | Try a horn with a woofer, move spacing, delay and crossover on stored fields |
| **New run**, **Typologies**, **Briefs** | Shape a type on sliders, set a goal, start a search |

![A run page: angles held, size, score, shape cuts and isobars](docs/evidence/gui_refresh_2026-12-24/run_after.jpg)

## Honest limits

- **Simulation only so far.** No HornFab horn has been printed and measured.
- **The driver is idealised**: a rigid cap at the throat with no phase plug. Near the top of the band, results compare shapes, not drivers.
- **Walls are rigid and lossless**, and a box opened through the link is bare inside, without lining.
- **A quick screen is coarse.** Solve again at finer resolution before trusting a small difference.
- **The graphics card sets the ceiling.** A whole speaker with box air needs about 7.8 of 8 GB. Measured limits: [TOOLCHAIN.md](TOOLCHAIN.md).

## Install

Windows with an NVIDIA card is the main setup. You need Python 3.11 to 3.13, a recent NVIDIA driver, and Julia 1.12 through `juliaup`.

```powershell
git clone https://github.com/llevaachingada/Hornfab.git hornlab-search
cd hornlab-search
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,crosscheck,bayes,qd]"
.\.venv\Scripts\hornlab-search.exe doctor
.\.venv\Scripts\hornlab-search.exe gui
```

A fresh copy has no solved horns, because simulation data is not in Git. The [Explorer data bundle](docs/guides/EXPLORER_DATA_BUNDLE.md) fills it; ask the repository owner for the file. To add the Boundary Lab panel, follow
[the link guide](docs/guides/BOUNDARY_LAB_LINK.md).

## Commands

| Command | Does |
|---|---|
| `doctor`, `selftest` | Check the installation; compare the solver with exact physics |
| `families` | List horn types and whether each fits a goal |
| `run`, `search`, `verify` | Solve one horn; search; solve the best again at finer resolution |
| `campaign`, `study` | Several types under one goal; a Bayesian study |
| `report`, `compare`, `pin-plan`, `narrow` | Read a run and plan the next one |
| `export-step` | Closed solids in millimetres |
| `gui` | The browser app |

`hornlab-search --help` lists the rest. Run one GPU job at a time.

## For contributors and AI agents

| You want | Open |
|---|---|
| What is true right now | [docs/ACTIVE_STATE.md](docs/ACTIVE_STATE.md) |
| The right file for a task | [docs/START_HERE.md](docs/START_HERE.md) |
| The rules, before changing anything | [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md) |
| Whether a plan is live, done or replaced | [docs/handoffs/README.md](docs/handoffs/README.md) |
| How horn types work | [docs/knowledge/FAMILY_MAP.md](docs/knowledge/FAMILY_MAP.md) |
| Proof behind a claim | [docs/evidence/](docs/evidence/CATALOG.md) |

The working branch is `main`. Simulation data (`runs/`, `dataset/`, `cache/`, `system_runs/`) stays on the computer that made it. Never delete those folders to update.

## Built on

- **BEAT Engine**, from [JWSound's Boundary Lab](https://github.com/JWSound/boundary-lab), through [our fork](https://github.com/llevaachingada/hornlab-beat-bem/blob/38e5b1f8ca840ebf6351c54611a08fedb1a0750f/VENDORING.md) of
  [HornLab's solver package](https://github.com/m3gnus/hornlab-beat-bem).
- **HornLab** packages for geometry, meshing and plots. HornFab does not contain its own solver or mesher. [How we handle forks](docs/guides/FORKS.md).
- Published horn research, listed type by type in [docs/knowledge/](docs/knowledge/README.md).

[Project site](https://llevaachingada.github.io/Hornfab/) · [Horn types](docs/reference/TYPOLOGIES.md) · [Parameters](docs/reference/PARAMETERS.md) · License: [AGPL-3.0-or-later](LICENSE)
