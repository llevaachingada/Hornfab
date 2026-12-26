# The Boundary Lab link

Open a HornFab horn in Boundary Lab, change it, solve it there, and get HornFab's score back. Boundary Lab is the window you
work in. HornFab is the panel inside it and the app in the browser.

- First built 2026-12-25. Plan and evidence: `docs/handoffs/boundary_lab_integration_2026-12-25/`.
- Code: `hornlab_search/system/boundarylab/link.py` and `dialect.py`, `hornlab_search/gui/boundary_lab.py`,
  `hornlab_search/gui/static/boundary_lab.js`, `integrations/boundary_lab/`.
- Tests: `tests/system/test_boundarylab_link.py`, `tests/boundary_lab.mjs`.

## Set it up, once

You need Boundary Lab 0.5.1 or newer. **Don't update the 0.5.0 folder the speaker tools use.** Install a newer copy next to it.

1. Close Boundary Lab.
2. In the HornFab folder: `.venv\Scripts\python.exe integrations\boundary_lab\install.py`
   If it can't find Boundary Lab: add `--boundary-lab "C:\path\to\boundary-lab"`.
3. Start Boundary Lab. **Edit > Generator Plugins**, tick **HornFab**, OK.
4. **Edit > Preferences**, set **Solver** to BEAT Engine (Nvidia CUDA). On the processor a horn takes many times longer.
5. **View > Horizontal Isobar** and **Vertical Isobar** show the beam maps, if they are hidden.

Run step 2 again after HornFab or Boundary Lab moves, and after a HornFab update that changes `integrations/`. To take it
out, delete `geometry_providers/hornfab` in the Boundary Lab folder.

## Use it

| Step | Where | What happens |
|---|---|---|
| **Open in Boundary Lab** | HornFab app, run page or horn page | Boundary Lab opens with that horn and its run's own settings. If the panel is already open, the horn goes to it |
| Move a slider | HornFab panel | HornFab redraws the horn |
| **Solve** | Boundary Lab's own button | A normal Boundary Lab solve |
| Read the score | Panel, and the line under the button in the app | The solve is filed as a normal HornFab run |

**Without leaving Boundary Lab.** The panel has three tabs:

| Tab | What it does |
|---|---|
| **This horn** | Sliders, goal, score. The goal's name always stands next to the score |
| **My horns** | Last night's best (see below), your starred horns, then the best horn of every run, newest first, with a picture. Type to search, double-click to load |
| **New horn** | Every horn type, in the browser app's groups. It starts from that type's own shape. Grey ones say why they can't be used here |

**Pick a goal** in the list above the score. The horn stays the same and is judged by the new goal from the next solve on. New types you load keep that goal, so you can try
several for one goal. Scores for different goals are never set against each other. Only goals that ask for one steady angle per plane are offered.

**A whole speaker:** on a speaker's page in the HornFab app, pick a crossover and press **Use in Boundary Lab**. Boundary Lab opens with it, or loads it into the window you have open: the horn, the box with its real woofer, both in
place, and the crossover in two channels. Press **Solve** there. With the air in the box it takes a few minutes.

**After a night:** run the command below, or let a night run it as its last step. The five best horns then wait under My horns, and open in the same window with their plots
drawn. Nothing is solved again.

```powershell
.venv\Scripts\python.exe -m hornlab_search.system.boundarylab.link night runs
```

**To put the horn on a box:** tick **Whole horn** in the panel first, then add Boundary Lab's Vented Enclosure with the **+** tab. Their
box needs the whole horn. The horn already has its own channel, called `horn`, so it can get its own crossover.

**Open the HornFab app**, in the panel, starts the browser app if it isn't running. It then keeps running in the background after Boundary
Lab closes.

## What the messages mean

