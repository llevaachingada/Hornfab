# HornFab on today's Boundary Lab: what ran and what came out (2026-12-25)

Evidence for the [integration packet](../../handoffs/boundary_lab_integration_2026-12-25/README.md).
E1 to E17 used test rigs and changed nothing in `hornlab_search/`. **E18 to E24 test the finished link.** E1 to E25 used throwaway copies in a cloud container. **E26 to E30 ran on the owner's Windows PC with its RTX 4060.**

**What it shows**

- Our horns, scoring and search run on today's Boundary Lab engine and give the same answers as our own engine.
- A HornFab panel works inside the real Boundary Lab window.
- The bridge we wrote in November still works, unchanged, up to a whole speaker with the air inside the box.
- **Added later the same day (E14 to E17), for the owner's direction that Boundary Lab is the main window:** a horn goes from our browser app into their open
  window and comes back solved and scored, a whole speaker lives in one of their project files, and a horn we already solved opens with its plots drawn.

**What it does not show**

- E1 to E25 did not run on a GPU or on Windows. E26 and E27 did, and closed that question.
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
were cut for length, and log 14 is a short extract of a long JSON report. The solver's progress lines were removed from logs 18 and 22, and logs 20
and 25 are extracts. Nothing else was edited. The scripts in [probes/](probes) are test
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

## E14. One horn, there and back, live

HornFab's real browser app, unchanged, plus four web calls and one button added from outside
([link_service.py](probes/link/link_service.py)). Boundary Lab's real window with a new test panel, 125 lines of Python
([plugin/](probes/link/plugin)). Click in the browser, horn appears in Boundary Lab, press Boundary Lab's own Solve button, the solve and score
come back. Then move a slider in Boundary Lab and do it again. [Log](logs/18_horn_there_and_back.log).

```text
1798174793.231 browser: pressed "Open in Boundary Lab"
1798174796.091    8.5s horn arrived and is drawn 8f862f6e1223 arrived at 1798174793.301
1798174799.236   11.6s pressing Boundary Lab's own button: Solve (F5) enabled True
1798174889.594  102.0s solve and score came back in 90.4 s: (7.8061951868488455, '8f862f6e1223', False)
1798174894.149  106.5s slider moved in Boundary Lab: g_a_v_deg -> 22 ° | rebuilt True
1798174980.815  193.2s solve and score came back in 85.2 s: (9.396821425778084, '9c700cd621f3', True)
1798174982.555  194.9s dialogs seen: 0
page errors: 0
```

[measured] Drawn 2.9 s after the click. The horn travels as 4,287 bytes, the solve comes back as 73,136 bytes. 12 frequencies, 500 to 1600 Hz, 4 CPU cores.
The edited horn came home as a new horn with its own id. HornFab's own engine had solved the same horn in 18.5 s on this machine (from the run's own record, not kept as a log); most
of the difference is the slow CPU setting in E3 [inferred].

The run is called `hybrid_75x60_night`, but it is a 3-try daytime test on the CPU, not a real night.

