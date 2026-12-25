# Work packages and research plan

For orchestrator agents. Written 2026-12-25. **Nothing here is authorised to start** until the owner answers the decisions in the
[packet README](README.md). Background: [architecture and contracts](03_ARCHITECTURE_AND_CONTRACTS.md). `E` numbers are tests in the
[evidence folder](../../evidence/boundary_lab_integration_2026-12-25/README.md).

## Rules for every package

- **Parent integrator:** the orchestrator session the owner starts for this program. It records itself in `docs/ACTIVE_STATE.md` before the
  first package and is the only one that commits, pushes or edits `docs/plan/01_CONTRACTS.md`.
- **Publication checkpoint, every package:** evidence note with real log lines, `CONTINUITY.md` and `ISSUES.md` in the same commit, push,
  confirm the remote SHA matches, then account for every dirty file before handing back.
- `AGENTS.md` rules stand: never edit an installed HornLab, Boundary Lab, BEAT or Julia file, never write a solver or mesher, never weaken a
  test or a tolerance, one GPU job at a time under the GPU lock.
- Pin Boundary Lab and BEAT by commit. Record the pin in every result.
- Opt-in only. No default changes until WP9.
- The test rigs in [probes/](../../evidence/boundary_lab_integration_2026-12-25/probes) are proof, not a starting codebase. Rewrite them properly.

## Order

```mermaid
flowchart LR
  W0["WP0<br/>decisions, contact"] --> W1["WP1<br/>handshake and button"]
  W0 --> W2["WP2<br/>GPU gate"]
  W1 --> W5["WP5<br/>whole speakers through the box"]
  W2 --> W3["WP3<br/>engine adapter"]
  W1 --> W4["WP4<br/>panel"]
  W3 --> W5
  W5 --> W6["WP6<br/>inside-the-box goals"]
  W6 --> W7["WP7<br/>phase plugs, MEH taps"]
  W3 --> W9["WP9<br/>retire our fork"]
  W0 --> W8["WP8<br/>give back"]
  W5 --> W10["WP10<br/>arrays"]
```

WP1 and WP2 can run at the same time. So can WP3 and WP4: they share no files. WP8 can run at any point after contact.

| WP | Size | GPU | Owner decision needed |
|---|---|---|---|
| 0 Decisions and contact | S | No | 1 to 5 |
| 1 Handshake and button | S | No | 1 |
| 2 GPU gate | S to run | **Yes** | 3 |
| 3 Engine adapter | M | A few solves | 4, plus a contract amendment |
| 4 Panel | M | Interactive | 1, 5, and JW Sound's answer |
| 5 Whole speakers through the box | L | Yes | Solve budget |
| 6 Inside-the-box goals | M | Yes | Scoring change is its own decision |
| 7 Phase plugs and MEH taps | L | Yes | Research go-ahead |
| 8 Give back upstream | S each | No | 2 |
| 9 Retire our fork | S | No | 4 |
| 10 Arrays | M | Some | Later |
| 11 Monthly pin check | S | No | None |

## WP0. Decisions and contact

1. Get the owner's answers to the five decisions. Write them in `docs/ACTIVE_STATE.md`.
2. The owner sends the message to JW Sound. The three questions are in [01_VISION_AND_OPTIONS.md](01_VISION_AND_OPTIONS.md). This repo is
   public, so the draft itself stays on the owner's private page. Agents never contact anyone.
3. Write a one-page policy, `docs/guides/BOUNDARY_LAB_ROLE.md`: what each tool owns, copied from the verdict column of
   [02_WHAT_EACH_TOOL_HAS.md](02_WHAT_EACH_TOOL_HAS.md). There is no such policy today.

**Done when** the policy is merged. **Stop if** JW Sound says an optimizer is close: pause WP4 and re-plan it around theirs.

## WP1. Handshake and button (option A)

