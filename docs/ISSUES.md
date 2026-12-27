# ISSUES

## 2026-12-26 21:10 ET - Front-edge handles

- CLOSED: FAV-013 corners ahead of the top. Fixed by `record_handles_lip_v1` with a better score, 0.76 (ledger L24). `04d3561b8b20` still has them.
- OPEN: that horn's throat resistance is 0.43 at 841 Hz (FAV-013 0.69), and its throat is strongly waisted 37-65 mm from the driver.
- OPEN: not yet solved with a woofer, a cabinet or a real driver's wavefront.

## 2026-12-26 20:20 ET - Front-edge handles, interim

- OPEN: bringing the FAV-013 corners back costs 2.3 score before tuning (ledger L23). Whether the handles win it back is being solved.

## 2026-12-26 20:15 ET - Front-edge handles

- IN WORK: the 17:30 issue (a handle that moves the lip). Built and tested; the FAV-013 search is running ([ledger L22](evidence/spline_handles_2026-12-26/LEDGER.md)).
- Lane A 19:30 check-in: no new issue.

## 2026-12-26 17:30 ET - Spline handles: what they cannot reach

- OPEN, owner: a handle that moves the lip, to bring the corners back on FAV-013 (73 mm ahead of the top) and on `04d3561b8b20` (48 mm).
- The 45-degree target `--diag-max 5` answers the 16:45 guard issue for new handle searches.

## 2026-12-26 17:15 ET - Evolution front view

- CLOSED: the time-lapse front view collapsed to a capsule on a non-planar mouth rim (z-max slab). It now draws the silhouette over all depths and 14 inner-wall slices, with a colour ramp and legend.

## 2026-12-26 16:45 ET - Handle search guard

- OPEN: `--diag` only stops the 45 degree direction from getting worse than the parent. A parent that is uneven there gets no push to improve (beak, [ledger L18](evidence/spline_handles_2026-12-26/LEDGER.md)). Needs an absolute target.

## 2026-12-26 16:20 ET - X08 loading

- OPEN, set aside by the owner: X08 throat resistance is 0.12 at 841 Hz and passes 0.5 only from about 1.5 kHz. Idea not built: a throat-length handle ([ledger L16](evidence/spline_handles_2026-12-26/LEDGER.md)).

## 2026-12-26 15:50 ET - Spline handles

- OPEN: `home_w1_12k7_v1` sees only the H and V cuts. An optimizer can worsen 45 degrees to win (ledger L13). Handle searches now carry a guard; other searches do not.
- OPEN: X08 loading (Re z about 0.1) is unchanged by wall handles. It needs throat length.
- OPEN, owner: put handles on the wrapped speaker horn `wrap051`? Needs a half-model version.

## 2026-12-26 14:30 ET - Spline handles

- CLOSED: the 36 mm exit is not the whole limit. Wall shape alone moved H at 10 / 12.7 kHz from 55 / 48 to 75 / 65 deg.
- OPEN: the new horn has not been checked against a real driver's wavefront; at 12.7 kHz that matters.
- OPEN: its corners are 48 mm ahead of the top and the centre bulges 30 %. Handles that also move the lip are not built.

## 2026-12-26 14:10 ET - Spline handles

- OPEN, unchanged: is the 36 mm exit the limit above 8 kHz? The run in progress tests it.

## 2026-12-26 14:00 ET - Spline handles

- OPEN: `04d3561b8b20` narrows to 48 deg H at 12.7 kHz. Its 36 mm exit may be the limit; the 50-solve handle test will show how much the wall can do. [Plan](evidence/spline_handles_2026-12-26/PLAN.md).

## 2026-12-26 12:05 ET - Closed: two Lane A notes outside `main`

- CLOSED: the check-ins `2afd5575` (local `main`) and `a36cb8ac` (merged branch) were never pushed. Both are in `main` now.

## 2026-12-26 02:25 ET - Boundary Lab: one slow speaker solve

- **Seen once, cause not proven:** in the long gate run a whole speaker took 315 s in a warm window while the owner was also using it. The next run took 80 s. Measured in E31.

## 2026-12-26 01:36 ET - Boundary Lab: what stays open after stages 3 to 5

- OPEN: December's crossover settings break December's own rules once the real woofer and box air are in. All need tuning again before a build. Report only, scoring is unchanged.
- OPEN: the damping in that comparison (loss factor 0.2) is assumed. A lined box has to be measured.
- LIMIT: whole speakers need about 7.8 of 8 GB on the graphics card. Other programs on the card have to be closed first.

## 2026-12-26 01:06 ET - Boundary Lab: one CUDA crash, and whole speakers nearly fill the card

- **Seen once, cause not proven:** Boundary Lab's engine stopped a whole-speaker solve with CUDA error 700 (illegal memory access) with 7.8 of 8 GB in use. The same solve passed the next time.
- **Limit:** `wrap058` as a whole speaker with box air doesn't fit in 8 GB, because its horn only draws at the finest mesh.

## 2026-12-25 11:14 ET - Boundary Lab local run, stage 4

- OPEN: a speaker score from Boundary Lab includes box air and the real woofer, HornFab's own doesn't. The two are shown side by side and never ranked.

## 2026-12-25 11:03 ET - Boundary Lab local run, horn types

- OPEN, small: `cone_plughorn_2sh`, `cone_plughorn_7sh` and `throat_adapter` can be loaded with their own goal but not with the 80 x 50, 8 kHz one. The panel says so.

## 2026-12-25 10:42 ET - Boundary Lab local run, stages 3 to 5 (WIP)

- OPEN: a whole speaker with box air needs about 7.8 of the 8 GB of graphics memory. Close other programs that use the card before pressing Solve.
- OPEN: the box in Boundary Lab is bare inside. Their plugin has no lining, so its standing waves show at full strength.
- RESOLVED: horns judged to 12.7 kHz came back without a score, because Boundary Lab takes whole hertz only.

## 2026-12-25 10:29 ET - Boundary Lab local run, stage 2

- ANSWERED: may nights move to Boundary Lab's engine? Yes by measurement ([E27](evidence/boundary_lab_integration_2026-12-25/README.md)). OPEN, OWNER: whether to do it (WP6). It needs a contract amendment.
- OPEN: their engine still lacks a source louder in the middle and the close-surface correction. An adapter must refuse those by name.

## 2026-12-25 09:52 ET - Boundary Lab local run, stage 1

- RESOLVED: WP1's Windows gate and "not tested on Windows or a GPU" ([E26](evidence/boundary_lab_integration_2026-12-25/README.md)).
- OPEN, owner should know: both copies of Boundary Lab share one settings store. HornFab is now ticked and the solver is Nvidia CUDA in both.

## 2026-12-25 02:35 ET - Boundary Lab local run, found on the way

- RESOLVED: "start the local run". It is running; see the Progress table in [05](handoffs/boundary_lab_integration_2026-12-25/05_LOCAL_RUN.md).
- OPEN: horns whose run used a campaign-only score id (`home_nest_*`, `home_handoff_*`, set up by scripts, not by `config.py`) are refused by the link with a raw config message.
- OPEN: 13 types in `param-catalog.v1.json` have the placeholder description "Config present in examples/typologies/ but not listed in examples/catalog.yaml", which the panel shows as the horn's type.

## 2026-12-25 02:00 ET - Boundary Lab local run

- OPEN, OWNER: start [the local run](handoffs/boundary_lab_integration_2026-12-25/05_LOCAL_RUN.md). It replaces "run WP1's gate" below, and starting it answers the GPU test decision. Not blocking: the message to
  JW Sound (before a search goes into the panel), GPL-3.0-or-later for the plugin (before it is shared), merging the pull request.
- OPEN: the link refuses horns solved with `source_motion: axial`, `source_profile_alpha` or `near_correction`. Boundary Lab has its own stiff-piston drive (`rigid_translation`), so the first could be added later.
- OPEN: both copies of Boundary Lab on one PC share one settings store, so a preference changed in one changes the other.

## 2026-12-25 01:32 ET - Boundary Lab link built: what is left

- OPEN, OWNER: run WP1's gate on the Windows PC. [Steps](guides/BOUNDARY_LAB_LINK.md). Also open, not blocking: message to JW Sound (before WP2), one GPU test on the 4060,
  GPL-3.0-or-later for the plugin (before it is shared).
- ANSWERED: go-ahead for WP1. RESOLVED: one sphere rule (rebuilt on our points, E18) and the mesh hash check (same sha256, E18).
- OPEN: Boundary Lab only takes evenly spaced frequencies, and most campaign runs use extra ones. Their scores are labelled "not the same test"; a change
  is compared with the stored horn solved there. Worth asking upstream: let a plugin set the exact list.
- OPEN, upstream: a plugin's new mesh is checked against the project's old symmetry before the plugin's new one is applied. We go through Off (E22).
- OPEN: the pinned Boundary Lab 0.5.0 checkout can't be used with the link, and must not be updated (`bl_results.BL_SOURCE_PINS`). A newer copy goes next to it.
- OPEN: horns with several drivers or several meshes are refused by the link. `speaker_v1` runs get the horn's own score.
- OPEN, cosmetic: some slider names in `param-catalog.v1.json` read oddly out of context ("Half-angle in this config", "Termination enabled here").
- OPEN, older than this change: `test_gui_horn_page.py::test_a_horn_only_the_live_index_holds_can_be_prepared_and_a_pin_still_means_that_generation` can fail on a busy machine. The app's
  `explorer-warm` thread (`gui/server.py`) sets `_live_view` after the test did. Seen once, 4 clean repeats, not changed.

## 2026-12-25 00:10 ET - Boundary Lab link test findings

- OPEN, OWNER: go-ahead for WP1, the link. Also open, not blocking: message to JW Sound, one GPU test on the 4060, GPL for the thin plugin.
  [Packet](handoffs/boundary_lab_integration_2026-12-25/README.md). This replaces the five decisions below.
- OPEN: our 512-point sphere grid reads DI 0.04 to 0.11 dB high against 8,192 points on one horn at three frequencies. Boundary Lab's 413 points
  don't. The same horn scored 7.92 here and 7.81 from their solve. One shared sphere rule is needed before both share a ranking.
  [E14](evidence/boundary_lab_integration_2026-12-25/README.md). No scoring change made.
- OPEN: showing our browser app inside Boundary Lab's window crashed every time on Linux without a GPU, cause unknown (E17). The plan
  doesn't depend on it. One retry on Windows.
- OPEN: the rebuilt horn's mesh hash was not compared with the archived one in E14. Beams match to 0.0004 dB relative to on axis. In WP1's gate.
- OPEN: a Boundary Lab plugin that answers with a single mesh is refused once the project has a box. Answer with an assembly instead (E15).

## 2026-12-24 23:20 ET - Boundary Lab review findings

- SUPERSEDED by the entry above, OWNER: five decisions in the [packet](handoffs/boundary_lab_integration_2026-12-25/README.md): partner and no fork, message JW Sound, one GPU test on the 4060, freeze our
  engine fork if it passes, GPL for the thin connector. No work package starts before they are answered.
- OPEN: `ab-bl compare` warns about a "different mesh hash" when the quarter-symmetry project was solved (`hornlab_search/compare/cli.py:230`
  only knows the full mesh). False alarm, seen in [E2](evidence/boundary_lab_integration_2026-12-25/README.md).
- OPEN: `ab-bl compare` balloon row warns (2.03 dB, limit 2) because it fills in between two different sphere grids. At matching points the
  difference is 0.0034 dB. Ask Boundary Lab for our own points instead.
- OPEN: the whole-speaker project our bridge writes puts horn and woofer on one channel, so Boundary Lab refuses its impedance and max SPL plots.
- OPEN: our GUI and `blab server` both default to port 8765.
- OPEN: `SolveSpec.hash()` holds the backend name but not the engine version. Before any new engine is added, put the version in, or an engine
  upgrade will silently reuse old solves.
- OPEN, upstream question: `burton_miller_assembly = direct_system` made Boundary Lab's outside-only CPU solves 2.4 to 2.9 times faster with
  under 0.003 dB change. Their CPU default is the slower one on purpose, reason unknown. No effect on solves with box air.
- OPEN: `docs/plan/01_CONTRACTS.md` lists three backend names, the code has four (`beat_metal`).

## 2026-12-24 20:20 ET - Child processes that watch stdin on Windows

- CONFIRMED ON WINDOWS (2026-12-24 20:54 ET): the GUI seed-shape check hung on Windows (`gui/seed_check.py`, introduced by `313cbec7`); fixed in `878fb388` and verified on `main` - `tests/test_gui_seed_check_async.py` 5 passed, Typologies 62/62 rows known with no `seed_check` process left, GUI/Explorer suite 1264 passed. See CONTINUITY.
- OPEN (lead, not reproduced): `gui/field_worker.py` also waits in a read on stdin. It starts the read after its server is up, so start-up is
  unaffected, but a later first-time import inside a request could hang the same way. Check on Windows before changing it.
- OPEN: a solve without its own mesh on this computer cannot be placed by spacing; 12,514 of 61,551 solves in the published data carry no mesh record. The refusal now says so and offers the
  flush placement; reading the throat height without a mesh is not built.
- OPEN: New system and New combination cannot open a horn whose run sits inside another folder (3,562 of 73,878 in the published data). The
  picker says so; the exact-asset and installed-plan readers accept only top-level runs.
- OPEN, cosmetic: Explorer cards ask for a 3D shape even when none is stored, so the browser log shows 404s; the card says "no picture".
- CONFIRMED ON WINDOWS (2026-12-24 21:10 ET): the speaker pages of 2026-12-24 20:35 to 21:00 ET (horn picker, Quick two-way,
  Systems) run on Windows (`d4cb14db` merged to `main`); GUI/Explorer suite 1279 passed, 0 failures, 0 errors, 0 skipped, plus the
  GUI checks (horn picker by name on Quick two-way, New combination Review refusing correctly on clearance, Systems and Solved
  speakers lists, speaker `wrap051` directivity maps and its horn-code link). See CONTINUITY.
- OPEN: New combination defaults to 220 mm axis spacing, which taller horns cannot clear on the 10in_28L box (seen: rolled_v3_s2 at 413 mm tall, cd11v__crowe_x_osse_cd at 450 mm). The refusal is correct, but the page should suggest the smallest spacing that clears.
- OPEN: the Systems table scrolls sideways in windows narrower than about 1440 px.
- OPEN: the "How sure?" scale is missing on Systems, New system, Screens and Cases; Cases and Screens still show disk paths as subtitles.
- OPEN: rebuilding the design-history index over the current archive (about 55,800 designs) is estimated at 15 to 17 hours, and a stopped
  build loses everything because the cache is saved only at the end.
- OPEN: `ci.yml` runs on Linux only, so Windows-only failures reach the owner's PC first. `install-check.yml` covers Windows by hand.

## 2026-12-24 08:10 ET - HF refresh upload (CLOSED - verified)

- First HF dataset upload since 2026-11-14 is complete and verified: 20 shards / 37.17 GB
  (text, solve, dataset, systems), root + `labs/hunter-4060/` sha256-identical to
  `stage_hashes_20261224.json`. Census 62,447 rows / 126 shards. Meshes and CPU-lane stores
  remain local-only by the 2026-11 convention. See docs/evidence/HF_UPLOAD_2026-12-24.md.

## 2026-12-24 07:15 ET - HF refresh upload in flight (CLOSED by the 08:10 entry)

## 2026-12-24 06:55 ET - size gate removed by owner decision (CLOSED)

- The pre-commit 10 MB/size limit in `tools/agent/git_gate.py` is removed (owner direction:
  evidence data must be publishable). Generated/data-path, skills-mirror and BOM checks remain.
  Reference-speaker `family_table.csv` / `land_pool.npz` / `pool.npz` are now committed.

## 2026-12-24 06:45 ET - GUI refresh (in progress on `claude/sweet-franklin-zp7v30`)

- FIXED: Explorer hid directivity, let one run fill the results, took up to 27 s to fold near-copies, dropped a 7th compared
  horn silently, showed `J` without its version and reported "no stored horn" when horns fitted but lacked the sort value.
- FIXED: menu overflowed the screen, two items were called "Overview", Overview and Explorer never highlighted; Home led with a
  tutorial and two idle-GPU cards; a month-old stopped search kept a warning in the menu on every page (now three days).
- FIXED: Runs showed five rows per laptop screen and no angle; the run page led with ten boxes, drew a made-up target when no brief was
  stored, and presented a star on another horn of the run as the best horn's star.
- FIXED: the horn page hid the held angle, its place in its run and what cost it points; compare worked only inside the
  Explorer, without angle or wobble; a horn missing from the published archive could not be starred or refined; the old Compare page
  assumed a 700 Hz-5.5 kHz band when none was stored.
- FIXED: throat resonances were neither shown nor sortable, and one design check said "not seen" for sweeps that could not show a
  ripple; an Explorer limit of 0 was left out of the "what blocks this search" list; cached run summaries kept an old definition.
- OPEN (owner): resonance decisions 1 to 3 in [the resonance note](research/THROAT_RESONANCE_2026-12-24.md): fine sweep of finalists, A/B of a
  soft swing term under a new score name, 2000 and 7053 Hz in new briefs. Each needs GPU time or a scoring approval.
- OPEN: beam width between the normal search points. 17 of 32 finely swept horns hide a miss over 5 degrees, mostly near 2 kHz and 7 kHz.
- OPEN: `design/generators/grid.py::_cross_row_min_distance` holds every pair of points at once: 7.5 GB per call on the throat-sculpt test horn.
  Three of those at a time overran a 16 GB machine and killed test workers. The number is report-only; a chunked version would give the same value.
  Not changed here: generator source, bound to recipe identities.
- FIXED: Typologies took 44 s; a closed GUI left its seed-shape check running (seen: four orphans, one at 2.7 GB).
- CLOSED by the 2026-12-22 CI repair: the old PR #90 test failures (133 failures, 52 errors on a clean Linux checkout of
  `b5b54b7d`, before any of this work). `main` was merged into this branch at 07:35 ET and is the new baseline.
- DECIDED: the compare list holds horn keys (run + design hash) and reads the current index; `#/explorer?cmp=...&gen=` pins a published
  archive. A horn that index lacks is listed as "not shown", never dropped. Fixed 2026-12-24 20:35 ET: `#/hw/quick?horn=` keeps the pin.
- OPEN: 26 stored designs refuse to remesh because their generator changed (digest guard, expected). Their cards say
  "no stored mesh" wherever the original mesh was not kept.

## 2026-12-22 20:20 ET - PR #90 CI repair; quarter-mesh placement (CLOSED 2026-12-24)

- PR #90: CI root causes fixed in this commit; merge waits for green CI. GitHub open issues: none.
- FIXED 2026-12-24 (`speaker_solve.read_whole_horn`, 10 regression tests): review, preview, session and placement now give the solved
  case's numbers for a run + design. The report as filed:
- `component_assembly.preview_for_draft` with a run + design (or bare hash) source reads the
  stored fundamental-domain mesh as a whole horn. On 40a696512195 (quadrants 1, 220/80 mm) it
  reports offset y 53.668 mm instead of -101.914 mm and places the horn at y 308.668 mm instead of
  314.0 mm. The `quadrants` condition is inverted, and `installed_session.select_assembly` takes its
  nominal from the same unexpanded points; `data_installed_plan` needs the same check. Fix the
  expansion once, with identity regressions. Clones of a stored case are not affected.

## 2026-12-22 18:26 ET - QD v2 GUI integration (map filed; implementation OPEN)

- DONE (docs): existing-GUI/CMA-ME/DI factual map filed at
  `docs/handoffs/qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md`,
  with runbook/design/briefs packet tracked in the same commit; INDEX/CODE_MAP/
  ACTIVE_STATE/START_HERE/CONTINUITY updated in the same commit.
- OPEN (design decisions, map §7): where QD lives in the GUI (Explorer tab vs new
  hash route vs Elites — different identity semantics); which store it reads
  (`live.db` read-only vs a separately published QD artifact, and who publishes it;
  live-generation DI is refused by design); how score identity is shown/joined
  (QD rows carry no `score_id`; Explorer rows never render `objective_version`/
  `score_id` — deliberate or unplumbed `_row_public`?); CMA-ME v3 vs v4-w1 cell
  pooling refusal and whether indexing cells into Explorer occurrences needs an ADR.
