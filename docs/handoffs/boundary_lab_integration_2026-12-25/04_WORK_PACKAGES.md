# Work packages and research plan

For orchestrator agents. Written 2026-12-25, reordered the same day around one path: **Boundary Lab is the main window, HornFab is its extension**
([01_THE_PATH.md](01_THE_PATH.md)). Package numbers changed with it.

**Nothing here is authorised to start** until the owner gives the go-ahead in the [packet README](README.md). Background:
[architecture and contracts](03_ARCHITECTURE_AND_CONTRACTS.md). `E` numbers are tests in the
[evidence folder](../../evidence/boundary_lab_integration_2026-12-25/README.md).

## Rules for every package

- **Parent integrator:** the orchestrator session the owner starts for this program. It records itself in `docs/ACTIVE_STATE.md` before the
  first package and is the only one that commits, pushes or edits `docs/plan/01_CONTRACTS.md`.
- **Publication checkpoint, every package:** evidence note with real log lines, `CONTINUITY.md` and `ISSUES.md` in the same commit, push,
  confirm the remote SHA matches, then account for every dirty file before handing back.
- `AGENTS.md` rules stand: never edit an installed HornLab, Boundary Lab, BEAT or Julia file, never write a solver or mesher, never weaken a
  test or a tolerance, one GPU job at a time under the GPU lock.
- Pin Boundary Lab and BEAT by commit. Record the pin in every result.
- Opt-in only. No default changes until WP7.
- The test rigs in [probes/](../../evidence/boundary_lab_integration_2026-12-25/probes) are proof, not a starting codebase. Rewrite them properly.

## Order

```mermaid
flowchart LR
  W0["WP0<br/>owner says go"] --> W1["WP1<br/>the link"]
  W1 --> W2["WP2<br/>the panel"]
  W2 --> W3["WP3<br/>whole speakers"]
  W3 --> W4["WP4<br/>nights feed it"]
  W0 -.-> W5["WP5<br/>GPU test"]
  W5 -.-> W6["WP6<br/>their engine for nights"]
  W6 -.-> W7["WP7<br/>retire our engine copy"]
```

The top row is the path. The dotted row is engine work the owner never sees. It can run alongside, and the path doesn't wait for it.

| WP | What the owner gets | Size | GPU | Needs |
|---|---|---|---|---|
| **1 The link** | One horn goes over, gets solved there, comes back scored and filed | S to M | No | The go-ahead |
| **2 The panel** | Library, goals, every horn type and short searches inside their window | M | Interactive | WP1, and JW Sound's answer |
| **3 Whole speakers** | Horn, box, woofer and crossover in one file | M | Yes | WP2 |
| **4 Nights feed it** | The best horns of a night waiting in the panel, plots already drawn | S to M | No extra | WP1. Better after WP3 |
| 5 GPU test | Nothing on screen | S to run | **Yes** | Owner decision 3 |
| 6 Their engine for nights | Nothing on screen | M | A few solves | WP5 passed, plus a contract amendment |
| 7 Retire our engine copy | Less upkeep | S | No | A month of WP6 |
| 8 Inside-the-box goals | Max SPL, cone travel and port noise as goals | M | Yes | WP3. Scoring change is its own decision |
| 9 Phase plugs and MEH taps | New search targets | L | Yes | Research go-ahead |
| 10 Arrays | Finished speakers in their array app | M | Some | Later |
| 11 Give back upstream | Goodwill, less patching | S each | No | Owner decision 2 |
| 12 Monthly pin check | No surprises | S | No | None |

## WP0. Go-ahead and contact

1. Get the owner's go-ahead for WP1. Write it in `docs/ACTIVE_STATE.md`.
2. The owner sends the message to JW Sound, ideally before WP2. The three questions are in [01_THE_PATH.md](01_THE_PATH.md). This repo is
   public, so the draft itself stays on the owner's private page. Agents never contact anyone.
3. Write a one-page policy, `docs/guides/BOUNDARY_LAB_ROLE.md`: what each tool owns, copied from the verdict column of
   [02_WHAT_EACH_TOOL_HAS.md](02_WHAT_EACH_TOOL_HAS.md). There is no such policy today.

