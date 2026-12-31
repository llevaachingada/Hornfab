# Wave first, wall second (started 2026-12-29)

**Status, 2026-12-29: the idea works in a turned-around form, in simulation.** Send the wanted beam back into the real horn; the two waves on the wall say where to push it. The working FAV-013 goes from score 0.755 to 0.439 in six solves, with a steadier diagonal, more loading and dents half as deep near the driver; shape rules met. The GPU solver confirms it (0.463 against 0.762, fine check). No print and no measurement. Scratch code. No change to project code, scoring or queue.

Question (owner): every search so far changes a wall and asks what sound comes out. Can we turn it around: choose a sound field that already has the 80 x 50 degree beam, continue it back toward the driver, and put the wall where no air crosses?

| Read | For |
|---|---|
| [FINDINGS.md](FINDINGS.md) | **Start here.** Answer, results, pictures, options, sources |
| [WRAPPED_HORN.md](WRAPPED_HORN.md) | Second horn: the wrapped speaker horn on its box and woofer, two better versions, files for the GPU |
| [PLAN.md](PLAN.md) | Runbook: stages, gates, exact commands, decisions for the owner |
| [LEDGER.md](LEDGER.md) | What was done, how, what came out, newest entry last. Mistakes and corrections included |
| [research/outside_report.md](research/outside_report.md) | Report of the one outside-research agent, with its read levels |
| `configs/` | `ff_w29*.yaml`: the first horn, confirmed on the GPU. `wr_long_throat*.yaml`, `wr_short*.yaml`: the wrapped speaker horn, ready for the GPU. `wr_poses.json`: where they sit on the box |
| `figures/` | The pictures used in FINDINGS |
| `scripts/`, `scripts/three_d/`, `scripts/wrap/` | Throwaway test code for round horns, for 3D, and for the wrapped speaker horn with box and woofer. Not solver code for the project. Paths point to the cloud session's scratch folder |
| `data/` | Results of the tests, walls and predictions of the new horns |

Parent integrator: the cloud Claude Code session that started this lane, branch `claude/eloquent-mendel-inyaoo`. If it stops, the next agent that reads the ledger takes over and says so in the ledger.

## Rules that apply here

- Hard rule 2 (never write a solver, mesher or Green's function) stays. The round test uses NGSolve, an existing finite-element library, and spherical waves from SciPy. If the owner wants the wave-fit method in the project itself, that needs an amendment.
- One constant angle per plane, H and V equal. The round test has one angle only.
- Results on round horns in an endless flat baffle do not carry over to 80 x 50 freestanding horns without a new test.