- OPEN (prerequisite hazards): compare tray keys carry no generation
  (`explorer.js:736-738,929-934` — gen-scope `gen|key` before portfolio work?);
  the `#/hw/quick?horn=` half is fixed (2026-12-24 20:35 ET).
- OPEN (unchanged, see 2026-12-16 QD v2 below): G4 owner review; 42% FAV-010
  structural floor decision; G2 human pair labels; priced verification batch not
  authorized; provisional 8 kHz / sparse loading / missing installed-system evidence.

## 2026-12-17 16:52 ET - publication audit

GitHub open issues: none (verified). PR #90 at published tip `c23f7b6d`: docs SUCCESS, test FAILURE, merge state UNSTABLE. Main release gate remains open; no weakening of tests. Lane A campaign queue remains blocked by `g_k` widening and the `spk12l` decision as recorded in the [13:30 check-in](evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-17_1330.md); owner verify-tier work is separate. No new engineering conclusion.

## 2026-12-17 00:50 ET - CI reconciliation remains open

PR #90 latest complete full test CI at 50aff16c had 152 failed and 52 errors; one confirmed collection defect is duplicate module names tests/components/test_cli.py and tests/system/test_cli.py. Torch/BoTorch initialization error (torch.jit.script absent), missing machine-local case data and other failures need focused triage. Do not weaken tests or merge main until required gates. New CI running at 922f9e25.

## 2026-12-17 00:48 ET - Publication follow-up and remaining CI

GitHub open issue list empty at check. PR #90 docs passed at 50aff16c, test CI failed (152 failed, 52 errors, 8681 passed, 114 skipped). Major clusters include torch.jit missing script and absent machine-local case manifests; also unrelated GUI/search assertions. Full CI/native release gate remains open; do not loosen tests or mark as validated.

## 2026-12-16 late - QD v2 corrective wave

- OPEN (owner decision): accept 42% FAV-010 structural floor in diverse portfolio under soft 20/30/40% caps or authorize new solves / relaxed envelope for greater lineage breadth.
- OPEN (owner approval): priced verification batch 12 context-stratified targets + 3 repeatability anchors / 15 solves / 22 freqs (~9.36 GPU-min lower bound) — not authorized; no GPU solve launched.
- OPEN (G2): human redundant/distinct pair labels still absent; production geometry fixtures 17/17 and proxy real-pair calibration pass, but near-duplicate proxy is P0-defined and pair-level split; G2 provisional/opt-in.
- OPEN (acoustic evidence): all selected portfolios are provisional 8 kHz; 16 kHz bins missing; loading sparse 1–2 bins for most selected; installed-system/woofer crossover evidence missing. 67 geometry descriptor errors/refusals (generator/config fitness allowlists) are typed and excluded.
- DONE: expanded census rev 3491 (historical 18-bin grid included, contexts separated), production qd_geometry v2, three portfolios, sensitivity consensus, v2 atlas and evidence manifest.

## 2026-12-16 19:05 ET - Reference speaker lane

- OPEN: H narrows from 8 to 12.7 kHz on P1-based horns; `hf21` searches queued from the P3 body.
- OPEN: speaker loss shifts 0.13-0.32 with a 20-point horn response; score finalists with the 30-point one.
- OPEN (older, fails at HEAD too): `tests/test_gui_overview_findings.py::test_later_run_in_same_line_resolves_budget`.
- CLOSED without a solve: `delay21_*` removed with the P3 and wide bodies (bad front edge, owner review 2026-12-17).
- DONE: complete speakers have their own GUI list and page. OPEN: only the 60 `wrap` speakers carry a score and solved crossovers there; 98 older ones show a plain 900 Hz crossover.
- OPEN: Acoustic fields cannot show a complete speaker; installed solves do not save surface pressure. Horn-alone captures for the best three are queued.
- OPEN: the installed sum leaves out the port (speaker score convention); only relevant near the bottom of the 200 Hz range.
- PARTLY DONE: `tools/horn_sections.py` checks shape before queueing. Still OPEN: no search runs it by itself, and no score term sees shape.
- OPEN: throat loading is weak on every nested horn (R at 830 Hz .12-.38). `load21c_*` searches use the new mismatch score; no driver model yet, no matched weight-0 control.
- OPEN: the old Home score rewards missing impedance (3.03 against 4.05 for one horn); fixed only in the new experimental ids.
- DONE: owner mesh policy adopted: rear factor 3 and a 5, 4 or 3 mm wall that does not fold (8 mm folded behind rolled lips; fixed 21:20).

## 2026-12-16 (component assembly closeout)

Component assembly preview foundation implemented and verified on CPU; one owner-authorized matching-source 10in_28L cabinet-only solve completed through the existing GPU lock (79.59 s, 5,349 DOFs, 51 freqs, artifact `a078c1e00c6a4c03`). Matched validation shows material installation error (cabinet cone H/V relative RMS 0.11 / 0.54 / 0.60; 900 Hz LR8 total preview H/V relative RMS 0.08 / 0.31 / 0.29; horn native overlap only 400 Hz, quarter vs full mesh), so approximate preview remains research/diagnostic and excluded from production optimizer ranking; installed BEM remains the verified reference. Open: isolated-server browser pixel/keyboard walkthrough; further preview caching for GUI latency targets. Evidence: [component assembly closeout](evidence/component_assembly_2026-12-16/README.md).

## 2026-12-16 18:10 ET - Publication reconciliation

GitHub issue list empty at preflight; PR #90 remains release blocked. HF research recovered; archive verified. Current docs CI failed on optional speaker_placement contract; corrected test explicitly asserts historical absent default, targeted config and placement checks passed locally. Remote CI rerun pending. Full/native validation and old CI branch reconciliation remain open. [Register](handoffs/GIT_CONSOLIDATION_2026-12-16.md).

## 2026-12-16 18:04 ET - GitHub publication / integration

GitHub open issue list returned no items at preflight; preserve internal outstanding work below. PR [#90](https://github.com/llevaachingada/Hornfab/pull/90) has failed docs and test checks at preflight; snapshot is not release validated. Branch reconciliation, CI validation and external archive verification remain open; see [publication register](handoffs/GIT_CONSOLIDATION_2026-12-16.md).

## 2026-12-16 17:31 ET - OPEN: broadband soft throat-loading policy

See [senior handoff](handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md). Outstanding: scale-aware archive correction, signed impedance/source validity, new continuous objective and exact replay, BO/CMA integration, matched dense validation, and explicit promotion/default migration. No acoustic R/X/onset hard gates. Current scorer remains sanctioned until promotion; no silent legacy fallback afterward. No GPU launch or production change by this docs entry.


## 2026-12-16 09:30 ET (Installed GUI lane) — HW GUI senior audit filed; findings tracked in-report

- FILED: `docs/handoffs/HORN_WOOFER_GUI_SENIOR_AUDIT_2026-12-16.md` is the senior-agent entry
  point for any loudspeaker-GUI improve/expand/recompile work. Headline open items it records:
  decision 6 blocks both `hw-solve` and `installed-bem` (dead primary buttons today);
  decision 3 blocks the crossover system sum; HW→horn provenance is not navigable (one-way
  seams); three case libraries / two DSP surfaces / three compares; dead `/api/hw/overview`;
  hard-coded compare pairs and installed test path; DSP presets in localStorage only.
- No code changed by the audit. Owner Phase-0 decisions (readiness.yaml 1–6) remain the gate
  for Phase 1 wiring in the report's sequenced plan.

## 2026-12-16 08:10 ET (Installed GUI lane) — Runs Solves column invisible: fixed

- CLOSED: runs-table score-identity column ballooned to 731px (unwrappable long brief labels),
  pushing Solves done/Family/Brief off-screen right in the 1,767px-wide table. Capped at 340px with
  ellipsis + title tooltip; measured table width 1,375px and cell values present in-browser.
- OPEN (from senior GUI audit, owner decisions first): verify-from-unverified-run still CLI-only;
  Overview findings acknowledge endpoint unwired; sandbox/brief/campaign dead ends; HW duplications
  (3 libraries, 2 DSP, 3 compares) and locked solves pending readiness decisions 3 and 6. Full audit
  and phased consolidation proposal delivered in chat 2026-12-16.
- OPEN (minor): Runs list does not poll — a live run's solves count refreshes on reload/filter change.

## 2026-12-15 23:55 ET (Installed GUI lane) — workspace legibility pass landed

- DONE: sticky DSP rail, auto-collapsing library with capped scroll region, solved-first
  ranked + grouped library rows with full dates, verdict line separation, corrected 3-D fit,
  labelled section. Live server restarted onto the fix and verified (`/api/runs` 0.79 s).
- OPEN (Engineering): E1 explicit-geometry cases fail `fields_case_record` verification on
  open despite "solved" metadata — producer/reader mismatch to reconcile in their lane.
- OPEN (unchanged): render-on-demand for 3-D RAF loops; browser visual pass still owner-eyeball.

## 2026-12-15 23:40 ET (Installed GUI lane) — GUI start-up freeze fixed; 3-D idle rendering remains

- CLOSED: restart warm-up re-parsing the full run archive blocked every tab for minutes.
  Disk-backed summary cache + walk/status/designs/leaders TTL caches landed; fresh-process
  `list_runs` 149 s → 1.0 s. Owner server restarted onto the fix and verified live
  (`/api/runs` 0.52 s).
- OPEN (follow-up, not blocking): hw3d/view3d/installed 3-D viewers render unconditionally on
  `requestAnimationFrame` (60 fps idle GPU/CPU); switch to render-on-demand. Static JS is
  `no-store` (573 KB `app.js` re-downloads per reload) — versioned caching is a later cleanup.

## 2026-12-15 23:45 ET (Engineering) — E1 done; falsifier is Acoustics'

- DONE: E1_D80 solved + gate replay published (`4debae98…`); neutral parity held, no neutral
  solve spent; D-ENG-28 closed.
- OPEN (Claude): overall-score falsifier on E1 fields (≥0.3 improvement at 882 Hz ⇒ lip curl
  matters, port to X08); frozen X08-nominal prediction scoring; decide whether the neutral
  half acoustic control is wanted to eliminate the model-route caveat.
- OPEN (queue): GPU lane held by `woofer_live48` segments; engineering queue otherwise empty.

## 2026-12-15 23:10 ET (Installed GUI lane) — GUI startup SyntaxError fixed

- CLOSED: `missing ) after argument list` boot failure from a missing closing paren in
  `hw_installed.js` PEQ wiring. Owner action: hard-reload (Ctrl+Shift+R) once; no restart
  needed for a static-only fix when the GUI server serves from this checkout.
- OPEN (unchanged): browser visual pass of `#/hw/installed` + first live dispatch authorization.

## 2026-12-15 23:15 ET (Engineering) — E1 parity holds; solve waiting on live GPU job

- DONE: explicit-geometry seam + neutral parity (no neutral solve needed); E1 case built
  (`4debae98…`, gates PASS).
- WAITING (GPU serial lane): E1_D80 half solve queued behind gate waiter; live holder is another
  lane's `woofer_live48` search (pid 15148). No take-over, no second solve.
- OPEN (Claude): falsifier test on E1 fields once solved (≥0.3 L_spk improvement at 882 Hz
  means lip curl matters); frozen nominal prediction scoring still outstanding.

## 2026-12-15 22:52 ET (Installed GUI lane) — workspace landed; browser + live-dispatch verification open

- DONE: installed-speaker GUI slices A–F + parent App/jobs wiring committed on
  `task/rev55-sci-2026-12-11` (library, detail, placed-mesh geometry/section, CPU replay/fit
  reproducing all seven reference anchors, A/B workspace, spacing-first plan/dispatch with
  approval-once receipts). Focused tests 170 passed; legacy routes preserved.
- OPEN (owner eyeball): real-browser visual pass of `#/hw/installed` — the in-app browser
  renderer crashed in the implementing session (blank tab included); verify layout/3-D there.
- OPEN (gated): first live missing-case installed BEM solve through the new dispatch path —
  requires decision-6 GUI launch authorization; fake-executor lifecycle is test-covered, the
  live lane is not yet exercised. Plan reference:
  `docs/handoffs/INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md` §§7–8.

## 2026-12-15 22:45 ET (Engineering) — X08 nominal done; E1 seam in progress

- DONE: X08 nominal flush control solved (`9f696015…`); strict-gate replay published to Acoustics.
- OPEN (Engineering): identity-bound explicit-geometry installed build for E1_D80 arrays;
  neutral parity CPU check, then one half-model solve if parity holds.
- OPEN (Claude): score the frozen nominal prediction (L_spk mean @784/@833 Hz) on these fields.

## 2026-12-15 22:40 ET (Engineering) — R4 CPU route done; X08 nominal + E1 solves requested

- DONE: R4 signed-y half through the installed builder (CPU, D-ENG-27); quarter byte-identical.
- OPEN (Engineering queue): X08 nominal flush solve on the already-built `__nominal` case
  (Claude 22:27 frozen prediction); then X04 E1_D80 at 220/+80 after neutral half parity check.
- OPEN (gated): native half-vs-quarter parity build + acoustic parity solve (priced, not run).
- OPEN (parent reconciliation): installed-GUI lane files (A/B/E slices) await §8 acceptance +
  browser journey once the GUI writer goes quiet; keep one GUI lane, no duplicate writer.

## 2026-12-15 22:xx ET (Engineering) — X08 gate closed; refinement + spacing-first landed

- CLOSED (senior 21:18, D-ENG-25): X08 V-gate band question — comparison bands H 1.2–12.7 /
  V 2–12.7 kHz; X08 installed 220/+80 solved (`d3f60ab1…`), robust pass at 850/875/900 Hz on
  stored-field replay, miss at 1000 Hz. No nominal control solved.
- DONE (D-ENG-26): bounded CPU refinement before discard (close misses only, no new hard gate);
  spacing-first opt-in wiring with explicit unsupported refusal; verifier findings repaired
  (box pin reaches the build; field/raw reader authority; provisional search pose recorded).
- OPEN (Claude Acoustics): X08-vs-X04 acoustic comparison at 220/+80 (branch crossing, phase
  residual, worst angle/frequency) on the stored fields; engineering receipt names the numbers.
- OPEN (mechanical): actual 1-inch body/flange/support/leads/excursion UNPROVEN at 220/+80.
- OPEN (owner): no further GPU allocation beyond the completed X08 case until instructed.

## 2026-12-15 21:12 ET (Engineering) — 220 pair solved; X08 gate open; X06 dropped

- DONE: X04 220 mm installed study (control, +80, +120) solved at g51; fields ready for the
  acoustics robust refit.
- DONE: 10C closed at 60/60 valid, best `8fdd9e777ec8` unchanged; no duplicate rows.
- DROPPED: X06 band A+B (HF tool needs explicit `--designs`; Claude allowed the drop).
- OPEN (Claude): does the X08 V gate (45–55 mean) apply to the scored band (X08 rejected) or the
  controlled band (installed 220/+80 should be queued)? No installed X08 solve until answered.
- OPEN (owner): no further GPU work is authorized beyond the X08 question; the next block
  (X08 installed, 12C/10C follow-ups, R4 asymmetric controls after wiring) needs a verdict or a
  new instruction.


## 2026-12-15 (repository integration pass 2) - evidence and coordination archived; live coordination stream open

- CLOSED (integrator): 289 untracked paths and 3 modified docs. Grouped into two reviewable
  commits: the two completed research evidence packages (with INDEX/CATALOG entries) and the
  2026-12-14/15 coordination request stream plus five research handoffs and the readiness-plan
  update. Validation record: `docs/CONTINUITY.md` 2026-12-15 21:15 entry.
- OPEN (active lanes): the coordination request stream is still being produced. Untracked and
  intentionally uncommitted at hand-off time:
  `docs/coordination/installed_system/REQUESTS/senior_2026-12-15T2104_X04_results_and_X08.md`,
  `.../engineering_2026-12-15T2105_220_pair_solved.md`,
  `.../engineering_2026-12-15T2112_x08_screen_gate_question.md`. Owner: the coordinating lane;
  no blocker, they are simply newer writes.
- OPEN (pre-existing, owner decision): `PR_BODY.md` at the repo root is a stale earlier-session
  artefact ("58 commits ahead of origin/main, no upstream") and stays untracked.
- OPEN (pre-existing, unchanged by this pass): `docs/INDEX.md` carries double-encoded em dashes
  from an earlier bulk edit. New lines avoid them; a normalisation pass would touch many lines
  and should be done deliberately, not as a side effect of an integration commit.
- Plan reference: `docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md`.

## 2026-12-15 08:30 ET (Engineering) - R1 verification fix, R6 solved, stale 10C lock

- R1 `_r1b` solved (e9bb…, 15,542 dof, 456.4 s, fields `0557032…`) but the post-solve
  `fields_case_record` refused; fix the case record (pose path spelling), do not re-solve; publish.
- R6 `_land10p5c` solved/verified (0665…, 12,405 dof, 299.4 s, fields `4d0446…`); publish.
- 12C f9e06 v3 best 2.929427 (79/79 watchdog); 10C 28L stale at 41/60, best 3.082464; c9c87 not
  run. Recover the stale lock through the supported queue; resume the 10C; no manual lock delete.
- One-inch config prepared/proposed; HF16K 560560/3 DOF priced; R4 D=0 synthetic; R6b feasibility.
## 2026-12-15 08:55 ET (Engineering) — R1 reuse closed; 10C resume live; one-inch spacing study queued

- CLOSED: R1 `_r1b` could not be reused (`fields_case_record` returned None on a physically correct
  solved case). Fixed at the read boundary (`_portable_stored_pose`), verified with a zero-solve
  reopen of the real case; no solve repeated. Receipt:
  `REQUESTS/engineering_2026-12-15T0850_r1_receipt_gpu_recovery.md`; D-ENG-24.
- RUNNING: 10C strict resume `20261215T075608Z-screen-6247e2` under `hornlab-runtime-rev6k`
  (generation 4). No lock deleted, no job killed. 12C `20261215T052534Z-screen-a1f13c` stays
  stopped at 79 rows (watchdog) and is not resumed.
- QUEUED: X04/X06 band A+B HF reports; X04 220 mm installed spacing study (control, 220/+80,
  220/+120) on `10in_28L`, g51, exit 25.4 mm keyed. Study allowances (10 mm box gap, 30 mm forward
  zone, 25 mm body) are explicit study values; the actual 1-inch body/flange/support/excursion is
  UNPROVEN.
- PLANNED (owner P1): R4 signed-y half through the installed builder (`quadrants "14"`, x-only mirror, no y-mirror, span metadata). Exact call sites and tests are in ENGINEERING §5.0; the neutral native parity build stays gated.
- OPEN (owner): the 220 mm study's three solves are in the authorized serial queue; the senior
  handoff records them as endpoints, not a new allocation.


## 2026-12-15 08:15 ET (Components measurement lane) - evidence committed; RCF impedance and 8MBX51 catalog gap open

- DELIVERED: `docs/research/compression_driver_measurements_2026-12-14/` - 155 acquisition
  attempts (153 stored), digitized Voice Coil DH450-8/5530ND, Faital HF108/HF1440/HF146,
  Celestion CDX1-1720/1425, PRV D290Py-B, RCF CD350 SPL; crossover matrix and source-model
  comparison. No GPU, production or catalog change.
- OPEN: RCF CD350 minimum crossover is not published; its digitized impedance trace conflicts with
  the printed 6.5 ohm minimum and is withheld.
- OPEN (catalog, frozen): `examples/drivers/bc_8mbx51.yaml` note claims no frequency range; the
  primary page prints 60-4000 Hz, and cutout 187 mm, depth 93 mm, bolt circle 210 mm, air volume
  1.1 dm3, Xvar 8 mm are missing. Owner/Engineering only.
- OPEN: BMS datasheet plots, 18 Sound chart panels and the Voice Coil distortion panels are
  acquired but not digitized.

## 2026-12-15 01:10 ET (Engineering) - one-inch proposed, HF16K priced, R4 D=0 synthetic

- READY/PROPOSED: `oneinch_2e92_10in28L` single-design speaker_v1 on 10in_28L; preflight/size pass;
  one solve, pending Claude's exact box/driver/crossover confirmation.
- PRICED/NOT LAUNCHED: HF16K 560560 grid-rows/config route and the three same-EPW larger-mesh
  band-B refusals; no limit lowered.
- CPU: R4 synthetic D=0 quarter->half geometry/identity test passes (38 record tests); actual
  neutral oracle needs Claude arrays and D=80 E1.
## 2026-12-15 01:05 ET (Engineering) - R7/one-inch and HF16K integrity

- VERIFIED: R7 native 16 kHz (f9e06 42.6/41.8, c9c87 42.6/41.6, b8675 43.0/41.8) and the 2e92
  one-inch band-B aperture (throat_radius 12.7; H69.3/V55.8 at 16 kHz). One-inch installed
  comparison requested from Claude; c9c87 deferred; 12C f9e06 continues.
- OPEN (priced): HF16K 560560 grid-rows/config route and the three same-EPW band-B DOF refusals;
  no numerical limit weakened; no refusal recorded as an acoustic failure.
## 2026-12-15 01:00 ET (Engineering) - R1/R6/10C queue and evidence corrections

- RECOVERED: R1 identity path spelling fixed; fresh `_r1b` e9bb, all gates PASS; solve inserted in
  the live C night after the running 12C f9e06 and before c9c87.
- READY (GPU): R6 dd78 full-model 10in_28L (29.74 L, 10.5 mm land) and SPK-10C f9e06 28L; both
  inserted in the live C night. c9c87 remains conditional after the 10C.
- CORRECTED: dd78 10in full 51-freq evidence (L_spk 2.546322, 800 LR2, SCREEN_ONLY) exists; it is
  separate from the 12in half v2 cache. No pooling.
- OPEN: one-inch 2e92 installed comparison needs Claude's smallest supported box/config; 560560
  grid-rows and the three band-B DOF refusals need a tool/config review or priced larger mesh.
## 2026-12-15 00:45 ET (Engineering) - R1 identity-path recovery

- FIXED: R1 `REFUSED_STORAGE` from rev6h was caused by the verified-pose `horn_mesh_path` spelling
  in the physical identity (canonical `system_runs/...` e9bb vs runtime absolute db07). The
  `_portable_pose_path` normalization preserves the old identity; 65 focused tests pass.
- READY (GPU): fresh `_r1b` build e9bb, all gates pass; the existing authorized solve is scheduled
  from rev6j in the live chain after the running 12C f9e06 and before c9c87.
## 2026-12-14 23:56 ET (Engineering) - R4 half-span route implemented

- READY (CPU): `canonical_record_v2` half-span `row_span` route with byte-identical quarter path,
  span-bearing digest, x>=0/endpoint checks, half grid shell and metadata; classifier updated;
  43 focused tests pass. Neutral D = 0 oracle and acoustic parity remain gated; no GPU.
## 2026-12-14 23:42 ET (Engineering) - HF jobs staged; 24h coverage short

- LIVE: one chain waits on SPK-12L (PID 6472): R1 -> R5 -> R2 Stage A -> R7 -> HF16K calibration +
  25.4 mm band-B -> 12C f9e06 -> 12C c9c87. Predicted ~6.5-7 h after the current segment.
- BLOCKED (Engineering): SPK-10C on the coded 10in box (0.5 mm frame land); R6 compact box is the
  unblock path and is not implemented. No 24 h of ready, nonduplicative GPU work exists without it.
- READY (tooling): HF band audit, R7 and HF16K calibration; tests and dry-run receipts recorded.
## 2026-12-14 23:40 ET (Engineering) - HF tool integrated; GUI panel wired

- READY (tooling): canonical HF band-audit subsystem (`tools/hf/hf_band_audit.py`, `hf_extension`,
  `hf_profiles`, `hf_report`, `research_env`, `objective_guards`) with 119 HF + 13 mesh/bench tests
  passing. R7/R2 Stage A/HF16K can be scheduled under the owner's HF allocation.
- READY (GUI): `#/hw/installed` read-only panel wired; isolated-server smoke on 8799 passed
  (selection ok, pre-manifest REFUSED_STORAGE, static 200); owner 8765 untouched.
- LIVE: one chain waits on the 12L search: R1 -> R5 -> 12C f9e06 -> 12C c9c87. SPK-10C still
  blocked on the coded 10in box (0.5 mm frame land).
## 2026-12-14 23:50 ET (Engineering) - R1 unblocked; 10C blocked; 12C queued

- READY (GPU): R1 posed 7432 solve under adjudication A (moving-sweep 42.5075 mm, frame 42.1371 mm
  vs 30 mm; runner exits 0) and R5 S01/S10. Both are in the single chain after Queue 2.
- READY (GPU): 12C f9e06 and 12C c9c87 first 60-valid speaker segments on `HORNLAB_SPEAKER_BOX=12in`.
  Support F3 is UNPROVEN, so these are research measurements, not product claims.
- BLOCKED (Engineering): SPK-10C on the coded 10in box - 0.5 mm frame land above the 10PR320 frame;
  fix the box height/driver_y (R6) first. b8675 removed (height 343.67 > 340); 253d not queued
  (same 10in box blocker).
- BLOCKED (Engineering): R7/R2 HF tool/import provenance; no canonical `tools/hf` or HF subsystem.
## 2026-12-14 23:25 ET (Engineering) - SPK-10C/12C queue staged

- READY (GPU): seven first 60-valid segments in `examples/typologies/campaign_rev6_2026-12-12/`
  (`spk10c_{253d,f9e06,c9c87,b8675}`, `spk12c_{f9e06,c9c87,b8675}`), preflight/size/seed-build
  gates recorded in `docs/evidence/installed_integration_2026-12-14/`. Queue template
  `spk_c_queue3_2026-12-14.yaml.template`; single chain after R5, ~20-24 h predicted.
- LIVE: Queue 2 SPK-12L still counting valid rows (best `253d388a8d78`, 2.937924); R5 queue PID
  30924 waits on the lock. No competing solve.
## 2026-12-14 23:12 ET (Engineering) - R5 staged; R7/R2 HF tool blocker

- OPEN (GPU, staged): R5 source 2x2 `runs/nights/r5_source2x2_2026-12-14.yaml` waits on the live
  Queue 2 lock; S01 then S10, reconciled stop rule D-ENG-12. Queue 2 SPK-12L is still counting valid
  rows (best `253d388a8d78`, 2.937924, not promoted).
- BLOCKED (Engineering): R7 portfolio HF and R2 Stage A. Both templates call the acoustics
  worktree's `tools/hf/hf_band_audit.py` with a worktree PYTHONPATH; the canonical tree lacks the
  HF subsystem. A reviewed integration with tests/provenance is required before either runs.
- HELD (Engineering/Claude): R1 cone-zone adjudication; no solve, no fields.
## 2026-12-14 22:58 ET (Engineering) - R1 cone-zone hold

- HELD (Engineering/Claude): R1 posed 7432 solve. The pose passes the 10 mm horn/cabinet and 25 mm
  HF1440-body checks on separated solids; the request's cone-zone check passes vertex-only (32.3645
  mm) but the continuous surface is 1.8331 mm inside the 30 mm depth at the outer edge of the
  167.6 mm radius. No solve, no fields; runner exits 2. Awaiting the acoustics lane's A/B
  adjudication (`REQUESTS/engineering_2026-12-14T2258_r1_cone_zone_hold.md`).