**Stop if** JW Sound says an optimizer is close: carry on with WP1, pause the short search in WP2 and plan it around theirs.

## WP1. The link

Everything in this package ran as a rough test on 2026-12-25 ([E14](../../evidence/boundary_lab_integration_2026-12-25/README.md)). The job is to build it
properly.

| Piece | Where | Test rig to learn from |
|---|---|---|
| The link contract, written first: four calls, field list, version number, size limit (section 4 of the contracts doc) | `docs/guides/BOUNDARY_LAB_LINK.md` | [link_service.py](../../evidence/boundary_lab_integration_2026-12-25/probes/link/link_service.py) |
| **Horn out.** One function turns a stored design into the recipe the panel needs, with named sliders | new `hornlab_search/system/boundarylab/link.py` | `item()` in the same file |
| **Solve in.** Turn a Boundary Lab horn solve into a HornFab `Response`, score it with the existing code, file it as a normal result with engine name, version and commit | same module, `hornlab_search/dataset/` | `score()` in the same file |
| **Open in Boundary Lab** on the horn page and the run page, plus the four calls | `hornlab_search/gui/server.py`, `hornlab_search/gui/static/` | same |
| The plugin: panel, backend, mesh worker | new `integrations/boundary_lab/hornfab/` | [plugin/](../../evidence/boundary_lab_integration_2026-12-25/probes/link/plugin) |
| The dialect table (section 5 of the contracts doc) as one module with golden tests | new `hornlab_search/system/boundarylab/dialect.py`, `tests/` | same |
| One rule for sphere samples, so scores from both apps can share a ranking | owner-approved scoring note. Numbers in E14 | [link_compare.py](../../evidence/boundary_lab_integration_2026-12-25/probes/link/link_compare.py) |

Details that are easy to get wrong:

- The panel must start HornFab when it isn't running, on a port other than 8765.
- The panel checks `runs/.gpu.lock` before a solve and says so when a night is running.
- A solve that can't be delivered stays in the panel until HornFab is back. Never drop it.
- Refusals in plain words, as in E7.

**Gate, on the owner's Windows PC:** three archived horns of different types and one edited horn make the full trip. Beams within 0.05 dB with
the same air density, score within 0.01 once the sphere rule is set. The mesh the panel builds has the same sha256 as the archived one. Close and
reopen the project: the panel still knows the horn. Close HornFab: the panel says so and nothing is lost.
**Stop if** any conversion needs a fudge factor.

## WP2. The panel

- A horn list inside the panel: search box, small pictures, double-click to load. Plain Qt, fed by HornFab's server. The browser app stays in the
  browser, because showing it inside their window crashed here (E17). Not built or tested yet.
- Every horn type, with its own named sliders from `hornlab_search/gui/static/param-catalog.v1.json`. The test rig already reads its names there.
- Pick a goal and see the score against it.
- Short search, about 20 tries, on Boundary Lab's own solve (E9). Reuse the ask-and-tell code in `hornlab_search/studies/`.
- **Open a stored horn with its plots already drawn** (E16): HornFab writes a `.blab` file with the results inside.
- Ships with a starter project that has frequencies, angle step and sphere samples set, because a plugin can't set them (E8).
- No `hornlab_search` import in the plugin. No scoring in the plugin.

**Gate:** a new user on Windows installs it, picks a goal, builds 5 horn types, solves, gets the same score as HornFab, runs 10 tries, saves the winner,
finds it in Explorer. **Stop if** the plugin API breaks twice in two months: fall back to project files. Opening ours needs no plugin (E13) and
our reader takes their results (E12).

## WP3. Whole speakers as one project

Ran as a rough test: horn tab and box tab in one file, solved together, reopened with both live ([E15](../../evidence/boundary_lab_integration_2026-12-25/README.md)).

