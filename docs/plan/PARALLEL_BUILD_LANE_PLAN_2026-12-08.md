# Parallel build lane plan (2026-12-08)

For an orchestrator in a separate session. It runs beside two other lanes and must not touch them.

## Summary

The roadmap's goal is a speaker someone can build. The biggest gap is basic: **10 of the owner's 11 favorite horns
cannot be exported for CAD or printing.** This lane fixes that, then removes the things most likely to stop the
collaborator or lose data.

| # | Work package | Why now | Effort (estimate) |
|---|---|---|---|
| A | Export favorite horns as buildable parts | `export_step` refuses every point-grid horn | 3-4 days |
| B | Which 1.4-inch drivers survive a 700-900 Hz crossover | The main design goal has no driver check on the favorites | 1-2 days |
| C | Bayesian proposals for v10/v11 horns | "Let the model propose" refuses the current scoring | 2-3 days |
| D | GUI freeze after a code change | One page request can block the whole server for over 90 s | 1 day |
| E | Clean-machine install check | CI tests Linux only; the README's install command leaves out BoTorch | 1 day |
| F | Data safety | The drive is 97% full and holds the working copy of the solve library | 1 day |
| G | Small verified defects and the senior-notes backlog | Cheap, and they mislead people | 1-2 days |

Start A, B and D together. If time is short, finish A.

## 1. The other lanes

| Lane | Owns | Do not edit |
|---|---|---|
| Main session | Overnight GPU queue and its results, PR 84, DI step sizes, horn + woofer library, optimizer benchmark | `tools/system/two_way_library.py`, `tools/analysis/{optimizer_benchmark,gp_calibration,di_pair_runs}.py`, `hornlab_search/design_intelligence/`, `hornlab_search/bo/`, `hornlab_search/objective/`, `runs/nights/` |
| Explorer alignment ([plan](EXPLORER_ALIGNMENT_PLAN_2026-12-08.md)) | Live index, goals, ranking, horn page | `hornlab_search/explorer/` except `launchpad.py` (C), `gui/server.py`, `gui/static/explorer.js`, `examples/explorer*` |

If a fix needs one of those files, write the exact change in the handback. Do not make it.

## 2. Work in a separate worktree

Tonight's jobs import code live from `C:/Users/hunte/Hrns/hornlab-search`. **An edit there can change or break a running
experiment.** The owner starting this lane is the approval for one worktree that `AGENTS.md` asks for.

```powershell
git -C C:/Users/hunte/Hrns/hornlab-search fetch origin
```

```powershell
git -C C:/Users/hunte/Hrns/hornlab-search worktree add C:/Users/hunte/Hrns/hornfab-build-lane -b build-lane-2026-12-08 origin/hornfab-all-2026-11-18
```

- **Python:** use `C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe` with `PYTHONPATH` set to the worktree. That
  environment is installed against the main checkout, so first prove which copy loads:
  `python -c "import hornlab_search; print(hornlab_search.__file__)"`.
- **Data:** `runs/`, `dataset/` and `system_runs/` exist only in the main checkout. Read them by absolute path. Never write there.
- **Git:** only the orchestrator commits, only on `build-lane-2026-12-08`. Open a draft PR against `main`. Do not merge it: the
  main session merges after the queue ends and PR 84 is in. Every push updates `docs/CONTINUITY.md` and `docs/ISSUES.md`.

## 3. Rules while the queue runs (until about 10:00 on Dec 9)

Check with `tools/night_status.py`. Do not assume the time.

- No GPU work, Julia, `hornlab-search run/search/verify/selftest`, `gpu-clean`, or tests marked slow, gpu, crosscheck or native.
- At most 4 busy CPU processes, pytest `-n 3`, and the five thread-cap variables set to 1 (the fifth is `VECLIB_MAXIMUM_THREADS`).
- Memory and disk are tight (about 9 GB RAM and 31 GB disk free at 20:05). Create no new Python environment on this
  computer. Stop heavy work if free disk falls below 20 GB.
- The owner's GUI is on port 8765. Use 8830-8839 and stop what you start.
- **Generator source files are fingerprinted.** Several files in `design/generators/` hash their own bytes, and saved horns
  store that hash. Even a whitespace or BOM change can make old horns refuse to load. Read the `hornlab-generator-family`
  skill first. Before and after any edit there, compare `implementation_digest()` for every registered family.
- Read `AGENTS.md` first. No loosened tolerances or skipped tests. Search `NOTES_FOR_SENIOR.md` and the logs; do not read them whole.

## 4. Work packages

### A. Buildable horns

**Problem.** `mesh/build.py::export_step` supports formula horns only. FAV-007 is the only favorite that qualifies; the
other ten are point-grid horns with 3 mm walls. The stored solver mesh is not a printable part: its throat is closed by the
sound source and it has no driver mount.