| Step | Files |
|---|---|
| Turn a Boundary Lab horn result into a HornFab `Response`, so existing scoring reads it. Sketch: [score_both.py](../../evidence/boundary_lab_integration_2026-12-25/probes/score_both.py) | new module in `hornlab_search/system/boundarylab/` |
| Stamp `physical_system.metadata.hornfab` with design hash, brief, score version, mesh sha256 and commit, and read it back | `hornlab_search/compare/export_for_bl.py`, `hornlab_search/system/boundarylab/runner_stage.py` |
| Give horn and woofer their own channels | `hornlab_search/system/boundarylab/assemble.py`, `runner_stage.py` |
| Fix the two false warnings: accept the quarter-mesh hash, and request our own sphere points instead of interpolating | `hornlab_search/compare/cli.py:230`, `hornlab_search/compare/export_for_bl.py` |
| **Open in Boundary Lab** on the horn page and the speaker page. Writes the project, then starts `blab gui <file>` (E13) | `hornlab_search/gui/` |
| **Import result**: score it and file it, labelled with the engine that made it | `hornlab_search/gui/`, `hornlab_search/dataset/` |

**Gate:** three archived horns and one whole speaker make the full trip. Score within 0.01, cuts and sphere within 0.05 dB above -30 dB, both false
warnings gone, impedance and max SPL plots open in Boundary Lab. The owner clicks the button on Windows.
**Stop if** any conversion needs a fudge factor.

## WP2. GPU gate on the RTX 4060 (decides option C)

Measure only. Nothing in the repo changes except the evidence note.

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
| One whole speaker, box air included | the E12 project | First GPU number for option D |

| Pass line | Value | From |
|---|---|---|
| Any cut, any frequency | under 0.2 dB | `docs/plan/09_CHECKPOINTS.md`, CP-7b |
| Beam width | within 1 degree | `docs/guides/FORKS.md` |
| Score | within 0.01 on 3 archived horns | proposed |
| Time for a whole candidate | at most 1.15 times ours | proposed |
| Memory | 20,152 unknowns fit with no spill into shared memory | our fork's record |
| Clean exit | GPU memory returns to baseline after the worker closes, and after it is killed | proposed |

**Cap:** one hour of GPU time. Report and stop if it runs over. **If it fails:** report which line failed. Do not tune their engine. Options A, B and
D continue on their own.

## WP3. Engine adapter (option C)

| New file | Job |
|---|---|
| `hornlab_search/solve/engine_dialect.py` | The one translator. Section 4 of the contracts doc, as code and golden tests |
| `hornlab_search/solve/beat_engine.py` | Door 1, engine on this PC |
| `hornlab_search/solve/blab_server.py` | Door 2, engine on another PC |

- Amend `docs/plan/01_CONTRACTS.md` and `BACKEND_NAMES` for the new names. Parent integrator only, with owner approval.
- Put engine name, version and source hash in `SolveSpec.extra`, so an engine upgrade never reuses old cache entries.
- Refuse `near_correction` and `source_profile_alpha` by name. Refuse partial sweeps, `"xz"` symmetry and a version that differs from the pin.
- Close workers by process id only.

**Gate:** WP2 passed. Then repeat E1 on the GPU with 11 families, plus one short night (at most 60 solves) on each engine from the same seed.
**Stop if** any family differs by more than the WP2 lines.

## WP4. HornFab panel (option B)

- New folder `integrations/boundary_lab/hornfab/`, GPL-3.0-or-later. No `hornlab_search` import: it talks JSON to a brain service that runs in
  HornFab's own environment.
- Brain service calls: `families`, `knobs`, `build`, `score`, `suggest`, `similar`, `save`. Reuse `hornlab_search/design/space.py`,
  `hornlab_search/mesh/build.py`, `hornlab_search/objective/replay.py` and the ask-and-tell code in `hornlab_search/studies/`.
- Panel sections: Goal, Horn, Score, Short search, Archive. All inside the Generator pane, because that is what plugins allow.
- Ships with a starter project that already has frequencies, angle step and sphere samples set.
- Checks `runs/.gpu.lock` before every solve and says so when a night is running.
- Refusals in plain words, as in E7.

**Gate:** a new user on Windows installs it, picks a goal, builds 5 horn types, solves, gets the same score as HornFab, runs 10 tries, saves the winner,
finds it in Explorer. **Stop if** the plugin API breaks twice in two months: fall back to option A.

## WP5. Whole speakers with the air inside (option D, first half)

**Research first, R3 below. It decides how much of this is worth building.**

1. Take the 60 scored speakers of 17 December. Solve the top 10 plus 5 random ones through Boundary Lab with box air and real motor values.
2. Compare the ranking, the woofer response, the port and the crossover choice.
3. If the ranking changes: put the box-air solve in the loop for finalists only (the last 5 to 10 of each search).
4. Write the winning crossover into Boundary Lab channels: `hornlab_search/system/crossover_study.py` out, `channel_config_by_name` in.