1. **Use in Boundary Lab** on the speaker page: box values, driver values, horn and position go over as two tabs of one project.
2. Give each driver its own channel, so their impedance and max SPL plots open (E12 found this missing).
3. Write our winning crossover into those channels: `hornlab_search/system/crossover_study.py` out, `channel_config` in the plugin's answer.
   The fields exist. Nobody has tried them yet.
4. Bring the solved speaker back: one entry per driver, scored by `hornlab_search/system/speaker_score.py`.
5. **Research question R3:** solve the top 10 of the 17 December speakers, plus 5 random ones, with box air and real motor values. Does the ranking change?

**Gate:** a finalist opens in Boundary Lab with crossover applied and its summed response matches ours within 0.2 dB.
**Stop if** one box-air solve costs more than the owner's budget per finalist.

## WP4. Nights feed it

1. After a night, write the top horns or speakers as `.blab` files with results (E16).
2. The panel shows a "From last night" list. One click opens one, plots drawn, nothing solved again.
3. Finalists that need box air go through the command line (door 3) before breakfast, under the GPU lock.

**Gate:** after one real night, the top five each open within 5 seconds with plots drawn, and each still knows its horn.

## WP5. GPU test on the RTX 4060

Decides whether nights can move to their engine. Measure only. Nothing in the repo changes except the evidence note.

1. New folder and new Python environment **outside** the repo and outside the installed Boundary Lab, with the BEAT 0.15.0 wheel that Boundary Lab
   `5033c9d` pins. Record hashes.
2. Follow `.claude/skills/hornlab-gpu-job/`: lock, baseline memory, logs, verified shutdown.
3. Same mesh files to both engines, 3 frequencies each, twice. Discard the first run (warm-up).

| Case | Size (quarter unknowns) | Why |
|---|---:|---|
| Typical search horn | about 2,100 | Most night work |
| Mid | about 5,000 | Verify solves |
| Known point | 8,919 | We have 9.1 s per frequency on this machine (`docs/evidence/FUSED_CUDA_2026-10-24.md`) |
| Known ceiling points | 15,878 and 20,152 | We have memory readings (`docs/evidence/SPEED_ADOPTION_2026-11-14.md`) |
| One full-ring horn | any | No symmetry |
| One whole speaker, box air included | the E12 project | First GPU number for WP3 |

| Pass line | Value | From |
|---|---|---|
| Any cut, any frequency | under 0.2 dB | `docs/plan/09_CHECKPOINTS.md`, CP-7b |
| Beam width | within 1 degree | `docs/guides/FORKS.md` |
| Score | within 0.01 on 3 archived horns | proposed |
| Time for a whole candidate | at most 1.15 times ours | proposed |
| Memory | 20,152 unknowns fit with no spill into shared memory | our fork's record |
| Clean exit | GPU memory returns to baseline after the worker closes, and after it is killed | proposed |

**Cap:** one hour of GPU time. Report and stop if it runs over. **If it fails:** report which line failed. Do not tune their engine. The path (WP1 to
WP4) carries on without it.

## WP6. Their engine for nights

| New file | Job |
|---|---|
| `hornlab_search/solve/beat_engine.py` | Engine on this PC, through the dialect module from WP1 |
| `hornlab_search/solve/blab_server.py` | Engine on another PC |

- Amend `docs/plan/01_CONTRACTS.md` and `BACKEND_NAMES` for the new names. Parent integrator only, with owner approval.
- Put engine name, version and source hash in `SolveSpec.extra`, so an engine upgrade never reuses old cache entries.
- Refuse `near_correction` and `source_profile_alpha` by name. Refuse partial sweeps, `"xz"` symmetry and a version that differs from the pin.
- Close workers by process id only.

**Gate:** WP5 passed. Then repeat E1 on the GPU with 11 families, plus one short night (at most 60 solves) on each engine from the same seed.
**Stop if** any family differs by more than the WP5 lines.

## WP7. Retire our engine copy

Only after WP6 has run real nights for a month without a mismatch. Then make upstream the default for new work, keep the fork installable for old
runs and the two features in section 8 of the contracts doc, and stop adding to it. **Never** delete it: archived results name it.

## WP8. Inside-the-box goals

