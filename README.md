# HornFab · hornlab-search

**Sculpt horns by what they do to sound, not by what they look like on a napkin.**

HornFab is a design studio for loudspeaker horns and waveguides. You describe the result you
want: how wide the sound should spread, which driver it bolts to, where the crossover sits and
how big a box you can live with. HornFab grows candidate shapes, solves the 3D wave equation
around every one of them on the GPU, scores how close each comes, and keeps the ones that earn
their place. The search runs overnight; in the morning you get a ranked gallery of shapes you can
spin, compare and export to CAD.

It sits where three crafts meet. **Applied math:** boundary-element acoustics, parametric surface
families and evolutionary and Bayesian optimisation. **Sound system design:** constant
directivity, throat loading and crossover-region behaviour. **Parametric architecture:** creased
walls, folded planes, lobed and ruffled mouths, all generated from a handful of knobs.

![The HornFab workbench: Horn Explorer showing solved OSSE waveguides that match a smooth-narrowing brief](docs/images/readme/gui_explorer.jpg)

<sub>Screenshots are taken from the local GUI (`hornlab-search gui`) on a 2560 × 1600 laptop
display. Every horn shown is a solved design from the project's own runs.</sub>

**Project site:** [llevaachingada.github.io/Hornfab](https://llevaachingada.github.io/Hornfab/) ·
**Project atlas:** [docs/atlas](https://llevaachingada.github.io/Hornfab/atlas/)

---

## Contents

- [The loop](#the-loop)
- [A shape language for horns](#a-shape-language-for-horns)
- [Physics you can see](#physics-you-can-see)
- [The workbench](#the-workbench)
- [How the search thinks](#how-the-search-thinks)
- [Grounded in the literature](#grounded-in-the-literature)
- [Honest limits](#honest-limits)
- [Install and first run](#install-and-first-run)
- [Commands](#commands)
- [For collaborators](#for-collaborators)

---

## The loop

```
  brief  ──►  typology  ──►  search  ──►  mesh + BEM solve  ──►  score  ──►  verify  ──►  STEP / print
 (goal)      (family +      (CMA-ES,      (GPU, one job        (versioned   (finer      (closed solids
             its knobs)      QD, BO)       at a time)           objective)   re-solve)    in mm)
```

1. **A brief** states the goal: coverage target (say 90° × 50°), the band it must hold,
   the driver exit, the crossover, and a size budget. Size is a soft cost, not a hard wall, so the
   search can tell you what an extra few centimetres would buy.
2. **A typology** is a horn family plus its knobs: flare laws, coverage angles, mouth outlines,
   rollbacks, folds. There are 53 typologies in [`examples/catalog.yaml`](examples/catalog.yaml) and
   46 briefs in [`examples/briefs/`](examples/briefs/).
3. **The search** proposes shapes. Each one is meshed and solved with a boundary-element method
   (BEM): the horn's surface is broken into thousands of small panels and the sound field they
   radiate is solved exactly for that surface, frequency by frequency.
4. **The score** turns beamwidth, directivity index, ripple, smoothness and throat loading into
   one number, `J` (lower is better). Objectives are versioned (v1 to v11), so a score always
   says which rules it was graded under.
5. **Verify** re-solves the leaders at higher fidelity, and on a second, independent solver when
   it matters, before anything is called a winner.
6. **Fabricate:** `export-step` writes closed solids in millimetres for CAD or 3D printing.

## A shape language for horns

Every serious horn family lives in one catalog, and every family is a parametric object you can
pull on:

| Lineage | What it brings |
|---|---|
| **OS-SE / OSSE, R-OSSE** | oblate-spheroidal waveguides: smooth wavefront launch, constant directivity |
| **Ath-style CORE, TwinRay, Morph** | coverage that changes with direction, which is where the creased, folded walls come from |
| **Le Cléac'h, Salmon, rollbacks** | spherical-wave and family-of-curves horns with rolled-back lips for smooth loading |
| **Biradial, ICW, X-shape, QTW** | classic constant-directivity constructions and their modern descendants |
| **Exponential, hyperbolic-exponential, tractrix, conical** | the textbook flares, kept as honest baselines |
| **Hybrids, splices, freeform, superformula** | different laws in H and V, blended throats, lobed and ruffled mouths |
| **Multi-entry horns, cone plug horns** | horns that load more than one driver, and woofer-in-horn constructions |

The **shape sandbox** puts any typology on sliders. Drag a knob and the 3D horn hot-swaps while you
watch; flip to *search limits only* to see exactly how much of shape-space a run is allowed to
explore, then save new bounds.

![Shape sandbox: a Le Cléac'h rollback horn in 3D beside its shape parameters](docs/images/readme/gui_sandbox.jpg)

## Physics you can see

Every candidate gets a full 3D acoustic solve: beamwidth and directivity in both planes,
on-axis response and throat impedance, from a few hundred hertz to 8 kHz and beyond. Each run page
puts the brief, the score history and the verify re-solves side by side.

![A run page: coverage target, band, horn size, start and best scores, and GPU and CPU verify re-solves](docs/images/readme/gui_run.jpg)

**Checked, not assumed.** The GPU solver is tested against an exact analytic case (a pulsating
sphere, within 0.02 dB) and cross-checked against an independent CPU solver (within 0.04 dB). When the GPU and
CPU lanes re-solve the same design, their scores typically agree to about 0.0001 in `J`.

## The workbench

`hornlab-search gui` opens a local web app at `http://127.0.0.1:8765`. It reads locally available
run data; Explorer also needs a built snapshot. Private run archives and indexes do not come with
a fresh Git checkout. Browsing does not start a solve.

| | |
|---|---|
| ![Project overview: runs, evaluations, solve lanes and leaders per score identity](docs/images/readme/gui_overview.jpg) | ![Method board comparing Bayesian optimisation against CMA-ES on matched arms](docs/images/readme/gui_method_board.jpg) |
| **Project overview.** Where the search stands: leaders for each scoring identity, families compared against each score, what ran in the last day, and whether the GPU and CPU lanes are free. | **Method board.** Optimisers are compared with pre-declared rules over matched arms, so "BO beat CMA" is a recorded result, not an impression. |

**Horn Explorer** (top of this page). Answer three plain questions (how big, how wide, what
matters most) and search every horn already solved, by real size and measured coverage. Tens of
thousands of designs, as pictures or as a table, each with a *What next?* path: verify, refine, or
explore around it.

**Runs** (above). Every run shows its brief, its best score against its start, its budget and
failures, and GPU-versus-CPU verify re-solves side by side, plus beamwidth, DI, response and
impedance curves, an evolution time-lapse and a 3D view.

![Horn plus woofer workbench: polar maps for the woofer and the horn in one coupled cabinet case](docs/images/readme/gui_horn_woofer.jpg)

**Horn + woofer.** A horn is only half a loudspeaker. The systems workbench stages a horn and a
woofer in a vented cabinet, solves them together (coupled FEM/BEM/lumped models through
Boundary Lab), and shows per-channel response, polar maps and a crossover preview. Every result is
labelled with its fidelity, so a synthetic driver scenario never passes as a measurement.

**Also in the GUI:** campaigns and leaderboards, side-by-side compare, the elite archive, a
parameter glossary, brief editing, a launch page, and an acoustic-fields viewer that opens the
archived 3D pressure field of any solved horn.

## How the search thinks

- **CMA-ES** is the workhorse: an evolutionary strategy that learns which knob combinations move
  the score together. `pin-plan` and `narrow` read its covariance to tell you which knobs matter
  and which bounds a run kept pushing against.
- **CMA-ME (quality-diversity)** keeps a map of good-but-different shapes instead of a single
  champion, which is useful when you want options, not just a winner.
- **Bayesian optimisation** (BoTorch, TuRBO) runs as governed *studies* on families with enough
  solved data to learn from, and is judged on the method board.
- **Campaigns** run many typologies under one brief and rank them on one objective. **Night
  queues** chain jobs strictly one GPU solve at a time, with per-job hygiene, timeouts and a
  summary, so you can queue a night and read the results over breakfast.

## Grounded in the literature

New families and new scoring ideas start from research, not vibes. Each typology has a dossier of
primary sources under [`docs/research/`](docs/research/), and a published name (Le Cléac'h,
Salmon, Ath CORE and the rest) only ships with a verifiable reference behind it. A reference bank
of Ath designs is replicated and solved as a benchmark, and the acoustic rules of thumb each family
obeys are written down in [`docs/knowledge/FAMILY_LAWS.md`](docs/knowledge/FAMILY_LAWS.md), with
the scoring explained in [`docs/knowledge/SCORING_REFERENCE.md`](docs/knowledge/SCORING_REFERENCE.md).

## Honest limits

- **Idealised source.** The driver is a rigid, uniform-velocity cap at the throat: no compression
  chamber or phase plug. Above roughly 11 kHz, results compare geometries, not drivers.
- **Rigid, lossless walls** and no air absorption. Most horn studies are free-standing; baffles
  and cabinets come in through the horn + woofer workbench.
- **Scores are comparable within a brief.** `J` from different briefs or objective versions is
  not the same number, and the GUI says so.
- **Screens are coarse.** A screen ranks candidates on a sparse frequency grid; claims like
  "family A beats family B" need verify-fidelity re-solves and two seeds.
- **GPU memory bounds frequency × size.** On an 8 GB card, roughly 8 kHz is safe to a ~474 mm
  mouth and 10 kHz to ~353 mm (see [`TOOLCHAIN.md`](TOOLCHAIN.md)).

## Install and first run

```powershell
# From the repository root; create the environment only if missing.
if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
# One environment: solver stack + dev tools + bempp cross-check + BoTorch + ribs.
.\.venv\Scripts\python.exe -m pip install -e ".[dev,crosscheck,bayes,qd]"
.\.venv\Scripts\hornlab-search.exe doctor
.\.venv\Scripts\hornlab-search.exe gui
```

`bayes` (torch, BoTorch, GPyTorch) and `qd` (`ribs`) install side by side in that one environment;
they are not alternative setups. `ribs` 0.12 needs numpy 2.x, which the declared
`numpy>=1.26,<3` range allows, and no pinned dependency disagrees with another. `cad` (build123d)
and `analysis` (scikit-learn) stay optional extras; scikit-learn also arrives with `ribs` and
GPyTorch. The manually started `Install check (manual)` workflow runs this same command in a fresh
checkout on Windows and macOS.

Requires Python `>=3.11,<3.14`, a recent NVIDIA driver (the CUDA runtime is provisioned
automatically) and Julia 1.12 via juliaup. Pinned dependency SHAs and measured machine numbers are
in [`TOOLCHAIN.md`](TOOLCHAIN.md). The [beta quickstart](docs/guides/BETA_QUICKSTART.md) is a
historical workflow; use its setup section together with [current state](docs/ACTIVE_STATE.md).

## Commands

| Command | Does |
|---|---|
| `doctor`, `version`, `selftest` | environment self-check; version; analytic sphere and GPU-vs-CPU cross-check |
| `families` | list typologies and whether each fits a brief |
| `run`, `search`, `verify` | evaluate a seed; CMA-ES search; re-solve the top designs at verify fidelity |
| `campaign` | run several typologies under one brief and write a leaderboard |
| `study` | Bayesian design study workflow: validate, create, propose, run, decide, export |
| `pin-plan`, `narrow` | which knobs to pin; a narrowed or widened config from a run's own bound walls |
| `report`, `compare` | HTML report of a run; how far two solved runs disagree |
| `export-step` | closed STEP solids (mm) for CAD or 3D printing |
| `ab-bl` | A/B a design against Boundary Lab |
| `dataset`, `surrogate` | dataset verify and stats; fast-prediction surrogate (experimental) |
| `gpu-clean` | clear stale solver hosts and report VRAM |
| `gui` | the local web workbench described above |

Run only one GPU solve at a time machine-wide. The lock defaults to `warn`, which does not refuse
a second job. Set `$env:HORNLAB_GPU_LOCK="refuse"` for unattended work, measurements and
checkpoints so a held lock stops the job.

## For collaborators

HornFab is a search layer over the pinned HornLab packages (geometry and meshing, the GPU and
CPU boundary-element solvers, plotting). It never re-implements a solver or mesher; changes to
those go through pinned forks ([`docs/guides/FORKS.md`](docs/guides/FORKS.md)).

- **Branch:** the default branch is `main`. Update with `git pull --ff-only origin main` from a
  clean checkout. Development branches can hold unfinished experiments; a published commit is not
  automatically a validated release.
- **Where to start:** [collaborator handoff](docs/handoffs/COLLABORATOR_HANDOFF_2026-12-08.md), then
  [`docs/START_HERE.md`](docs/START_HERE.md) routes tasks to files;
  [`docs/ACTIVE_STATE.md`](docs/ACTIVE_STATE.md) is the dated status pointer;
  [`docs/INDEX.md`](docs/INDEX.md) catalogs the docs and [`docs/CODE_MAP.md`](docs/CODE_MAP.md) the
  modules. [`docs/reference/PARAMETERS.md`](docs/reference/PARAMETERS.md) and
  [`TYPOLOGIES.md`](docs/reference/TYPOLOGIES.md) are generated from the code
  (`tools/gen_param_catalog.py --write`).
- **Agents and contributors:** read [`AGENTS.md`](AGENTS.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md)
  before changing code.
- **Data is separate from code.** Git carries source and curated evidence; raw simulation data
  (`dataset/`, `cache/`, `runs/`, `system_runs/`) does not travel with a pull. Preserve those
  folders when updating, and see the
  [data runbook](docs/guides/COLLABORATOR_PULL_RUNBOOK_2026-11-02.md) for snapshots. Explorer needs the
  [Explorer data bundle](docs/guides/EXPLORER_DATA_BUNDLE.md).
- **Evidence:** every measured claim has a dated write-up under [`docs/evidence/`](docs/evidence/).

License: **AGPL-3.0-or-later**.