| Message | Why | Do this |
|---|---|---|
| Set the frequencies first | A plugin can't set Boundary Lab's range. A horn sent to an already open window meets the old one | Type in the range and count it shows |
| Close but not the same test | The run used frequencies an evenly spaced list can't land on. Most current campaign runs do | Solve the stored horn there once. After that, your changes are compared with that solve |
| The sphere samples are too coarse | The balloon setting is too wide for this horn's size and top frequency | Edit, Project Configuration, set the balloon to the degrees it names |
| Measured at 2 m, the run used 10 m | A horn sent to an already open window meets the old distance | Edit, Project Configuration, set the observation distance it names. Or close Boundary Lab and send the horn again |
| Solved with other parts in the project | A box or another horn was in the same solve | Nothing wrong. It is an in-place result, not a horn-alone one |
| The horn in the panel is not the one that was solved | A slider moved, or Symmetry was changed after the horn was drawn | Press Generate, then Solve |
| HornFab stopped while scoring. The solve is safe | HornFab broke or was closed half way | Press Try again. It also goes again by itself when Boundary Lab next opens |
| HornFab is using the graphics card | A search or a night is running | Wait, or stop that run |
| The link can't pass that to Boundary Lab yet | The run drove the throat in a special way (stiff piston, louder in the middle) or used the close-surface correction | Solve it in HornFab |

## Test it without touching the mouse

Close Boundary Lab, then in the HornFab folder:

```powershell
.venv\Scripts\python.exe integrations\boundary_lab\gate.py
```

It opens the real Boundary Lab window, and a small robot (`integrations/boundary_lab/robot.py`) presses its buttons. Three stored horns go over and come back, one gets changed, one project is
saved, reopened and has its scoring killed half way, and HornFab's own engine checks every number. It ends with PASSED or FAILED and leaves a report in
`runs/.boundary_lab/gate/`. It ticks **HornFab** in Boundary Lab's plugin list and leaves it ticked. With `--engine beat_cuda` it also leaves Boundary Lab set to the graphics card.

## The contract, for agents

**One shared folder, `runs/.boundary_lab/`. No port, no HTTP, no import in either direction.** The leading dot keeps it out
of every run list. The plugin starts HornFab's Python for anything that needs HornFab.

| Path | Written by | Read by | What |
|---|---|---|---|
| `install.json` | installer | app | How to start Boundary Lab |
| `app.json` | app | panel | The app's port, for "Open the HornFab app" |
| `panel.json` | panel, every second, removed on closing | app | Older than 5 s means closed |
| `to_bl/<ns>.json` | app | panel | A recipe. The newest wins, all are removed |
| `projects/<design>.blab.json` | app | Boundary Lab | A starter project, project schema 10 |
| `from_bl/<run>.json` + `.npz` | panel | `link file` | A finished solve. Stays until it is filed. Refused ones move to `from_bl/refused/` |
| `results.ndjson` | `link file` | app | One line for every horn solve that was filed |
| `speakers.ndjson` | `link file` | app | One line for every whole speaker that was filed |
| `ask/<id>/` | panel, `link library`, `link horn` | both | One question and its answer. Removed when read |
| `library.json`, `pictures/` | panel, `link library` | panel | The last lists, so they show at once next time, and a picture per horn and type |
| `nights/<date>/*.blab`, `nights/latest.json` | `link night` | panel | Last night's best horns, solved, with plots |

Commands, run with HornFab's Python from the repo root. The answer is a file, never the console:

| Command | In | Out |
|---|---|---|
| `python -m hornlab_search.system.boundarylab.link mesh <folder>` | `recipe.json` | `full.msh`, `reduced.msh`, `built.json` |
| `python -m hornlab_search.system.boundarylab.link file <solve.json>` | the solve | `<solve>.answer.json` |
| `python -m hornlab_search.system.boundarylab.link library <folder>` | nothing | `answer.json`: horns, types, goals, last night. Then it draws missing pictures |
| `python -m hornlab_search.system.boundarylab.link horn <folder>` | `ask.json`: `run` and `design`, or `type`, or `recipe`, and `goal` | `answer.json`: the recipe |
| `python -m hornlab_search.system.boundarylab.link night <runs>` | nothing | `nights/` |