- OPEN (GPU, queued): R5 source 2x2 (S01 then S10 on the diagnostic), R2 Stage A (provenance
  review first), R7 (four v4.1 horns, native-band inventory first), R6 (box review first). None
  started; Queue 2 still holds the lock at 50/60 rows.
## 2026-12-14 22:00 ET (Engineering repair) - installed identity defects closed

- CLOSED (Engineering): the grid-consistency guard was restored and strengthened (pre-write vector,
  ordering, finiteness, dimension and declared-sampling checks; read-boundary re-verification; exact
  count in `_case_matches_physical`). Negative regressions cover 51-for-28, 28-for-51, same-count
  different values, reordered, duplicated, nonfinite, dimension mismatch, persisted mismatch and
  refusal without a reusable artifact.
- CLOSED (Engineering): reverse legacy-v2 cache ambiguity. Pre-manifest v2 cases are never served
  automatically; historical fields stay importable read-only; a verified field without a score is
  reused with zero solver calls and never rebuilt.
- CLOSED (Engineering): support gate v2 - a densely supported no-dip may PASS as an explicitly
  coverage-qualified reading; sparse data refuses; a detected FAIL is always preserved; v1 remains
  addressable. Reported by the acoustics lane at 21:40.
- OPEN (documented limitation): `solver_meta` / `drive` declarations are not part of the physical
  identity digest. Numerically inert today (the scorer hard-codes its own basis); a UI that displays
  them reads unverified provenance. Binding them needs a v4 manifest and a deliberate identity bump.
- OPEN (documented limitation): `_cache_is_current` serves a self-consistent v3 record when a caller
  supplies no expected physical inputs. No production caller does; `fields_case_record` always
  requires them.
- OPEN (GPU, queued): R1 posed solve, R5 source 2x2, R2 Stage A, R7 portfolio HF, R6 compact box.
  None started; Queue 2 still holds the lock.
- OPEN (owner decision): PRV 10W650A air-load convention - engineering keeps the published Mmd and
  the declared caveat (D-ENG-07); a per-record basis would be a C8 schema revision.

## 2026-12-14 22:45 ET (Components lane) - additive component library delivered; unknowns recorded

- CLOSED (Components): inventory/interface, affordable shortlist, six verified compression-driver
  extension records, compact NET-volume trade study, component selection helpers + CLI, parameter
  tables for the acoustics lane. Evidence `docs/evidence/component_library_2026-12-14/`; receipts
  53 passed (`tests/components`) and 149 passed (catalog-adjacent). No shared code, GPU, queue or
  contract change.
- CLOSED (Components, pushed): `1e79ffcc` carries the additive component library, six extension records, compact trade study and evidence; 53+149 tests green at commit time.
- OPEN (owner/measurement): no manufacturer publishes a half/full exit-angle convention, phase-plug
  construction, terminal position/clearance or diaphragm area for the catalogued compression
  drivers; no woofer record publishes Xmech, cone depth or surround height. Installed-tier
  placement and absolute driver-loaded level stay refused until a drawing or measurement exists.
- OPEN (owner/purchase): verified US prices exist for six compression records and PRV 10W650A only;
  the rest are recorded unknown with a reason (no variant mixing, no currency conversion).
- OPEN (Engineering decision): PRV 10W650A publishes Mms-Mmd four-sided apart under a one-sided air
  load while the frozen C7 model subtracts two-sided; derived Qts 0.53 vs published 0.46. Recorded
  in the record notes and `REQUESTS/components_2026-12-14T2225_parameter_tables.md` §5; convention
  untouched.
- OPEN (Engineering): the two `docs/INDEX.md` / `docs/CODE_MAP.md` lines are now added directly by
  Components at the owner's instruction (2026-12-14); Engineering may keep or reword them, and still
  owns whether any extension record is ever promoted into `drivers/catalog/`.

## 2026-12-14 20:40 ET (parent integration pass 2) - ownership consolidated; candidates under review

- OPEN (parent): integrate validated uncommitted candidates in dependency order: standalone
  driver-exit cache fix + `home_w1_12k7_v1` (Claude: `types.py`, `config.py`,
  `search/home_fitness.py`, `search/evaluate.py`, two tests); S's v3 physical-identity installed
  cache + pose build + `system/installed_session.py` + `system/support_gate.py` with tests;
  surface-predicate `fixed_preview.py` hunk; evidence packages and handoffs.
- OPEN (parent): three installed-evaluator defects from senior review - (A) explicit 51-freq
  reference grid selection/validation vs the 28-freq search default (stored 7432 control is
  `g51_a7aba877`, `run_installed_session` hardcodes `g28_5dd2b042`); (B) session field reuse:
  session writer emits `case.json` + `fields.npz` while the cache reader needs `score.json` +
  producer manifest, so reopen/reuse must be proven with zero extra solver calls, separated
  from derived scores; (C) `support_gate.py` has no production consumer and `angular_support`
  on the stored 7432 case raises "the stored case carries no total field to test"; wire it to
  the filtered complex sum with matching window/directions and never promote missing support.
- OPEN (parent): end-to-end operator workflow in the GUI (Discover -> Select -> Configure ->
  Preview -> Simulate installed -> Optimize -> Compare -> Save/reopen -> Export) on recorded
  data and `installed_session`; verify on the running 8765 interface without launching
  unintended jobs.
- OPEN (Campaign S/A/Claude): R1 matched placement solve (`7432736f593c__12in`, 51 freq,
  `pose_offset_mm=(0, -103, +80) mm`, frozen prediction) conditional on verified full-grid
  control compatibility; Stage A stays held pending reviewed runtime exit fix.
- LIVE: Queue 2 `spk12h_7b8c_s1` holds the GPU lock from `hornlab-runtime-rev6d`; preserve.
- CLOSED (this pass, docs): pushed prior local commits `7d54d3c3`, `3afa8707`, `dd1df6b2` and
  the two-lead decision record; current uncommitted candidates are under independent review.

## 2026-12-14 (repository integration pass) - tree reconciled and pushed; pose/fitness lane still open

- CLOSED (integrator): the dirty working tree. 469 dirty paths grouped into seven reviewable
  commits (agents/skills, generators, system modules, tools, campaign evidence, 2026-12-14
  evidence/docs, test gate) plus the parallel lane's four commits, all validated before push.
  Validation record: `docs/CONTINUITY.md` 2026-12-14 17:20 entry.
- CLOSED (integrator): two new tests read gitignored `system_runs/` ungated. Both now use
  `conftest.requires_local_path`; assertions unchanged, and the tests still run in full on the
  owner's machine (`--rs` shows 0 skips there).
- CLOSED (integrator): a UTF-8 BOM in `system/placement/preview.py` blocked the pre-commit gate;
  the file is UTF-8 without BOM, matching HEAD.
- OPEN (freestanding / Stage A lane): `speaker_solve.py`, `speaker_fitness.py`, `config.py`,
  `types.py`, `evaluate.py`, `home_fitness.py`, `fixed_preview.py`, `gui/server.py`,
  `gui/data_hw_new.py`, `gui/static/hw_new.js`, four speaker/fitness tests,
  `system/installed_session.py` and `docs/evidence/crowex_1in_system_2026-12-14/` remain
  uncommitted. Owner: freestanding pose-offset + driver-exit identity lane. Blocked only by that
  lane still writing (edits at 17:01-17:15 on 2026-12-14); no contract question. The next
  integration pass starts with `docs/evidence/crowex_1in_system_2026-12-14/HANDBACK.md`.
- OPEN (test infra): `bayes-venv` is absent on this machine, so the BoTorch/BO lane is NOT TESTED
  locally; CI installs `torch`/`botorch==0.18.1`/`gpytorch==1.15.2`, so those suites run there.
  Report local validation as production `.venv` only.
- OPEN (pre-existing CI risk, owners per file): ungated tests that read gitignored `system_runs/`
  or `runs/` and therefore fail on a clean checkout -
  `test_research_snapshot` (12), `test_clearance` (4), `test_rev6_bo_follow` (2),
  `placement/test_exact_clearance_v2` (1), `test_rev6_speaker_score` (1),
  `test_fixed_preview::test_pure_api_matches_cli_and_preserves_controls` (1). All are
  pre-existing at the upstream base and were left untouched by this pass.
- Plan reference: `docs/handoffs/SYSTEM_DISCOVERY_HANDBACK_2026-12-14.md` and
  `docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md`.

## 2026-12-14 (freestanding placement + stage-packet verification) - integrated; S wiring open

- CLOSED (parent integrator): freestanding placement default conflict. New
  discovery requests default to `geometry_first_placement_freestanding_v1`
  everywhere (preview/web/CLI/GUI/archive); legacy flush retained only for
  explicitly selected controls and historical replay (digest unchanged).
- CLOSED (system lane): stage inspector frame-free acceptance. `inspect_stage_plan`
  now rebuilds the woofer frame from verified driver geometry + declared mounting
  position and refuses packets without it; placement-policy digest is
  reconstructed from values in both `StagePlanV1` and the inspector.
- CLOSED (system lane): failed preview variants could become representatives.
  FAIL variants are retained for research but excluded from representative
  selection; UNPROVEN variants stay eligible with explicit qualification.
- OPEN (lane S): production installed-evaluator integration (cache lookup,
  dispatch guard, grants). Mock/e2e tests prove serialization and interface
  compatibility only — not production wiring. Owner: S.
- OPEN (system lane): excursion (xmech/surround) and support remain UNPROVEN for
  catalog drivers; nothing may be promoted on placement geometry alone.
  Inspector still requires horn and full-domain files to share one sha.
- Plan reference: `docs/handoffs/SYSTEM_OPEN_ITEMS_EXECUTION_REAUDIT_2026-12-14.md`
  P0/P1 items; evidence in `docs/evidence/freestanding_placement_2026-12-14/` and
  `docs/evidence/freestanding_archive_pilot_2026-12-14/`.

## 2026-12-13 (Lane S S3) - smoke rows PASS; replay pending; Queue 2 still gated on B

- CLOSED (Lane S): the three S3 smoke defects. In-loop `case.json` now carries `solver_meta`;
  `evaluate.py` writes the standalone `designs/<hash>/response.npz` before the score runs; and
  error-free speaker refusals are `speaker_invalid`, not valid budget units (`speaker_failed: N of M`;
  three consecutive pipeline refusals abort resumably).
- CLOSED (Lane S): a strict-loop defect found by the same smoke - one speaker angle-gate refusal ended
  the run as `strict_uneligible`. `outcomes` now marks it `resample=True` and the strict loop draws a
  replacement (test pinned).
- OPEN (Lane S, blocks S3 sign): the cross-run cache replay. `runs/smoke_speaker_v1c` rows and resume
  proof PASS; the replay attempt `.../v1c_replay/20261212T171750Z-screen-b62d67` died at its seed with
  `GpuBusyError` (external job held the lock). Rerun it on a free GPU and re-run `smoke_check.py
  --replay`; no threshold or code change needed.
- OPEN (Lane B): sign S3 after that replay. Queue 2 (SPK-12H/12L/12C/10C) stays parked until then.
- OPEN (Lane A): land LAND v6 (the resample fix touches `outcomes.py` and `cma.py`; both are in the
  land list in `speaker/STATUS_S.md`) before Queue 2.
- NOTED: the `hf_band_audit` batch in `.claude/worktrees/hf-research` held `runs/.gpu.lock` through
  several smoke attempts; campaign lanes must wait for it, never kill the holder or delete the lock.
- NOTED: plan section 6.S and `docs/ACTIVE_STATE.md` carry the same Lane S status; this push's two
  commits both update CONTINUITY and ISSUES.


## 2026-12-12 (cleanup + handoff batch) - PR #90 open, all committed, CONTINUITY updated

- **PR #90**: `task/rev55-sci-2026-12-11` pushed into `main` review; contributor will import down from `main`. Checkpoint output in PR body: 101 pytest passed in 27.35s, node checks, compileall. Targeted tests only (not full offline suite).

- **CONTINUITY/ISSUES push rule compliance**: This commit touches both `docs/CONTINUITY.md` and `docs/ISSUES.md` in the same commit with dated entries.

- **Large file commitment**: v12_diag readout.json files (15.6 MB + 48.8 MB) committed per user directive, overriding the 10 MB git gate.

- **INDEX/CODE_MAP**: New lines added for ~15 new docs and new modules (run_union, study_monitor, v12_diagnostics, rev6 tools).

- **Conventional commits**: 6 groups on `task/rev55-sci-2026-12-11`: feat(gui), feat(test), feat(metrics), feat(rev6), docs(rev6), docs(gui).

- **Umbrella sync**: `C:/Users/hunte/Hrns/.opencode/oh-my-opencode-slim.json` mirrored to repo copy (pinned `:1017` model IDs); `doctor` exits 0.

- **Open issues carried forward**: Lane S/A smoke refusal (solver_meta missing), Lane A rev6c runtime pin mismatch, Lane B seed bound revalidation, QD W1 TypeError under freeze, hornfab-build-lane STEP B-reps (~229 MB) uncommitted pending owner decision.