**Build**
1. Make a solid from the generator's own point grid (inner surface, outer shell, open throat) with `build123d`, already used
   by `tools/cad/` and the `[cad]` extra. Do not write a mesher. The HF950 "STEP cap blocker" in the senior notes is a
   different problem: no acoustic source cap is needed here.
2. Add a rear driver flange from sourced dimensions: exit diameter, bolt circle, hole count and size. If a drawing is missing,
   export without holes and say so.
3. Offer a thicker outer wall without moving the inner surface. 3 mm is a solver value, not a checked structural choice.
4. Split into bolted or glued sections for a given print-bed size. Also write STL.
5. Wire it into `hornlab-search export-step` for grid horns. Leave the GUI button for later (`gui/server.py` is not ours).

**Accept**
- All 11 favorites either export or give a specific reason. At least 9 export, including FAV-001, FAV-008 and FAV-010.
- Each solid is valid and watertight, has an open throat, and reports minimum wall, volume, size and any self-intersection.
- The distance from the exported inner surface to the solved mesh is measured and reported. Target: 95% within 0.2 mm,
  maximum 0.5 mm. If a horn misses, report it; do not change the target.
- Existing formula-horn exports are unchanged.
- One rendered sheet and one step-by-step build note for a single horn.

**Not claimed:** that a printed horn measures like the simulation.

### B. Drivers for a 700-900 Hz crossover

**Problem.** The solver uses an ideal source. Whether a real 1.4-inch driver has enough excursion and output at 700 Hz on
these horns has not been tabulated. The model exists (`driver/compression.py`, `tools/loudness_report.py`,
[guide](../guides/DRIVER_MODEL.md)) and needs no new solves.

1. Research worker: maker sheets, and published impedance, plane-wave-tube or distortion measurements for the 1.4-inch
   drivers in `drivers/catalog/`. Record the source, the conditions and what is missing. Never fill a gap with a guess.
2. Run the model on the favorites that have a 1.4-inch throat at 700, 800, 900 and 1000 Hz with a stated crossover slope.
   Report excursion, level at 1 m and the limiting factor, with a range for every assumed parameter.
3. Check the model against at least one published measurement on a known horn or tube. If none is usable, say so at the top.

**Accept:** a table a builder can use to pick a driver and the lowest sensible crossover per horn, with each number marked
published, modelled or assumed. Differences between horns are more reliable than absolute levels; say that beside the table.

**Files:** `drivers/catalog/`, `examples/drivers/`, `docs/evidence/driver_crossover_2026-12-08/`.

### C. Bayesian proposals for current scoring

**Problem.** `bayes_eligibility` in `explorer/launchpad.py` calls `studies/production.py::objective_admission`, which refuses
v10/v11 tasks unless they are registered and their brief meets the size rules. Most recent horns are v11.

1. Trace every refusal from the horn page to a launchable package. List which are real safety checks and which are
   registration gaps. Count the v11 tasks that have at least 100 compatible solves.
2. Close the registration gaps with the existing admission mechanism. Keep the identity, size-policy and data-minimum checks.
3. Prove it on two v11 horns from different families: cohort, study, analysis, proposal, package and dry run. No solve.

**Accept:** both run end to end; a task with 99 solves, a mixed-brief cohort and an oversize brief are still refused, with
tests; v4/v7 behavior is unchanged.

**Stop and report** if it needs a change in `bo/` or `objective/`, or if admission needs a new scientific judgment. Until the
overnight benchmark is read, do not claim that Bayesian search beats CMA.

**Files:** `studies/`, `explorer/launchpad.py`, `tools/analysis/study_cohort.py` and their tests. `studies/package.py` pins
source hashes, so old packages must still report their mismatch clearly.

### D. GUI freeze

**Problem.** After a code change, the first `/api/configs` or `/api/typologies` request rebuilds every seed shape inside the
server process. It is CPU-bound, so every other page waits, for over 90 s.

1. Run the check in one child process with a single-flight guard, and let the pages show names at once with "checking shapes"
   until it ends. Keep the disk cache. Start in `gui/data.py` (`list_configs`, `_config_seed_materializes`, `_code_stamp`). If
   the page change needs `gui/server.py`, hand back that hunk.
2. Optional: `_cross_row_min_distance` in `grid.py` allocates about 1 GB per call. Change it only if no
   `implementation_digest()` moves and the result is bit-identical on every registered config.
3. Then sweep every page except Explorer in a real browser at 1440 and 390 px, light and dark: console errors, failed
   requests, blank areas, sideways scroll. The last audit had no browser.

**Accept:** with a cold cache, `/api/status` answers within 2 s while the check runs, two simultaneous requests start one
check, and a crashed child gives a clear message and can be retried.

### E. Clean-machine install

**Problem.** CI runs on Ubuntu with hand-picked packages. The README installs `.[dev,crosscheck]`, which leaves out BoTorch
and `ribs`, and the owner's setup splits them across two environments.

