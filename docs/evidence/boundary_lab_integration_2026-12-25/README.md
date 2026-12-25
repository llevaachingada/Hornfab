# HornFab on today's Boundary Lab: what ran and what came out (2026-12-25)

Evidence for the [integration packet](../../handoffs/boundary_lab_integration_2026-12-25/README.md).
**Nothing in `hornlab_search/`, the installed packages or the archive was changed.** Every run used throwaway copies in a cloud container.

**What it shows**

- Our horns, scoring and search run on today's Boundary Lab engine and give the same answers as our own engine.
- A HornFab panel works inside the real Boundary Lab window.
- The bridge we wrote in November still works, unchanged, up to a whole speaker with the air inside the box.

**What it does not show**

- Nothing ran on a GPU or on Windows. Your RTX 4060 is untested with their engine. That is the biggest open question.
- **Same family:** our engine is a patched copy of theirs. Matching numbers prove the two are interchangeable. They do not prove either one
  matches a microphone.
- Coarse meshes, low frequencies (4 kHz and below), a toy goal. The scores here say nothing about which horn is good.
- No test suite of either project was run for this packet.

## Setup

| | |
|---|---|
| Date | 2026-12-25, UTC |
| Machine | Linux container, 4 CPU cores, 15 GB, no GPU. Python 3.13, Julia 1.12.6. Desktop tests on a virtual screen |
| Boundary Lab | `main` at `5033c9d7` (2026-12-23), version 0.5.1, with the BEAT Engine 0.15.0 wheel it pins |
| HornFab | `c4175579` (2026-12-24), with its pinned forks: `hornlab-beat-bem` `38e5b1f8`, mesher `55da4f46` |
| Goal used in the loops | [toy_brief.yaml](probes/toy_brief.yaml): 75 x 60 degrees, 700 to 1600 Hz. Plumbing test only |

Logs are in [logs/](logs). Blank lines and the mesher's `[hornlab-mesher]` notices were removed from logs 01, 02, 10 and 15, lines in 01, 15 and 16
were cut for length, and log 14 is a short extract of a long JSON report. Nothing else was edited. The scripts in [probes/](probes) are test
rigs, not product code. Their command lines are below under "Run it again".

## E1. Eleven horn types, two engines, same answer

Same mesh to both. `H` and `V` are the largest difference anywhere on the horizontal and vertical cuts, `sphere` the same for the whole
sphere above -30 dB, `J` is our score on each engine. [Log](logs/02_eleven_horn_types.log), [proof they are two separate installs](logs/01_two_different_engines.log).

```text
conical                         1   252 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 6e-08 | J  172.610  172.610 (-0.0000) |   0.7 s ours   0.7 s upstream
tractrix                        1   158 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 1e-07 | J  163.327  163.327 (-0.0000) |   0.2 s ours   0.2 s upstream
rosse_baseline                  1   977 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 4e-08 | J   27.826   27.826 (+0.0000) |   1.2 s ours   1.2 s upstream
biradial_keele                  1   391 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 4e-08 | J  158.231  158.231 (-0.0000) |   0.4 s ours   0.4 s upstream
lecleach_iwata_ar               1   476 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 5e-08 | J  139.466  139.466 (-0.0000) |   0.5 s ours   0.5 s upstream
hyb_osse_h_tractrix_v           1   177 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 5e-08 | J  192.284  192.284 (+0.0000) |   0.2 s ours   0.3 s upstream
grid_ellipse                    1   270 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 7e-08 | J  172.267  172.267 (-0.0000) |   0.3 s ours   0.3 s upstream
lecleach_asym_odd            1234  2586 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 8e-08 | J   41.860   41.860 (+0.0000) |   2.0 s ours   2.1 s upstream
hl__crowe_x_osse_cd_v7          1  2040 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 8e-08 | J    9.185    9.185 (-0.0000) |   3.7 s ours   3.9 s upstream
salmon_x_shape                  1   633 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 3e-08 | J   59.165   59.165 (-0.0000) |   0.7 s ours   0.7 s upstream
icw_rollback                    1   292 tri | H 0.0000 V 0.0000 sphere>-30dB 0.0000 dB | z 3e-08 | J   57.137   57.137 (-0.0000) |   0.3 s ours   0.3 s upstream
totals {'ours': 10.1, 'up': 10.7}
```

