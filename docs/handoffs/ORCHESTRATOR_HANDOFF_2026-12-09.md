# Orchestrator handoff — 2026-12-09 (successor)

> **Replaced, do not follow.** By the close-out package. Status checked 2026-12-26: [register](README.md).

For the agent that takes HornFab from here. The 2026-12-08 handoff
([ORCHESTRATOR_HANDOFF_2026-12-08](ORCHESTRATOR_HANDOFF_2026-12-08.md)) and its two plans remain the
source of the work packages; this document records **what actually shipped, what is verified, what
is not, and how to finish, expand and harden it without redoing anything**.

Read in this order, no more at first:

1. `AGENTS.md` (rules, precedence, owner amendments).
2. This file.
3. `docs/handoffs/PARALLEL_BUILD_LANE_HANDBACK.md` (on `build-lane-2026-12-08`; the Explorer
   branch does not carry it until merge) — per-package results, commands, PR links.
4. `docs/evidence/home_goal_2026-12-08/README.md` — the owner's goal; it wins over older plans.
5. The two plans: [EXPLORER_ALIGNMENT_PLAN_2026-12-08](../plan/EXPLORER_ALIGNMENT_PLAN_2026-12-08.md)
   and [PARALLEL_BUILD_LANE_PLAN_2026-12-08](../plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md). Treat
   their *work packages and acceptance tests* as authoritative; their progress tables are out of
   date and this file supersedes them.
6. Only then the branch `docs/CONTINUITY.md` of the lane you are working in, and `docs/ACTIVE_STATE.md`
   plus `tools/night_status.py` for what is running **now**.

## 0. Non-negotiable working rules

- **Ground every decision in recorded evidence.** Before any acoustic, geometry, scoring or
  optimisation decision, read `docs/knowledge/README.md`, the relevant family card and
  `docs/knowledge/FAMILY_LAWS.md`, and load the matching skill (list in section 8). Never invent a
  threshold, parameter, unit or formula. A new typology, shape law, mounting or objective term that
  encodes a **new acoustic priority** runs `hornlab-typology-research` first (or cites an existing
  dossier). Contradictions go to `NOTES_FOR_SENIOR.md` (append-only), never into an improvised third
  rule.
- **One GPU solve at a time, machine-wide.** No agent launches GPU work without the parent. The
  overnight queue imports live code from `C:/Users/hunte/Hrns/hornlab-search`; while it runs, all
  edits stay in the worktrees.
- **Worktrees only.** The approved worktrees are
  `C:/Users/hunte/Hrns/hornfab-explorer` (`explorer-live-2026-12-08`),
  `C:/Users/hunte/Hrns/hornfab-build-lane` (`build-lane-2026-12-08`) and
  `C:/Users/hunte/Hrns/hornfab-cleanup` (`repo-cleanup-2026-12-08`). Do not create new ones without
  the owner. Never edit the canonical checkout while the queue runs; read its `runs/`, `dataset/`
  and `system_runs/` by absolute path, read-only.
- **Only the orchestrator mutates git.** Workers never commit, push, rebase or move branches.
- **At most three concurrent writer children**, disjoint files, one writer per file cluster. A third
  writer is cancelled or deferred, never overlapped. Read-only research may run beside them.
- **Do not merge.** The main session merges after the queue ends, order: Explorer → build lane →
  cleanup. Merge order matters because later lanes' docs reference earlier ones.
- **Push rule:** every pushed commit updates `docs/CONTINUITY.md` and `docs/ISSUES.md` in the same
  commit (newest-first dated entry; ISSUES mirrors open work).
- **Never** loosen a tolerance, skip a test, add `pytest.mark.skip`, widen an assertion, or bypass a
  git hook (`--no-verify`). The pre-commit hook blocks any file over 10 MB — that is why STEP B-reps
  are not committed.
- Delete nothing outside the worktrees. `runs/`, `dataset/`, `system_runs/` and the untracked part
  of `scratch/` in the canonical checkout are off limits.

## 1. State at handoff

Branches, heads and draft PRs (all pushed, none merged). Heads are the **verified work commits**;
any later commit on these branches is handoff or docs text only — check `git log` for the tip:

