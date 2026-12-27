# Parallel build lane + Explorer handback (2026-12-08)

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

> **Successor plan:** the finish/expand/harden work is carried by
> `docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md` on `explorer-live-2026-12-08` (merges first).
> It lists the remaining packages (C, F, H 3-7, the install-workflow dispatch) and the owner
> decisions. This file records what each package shipped.

Owner-approved worktrees and branches, one draft PR each, no merges. Every push updated
`docs/CONTINUITY.md` and `docs/ISSUES.md` in the same commit. No GPU work was run for any of this;
the overnight queue `audit_library_2026-12-08` held the GPU lock throughout.

| Lane | Worktree | Branch | PR |
|---|---|---|---|
| Explorer | `C:/Users/hunte/Hrns/hornfab-explorer` | `explorer-live-2026-12-08` | [#86](https://github.com/llevaachingada/Hornfab/pull/86) |
| Build lane | `C:/Users/hunte/Hrns/hornfab-build-lane` | `build-lane-2026-12-08` | [#87](https://github.com/llevaachingada/Hornfab/pull/87) |
| Cleanup | `C:/Users/hunte/Hrns/hornfab-cleanup` | `repo-cleanup-2026-12-08` | [#88](https://github.com/llevaachingada/Hornfab/pull/88) |

Pre-cleanup way back: tag `pre-cleanup-2026-12-08` at `54e608c8`, pushed.

---

## Explorer lane (WP1 partial, WP2 core, visuals, final brief)

**What works**

- **Live index over every solve.** `hornlab_search/explorer/live.py`: derived SQLite index
  (`runs/explorer/live.db`, WAL, one OS-locked writer, batched idempotent commits). Every
  `<tier>/designs/<hash>/` folder is in exactly one state with a recorded reason: at measurement
  33,862 scorable, 15,966 band-short, 7,470 duplicate, 8,447 refused/failed, 210 pending.
  Routine sweep 12.5 s, active sweep 2.9 s, first fill 381 s, query view 6.3 s.
- **Coverage proof:** 0 keys of the published generation missing from the live index, 64 new DI
  solves added.
- **Ranking unchanged:** `query.Snapshot.from_state` runs the existing query engine over live rows;
  the published loader is untouched and a `gen` pin still refuses a missing generation.
- **R8 fixed:** brief name, driver exit radius, source cap, symmetry and distance are read from each
  tier's `config.yaml`.
- **GUI:** `/api/explorer/live` status; one detached below-normal-priority indexer; `LiveView`
  single-flight materialisation per revision (never reorders a page mid-read); live strip with
  "up to date", "N new horns - show", "N revisions behind - refresh"; a collapsible "every solve
  accounted for" table with each state's count and the recorder's top reasons.
  `HORNLAB_EXPLORER_DB` lets a development GUI read a database kept outside the checkout.
  Verified against a running server: `/api/explorer/query` answered from `generation=live-18`
  while the database was at revision 18, not from the published snapshot.
- **Cards and charts:** software z-buffer card renderer (renderer median 8-10 ms, p90 <= 14.7 ms),
  run-page isobar maps with a solved-frequency caption, and the run page's response / DI /
  impedance / wall-section / score-term / balloon charts on the horn page. 12 screenshots at 1440
  and 390 px in both themes; run page unchanged.
- **Registered home brief** `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml`
  (H 900, V 1600, equal weight, constancy 2/0.0625, 500x390x300 soft) with the owner's cost table
  reproduced and the stronger costs measured (random 45-55 V = 2.556 J, jumping = 8.000 J).
  `examples/explorer_goals.yaml` routes 1/1.4/2-inch lists by recorded exit radius; below-knee rules
  BK-1 (scored) and BK-2/3 (reported); [rules doc](../evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md).
- **Preregistration** for a 500 mm / 3-degree wobble search (150 valid) written, nothing launched.

**Command that proves it** (worktree, CPU-only):

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-explorer"
.venv\Scripts\python.exe -m hornlab_search.explorer live --status --db C:\path\to\live.db
.venv\Scripts\python.exe -m pytest tests/test_explorer_live.py tests/test_explorer_live_strip.py tests/test_explorer_improve_gui.py -q
node tests/explorer_visuals.mjs ; node tests/explorer_live_strip.mjs
```

**What failed / limits**

- No per-goal J in the index yet (WP3 scoring): the page ranks with the home-goal steadiness
  descriptor, not the registered brief's J. The goals file and brief exist and are validated.
- The accounting table is a one-line strip, not the full panel the plan sketches.
- Card renderer: a few white rim speckles remain on some preview meshes; real high-DPI, Firefox,
  Safari and real-GPU WebGL were not verified.
- In-page card wall-clock samples reached 60-110 ms under load even though the renderer bench is
  under 15 ms; the evidence says so and does not claim every sample is under 25 ms.

**Findings for the owner**

- None of the best 500 mm horns follows the installed 12-inch cone below the knee (V at 900 Hz is
  10-20 degrees too narrow); expressing that needs a new objective term.
- `objective/replay.py::Brief.brief_hash` hashes `raw["path"]`, so relative and absolute paths give
  different brief hashes (`ce69cabf...` vs `ed9ffa56...`). Exact patch recorded in
  `NOTES_FOR_SENIOR.md`; not applied because `objective/` is the main session's file.

---

## Build lane

### A. Buildable horns - DONE (12 of 12)

All 11 favourites plus `521ba24f0c73` export from the generator's own point grid as valid,
watertight, non-self-intersecting solids with an open throat, a rear flange where a driver is
chosen, and sections for a 250³ bed. Inner surface vs the solved mesh: p95 0.006-0.028 mm, max
0.027-0.081 mm (target 0.2 / 0.5 mm, not retargeted). The formula path is untouched and FAV-007
still exports through it. I re-parsed the section STLs of FAV-001/008/HOME500: zero open edges,
volumes match, no self-intersection.

```powershell
PYTHONPATH=C:\Users\hunte\Hrns\hornfab-build-lane
.venv\Scripts\python.exe tools/cad/printable_horns_2026-12-08.py            # 12/12, exit 0
.venv\Scripts\python.exe -m pytest tests/test_export_solid.py -q           # 7 tests
```

The 124 STL are committed (14.1 MB); STEP B-reps are not (214 MB, and the pre-commit gate blocks
the 15 MB HOME500 file) - regenerate in about two minutes. A rendered sheet and a step-by-step
build note for `521ba24f0c73` are in the evidence folder.
[Evidence](../evidence/printable_horns_2026-12-08/README.md). Open question for the owner: which
2-inch driver the no-hole plates (FAV-002/004/005, HOME500) should be drilled for. Not claimed: a
printed horn measures like the simulation.

### B. Drivers for a 700-900 Hz crossover - DONE

Six catalog 1.4-inch drivers, eight favourite horns, every number marked published / modelled /
assumed. Only the FaitalPRO HF1440-8 is rated to 700 Hz; DE1090TN/ND1460A/HD1480T 800 Hz, HF146
900 Hz, CDX14 1000 Hz. No 1.4-inch driver publishes Xmax, so high-SPL survival is not certified
(~0.35-0.39 mm peak demanded at rated power). Absolute horn SPL is **not** validated (no
same-horn/tube measurement was reproducible). [Evidence](../evidence/driver_crossover_2026-12-08/README.md);
`reproduce.py --data-root <main checkout>` runs in 21 s, exit 0, and is byte-stable except its
provenance timestamp.

### E. Clean-machine install - DONE except the GitHub run

`.github/workflows/install-check.yml` (workflow_dispatch, Windows + macOS) follows the README into
**one** environment (`.[dev,crosscheck,bayes,qd]`), imports the full optional stack, runs `doctor`
allowing only `gpu`/`backend`, loads an Explorer fixture through the production query path, and runs
a bounded 5-test selection. `bayes` and `ribs` do not conflict (no disagreeing pin; the owner's venv
already holds both), so the README command was corrected. Verified locally: YAML parses, `doctor`'s
`FAIL <label>` format matches the parser (12 checks), fixture loads (9 observations / 8 ranked rows),
5 tests pass. **Not run on GitHub:** both `gh workflow run` and the REST dispatch refuse because the
workflow is not on the default branch; start it from the Actions UI on this branch, or after merge.
Owner-specific absolute paths in product code/tools are listed in
[install_check_2026-12-08](../evidence/install_check_2026-12-08/README.md).

### D. GUI freeze - DONE

Seed-shape materialisation no longer runs in a request. `list_configs(..., defer=True)` returns
names at once with `seed_check: "checking"` and `disabled: null`, and one single-flight child
(`python -m hornlab_search.gui.seed_check`) fills the existing memo + disk cache; a later poll
returns the answer. Measured: cold `/api/configs` 1,385 names in 35 s while `/api/status` answered
in 0.57-0.78 s; two simultaneous requests started exactly one child; a killed child is reported and
`?retry=1` finishes. 684 GUI tests pass, 92/92 browser pages clean at 1440/390 in both themes.
Top-level state is on `GET /api/seed-check` because the array bodies cannot carry a top-level key
(the one deliberate, documented deviation). `design/generators/grid.py` was left alone: its bytes
feed saved-horn digests. [Evidence](../evidence/gui_freeze_2026-12-08/README.md). Residual: names
still take 15-35 s cold HTTP because of the catalog build, not the gate.

### G. Small verified defects - DONE

All five confirmed in code and fixed with one test each (123 focused tests pass): evidence identity
(a same-name/different-brief run is refused), the opt-in `surrogate: lq` model no longer learns a
J=1000 refusal (default CMA untouched by construction), a 7.7 dB on-axis notch is refused as the
directivity reference using the module's existing 6 dB local-dip rule, `pose.clearance_mm` stays the
required gap with a separate `achieved_clearance_mm` (geometry id unchanged), and source BOMs are
gone with `utf-8-sig` reads. **Consequence:** `studies/package.py` is in `EXECUTION_CODE_FILES`, so
packages pinned before this commit refuse as "execution code changed"; truthful, but they cannot be
re-validated until re-pinned. [Evidence](../evidence/small_defects_2026-12-08/README.md).

<!-- A / D filled when the workers hand back -->

---

## Cleanup lane

### H step 2 (inventory) - DONE, nothing moved

1,152 rows cover all 8,896 tracked files: 165 current (750.5 MB), 552 history (72.4 MB), 435 remove
(7.9 MB). Every remove is `scratch/` or a root `scratch_*.json`; no doc, plan, evidence, research,
knowledge, brief or config is scheduled for removal; `docs/plan/00`-`09` are all `current`. Four
scratch fixtures are read by `tests/test_gui_views_analysis_m1.py:23` and are move-first.
[Summary](../evidence/repo_cleanup_2026-12-08/SUMMARY.md). Commands:

```powershell
python docs/evidence/repo_cleanup_2026-12-08/build_inventory.py     # regenerate
python docs/evidence/repo_cleanup_2026-12-08/verify_inventory.py    # independent check
```

Steps 3-7 (front door, open lists, archiving, scratch removal, skills audit) are **not started**.
Remote branches, moving the render images out of git, history rewriting and deleting untracked files
are listed for the owner in the plan and were not touched.

---

## Open items for the main session / owner

1. Merge order Explorer -> build lane -> cleanup, after the night ends.
2. **Two home-brief identities exist.** The Explorer lane registered
   `home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml` (band 900, constancy
   2.0/0.0625 — the owner's stated starting point). The main session's reseed campaign uses
   `home_two_way_2026-12-08/..._steady{,_2in}.yaml` (band 350, constancy tolerance 0.165). The same
   horn gets a different home J under each (a 45/55 jump: 1.5 J vs 8.0 J). Pick one identity or label
   every table with its brief path; never rank J across them. Details in `NOTES_FOR_SENIOR.md`.
3. `objective/replay.py` brief-hash path defect (exact patch in `NOTES_FOR_SENIOR.md`).
4. WP3: score stored rows under the registered brief in the live index (goals file ready).
5. WP5: measure the J tie margin with GPU solves; the 1.1 J figure is still unmeasured.
6. Remaining work packages not started: C (Bayesian admission for v11), F (data-safety inventory
   and restore rehearsal), H steps 3-7 (front door, open lists, archiving, scratch removal, skills
   audit). Each has a frozen brief in the plan; no code was written for them.