[measured] Four frequencies, 630 to 1600 Hz, CPU. Speed is equal on CPU: 10.1 s against 10.7 s in total.

## E2. The same horn through Boundary Lab itself

Our `ab-bl` tool from November, unchanged: it wrote a Boundary Lab project, Boundary Lab solved 21 frequencies from 400 to 4000 Hz, our tool
compared. All rows pass at 0.00 except two. [Full table](logs/11_ab_tool_compare.log).

```text
WARNING: the Boundary Lab run recorded a different mesh hash than the handoff mesh (the friend used another mesh?)
Directivity index                                                          0.5    PASS 0.04/0.03    PASS 0.04/0.03               n/a               n/a  PASS
Balloon difference (RMS over 1500 equal-area directions, above -30 dB)       2    PASS 0.48/0.25    WARN 2.03/1.56               n/a               n/a  WARN
```

Both warnings are ours, not Boundary Lab's. The mesh warning fires because the tool expects the full mesh and the quarter mesh was used.
The balloon warning comes from filling in between the points of two different sphere grids. When Boundary Lab solved at our exact 1,035 sphere points, the
largest difference was 0.0034 dB [measured, output not kept as a log]. Both are logged in `docs/ISSUES.md`.

## E3. Boundary Lab's CPU solves can go 2.4 to 2.9 times faster

One solver option, same mesh, almost no change in the result. [Log](logs/12_speed_check.log).

```text
  1264.9 Hz | operator_matrices assembly 7.93 s | direct_system assembly 2.71 s (2.9x) | max H-cut change 0.00077 dB
  2004.8 Hz | operator_matrices assembly 7.33 s | direct_system assembly 2.80 s (2.6x) | max H-cut change 0.00068 dB
  2831.8 Hz | operator_matrices assembly 7.82 s | direct_system assembly 2.76 s (2.8x) | max H-cut change 0.00125 dB
  4000.0 Hz | operator_matrices assembly 7.46 s | direct_system assembly 3.06 s (2.4x) | max H-cut change 0.00248 dB
```

Boundary Lab picks the slow one on CPU on purpose (`src/blab/solvers/coupled_backend.py`, near line 410) and the BEAT docs say so. The reason is not
stated, so ask before calling it a bug. It only helps outside-only solves: a whole speaker with air inside gave the same result and the same
internal setting both ways ([log](logs/16_whole_speaker_fast_option.log)).

## E4. A search loop on a Boundary Lab server

No Boundary Lab code imported, only its network interface. [Log](logs/10_search_on_boundary_lab_server.log).

```text
server: ready ['beat_cpu'] | request schema 1
31 horns in 75 s after the seed. seed J 14.162 -> best J 5.942
```

## E5. HornFab's real `search()` on a Boundary Lab server, then the same horns on our engine

One 57-line adapter ([blab_server_backend.py](probes/blab_server_backend.py)) behind our existing solver plug point. The run wrote a normal
HornFab run folder. [Log](logs/08_real_search_same_scores.log).

```text
8443a5763be5 J boundary-lab 14.2046 own 14.2044 diff +0.0002 | nf 12 | max dB diff H 0.0003 V 0.0004 sphere 0.0027 (above -30 dB: 0.0007) | z_throat rel 1.5e-05
c54661892c59 J boundary-lab 96.9973 own 96.9944 diff +0.0028 | nf 12 | max dB diff H 0.0002 V 0.0003 sphere 0.0125 (above -30 dB: 0.0010) | z_throat rel 7.1e-06
16905720dfc2 J boundary-lab 25.8177 own 25.8169 diff +0.0007 | nf 12 | max dB diff H 0.0001 V 0.0001 sphere 0.0006 (above -30 dB: 0.0006) | z_throat rel 5.6e-06
```