| Lane | Worktree | Branch | Verified head | Draft PR |
|---|---|---|---|---|
| Explorer | `hornfab-explorer` | `explorer-live-2026-12-08` | `4909a87d` | #86 |
| Build lane | `hornfab-build-lane` | `build-lane-2026-12-08` | `35bf9b3f` | #87 |
| Cleanup | `hornfab-cleanup` | `repo-cleanup-2026-12-08` | `ea59bb29` | #88 |

Way back: tag `pre-cleanup-2026-12-08` → `54e608c8` (pushed). The owner also has a separate main-session
draft PR #89 (`task/08-home-reseed-2026-12-08`) doing an independent home reseed — see section 7.

Verification status at handoff:

- Explorer: 174 Python tests in the affected modules + 3 node harnesses pass; live serving verified
  through a running GUI (`generation=live-N`, not the snapshot); evidence in
  `docs/evidence/explorer_live_2026-12-08/` and `docs/evidence/explorer_visuals_2026-12-08/`.
- Build lane: 684 GUI tests, 123 defect tests, 12/12 export run, 21 s driver study; chapter-level
  evidence in each `docs/evidence/*_2026-12-08/` folder. CI and Docs check were green on `742f759b`;
  Docs green on `35bf9b3f`; the CI offline suite on `35bf9b3f` was still running when this handoff
  was written — **read its result before anything else** (`gh run list --branch build-lane-2026-12-08`).
- Cleanup: inventory verified twice (1,152 rows, 8,896/8,896 files covered).
- Not verified anywhere: the manual install workflow never ran on GitHub; no printed part was
  measured; no GPU work was done for any of this; the J tie margin is unmeasured.

## 2. What each lane delivered (and where to check it)

### Explorer

- `hornlab_search/explorer/live.py` — derived SQLite index (`runs/explorer/live.db`, WAL, one
  OS-locked writer, batched idempotent commits, sweep levels active/folders/full). Every design
  folder is in exactly one state with a reason (`scorable`, `band_short`, `duplicate`, `no_metrics`,
  `refused`, `failed`, `pending`, `error`). `LiveView` materialises one snapshot per revision in the
  background; `seal()` publishes through the proven builder. `HORNLAB_EXPLORER_DB` overrides the DB
  path; `HORNLAB_EXPLORER_INDEXER=0` disables the auto-spawn.
- `query.Snapshot.from_state()` — the existing query engine ranks live rows; the published loader is
  untouched and a `gen` pin still refuses a missing generation. `/api/explorer/live` plus the strip
  and accounting table in `gui/static/explorer.js`.
- R8: brief name, driver exit radius, source cap, symmetry and solve distance read from each tier's
  `config.yaml`.
- Visuals: software z-buffer card renderer, run-page isobars, response/DI/impedance/wall-section/
  score-term/balloon charts; 12 screenshots at 1440/390 in both themes; run page unchanged.
- Finished plans: the registered home brief
  `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml`,
  `examples/explorer_goals.yaml`, below-knee rules BK-1..3, mouth height 390 mm, driver-class routing,
  and the preregistration `docs/plan/HOME_500MM_WOBBLE_SEARCH_PREREGISTRATION_2026-12-08.md`.
- Measured: first fill 381 s, routine sweep 12.5 s, active 2.9 s, view 5-8 s; query 3.1 s at parity
  with the published snapshot (8.2 s under three workers + the GPU night - load, same code path).

### Build lane

- **A. Printable horns — done.** `mesh/export_solid.py` builds a solid from the generator's own point
  grid (outer loft minus inner loft, annular throat and mouth faces, optional flange, bed split);
  `export-step` gained the grid branch; formula path byte-unchanged. 12/12 export, valid/watertight,
  open throat, inner surface p95 0.006-0.028 mm, max 0.027-0.081 mm (target 0.2/0.5, not retargeted).
  124 STL committed; STEP B-reps (214 MB) regenerate — intentionally untracked in the worktree.
- **B. Driver crossover study — done.** `docs/evidence/driver_crossover_2026-12-08/`, reproducible in
  21 s. No 1.4-inch Xmax is published anywhere, so high-SPL survival is not certified; absolute horn
  SPL is not validated.
