# One-surface speaker: run sheet for the agent on the owner's PC

**Status: LIVE, 2026-12-29. Owner asked for it: "a handoff that allows a local agent to do actual testing and validation and exploration using BEM solves on our GPU".**
Parent integrator: the agent on the PC that takes this over. It alone commits and pushes. Theory, options and sources: [01 Basis](01_BASIS.md). Numbers and pictures: [evidence](../../evidence/one_surface_tuning_2026-12-29/README.md).

## In one minute, for the owner

- **Your idea works on paper: horn, woofer guide and cabinet as one surface, tuned together.** The woofer slides up behind the horn's lip, and a wall map then moves every spot of the front at once.
- **In your 500 mm box** the up-and-down error falls from 2.4 dB (first round) to 1.0. The side lobe below the axis drops by 7 dB, and the beam runs straight from 800 Hz up.
- **Not there yet:** with plain filters the 500 mm body's beam is 57 degrees tall, two over your window of 45 to 55. The 650 mm one sits at 51. Run 3 works on that.
- **All of this is simulation on a coarse mesh.** Your graphics card can now check it on fine meshes up to 12.7 kHz, and try four more layouts the same way.
- **You start it once.** The agent stops after five runs and shows you the shapes. Nothing gets printed, and no score changes.

![Tuned bodies](../../evidence/one_surface_tuning_2026-12-29/views.png)

## What the cloud already settled