1. Add a manually started GitHub Actions workflow for Windows and macOS that follows the README in a new clone, installs the
   documented extras into **one** environment, runs `doctor`, loads a small Explorer bundle and runs a short test set.
   GitHub's runners are used so nothing is installed here.
2. Fix what it finds. Document one environment that has BoTorch and `ribs` together, or prove they conflict.
3. List remaining owner-specific paths in product code and `tools/`. Leave historical evidence and `scratch/` alone.

**Accept:** the workflow passes on both systems, or each failure has an owner and a reason. Solver and Julia steps may be
reported as not covered.

### F. Data safety

**Problem.** The solve library lives on a drive with about 3% free. The last Hugging Face staging folders are from Nov 28.

1. Inventory, read-only: size and count of `runs/`, `dataset/`, `system_runs/` and the staging folders, what exists only here,
   unreadable or half-written files, and what is newer than the last upload.
2. Write a short runbook, plus a script only if `tools/hf_sync.py` cannot do it: an incremental copy to a drive the owner
   names, with checksums and a restore test.
3. Rehearse on a sample of at most 500 MB. List what could be reclaimed, with sizes.

**Delete, move, compress or upload nothing.** The owner decides, and handles Hugging Face.

**Accept:** the restore rehearsal matches checksums, and the owner gets one page: what is at risk, one command, what it needs.

### G. Small defects and the notes backlog

Confirm each in code first. One small commit per item, with a test.

| Item | Where |
|---|---|
| Evidence runs are chosen by config name only, so a run under another brief can be used | `tools/analysis/{space_card,links}.py` |
| A refused shape enters the quadratic model as J = 1000 | `search/cma.py`, `surrogate: lq` only. Default CMA must stay bit-identical |
| A 7.7 dB on-axis notch passes the 60 dB null guard, so off-axis levels look like gains | `system/crossover_study.py` |
| `pose.clearance_mm` is the required gap, not the achieved one. Add a clear field; keep the old one for readers | `system/assembly_pose.py` |
| Byte-order marks | `search/evaluate.py`, `studies/package.py`. Leave `_rolled_rect_terminal_v1.py` unless its digest is proven unused |

Then cut `NOTES_FOR_SENIOR.md` (2,581 lines) down to a short list of open items, each checked against the code and linked to
its original text, and move the rest unchanged to `docs/history/`. A test or tool may read the file, so search for uses first.

## 5. Order and workers

| Wave | Orchestrator | Worker 1 | Worker 2 |
|---|---|---|---|
| 1 | A: solid from the grid, on FAV-001 | B: driver research | D: GUI freeze |
| 2 | A: the other ten, flange, split | E: install workflow | F: inventory and rehearsal |
| 3 | C: Bayesian admission | D: browser sweep | G: small defects |

- Two workers at a time, medium effort, never two on the same files. The orchestrator keeps A and C, the hardest parts.
- Give each worker a short scope, exact files and an output file to append to. Long contexts have killed workers here.
- Check each result yourself before calling it done. Workers do no git.
- Run the offline suite once per wave, not per worker, and compare failures with a run on the base commit.

## 6. Left out on purpose

| Item | Why |
|---|---|
| Explorer ranking, live index, universal scoring | Explorer lane |
| DI steps, horn + woofer analysis, GP noise level | Main session; needs tonight's results |
| Research lookup quality (blind test failed) | Advisory only, and a fair fix needs a newly written blind test |
| More HF16K geometry nights | Above about 11 kHz the answer depends on a source model nobody has measured |
| Restart strategy and the `beamwidth_deg` edge case | A benchmark question and a frozen contract; see the [math audit](../evidence/math_audit_2026-12-08/README.md) |

## 7. Questions for the owner

None blocks the start.

1. **Print-bed size and material?** Default: 250 x 250 x 250 mm, PETG.
2. **Which horn first?** Default: FAV-001.
3. **Which drive for backups?** Needed only to run the real backup in F.

## 8. Handback

Write `docs/handoffs/PARALLEL_BUILD_LANE_HANDBACK.md`: per package, what works, the command that proves it, what failed,
changes needed in other lanes' files, and the PR link. Lead with the exported horns.

## 9. Prompt to start the session

```text
You are the orchestrator for HornFab's parallel build lane. Read C:/Users/hunte/Hrns/hornlab-search/AGENTS.md, then
docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md in that folder, and carry out the plan. I approve the one worktree and branch
it describes, pushing that branch, opening a draft PR, and up to two Sonnet subagents at a time at medium effort. Make all edits
in the worktree: an overnight GPU queue is importing code from the main folder. No GPU work. Do not merge. Start with wave 1,
use the defaults for the open questions, and keep going through the waves without waiting for me unless you hit a stop
condition in the plan.
```