- **D. GUI freeze — done.** Single-flight child seed check (`gui/seed_check.py`), additive
  `seed_check` keys, `?retry=1`, `/api/seed-check`, banner + Retry on four pages. `/api/status`
  0.57-0.78 s while the check ran; 92/92 browser pages clean.
- **E. Install check — one step left.** `.github/workflows/install-check.yml` (workflow_dispatch,
  Windows + macOS, one environment with BoTorch and ribs). **It must be dispatched from the Actions
  UI on the branch** — `gh workflow run` and the REST API refuse a workflow that is not on the
  default branch.
- **G. Small defects — done.** Evidence identity, lq refusal model, on-axis notch guard, required vs
  achieved clearance, BOMs. Default CMA unchanged. Packages pinned before the BOM fix refuse as
  "execution code changed" (truthful; re-pin to re-validate).

### Cleanup

- **H step 2 only.** `docs/evidence/repo_cleanup_2026-12-08/{INVENTORY.csv,SUMMARY.md,build_inventory.py,verify_inventory.py}`.
  1,152 rows cover all 8,896 tracked files: current 165, history 552, remove 435 (only `scratch/` and
  root `scratch_*.json`; 7.9 MB). Four fixture files under `scratch/bo_m0/s10/fixtures/` are read by
  `tests/test_gui_views_analysis_m1.py:23` and are **move-first**, never delete-first. Steps 3-7 not
  started.

## 3. Verify before building on it (run these first)

```powershell
$venv = "C:/Users/hunte/Hrns/hornlab-search/.venv/Scripts/python.exe"
$py = { param($root) $env:PYTHONPATH=$root; & $venv @args }
```

Explorer (in `hornfab-explorer`):

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-explorer"
$venv -m pytest tests/test_explorer.py tests/test_explorer_home_goal.py tests/test_explorer_live.py `
  tests/test_explorer_live_strip.py tests/test_explorer_improve_gui.py tests/test_config.py `
  -q -n 3 --dist loadscope -p no:cacheprovider
node tests/explorer_visuals.mjs ; node tests/explorer_live_strip.mjs ; node tests/explorer_improve.mjs
$venv -m hornlab_search.explorer live --status --db <path-to-live.db>
```

Build lane (in `hornfab-build-lane`):

```powershell
$env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-build-lane"
$venv -m pytest tests/test_gui_seed_check_async.py tests/test_export_solid.py `
  tests/test_tools_analysis_space_card_identity.py tests/test_search_surrogate_lq.py `
  tests/test_json_utf8_bom.py tests/system/test_crossover_metrics.py tests/system/test_assembly_pose.py `
  -o addopts="" -q -p no:cacheprovider
$venv tools/cad/printable_horns_2026-12-08.py --ids FAV-001,FAV-008,521ba24f0c73   # subset, ~30 s
```

Cleanup (in `hornfab-cleanup`): `python docs/evidence/repo_cleanup_2026-12-08/verify_inventory.py`.

Then read the CI result of the current head before trusting anything:
`gh run list --branch build-lane-2026-12-08 --limit 4`.

## 4. Finish the remaining work (in this order)

Each item names the frozen brief that governs it; reuse its acceptance tests verbatim.

### WP3 — per-goal scoring in the live index (Explorer; highest value)

The goals file and the registered brief exist, but the page still ranks with the `home_fit_deg`
descriptor, not the brief's J. Build `explorer/scoring.py` (or extend `live.py`): store a score row
per `(response digest, profile_id)` where `profile_id` hashes the **resolved** brief (target,
weights, objective block, envelope, objective version and scorer source digests) and **not** the file
name or path. Use the production path exactly as
`docs/evidence/explorer_alignment_2026-12-08/03_rescore.py` does (`load_brief_context` +
`metrics_from_response` + `objective_v11`, report-only diagnostics stubbed the same way). Score one
profile at a time, commit in batches, and never mix identities: an interrupted re-score keeps the old
scores labelled until the new set is complete.

Acceptance (plan WP3): scores equal the production scorer within 1e-9 on 500 random rows; at least 18
of the 22 strict ledger rows stay in the ledger-only top 100; editing a brief **comment** changes no
score identity, editing a **tolerance** does; an interrupted re-score never shows mixed identities.
Until this is done, do not claim the Explorer ranks by the registered brief.