The tiny differences here, and zero in E1, come from the slow option in E3. Six horns is a plumbing test, not a search-quality test.

## E6. Their engine without Boundary Lab

The BEAT Engine is its own package and can be driven directly. [Log](logs/06_engine_direct.log).

```text
h max dB difference against the same horn through the BL server: 0.00026
v max dB difference against the same horn through the BL server: 0.00040
blab imported: False | beat_engine 0.15.0 | mode direct_system | start 1.9 s, solve 3.7 s for 12 frequencies
```

The cleaned-up version, used for E1, is two small files: [engine_request.py](probes/engine_request.py) and
[beat_engine_backend.py](probes/beat_engine_backend.py).

## E7. The HornFab plugin loads through Boundary Lab's own plugin system

[Log](logs/03_plugin_loads.log). The whole test plugin is 148 lines ([plugin/](probes/plugin)).

```text
catalog: [('hornfab.horns', 'Enabled')]
generated + staged in 2.2 s; meshes ['HornFab_horn']; boundaries [('SD1D1001', 'moving'), ('SD1G0', 'rigid')]; components ['ideal_velocity_source']
bad shape refused in-app with: ValueError - HornFab refused this shape: GeometryInvalidError: OSSE: key 'r0_mm': must be > 0, got -5.0
```

## E8. What a plugin may ask for

[Log](logs/04_what_a_plugin_may_ask.log).

```text
no request                     accepted | project symmetry now 'off' | mesh the solver gets: 6740 triangles
asks for quarter symmetry      accepted | project symmetry now 'xy' | mesh the solver gets: 1685 triangles
asks for its own frequencies   refused  | ValueError: Unknown configuration_patch fields: frequency
asks for sphere samples        refused  | ValueError: Unknown configuration_patch fields: project_preferences
```

So a plugin gets quarter symmetry by itself. The frequency list and the sphere samples (needed for our DI and score) must come from the user or
from a project file we write.

## E9. A search running inside the real Boundary Lab window

[Log](logs/09_search_inside_boundary_lab_window.log). Columns: score, seconds to build, to solve, to score.

```text
window open Boundary Lab Beta 0.5.1
  21.3s  try 0 ['14.02', '1.98', '14.80', '0.17']
  33.2s  try 1 ['184.24', '1.82', '9.81', '0.16']
  41.0s  try 2 ['22.75', '1.66', '6.03', '0.16']
  48.6s  try 3 ['17.51', '1.46', '5.90', '0.15']
  58.7s  try 4 ['8.65', '1.59', '8.45', '0.16']
phase idle | status: Done. 4 tries. Best 8.65, started at 14.02 | total 60.9 s
```

![The real Boundary Lab window with a HornFab panel on the left, a horn in the middle and its beam map on the right](images/hornfab_panel_in_boundary_lab.png)

The horn shown is the best one from E4, solved again in the window at 22 frequencies.

## E10. A horn keeps its name inside a Boundary Lab project