Report first, score later. New readouts: max SPL, cone travel, port air speed, box resonances, foam effect. They appear on the speaker page for at
least one full study before anyone proposes scoring them. Any scoring change goes through the normal owner-approved scoring process.

## WP9. Phase plugs and MEH taps

Their interior solver reports phase spread and mode purity at the plug exit (`src/blab/fem_validation.py`). Use `blab project evaluate-fem` as the
judge and our search as the hand. Start with R6. Do the literature step in `hornlab-typology-research` before any generator code.

## WP10. Arrays

Export finished speakers as `.blabsp`, open them in Boundary Lab Deploy, then compare with our own superposition preview
(`hornlab_search/system/component_assembly.py`). After that, consider "how it behaves stacked" as a readout.

## WP11. Give back

Each is a separate small offer. The owner approves each one before it is sent.

| Offer | Backed by |
|---|---|
| Question about the CPU default, with numbers and the test script | E3 |
| Let plugins set frequencies and sphere samples | E8 |
| Source stronger in the middle | Our fork, commit `f4ef05c` |
| Close-surface correction in the newer request path | Our fork, commit `760a1ec` |
| A free horn library plugin | WP2, once stable |

## WP12. Monthly pin check

Once a month: fetch Boundary Lab, run the E1, E7 and E11 to E16 checks on the new commit in a scratch folder, write one line in
`docs/ISSUES.md`. Move the pin only between studies.

## Research questions

| # | Question | Method | Decides | GPU |
|---|---|---|---|---|
| **R1** | Same answers, speed and memory on the 4060? | WP5 | WP6 | Yes |
| **R2** | How long does a whole speaker with box air take on the 4060? | WP5, last row | Whether box air can be in a search or only a final check | Yes |
| **R3** | **Does the air inside the box change which speaker wins?** | WP3 step 5 | How much of WP8 is worth building | Yes |
| R4 | Do our coarse woofer meshes hold up? | Same speaker, 3 mesh sizes | How far to trust R3 | Yes |
| R5 | Are the foam presets realistic? | Preset against a published measurement | WP8 | No |
| R6 | How sensitive is the phase plug report to mesh size? | Their `compression_driver` example, 3 mesh sizes | WP9 | No |
| R7 | Does our superposition preview match `.blabsp`? | One speaker, both ways | WP10 | Some |
| R8 | Does the engine free GPU memory on Windows after a crash? | WP5, last line | Unattended nights | Yes |
| R9 | What is JW Sound planning, and how stable is the plugin API? | Owner's message | WP2 | No |
| R10 | What do users complain about in the forum thread? It blocks automated reading | Owner reads, pastes the useful parts | WP2 | No |
| R11 | Which archived horns truly need the close-surface correction? | Re-solve a few with it off | WP7 | Yes |
| R12 | Does either tool match a microphone? | Measure one printed horn, import, compare | Trust in everything | No |
| R13 | How many sphere points does the score need? One horn says our 512 read DI up to 0.11 dB high and their 413 don't (E14) | Several horns, whole band, both layouts | The sphere rule in WP1 | No |
| R14 | Does the browser app run inside their window on Windows? It crashed here (E17) | One try with [web_bl.py](../../evidence/boundary_lab_integration_2026-12-25/probes/link/web_bl.py) | A nicer WP2 layout, nothing else | No |

## First hour for the next orchestrator

- [ ] Read this packet's [README](README.md) and sections 1 to 6 of the [contracts](03_ARCHITECTURE_AND_CONTRACTS.md)
- [ ] Check that the owner gave the go-ahead for WP1. Not given: stop and ask
- [ ] Fetch Boundary Lab and note how far `main` has moved past `5033c9d`
- [ ] Check open pull requests [#90](https://github.com/JWSound/boundary-lab/pull/90), [#95](https://github.com/JWSound/boundary-lab/pull/95) and
      [#96](https://github.com/JWSound/boundary-lab/pull/96)
- [ ] Record yourself as parent integrator in `docs/ACTIVE_STATE.md`
- [ ] Write the link contract, then start WP1. Start WP5 alongside if decision 3 is yes and no night is running