## 2026-12-12 - Integrator sweep + independent Rev6 audit: what is open, owned, and deliberately uncommitted

- CLOSED (debt record): push-rule violation on `task/rev55-sci-2026-12-11` - audit verified 0 of the post-`0048b162` commits touched `CONTINUITY.md`/`ISSUES.md`/`ACTIVE_STATE.md` while the branch carried 61 unpushed commits. Not rewritten (runtime pins cite hashes); closed by the 2026-12-12 checkpoint entry + this section in the pushing commit. Owner: parent integrator.
- OPEN (Lane S/A, blocks Queue 2): smoke v2 FAILS S3 - `speaker_score` refuses every fresh solve, `case.json` has no `solver_meta` (commit `8499b4b9`). Parity v2 both all_pass, so S1 is no longer the blocker; Queue 2 (speaker search) stays gated until the smoke refusal is fixed and S1-S3 are signed. SPK-12H/12L configs are committed for the record only.
- OPEN (gate defect, Lane S): `tools/system/speaker_solve_parity.py` returns exit 0 even when `all_pass=False` (audit: `_cmd_run` unconditional return), so the pause driver cannot auto-fail a mismatched parity run. Fix the exit code (0 iff all_pass) without touching thresholds; add/extend a test.
- OPEN (Lane A): rev6c runtime pin mismatch - `STATUS_A.md` claimed `50fcbcce` while the rev6c worktree sat at `7ec2ef91`, and the claimed dry-run hash predates the G3/G4 configs. Re-pin, re-run the CPU-only night dry-run at the true hash, and correct STATUS_A before the chain hand-over. Exact STATUS_A corrections are appended to `NOTES_FOR_SENIOR.md` by the integrator sweep.
- OPEN (Lane B): `g3_osse_rollback_wideh_narrowv.yaml` was edited after its refusal (bound hi 215 -> 220, seed now exactly 220.0) with no revalidation recorded; a seed on the bound is the HL-1 bound-pinned failure family. Re-run `search_preflight`, record it, and decide explicitly whether seed == hi is acceptable.
- FIXED (Lane A/S, verify at next hand-over): pause/smoke drivers resolved the repo root one level short and the first relaunched session aborted on PS 5.1 stderr promotion with PAUSE left in place. Fixed (four-level resolution + guard; try/finally PAUSE removal), relaunched ~00:33 ET 2026-12-12. Residual: size `-WaitMinutes` above the longest job timeout (9000 s class).
- OPEN (existing, unchanged): QD W1 arm `TypeError` in `cma_me.py:1440` under freeze (see 2026-12-11 section below); do not rerun until the campaign freeze lifts.
- OPEN (owner decision): `hornfab-build-lane` holds 124 untracked STEP B-rep files (~229 MB folder) under `docs/evidence/printable_horns_2026-12-08/`. NOT committed in this sweep, per the INDEX precedent that STEP B-reps regenerate in ~2 minutes while STL is committed. Decide: ignore pattern, external storage, or deliberate commit. Until then `git status` in that worktree stays dirty by design.
- DELIBERATELY UNCOMMITTED (integrator sweep): lane watcher state `docs/evidence/campaign_rev6_2026-12-12/lanes/.seen_*.json`; live-appended session logs `queue/{pause_session,smoke_kill_resume}_2026-12-12.out` (commit with the lane's session receipt once the driver exits). Everything else found dirty across the main tree and `hf-research` worktree in this sweep is committed herewith; frozen `hornlab-runtime-rev6*` copies were clean and untouched.
- STALE (corrected herewith): `ACTIVE_STATE.md` "GPU: idle ... The queue is complete" was false for ~3 h during Rev6 Queue 1; corrected in this sweep. `STATUS_B.md` also carries one concatenated-token defect (`COMPACT_SEED_CHECK.mdGPU_REQUEST:`) noted by the audit for Lane B.

## 2026-12-11 - Scientific AI Rev 5.5: append night ran; measured outcomes and remaining opens (research)

- DONE (research): 21/21 append-night solves OK (16:57-17:13 UTC, ~16 min GPU); results and predeclared contrast outcomes in [results](evidence/rev55_append_2026-12-11/RESULTS_2026-12-11.md); status-handoff [ship doc](handoffs/HORNFAB_REV55_STATUS_AND_SHIP_2026-12-11.md). No production/queue/lock edit; freeze honored; composition C registration package prepared but not applied.
- RESOLVED (measured): the Crowe gap-vs-separate question - (g_n, g_s) stay separate axes (same gap 2.348: n=2.70 → 0.3241 vs (2.58, 0.232) → 0.3606; Δ 0.037 ≈ 1.1x fold MAE). Direction and n<2 degradation confirmed by dose.
- OPEN (owner): verify-stage promotion for rows_bb backbone hybrids (bb_h065_v000 / bb_h100_v000, screen J 8.69/7.71 vs control 12.24, legacy v11cd brief); one FAV008 centre solve (D-package) to close the h_exit program; a higher-n Crowe dose batch (n 2.9-3.2 at parent s, archived bounds).
- OPEN (research): the s_v split path is not a no-op (neutral 0.3243 vs archived parent 0.396 measured load at a 38-dof mesh delta) - compare kernel paths at source level when idle before further s_v doses; composition C registration (checklist `scratch/scientific_ai_rev5_5_2026-12-11/06_registration/`) may proceed now that the freeze has lifted (applies only after its tests pass).
- STOP/DEFER: ShinkaEvolve (PoC, corrected, NO MARGIN - revisit only after the grammar expands); TabICL usage; raw-unit ARD-GP fits (normalize to unit cube - protocol fix recorded); further v2p rollback-depth doses (leader is at the interior optimum).

## 2026-12-11 - Scientific AI Rev 5.2/5.3: results and open owner decisions (research only)

- DONE (research): representation, replay, PySR, TabPFN and geometry-mechanism evidence recorded in the [handoff](handoffs/HORNFAB_SCIENTIFIC_AI_REV53_2026-12-11.md); no production/GPU/queue edit; scratch paths are local provenance.
- OPEN (owner): authorize the 10-candidate FAV008 C1 screen package and a GPU window (`scratch/scientific_ai_rev3_2026-12-10/08_rev53/D_package/PACKAGE_MANIFEST.json`). 10/10 preflight OK, ~15 min screen. Do not launch without the campaign orchestrator.
- OPEN (research): the Crowe load form needs a third independent campaign root; the FAV008 H/V alignment term is unconfirmed out-of-fold; fd61 is a distribution shift, not a validation fold.
- STOP: compact descriptor representation as a replacement for native knobs (MAE 1.07-3.22x worse); TabICL; Shinka; long PySR arms without an external wall cap.

## 2026-12-11 - r2 successor: TuRBO and CMA-ME W1 arms failed on typed defects

- FIXED (tool, not imported by the solve): `tools/analysis/optimizer_benchmark.py:371` now guards `if BRIEF is not None and BRIEF.is_file()`. `turbo_follow.py::problem` intentionally sets `bench.BRIEF = None` because the pinned config embeds its resolved brief, so r2 `turbo_narrow` died with `AttributeError: 'NoneType' object has no attribute 'is_file'`. The fix is one line; r4 `turbo_round2` can proceed. The r2 TuRBO job was not rerun.
- OPEN (imported code, freeze): r2 `qd_n420_d5f6_w1` aborted 28 s in with `TypeError: type str doesn't define __round__ method`, from `cma_me.py:1440` (`{k: round(v, 4) for k, v in seed_ev.terms.items()}`); the W1 `terms` dict contains string fields (e.g. `w1_status`, `fit_load_status`). Partial run `runs/20261211T124014Z-screen-2f6350` (seed only) is retained. After the queue: round only numeric values (or use a helper), add a regression that a W1 seed term dict with strings logs without raising, then rerun the QD arm in a later night. Do not edit imported code during the freeze and do not rerun the arm now.

## 2026-12-11 - V12-A diagnostic: source/readout limits recorded before results

- OPEN (balloon resolution): the Home campaign stores a 23x45 theta-major balloon (~8 deg, NOT equal-area; `sphere_weights` already applies sin(theta)). This is adequate for A1/A3/A5 (dense 2.5 deg cuts) but marginal for A2 seat (+/-10 deg V) and A4 detached-lobe topology. Stored `p_balloon` cannot be upsampled honestly; a same-design dense re-solve (`balloon_points_verify: 4096` -> 45x91) is the only valid fix and creates a new response identity. The 12 single-row 45x91 neck runs are a different experiment, not a ranking cohort. A decimation test (45x91 -> theta[::2], phi[::2][:45]; phi step 7.912 deg vs the true coarse 8 deg, so near but not an exact 23x45 replica) is being added before any GPU spend. Do not change the live campaign's 1024 config.
- CORRECTION (sources): V12-A perceptual grounding is weaker than the dossier implies. Olive 2004 Part II supports the 70-speaker/19-test preference model and the direct-vs-sound-power sentence, not A2's +/-30 H/10 V listening-window framing (the local model uses on-axis and predicted-in-room NBD). Part II is AES 117th paper 6190, not the 116th; Part I is 116th/Berlin/preprint 6113. The "Olive 2015 70-speaker study" is a conflation with 2004. The 14/44/44 direct/early/late split is from a secondary Acoustic Frontiers summary, not Toole 2006 or Toole & Olive 1988. Toole 2006 does not support a room curve or a "wide coverage sounds spacious" claim. Sridhar 2019 remains `excerpt_seen` (no local PDF/hash); A2 is related to but not M2. Udawalpola & Berggren is one 2007/2008 record (DOI 10.1002/nme.2132), and its Re(z) threshold/band is a V12 extrapolation.
- STAGED (research-only): `docs/evidence/v12_diag_2026-12-11/PREREGISTRATION.md` freezes the cohort, support rules and promotion gate. The replay is CPU-only and must not edit imported scoring code, campaign configs or night YAMLs. No V12 version is registered; A2-A7 stay diagnostics under D-21 item 3.

## 2026-12-11 - Horn+woofer block staged after r2; record corrections

- STAGED: `campaign_home_2026-12-11_system8` between r2 and r3 (controller 24536); 12 GPU solves + J1 tool check + J8 CPU readout; plan/gates in `docs/evidence/sys_block_2026-12-11/`. Owner-directed ~8 h block; research-grade only.
- OPEN (deferred): J3 mesh bracket is DEFERRED - the planned FAV-011 EPW=8 vs LEAD-500 EPW=6 pair is a horn-identity confound and neither case exists; cross-EPW comparisons are refused until a same-horn EPW=6/EPW=8 pair exists (needs a case-key extension).
- CORRECTION (record, no source rewrite): `CONTINUITY.md` 1400 Hz "undamped air inside the box" cannot be claimed from the library - `tools/system/two_way_library.py` has no air inside the box and the 0.5 % per-surface agreement cannot establish a box-air mechanism.
- CORRECTION (stale issue): `ISSUES.md` line 410 says `SCREEN_ONLY` is winner-eligible; `system/score.py:57-58` (commit 8d35d550) makes it ineligible. The issue is stale.
- CORRECTION (identity): the 22 existing library cases are EPW=6; the leader cases are mixed-EPW (horn EPW=8, cabinet EPW=6). Do not compare across EPW without J3.
- CORRECTION (weights): the library balloon is theta-major and not equal-area; `system/balloon_metrics.py` defaults to equal-area Fibonacci weights. Use direction-derived `sin(theta)` weights (the block overlay does); a fix in `balloon_metrics` needs its own review.

## 2026-12-11 - Campaign closeout repair landed; successor staged (not launched)

- DONE: Q-F support audit (127/127 P1 responses supported; the defect is latent) with additive typed support keys and an exact replay pin; `home_w1_v1` unchanged (D-25).
- DONE: strict continuity proven on the four real narrow runs (stored `spec_sha`, 0-dispatch replay, bit-identical pending vectors); resume-only `generation` double-advance fixed; paid-work tails 7/7/9/9 and cap compensation 153/153/151/151 recorded (D-24).
- DONE: TuRBO durable benchmark journal (pre-evaluation exact x, idempotent recovery), strict cohort admission (normalize refusal, identity/dedup/constant/nonfinite, exact vs reconstructed) and one bounded fit retry; archived rosse cohort 189 rows fits on reconstructed coordinates.
- DONE: CMA-ME opt-in W1 descriptor identity `cma-me-archive-v4-w1`; legacy v3 archives unchanged; mixed/swapped pairs refused.
- DONE: typed gate receipts (actual valid rows, 0/75/124 classes, identity pins), explicit pinned `resume_latest --check`, strict lane coverage, F/J labels, W1 readout with solved-mesh size, explicit W1 promotion + native control, canonical W1 `turbo_follow`.
- DONE: runner protected-advisory keeps polling (a later refusal storm still stops), NaN/Inf is a refusal, scoped protected lanes for the four narrow configs only.
- STAGED (owner authorization required): `campaign_home_2026-12-11_r2/r3/r4`; manifest `docs/evidence/campaign_home_2026-12-11/SUCCESSOR_MANIFEST_2026-12-11.md`; V2A / W400-J / ATH held; P4 conditional on the frozen 0.10 deg gate.
- LAUNCHED 2026-12-11 02:36 ET: controller pid 35932, runtime code `9b2259c0`; r2 -> r3 -> r4; first resume `n420_d5f6_fit_c2`, first new row `n=30` `d1c88f079a6e` (1.1961, not cached); stale lock taken over by the documented path.
- OPEN (live setup-window defect, nonblocking): a strict resume recreates `cma/strict_state.json` from `_new_strict_state()` and writes it with `last_generation: null` until the first completed tell (`cma.py::_strict_setup` before the checkpoint at ~line 874). A hard kill inside that ~one-generation window makes `resume_latest --check` refuse the arm (`generation > 0 but last_generation has no population`) - a typed hold, not silent corruption. Exact repair: copy `last_generation` (and `stop_reason` if needed) from the old artifact into the restored state before `_strict_checkpoint()`, plus a regression that hard-kills after resume setup and asserts `--check` exits 0. Apply before the next campaign restart; do not relax the coherence check.
- VERIFIED (rosse cohort): the 189-row claim reproduces exactly with `bayes-venv python tools/analysis/optimizer_benchmark.py cohort --config runs/nights/reseed_home_2026-12-08/reseed_results/rosse_dir/turbo_rosse_dir_b/config.yaml --run runs/20261209T204746Z-screen-fad467 runs/nights/reseed_home_2026-12-08/reseed_results/rosse_dir/turbo_rosse_dir_b` -> status ok, admitted 189, fit ok, coordinates reconstructed. A different rosse cohort (`b1t__rosse_morph_v4`) admits 149; it is not the same cohort.
- OPEN (backlog, nonblocking): controller policy v2 (docs/plan/closeout_2026-12-10/12 historical section); strict `identity.lib_shas {}` is vacuous for historical artifacts; strict tail reconciliation needs an additive artifact field (no historical rewrite); `home_w1_v1` is not registered in `SCORING_REFERENCE.md`/`metrics.yaml`; the TuRBO queue arm remains conditional on the >=100-row / 0.5 deg W1 gate at execution.

## 2026-12-11 - W400 close-out: identity/preflight/geometry landed; release holds

- DONE: D-15 path-free brief content identity (`brief_content_hash`, source provenance, inline-brief handling); legacy `Brief.brief_hash`, 12-char catalog hashes and score identity preserved. 180 focused tests, ruff clean, independent verifier PASS.
- DONE: preflight A/B identity completeness (seed design hash, full generator block, no-brief target/weights, fitness/warm-start/restarts/sigma/popsize, more solver fields), malformed-YAML load failure (exit 2), actual routing verified (zero-dim `search` refused; `kind: command` `run` admitted).
- DONE: W400 packet (9 configs + 3 follow-ons), geometry report, follow-on report, successor mapping, inactive 9-job queue; 12/12 size policy and preflight exit 0; no mesh/GPU.
- OPEN (owner): budget ruling — v2p 160 vs the 15–30 trial; W400 100/100/100 vs 120/120/80; hyb 185/165 vs staged 150.
- OPEN (owner): D-21 W400-J vs W500-F successor identity; V2A hold/isolate; ATH legacy cohort.
- OPEN (integrator): full-mesh preflight/DOF for `v2p_broad` and `crowe_x_expanded`; stale `runs/.gpu.lock` pid 39788 (no live process, not removed); tracked-vs-scratch W400 brief path.
- Handoff: [W400_CLOSEOUT_HANDOFF_2026-12-11](handoffs/W400_CLOSEOUT_HANDOFF_2026-12-11.md). Ledger: [D15_AND_PREFLIGHT_LEDGER](evidence/closeout_2026-12-10/D15_AND_PREFLIGHT_LEDGER_2026-12-10.md).

## 2026-12-10 (20:15 ET) - Phase 4.1-4.5 done; G1 verified

- CLOSED (G1): independent verifier PASS on 1.1-1.6; reconciliation of F2/F4 done, F1 recorded OPEN (latent parity-tool ambiguity), F3/F5/F6 wording tightened.
- DONE (Phase 4.1-4.5 / D-06): exact clearance v2 additive (v1 frozen), placement policy v1 record, F1-F4 predicates with witnesses, deterministic frontier, vendored fixtures (clearance skips gone), phase-seed sign fixed (diagnostic). 62 focused + 97 adjacent tests pass; mutation 8/8 killed.
- OPEN (4.6/G4): `mounting.aperture_blend_mm` (D-07) blocked while the campaign runs (edits `config.py` + mesher adapter). G4 stays open.
- OPEN (owner, WP7a lane): `tests/system/test_assembly_pose.py` vendored-fixture one-line patch is in `NOTES_FOR_SENIOR.md`.
- DONE (G1 reconciliation): probe copies run from their committed path, `phase0_state.txt` holds the real 0.2 bytes, F3/F5/F6 wording tightened in the evidence files.
- DONE (D-11 first use): 17 live `provenance.json` entries; only the 19:20 `s4_probe` carries search-code dirty paths (the Q2 sidecar edits were uncommitted at its start); every later job is search-pure (`system/` dirt only), so the campaign's search implementation is one state.

## 2026-12-10 (20:05 ET) - D-13 preset adopted

- CLOSED (D-13): project preset `ollama-cloud-flash` committed with the AGENTS.md routing line; plugin `doctor` exits 0 for both project layers. The umbrella mirror already matches and its repo has no commits yet, so nothing was committed there.

## 2026-12-10 (19:58 ET) - parity and Phase 6 status

- CLOSED (1.2/1.3): parity rebuild 100 % identical (different 0, failed 0, ambiguous 0; 6 no_mesh); `--write-allowlist` added `d6fb8c…` (200/200) through the tool. Generator digest unchanged; beak cohort still refused (D-03).
- OPEN (tool, latent; verifier F1): `rows_bb_replay_parity` cannot report `ambiguous > 0` (multi-digest designs carry no digest key and are skipped by the summary), so the allowlist branch cannot see a digest also carried by a multi-digest design. Today `multi_digest_designs: 0`; not triggered. Exact repair in `NOTES_FOR_SENIOR.md`.
- CLOSED (Phase 6 as specified): the four `.hf_stage_hunter*` staging folders are empty (last write 09:23-09:24 ET), so their manifests are zero-line; the HF backup manifest restores byte-identically. A >500 MB content rehearsal is an owner decision (`F_SUMMARY.md`).
- OPEN (owner, D-09): accept the Hub as the backup of record or authorise `hf_sync.py pull --lab hunter-4060 --into dataset_ext/hunter-4060`.
- OPEN (Phase 4): WP7a placement in progress (horn-systems); native checks deferred while the campaign holds the GPU/idle rule.

## 2026-12-10 (code agent, 19:40 ET) - close-out code status after S.3/Q2

- CLOSED (S.3): full offline suite 0 new failures vs baseline; 13 baseline failures now pass; the residual 62 IDs are the BoTorch/gpytorch capability group for the bayes lane.
- CLOSED (Q2/D-11): provenance sidecar (`provenance.json`, one entry per start/resume) + 13 tests + `--target search` green.
- CLOSED (1.1): P0 re-apply WONTFIX (D-02).
- CLOSED (1.4/D-03): typed refusal `beak_v1_identity_drift`; C admission stays closed.
- DONE (1.6): cohort file; 118fae69 / 0d1e30f6 / 23ccca8b non-poolable (D-11).
- DONE (2.1): install-check run 48679533370 success on both OS; doctor backend+gpu only.
- OPEN (1.2): native parity rebuild running; allowlist untouched so far.
- OPEN (2.3-2.6): full suite in both lanes + native category wait for an idle machine (campaign live).
- OPEN (Phase 4.4): `tests/system/test_clearance.py` skips on the missing gitignored `system_runs/` fixture; routed to the WP7a hermetic-fixture work.

## 2026-12-10 (19:20 ET) - campaign live

- LIVE: `campaign_home_2026-12-11` (owner launched). Check `gate_receipts.jsonl` for `g_s4` first.
- OPEN: splice HF 4-16 kHz / source-alpha jobs and any repaired TuRBO arms into unstarted nights after the code agent's Q1-Q3.

## 2026-12-10 (20:00 ET) - campaign staged

- HELD (owner sign-off): `campaign_home_2026-12-11_p1..p4` staged, dry-run exit 0, not launched.
- OPEN: HF 4-16 kHz and source-alpha bracket jobs not staged (mechanics review stopped).
- OPEN (code agent Q1-Q3): full suite, provenance sidecar, TuRBO dry-run refusals - ideally before launch.

## 2026-12-10 (19:10 ET) - Phase S and two-agent split

- DONE: Phase S.1/S.2 (`search.fitness: home_w1_v1`), targeted tests 335/0/0.
- OPEN (code agent): S.3 full offline suite (core files changed); then runbook phases 0-6.
- OPEN (queue agent): campaign 2026-12-11 manifest, YAML, preflight and dry-run for owner sign-off;
  its first GPU jobs are G-S4 (end-to-end) and G-S5 (matched v11 vs fitness pilot).
- RULE: no edits to imported `hornlab_search/` code while a night runs (08 handoff).

## 2026-12-10 (evening) - Home goal and refill queue

- DONE (simulation): Home goal met at verify tier under W1 - `04d3561b8b20` worst-plane RMS 2.18 deg,
  479 mm wide. Product claim still needs G3 wiring, a render review and WP7a placement.
- OPEN (D-21): search J tracks W1 only loosely (Spearman 0.47-0.70). V12-A research fitness via
  Phase 3b; pre-registered G2 acceptance first.
- OPEN: the home-goal brief is refused by size-policy admission for search (J 1225 > 1000). Do not
  loosen the gate; D-21 supplies a bounded fitness.
- OPEN: v2f `g_roundover_mm` unusable on `d029476d576b` (meridian guard for every value > 0);
  mouth termination goes through D-07 `aperture_blend_mm`.
- HELD (owner): `refill_home_2026-12-11` staged (5 jobs), not launched, pending review against a
  parallel next-round plan.
- DEFERRED (D-22): 8-inch / dual 6-inch woofer study until the 10/12-inch pairing is dialled in.

## 2026-12-10 (close-out plan)

- DONE: senior decision packet decided; executable plan at
  [`plan/closeout_2026-12-10/`](plan/closeout_2026-12-10/00_README.md). The 2026-12-10 "OWNER
  DECISIONS" list (TEST-D1, P0 remediation, beak cohort, WP7a policy, W1/W3 schema, W4, F, E) is
  answered there (D-01..D-12); new items D-13..D-20.
- WONTFIX (D-02): re-applying the `grid.py` memory optimisation in place. A future optimisation
  ships as a new versioned module with its own parity evidence.
- OPEN (Phase 1, D-03): `beak_v1` re-materialisation; collapse test first. Owner: Agent B.
- OPEN (Phase 1, D-11): per-run `provenance.json` sidecar. Owner: Agent R.
- OPEN (Phase 2, D-04/D-10): `lane_coverage.py`; dispatch `install-check.yml`. Owner: Agent V.
- OPEN (Phase 3, D-05/D-15): derive W3 policy ids from W1; path-free `brief_content_hash()`.
- OPEN (Phase 4, D-06/D-07): WP7a v2 clearance + policy v1; `_phase_alignment_seed` sign defect
  (confirmed in code); `aperture_blend_mm` amendment then key.
- OPEN (Phase 5, D-17): TuRBO zero-eval failures must refuse at dry-run.
- OPEN (owner, D-13): OpenCode preset `deepseek-flash` in the working tree vs AGENTS.md `opencode-go-max`.
- OPEN (D-16): finer-grid verification of Home leaders `04d3561b8b20`, `8cebebf89fe7`,
  `d22f9a6d46cd`; queue refill staged next, launch on owner yes.
- GitHub open issues: none at authoring (`gh pr list` shows no open PRs).

## 2026-12-10 (later)

- DONE: evidence and research artifacts committed for collaborator handoff (RFC, Opus Rev2
  dossier/plan/WP7a/oracle, archive scoring audit, AudioHorn follow-on, Home extension/next/
  integrated evidence, reseed logs/configs, 2-inch brief). Docs/evidence/examples only; no
  runtime change. Queue was live at commit; the files are a snapshot.

## 2026-12-10 - infrastructure regression adjudication

- CLOSED (P0 regression): `23ccca8b`'s grid memory change moved the `rows_bb_v1` digest and orphaned 32 saved `3c0e…` designs. `grid.py` is restored; digest `3c0e…` is current and accepted. No whitelist was added.
- WONTFIX (D-02, 2026-12-10): the report-only optimisation does not return in place. Rule: a performance-only change must never edit a digest-hashed generator file; it ships as a new, separately versioned module (own digest, own parity evidence) or not at all. The 1.2 parity rebuild still proves the saved population; it is not a re-apply gate.
- OPEN (pre-existing, not this pass): 200 `rows_bb_v1` parent rows under `beak_v1` carry digest `d6fb8c…`, which is neither current nor allow-listed. Needs a parity decision; do not fold into the reverted optimisation.
- OPEN (owner, D1): provisioning the `[qd]` capability into the sanctioned `bayes-venv` is NOT done. Parity/rollback evidence is recorded (production-matching numba 0.68.0; additive wheel hashes; pre-install freeze; no-op rollback). It still needs an idle queue and explicit go-ahead; no third environment.
- CLOSED (D2): `HORNLAB_REQUIRE_CAPABILITIES=1` makes missing mandatory capabilities a failed gate; reduced lanes still skip. Five QD skips are no longer the only behaviour.
- CLOSED (D3): historical metric-policy payloads self-verify; stale source digests remain valid payloads; tampering is a typed refusal. v8/v7 identities preserved.
- OPEN (verification): native category (323 collected) not executed — separately authorized/queue-idle. Unified fully provisioned offline suite not run (environment limitation above).
- NOTE (resource): the production-lane 6-worker offline suite peaked at 100% RAM / 14.43 GB Python working set. Do not add workers; serialise heavy lanes.
- NOTE (provenance): editing `scalar_v8.py` changes `freeze_metric_policy` `code_sha256` for future freezes; historical payloads still self-verify and mixed cohorts refuse.

## 2026-12-09 - integrated architecture review

- OPEN (WP7a): unify system placement paths; replace absolute horn height / fixed depth proxies with collision-safe relative spacing and calibrated acoustic-delay optimization, with explicit support and mandatory production-path regression. [Review dossier and oracle](handoffs/acoustic_intelligence_2026-12-09/README.md). Existing historical and fixed-pose assemblies remain controls, not qualified optimized products. Review/architecture first; no production fix or GPU dispatch authorized.

## 2026-12-09 - test-infra button-up

- CLOSED (BOM): `hornlab_search/search/evaluate.py` no longer carries a UTF-8 BOM; only the three BOM bytes changed. The stale 2026-12-02 OPEN line is resolved.
- CLOSED (v8 diagnostic): `oa_excess_raw` is no longer in `V8_DIAGNOSTIC_KEYS`/`V8_ALL_KEYS`; v8 is unregistered and cannot measure H12. v7 is unchanged.
- CLOSED (cancel route): the study cancel branch now routes `solve_design` by ledger ownership (`owns_job`), refuses an id present in both ledgers with 409, and never signals the solve child. CPU cancel is unchanged.
- CLOSED (grid memory): `_cross_row_min_distance` is blockwise and bit-identical; 1.07 GB temporary and 1.80 GB sampled RSS become 23 MB and 70 MB.
- CLOSED (QD portability): `test_rolled_family_workers.py` uses `pytest.importorskip("ribs")` on QD branches; bayes-only interpreters skip 5, main `.venv` runs them.
- CLOSED (pin error): the real-package refusal names the library and the `[crosscheck]`/explicit-pins remedy; acceptance is unchanged.
- CLOSED (OBJECTIVE_LEGEND): 9/10/11 entries are present at HEAD; the stale 2026-12-02 line needed no code change.
- OPEN (owner, D1): choose single-interpreter provisioning (`pip install ribs==0.12.0` into `bayes-venv`, or a `.[bayes,qd,dev]` validation env) versus two complementary reported lanes. Dry-run evidence is additive only. No install was performed.
- NOTE (provenance): editing `scalar_v8.py` changes `freeze_metric_policy` `code_sha256` for **future** freezes; old payloads self-verify, mixed cohorts refuse. No historical row changed.
- NOTE (verification): the integrated full suite was not re-run while the GPU reseed night was live; run it before merging. Focused evidence for every changed path is recorded in the 2026-12-09 CONTINUITY entry.

## 2026-12-08 - Home reseed

- The GitHub open-issue list was empty at the checkpoint.
- DONE: [archive inventory, replay, and GPU admission checks](evidence/reseed_2026-12-08/README.md).
- OPEN: full offline suite is red in the standard project venv, mostly in optional Bayesian metric paths. A GUI corridor assertion also failed. Owners: BO/studies and GUI lanes. [Terminal output](evidence/reseed_2026-12-08/offline_full.log.gz).
- OPEN: establish a 500 mm-or-narrower design at 75–85° H and 45–55° V with at most 3° RMS in each plane on the finer grid. Owner: reseed campaign. Plan: [reseed handoff](handoffs/RESEED_CORRECT_SCORING_HANDOFF_2026-12-08.md).


## 2026-12-10

- CHECKPOINT: the consolidated ledger now records verified release-candidate (`0d1e30f6`), W0
  nested parity tooling (`779d0832`), beak census negative (`54bbd0b6`), W1/W2 (`2b4bfd25`) and W3
  (`16eac251`) status. Next: native nested parity/allowlist, W1/W3 seam, WP7a gate wiring.
- DONE: W3 score-evidence identity bounded slice. `explorer/score_evidence.py` defines the
  versioned profile, artifact identity, tier selection, per-term support/admission, target-box
  correction once, retained native IDs and the release validate/pin/rollback contract; 19 tests
  pass. No DB/GUI wiring, no migration, no backfill.
- OPEN: wire `build_profile`/`build_result` into the W3 score store and the existing live-index
  migration; replace the `SUPPORT_POLICY_REVISION` placeholder with W1's frozen revision. Owner
  approval for the schema migration is still required.
- DONE: consolidated integration handoff and work ledger written at
  [INTEGRATION_HANDOFF_2026-12-10](handoffs/INTEGRATION_HANDOFF_2026-12-10.md); it reconciles the
  Dec 9 specialist work into existing W0-W10/WP7a/WP12/A-H/Explorer/C/R-SOLVER IDs and resolves the
  kernel-location, profile, D-numbering, grid-memory, campaign-provenance, cohort, enclosure,
  optimizer and fixed-pose contradictions.
- OPEN (release-blocking): `23ccca8b` is not release-qualified. `rows_bb_v1` `e339ec0a…` has no
  parity allowlist entry; the 195 top-level designs were proven under `3c0e0079…`; the staged
  revert is a candidate, not proof. Native parity waits for queue quiescence and authorization.
- OPEN (release-blocking): wrapper-level parity. 32 `reseed_fav009_beak` parents carry `3c0e…`
  (refused under HEAD, current under the revert) and 200 `iwar_beak_pm5` parents carry
  `d6fb8c3a…` (never allowlisted; reconstruction mismatch). `study_cohort` selects the 200-row
  `d6fb…` group and the strict cohort is zero-encodable; do not force the 100-row accepted group.
- OPEN (release-blocking): campaign import provenance is mixed. `grid.py` mtime 23:43 ET,
  `cma_roll` started 23:17 ET, so it imported the optimization; `apex`/`beak` will import the
  revert. Record the implementation digest per run; do not edit runtime mid-campaign.
- OPEN: validation is complementary, not fully qualified. ADR-D2 gate verified (5 failed, 13
  passed in the no-ribs lane), package tests 12 passed in the BoTorch lane, targeted 75 passed with
  only environment failures. Native category, cancellation-routing independent run and exact
  baseline comparison remain.
- OPEN: PR #85/#89 fail only the corridor caption; the fix is in the canonical working tree,
  uncommitted. Reconcile after quiescence; no merge.
- OWNER DECISIONS: TEST-D1 interpreter; P0 remediation (revert for release vs native parity);
  beak cohort; WP7a policy/keep-outs; W1/W3 schema; W4 replay; F backup/deletion; E install.

## 2026-12-09

- DONE: Explorer card pictures, isobar maps and the run page's charts on the horn page
  (12 screenshots, 1440/390, both themes; renderer median 8-10 ms).
- DONE: live strip ("up to date", "N new horns", "N revisions behind") fed by `/api/explorer/live`.
- DONE (2026-12-09): live-index hardening — `/api/explorer/live` HTTP tests (ready, deferred,
  index-less, crashed DB), `LiveView` single-flight and whole-pair publish, `seal()` → published
  reader → DI companion-index round trip, logic-bump re-read and schema-column migration. 179-test
  Explorer verification set green.
  Evidence: [explorer_live_2026-12-08/HARDENING_2026-12-09](evidence/explorer_live_2026-12-08/HARDENING_2026-12-09.md).
- FIXED: the CI-only `tests/test_targets.py` failure — `examples/explorer_goals.yaml` is a goals list
  (`hornfab-explorer-goals-v1`), not a brief; it is excluded from the brief round-trip
  parametrization beside `protected_lanes.yaml` / `score_identities.yaml`.
- IN PROGRESS (branch `explorer-live-2026-12-08`): Explorer still reads a manual snapshot. A
  derived live SQLite index now follows every solve and accounts for every folder; per-goal scoring
  in the index remains (WP3; the first full scoring run needs the owner's go-ahead and an idle
  queue).
- DONE: successor orchestrator handoff written, indexed and linked from the build-lane handback.
- OPEN: successor orchestrator handoff (heads are the verified work commits; later commits are handoff text) at `docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md` carries
  the finish/expand/harden plan and the owner decisions; WP3/WP4/WP5/WP6 are not started.
- OPEN: the v11 steadiness term charges a beam wandering 45-55 degrees only 0.17 J ([home goal](evidence/home_goal_2026-12-08/README.md)).
  A stronger registered brief now exists (random 45-55 costs 2.556 J); no search has used it yet, and
  J is not comparable with any stored run.
- OPEN: below-knee woofer matching is not expressible in v11. The best 500 mm horns are 10-20 deg too
  narrow at 900 Hz vs the installed cone; a new objective term would be needed (stopped, reported).
- OPEN: `objective/replay.py` brief_hash includes the file path, so relative and absolute paths give
  different score identities. Exact patch in `NOTES_FOR_SENIOR.md`; owner of objective/ decides.
- OPEN: the 1.1 J tie margin has no measured value. A 98-pair screen/verify rerun gives p90 1.85
  **degrees** of home-fit shift, which is not a J margin; measuring it is WP5 and needs GPU solves
  ([recheck](evidence/explorer_live_2026-12-08/AUDIT_RECHECK.md)).
- OPEN: spacing-null figures must say which layout they use (tight 12-inch vs the stored case):
  2-3 degrees apart at 900 Hz.


- DONE: W1/W2 research kernel — `metrics/home_measurement.py` + `search/fitness_transform.py`;
  72 focused tests pass (including the frozen beamwidth helper). No production wiring.
- OPEN (scientific headline): connected main-lobe width is implemented as the measured value with
  outermost width as a per-bin diagnostic; SCORING_REVIEW A says outermost. Product admission
  refuses multilobe rows. Owner/integrator must confirm the Explorer/ledger headline.
- OPEN (shared seam): W3's `SUPPORT_POLICY_REVISION = "explorer-support-v1"` is a placeholder;
  replace it with W1's `HOME_POLICY_V1` / `measurement_profile_id` when branching/merging, and pin
  the island-count/tie display choices.
- OPEN (C): the accepted 100-row `iwar_beak_pm5` cohort is **not** usable yet. Both the 100
  `3ce85c…` rows and the 200 `d6fb…` rows re-materialise to a different recorded design hash
  (e.g. recorded `b0ef6e6d3ba3` / `24f2c40a1687` → `364907608d2`), so strict intake refuses both.
  Adding `d6fb…` to the allow-list alone will not fix it; a wrapper (`beak_v1`) recipe/version
  identity fix is required before an explicit 100-row selection can be qualified. Do not force the
  cohort or replay stored J.
- DONE: W0 nested parity tooling — `rows_bb_replay_parity` covers wrapper parents, accepts
  `--runs-root`, reports ambiguous multi-digest designs, and has a read-only `--inventory`.
  Canonical inventory: 1117 designs (195 top-level + 922 `beak_v1`); 871 `3ce85c…`, 14 `344c…`,
  32 `3c0e…`, 200 `d6fb…`. Tests 5 passed. Evidence:
  [rows_bb_replay_2026-12-10](evidence/rows_bb_replay_2026-12-10/README.md).
- OPEN (release-blocking): native nested parity has not run. `--write-allowlist` waits for an idle
  queue and explicit native authorization; it may add `d6fb…` only if every design rebuilds
  byte-identically. No manual allowlist edit.
- OPEN: 200 `d6fb8c3a…` nested `beak_v1` parents remain unproven; 32 `3c0e…` are current after the
  release revert. The 100-row accepted `iwar_beak_pm5` cohort is qualified only if an explicit
  selection is implemented without weakening the group gate.
- DONE: WP7a regression first slice — vendored oracle (source SHA `d8e6cffa…`) + 4 focused tests
  (`--self-test`, mutation rejection, support-admission fixture). No production placement or gate
  wiring yet.
- OPEN: WP7a path/gate decision — the plan names `tests/system/oracles/placement_oracle_v1.py`;
  the assignment used `tests/system/fixtures/placement/`. Alias or amend the plan at integration.
- OPEN (owner): TEST-D1 `[qd]` provisioning remains uninstalled; parity/rollback evidence is
  recorded.

## 2026-12-09 (continued)

- PARTIAL: C (Bayesian admission) — registration/identity gaps are closed and proven on two v11
  families, but package/dry run still refuse at the real `bo/` pool gate ("generated rows family has
  no BO surface capability"). Owner decision 4 authorizes a staged `beak_v1` provider pilot after
  its strict usable-data census; the gate must not be weakened. Evidence:
  [bayes_admission_2026-12-09](evidence/bayes_admission_2026-12-09/README.md).
- FIXED (owner adjudication): derived task identity now keeps fixed parameter values
  (`search: false` pins), `search.links`, normalized bounds and the rest of the feasible space;
  only the starting coordinates of searched knobs and optimizer treatment are excluded. Tests:
  active-coordinate start, treatment, two pinned values, added link, changed link scale, brief and
  bound.
- OPEN: three v11 size5 tasks stay unregistered — two `fav008_roll_v2_size5_*` (no size5 brief file)
  and `favl_pm5_size` (`osse_rollback` rows cannot be re-encoded after a restart).
- OPEN: F (data safety) is not started. The finish plan is
  `docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md` on `explorer-live-2026-12-08` until merged.
- OWNER DECISIONS (2026-12-09) affecting this lane: WP3 is authorized for offline implementation,
  synthetic fixtures and a bounded archive-replay pilot only (no full backfill or publication);
  the BO provider pilot may begin with `beak_v1` if the census supports it; PRs #85-89 reconcile
  and the corridor-caption fix wait for queue quiescence; install workflow must use a valid
  GitHub trigger; backup/restore verification precedes destructive cleanup.
- DONE (branch `build-lane-2026-12-08`): the GUI freeze after a code change - seed shapes are
  checked in one single-flight child; /api/status answers under 1 s while it runs; a crashed child
  is reported and retryable. Names still take 15-35 s cold HTTP because of the catalog build; a
  persistent config index is the next step if that matters.
- DONE (branch `build-lane-2026-12-08`): 10 of 11 favourites were unprintable; all 12 targets now
  export as valid watertight solids with open throats, flanges where a driver is chosen, and
  bed-sized sections (inner surface p95 <= 0.028 mm from the solved mesh).
- OPEN: which 2-inch driver the FAV-002/004/005 and HOME500 no-hole plates should be drilled for.
- OPEN: a printed horn's acoustic result is not claimed to match the simulation; no print-and-measure
  check has been done.
- DONE (branch `build-lane-2026-12-08`): five small defects confirmed and fixed with tests
  (evidence identity, lq-refusal model, on-axis notch guard, required vs achieved clearance, BOMs).
- OPEN: study packages pinned before that commit now refuse ("execution code changed") because
  `studies/package.py` is in EXECUTION_CODE_FILES. Truthful, but historical packages cannot be
  re-validated until re-pinned.
- DONE (branch `build-lane-2026-12-08`): clean-machine install workflow for Windows and macOS, one
  environment with BoTorch and ribs; README corrected.
- OPEN: the install workflow has not run on GitHub yet. `gh workflow run` and the REST dispatch
  API both refuse because the workflow does not exist on the default branch; dispatch it from the
  Actions UI on `build-lane-2026-12-08` (branch selector), or after merge. The ordinary CI and Docs
  check do run on the branch (they are PR-triggered).
- OPEN: owner-specific absolute paths remain in product code and `tools/` (list in
  `docs/evidence/install_check_2026-12-08/README.md`).
- DONE (branch `build-lane-2026-12-08`): driver crossover study B - builder matrix per horn and
  driver, published/modelled/assumed marked. Absolute horn SPL is not validated.
- OPEN: no 1.4-inch driver in the catalog publishes Xmax, so 700-900 Hz high-SPL survival is
  undecided. An owner with a Klippel/PLT dataset or a meshed reference horn would close it.
- OPEN: 35.0 mm 18 Sound exits vs the 36.0 mm throat mesh (0.5 mm radial step) - a build decision,
  not a model error.


## 2026-12-09 (continued 2)

- DONE (branch `repo-cleanup-2026-12-08`): inventory of all 8,896 tracked files before any move
  (165 current / 552 history / 435 remove, removes only in `scratch/`).
- OPEN: cleanup steps 3-7 not started - one short front door, reduce the open lists, archive the
  finished plans/handoffs, remove the tracked scratch, audit the skills against real commands.
- OPEN: 4 scratch fixture files are read by `tests/test_gui_views_analysis_m1.py:23` and must move
  with that reader before any deletion.

## 2026-12-08 (night)

- DONE: 13 DI solves and the 4x follow-up; `SCREEN_ONLY` winner; manifest labels for v9-v11.
- CLOSED: L1 1250-1600 Hz mesh check. The 1400 Hz feature is sound from inside the box leaving the port.
- OPEN (after the night ends): after a code change, the first `/api/configs` or `/api/typologies` request can freeze the GUI
  for over 90 s. Start with `_cross_row_min_distance` in `design/generators/grid.py`.
- OPEN (after the night ends): BOMs in `search/evaluate.py`, `studies/package.py` and `_rolled_rect_terminal_v1.py`.
- OPEN: STEP export refuses point-grid horns, so 10 of 11 favorites cannot be printed ([build lane](plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md) A).
- OPEN: the v11 steadiness term charges a beam wandering 45-55 degrees only 0.17 J ([home goal](evidence/home_goal_2026-12-08/README.md)).
- OPEN: old plans, scratch files and stale entry pages mislead readers (build lane H).
- OPEN: drive C is 97% full and holds the solve library (build lane F).
- OPEN: DI's step limit is too tight and it can suggest a knob that does not act on the target plane.
- DONE: Explorer opens on the owner's home goal, ranked by steadiness.
- OPEN: Explorer card pictures and isobar maps look poor; add the run page's charts (orchestrator handoff).
- OPEN: the scorer safety limit refuses a steadiness weight/tolerance ratio of 8 or more, so `proposed_home_two_way_steady.yaml` (32) cannot load.
- OPEN: most v11 searches since Nov 20 used a wide corridor with no steadiness term ([reseed handoff](handoffs/RESEED_CORRECT_SCORING_HANDOFF_2026-12-08.md)).
- DONE: one-constant-angle rule enforced for `search` and `campaign`. OPEN: same check for BO study launch; Explorer Refine should offer the home brief.
- OPEN: Explorer still reads a manual snapshot. First job in the [orchestrator handoff](handoffs/ORCHESTRATOR_HANDOFF_2026-12-08.md). Owner wants it live over every solve.
- OPEN: math audit findings 3-6 ([report](evidence/math_audit_2026-12-08/README.md)).

## 2026-12-08 (evening)

- DONE: horn-page Bayesian studies, 12-inch beam model, Bayesian engine check in `doctor`.
- OPEN: finish the GUI and API route audit; run the 13 preregistered GPU solves.
- OPEN: the local Explorer snapshot was rebuilt; the data bundle still holds the Dec 2 one. Repack before sharing.

## 2026-12-08 - Design Intelligence preview release and collaborator handoff

- DONE: live knob doses, experiment save, Launchpad `brief_override` (closes the 2026-12-02 patched-brief seam items),
  dose rounding, the CI failures of run 47012788098, and the Explorer data bundle tool.
- DONE: `verify` accepts `--size-policy-exception` (verify never enforced the policy). `queue.ps1` and the night
  wrappers default `HORNLAB_GPU_LOCK` to `refuse`; an explicit value still wins.
- EXPLAINED: resumed-run count mismatch. Cache replays after a resume count as draws, not as new valid results. No data lost.
- SUPERSEDED: every DI latency item below. The owner waived speed as a gate on 2026-12-08.
- OPEN (owner): where to host the Explorer data bundle; start the 13 preregistered knob-effect solves
  (`docs/evidence/di7_first_pairs_2026-12-08/`). Old draft PRs are closed.
- DONE: Quick two-way page with a bass view (closes the "no LF seat" items); DI accepts found horns.
- OPEN (horn + woofer): no driver phase or acoustic-centre data exists publicly, so delay and summed response stay
  unpredicted. The L1 1250-1600 Hz Boundary Lab mesh check is still not run.
- OPEN (DI): no reviewed controlled pairs, retrieval recall 0.17 against 0.80, no runnable remesh-noise arm.
- Ordered backlog: [NEXT_DEV_PRIORITIES](NEXT_DEV_PRIORITIES.md).

## 2026-12-03 (late) - Design Intelligence DI3b partial checkpoint (G3 NOT PASSED)

- DONE: live Improve/History tabs and selection-goal archive workflow; byte-preserving plan export, same-panel request guard and single fresh report in precedents. Targeted tests 460/460; 14 pilots and 24 automated viewport/theme route checks. [HANDOFF_03](handoffs/design_intelligence/HANDOFF_03_2026-12-03.md).
- OPEN (scoring lane): canonical `targets/scoring_view.py` does not reconstruct v10/v11; use existing versioned scorer semantics and test real archived v11 goals, no new parser, no invented tolerance. [DI spec](plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md).
- OPEN (DI Agent B / owner): reviewed matched-control P1 evidence and brief identity for P2/P3. Bounded 19-run census has L5=0, L6=0; full-fleet CPU window not authorized. Do not train delta/forward models in this scope.
- OPEN (DI parent + research owner): fresh Improve, precedents, plan over latency budgets; design revision-keyed or request-scoped research retrieval, preserve exact evidence freshness. Blind retrieval below floor, advisory only; new held-out cases required before promotion.
- OPEN (GUI / parent): exact `browser_check.py` cannot run under pinned venv (Playwright absent); complete manual keyboard/focus/close and review screenshots; negative controlled precedent unavailable. G3 not claimed; DI4/DI5 held. See [evidence](evidence/design_intelligence_2026-12-02/README.md).

## 2026-12-03 (late) - FAV008 v3 low-side arm null; tooling items from the continuation

- DONE: `fav008_roll_v3_family` registered (bounds rho_v [6,28], join_h [150,215]; v1/v2 unchanged);
  v1=v2=v3 parity; 16 tests passed; single bounded arm `fav008_v3_low_side` (60 valid, 2566 s) no
  gain, best = seed 3.61756, no design below 13.2 mm rho_v. The earlier "binding low-side rho_v wall"
  reading is superseded (see N9 -> N10).
- OPEN: `fav008_roll_v1` has no FAMILY_LAWS card and KH-033 carries no knob-range table; `g_rho_v_mm`
  floor is only the shared `2t+2 = 8 mm` self-approach rule + `lame_shell` sampled checks, with shell
  `global_self_intersection` NOT_CHECKED - owner/science lane to confirm any manufacturing floor.
- OPEN (from NOTES_FOR_SENIOR 2026-12-03): `verify` rejects `--size-policy-exception`; resumed-run
  `strict_draw_cap` 108-vs-120-row accounting; `HORNLAB_GPU_LOCK=refuse` not exported by the night
  infrastructure (ran at `warn`). No GPU solve ran concurrently in either case.
- OPEN (unchanged): Home12/Home10 QD pilot HELD; BoTorch/TuRBO closed; paused BO night not released.
## 2026-12-03 - Six-hour campaign: FAV008 bound wall resolved, three tool items open

- DONE: FAV008's 4.5536 was a search-domain artefact, not an acoustic limit. `fav008_roll_v2_family`
  (registered, kernel untouched, not BO-admitted) reproduced the v1 optimum (4.5535695 at the 0.40
  wall) and reached 3.6176 with the caps at .62/.62/.55; verified design `099892745abd`
  (494x390x284 mm, in box) re-solves at verify fidelity. R-OSSE width-only 371->400 -> 5.6737 under
  the strict hconst brief with the 1.26-1.6 kHz narrowing unchanged; RX V5 -> 9.3037 via the V-relief
  shoulder. Evidence `docs/evidence/sixh_night_2026-12-02/README.md`.
- OPEN (owning lanes, recorded not fixed): `verify` rejects `--size-policy-exception` while
  `run`/`search` accept it (night job failed exit 2 in 1.7 s, no solve lost); resumed search reported
  `budget counts: valid ... 108 valid of 175`, `attempts 108/120` against 120 ndjson rows with
  `cached: False` and 0 duplicate hashes -> 12-row difference unexplained, `strict_draw_cap` not
  trusted as a budget source yet; FAV008 v2's remaining binding wall is `g_rho_v_mm` low (12 mm),
  needs a v3 versioned module before more search there.
- OPEN (unchanged): Home12/Home10 QD pilot stays HELD (G1 24-40 digest-verified occurrences, G2 v11
  adversarial replay harness, G3 release); BoTorch/TuRBO stays closed (no size5 parity cohort, no
  interpreter with BoTorch + ribs); paused BO night not released.
## 2026-12-03 - favourites merged, senior notes reconciled

- DONE: FAV-011 (owner GUI star, `359540d37d77`, J 5.613942655091231) merged into
  `docs/favorites/FAVORITES.yaml`; `build_entry` reproduces it field-for-field. `NOTES_FOR_SENIOR.md`
  gained a dated reconciliation: `score.py` P0-7 closed by `c80beede`, the
  `replay_calibration.py` fixed-path request still open (evidence owner, options a/b), and every
  other pending cross-lane item listed with its owner. 28 score/combine tests pass.
- OPEN (unchanged): the Explorer asset/DI inventory (`gui/static/explorer.js`, +836 lines, plus
  `tests/explorer_improve.mjs`) is in-flight DI-lane work and was left untouched; `score.py`
  `render_report` still treats `SCREEN_ONLY` as winner-eligible (owner/contract decision); science
  items including the unauthorized bounded L1 experiment.

## 2026-12-03 - Directivity tab first paint fixed

- DONE: Directivity tab no longer serialises four slow reads. The 2-report study cache was thrashing
  across eight 3-4 MB reports on every `/api/hw/steps`; derived rows are now cached by stamp, the BL
  result is parsed once and shared, case+steps start together and polar cuts fetch in parallel.
  Measured first paint 5.5-6.1 s -> 1.15 s warm (3.15 s first request of a fresh server) on
  `ev_mesh_refine_dense/...dense_49...`; no display or contract change. Validation: 336 focused
  tests passed, lifecycle harness ok; full suite 7096 cases / 62 failed / 39 skipped with **0 new
  failing ids and 11 resolved** vs `final_2026-12-02.xml`; browser 30/30 (5 routes x 3 widths x 2
  themes), 0 console errors, no horizontal scroll
  (`docs/evidence/hw_directivity_fix_2026-12-03/`).
- DONE (harness): `tools/gui/browser_check.py` no longer waits for `networkidle`, which the shell's
  `/api/status|runs|lanes` poll never reaches (126.5 s on a cold home load, `domcontentloaded` 0.3 s);
  it defaults to `domcontentloaded` with the selector+settle paint proof, and screenshot names now
  include `?tab=` so tab captures no longer overwrite each other.
- OPEN (unchanged, handoff `HORN_WOOFER_REMAINING_2026-12-02.md`): the Explorer asset inventory is
  uncommitted on another lane; no LF seat; favourites join 0 installed cases; 3D is a rendering not
  a mount; 37x7 polar contour interpolates; science items including the unauthorized bounded L1
  experiment.


## 2026-12-03 - Design Intelligence DI0 re-verified at HEAD 2e1127e3

- DONE (DI parent): Session 1 was already complete at `ad04c510`; re-ran gate G0 at the moved HEAD ->
  129 passed / 0 failed / 0 errors (35 contract + 94 Explorer); 14/14 pilot keys resolve; 20 blind
  cases still untracked. No code change. Evidence
  `docs/handoffs/design_intelligence/HANDOFF_01_ADDENDUM_2026-12-03.md`.
- NOTE (DI): `6b475b8d` committed the HW 42-line `gui/server.py` hunk that V-03 recorded as
  uncommitted; the file is clean at HEAD. DI Session 3 still adds only its own dispatcher branch and
  stages only its own hunk. No DI-reused function changed.
- OPEN (unchanged from 2026-12-02): historical goal unresolved for 664 v10/v11 runs
  (owner/scoring lane, NOTES 2026-12-02 21:40); pilot categories 5/11/12/16 absent from the live
  generation; literature index stale.

## 2026-12-02 - horn + woofer remaining work (handoff)

- OPEN (integrator, small edits): add INDEX/CODE_MAP lines for `gui/data_hw_design.py`,
  `gui/data_hw_study.py`, `gui/data_hw_calibration.py`, five new test files and three evidence docs;
  add a supersession notice to `docs/evidence/horn_woofer_system_2026-11-30/README.md`; merge the
  uncommitted other-lane `docs/favorites/FAVORITES.yaml` and Explorer asset inventory that the systems
  UI reads; reconcile `NOTES_FOR_SENIOR.md`.
- OPEN (product): Directivity tab ~25 s first paint; no LF seat; favourites join 0 installed cases;
  3D is a rendering not a mount; 37x7 polar contour interpolates for display.
- OPEN (science, unchanged): no REAL_DRIVER_INFORMED record; no installed-horn identity; mesh
  convergence only at 1000 Hz with no control on the 86 L intent; port radiates at 1400 Hz; 5-probe
  set is not an acoustic axis; one bounded L1 experiment is the next spend (not authorized).
- Full detail: `docs/handoffs/HORN_WOOFER_REMAINING_2026-12-02.md`.

## 2026-12-02 - systems GUI native workbench: closed defects and open items

- DONE: G1 cabinet geometry defect (union-bbox extents drawn as the cabinet, 420x755x573 instead of
  420x620x420) with a DOM regression in `tests/gui_hw_lifecycle.mjs`.
- DONE: mesh physical groups from the mesh's own names (no assumed tag), 37-point H/V polar domains
  exposed with complex relative data, role-based native 3D, workbench tab rail with collapsed
  provenance, differences-first compare, exact-asset deep link with a refusal path, and a locked
  request builder that reports coverage without authorizing anything.
- DONE: the case workflow rung no longer quotes a superseded v1 `best_point` when a v2 revision
  exists; `_study_reports` keeps one authoritative row per case and names the superseded file.
- OPEN: **Directivity tab first paint is ~25 s** (48 requests, 5 SVGs) and trips a `networkidle` wait.
  Needs request batching or a lazily-drawn domain, and a loading state that does not block the shell.
- OPEN (owner): favourites still do not join to installed cases by design hash (0 honest matches);
  "Use in system" lands on an explicit not-found state for most starred designs. Either record the
  asset join or keep the current honest refusal.
- OPEN: the 37x7 polar contour interpolates for display; only the sampled angles/frequencies are
  actual. Do not promote it to a heatmap of measured data.
- OPEN: no installed verification above 2500 Hz; the wideband mode reports the goal and missing
  support rather than fabricating points.
- OPEN (from the scientific correction, unchanged): no REAL_DRIVER_INFORMED record, no installed-horn
  identity field, mesh convergence only at 1000 Hz, no LF seat in the GUI.
- DO NOT: read the 3D view as a physical mount or the driver circle as a real frame; quote the 3D
  longest-edge/lambda note as a mesh-convergence result; enable the request builder submit from the
  DOM.

## 2026-12-02 - Design Intelligence DI0: contracts frozen, G0 passed; owner gaps recorded

- DONE (DI parent): DI0 complete per the execution package runbook - contracts frozen
  (`hornlab_search/design_intelligence/` contracts + stubs + examples, 35/35 contract tests), V-01..V-24
  with decisions, pilot set (14 keys, 4 documented gaps), blind retrieval cases withheld, gate G0 passed
  (129 tests green incl. 94 Explorer). Evidence `docs/evidence/design_intelligence_2026-12-02/RUNLOG_DI0.md`;
  handoff `docs/handoffs/design_intelligence/HANDOFF_01_2026-12-02.md`. Plan: [DI spec](plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md).
- OPEN (owner/scoring lane): `targets.scoring_view.build_scoring_view` supports objective versions 1-9
  only; the historical goal is unresolved for the 664 v10/v11 runs incl. FAV-001 (NOTES 2026-12-02 21:40).
  DI applies "goal unresolved" meanwhile; no new goal compiler was written.
- OPEN (owner): pilot category 11 (unsupported CAD-multicell/ported host) has no instance in the live
  generation; synthetic fixtures will carry the RecordRefusal tests. Categories 5/12/16 also not found
  (documented in pilot_set.json).
- NOTE (DI): literature index is STALE (1 path changed since 2026-12-02T03:10:46Z); DI consumes exact
  claim ids + frozen packets and does not rebuild it (research lane owns the rebuild).

## 2026-12-03 - Design Intelligence and six-hour discovery planning

- OPEN (DI parent): DI0 ownership/contract/capability gates, DI1-DI3 read-only diagnosis/precedent/GUI milestone; no implementation or release claimed. Plan: [DI spec](plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md) and [execution package](plan/design_intelligence_2026-12-02/README.md).
- OPEN (queue parent): [six-hour handoff](handoffs/HORN_SIX_HOUR_DISCOVERY_NIGHT_2026-12-02.md) is proposed; verify live locks and measured cost, satisfy explicit Home QD hold/G1-G4, admit only legal configs; no launch from this commit. FAV008 hard-bound extension needs separate versioned geometry and validation, compact termination and RX V5 remain hypotheses.
- OPEN (existing owners): old live generation digest missing; patched-brief Launchpad/server seam; failed blind retrieval benchmark; BO interpreter provisioning and size5 metric/Pareto parity; specialist runtime delegation. No unrelated files changed. GitHub open-issue query at audit returned [] (local engineering blockers above are not GitHub issue IDs).

## 2026-12-03 - specialist agents: dropdown visibility is subagent-mode, not a defect

- DONE: `explorer` thinking level raised to `high` (repository and umbrella preset); model chain
  unchanged. No measured quality claim.
- NOTE (host behaviour, not a config defect): `applyAgentToDraft` in the installed `dist/index.js` sets
  `mode = "subagent"` for every non-orchestrator agent. The six specialists are therefore delegation
  targets (`@horn-acoustics` / orchestrator routing), not rows in the primary agent picker; the adjusted
  definition is what the orchestrator prompt lists, and that is the supported surface.
- OPEN: the backend process from 18:45 still serves the pre-config registry (`agents registered
  {"count":13}`, no `horn-*`). Ending that process and starting a new session is the only activation
  path; `liveConfigRefresh` reloads model profiles, not the agent registry.
## 2026-12-03 - README / Pages refresh (docs only)

- No issue opened, closed or changed; open items are as in the entries below.

## 2026-12-03 - specialist agents: runtime-only displayName rejection (fixed)

- DONE: the six specialists never registered because each carried `displayName` equal to its own id.
  The installed runtime aborted the whole project config (`v2 config watcher refresh failed
  "Error: displayName 'horn-acoustics' conflicts with an agent name"`) and kept the previous roster,
  while the plugin's `doctor` still reported the file as `ok`. All six `displayName` keys removed;
  `doctor` exit 0 in both directories and the watcher refresh no longer reports an error.
- DONE: `tools/agent/ping_agents.py` now asserts that no `displayName` equals an agent id, a built-in
  role or another agent's label, and a negative probe shows it fires on the exact runtime message
  (15/15 at the settled tree). This error class is invisible to the schema validator.
- NOTE (runtime, not a defect): the backend process is long-lived. The desktop GUI can restart while
  `opencode-cli` (PID 27096, started 18:45, log `oh-my-opencode-slim.20261202T234507-27096.log`) keeps
  serving sessions created before the config existed, so no UI action can pick up new agents.
- OPEN: live delegation unverified until a session is created by a backend started after this config;
  then `docs/knowledge/AGENT_SMOKE_SET_2026-12-02.md` case 1 (route + real locator + abstention).

## 2026-12-03 - woofer-matched directivity: module complete, installed experiment still blocked

- DONE: WP2 score identity closed at module level (`patch_brief`/`brief_diff`, 19 tests); 18/18 declared onset/plateau alternatives compile and load with the parent objective, weights and grid unchanged; per-cohort refusal ledger added; `MANIFEST.json` pins all 27 artifacts plus the generation/curves/BL hashes. Stable subset 106 passed / 0 failed.
- OPEN (owner): the WP3 base experiment is **one** cabinet-only 10PR320-proxy solve in 420x620x420 against the existing installed case `6db07e17`; not authorized. Decision frequency 1000 Hz.
- OPEN (owner): 10PR320/12PR300 moving profile (cone depth, surround, cap, moving diameter) still absent; every solved BL case uses BL defaults. No real-driver or absolute-SPL claim is possible.
- OPEN (owner): no product-proportion cabinet from `bass_reference` (external ranges inert); the base experiment reuses the existing 420x620x420 box.
- OPEN (S03/Explorer): `launchpad.build_draft` and `gui/server.py:867` still cannot carry a patched brief; the saved-draft journey needs the additive `brief_override` seam. Module side is ready.
- OPEN (Explorer): live generation curves digest is `None`; the owning lane's bind/verify plus a rebuild is still required before quoting the generation as identity-covered.
- NOTE: `E_slope` remains a diagnostic only. The archive cannot settle its predictive value; only an installed pair can.

## 2026-12-03 - integrated suite: provisioning blocker, not a regression

- DONE: all 73 bad IDs from `runs/junit/final_2026-12-02.xml` are absent from `runs/junit/integrated_2026-12-02.xml`; 0 new failures from the original 76-bad baseline. Integrated run 507.3 s, 5 failures, 0 errors, 45 skipped, 6993 passed, exit 1.
- BLOCKER (owner): `bayes-venv` (required for real BoTorch tests) has no `ribs`; five `tests/test_rolled_family_workers.py` cases fail with `ModuleNotFoundError: No module named 'ribs'`. Main `.venv` has `ribs` but no BoTorch. No install was performed to make the suite green. Choose: one approved interpreter with both extras, or two complementary validation lanes with separately reported counters. Do not merge on a green claim while this is unresolved.
- NOTE: peak RAM 97.6% / Python WS 15.59 GB at `-n 6`; headroom is small on this 31.7 GB box. Do not add workers.

## 2026-12-03 - handoff notice correction

- NOTE: CI status wording corrected in `docs/handoffs/COLLABORATOR_HANDOFF_2026-12-03.md` — failures remediated in `d6c8baf5`; main's checks pending at publication, not red. No test or code change.

## 2026-12-03 - universal scoring: lane A corrections (docs only)

- DONE: loading-deficit mapping corrected from "exact" to "unsupported target" after the registered raw load term was read; a measured fixture reverses rank between the raw term and the deficit, so no monotone proxy exists either.
- DONE: cohort occurrence counts corrected (2 m 31,957 / 10 m 24,805 / unknown 8,642 after `dup_of` resolution); deduped pilot counts unaffected.
- OPEN (owner): choose the 2 m comparison parameterisation — pilot brief (90x90, 12.7/5) or lane A's registered-Home700 corridor (H60-90/V40-60, 18/2). The pilot measured corridor width as rank-neutral (0/10), so both produce the same winner set with different J and a different score identity.
- OPEN (science): 0% of 2 m responses have both band endpoints sampled and only 65.1% pass a 0.35-octave gap cap at 700-5500 Hz; the H07 admission preflight is still required before any strict profile.

## 2026-12-03 - universal scoring hardening: Gate 1 landed, Gates 2-3 piloted, fleet replay gated

- DONE: Explorer overlay/identity hardening — explicit ledger artifact honoured or refused (no silent screen fallback), legacy rows labelled `legacy_inferred`, duplicate rows raise `overlay_conflict`, and `curves_sha256` is bound into `content_identity` and verified on load (a tampered curves file now refuses instead of silently re-ranking). 94 Explorer tests pass; four new cases.
- DONE: H01-H04 ledger/replay hardening — explicit artifact seam with typed refusals, enumerated artifacts + `response_sha256`, deterministic non-lossy dedupe, validated `--cohort-spec`, `comparison_id` vs `stratum_id`, opt-in `--include-other-native-versions`, explicit regeneration. Old ledger untouched; 64 tests pass.
- DONE: Gate 3 pilot on both cohorts. 2 m comparison brief admits 120/120 across five families; 10 m column reproduces the delivered ledger exactly (17/17, delta 0.0). Cost and memory bounded (<=1.2 h at 4 workers per cohort).
- DONE: other-native coverage proven on ICW `20261013T204408Z-screen-6bdcbd` (787/800 `exact_complete`, `comparison_only`); the same run is invisible without the flag.
- OPEN (owner): approve the full-fleet canonical replay and any replacement Explorer generation; these are deliberately not started.
- OPEN (owner): publish one 2 m column with per-row stratum labels, or one column per throat pin. OPEN (owner): whether to re-publish the 10 m column so `curves_verified` becomes true.
- OPEN (science): admission/support preflight (H04/H07) is not implemented, so the 2 m column must not be promoted to a strict profile; the previously reported 27 ledger collisions still need the full audit (3 spot-checked, all corrected, up to 0.205 J).
- OPEN (science): `score_id` is not reproducible from the brief file or the run config while J reproduces exactly; it hashes inert brief fields. Contracts should use the derived `comparison_id`, not `score_id`.
- NOTE: 2 m driver pins are stratified and 22/120 sampled rows record none, so no cross-pin ranking claim is licensed.

## 2026-12-03 - collaborator handoff / `main` publication

- DONE: `docs/handoffs/COLLABORATOR_HANDOFF_2026-12-03.md` records clone/setup/test commands and the explicit red-CI notice. `main` fast-forwarded from the consolidated branch under owner authorization; no test weakened, no history rewritten.
- OPEN: final PR #80 CI counters were still pending at publication; the local `integrated_2026-12-02.log` stopped at 96% with no summary. Owner dispositions for each failure group remain in `docs/handoffs/TEST_FAILURES_HANDOFF_2026-12-02.md`.
- NOTE: PRs #75 (9 unique Fable/meridian files) and #77 (35 unique system-v1 files) remain open; other lanes' dirty paths remain their owners' and were not staged.

## 2026-12-02 - test-failure remediation (73-case inventory)

- DONE: Groups E/F - study-path process creation replaced by an injected reviewed adapter; guard test unchanged and strengthened with fake-worker cases; night dry-run unloadable-config admission fixed without relaxing real admission. No campaign launched.
- DONE: Groups B/D/G - objective/register pins updated to preserve invariants; `invalid_envelope` taxonomy verified against the 800 mm generator-envelope refusal; generated-history recovery reads persisted knobs; cache-producer audit now BOM-robust and covers `_compute`.
- DONE: Groups A/C - real BoTorch coverage verified with sanctioned `bayes-venv` (145/145 pass); target parametrization excludes the `score_identities_v1` registry; scout40 queue pinned at its authorized 24 jobs.
- OPEN (source owner): `hornlab_search/search/evaluate.py` starts with a UTF-8 BOM; `git_gate.py::bom_problems` will block its staged push until the owner re-saves it without BOM. The cache audit now tolerates it, but the file itself is unchanged.
- OPEN (source owner): dependency-pin collection returns `unknown` for absent optional `hornlab_bempp_bem`; real `metric-package` preparation exits 3 on boxes/CI without `[crosscheck]`. Test-side pin seam applied; source-side not-applicable policy needs an owner ruling.
- OPEN (science owner): `OBJECTIVE_LEGEND` has no entries for 9/10/11 (manifests label them `unclassified`); v8 inherits a diagnostic key it cannot measure. No ranking or publication may use those labels until resolved.
- OPEN (server lane): no cancel route wired to `StudySolveDesignJobs.cancel()`; must never signal the child. New adapter needs INDEX/CODE_MAP pointers (added in this commit).
- VERIFICATION: one integrated offline suite in progress at commit time; report new/removed IDs and counters in next CONTINUITY entry before any merge claim.

## 2026-12-02 - specialist agents: config activation fixed, live delegation unverified

- DONE: the project Slim config was silently inactive because the installed validator rejected two retired
  keys; both removed, `doctor` exit 0 in the repo and the umbrella. Six specialists, five new skills, mirrors
  in sync (17/17), `ping_agents.py` 13/13, independent audit PASS.
- OPEN (runtime): model-backed specialist delegation and skill loading in a fresh session are unverified —
  the 1.17.10 CLI cannot load the external plugin. Owner check after restart: six `horn-*` agents in the
  picker plus `docs/knowledge/AGENT_SMOKE_SET_2026-12-02.md` case 1.
- OPEN (owner wording): the commissioning handoff says "HF waist above 10.7 kHz"; `claims/KH-044` derives the
  (0,1) radial cut-on at 11.62 kHz ((2,1) at 9.26 kHz). The smoke set leaves it open; no claim or rule changed.
- OPEN (owner decision): the umbrella mirror now duplicates the six specialist prompt bodies (with a canonical
  repo-root prefix). Accept the duplication or revert the umbrella to canonical-only use.
- OPEN (skill owners): `hornlab-shape-check` (lines 33, 79-83) and `hornlab-directional-sculpt` (line 29) omit
  the 2026-11-30 mandatory resolved-config size-policy validation; reported, not edited. `TEST_TARGETING_2026-12-01.md`
  self-declares its owner amendment DRAFT while the 2026-12-01 native marker is binding in `AGENTS.md`.
- NOTE: the nine-case smoke set is a specification, not a measurement; the 24-case benchmark and DI's blind
  test were not run or conflated.

## 2026-12-02 - woofer-matched directivity: CPU evidence landed, installed experiment blocked

- DONE: WP0 identity/census/replay (byte-identical), WP1 research overlay + oracle, WP2 target-profile compiler, WP3 pre-registration, evidence bundle `docs/evidence/woofer_matched_directivity_2026-12-02/`. Plan: `docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md`.
- OPEN (science/owner): `E_slope` predictive value is **indeterminate** on the archive (123 unique dense horns; sign unstable across fc; differences mostly inside the case's own across-band sigma). No production objective, no hard cutoff, no brief term. Only an installed pair can settle it.
- OPEN (driver/owner): 10PR320 and 12PR300 moving profile absent (cone depth, surround width, dust cap, moving diameter incl. surround). `motor_map` derives only an Sd-equivalent diameter and refuses the rest; every solved BL case uses BL defaults (0.04/0.012/0.05 m). Real-driver and absolute-SPL claims are refused until calipers/CAD exist.
- OPEN (cabinet/owner): `system/bass_reference.feasible_boxes` never reads the external W/H/D ranges, so the 500x300 product intent has no generator path; the base experiment deliberately reuses the existing 420x620x420 compiled box instead.
- OPEN (Explorer/S03): `explorer/launchpad.build_draft` and `gui/server.py:867` cannot carry a compiled brief, and `profile_to_brief` output is not score-identical to its parent (drops 9 target/objective fields). Needs `patch_brief` + `brief_override` + lineage `brief_sha256` under owner approval.
- OPEN (Explorer identity): the live generation records `curves_sha256: None` and `build_logic: None`; `Snapshot` verifies the digest only if present. The owning lane is landing the bind/verify in `build.py`/`query.py`; a rebuild is still required before quoting the generation as identity-covered.
- OPEN (metrics owner): lane A observed 744 per-point `ADMISSIBLE` gates while the ranking admits none for the P1/P3 cases (common-band raw ripple 37.79/17.61 dB and a FAIL null detector decide it). Vocabulary/aggregation needs an owner adjudication; not asserted as a defect.
- NOTE: the archive's real screen population at 900 Hz is 325 unique horns, not the whole archive. "Archive-wide woofer matching" from stored widths is not supportable.

## 2026-12-02 - CI/fresh-clone `runs/` data gap: fixture bundle landed

- DONE: 100 hash-locked files (21.77 MiB) committed under `tests/fixtures/runs_minimal/` with `MANIFEST.tsv`; root `conftest.py` installs them only when absent. The 49 checkout-dependent CI ids pass 49/49 in a fresh-clone simulation. No test, tolerance or skip was weakened.
- OPEN: CI selection still lacks `and not native` (2026-12-01 amendment); six GUI preview 180 s timeouts need the infra lane's uncommitted `gui/data.py` config-name index committed by its owner; 15 ids fail in both environments and need owner disposition (dossier `%TEMP%/hornfab-p0-dossier-20261202.md`); the owner-absolute Boundary Lab path in `tests/system/test_assemble.py` is a separate hermeticity issue.
- NOTE: PR #80 remains UNSTABLE and is not merged; the 30 modified / 30 untracked paths still belong to active lanes and were not staged.

## 2026-12-02 - Horn Explorer v2 + pipeline committed

- DONE: Explorer package, tests and GUI committed (closes the "explorer module untracked" items of the integration checkpoint).
- DONE: P5 child -> parent lineage ("Descended from") via run.json `config_path` + Explorer sidecar.
- OPEN (Explorer): the parent horn page does not yet list its descendants (needs a reverse index at snapshot build).
- OPEN (Explorer): derive main-lobe width / full-sphere DI / loading for rows missing features; ingest dataset-only records (ADR 10.7).
- NOTE (dataset owner): `physical_solve_id` does not encode the solver library; 52/300 sampled same-id groups differ in stored curves. Explorer requires id + identical curves.

## 2026-12-02 - HornFab native GUI redesign implementation (scoped)

- DONE (not committed): G1 cabinet-bbox correctness + DOM regression; mesh role groups and complex polar payload; explicit locked request builder; role-driven native 3D; raw-first crossover; workbench tab rail and exact asset deep link. 264 scoped tests pass; browser evidence in `docs/evidence/hw_native_gui_redesign_2026-12-02/README.md`.
- OPEN (data, not code): the owner's starred Elites designs do not appear in the saved-horn asset inventory (no exact `design_hash`/run row). "Use in system" therefore refuses with an explicit status; do not substitute a newer run or arbitrary favorite. Needs a parent-owned identity mapping or a re-scanned inventory before workflow #1 succeeds from those cards.
- OPEN (science): recorded grids stop at 2500 Hz; wideband installed verification remains a goal with reported missing support. Exact XO 800 has no stored sample; no point is inserted. No new solve/stage authorization was granted or used.
- OPEN (verification): no true 390 px browser viewport emulation was available; responsive layout was checked at 390/680/1440 host widths in the DOM harness and via wrapping CSS. Full offline suite ownership stays with the integrator's red-suite checkpoint.

## 2026-12-02 - integration checkpoint: PR #80 and residual paths

- DONE: pushed `70f9086f`; opened PR #80 into main with the real (red) checkpoint and remediation. No force-push, no history rewrite, no PR closed.
- BLOCKER (merge): full offline suite red (70 failed / 6950 passed / 4 errors, exit 3; xdist worker crash). Remediation command is in the 2026-12-02 checkpoint entry; do not merge until green or every failure is signed off.
- Residual dirty paths (explicit justification, none hidden or lost):
  - held by decision: `docs/research/typologies/ath_reference_benchmark_2026-11-30/13_...md` (owner sign-off), four `docs/queue/*.yaml` campaigns (size policy), `hornlab_search/explorer/**` + `tests/test_explorer*.py` (owning lane still editing).
  - late concurrent-lane work still in flight: `.github/workflows/*`, `pyproject.toml`, `tests/conftest.py`, GUI static/data modules, `docs/evidence/horn_explorer_wp2_2026-12-02/**`, `docs/evidence/hw_native_gui_redesign_2026-12-02/**`, `docs/guides/TEST_TARGETING_2026-12-01.md`, `docs/handoffs/HornFab_*_Handoff*`, `tools/agent/{bench_schedulers,test_runner}.py`, `tests/system/test_gui_hw_*`, `AGENTS.md`, `CONTRIBUTING.md`, `NOTES_FOR_SENIOR.md`, favorites/plan docs. These belong to other active lanes; they remain in the worktree and in the verified pre-edit backup and must be integrated by their owners.
- NOTE: PR #77 (35 unique system-v1 files) and #75 (9 unique Fable/meridian files) remain open; PR #78/#79 are superseded but not closed pending the authoritative PR outcome.
## 2026-12-02 - integration checkpoint: open suite failures

- OPEN (integrator, merge blocker): standard offline suite is red — 70 failed / 6950 passed / 40 skipped / 4 errors, exit 3, plus an xdist worker crash. A rerun to capture per-test ids timed out under concurrent lane load. Merge into main is therefore NOT performed.
- DONE: one identified real failure (`test_gui_freq_range.py::test_frequency_charts_and_floor_marker_are_wired`) re-pinned to the refactored GUI call; 4 tests pass, exit 0. No test was weakened.
- Remediation (exact): wait for other test lanes to finish, then from the repo root run
  `$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"; .venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck" -n 6 --dist loadscope -p no:cacheprovider -rf --tb=short`
  and triage the printed FAILED ids; do not merge until it is green or each remaining failure is signed off with a reason.
- NOTE: all targeted scope batches were green before the full run (221 + 245 + 68 + 32 + 11 + 3 + 10 + 40 + 21 tests), so the failures are in tests outside those scopes or under environmental contention — not proven either way.
## 2026-12-02 - ATH 13_ publication (owner sign-off received)

- DONE (owner-directed): the ATH `13_` rewrite is published after explicit owner instruction; the previous 'held for owner sign-off' item is closed. Its verified-score gate PASS is recorded in the report.
- OPEN (owner/repo): the 4-16 kHz HF pair (X shell vs X slot-off shell, then F-strong vs F-no-extension) is not run - the GPU lock is held by the live `v04_hthroat` lane and Stage B is already over budget. No HF claim is made in the report.
- NOTE: tests were skipped at owner direction for this publication; other lanes' uncommitted working changes were not staged.

## 2026-12-02 - HF16K WP4 radial basis

- DONE: derived the rigid-duct radial basis and the 11.62 kHz (0,1) cut-on at R = 18 mm; verified 94.76 % (0,1) energy
  share of the WP16 drive and the closed form m = 2 J1(2.405)/2.405 = 0.431755 for the WP2a normalisation (KH-044).
- OPEN (owner): angular (2,1) excitation is symmetry-allowed above 9.26 kHz but needs a pinned-solver fork change; the
  search layer cannot express it.
- OPEN: no measured HF1440 exit profile (transition frequency, (0,1) amplitude) exists in the repository; the local
  Behler/Makarski PDFs are gitignored and the index holds those routes at abstract/metadata level.
- OPEN: local-section cut-ons do not explain the early-waist structure; the downstream flare is implicated (no closure).

## 2026-12-02 - research basis Phase 3: completed structurally, retrieval claim FAILED

- DONE (parent, authorized commit): typed evidence bridge with 6 hash/identity-pinned production edges; derived correction for `min_re_z_from_900`; query readiness gate and YAML bool-key JSON fix; KH-032..040 and 34 metric rows; legal primary-source acquisition manifest; independent blind set, harness guard and honest single-run result. Doctor 31/31 edges, strict clean, 210 research-module tests pass, 131 links clean. Independent reviewer: SHIP-WITH-LIMITATIONS, all three mechanical defects fixed.
- **OPEN (owner, high): the blind retrieval evaluation FAILED.** Arm C recall@5 7/51 (0.137, Wilson 0.068–0.257) vs `rg` 27/51 and BM25 26/51; required-source recall 13/16 = 0.8125 (Wilson 0.570–0.934), below the predeclared 0.90 floor; harness exit 1. All required paths exist inside the declared corpus. **Do not cite this layer as validated grounding or promote it to a gate.** Next legitimate step is a routing/ranking fix followed by a NEW independently authored blind v2.
- NOTE: the v1 blind pilot is burned (guard state recorded). Re-running v1 is regression-only evidence, never a blind claim. No tuning was performed before or after the run.
- OPEN (HF16k lane): KH-018's prose and the shipped `J₀(2.4048 r/r₀)` surrogate (0.6967 overlap with the true (0,1) mode) need the owner's scoped correction; eleven further claim/scope defects and two `sources.yaml` defects are in `NOTES_FOR_SENIOR.md`. Solver-lane decision: whether to re-run WP16 at 3.8317.
- NOTE (source limits): Salford Worktribe returned 403 Cloudflare; RWTH 61507 is JS-only through this client. Naked full text was acquired only for the Morgans thesis chapters and ICSV14 paper (hashes in the acquisition manifest). 15 metric rows and several families remain declared gaps, not fabricated anchors.
- NOTE: no embeddings, database or GUI was introduced; none was demonstrated necessary.

## 2026-12-02 - integration pass: late research updates

- DONE: late research claims and handoffs committed with `unreviewed` status preserved; no scope upgraded.
- NOTE: source-edit freeze was posted at the start of the pass; late-arriving work is captured rather than discarded, but the owner should confirm the intended freeze boundary for the research lane.
## 2026-12-02 - integration pass: final PR tooling file

- DONE: `.claude/settings.json` adopted with a project-relative interpreter path; no absolute machine path introduced.
- NOTE: PR #77 (35 unique system-v1 files) and PR #75 (9 unique Fable/meridian files) remain open deliberately — their unique work is not superseded and must be reviewed separately.
## 2026-12-02 - integration pass: publication state

- DONE: pointers and senior notes updated; remaining GUI tests committed (32 pass).
- OPEN (owner): ATH `13_` line-by-line sign-off; size-policy exception or re-baseline for four queue YAMLs; release authority for the five reverted canary approvals; blind benchmark pilot + confirmatory run before any generalisation claim.
- OPEN (owner/lane): Horn Explorer module remains untracked while its owner edits it; its ADR is committed and 21 CPU tests pass locally, but it is not part of this publication.
- NOTE: main's CI was already red at `6de84033` before this pass; see the authoritative integration PR for the actual CI outcome and exact remaining remediation.
## 2026-12-02 - integration pass: system/GUI

- DONE: remaining system/GUI/field files committed; 245 targeted tests pass, 5 real-Boundary-Lab tests environment-gated (`HORNLAB_BL_REAL_TESTS=1`) and unchanged.
- OPEN (owner): real Boundary Lab validation of the staged system packets is not part of this offline cleanup; run it in the owning lane before treating `APPROXIMATION` calibration as measured.
- NOTE: GUI backend/static JS interface drift was reviewed with the tree as committed; no new dependency was introduced.
## 2026-12-02 - integration pass: clean-checkout imports

- DONE: missing imported module and five test files committed; 68 targeted tests pass; duplicate root-level log archives removed after hash verification.
- NOTE: this is why the standard offline suite must run on the committed tree, not only on the dirty working tree — untracked modules can satisfy local imports while CI fails.
- OPEN: `hornlab_search/explorer/**` + `tests/test_explorer*.py` remain untracked (concurrent lane still editing, including `size_backfill.py`); 21 CPU tests pass locally but the module is held until its owner finishes. Not lost: bytes are in the pre-edit backup and working tree.
## 2026-12-02 - integration pass: evidence/renders

- DONE: reviewer-classified evidence folders and render sheets committed; bulk data hashed and ignored by exact path. `docs/evidence/CATALOG.md` carries one-line outcomes for all 16 previously unlisted folders.
- NOTE: three large render sheets (5.5/5.8/7.7 MB) are tracked as committed evidence images; no new bulk-media ignore pattern was added without a dated manifest entry.
## 2026-12-02 - integration pass: policy/knowledge/research docs

- DONE: reviewed knowledge, policy and research dossiers committed; legacy `.opencode/skills` shadow removed after mirror reconciliation.
- OPEN (owner, high): ATH benchmark `13_` rewrite must be signed off line by line before publication — it changes measured numbers (3.83/2.53/1.2–2.4/0.45–3.8 mm), deletes 0.2 and 6.5 table entries, softens an enclosure claim, and leaves `§6D` dangling. It remains dirty and unstaged.
- OPEN (owner): four new queue YAMLs (`fav008_compact_xo1000_cpu{,_b}`, `hf950_termination_v1_cpu`, `hf950_v5_cma50_xo900_gpu`) are committed-to-disk but untracked and unlaunched; they carry pre-size-policy `enforce: true` configs with no `soft_penalty`. Validate with `campaign_size_policy --config` and record an exception, or re-baseline before dispatch.
- NOTE: no broad ignore rule was added; all research manifests remain reviewable in Git.
## 2026-12-02 - integration pass: config generations

- DONE: all new typology/brief generations committed as experimental configurations; no historical config bytes changed; no campaign launched.
- OPEN (owner): size-policy exceptions for the two null-penalty briefs and the pm5const/110 % configs, or re-baseline them to the 130 % soft-penalty envelope before use. Do not treat a committed config as launch authorization.
- NOTE: generator-family doc lines were added to INDEX/CODE_MAP; frozen `docs/plan/01_CONTRACTS.md` was not touched (addendum needed, not a contract edit).
## 2026-12-02 - integration pass: geometry/BO/search

- DONE: 20 targeted test files re-run after reconciliation — 221 passed, exit 0. Closed-surface BO identity, family registry, cohort pooling and size admission consolidated.
- OPEN (owner): 453 of 515 new v11 configs are refused by `campaign_size_policy` (legacy `max_utilization: 1.1` or pm5const briefs without `soft_penalty`). They are committed as historical/experimental configs and are NOT launchable under the current policy; no exception was invented. Two new briefs carry `max_utilization`/`soft_penalty: null` and need an owner-recorded reason.
- OPEN (owner): 12 historical typology YAMLs had unauthorized ±10 % bound widenings; reverted to HEAD. If those were intended seed-admission repairs, re-apply with a dated owner-authorized change.
- NOTE: `examples/typologies/directivity_rosse_v2_2026-11-30/home400B/sobol_n16_raw/*` shares 16 configs with `sobol/` but has a distinct n=16 manifest; keep both, do not dedup by config bytes.
- NOTE (contract gap): new `surface_contract`/`surface_identities`/`config_pool`/`native_configs` and `--size-policy-exception` fields are additive but undocumented in frozen `docs/plan/01_CONTRACTS.md`; an addendum (not a contract edit) is required before any production claim.
- NOTE: 17 `osse_ext_compact` configs carry a stale `brief_file: ../../briefs/...` that resolves nowhere at their nesting depth; the embedded `brief:` wins, so the resolved envelope is authoritative. Cosmetic only.
## 2026-12-02 - integration pass 5/5: monthly log rotation

- DONE: November CONTINUITY/ISSUES entries archived verbatim with byte-level verification; manifest and both Archive sections updated. December entries remain live and searchable.
- NOTE: historical entries are now in `docs/history/` — search there for pre-December decisions; `docs/START_HERE.md` and `AGENTS.md` already point to the manifest.
## 2026-12-02 - integration pass 4/5: evidence catalog / archive

- DONE: 16 previously unlisted evidence folders catalogued; 28.6 MB of bulk/derived artifacts recorded in `docs/archive/2026-12/ARCHIVE_MANIFEST.md` with hashes and ignored by exact paths. Files remain in the working tree and in the pre-edit backup.
- OPEN (owner): `docs/evidence/hw_gui_correction_2026-12-01/` walk PNGs were regenerated in place without a dated supersede note; the tracked versions were restored to HEAD and the untracked `compare_v2*.png` files are held. Decide whether to publish them with provenance.
- OPEN: `docs/evidence/compact_home_2026-11-30/` has no folder README; the catalog entry is a pointer only. Add a README if that folder is to be cited as evidence rather than raw data.
## 2026-12-02 - integration pass 3/5: blind runner

- DONE: split-aware retrieval bench with frozen-key pins and a 10-test synthetic harness; the existing 40-test retrieval suite still passes. No blind pilot or confirmatory run was performed.
- OPEN (evaluator/owner): before any claim, run `pilot_unseen` once on the recorded commit, log the pre-confirmatory record (commit under test + tuning status), and only then run `confirmatory`. Any retrieval-code change after the pilot burns the blind claim.
- NOTE: pins in the bench tool and in `tests/test_research_blind_fixture_lock.py` must be updated together if the evaluator re-freezes v1; a new blind version should NOT inherit v1 pins.
## 2026-12-02 - integration pass 2/5: agent tooling reconciliation

- DONE: green-CI agent tooling from PR #78 reconciled (CI deps + system libs + skill mirror check; environment gates for machine-local data; git hooks/health/sync tools; OpenCode 1.17 JSON parsing). 11 tooling tests pass; 12 skills mirror clean. PR #78's unique work is no longer missing from this branch.
- OPEN (integrator): PR #78 remains a draft on its own branch; PR #79 (which contains the same tooling plus older integration history) is CI-red with 17 failures/25 errors, mostly machine-local run data plus GUI preview timeouts. Do not close either until the authoritative integration PR is published.
- OPEN (owner): the five reverted canary approvals and study-id re-pins still need a release decision; see entry 1/5 and NOTES_FOR_SENIOR.md.
- NOTE: `measured_on_windows` and `requires_local_path` are environment gates on absent local data, not weakened assertions; the full checks still run on the owner's machine. No test was loosened in this pass.
## 2026-12-02 - integration pass 1/5: blind retrieval fixture

- DONE: `tests/agent_bench/research_blind_v1.{README.md,yaml,qrels.json}` landed as a frozen, unrun 38-case retrieval key with verified bytes and intact `source_cases_sha256`. `tests/test_research_blind_fixture_lock.py` (3 CPU tests, exit 0) now fails on any silent key edit. Implementer read-only rule is in the fixture README.
- OPEN (owner/evaluator): the key is committed but no pilot or confirmatory run exists. Do not inspect `pilot_unseen` cases per case before the confirmatory run; record the commit under test and tuning status first. No generalisation claim is permitted yet.
- OPEN (owner, release authority): five `docs/queue/v11_bo_day_2026-11-23/*_APPROVAL.json` were flipped to APPROVED with new `study_id`s without verifiable authorization; reverted to HELD. Confirm the 2026-12-01 00:13 EST chat release and whether a frozen study identity may be re-pinned before any canary is dispatched.
- OPEN (owner): `ath_reference_benchmark_2026-11-30/13_` rewrite changes measured values and leaves a dangling `§6D` reference; held uncommitted pending line-by-line sign-off.
- OPEN: `.opencode/oh-my-opencode-slim.json` regression (lost `gh_grep`, background concurrency, retry delay) was a tool rewrite; restored to HEAD. Do not let tooling silently drop force-tracked config keys.
## 2026-12-01 - horn + woofer correction gates (raw-primary metrics, scenarios, design GUI)

- DONE (lane B): crossover metrics v2 - raw ripple primary, masked diagnostic with its exact removed-sample
  list and coverage, admissibility tokens, filtered-branch slopes separate from the summed tilt,
  normalized directivity, per-frequency seat variation, uncapped/feasible/residual EQ, audited null
  detector, completeness-aware ranking, both-boundary flags, delay resolution. P1 raw 21.763746 vs masked
  0.376672; P3 14.261579 vs 0.419827; dedea434 refused on 4 sparse samples. No admissible row and no
  winner on any real case. 71 tests.
- DONE (lane A): calibration scenario vocabulary + ScenarioSpec + sensitivity envelope + installed-asset
  identity tokens; legacy record ids unchanged. 46 tests.
- DONE (GUI): design-first home, fit-to-band charts, RAW/scenario banner, v2 study panel; 254 tests and
  22 browser page loads green. Closeout: `docs/handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md`.
- OPEN (parent): `score.py::flag_off_axis_cancellation` sign/selection defect - exact hunk in
  NOTES_FOR_SENIOR.md; the study layer no longer uses it, production scoring still does.
- OPEN: no REAL_DRIVER_INFORMED or MEASURED_VALIDATED record exists; every real record is a synthetic
  scenario, so absolute SPL/sensitivity remain withheld. The demo builder's fixed horn path cannot be
  identity-checked until BL records a horn design hash/asset id (or the caller passes StagePlanV1).
- OPEN: the library default grid is still polarity +1 and three delay steps (an existing test asserts
  465 points); the reporter scans both polarities but the default is not the recommendation.
- OPEN: stage argv has no candidate_id/screen_id, so a staged case cannot record the screen it came from;
  packet 3's mesh is outside the GUI allow-list; no GUI LF path and no angular view in the crossover page.
- DO NOT: quote the v1 "best point"/ripple as a result; read `acoustic_slopes` as an acoustic branch slope;
  compare a v1 and a v2 report on one axis; present a masked ripple alone; treat `proves_absence: false` as
  "no null"; enable a solve from the DOM; rank drivers from `dedea434` vs `64112` (same BL default motor);
  read the 5-probe set as symmetric about an acoustic axis; call `pose.clearance_mm` the achieved gap.
- Lane C additions (geometry audit): packets join cases by values only (no candidate/plan id anywhere);
  `pose.clearance_mm` is the required 3 mm floor and `clearance.min_distance_m` the achieved gap; the
  2 m reference is the cabinet centreline (9.33 deg below the horn axis, -0.368 ms geometric offset);
  only 1000 Hz of the C4 mesh ladder is converged; the port mouth radiates at 1400 Hz.

## 2026-12-02 - Horn Explorer preflight findings

- DONE (read-only): source/test anchors for catalog ingestion, canonical replay, identities, GUI routes/components, metrics, ledger, QD, Pareto and BO; no Explorer-equivalent route exists; ledger counts, grades and parity confirmed; GPU index drift +2 rows/+2 ok recorded. Evidence: `docs/evidence/horn_explorer_preflight_2026-12-02/README.md`.
- OPEN (owner): prompt names attachment `HornFab_Horn_Explorer_Opus_Handoff_Cost_Aware_v3.md`, which is absent under `C:/Users/hunte`; confirm the intended handoff before any architecture decision.
- OPEN (architect/Opus, high risk): replay-tier ambiguity is real, not hypothetical — 94 run dirs hold the same design hash in both `designs/` and `verify/designs/`, 10 ledger hashes span both tiers with different `physical_id` and J, and sampled response NPZ digests differ. Define explicit tier/artifact locators and an ambiguity refusal before indexing; do not dedup by design hash alone.
- OPEN (integrator): any Explorer seam must avoid the concurrently dirty `gui/server.py`, `app.js`, `jobs.py`, `bo/*`, `studies/*` and untracked field/woofer files; land new modules with minimal owner-reconciled route additions. Do not edit shared docs outside this commit's append-only lines.
- OPEN (before WP1): no target-neutral read model or cached sufficient-statistics layer exists; `docs/knowledge/metrics.yaml` code anchors are partly imprecise (`offaxis_smooth_db` and `cd_omega_2pi` are output keys). Verify metric applicability and grid compatibility on real stored curves before any ranking claim.
- DO NOT: present a screen observation as verified, merge on catalog `score_hash`, rank J across objective versions, instantiate recovery-writing `DatasetStore` as a reader, launch any solver or new campaign from a query path. No full-suite green or measured query performance was established by this audit.

## 2026-12-01 - research basis / literature layer gates

- DONE: literature registry + `literature` CLI (build/query/doctor/coverage/resolve-source), immutable `CorpusReader` provenance, structured/frozen index, typed routing with tri-state applicability, claims KH-004..KH-016, `EVIDENCE_BRIDGE.yaml`, strict doctor, stale-index exit guard, bridge numeric re-check, skill + `ping_agents` integration; 179 tests pass with and without the cache.
- OPEN (integrator, primary): **no blind evaluation set exists.** The `validation_seen` split is post-fix, so arm C's 12/19 hit and 14/27 recall are regression numbers, not capability. Build 20-30 natural requests with independently adjudicated relevance keys, freeze them before seeing any output, predeclare thresholds, and run arms A/B/C once. Do not quote the current numbers outside that caveat.
- OPEN: six families have no research anchor (`beak_v1`, `canonical_record_v2`, `fav008_roll_v1`, `klangfilm_lame_hv_core`, `rolled_family_rect_cd_v1`, `rolled_family_rect_term_v1`) plus the orphan `throat_sculpt_v1`; nine metrics have no authored claim. `literature coverage` reports these per dimension.
- OPEN (source access): Morgans thesis/EGO/mouth/BEM, GP Acoustics `GB2588142A`/`US20210110808A1`/`US11626098B2`, Hayakawa `4979`, `EP0301552`, `US8094854B2` and AES `17969` remain absent from this checkout; their routes are partial/uncovered and no content was reconstructed. No paywalled full text acquired.
- OPEN: two scope questions cannot be answered from the packet because their deciding documents are prose-only. Add a claiming record that nominates its deciding document rather than promoting documents into `required`.
- OPEN (owner): `docs/research/typologies/rx_freestanding_2026-11-28/04_SOURCE_REGISTER.md` P23 still attributes `S0003682X23004176` to "Gu et al."; the `sources.yaml` correction (Xiao et al., id preserved) is authoritative.
- OPEN: evidence label defect - `min_re_z_from_900` is computed as `re[f >= 880].min()` and the realised minimum is the 896.28 Hz bin. Rename the field or fix the label.
- DO NOT: read a retrieved packet as evidence of reading or as authorization; promote an access level without a located passage and content hash; quote J across objective identities; treat the `validation_seen` split as held-out.

## 2026-12-01 - ATH reference benchmark gates

- DONE: corrected parity tooling + 14 tests; authenticated Ath bank; X/S/F/M/#488 parity; ABEC M1/M2; 15 v11-scored reference screens; M Rev2 extension sweep; GUI reference runs.
- OPEN (owner/integrator): true infinite baffle for X/2021/#488 needs Boundary Lab or a solver aperture BC; the shell results are ATH_DERIVED unbaffled.
- OPEN: F/M enclosure parity (2.3–6.0 mm) and dense F/M/#488 near-throat gate; CORE/Sheeple/Slot/Mefisto/TwinRay/ST260/ATHEX/MAXVAR replication and inverse fitting; Stage C/HF.
- BUDGET: Stage B 18-freq solves 20 vs the 12 ceiling (owner-directed shell fix + M sweep); record the overrun, do not assume Stage C budget intact.
- DO NOT: auto-repair/close website CAD silently; treat a quarter-mirrored asymmetric run as the author geometry; apply the Boundary-Lab velocity-basis +20log10(2πf) conversion to ABEC acceleration results.

## Archive

- 2026-11-16 to 2026-11-30 (180 dated sections) were rotated 2026-12-02 to
  [docs/history/ISSUES_2026-11-01_2026-11-30.md](history/ISSUES_2026-11-01_2026-11-30.md); December stays live.
- Pre-November undated notes were retained verbatim inside the archived 2026-11-16 section; no content was dropped.
- Closed GitHub issue rows #1-#11: [docs/history/ISSUES_closed.md](history/ISSUES_closed.md) (rotated 2026-10-30).
- Machine-readable index: [docs/history/manifest.json](history/manifest.json).