![HornFab's browser app with the new button, showing that Boundary Lab is open and what came back](images/hornfab_app_with_button.png)

![The same horn in Boundary Lab, solved there and scored by HornFab](images/horn_solved_and_scored.png)

**Same horn, two scores: 7.92 at home, 7.81 back from Boundary Lab.** The beams are the same. The sphere samples are not.
[Log](logs/19_same_horn_two_scores.log).

```text
H: biggest difference 0.0434 dB absolute, 0.0004 dB relative to on axis
stored solve, HornFab's own engine                         J 7.9248 | DI [ 8.13  8.82  9.54 10.27 10.94 11.45 11.75 12.   12.23 12.19 11.82 11.68]
Boundary Lab solve, its sphere points, equal weights       J 7.8062 | DI [ 8.09  8.77  9.48 10.2  10.85 11.35 11.64 11.88 12.1  12.07 11.71 11.58]
Boundary Lab beams with HornFab's sphere points            J 7.9280 | DI [ 8.17  8.86  9.58 10.32 10.99 11.5  11.8  12.04 12.27 12.23 11.86 11.73]
```

The constant 0.043 dB is air density: 1.21 there, 1.2041 here. **Whose DI is closer?** The same horn on HornFab's own engine with more and more sphere
points, at 500, 943 and 1600 Hz ([log](logs/20_sphere_points_compared.log)):

```text
512 sphere points, grid [16, 32] DI [ 8.129 11.753 11.684] 6 s
2048 sphere points, grid [32, 64] DI [ 8.096 11.667 11.602] 6 s
8192 sphere points, grid [64, 128] DI [ 8.089 11.648 11.584] 7 s
```

[measured, one horn, three frequencies] It settles on Boundary Lab's numbers (8.09, 11.64, 11.58). HornFab's normal 512-point grid reads DI 0.04 to
0.11 dB high. Small, but only one horn was checked. Both apps need one rule before their scores share a ranking.

## E15. A whole speaker as one Boundary Lab project

Boundary Lab's own Vented Enclosure plugin in one tab (600 x 620 x 420 mm, 330 mm cone, its default motor), our horn in the next, sent from the
browser. Solved together, saved with results, horn edited in its own tab. [Log](logs/22_box_and_horn_one_project.log).

```text
   2.7s Boundary Lab built its box: True ['a930cafc82d7/driver']
   8.0s horn from the HornFab app arrived: ['8f862f6e1223'] | parts now: ['a930cafc82d7/driver', '913e78873dad/source']
  12.7s horn moved on top of the box: (0.0, 556.0, -268.0) mm
 117.4s saved with results: True 359 KB
 120.4s horn edited in its tab: g_a_h_deg 34.4 ° | rebuilt True | position kept (0.0, 556.0, -268.0) | parts ['a930cafc82d7/driver', '913e78873dad/source'] | channels {'a930cafc82d7/driver': 'woofer', '913e78873dad/source': 'horn'}
 120.4s dialogs seen: 0
```

[measured] 3 frequencies, 100 to 800 Hz, 103.3 s for the solve, air inside the box included. The two channels were set by the test script, not by the plugin.
The horn's score in this log means nothing: 3 frequencies, mostly below the goal's band.

A new window then opened the saved file: both tabs live, the solve there, nothing solved again. [Log](logs/23_speaker_file_reopened.log).

```text
   1.8s opened in 0.8 s | tabs: [('15 inch ported box', 'blab.vented_enclosure', 'live'), ('HornFab horn', 'hornfab.link', 'live')]
   1.8s stored solve: 3 frequencies, complete True, status completed, engine beat_cpu | solving now: False
```

![Boundary Lab's own ported box in one tab and a HornFab horn in the next, drawn as one speaker](images/horn_and_box_one_project.png)

**What failed first.** The plugin from E7 answers with one mesh. That works alone but is refused once a box is in the project
([log](logs/21_box_and_horn_old_answer_refused.log)). The new panel answers the way Boundary Lab's own box plugin does, and that works in any order.

```text
   7.1s DIALOG ErrorDialog Geometry generation failed ['Generated mesh is not assigned to the physical system; configure its mesh resource first.', 'Generated mesh is not assigned to the physical system; configure its mesh resource first.']
```

## E16. A horn HornFab already solved, opened with its plots drawn

HornFab's stored solve, converted and written into a `.blab` file, then opened in a new window. Nothing was solved again. The conversion was checked
against Boundary Lab's own solve of the same horn first, phase included. [Log](logs/24_stored_solve_opens_with_plots.log).

```text
  500.0 Hz  donor over stored: level +0.0431 dB, spread 0.0003 dB, phase -0.001 deg
 1600.0 Hz  donor over stored: level +0.0431 dB, spread 0.0002 dB, phase -0.001 deg
wrote night.blab 250 KB, 12 frequencies, front half only: that is what HornFab stores
   1.7s opened in 0.7 s | tabs: [('waveguide', 'ath', 'live'), ('design', 'hornfab.link', 'live')]
   1.7s stored solve: 12 frequencies, complete True, status completed, engine hornfab_archive | solving now: False
```

![A HornFab solve in Boundary Lab's own beam map, without solving again](images/stored_solve_opened.png)

The map stops at 90 degrees because HornFab stores the front half only. The file was built from a project Boundary Lab had saved before; writing one
from nothing was not tried.

## E17. The browser app inside Boundary Lab's window: crashed here

Tried because it would save a window. Boundary Lab's Qt includes a web view, and the real HornFab page loads in it, alone and next to a plain 3D view. With
Boundary Lab's real window in the same program it crashed every time. [Log](logs/25_browser_app_inside_window_crashes.log).

```text
== b_with_3d
3D view up
vtk+web | loaded: [True] | title: hornlab-search
== e_bl_late
Boundary Lab up
view made
Fatal Python error: Segmentation fault
```

Cause unknown. This machine draws everything in software, so Windows may differ. **Design decision until then:** the browser app stays in the normal
browser, which is what E14 used.

## E18 to E24. The finished link

From here on the code is the product itself, not a test rig: `hornlab_search/system/boundarylab/link.py`, `hornlab_search/gui/` and
`integrations/boundary_lab/`. The installer put the panel into an unmodified copy of Boundary Lab `5033c9d`. A real HornFab server and the real
Boundary Lab window ran, and a small robot pressed Boundary Lab's own buttons and the panel's sliders. Same machine as above, CPU only. The stored horns were solved first
by HornFab's own engine with a coarser mesh (4 elements per wavelength), so they finish here. The scores say nothing about which horn is good.
[Log of the whole run](logs/26_link_final_run.log).

### E18. Three horn types, there and back

| Horn | Kind | HornFab's score | Back from Boundary Lab | Largest beam difference | Sphere |
|---|---|---|---|---|---|
| `8443a5763be5` | OSSE, quarter model, scoring v1 | 22.5462 | 22.5466 | 0.0005 dB | 0.0008 dB |
| `2a72b2c868bf` | Salmon rows with mouth ripple, half model, scoring v3 | 37.1218 | 37.1217 | 0.0005 dB | 0.0022 dB |
| `ffef21b39989` | Sculpted R-OSSE from the December campaign, quarter model, scoring v11 | 1.6977 | 1.68, not the same test | not compared | not compared |

[measured] Differences are over everything within 20 dB of the loudest point. Phase within 0.01 degrees, throat load within 0.002 percent. The mesh Boundary Lab solved
has the same sha256 as the archived one in all three. [Comparison](logs/29_there_and_back_compared.log).

The third horn's run uses 24 frequencies that no evenly spaced list lands on. Boundary Lab can only solve evenly spaced ones, so the panel says "don't rank the two". A
**change** to that horn is then compared with the same horn solved there, which is the same test:

```text
 418.6s    status: Saved in HornFab as horn eee865626139, your changed version
 418.6s    score: 1.92
 418.6s    against: Stored horn: 1.68. This one is 0.23 worse.
 418.6s    detail: Width 93° (goal 80°), height 89° (goal 50°), DI 9.9 dB
 418.6s    notes: Both horns were solved here at the same 24 frequencies, so they can be compared.
```

![The button and what came back, in HornFab's own app](images/link_button_and_results.png)

### E19. A changed horn, with the HornFab app closed

```text
 390.9s    status: Saved in HornFab as horn f4082489299b, your changed version
 390.9s    score: 14.28
 390.9s    against: Stored horn: 22.55. This one is 8.27 better.
 390.9s    detail: Width 74° (goal 75°), height 67° (goal 45°), DI 11.8 dB
```

[measured] A slider moved in the panel, HornFab's browser app was stopped, then Solve. The score still came, and the run was in HornFab's list when the app started again.

![A changed horn in Boundary Lab, scored](images/link_changed_horn_scored.png)

### E20. Save, close, open again

[measured] A saved Boundary Lab project with the changed horn opened with that horn in the panel, and a new solve was filed as the same changed horn, `f4082489299b`.
[Log](logs/27_reopened_and_scoring_killed.log).

**Bug found and fixed on the first try:** that solve had a lower top frequency, HornFab sized its mesh from it, and refused the solve as "not the same horn". The
filed run now keeps the element size.

### E21. Scoring killed half way, a night running, the app button

[measured] In the same run HornFab's process was killed while it scored:

```text
  27.2s    status: Scoring in HornFab
  27.5s    status: HornFab stopped while scoring. The solve is safe. 
```

The files stayed on disk. The next start of Boundary Lab filed them by itself, score 13.62 at 3 frequencies. [Same log](logs/27_reopened_and_scoring_killed.log).

[measured] With HornFab's GPU lock held, the panel warns that the graphics card is busy. The warning goes when the lock does. The night was a stand-in: a lock file and a live process.
[Log](logs/30_night_warning_and_symmetry_bug.log).

[measured] **Open the HornFab app** starts the app when it is closed. When it runs, the button opens this horn's run page. [Log](logs/31_app_button_and_box.log).

### E22. A quarter horn, then a half horn, in one window

Boundary Lab checks a new mesh against the symmetry the project still has, before it takes the plugin's new one. A half horn after a quarter horn is refused ([log](logs/30_night_warning_and_symmetry_bug.log)).
The plugin now goes through Off by itself, with a tiny piece that fits both. [measured] It works in both directions tried: quarter to half, and half to whole.

### E23. Beside their ported box

![A horn beside their ported box](images/link_horn_beside_box.png)

[measured] A whole horn and their ported box, one project, 2,916 points on the surfaces and 1,826 in the box air (their status bar, above), 3 frequencies, solved together. Horn and woofer have their own channels. Width, height and
DI came back. **No score:** that scoring version needs the throat load, and Boundary Lab doesn't give it in this kind of solve. The horn was left in front of the
box, not placed on it, so the numbers only prove the plumbing. [Log](logs/31_app_button_and_box.log).

**Two bugs found and fixed here:** all air in a coupled solve must have the same density, so the horn now takes Boundary Lab's own 1.21 and HornFab
converts. And their box needs symmetry Off, so the panel got a **Whole horn** tick box.

### E24. Older versions

| Version | Result |
|---|---|
| 0.5.0 (`15f9a89`, the checkout HornFab's speaker tools are pinned to) | Can't be started with a project in it. The installer refuses and changes nothing |
| 0.5.1 (release of 2026-11-21, BEAT Engine 0.9.0) | Works, but solves the whole horn: 6,796 surface points ([their status bar](images/link_release_051.png)) instead of the 1,777 in the stored quarter mesh. One horn, 3 frequencies, solved and scored. [Log](logs/28_release_051.log) |
| `5033c9d` (2026-12-23) | Works, quarter and half horns included |

### Test suite

[measured] The full offline suite (`-m "not slow and not gpu and not crosscheck and not native"`) on this container: 8,808 passed, 199 skipped, 96 failed, 29 errors. Some of those were
from this change: the new page script broke the tests that load `app.js`. After the fix every failing file ran again next to an untouched copy of the branch, and both fail on
the same tests. What is left belongs to this container, for example `4.675518308979258 == 4.6755183089792665`.

## E25. The gate as one command

`integrations/boundary_lab/gate.py` drives the real window through a robot, `robot.py`, and checks every number on HornFab's own engine. Same Linux container, CPU, Boundary Lab `5033c9d`.

[measured] First full run: **31 of 33 lines passed** ([log](logs/32_gate_first_run.log)). Beams within 0.0022 dB on all four horns, scores within 0.0004. The two failed lines were real finds:

| Failed line | Cause | Now |
|---|---|---|
| The changed V11 horn was not compared with its stored horn | It went to a window still set to 2 m by the horn before it. Its run measured at 10 m | The gate opens a fresh window when the distance differs. The panel's message now says where to set it |
| The reopened project did not hold the changed horn | The robot, not the panel: it compared a list with itself while the panel changed it. The horn was filed as the right one afterwards | Fixed in `robot.py` |

It also showed a score of `700.00` for a solve of 4 frequencies. That number is HornFab's placeholder for "not measured" (`UNMEASURED_FITNESS`). The panel now says **No score** and which range to solve.

**Not shown by E25:** Windows, a GPU (see E26), a packaged Boundary Lab, a microphone.

## E26. The gate on the owner's Windows PC and graphics card

Windows 11, RTX 4060 Laptop 8 GB (driver 610.62), Boundary Lab `5033c9d`, BEAT Engine 0.15.0 (`beat_cuda`), Julia 1.12.7, HornFab branch at `ba4e2fb6`.

[measured] `gate.py --engine beat_cuda`: **29 of 29 lines passed**, exit 0 ([log](logs/33_gate_windows_gpu.log)).

| Horn | Type | Largest beam difference | Score there | HornFab's own engine | Solve to score |
|---|---|---|---|---|---|
| `c558c5e25df7` | R-OSSE, round to rectangle morph, 7,193 points | 0.0001 dB | 1.0343 | 1.0343 | 95.5 s (first start) |
| `e914a2d42736` | December campaign best (V11, FAV-013), 4,601 points | 0.0003 dB | 0.6095 | 0.6095 | 82.8 s |
| `8ba7846b4d70` | OSSE, 2,688 points | 0.0004 dB | 10.5256 | 10.5255 | see log |
| `fd99260a1ccf` | The OSSE with one slider moved | 0.0005 dB | 12.6059 | 12.6060 | 14.8 s |

The first horn's archived solve has the same frequencies: beams within 0.0001 dB and the same score. Save, reopen, scoring killed half way, and filed again by itself all passed.

**By hand, in the real window** (computer use, settings saved by Boundary Lab itself): the app's own button opened the horn, Solve was pressed once, the beam map was drawn, the card was 100 % busy and
peaked at 1,408 MiB. After closing, no Boundary Lab, Python or Julia process of it was left.

![Solved by hand on Windows, beam map drawn](images/windows_solved_by_hand.jpg)

![The morph horn during the gate](images/windows_gate_morph_horn.png)

**Found by looking, and fixed**

| Found | Now |
|---|---|
| The robot closed its window in a way that skipped saving Boundary Lab's settings, so a normal start showed "plugin is disabled" | The robot closes the window the real way. The gate also checks that no process and no graphics memory is left behind |
| "Height 83° (goal 50°)" for a horn that holds 50°: the average included low frequencies where that goal leaves the height free | Each plane's angle and how far it wanders, only where the goal judges that plane. It now matches the app: 76° and 50° |
| Messages said Edit, Preferences for distance and balloon. In this version they are under Edit, Project Configuration | Corrected |
| The beam maps were hidden in the owner's saved window layout | Turned on once, under View |

**Settings changed in Boundary Lab's shared store** (both copies use it): HornFab ticked, solver from CPU to Nvidia CUDA, both beam maps shown.

## E27. Their engine against ours on the RTX 4060 (WP5)

**May nights move to it? Yes, for searches and verify solves.** It gave the same answers, used the same memory, cleaned up after itself, and a whole candidate took 0.77 to 1.08 times our time. On very
large meshes (above about 9,000 points) it is roughly 15 to 35 percent slower. Nothing was switched: WP6 is a separate decision.

BEAT Engine 0.15.0 (wheel sha256 `a5937ecc…`) in its own Python environment, against our fused CUDA fork `38e5b1f8`. Same mesh files, same points, same air, same sitting, one job at a time under the GPU lock.
Three frequencies (1, 4, 8 kHz), each case in a fresh process, the first run thrown away. 30 of the 60 minutes used.
[Log](logs/34_engine_test_gpu.log), [scripts](probes/wp5/).

| Case | Points | Ours, s | Theirs, s | Ratio | Largest beam gap | Card memory ours / theirs |
|---|---:|---:|---:|---:|---:|---|
| Typical search horn | 2,688 | 2.11 | 1.89 | 0.90 | 0.0017 dB | 202 / 202 MiB |
| Mid | 4,601 | 3.95 | 3.97 | 1.00 | 0.0013 dB | 316 / 330 |
| Known point | 8,919 | 11.65 | 13.51 | 1.16 | 0.0010 dB | 810 / 842 |
| Known ceiling | 15,878 | 41.25 | 47.60 | 1.15 | 0.0011 dB | 2,186 / 2,218 |
| Known ceiling | 20,152 | 58.15 | 78.38 | 1.35 | 0.0010 dB | 3,402 / 3,434 |
| Full ring, no symmetry | 10,294 | 6.45 | 6.16 | 0.95 | 0.0017 dB | 1,002 / 1,066 |

| Whole candidate, all its frequencies | Ours, s | Theirs, s | Ratio | Score ours | Score theirs |
|---|---:|---:|---:|---:|---:|
| December best (V11), 24 frequencies | 27.07 | 26.59 | 0.98 | 0.589597 | 0.589593 |
| OSSE, 24 frequencies | 12.06 | 9.34 | 0.77 | 10.756952 | 10.756953 |
| Morph, 12 frequencies, 7,193 points | 31.90 | 34.30 | 1.08 | 1.034321 | 1.034321 |

| Pass line | Limit | Measured | |
|---|---|---|---|
| Any cut, any frequency | 0.2 dB | 0.0017 dB | pass |
| Beam width | 1 degree | 0.0004 degrees | pass |
| Score, 3 stored horns | 0.01 | 0.000004 | pass |
| Time for a whole candidate | 1.15 times ours | 0.77, 0.98, 1.08 | pass |
| 20,152 points without spilling | shared memory flat | 80 MiB before and during, for both | pass |
| Card back to baseline after closing, and after a killed worker | baseline | within 5 MiB after closing, 1 MiB after a kill | pass |

- Starting cold costs more on theirs: about 33 s to start and 22 to 25 s for the first solve, against 14 s and 3 to 5 s. Once per night, not per horn.
- Our own 20,152-point case takes the same 3,402 MiB as in November.
- Two cases were measured twice, because other work on the PC overlapped their first timing. The table has the quiet repeat ([log](logs/35_engine_test_gpu_repeats.log)). The first time: 2.06 against 1.87 s (0.91) and
  35.37 against 44.05 s (1.25). Our own engine differed by 17 percent between the two, so read these ratios as plus or minus that much.
- **What it can't do that ours can** is unchanged: a source louder in the middle, and the close-surface correction. An adapter has to refuse those by name.
- Matching is not validation: ours is a patched copy of theirs.

## E28. The panel: horn list, every type, goals (stage 3)

Same PC and versions as E26. The panel has three tabs: **This horn**, **My horns**, **New horn**. Lists come from HornFab through the shared folder in about 3 s, then small pictures are drawn at low priority.

- **Types:** 60 of the 76 in the catalogue draw here. Sixteen can't be used yet and say why in the list: several drivers (6), CAD-only (4), stiff-piston throat (3), a drawing tool of their own (3).
  57 of the 60 also draw under the owner's 80 x 50 goal up to 8 kHz.
- **Goals:** 15 are offered, all with one steady angle per plane. One newer brief is left out because HornFab's own settings check turns it down today.
- **The robot's test**, from a fresh plugin install: **38 of 38 lines** ([log](logs/40_five_types_gate.log)). One goal, 80 x 50 degrees from 900 Hz to 8 kHz, picked in the panel, then five types picked and solved. Every score is within
  0.002 of HornFab's own engine and every solve is in HornFab's list of runs.

| Type | Score here | HornFab's own engine | Beams, worst | Solve to score |
|---|---|---|---|---|
| Conical | 85.9934 | 85.9934 | 0.0004 dB | 102 s |
| OSSE with a rounded-rectangle mouth | 33.4674 | 33.4676 | 0.0005 dB | 26 s |
| R-OSSE | 392.8534 | 392.8518 | 0.0003 dB | 11 s |
| Bi-Radial with an ES-450 style mouth | 18.4059 | 18.4062 | 0.0003 dB | 30 s |
| Salmon, elliptical | 151.4305 | 151.4306 | 0.0018 dB | 17 s |

These are plain starting shapes, not tuned for that goal, so the scores say nothing about the types.
Plain "OSSE" was in the list first. Its starting shape is bigger than this goal allows, HornFab refuses to score it, and so does the panel. Another type took its place.

![Every horn type with a picture](images/panel_new_horn.png)

![A type picked, judged by the goal picked before it, solved](images/panel_type_solved.png)

| Found by looking or by the gate | Now |
|---|---|
| The panel cut text off beside an open beam map | Everything wraps |
| Blank pictures showed noise | Blank |
| Plain OSSE was refused under an 8 kHz goal: its own file allows 5,000 mesh points | A goal picked here uses the production cap of 12,000. Only the refusal changes, never the mesh |
| Horns with goals to 12.7 kHz came back without a score: Boundary Lab takes whole hertz, the goal ends at 12,699.21 Hz | Frequencies within 0.2 percent carry HornFab's own number |
| A horn 60 mm wider than its goal got a score without a word: HornFab refuses only 30 percent past the limit | The panel says how much it is over |
| Horns without free dimensions were labelled "Conical" | No type is named when nothing tells it |

## E29. Whole speakers (stage 4)

System mode: freestanding horn over a ported 28-litre box, December's `wrap051`, crossover 882 Hz (horn LR2, woofer LR8). HornFab's side is the stored installed solve: two ideal stiff pistons, port shut,
28 frequencies from 300 Hz to 4 kHz at 10 m. In this table Boundary Lab's side is its own command line, at HornFab's frequencies, and its own channel code. Raw sums, nothing masked, levels set equal over 300 to 3,000 Hz.
[Tool](../../../integrations/boundary_lab/speaker_gate.py), [log](logs/36_whole_speaker_gate.log).

| Box air | Summed response against HornFab's | Horn alone | Woofer alone | Time |
|---|---|---|---|---|
| **Off** (HornFab's way) | **within 0.099 dB** (line: 0.2) | 0.027 dB | 0.032 dB | 108 s |
| On, bare box, real 10PR320 | up to 12.2 dB apart, at 673 Hz | 0.73 dB | 14.0 dB | 141 s |

[measured] The project is one file with two tabs, horn and box, both in place, the real woofer's datasheet values, and the crossover in two channels. It is built in about 10 s.

[inferred] Why box air changes it: the dip at 673 Hz and the peak at 714 Hz sit on the port's own pipe resonance (718 Hz for its length and end correction) and the box's standing waves (650, 722 and
760 Hz for its 434 x 264 x 284 mm inside). Their plugin draws a bare box, without lining, so these show at full strength. HornFab's model has no inside at all.

- A finer box mesh (14.3 and 6 mm) agreed to 0.111 dB with air off but ran out of the 8 GB with air on (13,570 surface points). At 18 and 12 mm the solve peaks at 7.8 GB.
- A horn is an ideal *velocity* source in Boundary Lab, a woofer on a voltage is close to constant *acceleration*. The horn's channel therefore carries a 1 Hz first-order low-pass.
- Not covered: cone breakup, a lined box, the horn's real driver. Cone depth, surround and cap are the box library's assumed values.

### And back: solved with the window's own button

`gate.py --only speaker` ([log](logs/38_speaker_window_gate.log)): `wrap051` opens in 16 s with the 882 Hz crossover, horn and box as two tabs. Boundary Lab's Solve button takes 167 s for 28 frequencies.
HornFab then files it as a solved speaker of its own and its own speaker score gives **3.49**, against 1.88 for HornFab's own solve without the box air. Six of six lines.

![A whole speaker solved in Boundary Lab, scored by HornFab](images/panel_whole_speaker.png)

- [measured] The two frequency lists differ: Boundary Lab spaces its own evenly, HornFab packs them round the crossover. Reading HornFab's own field at an even list moves its score by 0.03 to 0.09 (two speakers,
  28, 46 and 60 frequencies). With a bare box the resonances are sharp, and the same speaker scores 3.96 at HornFab's list and 3.49 at the even one. The panel says so. The two are never ranked together.
- [measured] The first filed solve warned of a 12% error in the rebuilt sphere. The rebuild assumed that left and right are mirror images. The mesh of the air in the box isn't even, and above 2 kHz the woofer's own
  field differs by 24 to 34% between the two sides, at a level where the crossover has long taken it out. Without that assumption the error is 0.26% at most, against HornFab's own 2,048 directions at 1, 2.5, 3.2 and 4 kHz. Solved again with that fix, the warning is gone and the score is the same 3.493 ([log](logs/41_speaker_and_night_final.log)).
- **One crash, not repeated.** The first try, on 25 December at 11:26, ended after about 80 s with CUDA error 700, an illegal memory access, inside Boundary Lab's engine, with 7.8 of 8 GB in use. The same solve
  passed the next time. The cause is not proven. The gate now stops at once when Boundary Lab reports a failed solve.
- Some wrapped horns can't be drawn with the coarse mesh, because their thin wall would cut through itself. The builder then tries two finer ones. `wrap039` needs the second. `wrap058` needs the third, and that
  speaker then runs out of the card's 8 GB.

### R3. Does the air inside the box change which speaker wins?

Report only, no scoring change. [Script](probes/r3/box_air_ranking.py), [log](logs/39_box_air_ranking.log). December's ten best speakers and five drawn at random (seed 1217). Fourteen of the 15 were solved, `wrap058` doesn't fit on the card.
**56 minutes** of the three hours were used. Only the two sound fields are swapped. The rules, weights and penalties are December's own, and with HornFab's fields they give December's scores back.

| Box | Crossover | Crossovers that keep December's rules | Order against December's | First |
|---|---|---|---|---|
| **Air with a loss factor of 0.2**, a stand-in for lining | tuned again, same slopes | **41 of 41** | **0.95** | **`wrap051`, as in December** (2.21, was 2.03) |
| The same | December's | 0 of 41 | 0.91, on an uncapped score | `wrap051` |
| Bare, as Boundary Lab draws it | tuned again, same slopes | 0 of 41 | 0.04, on an uncapped score | no usable ranking |
| The same | December's | 0 of 41 | 0.37, on an uncapped score | no usable ranking |

- **In a damped box the same speaker wins, and the order hardly moves.** Every score rises, most by 0.1 to 0.3, `wrap048` by 0.6 and the 12-inch `wrap042` by 0.9.
- **December's crossover settings can't be used as they are.** With the real woofer and the box air, all of them need tuning again.
- In a bare box no crossover keeps the rules, so every speaker gets the capped 5. The uncapped column was added here to see an order at all, and it is only a hint.
- [assumption] The loss factor of 0.2 is not measured. It leaves the box's standing waves a Q of about 5. The answer hangs on it, so it needs a real lined box.

## E30. Last night's horns, already solved (stage 5)

[measured] `link night runs` wrote the five best horns of the night of 16 December (60 horns, one goal) in 44 s. From the panel's list each opened in the same window **in 1.0 to 1.25 s** with its beam map drawn
(line: 5 s), and each still knew its horn and its run. One of them solved again gave the same horn, beams within 0.0008 dB and the same score, 1.5109. The horns of that night have no
free dimensions, so the slider test used the night of 11 December: five files in 1.26 to 1.78 s, the best one solved again (0.6095, as stored), one slider moved, and the change was compared with the right parent.
**24 of 24 lines** ([log](logs/37_night_gates.log)). The first run on the newest night missed one line, the memory left on the card: another program of the owner had taken 2 GB meanwhile.
The gate now leaves other programs' memory out. The 150 MB limit is the same. On 26 December the newest night passed **17 of 17**, 0.75 s per file ([log](logs/41_speaker_and_night_final.log)).

![From the night of 16 December, in the panel](images/panel_last_night.png)

- The newest *recorded* night (18 December) solved one horn, so a night is counted by the clock, noon to noon, and the newest one with five horns that can be ranked together is used.
- The map stops at 90 degrees because HornFab stores the front half of its arcs. Nothing is made up behind the horn.
- A cold start of Boundary Lab itself takes about 5 to 6 s on this PC. The files open in the window that is already there.

## E31. The whole gate on the final code, in one warm window (stage 6)

**87 of 87 lines** ([log](logs/42_final_gate.log)), 26 December 01:54 to 02:19: three stored horns, a changed one, save and reopen, five types, a whole speaker and last night's files. The window is closed only where
closing it is the test. Before, the gate restarted Boundary Lab when a horn was measured at another distance, and the app opened a new window for every speaker. The owner saw it and objected.

| | Solver cold | Same window, solver warm |
|---|---|---|
| Solve to first frequency, a horn | 50 to 95 s | **0.7 to 5 s** |
| Whole speaker, 28 frequencies | 167 s | **80 s** ([log](logs/43_speaker_in_a_warm_window.log)) |

- A speaker sent from the app now loads into the open window. Boundary Lab asks first when there are unsaved changes.
- In the long gate run the same speaker took 315 s in the warm window. The next run, with nobody at the PC, took 80 s. The owner was using the window during the first. The cause is not proven.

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

```bash
probes/link/run_link.sh <out> <run name> 205 g_a_v_deg 0.25
```

That one is E14. For E15 set `GUI=probes/link/gui_two_tabs.py`. Every shell script in `probes/link/` needs its first path filled in.

The other probes state their arguments in their first lines. `probes/engine_request.py` is the only file that knows both sets of conventions.

## Sources

All read on 2026-12-25.

Boundary Lab source and docs: https://github.com/JWSound/boundary-lab
BEAT Engine source and docs: https://github.com/JWSound/BEAT_Engine
Boundary Lab open pull requests: https://github.com/JWSound/boundary-lab/pulls
Salford webinar page (25 Nov 2026, abstract and bio): https://acoustics.salford.ac.uk/2026/11/19/webinar-25-11-26-accelerating-iterative-loudspeaker-design-with-boundary-lab/
Boundary Lab installer listing: https://www.jwsound.live/store/p/boundary-lab-installer
Boundary Lab forum thread, blocked automated reading, not used: https://www.diyaudio.com/community/threads/boundary-lab.440847/