[Log](logs/05_horn_identity.log). This closes the gap recorded in `NOTES_FOR_SENIOR.md` near line 2037 ("nothing in a Boundary Lab case links the
installed assembly to the horn").

```text
identity survives save and load without the plugin installed: True | provider hornfab.horns
kept on save: {'design_hash': '8443a5763be5', 'brief': 'osse_75x45'}
reaches the compiled system: {'design_hash': '8443a5763be5', 'brief': 'osse_75x45'}
```

## E11. Our November bridge still works on today's version: a ported box

Written against `15f9a89` (126 commits ago), run unchanged against `5033c9d`. [Bridge log](logs/07_old_bridge_today.log), [solve log](logs/14_ported_box_lane.log).

```text
found: True | version ['0.5.1'] | commit ['5033c9d'] | missing: ()
cabinet from Boundary Lab's generator: ok=True in 1.0 s | meshes [('interior', 'fem_volume'), ('exterior', 'bem_surface')]
stage ok=True valid=True returncode=0
solve status=complete backend=beat_cpu returncode=0
```

Three frequencies with the air inside, a real motor and the port. The result carries the driver's impedance (5.85 ohm at 250 Hz) and cone
travel (0.056 mm peak at 250 Hz, 2.83 V) [measured].

## E12. A whole speaker: HornFab horn on a ported box

Same unchanged bridge. [Log](logs/15_whole_speaker.log).

```text
HornFab horn: 2638 triangles, closed full body, 802 x 642 x 266 mm, 1.7 s
staged by our bridge: ok=True valid=True in 3.0 s
Solving 1/3 (500 Hz) · 0:09 elapsed
Solving 2/3 (800 Hz) · 0:16 elapsed
Solving 3/3 (1200 Hz) · 0:22 elapsed
reader accepted: BLHeadlessResult
```

[measured] About 7 s per frequency on 4 CPU cores: 2,328 outside and 3,368 inside unknowns, both drivers solved together. Not comparable with
the 22 to 35 s in older docs, which used another machine, another mesh and an older engine.

![Side slice through the speaker: a standing wave inside the box at 370 Hz, and waves leaving the horn at 1200 Hz](images/slice_through_speaker.png)

Drawn from Boundary Lab's own `results plane` output for this solve. Colour strength is compressed so the quiet parts stay visible.

![The same speaker open in the real Boundary Lab window, with the woofer's impedance curve](images/whole_speaker_in_boundary_lab.png)

One small thing found: our bridge does not give the horn its own channel, so Boundary Lab refuses the impedance and max SPL plots
("Electrical reports require electrodynamic drivers on voltage-only channels"). Giving each driver its own channel in a copy of the project
fixed the impedance plot above. The generator pane in that picture says the box plugin is missing only because the test window started
without it.

## E13. Opening a HornFab speaker straight in Boundary Lab

Their app accepts a project file when it starts (`src/blab/gui.py`), so an "Open in Boundary Lab" button is "write the project, start the app".
Both projects opened with no messages on screen. [Log](logs/17_open_from_command_line.log).

```text
-- a HornFab horn (written by our November exporter)
window: Boundary Lab Beta 0.5.1 | project open in it: horn_symmetric.blab.json
messages on screen: []
opened by the app's own command line in 6.4 s
project file untouched: True
-- a whole speaker: HornFab horn on a ported box (staged by our November bridge)
window: Boundary Lab Beta 0.5.1 | project open in it: case.blab.json
messages on screen: []
opened by the app's own command line in 5.3 s
project file untouched: True
```

## Run it again (reconstructed command lines)

Paths are placeholders. Boundary Lab and HornFab each need their own Python environment.

```bash
export JULIA_DEPOT_PATH=<depot> PYTHONPATH=<hornfab checkout>:<this folder>/probes HORNLAB_BEAT_FORCE_CPU=1
```

```bash
python probes/families_parity.py <out> typologies/conical.yaml typologies/tractrix.yaml rosse_baseline.yaml
```

```bash
BOUNDARY_LAB_HOME=<boundary-lab checkout> python tools/system/real_bl_lane.py --real --solve --json --store <out>
```

```bash
python probes/whole_speaker_probe.py <boundary-lab checkout> <out>
```

The other probes state their arguments in their first lines. `probes/engine_request.py` is the only file that knows both sets of conventions.

## Sources

All read on 2026-12-25.

Boundary Lab source and docs: https://github.com/JWSound/boundary-lab
BEAT Engine source and docs: https://github.com/JWSound/BEAT_Engine
Boundary Lab open pull requests: https://github.com/JWSound/boundary-lab/pulls
Salford webinar page (25 Nov 2026, abstract and bio): https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/
Boundary Lab installer listing: https://www.jwsound.live/store/p/boundary-lab-installer
Boundary Lab forum thread, blocked automated reading, not used: https://www.diyaudio.com/community/threads/boundary-lab.440847/
