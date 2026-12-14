# Handback: 1-inch loading study (14 December 2026)

Read [README.md](README.md) first. Nothing committed, launched or queued.

**Files owned by this study:** everything in `docs/evidence/crowex_1in_loading_2026-12-14/`, plus git-ignored `runs/analysis/crowex_1in_2026-12-14/`. No shared production file was edited in this pass. My earlier shared-code hunks still await parent review.

| Owner | Action |
|---|---|
| Campaign A | Schedule stage A from `data/staged_proposal.csv`. X and R configs depend on the uncommitted `MeshSpec.driver_exit` fix: **without it, exits can return each other's cached results.** R01/R02 must run through `tools/geometry/rosse_rect_cli.py`; the stock loader refuses them |
| Campaign A | S1 and S2 need only the parent horn's stored config with a new frequency list. Multiply 1-inch frequencies by 0.7056. The 18 mm brief stays correct for the solve |
| Geometry owner | The sculpted R-OSSE families refuse any exit but 36 mm / 2 deg (`sculpted_rosse_family.py:63-68`). If S1 passes, add a uniform-scale option as a new family version, so old recipe hashes are unchanged. Keep wall thickness separate from the scale |
| Campaign S | The installed cache identity must include exit size and a scale factor before any 1-inch horn is installed |
| Fitness owner | Consider reporting H wobble from the crossover upward, and diaphragm displacement beside Re z. Report only; no score change proposed |
| Parent | Do not run the K2 draft: it uses a 36 mm exit |

**Not verified:** coverage of any new X or R variant; `ddef` above 11.3 kHz; mesh convergence of the scaled horns; any real driver's exit field; any 1-inch horn installed.
