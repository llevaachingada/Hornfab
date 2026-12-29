# Wave first, wall second (started 2026-12-29)

**Status: WORK IN PROGRESS. Research plus a small numerical test on round horns. No 3D horn, no print, no measurement, no change to code, scoring or queue.**

Question (owner): every search so far changes a wall and asks what sound comes out. Can we turn it around: choose a sound field that already has the 80 x 50 degree beam, continue it back toward the driver, and put the wall where no air crosses?

| Read | For |
|---|---|
| [FINDINGS.md](FINDINGS.md) | **Start here.** The answer so far, the options, the math in plain words, sources |
| [LEDGER.md](LEDGER.md) | What was done, how, what came out, newest entry last. Its last entry names the next step |
| [research/outside_report.md](research/outside_report.md) | Report of the one outside-research agent, with its read levels |
| `scripts/`, `data/` | The throwaway test code and its results. Not solver code for the project |

Parent integrator: the cloud Claude Code session that started this lane (Opus 5.6), branch `claude/eloquent-mendel-inyaoo`. If it stops, the next agent that reads the ledger takes over and says so in the ledger.

## Rules that apply here

- Hard rule 2 (never write a solver, mesher or Green's function) stays. The round test uses NGSolve, an existing finite-element library, and spherical waves from SciPy. If the owner wants the wave-fit method in the project itself, that needs an amendment.
- One constant angle per plane, H and V equal. The round test has one angle only.
- Results on round horns in an endless flat baffle do not carry over to 80 x 50 freestanding horns without a new test.