| Question | Answer | How sure |
|---|---|---|
| Can the woofer sit behind the horn's lip? | Yes. Lip whole, 19 mm of material behind it, basket clear of the horn | Built and checked |
| Does that pocket ring? | No, 200 to 1200 Hz | Solved, stiff cone |
| Does it help the blend? | 2.38 to 1.41 dB before any tuning, same horn, same box | Solved |
| Does the wall map hold for horn, woofer and filter together? | Twelve steps within 0.035 dB of their prediction | Solved |
| Best layout so far | **tuck** (500 mm box) and **B** (650 mm box) level up and down. B better side to side and in loading | Solved, 20 mm mesh |
| Best filter | 48 dB per octave, crossover as low as the driver allows | Solved |
| Set-up | Smooth bumps on the finished skin, sum of both drivers as the goal, filter re-fitted inside, one Boundary Lab solve per step | [Options compared](01_BASIS.md#set-up-options-compared) |

## Start it (owner)

Open a Claude Code session on your PC in the HornFab folder and paste this:

```text
Run the one-surface speaker tests on this PC's graphics card.

Read first: AGENTS.md (GPU and Julia hygiene, one-surface amendment), then README.md and 01_BASIS.md in docs/handoffs/one_surface_gpu_2026-12-29/. They are on branch claude/nifty-bell-hrfrn9 (pull request 95), or on main if that is merged.

Do runs 0 to 5 in the order of the README, one at a time. Compare every result with its "go on" and "stop" columns. If the gate fails, stop and tell me.
Budget: 5 GPU hours, 60 solves. Don't change solvers, scores or Boundary Lab.

After run 5 stop. Show me the beam maps and the table. Say in plain words which shape won, by how much, and what is still only simulation. Conclusion first, short, pictures. Then commit and push as the README says.
```

## Before you start (agent)

1. Read `AGENTS.md` (GPU and Julia hygiene, one-surface amendment), then [01 Basis](01_BASIS.md), "Traps" first.
2. Work on branch `claude/nifty-bell-hrfrn9` (pull request 95), or on `main` once it is merged. Fast-forward only. Leave other people's dirty files alone.
3. **Budget: 5 GPU hours and 60 solves**, approved on 2026-12-27 and unused so far. A wall map counts as one solve. More needs the owner's yes.
4. One GPU job at a time. The scripts take the project's own card lock and refuse if a night is running. Run `hornlab-search gpu-clean` before and after.
5. Never edit a solver, Boundary Lab, BEAT or a score. If something is missing there, stop and report.

## The runs, in order

All commands from the project folder. `P` stands for `.venv\Scripts\python.exe docs\handoffs\one_surface_gpu_2026-12-29\pc.py`.

| # | Command | What it answers | Go on when | Stop when |
|---|---|---|---|---|
| 0 | `P check` | Are Boundary Lab, the scripts and the bodies here? No card needed | Last line `CHECK OK` | Anything else |
| 1 | `P gate` | Does the card give the cloud's wall map? One map of the tuned **tuck** body | `GATE PASS`: within 0.03 dB | `GATE FAIL`. Report both lines, change nothing |
| 2 | `P fine tuck` | Does the tuned shape hold on finer meshes, and how far did the horn's top octaves move? 8 solves, up to 12.7 kHz | Up to 8 kHz within 2 degrees of the cloud's numbers below. Above 8 kHz nobody has looked yet: write down what you find | Up to 8 kHz more than 2 degrees off: a mesh problem. Report before run 3 |
| 3 | `P tune tuck --from=cloud --mesh=14 --steps=2`, then `P fine tuck_fine --bands=high,top` | Can the horn's top octaves come back to one angle without losing the blend? 3 maps, 2 solves | Horn alone above 4 kHz at 75 to 85 by 45 to 55 degrees, and up and down at the crossover still under 1.1 dB. Best step is picked by itself | Predicted and solved more than 0.15 dB apart: use `--mm=5` once, then stop |
| 4 | `P layouts tuck235 B115 B A --steps=3` | Closer, a size between, larger, or simpler? Four layouts, 4 maps each, all tuned from scratch by the same rules | Table at the end | A layout that fails its build check is skipped, not forced |
| 5 | `P speaker NAME --fx=750`, then `--fx=800`, for the best two names | Plain filters, driver protected, beam maps 250 Hz to 4 kHz. 4 solves | Wobble 3.5 degrees or less up and down. Average angle inside 45 to 55: the cloud's tuck sat at 57 | |

**About 53 solves in total:** 1 + 8 + 8 + 32 + 4. A tuning map counts twice, once on the coarse and once on the fine mesh. How long one takes on the card is **not known**: run 1 prints it for the coarse mesh. If the sum goes past 5 hours, drop `A` first, then `B115`, and say so.

**After run 5: stop and show the owner** the pictures and the table from `P report`. Nothing after that without a yes.

## What each run should show

| Run | Prediction from the cloud |
|---|---|
| 1 gate | V 0.97, H 0.83, D 0.71 dB |
| 2 fine | Horn alone 4.6 to 8 kHz: 82 ±2.2 by 56 ±1.3 degrees tuned, 79 ±0.6 by 54 ±1.3 as built. **Up and down one degree over your window,** worst at 7 kHz (59). Above 8 kHz unknown |
| 3 tune | This is a trade. The loop now counts the top octaves twice: their error drops from 0.77 to 0.58 dB up and down and from 0.75 to 0.41 side to side. The crossover pays: V 0.97 to 1.04, H 0.83 to 0.94 (predicted by the map, not solved) |
| 4 layouts | As built: `tuck235` near 1.3, `B115` near 1.5, `B` 1.61 (solved), `A` 2.16 (solved). Tuned: about a third less. B near 1.05, because it now has to keep its top octaves and its front calm. **A should lose** |
| 5 speaker | tuck: vertical 57 ±2.0, horizontal 79 ±3.4 degrees, crossing at 707 Hz. Loudest beyond 45 degrees below the axis: 12 dB down or more |

The values for `tuck235` and `B115` as built are guesses between solved neighbours. `B265` and `B295` in `layouts.json` are spare variants of B.

## How to judge

- **Up and down first,** then side to side, then the diagonal, all from 800 Hz to 2 kHz against the same beam (53 x 80 degrees). Below 0.1 dB of difference two shapes are a tie: take the simpler or smaller one.
- **The horn's top octaves.** One angle, 75 to 85 degrees side to side and 45 to 55 up and down, up to 12.7 kHz. The loop hears the horn up to 8 kHz on a second, 7 mm mesh and counts those frequencies twice (`--hf=2`). If run 2 shows a drift above 8 kHz, add `--fine=5 --ff=4000,5000,6300,8000,10000,12500` to run 3. If the angle is still outside after run 3, try `--hf=4` once: the map predicts half the error again, for 0.05 dB more at the crossover.
- **If the card runs out of memory** on the finer mesh: `--fine=9 --ff=4000,5000,6300`, and say so in the report. Don't change anything else.
- **Shape rules:** no part of the horn's edge more than 3 mm ahead of its top or bottom middle, at least 10 mm of material behind the nose, no crossing walls. The scripts check all three.
- **Prediction against solve:** if a step wins less than half of what was predicted twice in a row, the shape is finished.
- **Not a score.** Never set these numbers against J, `L_spk` or the match score of the two-way work.

## After the owner's yes

| # | What | How |
|---|---|---|
| 6 | Box air, port and real motors for one finalist | Boundary Lab with an inside air mesh. Copy the method of `tools/cad/sawmod.py` (pull request 96). The wall map works there too, keep the same listening points |
| 7 | Tolerance | The same move with 1 mm of random waviness, and 5 degrees warmer air. The blend should move by less than 0.1 dB |
| 8 | Real compression driver | HF1440: 75 mm deep, 124 mm wide, from 700 Hz at 12 dB per octave ([data sheet](https://faitalpro.com/products/files/HF1440/8/HF1440_datasheet_8.pdf)). Impedance sweep in free air and on the printed horn |
| 9 | Print | `apply_move.py ... --stl` writes the skin in mm. Check wall thickness and splits with the owner |

## Report back

- Commit `results/` (small files only), one line per run in this file's table, entries in `docs/CONTINUITY.md` and `docs/ISSUES.md`, state row in `docs/ACTIVE_STATE.md`. Push, verify the remote SHA.
- Tell the owner in plain words: what won, by how much, what it looks like, what is still only simulation.
- Fields and meshes stay in `runs/one_surface_2026-12-29/` (ignored by git).