### WP4 — groups, ties and cards (Explorer)

One card per group (family, mean H/V width in 6° steps, width/depth in 75 mm steps), best member
first with "show N relatives"; "top group, too close to call" inside the measured margin; verified
beats screened on a tie; evidence badge; horn page adds score by term, required mouth size by Keele,
relatives, original brief and native J. Acceptance: no two cards in the top 20 share a group; every
horn reachable through its group; the page says when leaders are tied.

### WP5 — measure the tie margin (Explorer; GPU, only when the queue is idle)

Verify ~20 horns from the top groups **per goal**, report the J shift and its spread, fix the margin
rule **before** looking at who wins. The 1.1 J figure in the old plan is unmeasured; a 98-pair
screen/verify rerun gives p90 1.85 **degrees** of home-fit shift, which is not a J margin. Do not
carry a number over. Follow `hornlab-gpu-job` and `hornlab-night-queue`.

### WP6 — horn + woofer intake (Explorer)

Second reader for `system_runs/two_way_library/cases/`: finished mark `case.json status: solved` +
`fields.npz`; make the `case.json` write atomic first (it is written in place today); identity =
horn design hash + box + cone size + mesh digest; a separate table (40 Hz-4 kHz with an axial source
must never receive an 8 kHz horn score); convert the stored unit **acceleration** before showing any
level. Acceptance: a newly solved case appears without a command; each measure matches a hand-checked
case; a level test proves the acceleration-to-velocity conversion.

### C — Bayesian admission for v10/v11 (build lane)

`bayes_eligibility` in `explorer/launchpad.py` calls `studies/production.py::objective_admission`,
which refuses v11 tasks unless registered and size-compliant. Trace every refusal, separate real
safety checks from registration gaps, close only the gaps, and prove it on two v11 horns from
different families (cohort, study, analysis, proposal, package, dry run — no solve). Acceptance: both
end to end; a task with 99 solves, a mixed-brief cohort and an oversize brief are still refused, with
tests; v4/v7 unchanged. **Stop and report** if it needs `bo/` or `objective/`, or a new scientific
judgment. Do not claim Bayesian beats CMA before the benchmark is read.

### F — Data safety (build lane; read-only)

Inventory sizes/counts of `runs/`, `dataset/`, `system_runs/` and the HF staging folders, what exists
only here, unreadable/half-written files, what is newer than the last upload. Write the restore
runbook plus a script only if `tools/hf_sync.py` cannot do it; rehearse on ≤500 MB and match
checksums. **Delete, move, compress or upload nothing.** Acceptance: rehearsal matches checksums and
the owner gets one page: what is at risk, one command, what it needs.

### H steps 3-7 (cleanup lane)

Front door (README → collaborator handoff → one current-state page → one backlog), rewrite
`ACTIVE_STATE.md` and `NEXT_DEV_PRIORITIES.md` to what is open today (keep `AGENTS.md` rules and
owner amendments word for word), reduce `ISSUES.md`/`NOTES_FOR_SENIOR.md` to what is still open with
links to the original text, retire finished plans/handoffs to `docs/archive/2026-12/` with `git mv`
and repaired links, remove the tracked scratch **after** moving the four reader fixtures, then audit
`.agents/skills` and `.claude/skills` against commands that exist. Keep evidence, research, the
knowledge hub, preregistrations, negative results, favorites, every brief/config, `docs/plan/00`-`09`
and anything in a hash manifest. Acceptance: every removed/moved file in the inventory; no dangling
reference; the offline suite has no new failures and the collected count has not dropped;
`doctor`, the docs workflow and the GUI start from a fresh clone; every config's design hash and
generator digest unchanged; a worker with no context, given only the README, answers correctly what
the goal is, what is open, what is running, where to start and which plan is active.

### E — finish the install check

Dispatch `.github/workflows/install-check.yml` from the Actions UI on `build-lane-2026-12-08`, then
record the run URL and outcome in `docs/evidence/install_check_2026-12-08/README.md`. Any failure
gets an owner and a reason (gpu/backend are expected).

## 5. Expand and harden (after the finish list, or in parallel where disjoint)

**Explorer hardening**
- HTTP-level tests for `/api/explorer/live`, the deferred view and a crashed/index-less DB (today the
  route is covered by `LiveIndex.status()` tests and one manual GUI run, not by an app test).
