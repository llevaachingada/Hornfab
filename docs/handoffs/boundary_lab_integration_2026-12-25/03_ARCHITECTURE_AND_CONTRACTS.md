# Architecture and contracts

For agents. The owner can skip this one. Written 2026-12-25 against Boundary Lab `5033c9d` (0.5.1), BEAT Engine 0.15.0 and HornFab `c417557`.
Reworked the same day for the owner's direction: **Boundary Lab is the base and the main window, HornFab is its extension, no fork**
([01_THE_PATH.md](01_THE_PATH.md)). `E1` to `E17` are tests in the [evidence folder](../../evidence/boundary_lab_integration_2026-12-25/README.md).
Boundary Lab paths (`src/blab/...`) are relative to [JWSound/boundary-lab](https://github.com/JWSound/boundary-lab).

**The rule in one line:** Boundary Lab is the window and does the physics, HornFab decides, scores and remembers in its own process, and they
only ever exchange files and JSON.

## 1. Process layout

```mermaid
flowchart LR
  subgraph B["Boundary Lab (GPL)"]
    P["HornFab panel<br/>thin plugin"]
    X["Their box, plots,<br/>channels, Solve button"]
  end
  subgraph A["HornFab (AGPL)"]
    L["Browser app and its server<br/>library, goals, score, archive"]
    K["Mesh worker"]
    N["Night runs"]
  end
  J["BEAT Engine worker<br/>Julia, owns the GPU"]
  L -- "recipe" --> P
  P -- "finished solve" --> L
  P -- "recipe" --> K
  K -- "mesh file" --> P
  P --- X
  X --> J
  N --> J
```

Five invariants:

1. HornFab never runs inside Boundary Lab's Python, and `hornlab_search` never imports `blab` at module level. The existing child-process
   pattern in `hornlab_search/system/boundarylab/` is the model.
2. **The recipe travels, not the mesh.** The panel holds family, parameters and run settings. HornFab's own mesher rebuilds the horn, so
   there is one shape code. WP1 checks the rebuilt mesh by sha256.
3. Exactly one file knows both sets of conventions (section 5). Today's probes are
   [engine_request.py](../../evidence/boundary_lab_integration_2026-12-25/probes/engine_request.py) and `score()` in
   [link_service.py](../../evidence/boundary_lab_integration_2026-12-25/probes/link/link_service.py).
4. The score is computed only by HornFab's own scoring code. The panel sends the raw solve and gets a number back. Never port scoring into the plugin.
5. One GPU job at a time, across both apps. Boundary Lab does not know about `runs/.gpu.lock`, so our side must check it.

## 2. Five doors, and which job uses which

The first two are the path. The other three are side roads for agents and nights.

| Door | Interface | Use it for | Don't use it for | Proof |
|---|---|---|---|---|
| **1. Generator plugin** | `provider.json`, provider API 1 | Everything the owner does by hand: horns in, sliders, solves back, whole speakers | Nights: the window must stay open and only one solve runs | E7 to E9, E14, E15, E17 |
| **2. Project file, `.blab`** | Zip with the project and, if wanted, its solved results: `src/blab/project/package.py`, `src/blab/project/result_io.py` | Saving, reopening, handing over a finished solve, starter projects | Live two-way work | E13, E15, E16 |
| **3. `blab` command line** | Project in, result folder out | Whole speakers with box air, no window | Tight loops: each call starts an engine (1 to 2 s here) | E2, E11, E12 |
| **4. BEAT Engine package** | `beat_engine.EngineWorker`, compiled system JSON | Night searches, every horn solved alone | Joined inside and outside meshes. Boundary Lab prepares those | E1, E6 |
| **5. Boundary Lab Server** | HTTP, protocol `blab-remote` 2, one job at a time, 256 MiB | The same solves on another machine | The open internet. Their docs call it a development preview | E4, E5 |

To start their app on a project: `blab gui case.blab.json` (E13).

A sixth door, MCP automation of the open window, is a proposal ([#90](https://github.com/JWSound/boundary-lab/pull/90)). Do not build on it until it merges.

## 3. The contracts as they stand

| Contract | Version | Where | Notes |
|---|---|---|---|
| HornFab solver plug point | frozen | `docs/plan/01_CONTRACTS.md`, `hornlab_search/types.py`, `hornlab_search/solve/base.py` | `available`, `solve`, `warm`, `release`. `search(..., backend=)` in `hornlab_search/search/cma.py` accepts an object, which is why E5 needed no code change |
| Allowed backend names | closed list of 4 | `hornlab_search/solve/base.py:34`, `get_backend` | Adding one is a contract amendment. The contract text still lists 3 (no `beat_metal`) |
| BEAT compiled system | 1 | `docs/advanced/BEAT Compiled System Contract.md` in Boundary Lab | Meshes, regions, boundaries, components, excitation ports, outputs at any points |
| BEAT worker | `beat-worker` 1 | `docs/advanced/BEAT Worker Protocol.md` in Boundary Lab | Streams one result per frequency |
| Server | `blab-remote` 2, request schema 1 | `src/blab/remote_contract.py`, `src/blab/server.py` | Solver options are an allow-list. `burton_miller_assembly` is not on it |
| Generator plugin | provider API 1, manifest 1 | `docs/advanced/geometry-provider-api.md`, `src/blab/generators/` in Boundary Lab | Young. Expect change |
| Project file | schema 10, reads 1 to 10 | `src/blab/project/io.py` | Unknown top-level keys are dropped on save |
| Project with results | `.blab`, new in 0.5.1 | `src/blab/project/package.py` | `read_package(path, with_results=True)` and `write_package(path, project, include_results, session)`. Read and written here (E16) |
| Result folder | manifest per run | `manifest.json`, `request.json`, `compiled-system.json`, `project.snapshot.blab.json`, `frequencies/` | Read by `hornlab_search/system/boundarylab/bl_results.py`, still valid today (E12) |
| Speaker package | `.blabsp`, levels 1 to 3 | `src/blab/speaker_package.py` | Not exercised here |

**Pin by commit, not by version.** Boundary Lab has called itself 0.5.1 since 21 November while `main` kept moving.

## 4. The link (built in WP1)

**The contract is [docs/guides/BOUNDARY_LAB_LINK.md](../../guides/BOUNDARY_LAB_LINK.md).** What was built is simpler than the four HTTP calls planned here
on 2026-12-25: both programs share one folder, `runs/.boundary_lab/`, and the panel runs HornFab's own Python. So HornFab's app doesn't have to be
open, no port can clash, and a solve waits on disk if anything stops.

The browser app has two calls of its own, `POST /api/boundary-lab/send` and `GET /api/boundary-lab`.

**What happens to one horn**

```mermaid
sequenceDiagram
  participant O as Owner
  participant H as HornFab app
  participant F as Shared folder
  participant P as HornFab panel
  participant B as Boundary Lab
  O->>H: Open in Boundary Lab
  H->>F: recipe (or a starter project, and start Boundary Lab)
  P->>F: anything new?
  P->>B: update source, generate
  B-->>P: horn accepted, mesh from HornFab's mesher
  O->>B: Solve
  B-->>P: finished
  P->>F: solve plus recipe
  P->>H: score it (HornFab's Python, no window needed)
  H-->>P: score, horn id, filed as a run
```

## 5. Dialect table

This table caused most of the past bugs in both directions. Keep it in one module with golden tests.

| Quantity | HornFab | Boundary Lab and BEAT | Convert |
|---|---|---|---|
| Time sign | `exp(-i w t)` | `exp(+i w t)` | Conjugate |
| Drive | Unit normal acceleration, 1 m/s2 | Unit normal velocity, 1 m/s | `p_ours = conj(p_bl) / (-i 2 pi f)` |
| Throat impedance | Average pressure over `rho c v` | Force per unit velocity, N s/m, over all mirrored copies | `z = conj(Z_bl) / (rho c S_full_throat)` |
| Symmetry | `None`, `"yz"`, `"yz+xz"` | `off`, `x`, `xy` | Same order. `"xz"` alone does not exist there: refuse, never remap |
| Air | 1.2041 kg/m3, 343.0 m/s | Per region in the request. In the window the default is 1.21 | Always send ours. If not, a constant 0.043 dB (E14) |
| Mesh | metres, tag 1 wall, tag 2 throat | `scale_to_m`, groups by tag | Scale 1.0, same file bytes |
| Sphere samples, our request | Theta-phi grid, needs `sin(theta)` weights and `meta["balloon_grid"]` | Any points you list | Ask for our exact points. Never interpolate: that caused a false warning (E2) |
| Sphere samples, their project | | Equal-area (Fibonacci) sphere | Leave `balloon_grid` out so equal weights are used. DI then reads 0.04 to 0.13 dB lower than ours, and theirs is the closer one on the one horn checked (E14) |
| Cone mass | Datasheets give Mms | Wants Mmd, adds the air load itself | `hornlab_search/system/boundarylab/motor_map.py` |
| System fields | `exp(+j w t)`, RMS | Volts per channel, reports at 2.83 V | State the voltage in every record |
| Port length | Physical | Their box plugin counts both lips | Check on every new box type |
| Horn drive in a whole speaker | Constant acceleration, like a driver on constant voltage | Constant velocity | A 1 Hz first-order low-pass on the horn's channel (`speaker.INTEGRATE_HZ`) |
| Crossover | `LR2`, `LR4`, `LR8`, delay on the woofer, levels set equal at `ref_hz` | `linkwitz_riley` order 2, 4, 8 per channel | Same formulas. A negative delay goes to the horn (`speaker.channels`) |
| Position | mm, any | whole mm, per tab | Rounded so the gap between horn and box is right (`speaker.places`) |
| Frequencies | any | whole Hz ends, evenly spaced | Matched within 0.2 percent and called by HornFab's own number (`link._named`) |

## 6. Identity

| Must survive | Put it here | Proven |
|---|---|---|
| Which horn, which goal, which score version | `physical_system.metadata.hornfab` | Yes, reaches every result folder (E10) |
| The editable recipe | `generator_documents[].source` | Yes, even with our plugin missing (E10), and after saving and reopening with results (E15) |
| Which recipe a solve belongs to | The panel remembers the recipe at each `geometry_accepted` event | Yes (E14). The solve itself does not name our mesh |
| Exact mesh | sha256 in the metadata and in their run manifest | Both record it |
| Which engine | Name, version, source hash, in `SolveSpec.extra` | Not built |

- `SolveSpec.hash()` already includes the backend **name**, so a new name never collides with old cache entries. It does **not** include the
  engine **version**. Without the last row, a BEAT upgrade would silently reuse old solves.
- Never put identity in a top-level project key: it is dropped on save.
- Never rank scores from two engines together until the sphere rule in WP1 is settled and, for GPU solves, WP5 has passed and is recorded.

## 7. What a plugin can and can't do today

| Can | Can't |
|---|---|
| Build geometry and hand over full and quarter meshes | Set the frequency list (E8) |
| Turn on quarter symmetry (E8) | Turn on sphere samples or set the angle step (E8) |
| Join a project that already has a box, in any order (E15), if it answers with an assembly, not a single mesh | Ask for pressure at extra points |
| Create regions, boundaries, interfaces, drivers, channels, crossover settings. The crossover fields were read, not tried | Show live numbers while a solve runs |
| Save its own recipe in the project | Run with the window closed |
| Start and cancel solves, one running and one waiting | Add its own dock or plot. Everything lives in the Generator pane |
| Read results, also from Boundary Lab's own Solve button (E14). The last 4 are kept | Show a web page: crashed here (E17) |
| Open a project file in the same window, with Qt's own `QFileOpenEvent`: Boundary Lab handles it and asks about unsaved work (stage 5) | |

**Way around the "can't" column:** HornFab writes a starter project with frequencies, angle step and sphere samples already set, and the user
opens that. No change needed on their side.

**The answer that works in any project** ([backend.py](../../evidence/boundary_lab_integration_2026-12-25/probes/link/plugin/hornfab_link/backend.py)):
`meshes=(GeneratedMesh(...),)` plus a configuration patch that adds one wall, one throat, one velocity source and its excitation. If outside air already
exists, reuse that region and set `stitching_config: {"enabled": False}`. If not, create it.

## 8. What our engine fork has that theirs doesn't

| Feature | Upstream 0.15.0 | Who uses it here | Plan |
|---|---|---|---|
| Fast fused GPU assembly | Has its own `direct_system`, default on NVIDIA | Every night | Compare speed and memory in WP5 |
| Several sources in one solve, impedance matrix | Yes | MEH, crossover | Switch |
| Axial source motion | Yes, `rigid_translation` | Some configs | Switch, then one parity test |
| Close-surface correction for thin walls | Only in the older request path | `examples/typologies/multicell_3x3.yaml` | Offer upstream. Keep the fork for these until then |
| Source stronger in the middle (`source_profile_alpha`) | No | 13 `hf16k_*` configs | Offer upstream. Same |

A new adapter must **refuse** the last two by name. Quietly ignoring them would change the physics.

## 9. Where every HornFab part goes

Paths are inside `hornlab_search/`. Line counts are Python only, 2026-12-25.

| Part | Lines | On this path | In a full fork, for comparison |
|---|---:|---|---|
| `design`, `geometry`, `targets` | 29,346 | Stay. Reached through the brain service | Horn library plugin |
| `mesh` | 3,374 | Stays. Same mesh bytes go to both apps | Stays beside theirs |
| `objective`, `metrics` | 17,509 | Stay. The only place a score is computed | Background service |
| `search`, `bo`, `studies`, `surrogate` | 42,096 | Stay. They receive a new solver adapter and nothing else | Background service, own job queue |
| `dataset`, `explorer`, `design_intelligence`, `research`, `report` | 30,328 | Stay. Explorer gains **Open in Boundary Lab**, and results from there are filed here | Separate app or rewritten |
| `solve` | 2,815 | Gains the adapters. `beat.py` is frozen after WP5 passes | Deleted |
| `system/boundarylab` | 6,252 | **The bridge. This grows** | Mostly deleted |
| `system/crossover_study.py`, `system/dsp.py`, `system/combine.py` | 5,313 | Stay for automatic search. Results written to Boundary Lab channels | Logic kept, rewritten on their channel code |
| `system/component_assembly.py` | 5,245 | Freeze. Use `.blabsp` for new work | Deleted |
| Rest of `system` | 28,471 | Stays. The box-air path replaces parts only after WP3 proves it | Case by case |
| `driver`, `components`, `meh` | 6,194 | Stay as fast estimates and catalogue. Boundary Lab is the check | Catalogue kept |
| `compare` | 3,269 | Stays. The referee between engines | Test tool |
| `gui` | 29,548 | Stays, in the browser, for library, goals, nights and archive. Its server gains the link. Stop extending the field viewer | Rewritten from browser to Qt |
| Top level | 4,910 | Stays | Mostly rewritten |

New code, if approved, is small: an adapter module or three in `hornlab_search/solve/`, a result-to-score adapter in
`hornlab_search/system/boundarylab/`, and a new `integrations/boundary_lab/` folder for the panel.

## 10. Licence boundary

Read from the licence files on 2026-12-25. Not legal advice.

| Piece | Licence | Consequence |
|---|---|---|
| `hornlab_search` | AGPL-3.0-or-later | Stays in its own process |
| Panel and dialect module | Proposed GPL-3.0-or-later (owner decision 4) | Boundary Lab could adopt them |
| Boundary Lab, BEAT Engine | GPL-3.0 | No "or later" wording found |
| `hornlab-beat-bem` fork | GPL-3.0-or-later | Patches can be offered upstream |
| Mesher | AGPL-3.0-or-later, by Magnus | Use it, don't relicense it, don't bundle it into a GPL-only plugin |
| Ath | Bundled in Boundary Lab with its author's permission | That permission is theirs. Don't copy Ath out of their repo |

## 11. Earlier rulings this touches

The owner's direction of 2026-12-25 (Boundary Lab is the base, HornFab extends it) settles the first row. The others still need the owner's word.

| Ruling | Where | What this packet proposes |
|---|---|---|
| "Sidechain, do not become a plugin", plugin parked | `docs/archive/2026-10/SENIOR_ARCHITECTURE_REPORT_2026-10-22.md` | **Superseded by the owner's direction:** the plugin is the main road. The report's own logic still holds: the brain stays out of their app, in its own process |
| CMA inside Boundary Lab: "Not now" | `docs/archive/2026-10/BOUNDARY_LAB_INTEGRATION_PLAN.md` | Short interactive searches only. Nights stay outside |
| Record version drift, don't upgrade mid-study | `docs/handoffs/HORN_WOOFER_SYSTEM_HANDBOOK_2026-11-19.md` | Unchanged. New engine is opt-in, for new work |
| No second crossover engine, no second desktop app | `docs/handoffs/REUSABLE_ACOUSTIC_COMPONENTS_BOUNDARY_LAB_GUI_IMPLEMENTATION_2026-12-16.md` | Agrees. This reduces duplicates |
| A Boundary Lab reference solve needs a named approval | `hornlab_search/system/reference.py` | Unchanged |

## 12. Traps

- **Settings are saved only when the window closes normally.** A killed window forgets a ticked plugin.
- **The box plugin allows no symmetry**, so a whole speaker is solved whole. With the air inside about 10,000 surface points is what 8 GB of graphics memory holds.
- **The box is bare inside.** Its standing waves and the port's pipe resonance show at full strength, up to 14 dB on the woofer near 700 Hz.
- **Port 8765** is the default for both our GUI and `blab server`. Move one before running both.
- **Several sources in one solve.** A whole speaker has a woofer and a horn. Pick the excitation whose id starts with the panel's own document id, never
  the first one. The first test scored the woofer.
- **After a plain build** there is no result, and `current_result()` raises "The host has no finalized result snapshot." Expected, ignore it.
- **Stitching** must be off when a closed horn joins a closed box, or the build is refused.
- **Symmetry:** one horn alone solves as a quarter. With their box plugin the project must run full size, about four times the unknowns.
- **Stored solves cover the front half only** (73 angles). Write those angles into the `.blab` file, never invent the rear (E16).
- **CPU speed option** helps outside-only solves. Coupled solves on CPU ignore it, and the server refuses it.
- **Horn and woofer share one channel** in what our bridge writes, so Boundary Lab refuses impedance and max SPL plots (E12). Give each driver its own.
- **Leftover Julia workers** keep GPU memory. Prove a clean exit on Windows before any night (WP5).
- **Their version string is not an identity.** Record the commit.
- **Generator file bytes are part of a HornFab design's identity.** Moving or reformatting `hornlab_search/design/generators/` orphans saved recipes.
- **Matching is not validation.** Our engine is a patched copy of theirs. Only `bempp` or a microphone is an independent check.
- **Our bridge code targets Windows paths and jobs** in places. The desktop flow passed on Windows on 2026-12-25 (E26).
