# What each tool has

Compared on 2026-12-25: Boundary Lab `main` at `5033c9d` (version 0.5.1, BEAT Engine 0.15.0) against HornFab `c417557`.
Read from both source trees and from running both. `E1` to `E17` point to the
[evidence folder](../../evidence/boundary_lab_integration_2026-12-25/README.md).
Boundary Lab paths are relative to [JWSound/boundary-lab](https://github.com/JWSound/boundary-lab), HornFab paths to this repo.

**Short version**

- **Missing here, solved there:** the air inside the box, real motors, foam, phase plugs, seeing the sound anywhere, max SPL, array files.
- **Missing there, solved here:** goals, scoring, automatic search, a horn library, a memory of every solve, night runs, picking whole speakers.
- **Built twice:** the horn solver, the plots, the crossover tuner, the field viewer. That is where our effort can shrink.

How to read the last column: **Theirs** = stop building it, use Boundary Lab. **Ours** = keep, this is our value.
**Both** = each keeps a different half.

## A. What we are missing

| Job, in speaker terms | Boundary Lab | HornFab today | Who should own it |
|---|---|---|---|
| **Air inside the box.** Ports, chambers, bandpass, scoops, tapped horns, joined to the outside | Full 3D: `src/blab/solvers/coupled_backend.py`, `src/blab/physical_compiler.py`. Examples: `SKRAM`, `F2B_FLH`, `2x12_CRAM`, `S218BP`, `Multi_region_SAWMOD` | Outside surfaces only. Box bass is a simple calculator: `tools/bassbox.py`, `hornlab_search/system/bass_reference.py`. Our bridge can already ask Boundary Lab for the full version (E11, E12) | Theirs |
| **A real cone driver in the model.** Volts in, motor, impedance, excursion out | `src/blab/ui/component_editor.py`, `src/blab/driver_text.py` | A box calculator with impedance, excursion and port speed, no 3D: `tools/bassbox.py`. For the full model we send driver values into theirs: `hornlab_search/system/boundarylab/motor_map.py` | Theirs |
| **Damping as a material.** Foam, wool, wall lining | Nine book presets plus custom: `src/blab/acoustic_materials.py`, `src/blab/ui/material_editor.py` | Nothing in the code | Theirs |
| **Inside a compression driver.** Phase plug channels, wall losses | Interior solve plus a pass or fail report on phase and mode purity: `src/blab/fem_validation.py`, example `compression_driver` | Nothing for the inside. A simple driver-on-horn model: `hornlab_search/driver/compression.py` | Theirs for physics, ours for search |
| **See the sound anywhere.** Slices inside and outside, particle speed, flow arrows, animation | `src/blab/observation_planes.py`, `src/blab/ui/observation_plane_viewport.py` | Outside pressure only, single archived horns, slow: `hornlab_search/gui/field_bridge.py` | Theirs |
| **Hands-on EQ and crossover after one solve.** Up to 32 bands per channel | `src/blab/channel_synthesis.py`, `src/blab/ui/peq_dialog.py` | LR filters, delay, polarity, gain, and EQ on the woofer only: `hornlab_search/system/dsp.py`, `hornlab_search/gui/data_hw_dsp.py` | Theirs for hands-on |
| **Max SPL.** Xmax or power limit, whichever comes first, from the full model | `src/blab/max_spl.py`, `src/blab/ui/max_spl_plot.py` | Simple versions: `tools/bassbox.py`, `hornlab_search/driver/compression.py`, `hornlab_search/meh/limits.py` | Theirs |
| **Files for array prediction** | `.blabsp` packages in three levels of detail: `src/blab/speaker_package.py`. Read by the separate Boundary Lab Deploy app | Reads the package header only: `hornlab_search/system/boundarylab/import_results.py` | Theirs |
| **Bring in any CAD mesh**, repair it, reload when it changes | `src/blab/ui/main_window/mesh_workflow.py`, `src/blab/mesh_clean.py`, `src/blab/interface_conform.py` | Our own horns only | Theirs |
| **Runs on more hardware.** NVIDIA, AMD, Apple, plain CPU, or another computer | `src/blab/solvers/registry.py`, `src/blab/server.py` | NVIDIA and CPU, a Mac path, and RunPod scripts: `hornlab_search/solve/base.py`, `tools/cloud/runpod_ctl.py` | Theirs |
| **An app other people can install** | Project files that carry solved results: `src/blab/project/io.py`. Signed installer on sale | A source checkout on one PC | Theirs |

## B. What we add

Checked by searching their source on 2026-12-25: there is **no goal, no score, no optimizer and no archive of designs** in Boundary Lab.
The only optimizer call picks a curve shape in the balloon window (`src/blab/ui/balloon.py`).

| Job, in speaker terms | HornFab | Boundary Lab | Who should own it |
|---|---|---|---|
| **State a goal.** Angle, band, size, one constant beam width | `hornlab_search/config.py`, `hornlab_search/targets/spec.py`, 50 files in `examples/briefs/` | None | Ours |
| **Score it.** One number, same rules every time, re-scorable later | `hornlab_search/objective/scalar_v11.py`, `hornlab_search/objective/replay.py`, `hornlab_search/metrics/` | None | Ours |
| **Invent horns.** CMA-ES, quality-diversity maps, Bayesian and Pareto search | `hornlab_search/search/cma.py`, `hornlab_search/search/cma_me.py`, `hornlab_search/bo/`, `hornlab_search/studies/` | None in public. The author says they work with evolutionary methods (see note) | Ours, talk to them |
| **A horn library.** 53 catalogued types: tractrix, Le Cleac'h, biradial, Salmon, hybrids, sculpted | `examples/catalog.yaml`, `hornlab_search/design/generators/` | Ath waveguides and one ported box: `src/blab/ath.py`, `geometry_providers/vented_enclosure/provider.json` | Ours |
| **Memory.** 73,878 published solves, look up what was tried and why it failed | `hornlab_search/explorer/`, `hornlab_search/design_intelligence/`, `hornlab_search/dataset/` | Hold the right mouse button to see the previous solve | Ours |
| **Work all night, unattended** | `tools/night_queue/`, `hornlab_search/search/gpulock.py`, `hornlab_search/solve/worker.py` | One solve at a time with the window open | Ours |
| **Pick a whole speaker.** Horn, woofer, box, spacing, crossover, cost | `hornlab_search/system/speaker_score.py`, `hornlab_search/system/crossover_study.py`, `hornlab_search/components/` | Solves one you already chose | Ours |
| **Design multi-entry horns** | `hornlab_search/meh/`, `hornlab_search/objective/scalar_meh.py` | Can solve one (`Multi_region_SAWMOD`), cannot design one | Ours |
| **Driver catalogue with sources.** 24 compression drivers, 19 cones | `drivers/catalog/`, `drivers/catalog_extensions/`, `examples/drivers/` | Imports one driver from a text file | Ours |
| **Room to coverage angle** | `hornlab_search/targets/venue.py` | None | Ours |
| **Files to build from** | STEP export: `hornlab_search/mesh/export_solid.py`, `tools/cad/` | Plots and data | Ours |
| **Sources and settled findings** | `docs/knowledge/`, `hornlab_search/research/` | User docs | Ours |

**Note on their optimizer work.** Boundary Lab's author (John White, JW Sound) gave a University of Salford webinar on 25 November 2026.
Its abstract covers "numerical optimization of acoustic structures, including the choice of objectives", and the bio says recent work uses
"topology optimization and evolutionary algorithms to explore large design spaces via GPU acceleration" **[verified, page read 2026-12-25]**.
CMA-ES is an evolutionary algorithm. The algorithm alone is not our edge. The library, the scoring rules and the memory are.

## C. Built twice

| Job | Theirs | Ours | Same answer? | What to do |
|---|---|---|---|---|
| **Solve a horn from the outside** | BEAT Engine 0.15.0 | Fork `hornlab-beat-bem` at `38e5b1f`, called by `hornlab_search/solve/beat.py` | **Yes.** 11 horn types, 0.0000 dB apart on CPU (E1) | In the window, theirs. For nights, move to theirs once a GPU test passes, then freeze ours |
| **Build a box** | `geometry_providers/vented_enclosure/enclosure/backend.py` | We already call theirs: `hornlab_search/system/speaker_solve.py` | Same code | Keep calling theirs |
| **Beam maps, balloon, spinorama** | `src/blab/ui/plots.py`, `src/blab/ui/balloon.py`, `src/blab/spinorama.py` | `hornlab_search/gui/static/charts.js`, `hornlab_search/gui/static/balloon.js`, `hornlab_search/metrics/spinorama.py` | Horizontal and vertical cuts, yes (E2) | **Both.** Ours for flipping through hundreds, theirs for the deep look |
| **Crossover** | Hands-on, live | Automatic: thousands of combinations, `hornlab_search/system/crossover_study.py` | Not compared | **Both.** We search, then write the answer into their channels |
| **Sound-field viewer** | Inside, outside, 3D, animated | Outside only | Not compared | Stop extending ours |
| **Add up parts solved separately** | `.blabsp` packages and Deploy | `hornlab_search/system/component_assembly.py`, research only | Not compared | Freeze ours, use their file format |
| **Mesh checks** | `src/blab/mesh_topology.py`, `src/blab/mesh_quality.py` | `hornlab_search/mesh/topology.py` | Not compared | **Both.** Ours before GPU time, theirs on import |
| **Solve on another computer** | `src/blab/server.py` | `tools/cloud/runpod_ctl.py` | Works with our search (E4, E5) | Theirs |
| **The window** | Desktop app | Browser app: `hornlab_search/gui/server.py` | Different jobs | **Theirs is the main window** (owner direction, 2026-12-25). Ours stays in the browser for library, goals and nights |

## D. Nobody has it

| Gap | Why it matters |
|---|---|
| **A microphone check.** No HornFab speaker has been compared with a measured one | Two solvers agreeing proves the maths, not the box on your bench. Boundary Lab has an open pull request for importing measurements ([#96](https://github.com/JWSound/boundary-lab/pull/96)) |
| Cone breakup, panel vibration | Sets the real top end of a woofer. Both assume a rigid piston |
| Distortion, heat, power compression | Both tools are linear |
| Passive radiators, passive crossovers | Named as not supported in their `docs/Model Assumptions.md` |
| The room | Both stop at free air |

## E. How big each one is

| | Lines of Python | Share of HornFab |
|---|---:|---:|
| Boundary Lab, all of `src/blab` | 58,565 | |
| HornFab, all of `hornlab_search` | 214,670 | 100% |
| Shapes: `design`, `mesh`, `geometry`, `targets` | 32,720 | 15% |
| Brain and memory: `objective`, `metrics`, `search`, `bo`, `studies`, `surrogate`, `dataset`, `explorer`, `design_intelligence`, `research`, `report` | 89,933 | 42% |
| Solver and speaker physics: `solve`, `system`, `driver`, `components`, `meh`, `compare` | 57,559 | 27% |
| Our browser app: `gui` | 29,548 | 14% |
| Top-level files | 4,910 | 2% |

**More than half of HornFab (57%) has no counterpart in Boundary Lab.** The 27% physics slice is where the overlap sits, and only part of
that slice overlaps. Lines are a rough size, not a measure of quality.

## F. Every Boundary Lab function, and what we would use it for

From their User Guide, docs and command help at `5033c9d`. Rows with an E number were also run here on 2026-12-25; the others were read, not run.

| Where | Function | Use for HornFab |
|---|---|---|
| Generator | Ath text editor, tabs per design, plugins through **Edit > Generator Plugins** | Our panel lives here (E7 to E9, E14, E15) |
| 3D Mesh Preview | Every mesh, moving parts in blue, openings in green, motion arrows, isolate inside or outside, unknown counts | See the whole speaker before solving |
| Horizontal and vertical isobar | Beam maps, choose channels, capture contours to overlay | Goal overlay, before and after |
| On-axis response, group delay | Sum and each channel, phase | Crossover check |
| Spinorama | CEA-2034 style, 10 degree or full sphere | Compare with our speaker score |
| Acoustic impedance | Load on each diaphragm | Same quantity as our throat load, matches (E2, E5) |
| Electrical impedance, real input power | Per channel, from the full model | Replaces our box calculator's version |
| Transducer excursion, maximum SPL | Per driver, with Xmax and Pmax | New goals |
| Interface velocity, interface radiation | What each port contributes | Port noise and leakage checks |
| Balloon window | 3D balloon, slices, forward beam shape, data export | Deep look at one winner |
| All plots | Hold the right mouse button for the previous solve, live update while solving, PNG and data export | Fast A/B by eye |
| Meshes | Import, replace, scale, move, auto reload, symmetry off, X or XY | Hand-built CAD parts beside our horns |
| Channels | Voltage, trim, polarity, delay, high and low pass, 32 EQ bands, normalization, applied without re-solving | Receives our crossover answers |
| System > Regions | Outside air, inside air, foam (JCA or JCAL, rigid or limp) | Box, port, damping |
| System > Boundaries | Rigid, moving, opening, tube end, lined wall | Mostly set by the bridge |
| System > Interfaces | Join inside and outside meshes | Set by the bridge (E11) |
| System > Components | Prescribed motion or electrodynamic driver, semi-inductance, small sealed rear chamber, driver text files | Fed from our driver catalogue |
| Observation planes | SPL, phase, pressure, particle speed, flow arrows, animation, inside and outside together | The slice picture in E12 |
| Project | `.blab` package with results, project settings, snapshots proposed in [#95](https://github.com/JWSound/boundary-lab/pull/95) | The shared file between both tools. Holds horn, box and solves (E15, E16) |
| Command line | `blab project validate, solve, evaluate-fem, compare-fem, export-speaker, speaker-preflight`; `blab results inspect, query, report, plane, domain` | Our agents drive it without the window |
| Server | `blab server`, one job at a time over the network, token optional | Solve on another machine (E4, E5) |
| Plugin interface | Generate shapes, own panel, start solves, read results | The main road between both tools (E7 to E9, E14, E15) |
| Speaker packages | Levels 1 to 3 for the Deploy app | Finished speakers into arrays |
| MCP automation | Proposed, not merged: [#90](https://github.com/JWSound/boundary-lab/pull/90) | Agents could drive the open window |