- Concurrency test for `LiveView`: N threads calling `current()`/`refresh()` while a sweep commits;
  assert exactly one materialisation and no mixed revisions.
- `seal()` integration test: seal, open the sealed generation with the published reader, run the DI
  companion index, and confirm the live strip reports the sealed generation.
- Schema/logic migration test: bump `LIVE_LOGIC`/add a column on a populated DB and prove the next
  sweep re-reads and stays deterministic.
- Perf budget: keep a routine sweep < 20 s and active < 5 s on the real archive; record phase timings
  (already in the sweep report) in the evidence file.
- Expand the registered brief work: 1-inch and 2-inch siblings of the home brief with their own
  identity (the main session already made a 2-inch sibling in its own family — reconcile first,
  section 7), and a below-knee term if the owner approves a new objective version (BK-3 currently
  only reported).

**Build lane hardening**
- A: measure the exported solid against the **verify-tier** mesh where one exists, not only screen; a
  flange drawing for the 2-inch plates (owner question); a bolted-joint variant (plates currently butt
  joints); a print-orientation/support note.
- D: add the persistent config index (names at once instead of 15-35 s cold) if the owner wants it;
  a test that the banner disappears exactly when the last row is known.
- G: add a regression that reads a **pre-BOM** package and reports the mismatch, so the "execution
  code changed" behaviour is pinned.

**Cross-cutting**
- Re-run the full offline suite (`-m "not slow and not gpu and not crosscheck and not native" -n 6
  --dist loadscope -p no:cacheprovider`) once per wave and the `native` category once before the
  final handback; paste real counts.
- Run `doctor`, the docs workflow and a fresh-clone GUI start from each branch before asking for a
  merge.
- Keep every new doc/module in `docs/INDEX.md` and `docs/CODE_MAP.md` in the same commit.

## 6. Parallel plan (three writers, disjoint clusters)

| Wave | Writer 1 | Writer 2 | Writer 3 | Parent (orchestrator) |
|---|---|---|---|---|
| 1 | WP3 scoring (`explorer/scoring.py`, `live.py`, tests) | C admission (`studies/`, `launchpad.py`, `study_cohort.py`) | H 3-4 (front door, open lists) in cleanup | review, briefs, git |
| 2 | WP4 groups/ties (`query.py`, `explorer.js`) | F data safety (read-only inventory + runbook) | H 5-7 (archive, scratch move-first, skills) | verify, merge-conflict preview |
| 3 | WP6 two-way intake (`explorer/two_way.py`, `two_way_library.py` atomic write) | A expansion (verify-mesh deviation, bolted joints, 2-inch flange) | D config index / E CI follow-up | GPU margin (WP5) when idle |
| 4 | Explorer hardening tests (routes, LiveView, seal) | Build-lane hardening (package mismatch test, 2-inch flange) | Cleanup acceptance run (fresh clone) | full suite, final handback |

Rules: one writer per file cluster; workers get goal, owned paths, read budget, relevant routes/claim
IDs, authority, inputs, required evidence, acceptance and the exact validation command; they return a
bounded handback (state, files, command, exit status, open question), never logs. Long-context workers
die — keep scopes short and give each an output file. Read-only specialists (`horn-research`,
`horn-verifier`) can run beside writers.

## 7. Decisions and conflicts the owner must settle