Exit 2 with `{"ok": false, "message": ...}` is a refusal meant for the person at the screen. Anything else that is not 0 is a
bug, and the solve stays in the folder.

Rules that must hold:

1. **No second scorer.** A delivered solve goes through `search.evaluate`, with the solve standing where the solver would.
2. **No score without the same mesh.** HornFab rebuilds the horn and compares sha256 with the mesh that was solved. A quarter or half
   mesh only counts when it was solved with its own symmetry, the whole mesh only with symmetry Off.
3. **Conversions live only in `dialect.py`.** Sign, drive, air density and throat load are exact. A different sound speed is
   refused. The sphere is rebuilt from spherical harmonics and its error is measured on the two arcs, which the fit never
   sees. The air is left at Boundary Lab's own 1.21, because a box in the project must match it. Above `SPHERE_TOL` the result says so. No fudge factors.
4. **`fair` is true only for the same test:** the horn alone, centred, same distance, all scored frequencies, throat load
   present, sphere error inside the limit. Only then are two scores compared. When the run's own frequencies can't be had, the
   comparison is with the stored horn solved in Boundary Lab at the same points, distance and engine, or there is none.
5. **Filed runs are ordinary runs**, `backend: boundary_lab`, with a `boundary_lab` block in `run.json` and
   `designs/<hash>/boundary_lab.json`. They are not written to the training dataset, because another engine build made them.
6. **`PROTOCOL` changes on both sides together.** A mismatch is refused and says to run the installer again.
   It is 2 now. Recipes saved by version 1 still open.
7. The plugin uses Boundary Lab's public plugin calls only, and Boundary Lab's own files are never changed.
8. **A goal never changes the horn.** It brings its target, weights, scoring, size box and frequencies. Driver, symmetry and mounting stay the horn's own, and the design hash is
   checked. A goal HornFab's settings check turns down is not offered.
9. **Whole speakers** (`speaker.py`, `runner_tabs.py`) and **solved files** (`nights.py`, `runner_results.py`) are built by Boundary Lab's own Python with the calls its window makes.
   Those two runners import `blab` and never `hornlab_search`. Boundary Lab drives an ideal source at constant velocity, so the horn's channel carries a 1 Hz first-order
   low-pass that turns it into the constant acceleration HornFab's crossover was solved for.

## What it can't do yet

- Horns fed by several drivers, or solved on several meshes, are refused.
- Sixteen of the 76 horn types: several drivers, CAD-only shapes, stiff-piston throats, or a drawing tool of their own. The list says which.
- Horns from runs with a campaign-only score id (`home_nest_*`, `home_handoff_*`) can't be loaded: those scores live in campaign scripts.
- A whole speaker solved in Boundary Lab is scored by HornFab's own speaker score, but at Boundary Lab's evenly spaced frequencies. HornFab's own list is packed round the crossover. The list alone
  moves the score by about 0.1, more with a bare box ([E29](../evidence/boundary_lab_integration_2026-12-25/README.md)). `integrations/boundary_lab/speaker_gate.py` compares the two at the same frequencies.
- A whole speaker nearly fills an 8 GB graphics card. Close other programs that use it first. A few wrapped horns can only be drawn with a very fine mesh and don't fit at all.
- A file from the last night, or a whole speaker sent from the app, takes the place of the project that is open, so the solver stays warm. Boundary Lab asks first when that one has unsaved changes.
- A run scored as a whole speaker (`speaker_v1`) gets the horn's own score, with a note.
- Boundary Lab older than 0.5.1 is refused by the installer: it can't be started with a horn in it. Leave the pinned 0.5.0
  checkout alone (`bl_results.BL_SOURCE_PINS`) and install a newer copy next to it.
- Boundary Lab release 0.5.1 solves the whole horn instead of a quarter, so more slowly. The change came on 2026-12-07.
- Not yet checked against a microphone, or with a packaged Boundary Lab.