**Gate:** a finalist opens in Boundary Lab with crossover applied and its summed response matches ours within 0.2 dB.
**Stop if** one box-air solve costs more than the owner's budget per finalist.

## WP6. Inside-the-box goals (option D, second half)

Report first, score later. New readouts: max SPL, cone travel, port air speed, box resonances, foam effect. They appear on the speaker page for at
least one full study before anyone proposes scoring them. Any scoring change goes through the normal owner-approved scoring process.

## WP7. Phase plugs and MEH taps

Their interior solver reports phase spread and mode purity at the plug exit (`src/blab/fem_validation.py`). Use `blab project evaluate-fem` as the
judge and our search as the hand. Start with R6. Do the literature step in `hornlab-typology-research` before any generator code.

## WP8. Give back

Each is a separate small offer. The owner approves each one before it is sent.

| Offer | Backed by |
|---|---|
| Question about the CPU default, with numbers and the test script | E3 |
| Let plugins set frequencies and sphere samples | E8 |
| Source stronger in the middle | Our fork, commit `f4ef05c` |
| Close-surface correction in the newer request path | Our fork, commit `760a1ec` |
| A free horn library plugin | WP4, once stable |

## WP9. Retire our engine fork

Only after WP3 has run real nights for a month without a mismatch. Then make upstream the default for new work, keep the fork installable for old
runs and the two features in section 7 of the contracts doc, and stop adding to it. **Never** delete it: archived results name it.

## WP10. Arrays

Export finished speakers as `.blabsp`, open them in Boundary Lab Deploy, then compare with our own superposition preview
(`hornlab_search/system/component_assembly.py`). After that, consider "how it behaves stacked" as a readout.

## WP11. Monthly pin check

Once a month: fetch Boundary Lab, run the E1, E7, E11, E12 and E13 checks on the new commit in a scratch folder, write one line in
`docs/ISSUES.md`. Move the pin only between studies.

## Research questions

| # | Question | Method | Decides | GPU |
|---|---|---|---|---|
| **R1** | Same answers, speed and memory on the 4060? | WP2 | Option C | Yes |
| **R2** | How long does a whole speaker with box air take on the 4060? | WP2, last row | Whether D can search or only check | Yes |
| **R3** | **Does the air inside the box change which speaker wins?** | WP5 step 1 | Size of option D | Yes |
| R4 | Do our coarse woofer meshes hold up? | Same speaker, 3 mesh sizes | How far to trust R3 | Yes |
| R5 | Are the foam presets realistic? | Preset against a published measurement | WP6 | No |
| R6 | How sensitive is the phase plug report to mesh size? | Their `compression_driver` example, 3 mesh sizes | WP7 | No |
| R7 | Does our superposition preview match `.blabsp`? | One speaker, both ways | WP10 | Some |
| R8 | Does the engine free GPU memory on Windows after a crash? | WP2, last line | Unattended nights | Yes |
| R9 | What is JW Sound planning, and how stable is the plugin API? | Owner's message | WP4 | No |
| R10 | What do users complain about in the forum thread? It blocks automated reading | Owner reads, pastes the useful parts | WP4 | No |
| R11 | Which archived horns truly need the close-surface correction? | Re-solve a few with it off | WP9 | Yes |
| R12 | Does either tool match a microphone? | Measure one printed horn, import, compare | Trust in everything | No |

## First hour for the next orchestrator

- [ ] Read this packet's [README](README.md) and section 1 to 5 of the [contracts](03_ARCHITECTURE_AND_CONTRACTS.md)
- [ ] Check which owner decisions are answered. None answered: stop and ask
- [ ] Fetch Boundary Lab and note how far `main` has moved past `5033c9d`
- [ ] Check open pull requests [#90](https://github.com/JWSound/boundary-lab/pull/90), [#95](https://github.com/JWSound/boundary-lab/pull/95) and
      [#96](https://github.com/JWSound/boundary-lab/pull/96)
- [ ] Record yourself as parent integrator in `docs/ACTIVE_STATE.md`
- [ ] Start WP1. Start WP2 too if decision 3 is yes and no night is running