1. **Two home-brief identities.** Ours: `examples/briefs/home_goal_2026-12-08/...steady_2026-12-08.yaml`
   (band 900, constancy 2.0/0.0625 — the owner's stated starting point). The main session's:
   `examples/briefs/home_two_way_2026-12-08/...steady{,_2in}.yaml` (band 350, constancy tolerance
   0.165). A 45/55 jump costs ~1.5 J vs 8.0 J; the night queue's `home500_*` searches use the main
   session's file. **Pick one identity, or label every table with its brief path. Never rank J across
   them.** Details in `NOTES_FOR_SENIOR.md` (2026-12-09).
2. **`objective/replay.py::Brief.brief_hash` hashes `raw["path"]`.** Relative and absolute paths give
   different brief hashes (`ce69cabf...` vs `ed9ffa56...`). Exact patch is in `NOTES_FOR_SENIOR.md`;
   it belongs to the main session because it moves stored score identities.
3. **Old study packages now refuse** ("execution code changed") because `studies/package.py` changed
   for the BOM fix. Re-pin them if they must be re-validated.
4. **Generated binaries:** 214 MB of STEP B-reps are untracked in the build-lane worktree by design
   (the hook blocks >10 MB files). Decide whether to ship them outside git.
5. **The cleanup plan's owner-only list** is unchanged: remote branches, moving the render images out
   of git, history rewriting, deleting untracked files.

## 8. Skills and grounding (load before the matching work)

| Skill | Load when |
|---|---|
| `hornlab-acoustic-grounding` | any acoustic, geometry, scoring or optimisation decision |
| `hornlab-acoustic-integrity` | reading, comparing or promoting any metric, J or design claim |
| `hornlab-archive-selection` | ranking archived runs/responses, cohort comparisons, DI plans |
| `hornlab-brief-scoring` | choosing/authoring a brief, coverage mode, envelope, re-scoring |
| `hornlab-directional-sculpt` | continuing the RX/throat lane |
| `hornlab-evidence` | assembling evidence docs for checkpoints/pushes |
| `hornlab-find` | before writing a tool or repeating research |
| `hornlab-generator-family` | adding/changing a generator or wiring a family |
| `hornlab-gpu-job` | any GPU measurement or solve mechanics |
| `hornlab-night-queue` | planning/launching/monitoring a night |
| `hornlab-render` | rendering horns for review |
| `hornlab-research-routing` | routing a scientific question to concept/claim IDs |
| `hornlab-search-economy` | bounds/sigma0/budget, seed-only runs, A/B nights |
| `hornlab-shape-check` | a new geometry variant before any GPU time |
| `hornlab-system-integration` | crossover, driver, cabinet, raw vs masked, two-way merit |
| `hornlab-test-targeting` | choosing the smallest honest validation |
| `hornlab-typology-research` | a new typology, shape law, mounting or new objective priority |

Domain specialists (`horn-acoustics`, `horn-geometry`, `horn-optimization`, `horn-systems`,
`horn-research`, `horn-verifier`) are advisory routing plus skills, not extra authority.
`horn-verifier` is the independent checkpoint reviewer after writers finish; it makes no edits.

## 9. Definition of done for this integration

- All three PRs merge cleanly in order Explorer → build lane → cleanup; no conflicts left by hand.
- Full offline suite green on merged `main` with the collected count not below the pre-merge base;
  `native` category run once and pasted; `doctor` clean apart from environment-only checks.
- Explorer: WP3 scoring parity proven; WP4 grouping live; `/api/explorer/live` HTTP-tested; the
  accounting table and strip verified at 1440/390; a fresh clone shows live horns without a manual
  build.
- Build lane: 12/12 exports reproduced from a fresh clone; install workflow run on both OS with a
  recorded outcome; package-mismatch behaviour pinned.
- Cleanup: inventory fully executed or explicitly deferred, every move in the inventory, no dangling
  links, the no-context README test passes.
- `PARALLEL_BUILD_LANE_HANDBACK.md` updated with final results and PR links; CONTINUITY/ISSUES
  current; every open item above either closed or assigned with a reason.

## 10. Start prompt for the next orchestrator

```text
You are the orchestrator for HornFab. Read C:/Users/hunte/Hrns/hornlab-search/AGENTS.md, then
docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md on the branch that carries it
(explorer-live-2026-12-08 until merged), then docs/handoffs/PARALLEL_BUILD_LANE_HANDBACK.md on
build-lane-2026-12-08. Follow the handoff's reading order and section 0 rules exactly. Work only in
the three approved worktrees; never edit the canonical checkout while the night queue runs; no GPU
work without my approval; do not merge. Load the matching hornlab-* skill before any acoustic,
geometry, scoring or optimisation decision, and ground new objective or typology work in
docs/knowledge plus hornlab-typology-research. Continue with parallel subagents, at most three
writers at a time, disjoint file clusters, per-worker acceptance and validation owner. Start by
verifying the current state (section 3), then run the waves in section 6, using the recommended
defaults in section 7 only where I have not decided, and stop on any plan stop condition.
```
