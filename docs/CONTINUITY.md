# CONTINUITY

## 2026-12-26 21:10 ET - FAV-013 with front-edge handles: 2.92 -> 0.76, shape rules met, GPU free

- 41 solves, dense check done. H 77 +-2.2, V 53 +-2.3, H at 12.7 kHz 47 -> 66 deg, corners level with the top, no centre bulge. Throat resistance at 841 Hz fell 0.69 -> 0.43 ([ledger L24](evidence/spline_handles_2026-12-26/LEDGER.md)). Simulation only.

## 2026-12-26 20:20 ET - Handover note for collaborators, FAV-013 interim

- [PLAN](evidence/spline_handles_2026-12-26/PLAN.md) opens with who runs what, how to rebuild the best horns without `runs/`, and what is free to take. Interim results in ledger L23: corners back costs 1.05 -> 3.37 before tuning; the search is still running.

## 2026-12-26 20:15 ET - Front-edge handles built, FAV-013 search running

- New horn type `record_handles_lip_v1`: 12 wall handles + 3 that move the front edge. On FAV-013, corners back 73 mm also takes the centre bulge from 32 % to 6 %; the shape check has no warnings. Sound unknown until solved ([ledger L22](evidence/spline_handles_2026-12-26/LEDGER.md)).
- GPU in use by `handle_search h15_fav13`, 50 solves at most.

## 2026-12-26 19:30 ET (Lane A check-in) - no change

- Lane A 0 GPU-h; GPU free (lock absent; 1129 MiB residual, no night); disk 99.0 GB; `main` clean
  vs origin (untracked `PR_BODY.md`). B's `g_k`/`spk12l` artifacts absent for a twentieth cycle; no
  bound invented; the 24 h section 7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP
  delta 0.11; e_v2_compact REFUSED).
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-27 01:30 ET.

## 2026-12-26 17:30 ET - FAV-013: handles 2.92 -> 1.03, GPU free

- 31 solves, dense check done. H 73 +-8.4 -> 75 +-2.9, V +-4.5 -> +-3.1, 45 degrees +-8.2 -> +-5.0. H at 12.7 kHz 47 -> 60 deg. Corners stay 73 mm ahead of the top.
- Four horns done, summary in [ledger L21](evidence/spline_handles_2026-12-26/LEDGER.md). Next step waits for the owner. Simulation only.

## 2026-12-26 17:15 ET - Evolution front view: mouth silhouette and inner-wall depth lines

- The search time-lapse front view drew the convex hull of a slab near z-max; a non-planar rim (beak, rolled lip) collapsed to a capsule. It now draws the true front silhouette over all depths plus 14 inner-wall slices from throat to mouth, strong at the mouth and faint at the throat, with a legend. `EVO_VERSION` 3; 184 focused GUI tests pass (10 GUI test files, exit 0), headless dark/light captures checked.

## 2026-12-26 16:45 ET - Beak horn: handles 5.40 -> 1.95, still not a good horn

- 32 solves, dense check done. H 69 +-9 -> 74 +-6, but the 45 degree beam is only 43-50 deg from 7 to 11 kHz. Parent not worth continuing ([ledger L18](evidence/spline_handles_2026-12-26/LEDGER.md)).
- Next: FAV-013 `e914a2d42736`.

## 2026-12-26 16:20 ET - X08 closed for now, beak horn started

- X08 keeps its guarded handle version (1.80 -> 1.43). Weak loading stays open; the owner chose to go on to the next horn. A throat-length handle was stopped before any code or solve; design notes are in [ledger L16](evidence/spline_handles_2026-12-26/LEDGER.md).
- Beak `867787ea0441`: 12 handles, up to 50 solves, both guards on (ledger L17). Running.

## 2026-12-26 15:50 ET - Spline handles: two horns improved, control done

- `04d3561b8b20`: parent 2.62, formula knobs 1.28 (42 solves), 12 handles 0.84 (39 solves), same optimizer.
- X08: 1.80 -> 1.43 on a dense check, 45 degree direction and shape check kept. A first version (1.38) was withdrawn: it made the 45 degree direction worse and bulged.
- New rule for handle searches: `--bulge 8 --diag` and a field check on every winner. [Ledger L9 to L15](evidence/spline_handles_2026-12-26/LEDGER.md).
- Simulation only. GPU free.

## 2026-12-26 14:30 ET - Spline handles: first horn improved a lot (provisional)

- 12 wall handles on `04d3561b8b20`, 27 solves: 12.7 kHz score 2.61 -> 0.80 on a dense check. H 74.1 +-8.3 -> 76.8 +-2.4, V 48.4 +-5.3 -> 48.6 +-2.4. H at 12.7 kHz 48 -> 65.
- Simulation with a flat 36 mm source; no print or measurement. The parent's shape-rule failures remain.
- Running: the same optimizer on the parent's formula knobs (control), then X08. [Ledger L6 to L8](evidence/spline_handles_2026-12-26/LEDGER.md).

## 2026-12-26 14:10 ET - Spline handles: family built, 50-solve run started

- New type `record_handles_v1`: any finished quarter horn plus 12 wall handles; zero is the host bit for bit. 28 tests pass.
- GPU: `h12_04d3`, 50 solves to 12.7 kHz. [Ledger](evidence/spline_handles_2026-12-26/LEDGER.md), entries L4 and L5.

## 2026-12-26 14:00 ET - Spline handles on finished horns: plan and ledger

- Owner asked for a test: tune a finished horn with a few smooth wall handles instead of formula knobs, 50 solves to 12.7 kHz.
- Audit and research are filed. [Start here](evidence/spline_handles_2026-12-26/README.md); the [ledger](evidence/spline_handles_2026-12-26/LEDGER.md) names the next step.
- Measured on stored solves: 3 mm edits add up within 5-7 %, so a pressure model needs about one solve per handle. No GPU used yet.

## 2026-12-26 13:30 ET (Lane A check-in) - no change; checkout back on main

- GPU free (lock absent; 833 MiB residual, no night); disk 118.5 GB. The checkout is on `main`,
  clean vs origin (untracked `PR_BODY.md`). The branch collision is resolved: the Lane A 01:30 and
  07:30 notes are in `main` (`a36cb8ac`, kept through `ed051524`); PR 93 merged (`a9fd1f26`).
- Lane A 0 GPU-h; B's `g_k`/`spk12l` artifacts absent for a nineteenth cycle; no bound invented;
  the 24 h section 7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11;
  e_v2_compact REFUSED).
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-26 19:30 ET.

## 2026-12-26 12:05 ET - The checkout is back on `main`, with the Boundary Lab integration

- PR #93 was merged on the owner's word (`290c41de`). CI and the docs check passed on `main`.
- The owner asked to bring this folder back to `main` and keep the unpushed Lane A note of 25 December 01:30 (`2afd5575`). It is merged in at its own date. The 26 December 07:30 check-in (`a36cb8ac`), made on the merged branch, came along.
- Notes only, no code. `PR_BODY.md` stays untracked. Lane A: from here on, check in on `main`.

## 2026-12-26 07:30 ET (Lane A check-in) - no change; branch clean

- Lane A 0 GPU-h; GPU free (lock absent; 0 MiB, no night); disk 120.9 GB. Branch
  `claude/happy-mccarthy-hhbfgp` clean vs origin (untracked `PR_BODY.md`); the Boundary Lab lane's
  edits are committed. B's `g_k`/`spk12l` artifacts absent for an eighteenth cycle; no bound
  invented; the 24 h section 7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta
  0.11; e_v2_compact REFUSED).
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-26 13:30 ET.

## 2026-12-26 02:25 ET - Boundary Lab local run finished: stages 0 to 6 passed

- `gate.py` on the final code: **87 of 87 lines**, all parts in one run (E31). Link tests 67, app tests 1,193 passed. The full offline suite ran once on 25 December: 9,074 passed, 62 need the optional BoTorch package and pass (96 of 96) where it is installed.
- **Owner's correction:** keep Boundary Lab open and warm instead of restarting it. The gate loads the next project into the open window, and a speaker sent from the app does the same. First frequency about 1 s after Solve instead of 50 to 95 s. A whole speaker took 80 s instead of 167 s.
- The guide says that speakers and last night's files load into the open window. Everything this session started is closed.
- PR #93 has its final text. Nothing was merged, no night was started, no scoring or goal changed.
- Not from this session: the local branch `main` has one commit that was never pushed (`2afd5575`), and `PR_BODY.md` is an untracked file. Both were left alone.

## 2026-12-26 01:36 ET - Boundary Lab local run: stages 3, 4 and 5 passed

- Stage 3: `gate.py --only lists` from a fresh install, 38 of 38 lines. Five types picked in the panel under one goal, scores within 0.002 of HornFab's own engine (E28).
- Stage 4: 14 of 15 speakers solved with box air in 56 minutes. Bare box: no crossover keeps December's rules. Damped box, tuned again: 41 of 41 keep them, `wrap051` first, rank correlation 0.95 (E29).
- Stage 5: 24 of 24 lines on the night of 11 December, the newest night opens in about a second per file (E30).
- Fixed: the sphere of a whole speaker was rebuilt as if left and right were the same, up to 21% off for the woofer above 2 kHz, now 0.26%. The panel says when a scored horn is over its goal's size. A filed speaker no longer carries the other solve's crossover loss.
- Tests: link 67 passed, app 1,193 passed (`runs/junit/boundary_lab_gui_final_2026-12-26.xml`). The full gate on this code is running and gets its own entry.

## 2026-12-26 01:30 ET (Lane A check-in) - no change; GPU on the Boundary Lab gate

- Lane A 0 GPU-h in the window. GPU lock held by pid 22804 (`boundary lab link gate`, 13 %, no
  campaign night); disk 122.1 GB. Branch `claude/happy-mccarthy-hhbfgp`; the Boundary Lab lane's
  uncommitted edits are untouched. B's `g_k`/`spk12l` artifacts absent for a seventeenth cycle; no
  bound invented; the 24 h section 7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP
  delta 0.11; e_v2_compact REFUSED).
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-26 07:30 ET.

## 2026-12-26 01:06 ET - Boundary Lab local run: a whole speaker solved with the window's own button (WIP)

- `gate.py --only speaker`: 6 of 6 lines. `wrap051` opens with horn, box, real woofer and crossover in 16 s, solves in 167 s, comes back filed and scored (3.493, HornFab's own scorer gives the same).
- The first try of that test, on 25 December at 11:26, stopped with a CUDA "illegal memory access" in Boundary Lab's engine and has not come back. The gate now stops at once on such a message.
- Some wrapped horns can't be drawn at the coarse mesh. The speaker builder then tries two finer ones. `wrap058` only draws at the finest and then needs more than the card's 8 GB.
- The panel now says that Boundary Lab's even frequency list alone moves a speaker's score by about 0.1.
- Still running: the rest of the box-air comparison (R3) and the five-type test. Link tests 66 passed. Commit and push are this session's, parent integrator as before.

## 2026-12-25 19:30 ET (Lane A check-in) - no change

- Lane A 0 GPU-h; GPU free (lock absent; 276 MiB, no night); disk 125.8 GB. Branch
  `claude/happy-mccarthy-hhbfgp` ahead 1; the Boundary Lab lane's uncommitted edits are untouched.
  B's `g_k`/`spk12l` artifacts absent for a sixteenth cycle; no bound invented; the 24 h section
  7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11; e_v2_compact
  REFUSED).
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-26 01:30 ET.

## 2026-12-25 13:30 ET (Lane A check-in) - no change; Boundary Lab lane active on its own files

- Lane A 0 GPU-h in the window; GPU free (lock absent; 197 MiB, no night); disk 113.2 GB. B's
  `g_k`/`spk12l` artifacts absent for a fifteenth cycle; no bound invented; the 24 h section 7.1
  test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED).
- The checkout remains on `claude/happy-mccarthy-hhbfgp`; the Boundary Lab lane has uncommitted
  edits in its own boundarylab/link/gate/test files. Lane A did not touch them, switch branches or
  push.
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-25 19:30 ET.

## 2026-12-25 11:14 ET - Boundary Lab local run: a solved speaker comes back scored (WIP)

- A whole speaker solved in Boundary Lab is filed as a solved speaker of its own (`system_runs/boundary_lab/`, one sound field per driver) and scored by `speaker_score.py` itself. The Speakers page
  lists it, and the original speaker's page shows both numbers side by side without ranking them. 64 link tests pass; the window test is queued.
- The newest night's five files passed every line of the window test: 1.0 to 1.25 s each, solved again with the same beams (0.0007 dB) and score. The one line that failed was graphics memory another
  program of the owner had taken meanwhile. The gate now takes off what other running programs hold. The limit is unchanged.

## 2026-12-25 11:03 ET - Boundary Lab local run: every usable horn type checked against an 8 kHz goal

- 57 of the 60 usable types draw under the owner's 80 x 50 goal. The other three now say why in plain words (too big for 8 kHz, another throat, outside the goal's size limits).
- Fixed: a goal picked in the panel was refused for types whose own file caps the mesh at 5,000 points. It now uses the production cap of 12,000. Stored runs keep theirs.
- The newest night's five files open in 1.0 to 1.25 s from the list. First seven speakers of R3 are solved.

## 2026-12-25 10:42 ET - Boundary Lab local run: panel, whole speakers and night files work in the real window (WIP)

- **December's best speaker (`wrap051`) opens in Boundary Lab with its crossover.** With box air off the summed response is within 0.099 dB of HornFab's. With a bare box's air on, the port's own
  resonance and the empty box's standing waves (650 to 760 Hz) change the woofer by up to 14 dB. R3 is solving 15 speakers.
- **Last night's five best horns** open from the panel's list in 1.0 s each with plots drawn, in the same window.
- Found and fixed: goals that end between two whole hertz (12,699.21 Hz) got no score, which hit all the newest horns.
- Next: the gate for five horn types, the slider test on a night's file, R3's table. No scoring, solver, dataset or launch change.

## 2026-12-25 10:29 ET - Boundary Lab local run: stage 2 passed, their engine is good enough for nights

- **BEAT Engine 0.15.0 against our fork on the RTX 4060:** every pass line met. Beams within 0.0017 dB, three scores within 0.000004, same card memory, clean after a killed worker, whole candidates at
  0.77 to 1.08 times our time. Above about 9,000 points it is roughly 15 to 35 percent slower. [E27](evidence/boundary_lab_integration_2026-12-25/README.md). Nothing was switched.
- Built, being tested: the panel's horn list, types and goals (stage 3), whole speakers with their crossover (stage 4), last night's horns as solved files (stage 5).
- No scoring, solver, dataset or launch change. Parent integrator: the local session.

## 2026-12-25 09:52 ET - Boundary Lab local run: stage 1 passed on Windows and the graphics card

- **The link works on the owner's PC.** The gate passed 29 of 29 lines on the RTX 4060: beams within 0.0005 dB, scores within 0.0001, same meshes, nothing lost.
  The app's own button, a solve by hand and Boundary Lab's beam map were checked in the real window. [E26](evidence/boundary_lab_integration_2026-12-25/README.md).
- Fixed on the way: angles are now each plane's held angle and wander where the goal judges it; menu names; the robot closes the window properly; the gate checks for leftovers.
- Started for stage 3: `library.py` (horn list, horn types, goals, pictures) and the panel's lists. Offline link tests pass; not yet tried in the window.
- No scoring, solver, dataset or launch change. Parent integrator: the local session.

## 2026-12-25 07:30 ET (Lane A check-in) - no change; checkout on claude/happy-mccarthy-hhbfgp

- Lane A 0 GPU-h in the 6 h window; GPU free (lock absent; 923 MiB, no night); disk 114.4 GB. B's
  `g_k`/`spk12l` artifacts absent for a fourteenth cycle; no bound invented; the 24 h section 7.1
  test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED).
- The checkout is now on `claude/happy-mccarthy-hhbfgp` (another session's Boundary Lab lane);
  Lane A did not switch branches or push - this entry is appended for reconciliation to `main`.
  HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-25 13:30 ET.

## 2026-12-25 02:35 ET - Boundary Lab local run: stage 0 passed

- The owner closed the way for it: the HornFab app and the Explorer live server were running from this folder and were stopped with their OK. No night or search was running.
- A second copy of Boundary Lab at `5033c9d` with its own Python 3.12 environment, BEAT Engine 0.15.0 for the graphics card and the CPU (`doctor` exit 0), and the HornFab panel installed in it.
  Offline link tests: 38 passed on Windows.
- Boundary Lab's shared settings were written down first, in `runs/.boundary_lab/settings_before_2026-12-25.txt`.
- **Next:** stage 1, the gate on the graphics card. Parent integrator: the local session.

## 2026-12-25 02:00 ET - Boundary Lab: a local run that can finish on its own

- Owner asked for the next step and a handoff that runs without stopping, on their own PC and with computer use. **New: [05 The local run](handoffs/boundary_lab_integration_2026-12-25/05_LOCAL_RUN.md)**:
  seven stages with commands, pass lines, what to do when one is stuck, and a Progress table any session can pick up from. It covers WP1's Windows gate, WP5 (GPU test), and
  WP2 to WP4 without the search in the panel, which waits for JW Sound's answer.
- **New: `integrations/boundary_lab/gate.py` and `robot.py`**, WP1's gate as one command. It drives the real Boundary Lab window: horns over and back, a changed horn, save and reopen,
  scoring killed half way, and HornFab's own engine as the check. [E25](evidence/boundary_lab_integration_2026-12-25/README.md): first full run on Linux, CPU, 31 of 33 lines. Both misses are explained and fixed, second run in progress.
- Link fixes found while preparing it: a horn whose run used a stiff-piston throat, a weighted throat or the close-surface correction is now refused by name (Boundary Lab would have left it out
  silently); a stored horn whose mesh an older mesher made is scored and labelled "not the same test" instead of refused; a file Windows holds for a moment is waited for; the 700 that means "not measured" is shown as No score, with the range to solve.
- No scoring, solver, dataset or launch change. **Still not tested: Windows, any GPU, a microphone.**
- Parent integrator: the cloud session until the local one starts, then the local one.

## 2026-12-25 01:32 ET - Boundary Lab link built (WP1), Windows test next

- Owner gave the go-ahead ("Continue until implemented"). **New:** an **Open in Boundary Lab** button on the run and horn pages, a HornFab panel inside
  Boundary Lab, and the score coming back by itself. [How to install and use it, and the contract](guides/BOUNDARY_LAB_LINK.md).
- Simpler than planned: the two programs share one folder, `runs/.boundary_lab/`. No port, no HTTP between them, no import either way. A solve waits on
  disk until it is filed, so nothing is lost if either program closes.
- **No scoring, solver, dataset or launch change.** A delivered solve goes through the normal `evaluate`, with the solve in the solver's place, and is
  refused unless its mesh has the same sha256 as the horn HornFab rebuilds.
- The sphere question from E14 is solved without a scoring change: their sphere samples are rebuilt on our own 512 points, error measured each time.
- **Tested in the real Boundary Lab window** (`5033c9d`, CPU, Linux; [E18 to E24](evidence/boundary_lab_integration_2026-12-25/README.md)): three horn types and one changed horn there and back,
  save and reopen, HornFab closed, scoring killed half way, a stand-in night running, horn beside their ported box, release 0.5.1.
- **Tests:** the full offline suite on this container gave 8,808 passed, 199 skipped, 96 failed, 29 errors. Every failing file was run again next to an untouched copy of the branch, after one
  fix of mine (the new page script broke the tests that load `app.js`): the failures are now identical, so they belong to this container. 32 new link tests pass.
- **Not tested:** Windows, any GPU, a microphone. WP1's gate is the Windows run. WP2 is not started and needs the owner's go-ahead.
- Parent integrator: the cloud session on `claude/happy-mccarthy-hhbfgp`.

## 2026-12-25 01:30 ET (Lane A check-in) - merge resolved; still idle

- The 19:30 check-in landed as `0d562d36`; the GUI-branch merge `c4175579` is complete and `main`
  is clean vs origin (untracked `PR_BODY.md` only). No merge blocker remains.
- Lane A 0 GPU-h in the window; GPU free (lock absent; residual 30 %, no night); disk 124.8 GB.
  B's `g_k`/`spk12l` artifacts absent for a thirteenth cycle; no bound invented; the 24 h section
  7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11; e_v2_compact
  REFUSED).
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-25 07:30 ET.

## 2026-12-25 00:10 ET - Boundary Lab: one path, their window is the base (docs and evidence only)

- Owner found the five options hard to follow and gave a direction: Boundary Lab stays the base software and main interface, HornFab extends it, our
  browser app may stay, horns and solves must pass smoothly. **No product code changed.**
- Packet rewritten around that: [the path](handoffs/boundary_lab_integration_2026-12-25/01_THE_PATH.md) replaces the options page, and the work packages are renumbered so
  WP1 to WP4 are the four steps. Older notes that name WP numbers mean the old order.
- **Tested the same day on Boundary Lab `5033c9d`, CPU only** ([evidence](evidence/boundary_lab_integration_2026-12-25/README.md)): a horn from our real browser app is drawn in their open window
  2.9 s after the click, solves with their button and comes back scored, an edit made there too (E14). Our horn and their ported box in one project,
  reopened with both live (E15). A solve we already had opens with plots drawn (E16). Our browser app inside their window crashed (E17).
- **Not tested:** any GPU, Windows, a microphone, either project's test suite.
- Not checked: that the horn the panel rebuilds has the same mesh hash as the archived one (the beams match to 0.0004 dB). WP1's gate covers it.
- Waiting on the owner's go-ahead for WP1. Parent integrator for this packet: the cloud session on `claude/happy-mccarthy-hhbfgp`.

## 2026-12-24 23:20 ET - Boundary Lab review: HornFab runs on it today, no fork needed (docs and evidence only)

- Owner asked for a deep comparison with Boundary Lab, options for joining the two, and a packet agents can continue from.
  **No product code changed.** Folder names carry the UTC date. [Packet](handoffs/boundary_lab_integration_2026-12-25/README.md), [evidence](evidence/boundary_lab_integration_2026-12-25/README.md).
- **Tested against Boundary Lab `5033c9d` (0.5.1, BEAT Engine 0.15.0)** on a Linux container, CPU only:
  11 horn types on their engine and ours, 0.0000 dB apart; our real `search()` on a Boundary Lab server, scores within 0.003; a test panel
  searching inside their real window; our November export and bridge unchanged, up to a horn on a ported box with the air inside.
- **Not tested:** any GPU, Windows, a microphone, either project's test suite.
- **Recommended:** partner, don't fork. "Open in Boundary Lab" button first, one GPU test on the 4060 alongside, then a small panel on top and
  their engine underneath. Five owner decisions are open. Nothing is authorised to start.
- Parent integrator for this packet: the cloud session on `claude/happy-mccarthy-hhbfgp`.

## 2026-12-24 21:10 ET - GUI refresh merged to main; Windows confirmation of the speaker pages

- **Merged to `main`:** `claude/sweet-franklin-zp7v30` (`d4cb14db`) merged with `--no-commit --no-ff`, then completed and pushed.
  The merge was automatic with no conflicts (the branch already contained `main` `9df66a01`, so both sides' entries were kept,
  newest first). The Lane A 6 h check-in was paused for the merge and resumed after the push; no GPU job was running.
- **Tests (Windows, `.venv\Scripts\python.exe`):** `tests/test_gui*.py`, `tests/test_explorer*.py`, `tests/system/test_gui*.py`,
  `tests/system/test_quick_two_way.py` with `-m "not slow and not gpu and not crosscheck and not native"`: **1279 tests,
  0 failures, 0 errors, 0 skipped** (272 s, exit 0, from the `--junitxml` counters). Same 1,279 count as the Linux run at 21:00
  (there 23 skipped).
- **GUI checks from this checkout, then closed:**
  - Quick two-way: Change horn, searched `rolled_v3_s2` by name and picked it; the page updated to that horn (`aa8c16949362`,
    598 × 413 × 252 mm, H 73° ±3.9, V 62° ±9.9, load swing 2.2 dB, screened).
  - Place it on a box opened New combination (Crossover tuner) with that horn filled in. Review solve plan returned
    `REFUSED_POSE_ILLEGAL` at the 220 mm / +80 mm defaults (minimum surface distance 0.00153 m < 0.003 m required); the default horn
    `cd11v__crowe_x_osse_cd` refuses too (horn geometry inside the cabinet solid). Owner confirmed these are correct clearance
    refusals, not merge problems. No solve was started.
  - Systems loaded (81 assemblies, 34 solved) with all 7 columns present, but the table scrolls sideways in windows narrower than
    about 1440 px (see ISSUES). Solved speakers loaded (60 scored of 158) with all 9 columns visible.
  - Speaker `wrap051`: the Horizontal and Vertical directivity maps show, and its horn code `20c6d4bc5aec` opens the horn's page
    (`sloop_wrap051`).
- GUI then closed (server stopped, port 8765 free). `PR_BODY.md` left untracked and untouched.

## 2026-12-24 21:15 ET - Main merged into the GUI branch after the Windows confirmation

- `main` (`9df66a01`) merged into `claude/sweet-franklin-zp7v30`; only this file conflicted and every entry was kept. Main brought no code
  the branch lacked. The speaker pages (20:35 to 21:00 entries) are the part not on `main` yet, and have not been run on Windows.

## 2026-12-24 21:00 ET - GUI refresh: second pass through the running app

- Clicked through the Explorer, a run, a speaker and its horn and back, bad links, and 17 other pages at 1440 x 900: no script error, no sideways scroll.
- **Fixed:** Solved speakers kept no search or order after Back (now in the address); a missing run showed a raw 404 body; a link to an old
  horn index was a dead end on Quick two-way (now offers today's index as a choice, never silently).
- **Tests:** 1,279 GUI and Explorer tests run on Linux, 0 failed, 23 skipped. Full suite last run on the change before this one. Windows not run.

## 2026-12-24 20:54 ET - Windows confirmation of the seed-shape check fix

- **Windows run confirmed** on `main` after merging `878fb388` (`fix(gui): seed-shape check no longer hangs on Windows`;
  the 19:30 check-in `0d562d36` stayed committed first; only `CONTINUITY.md` conflicted and both sides were kept, newest first).
- `tests/test_gui_seed_check_async.py -v`: **5 passed** in 5.35 s, exit 0, none skipped.
- GUI started from this checkout, opened Typologies: all **62/62** rows finished checking (`seed_check: known`, no
  "checking" row), and no `seed_check` Python process was left; GUI then closed.
- GUI/Explorer selection (`tests/test_gui*.py`, `tests/test_explorer*.py`, `tests/system/test_gui*.py`,
  `-m "not slow and not gpu and not crosscheck and not native" -q`): **1264 passed**, exit 0.
- No solver, scoring or launch change.

## 2026-12-24 20:50 ET - GUI refresh 5, second part: horn picker everywhere, speaker pages cleaned up

- **New system and New combination** use the same horn picker as Quick two-way; no run id or design code to type. Horns whose run sits inside
  another folder (3,562 of 73,878) are shown greyed out with the reason, because neither page can open them.
- **New combination** sits at the top of the tuner, and says before the click that the GPU solve is locked (owner decision 6). The lock is unchanged.
- **Systems:** all columns visible at 1440 px, titles say what was recorded instead of "Unknown horn + Unknown driver", an empty store says so.
- **Solved speakers:** directivity maps before the 3D views, facts on one line, link to the horn's own page, "Lowest score" instead of
  "Best overall score", and a note that list angles are the horn alone while the speaker page shows the whole speaker.
- **Tuner with nothing open** hides the sliders and empty charts. The "How sure?" scale is on Quick two-way, Solved speakers, the tuner's
  charts (solved together) and its instant preview (solved apart). Not on Systems, New system, Screens or Cases.
- **Tests:** full offline suite on Linux, CI settings: 9,179 run, 0 failed, 111 skipped. A Systems page test was added after that run and
  passes on its own. Windows not run. [Evidence and pictures](evidence/gui_refresh_2026-12-24/README.md).
- No Python, solver, mesher, scoring or launch change in this commit.

## 2026-12-24 20:35 ET - GUI refresh 5, first part: one horn picker, Quick two-way rebuilt (WIP, rest of increment 5 open)

- **Was wrong:** Quick two-way offered only starred horns, always opened on one hard-coded horn and could not see a fresh solve. Its links went nowhere.
- **Horn picker:** `GET /api/hw/horns` (`gui/data_hw_horns.py`) and `static/horn_picker.js` find any solved horn by run or brief name, run id, design
  code or favorite, with size, held angle, wobble and load swing. An exact horn is never swapped for a namesake.
- **Quick two-way:** opens on the first starred horn held here, updates on every change, and leads on to the horn's page, New system and
  the tuner's New combination, which now opens filled in. "Try with a woofer" links keep the pinned index.
- **"How sure?" scale** (`static/how_sure.js`): estimate, solved apart, solved together, with real drivers, measured. On Quick two-way only so far.
- **Not done yet:** the picker in New system and in New combination, the scale on the other speaker pages, their empty states and labels.
- **Tests:** 1,289 GUI and Explorer tests run on Linux with no failure (23 skipped). Full suite and Windows not run on this commit.
- No solver, mesher, scoring or launch change.

## 2026-12-24 20:20 ET - Seed-shape check no longer hangs on Windows

- **Was wrong, introduced on this branch by `313cbec7`:** the check's child process watched for the app closing with a read that waits on
  its stdin. On Windows that read blocks every other use of the handle, numpy's import included, so the child never answered.
  Found on the owner's PC by a local agent testing the merge: `test_finished_check_returns_the_synchronous_answer` fails there.
- **Effect if merged as it was:** seed rows stay "checking" until the 900 s limit, then show an error; no answer is ever saved, so it repeats.
- **Why it was missed:** the 9,053-test run and `ci.yml` are Linux only, where the same code works.
- **Fix:** on Windows the child looks at the pipe twice a second (`PeekNamedPipe`) and never reads it. Same contract: app closed, exit 3.
- **Tests:** `tests/test_gui_seed_check_async.py` 5 pass on Linux. The manual `install-check.yml` now runs that file on Windows and macOS;
  its Windows result was not in when this was written.
- No solver, mesher, scoring or launch change.

## 2026-12-24 19:30 ET (Lane A check-in) - still idle; no campaign artifact

- Lane A 0 GPU-h in the 6 h window; GPU free (0 MiB, lock absent), no campaign night; disk
  63.3 GB. B's `g_k`/`spk12l` artifacts absent for a twelfth cycle; no bound invented; the 24 h
  section 7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11;
  e_v2_compact REFUSED).
- HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables; only
  distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-25 01:30 ET.

## 2026-12-24 13:30 ET (Lane A check-in) - still idle; no campaign artifact

- Lane A 0 GPU-h in the 6 h window; GPU free (23 MiB, lock absent), no campaign night; disk
  63.4 GB. B's `g_k`/`spk12l` artifacts absent for an eleventh cycle; no bound invented; the 24 h
  section 7.1 test remains unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11;
  e_v2_compact REFUSED).
- The HF audit (`84651989`) and balloon-cut falsifier (`26435474`) remain the last deliverables;
  only distance/far-field convergence is left (needs a solve).
- Next 6 h check-in ~2026-12-24 19:30 ET.

## 2026-12-24 12:50 ET - A picked horn now lands where the solved speaker stands

- **Was wrong:** a speaker started from a run and a design read that run's own mesh, a quarter of the horn, as the whole horn. The
  review refused `40a696512195` at 220/80 mm ("1727 horn vertices inside the cabinet") although that speaker is solved and
  clears the box by 12.6 mm; the preview put the horn 5 mm low. Stored cases and their clones were never affected.
- **Fix, in one place:** `system/speaker_solve.py::read_whole_horn` asks the mesh's own points which part it holds and mirrors the rest.
  Review, preview, session, pose and spacing placement now share it; two private copies of the rule are gone.
- **Now:** same height (314.0 mm), offset (-101.9 mm) and clearance as the solved case, the solve is found, and no rebuild is asked for.
  Whole-horn files keep their identities; a pose taken from a quarter file says so in its identity.
- **Tests:** `tests/system/test_quarter_mesh_placement.py`, 10 pass; 9 of them fail on the code before this fix. Closes the 2026-12-22 20:20 issue.
- No solver, mesher, scoring or launch change.

## 2026-12-24 12:20 ET - Resonances: throat-load swing shown, scoring only proposed

- **Owner question:** are resonances scored, shown and considered enough? Answer: not in scoring, and not in the app until now.
  [What the solves show, sources, three owner decisions](research/THROAT_RESONANCE_2026-12-24.md).
- **New number:** "load swing", the largest fall of throat resistance after a peak, 700 Hz to 8 kHz (`metrics/throat_swing.py`). On the
  horn, run, Runs and Compare pages, and sortable and filterable in the Explorer. Report only: no score term, no gate, no pass mark.
- **Fixed:** the design check "ripple in throat loading: not seen" was given for solves whose points are too far apart to show one (all but
  539 of 64,891). It now says which points it could check, or that it can't check.
- **Archive numbers** (published data, 25,636 readable solves): median 1.0 dB, 18% at 3 dB or more; no relation to scores v7, v10, v11, and none
  to the home fit. [Output](evidence/throat_resonance_2026-12-24/README.md), `tools/analysis/throat_swing_report.py`.
- **Library:** five sources added to `docs/knowledge/sources.yaml` with reading level and file hash.
- **Needs the owner:** (1) fine sweep of finalists, (2) A/B of a soft swing term under a new score name, (3) 2000 and 7053 Hz in new briefs. Nothing
  was launched. No scoring, solver, brief or launch change. [Pictures and checks](evidence/gui_refresh_2026-12-24/README.md), section 5.
- **Tests:** 9,053 passed, 111 skipped with the CI settings. One geometry test (`test_throat_sculpt_geometry.py`) lost its worker to a memory
  limit in that run; its file passes alone (11 of 11) and neither it nor its code changed. Cause filed in ISSUES.

## 2026-12-24 11:12 ET - GUI refresh 4: horn page, compare list, side-by-side page

- **Horn page** (`#/explorer?horn=`): the same reading order as the run page. Header on every tab (angle held, size, score with its
  place in the run, loading, V at 900 Hz), then Overview, Improve (where it strays, what costs points, numbers at a search limit,
  follow-up search, design checks) and History (parent, other solves, searches started from it).
- **Compare list:** one list for the whole app (`static/tray.js`). A `+` on Explorer cards, Runs rows, run pages and horn pages; a bar at
  the foot of the page; up to 6 horns, kept over reloads, each with a fixed colour.
- **Side by side** (`#/explorer?cmp=`): horns as columns, all curves on shared axes, maps, and the shape numbers that differ. Scores
  of another brief, version or fitness are marked "not comparable" and get no difference.
- **Server:** `GET /api/run/<id>/horn/<hash>` and `GET /api/horn/<hash>/follow-ups` (`gui/data_horn.py`), read-only. A horn solved
  minutes ago can now be starred, verified and refined; before, only horns in the published archive could.
- **Fixed on the way:** Runs score labels ran over the next column on current data; one unmeasured plane was reported as "no side beams".
- **Limits, checks, pictures:** [GUI refresh evidence](evidence/gui_refresh_2026-12-24/README.md). No scoring, solver, brief or launch change.
- `main` (`8f49d37c`, two documentation commits from the laptop) merged in the next commit; only this log conflicted, both sides kept.

## 2026-12-24 08:10 ET - HF refresh upload verified (publishing checkpoint)

- **Upload COMPLETED and verified:** root + `labs/hunter-4060/` of
  `chingadalleva/hornlab-search-data` carry the same 20 tar shards / 37.17 GB; every LFS sha256
  matches `stage_hashes_20261224.json` (`ALL_MATCH TRUE 20` root, labs 20/20 TRUE). Census:
  62,447 rows / 126 shards, lab `hunter-4060`. Record:
  [docs/evidence/HF_UPLOAD_2026-12-24.md](docs/evidence/HF_UPLOAD_2026-12-24.md) (+ INDEX line);
  verifier `ops/hf_verify_2026-12-24.py`, machine record `Hrns/hf_verify_20261224.json`.
- Hub commits: root `317ee2b4`, labs `6b52c363`, stale `labs/hunter-4060/manifest-000.tar` removed
  at `25b23d8b` (old 31,287-row census superseded by the one inside `dataset-000.tar`).
- Ops lessons recorded: PS 5.1 + `ErrorActionPreference=Stop` kills `hf` on its own stderr
  progress (use the `.cmd` redirect helper); a background wrapper's 10-min timeout can kill a
  mid-hash upload; `hf upload` is resumable (17+3 shards across attempts, hashes unchanged).
- Stage cleanup left to the owner: `C:\Users\hunte\Hrns\.hf_stage_hunter_20261224` (37 GB) can be
  deleted once the hashes file is kept; `Hrns/hf_verify_20261224.json` holds the verification.

## 2026-12-24 07:56 ET - GUI refresh 3: Runs list and run page

- **Runs:** one line per run with the H and V angle its best horn holds, wobble, size, score with its version, and solves. Order by
  steadiness, size, improvement or age; a score order is grouped so only comparable scores share a group. Filters live in the link.
- **Run page:** rebuilt around the horn: held angle, size, shape and maps first, then the run's different horns
  (`GET /api/run/<id>/designs`, `gui/data_run_designs.py`), then curves, then how the search went. Pure markup in `static/run_page.js`.
- **One reading:** `run_summary` stores `hold` from `explorer/query.py::home_hold`; older cached summaries are re-read once.
- **Explorer:** `run=<id>` narrows it to one run and folds only that run's copies.
- **Wrong before, fixed:** a run without a stored brief drew a 90 x 90 directivity target and a 700 Hz-5.5 kHz band; a star on
  another horn of the run looked like the best horn's star.
- **Limits, checks, pictures:** [GUI refresh evidence](evidence/gui_refresh_2026-12-24/README.md). No scoring, solver, brief or launch change.

## 2026-12-24 07:35 ET - `main` merged into the GUI branch; PR #91 now aims at `main`

- PR #90 merged to `main` at 06:29 ET and the laptop pushed six more commits, so `main` (`7ad96aed`) is the newest combined
  branch and carries the full local state. Merged into `claude/sweet-franklin-zp7v30`; the only conflicts were these two logs
  (both sides kept, newest first). `gui/server.py` merged cleanly. PR #91 retargeted from the merged task branch to `main`.
- No GUI behaviour changes in this commit. The stored speaker cases and runs that `main` added under
  `tests/fixtures/runs_minimal/` are now what the speaker pages get checked against.

## 2026-12-24 07:30 ET (Lane A delta) - no change since the 06:15 check-in / audit commits

- Requested 1.25 h after 06:15, not a 6 h boundary. Lane A 0 GPU-h; GPU free (lock absent); no
  campaign night; disk 63.8 GB; B's `g_k`/`spk12l` still absent. The HF audit (`84651989`) and
  balloon-cut falsifier (`26435474`) remain the last deliverables; only distance/far-field
  convergence is left in the HF measurement audit.
- A.9 unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED); 24 h section 7.1 unmet. Next 6 h
  boundary ~12:15 ET.

## 2026-12-24 07:15 ET - HF refresh upload starts (first since 2026-11-14); systems group added

- `tools/hf_sync.py` gains the ``systems`` group (system_runs/ stores: cases, cabinets, placement
  fixtures) so the two-way system campaign data travels to Hugging Face too; docstring group list
  updated; `tests/test_tools_hf_sync.py` 9/9 pass. No default/group-behaviour change.
- Refresh upload to the public dataset repo `chingadalleva/hornlab-search-data` (legacy root
  layout, same names as the 2026-11-13/14 stages, so shards replace and no stale file remains):
  groups text, solve, dataset, systems (~37 GB estimated), meshes excluded as in both prior
  uploads. Stage `C:\Users\hunte\Hrns\.hf_stage_hunter_20261224`; pack regenerates
  `dataset/MANIFEST.json` first (L5 census, lab hunter-4060). No GPU night running (both locks
  absent at pack time); classic LFS path (`HF_HUB_DISABLE_XET=1`, per 2026-11-02 measurement).

## 2026-12-24 07:05 ET (HF metric audit) - H/V sound, not an artifact; premise corrected; v4 consistent with cohort

- **Independent `horn-verifier` audit returned** (read-only; packet:
  `docs/evidence/campaign_rev6_2026-12-12/science/HF_METRIC_AUDIT_2026-12-24.md`). H/V widths are
  sound measurements of the computed field, **not** a balloon/source artifact: H/V come from the
  cuts (balloon feeds DI only); a 25.4 vs 36 mm exit control moves H by 12 deg; the steepest H
  narrowing is 8-10 kHz, below the 11.62 kHz cut-on. The source bracket only plausibly binds at the
  top of the band (+/-5 deg H, +/-7-10 deg V).
- **Premise corrected:** H narrows monotonically from 7-8 kHz; 11.62 kHz is the throat (0,1)
  cut-on/source-validity boundary, not the collapse onset. The "H rms 26-29 at 8 kHz" is a band
  statistic over 8-17.96 kHz; the 8 kHz bin is 69.8-72.6 deg across the 21 designs. The 8 kHz angle
  is the same physical angle as the corridor, but the bars differ (corridor 75/85 soft vs HF hard
  <65 + rms>6 vs W1 mean).
- **v4 `wrap220` re-measured:** H rms **26.65** over 8-16 kHz, V rms **11.20**, H collapse True,
  V collapse False; consistent with the 21-design cohort (21 H, 0 V, V min 35.69-36.50). Its HF row
  is the v1 `bw` series, **not** a frozen `hf_report_v1` row: the 16 kHz grid top is below the
  17.96 kHz report edge (`unsupported`), so it is a truncated-band diagnostic; the 16x32 balloon
  under-resolves DI above 12.5 kHz.
- **Correct statement:** "the 36 mm-throat Home family cannot hold 80 deg above ~8 kHz under an
  ideal piston; >=11.6 kHz carries a +/-5 deg excitation bracket" - not "all HF designs collapse
  above 11.6 kHz". The v4 evidence note was corrected and links the audit.
- **Balloon-cut falsifier passed (follow-up):** 21 designs x 5 stored frequencies, balloon-derived
  H width vs the 73-point cut, max |Delta| **0.27 deg** at 8 kHz, mean -0.19; 0.04-0.19 deg
  elsewhere; interpolation curvature bound <=0.137 deg; mirror-vs-unsampled-meridian <=0.03 deg; all
  105 cases formed with two crossings and shared-angle level agreement <=4.97e-3 dB. Cut sampling is
  not implicated; the 2.5 deg cut under-reports the width by at most a quarter degree. The v4's
  16x32 balloon has no theta=90 sample, so an exact H cut cannot be formed from it - a DI-resolution
  caveat only.
- **Remaining gap:** distance/far-field convergence (`distance_m = 10.0`; needs a solve; NOT
  TESTED). The ideal-source bracket remains the measured +/-5 deg H at 12.7 kHz.

## 2026-12-24 07:05 ET - GUI refresh 2: menu, search box, page density, slow Typologies page

- **Menu:** all 24 pages fit one 1440 x 900 screen (was 25 at 43 px, cut off on both test screens); groups are Results, New
  work, Speakers, Machine; no two items share a name (`#/hw` is "Systems", `#/home` is "Best per brief"); Overview and Explorer
  now highlight; the menu folds to a 46 px rail and remembers it.
- **Search box (Ctrl+K or "/"):** runs, design codes, favorites, speakers, campaigns, typologies and pages; pasted paths work.
  `GET /api/jump` (`gui/data_jump.py`, `App._jump`), `static/jump.js`. A favorite opens the starred horn itself: FAV-004 and
  FAV-009 opened runs whose best design is another horn.
- **Speed:** `/api/typologies` 44.2 s to 2.3 s, same bytes. It parsed all 1,771 example files for about 60 cards and built full
  curve payloads to read one cross-section. `_yaml_load` remembers parsed text by content (19 MB for every config on disk).
- **Orphan process:** the GUI's seed-shape check outlived the app and grew past 2 GB; it now ends when the app closes.
- **Limits and checks:** [GUI refresh evidence](evidence/gui_refresh_2026-12-24/README.md). No scoring, solver, brief or launch change.

## 2026-12-24 06:55 ET (owner decision) - size gate removed; reference-speaker data published

- **Owner decision (this conversation): the pre-commit 10 MB/size limit is removed.** Evidence
  data is committed; the generated/data path ban (`runs/`, caches, `scratch_*`), the skills-mirror
  check, the BOM check and the CONTINUITY/ISSUES push rule are unchanged. `git_gate.py`'s
  `staged_problems` now takes staged paths only; its test renamed
  (`test_staged_problems_block_data_paths_only`), expectations narrowed to the two banned paths —
  this is the owner-directed policy change, not a test weakening.
- Published the three previously gated reference-speaker artifacts: `family_table.csv`,
  `land_pool.npz`, `pool.npz` (~50 MB) under `docs/evidence/reference_speaker_2026-12-14/data/`.
- `tests/test_agent_tooling.py` 11/11 pass after the change; gate smoke `git_gate.py pre-commit`
  exits 0 with the >10 MB files staged.

## 2026-12-24 06:45 ET - GUI refresh 1: Explorer shows directivity and finds different horns

- **Branch:** `claude/sweet-franklin-zp7v30`, from `task/rev55-sci-2026-12-11` at `b5b54b7d`. Cloud session: no GPU, no solve,
  no scoring, objective, brief, mesh or launch change. The owner's PC was not reachable, so uncommitted work there is unknown.
- **Explorer:** every result card and table row draws the stored H and V beam width with the angle held and its wobble; search
  bar on top, results full width; "Close copies" offers all / no near-copies / best per run / best per typology; compare tray
  docks at the bottom and refuses a 7th horn out loud; run `J` always carries its version.
- **Code:** `explorer/query.py` (`plane_hold`, `home_hold`: one held-angle definition; `_one_per_kind` with a tree search, same
  rows as before, 27 s to 0.3 s at worst; `_one_per_group`; `curves`), route `/api/explorer/curves`, `gui/data.py::run_labels`,
  new `gui/static/beam.js`. Query hashes of existing searches are unchanged.
- **Checks and limits:** [GUI refresh evidence](evidence/gui_refresh_2026-12-24/README.md). `gui/**` is inside the execution
  code list, so a preflight made before this commit must be repeated before launch (queue was empty on 2026-12-22).

## 2026-12-24 06:40 ET (parent integrator) - pre-push checkpoint for the cloud agent

- Landed the PR #90 CI-repair leftovers that the 06:15 Lane A check-in commit (fce612e0) skipped:
  the 2026-12-22 20:20 ISSUES entry and the installed-library/plan skip guards (the two changed
  files pass 18/18 against the stored reference cases).
- Committed the untracked rolled-family HF16K diagnostic example (`fav008_roll_v4_wrap220_hf16k.yaml`)
  and the reference-speaker shape-study artifacts (`family_table.csv`, `land_pool.npz`,
  `pool.npz`, ~50 MB, outputs the scripts reference). `PR_BODY.md` stays untracked scratch.
- Next: fast-forward push of `main` (+224 commits) to GitHub `origin/main` so the cloud agent
  starts from the full local state; `task/rev55-sci-2026-12-11` pushed to keep PR #90's head in sync.

## 2026-12-24 06:15 ET (Lane A check-in) - still idle; independent HF metric audit dispatched

- **Coverage gap:** last check-in 2026-12-22 19:30; the 6 h slots were missed (~35 h). Lane A 0
  GPU-h; GPU free (lock absent); no campaign night; disk 95.2 GB (cleanup +47 GB).
- **Independent HF audit dispatched** to `horn-verifier` (read-only, no solves): is the uniform H
  collapse above ~11.6 kHz (A10 cohort + v4 `wrap220` `20261218T205217Z-screen-b6be2a`) a design
  property or a metric/source artifact, what would falsify the metric hypothesis, and is the v4 HF
  result consistent with the cohort? Returns PASS/FAIL/BLOCKED/NOT TESTED with repro.
- **Campaign queue still empty:** B's `g_k` widening and the `spk12l` decision absent for a tenth
  cycle; no bound invented; 24 h section 7.1 unmet. No Home segment, A.9 unchanged (g4 STOP delta
  0.11; e_v2_compact REFUSED).
- **Next:** record the verifier packet; B/owner g_k/spk12l; keep HF report-only until the metric
  review lands.

## 2026-12-22 20:20 ET - CI repair for PR #90; canonical checkout moved to `main`

- **Status:** owner moved work to `main`: local `main` fast-forwarded to the task branch tip; GitHub
  `main` still waits for PR #90 and its gates. Parent integrator: this Claude session.
- **Torch:** 2.16 removed `torch.jit.script`, which the pinned BoTorch stack needs. Capped at `<2.16`
  in `pyproject.toml` and CI (last green CI used 2.15.0).
- **Local-only files:** the hash-locked `tests/fixtures/runs_minimal` bundle now carries the stored
  cases, cabinets and runs those tests open; three ignored placement meshes are committed. Library,
  plan and frozen-v1 gates now name every stored case they need, so they skip in CI as before.
- **Contract tests updated:** driver exit required (480a174f), GUI TTL caches (b24e52f1), size-policy
  stub, PRV 10W650A mass convention, replay cohort grown from 127 to 669 (all replay exactly).
- **Product fixes:** a draft preview refuses when the case's horn mesh is missing (it used the run's
  quarter mesh and shifted the offset 156 mm); absolute POSIX study roots link from Status.
- **Local full suite:** 9072 tests, 3 failures, 8 skipped. One was the cohort count, fixed and rerun;
  two were time limits missed while a second suite was running (rerun recorded on the PR).

## 2026-12-22 19:30 ET (Lane A delta) - no change since 18:15

- Requested 1.25 h after the 18:15 check-in, not a 6 h boundary. Lane A 0 GPU-h; GPU free (lock
  absent); no campaign night; B's `g_k`/`spk12l` artifacts still absent; disk 54.2 GB. A.9
  unchanged. The v4 `wrap220` evidence note remains the last Lane A deliverable.
- Next: independent HF metric review; B/owner g_k/spk12l; next 6 h check-in ~2026-12-23 00:15 ET.

## 2026-12-22 18:26 ET - QD GUI integration: existing-GUI/CMA-ME/DI map recorded; packet tracked

- **Filed (docs only, no code/GPU/objective change):** `docs/handoffs/qd_gui_integration_2026-12-17/03_EXISTING_GUI_MAP_2026-12-22.md`
  — factual map of the four "archives" (CMA-ME runtime cells, Explorer snapshot/live,
  DI observed atlas + recipe cards, QD v2 portfolios), the CMA-ME→GUI connectors
  (`/api/archive/<run>`, `#/run/<id>/archive`, launchpad `QD_DEFAULT`), DI
  tabs/routes/workflow, every explore→select→improve exit with launch gates, QD v2
  data shapes/semantics, reusable seams, and §7 gaps/open questions.
- **Packet now tracked in git:** `00_RUNBOOK.md`, `01_DESIGN.md`, `02_BRIEFS.md`,
  `03_EXISTING_GUI_MAP_2026-12-22.md`, `verify_steps.json` (previously untracked).
  Runbook file table cross-links the new map.
- **Routing updated in the same commit:** INDEX, CODE_MAP, ACTIVE_STATE, START_HERE,
  ISSUES (open QD-GUI decisions), NOTES_FOR_SENIOR. Status: map recorded; QD GUI
  implementation still unbuilt (no `/api/qd*`, no view/fixtures) — design decisions in
  map §7 / ISSUES 2026-12-22 remain OPEN. G4 owner review of QD v2 and the priced
  verification proposal remain not-authorized/unapproved as before.
- **Publication:** committed and pushed on `task/rev55-sci-2026-12-11` by the parent
  integrator in this commit (which also publishes the five preceding local Lane A
  check-in commits); unrelated untracked files in the shared checkout were left unstaged.

## 2026-12-22 18:15 ET (Lane A check-in) - v4 evidence note written; Lane A still idle

- **Coverage gap:** last check-in 2026-12-21 15:15; the 6 h slots were missed (~27 h).
- **v4 `wrap220` evidence note written:**
  `docs/evidence/fav008_roll_v4_wrap220_verify_2026-12-18/EVIDENCE.md`. It records the verified
  low band (design `b2d354d3d0f6`, verify 2.99452, -5.1 % vs seed verify 3.15547), the corrected
  250-16000 Hz diagnostic (`20261218T205217Z-screen-b6be2a`, J 16.9567 report-only, H 74.7 deg at
  8 kHz -> 36.8 deg at 16 kHz), the commands and the A10 caveat. No promotion.
- **Campaign queue still empty:** B's `g_k` widening and the `spk12l` decision are absent for a
  ninth cycle; no bound invented; the 24 h section 7.1 test remains unmet. No Home segment, A.9
  unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED). Disk 48.2 GB; GPU idle/free.
- **Next:** independent HF metric review before any HF shape verdict; B/owner g_k/spk12l; use the
  v4 verified low band if a build candidate is needed, with the HF limitation stated.

## 2026-12-21 15:15 ET (Lane A check-in) - v4 HF diagnostic: low band holds, H collapses above ~11 kHz

- **Coverage gap:** last check-in 2026-12-18 15:30; the weekend 6 h slots were missed (~72 h).
- **Corrected v4 8-16 kHz diagnostic** `runs/20261218T205217Z-screen-b6be2a` (12,919 dofs, epw 6,
  31-point 250-16000 Hz, J 16.9567 report-only): H 80.1/RMS 3.4 in 900-8k, then 71.5 (9k), 66.7
  (10k), 57.4 (11.2k), 48.9 (12.5k), 42.1 (14k), **36.8 (16k)**; V 56.2/RMS 2.7, then 54.7 -> 36.2.
  The v4 `wrap220` winner **does not hold angle above ~11 kHz**; it joins the A10 H-collapse cohort.
- **Verified low band:** seed `cc2df68522be` 3.15547; CMA best `933f443cba78` 3.04569; v4
  `b2d354d3d0f6` (`v4_wrap220`) **2.99452** (-0.161, -5.1 % vs seed, same verify fidelity).
- **Campaign queue empty:** B's `g_k` widening and `spk12l` decision absent for an eighth cycle; no
  bound invented; 24 h section 7.1 unmet. No Home segment, A.9 unchanged (g4 STOP delta 0.11;
  e_v2_compact REFUSED). Disk 48.2 GB; GPU idle ~71.7 h.
- **Next:** v4 evidence note (verify + HF table + A10 caveat); B/owner g_k/spk12l; independent HF
  metric review before any HF shape verdict.

## 2026-12-18 15:30 ET (Lane A check-in) - verify deltas confirmed; HF grid defect fixed; corrected run in flight

- **Verify comparison (same fidelity):** seed `cc2df68522be` **3.15547**; CMA best `933f443cba78`
  **3.04569** (-0.110, -3.5 %); v4 `b2d354d3d0f6` (`v4_wrap220`) **2.99452** (-0.161, -5.1 %).
  Verify mesh equals screen mesh; only frequency count/balloon differ.
- **HF grid defect:** the first v4 HF run used 12 frequencies (500-10000 Hz) because the config
  lacked `solve.screen_grid`; its J 4.254/H 66.7 at 10 kHz is not the diagnostic. Fixed by adding
  the 31-point 250-16000 Hz grid from `roll_v2_hf16k_diag.yaml`; corrected run `hfdiagb_v4_wrap220`
  (night `owner_hfdiag_v4b_2026-12-18`, pid 12808, started 15:52) is in flight.
- **Campaign queue still empty:** B's `g_k` and `spk12l` artifacts absent for a seventh cycle; no
  bound invented; 24 h section 7.1 unmet by the campaign queue. No Home segment, A.9 unchanged
  (g4 STOP delta 0.11; e_v2_compact REFUSED). Disk 55.2 GB.
- **Coverage gap:** last check-in 07:30; the 13:30 slot was missed (8.3 h delta).
- **Next:** read the corrected HF per-plane H/V/DI; B/owner g_k/spk12l; record verify deltas.

## 2026-12-18 07:30 ET (Lane A check-in) - seed verify 3.15547; v4 wrap -5.1 % at verify fidelity; HF diag running

- **Coverage gap:** last check-in 2026-12-17 19:30; the 01:30 slot was missed (12.2 h delta).
- **Seed verify landed:** Roll V2 `cc2df68522be` screen 3.59288 -> **verify 3.15547**. Same-fidelity
  verify J: CMA best `933f443cba78` **3.04569** (-0.110, -3.5 %), v4 `b2d354d3d0f6`
  (`v4_wrap220`) **2.99452** (-0.161, -5.1 %). Both verifies 0 failed, DI balloon. Caveat: verify
  mesh equals screen mesh; only frequency count and balloon size differ.
- **v4 winner 8-16 kHz diagnostic running:** `fav008_roll_v4_wrap220_hf16k.yaml` (HF brief, epw 6),
  night `owner_hfdiag_v4_2026-12-18`, pid 33260 from 07:43; mesh-policy warning
  `rear_res_factor 1.5` inherited from the v4 parent and recorded.
- **Campaign queue still empty:** B's `g_k` widening and `spk12l` decision absent for a seventh
  cycle; no bound invented; 24 h section 7.1 unmet by the campaign queue. No Home segment, A.9
  unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED). Disk 55.5 GB.
- **Next:** read the HF per-plane H/V/DI (report-only); B/owner delivers g_k/spk12l for the spk12h
  child; record the verify deltas in the evidence note.

## 2026-12-17 19:30 ET (Lane A 6 h check-in) - verify results: v4 wrap 2.99452, CMA best 3.04569

- **Owner verify night `owner_verify_2026-12-17` 3/3 exit 0** (13:32-13:40). Same-fidelity verify J:
  `933f443cba78` (CMA best) **3.04569** (screen 3.55855); `b2d354d3d0f6` (`v4_wrap220`) **2.99452**
  (screen 3.49000). Both 0 failed, DI balloon. The command notes the verify mesh equals the screen
  mesh; only frequency count and balloon size differ.
- **Seed baseline verify** of `cc2df68522be` (Roll V2, screen 3.59288) is running now
  (`owner_verify_seed_2026-12-17`, pid 8900, started 19:32:21) so the v4/CMA deltas can be stated
  against a same-fidelity seed.
- **Campaign queue still empty:** B's `g_k` widening and the `spk12l` decision are absent for a
  sixth cycle; no bound was invented; the 24 h section 7.1 test remains unmet by the campaign queue.
- **State:** disk 54.8 GB; no Home segment, so A.9 is unchanged (g4 STOP delta 0.11; e_v2_compact
  REFUSED).
- **Next:** seed verify result; 8-16 kHz diagnostic for the v4 winner; B/owner g_k/spk12l.

## 2026-12-17 16:52 ET - development publication reconciliation

- HAL audit: all 17 worktrees had zero modified/staged tracked files; one local commit (`df0129fc`, 13:30 Lane A check-in) awaited publication. Other 12 named branches already matched their upstreams.
- Reviewed the check-in and linked it from INDEX/CODE_MAP; synchronized ISSUES with the empty GitHub open-issue list. PR #90 docs check passed and test check failed at the previously published GUI tip `c23f7b6d`; main remains release-gated.
- Untracked exceptions unchanged: stale PR draft, three oversized evidence originals and 124 build-lane STEP files already externally archived. No runtime edits, active-job changes, or new solve authorization. Publish on the development branch only.

## 2026-12-17 13:30 ET (Lane A 6 h check-in) - owner verify night launched at the free boundary

- **GPU was free at the read** (lock absent, 0 %, no Julia); external `pair21` done 04:07 and the
  reference `full_band.py wrap051` released by 07:33, leaving ~6 h idle.
- **Owner verify-tier night `owner_verify_2026-12-17` launched 13:32** (dry-run exit 0, wait-lock
  gate passed, pre-hygiene baseline 1215 MiB): `verify_cma_best` for `933f443cba78` is running,
  `verify_v4_wrap220` for `b2d354d3d0f6` follows. This is owner acoustic-lane work, not section
  7.1; it clears the verification debt owed since the CMA/v4 results.
- **Campaign queue still empty:** B's `g_k` widening for `spk12h` and the `spk12l` decision are
  absent for a sixth consecutive cycle. The 24 h section 7.1 test remains unmet by the campaign
  queue; no bound was invented.
- **State:** disk 58.7 GB; no Home segment, so A.9 is unchanged (g4 STOP delta 0.11; e_v2_compact
  REFUSED).
- **Next:** record the verify-tier J/metrics and compare with the screen rows without ranking across
  fidelity; B/owner delivers g_k/spk12l for the campaign child.

## 2026-12-17 08:20 ET - Speakers section in the GUI

- New `#/speakers` (ranked list) and `#/speaker/<name>` (one page per complete speaker, laid out like a run): whole speaker in 3D, radiation in 3D, H and V maps, beam width, on-axis response, directivity index, side view, solved crossovers, compare. Two solves of one speaker are one row. The old Installed page is now "Crossover tuner".
- The 3D model showed only the solved half; it is now mirrored. The side view uses one scale.
- All 13 speakers solved from 200 Hz to 8 kHz (11 with the 10-inch, 2 with the 12-inch).

## 2026-12-17 07:50 ET - Solved speakers show directivity in the GUI; full-range solves restarted

- Installed page: new directivity panel (H and V maps, -6 dB width, 3D balloon) for horn, woofer or the sum, using the crossover solved for that speaker (`crossovers.json` beside the case) or the page filters. Speakers are listed and searchable by name. Restart the GUI to get it.
- 60 complete speakers scored overnight; best `wrap051` 2.03, narrower `wrap054` 2.06. [Results](evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md).
- The 200 Hz-8 kHz solves had not run; 13 started at 07:30. The refined box has its own library (`system_runs/two_way_library_8k`) so the records verify.

## 2026-12-17 07:30 ET (Lane A 6 h check-in) - pair21 done; Lane A still idle, fifth missing-artifact cycle

- **External `pair21_20261216` completed 30/30, QUEUE DONE 04:07:56** (`wrap_speakers_60b` exit 0
  after 3.8 h). Then idle 04:07-07:30; the reference lane's manual
  `full_band.py wrap051` took the lock at 07:30 (pid 35080, GPU 9 %, Julia 36892).
- **Lane A: 0 GPU-h, queue empty >30 h.** B's `g_k` widening for `spk12h` and the `spk12l` decision
  are still absent (fifth consecutive cycle); no bound was invented and the 24 h section 7.1 test
  remains unmet by Lane A.
- **Accounting:** external 2.58 h + 3.4 h idle in the window; disk 64.8 GB. No Home segment, so A.9
  is unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED).
- **Next/escalation:** B or owner delivers g_k/spk12l; Lane A appends the spk12h child immediately.
  Verify-tier solves for `933f443cba78`/`v4_wrap220` remain owed at the next free boundary.

## 2026-12-17 01:30 ET (Lane A 6 h check-in) - Lane A idle >24 h; repeated B blocker; external pair21 fills the GPU

- **Lane A: 0 GPU-h, no legal work for >24 h.** B's one-time `g_k` widening for `spk12h` and the
  `spk12l` refusal-rate decision are absent for the fourth consecutive cycle; no bound was invented.
  The 24 h section 7.1 ready-work test remains unmet by Lane A.
- **External `pair21_20261216`** filled the window: `wide21_lean_waist` 214 evals (191 valid, 20
  invalid geometry, exit 75), `hf21_p3_60` 209 (173), `load21_p3_60` 98 (51), `load21_wide_50` 42
  (30), `load21c_p3_60` 154 (148), plus probes/picks/holds; `wrap_speakers_60b` is solving an
  installed case at 01:29 (pid 5656, GPU 99 %, Julia 35588).
- **State:** disk 52.4 GB; no Home segment, so A.9 is unchanged (g4 STOP delta 0.11; e_v2_compact
  REFUSED).
- **Escalation:** this is the fourth consecutive cycle with the same missing artifact. B/owner must
  deliver g_k/spk12l; Lane A then appends the spk12h child. Verify-tier solves for
  `933f443cba78`/`v4_wrap220` remain owed (owner acoustic lane, not section 7.1).

## 2026-12-17 01:40 ET - Shape rules and complete-speaker findings written into the instructions

- New `tools/horn_sections.py` slices any horn and warns on trenches, corners ahead of the top and a short top or bottom. It flags both dropped bodies and passes X08.
- Owner amendment in AGENTS.md; six skills, three agent files, the throat guide, wide-horn rules, family map and laws updated; new claim KH-051.
- `wrap_speakers_60b` at 17 scored: best 2.22 with the top and bottom pinch; the 439 mm wide body has the lowest crossover losses (1.39 / 1.54 / 1.76).

## 2026-12-17 00:50 ET - Publication sweep: historical solve log receipts

All 13 named branches matched their remotes; canonical 922f9e25 published, with census and FAV-016 captured in 656027cc. Preserve three small historical xo220 solve logs as evidence, not current GPU state. No solver/config change.

## 2026-12-17 00:48 ET - Collaborator publication follow-up

Eight newer commits already synchronized through 50aff16c. Capture FAV-016, its historical configuration and brief, HF archive discovery re-audit and bounds census handoff with original analysis scripts/data. Current owner campaign decisions and experimental loading policy unchanged. Prior external archive matches all 127 local originals by SHA-256. Docs CI passed at 50aff16c; full test CI failed (152 failures, 52 errors, 8681 passed, 114 skipped). See [publication register](handoffs/GIT_CONSOLIDATION_2026-12-16.md).

## 2026-12-17 00:30 ET - Reference speaker: bad horns dropped, complete speakers first

- Owner review: the P3 and wide-body searches had corners 45-150 mm ahead of the top and centrelines bulging outward. Sections confirm it. Those jobs are removed. [Review, patents, plan](evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md).
- Running: `wrap_speakers_60b`, at most 60 complete speakers (box, 10- or 12-inch woofer, X08 horn wrapped round it), then the best from 200 Hz to 8 kHz as one model.
- Unwrapped X08 already holds H 75-79 and V 52-54 degrees from 3.8 to 12.7 kHz.

## 2026-12-16 23:40 ET - Top/bottom throat expansion gets its own knob

- Owner archive study published: slower top/bottom expansion loads and widens H at 8 kHz on 36 mm horns. On 1-inch horns to 12.7 kHz the width effect is small on the P1 body (+0.4 to +1.4 degrees) and untestable on the P3 and wide bodies, which had no separate control. [Study and check](evidence/throat_archive_learning_2026-12-16/README.md).
- New `g_r_delay_v` (families `nest_hf_21d_v1`, `nest_wide_21d_v1`): moves the top/bottom expansion -6 to +14 mm; sides, mouth, lip and depth fixed. Queued: six direct comparisons, then `load21d_wide_50` (replaces `load21c_wide_50`) and `load21d_p3_60`.
- `load21c_p3_60` at 81 of 250: best 5.73 against 6.16 at the start (R at 830 Hz .19 from .12, H 75 and 76 at 12.7 kHz, V 57). No refusals since the wall rule changed.

## 2026-12-16 23:10 ET - Loading-aware search score (experiment)

- New ids `home_nest_load_12699_w10_v60_v1` / `_v50_v1`: the resistance deficit and resonance guard are replaced by 8 x the log-frequency mean of |(z-1)/(z+1)|^2, 650-5600 Hz, with a smooth 700-1500 Hz emphasis. No gate; old ids unchanged; not adopted as a default. [Formula, weight, results, limits](evidence/reference_speaker_2026-12-14/LOADING_SCORE_2026-12-16.md).
- 1,705 stored horns replayed. Weights 1-2 would push less than today's terms; replay alone cannot choose a weight. Two 50-horn tests: the wide body gained (R at 830 Hz .22 to .36, score 6.91 to 6.58); the P3 body did not beat its start.
- The four unstarted old-score searches in `pair21_20261216` are replaced by `load21c_*` (250, 250, 200, 200).
- Folded 8 mm walls hardly mattered (score 0.02-0.06). My clean-wall rule refused 36 of 98 tries, so a 3 mm wall that folds is now kept and logged (`*_family_c.py`, AGENTS.md, skills).

## 2026-12-16 (late) - QD v2 corrective wave: expanded archive, production geometry, three portfolios

- CPU-only corrective wave on the owner's QD review: pinned live.db **rev 3491** (40,087
  scorable clean rows; 40k ledger) and included historical 18-bin grid `addf0f077f2f2e8f`
  (509 qualified 80x50 + 42 80x60), verify grid, 25.4 mm/80x60/2-inch contexts; incompatible
  contexts flagged research-only and ranked separately. Common-band protocol validated
  60/63 selected rows (max raw delta 2.66e-15); 63/63 selected raw replay ok (232 rows).
- Production `qd_geometry.py` reconciled to v2: terminal-rim semantics, strict forward-branch
  rollback, source exit radius+angle identity, span/symmetry guards, strict distance-boundary
  (no collapse at 1.0); production fixtures 17/17 and 1,586 real pairs as a consistency
  check (424 endpoints/12 contexts, run-disjoint split, structural zeros — not a false-merge
  rate); no human labels, G2 remains BLOCKED/provisional.
- Three separate 26-row portfolios (4 slots intentionally unfilled, no weak fill):
  `acoustic_performance` (median worst RMS 2.34°, 22 FAV-010/4 FAV-008, mechanisms 3),
  `diverse_mechanisms` (FAV-010 11, FAV-008 8, hybrid 4, FREEFORM 2, OSSE 1; 9 mechanisms;
  3.69°), `compact_loading_woofer_ready` (FAV-010 8, FAV-008 8, FREEFORM 5, hybrid 4, OSSE 1;
  4.25°, width median 499 mm). Soft lineage caps 20/30/40% all give FAV-010 11/26 (42%) vs
  unrestricted 17/26 (65%) — structural admissible/redundant/context-cap floor documented.
- Sensitivity: 27 variants, 697 candidates, 9 consensus (≥70%), 45 sensitive (≤30%). v2 atlas
  regenerated 78 rows/0 render failures, 18 phone JPEGs (<735 KB). Priced verification
  proposal: 12 context-stratified targets + 3 repeatability anchors = 15 solves, 22 freqs,
  ~9.36 GPU-min lower bound / 0.0254 GB —
  **NOT AUTHORIZED**; no GPU/queue/lock/objective change. Evidence:
  `docs/evidence/qd_archive_elites_2026-12-16/V2_REPORT.md`, `V2_RUNLOG.md`,
  `GEOMETRY_CALIBRATION_V2.md`, `VERIFICATION_PROPOSAL.md`, `V2_IMPLEMENTATION_PLAN.md`.
- Tests: `tests/test_di_qd_portfolio.py` 36 passed; existing DI/geometry focused 17 passed.

## 2026-12-16 21:20 ET - Mesh policy corrected: 5, 4 or 3 mm wall, whichever does not fold

- The 8 mm wall adopted at 19:05 folded behind rolled lips. Owner: thickness is not the goal, a coarse rear that does not collide is. `rear_res_factor` 3 stays. `mesh/grid_build.py` now counts folded cells (`outer_folded_cells`, warning).
- Night `pair21_20261216`: `hf21_p3_60` finishes unchanged; clean re-solves of the leaders and four `*21b_*` searches with the clean wall follow. [Geometry log](knowledge/GEOMETRY_LOG.md).

## 2026-12-16 19:30 ET (Lane A 6 h check-in) - Lane A still idle; pair21 nest holds the GPU

- **Lane A: 0 GPU-h.** B's `g_k` widening and the `spk12l` decision are still absent; no bound was
  invented and the 24 h section 7.1 test is not met by Lane A.
- **External:** `pair21_20261216` is running `wide21_lean_waist` (budget 250, 133 rows, pid 39900,
  since 18:35) after `p3_saddle21` (45 evals, watchdog) and `pair21 lean_open` (50 evals). Another
  lane's nest/search; Lane A does not duplicate it.
- **State:** GPU 1272 MiB, 0 % at read, Julia 38352, disk 60.7 GB. No Home segment, so A.9 is
  unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED).
- **Next:** B's g_k/spk12l artifacts; Lane A appends the spk12h child when they exist; verify-tier
  solves for `933f443cba78`/`v4_wrap220` at the next free boundary.

## 2026-12-16 19:05 ET - Owner mesh policy adopted; HF-narrowing searches queued

- New freestanding campaigns use an 8 mm outer wall (6, then existing, if it folds) and `rear_res_factor` 3; 16 kHz routine top. `hornlab_search/mesh/policy.py`, admission and preflight warnings, templates, skills, AGENTS.md. Absent-key defaults and stored identities unchanged; applied to every unstarted job.
- Live night `pair21_20261216`: wide-limit searches, then `hf21_p3_60` and `hf21_p3_50` aimed at the high-frequency narrowing. [Status 19:05](evidence/reference_speaker_2026-12-14/STATUS_2026-12-16_1905.md).
- Complete-speaker scores made since about 14:40 with a 20-point horn response read 0.13-0.32 too high; do not rank them against earlier ones.

## 2026-12-16 (closeout) - Component assembly preview accepted as research infrastructure only

Matching-source 10in_28L cabinet-only reference solved through the existing GPU lock/backend
(79.59 s, 5,349 DOFs, 51 freqs, tags `[3,4]`; authorization `owner:2026-12-16 component-assembly
closeout`); converted once to registered artifact `a078c1e00c6a4c03` (cone tag 3 trace, port tag 4
provenance). Core P0-A/C/E fixes: exact box_parameters/cabinet mesh/source/termination identity
(no `None` driver wildcard), field-byte verification before eligibility, bounded interpolation gap
(0.5 oct) with `native_support_qualified=false` blocking metrics/fit, per-direction radii,
near-field refusal, caps and typed errors; shared `preview_for_draft` used by GUI and CLI.
GUI existing Installed workspace now supports draft/placement preview, gap-safe charts,
save/reopen approximate previews, fit candidate (refused on unqualified native support), compare
labels and installed-review bridge; no solver/job reachable from preview. Matched validation on
X04 control/p80/p120 shows material installation error (cabinet cone H/V rel RMS 0.11/0.54/0.60;
900 LR8 total H/V rel RMS 0.08/0.31/0.29; on-axis band max err 1.25/3.34/1.09 dB; only 400 Hz
common native horn/installed frequency, horn quarter vs full mesh), so approximate preview is
not acoustically qualified or optimizer-ranked. Phase note contradiction resolved; root AGPLv3
`LICENSE` added (unmodified official text; GPLv3 upstream notices preserved). Evidence:
`docs/evidence/component_assembly_2026-12-16/README.md` and `SUPERSEDING_NOTE_2026-12-16.md`.

## 2026-12-16 18:10 ET - Collaborator snapshot verified, branch content reconciliation

02bfac15 verified on GitHub. Recovered 26 previously absent HF research/evidence files from 7121bfab; core HF code already identical. README/Pages, BO preflight, and reseed implementation are already present. Archive 127 files uploaded and checksummed. Concurrent QD edits left untouched. Corrected optional speaker_placement contract test (49 config + 17 placement tests passed locally); older CI branch requires selective review; no release or solve change. [Publication register](handoffs/GIT_CONSOLIDATION_2026-12-16.md).

## 2026-12-16 18:04 ET - Collaborator publication checkpoint (development snapshot; not release validated)

Owner requested consolidated GitHub handoff. Snapshot of current canonical source, tests, configurations, geometry recipes, research, agent guidance and reviewed evidence; six previously local commits included. No solver or objective promotion, queue interruption, or runtime changes authorized. Remaining branches, CI and bulk artifacts tracked in [publication register](handoffs/GIT_CONSOLIDATION_2026-12-16.md).

## 2026-12-16 17:31 ET - Throat-loading scoring transition (planned; not implemented or promoted)

Owner directs a continuous broadband loading cost that accounts for resistance and reactance, no acoustic hard gates. Start at [senior implementation handoff](handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md). Current sanctioned scoring remains in force until explicit validated promotion; after promotion, use the adopted policy for applicable new work unless explicitly instructed otherwise. Historical replay, pinned resumes and control arms remain versioned. Reconcile the newly landed metric BO C4/C5 work before implementation. No GPU launch or default change authorized by this entry. See AGENTS.md owner amendment and [scoring reference](knowledge/SCORING_REFERENCE.md).


## 2026-12-16 14:43 ET - Reference speaker P3
Owner approved bounded CMA. Night p3_saddle21_20261216, run 20261216T194100Z-screen-fafb6c. Four valid screens at check, 100 budget plus three matched controls. Detached p3_dispatch.ps1 owns the v25 PAUSE and releases it on exit. Full confirmation and wall queue wait. [A12](evidence/reference_speaker_2026-12-14/DECISION_RECORD.md) supersedes tip-flush placement. No parallel solve.

## 2026-12-16 09:30 ET (Installed GUI lane) — Horn+woofer GUI senior audit handoff written (docs-only, no code change)

- New `docs/handoffs/HORN_WOOFER_GUI_SENIOR_AUDIT_2026-12-16.md` (+ INDEX entry at top): complete
  code map of the `#/hw*` portion for a senior agent — per-view controls + charts, button
  press-order happy paths with code-enforced vs implied gates, backend `data_hw*`/
  `data_installed*` surface, `hornlab_search/system/` package roles, job kinds + workers,
  disk census (114 BL manifests, 158 installed case.json, `runs/gui_installed/` = reviews only,
  `examples/systems/user/` absent), identity-token rules, and pure-horn ⇄ loudspeaker seams
  (Run/Elites/Explorer → HW exist; HW → horn has **no** hrefs back).
- Judgement recorded in-report: keep Installed workspace as template; merge Designs+Cases,
  wizard+quick-launch fork, three compares, two DSP surfaces; decisions 1–6 still open in
  `readiness.yaml` (both GUI solves + DSP sum locked). No code, config or authorization changed.

## 2026-12-16 13:30 ET (Lane A 6 h check-in) - Lane A still idle; reference T17 screen holds the GPU

- **Lane A: 0 GPU-h.** B's `g_k` widening for `spk12h` and the `spk12l` decision are still absent;
  no bound was invented and the 24 h section 7.1 test is not met by Lane A.
- **External:** the reference-speaker `T17_fav010_rollback` screen (budget 8, owner 2026-12-16
  02:43 size exception) holds the lock since 13:00:32 (pid 23044); GPU 0 % between phases, Julia
  5972. The earlier P60 CMA finished; no campaign night ran in the window.
- **State:** disk 69.9 GB; no Home segment, so A.9 is unchanged (g4 STOP delta 0.11; e_v2_compact
  REFUSED).
- **Next:** B's g_k/spk12l artifacts; Lane A appends the spk12h child when they exist; verify-tier
  solves for `933f443cba78`/`v4_wrap220` at the next free boundary.

## 2026-12-16 07:30 ET (Lane A 6 h check-in) - Lane A idle; reference-speaker CMA takes the GPU

- **Lane A: 0 GPU-h.** Queue empty; B's `g_k` widening for `spk12h` and the `spk12l` decision are
  still absent (`STATUS_B.md`/`STATUS_S.md` unchanged since 12-13). The 24 h section 7.1 test is not
  met by Lane A; no bound was invented.
- **External:** FAV-011 12in installed solve finished and scored 01:29-01:36 (brief `8b7afcc0b593`,
  design `359540d37d77`, J 5.614); the FAV-011 opt night ran 01:36-01:38 exit 0; the
  reference-speaker CMA `P60_pinched_cma` (budget 374, owner 2026-12-16 02:43 size-policy exception)
  resumed 07:23 (pid 5460, GPU 99 %, Julia 18740).
- **Accounting:** external ~0.3 h, Lane A 0 h, idle ~5.7 h of the 6 h window; disk 71.9 GB. No Home
  segment, so A.9 is unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED).
- **Next:** B's g_k/spk12l artifacts; Lane A appends the spk12h child when they exist; verify-tier
  solves for `933f443cba78`/`v4_wrap220` at the next free boundary.

## 2026-12-16 08:10 ET (Installed GUI lane) - Runs table: Solves column pushed off-screen by identity label; capped

- Owner screenshot: SOLVES DONE column blank on every row. Data was correct (`/api/runs/unified`
  carries `n` on 1912/1912 rows, `budget` on 884; the running X10 row reads n=28/budget=55) and the
  cells rendered — but the Score identity label (score-kind · long brief name · mode) never wraps, so
  the auto-layout table grew to 1,767px in a horizontally scrolling wrapper and Solves/Family/Brief sat
  off-screen right. Fix: cap the score column at 340px, ellipsize the identity label (full text on
  `title` tooltip, both run and study row templates). Table now 1,375px — fits the main area at desktop
  widths with no horizontal scroll. Verified in the in-app browser (column 731→340px; cell text present).
- Same-day senior GUI audit delivered in chat (all tabs/controls/backend/job ledgers mapped; consolidation
  proposal 19 nav → 6). No code change from the audit itself; Phase 0 decisions (readiness.yaml 1–6)
  remain with the owner.

## 2026-12-16 01:30 ET (Lane A check-in) - 17.5 h delta; Lane A idle, external lanes active

- **Coverage gap:** no Lane A check-in between 2026-12-15 08:00 and this note (17.5 h); the 6 h
  cadence was missed. No process killed, no lock deleted, no push.
- **Lane A: 0 GPU-h.** Queue empty; B's `g_k` widening for `spk12h` and the `spk12l` refusal-rate
  decision are still absent (`STATUS_B.md`/`STATUS_S.md` unchanged since 12-13). No bound invented;
  the 24 h section 7.1 test is not met by Lane A.
- **External lanes:** 10C strict resume closed 60/60 valid (114 rows, best `8fdd9e777ec8` 3.08246);
  SPK-12C 79 rows; 62 woofer-live jobs; X04 220 mm installed study; X08 standalone H 82.72/V 74.00;
  current `spk_fav011_12in` installed solve at 01:29 (`installed_case_solve.py`, pid 5376). The old
  `spk10c` death was resumed by queue4; its stale entry is `lock_for_other_job`, nothing to kill.
- **State:** GPU 1169 MiB / 6 % / 66 C; Julia 23468; disk 67.3 GB. No Home segment, so A.9 is
  unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED).
- **Next:** B's g_k/spk12l artifact; then Lane A appends the spk12h child. Verify-tier solves for
  `933f443cba78` and `v4_wrap220` remain owed at the next free boundary.

## 2026-12-15 23:55 ET (Installed GUI lane) - installed workspace legibility pass (layout, library ranking, 3-D fit)

- Owner screenshots: library panel pushed the workspace below the fold, DSP rail scrolled away
  from charts, library rows read as hash gibberish with build-only duplicates interleaved, and
  the 3-D framing shrank/off-centred assemblies. Fixes: library auto-collapses on pick and its
  rows scroll in a capped region; DSP rail is sticky; library sorts solved→build-only→attention
  (newest first), groups duplicateobservations of one assembly behind a solved representative
  with a `(+N more)` count, and shows family, full date/time, state pill, freq count; verdict
  lines no longer run together; 3-D camera fit uses the union only for shared scale (centre is
  always the assembly's own) at a proper fit distance; section gains Horn/Woofer/Cabinet labels.
- Note: several new E1 explicit-geometry cases (metadata "solved") currently fail
  `fields_case_record` verification on open — correct refusal, Engineering producer/reader
  mismatch in their lane; verified rows (e.g. `..._D60_F3_r2`, `..._F_dav-5_r2`) open normally.

## 2026-12-15 23:40 ET (Installed GUI lane) — GUI start-up slowness fixed (disk-backed run index + TTL caches)

- Root cause of "GUI won't open / tabs never load": every restart re-parsed 457 MB of
  `search.ndjson` across 1,857 runs in the warm-up thread (149 s cold in-process), starving
  all request threads via the GIL (live server: `/api/status` 76 s during warm-up). Repeat
  calls stayed slow because `list_runs` re-walked/stat/resolve()d ~2k dirs per call,
  `/api/status` (~2 s, polled every 10 s) and `/api/hw/designs` (~2–9 s, five uncached store
  scans) recomputed constantly, and leaders cost ~4.7 s uncached.
- Fix: stamp-validated **disk-backed** run-summary cache (`runs/.gui_cache/run_summaries.json.gz`),
  15 s directory-walk cache, no per-run `resolve()`, 5 s status TTL, 20 s hw_designs TTL,
  30 s leaders TTL keyed by a campaigns fingerprint; warm-up now warms only `/api/runs` and
  the browser opens after ≤5 s instead of waiting 30 s.
- Measured fresh-process: `list_runs` 149 s → **1.0 s** (repeat 0.23 s); status 0.62 s → 0.00 s
  cached; hw_designs 1.6 s → 0.00 s cached; leaders 1.9 s → 0.00 s cached. Live server after
  restart: `/api/runs` 0.52 s. Focused GUI suites pass (172 tests).

## 2026-12-15 23:45 ET (Engineering) — E1_D80 solved; gate replay passes 800–900 Hz

- E1_D80 half-model solve completed after the 930 s gate wait behind `woofer_live48`:
  identity `4debae98…` unchanged from build, 5,116 dofs, 189.9 s, fields `2447044a…dee13a`.
  Gate replay: coarse pass 800 (+1.597) / 850 (+1.240) / 875 (+1.077) / 900 (+0.739) Hz vs X04
  quarter −0.388 at 900; 1000 Hz far miss −0.832. Receipt to Acoustics published with the
  half-vs-full caveat (parity was geometric; neutral half acoustic control available on request).
- GPU serial lane now held by the next `woofer_live48` segment (pid 21164) — left untouched;
  `gpu-clean` correctly refused while busy.

## 2026-12-15 23:10 ET (Installed GUI lane) — startup SyntaxError fixed (missing paren in hw_installed.js)

- Owner hit `Uncaught SyntaxError: missing ) after argument list` on GUI boot: the PEQ-row
  `forEach` wiring in `hw_installed.js` was missing one closing paren (module parse failure
  takes down the whole app shell). Fixed; every `gui/static/*.js` now passes a module-goal
  `node --check`, and the lifecycle harness passes. (The harness's loader had masked the
  parse error; module-goal check is now the gate for static files.)

## 2026-12-15 23:15 ET (Engineering) — explicit-geometry seam landed; E1 parity exact; solve queued behind live GPU job

- **Seam:** identity-bound explicit point-grid geometry through `build_installed` /
  `installed_session` (digest recomputed in-builder, `row_span` + `declared_span` bound in the
  physical manifest; explicit span governs quadrants; absent ⇒ historical bytes). 220 focused
  tests green across speaker_solve/fitness/session/refinement suites.
- **Parity (CPU builds):** neutral explicit case `40a696512195__10in_28L__N_spacing220_p80`
  identity `a316b71e…`, offset dy −101.918510 vs quarter case −101.918520; gates 12.568 /
  42.442 / 40.510 mm vs quarter 12.584 / 42.448 / 40.652 — neutral equivalence holds, no neutral
  solve spent. E1_D80 built case identity `4debae98…`, gates 12.696 / 56.357 / 40.578 mm
  (Claude array checks 12.5 / 56.6 / 40.7). Throat axis taken from the grid ring (mesher centroid
  biases +0.38 mm on half meshes).
- **GPU:** E1 solve attempted 23:14 — refused, live search pid 15148 (`woofer_live48`, budget 32)
  holds the GPU. Solve queued behind `gate.py wait-lock` (background); case stays `built`,
  identity unchanged, no duplicate launched.

## 2026-12-15 22:52 ET (Installed GUI lane) — installed-speaker workspace landed; live dispatch stays gated

- **Slices A–F + parent wiring (handoff `INSTALLED_SPEAKER_GUI_IMPLEMENTATION_2026-12-15.md`):**
  solved-speaker library/detail/geometry with opaque containment-checked refs and named
  comparison saves (`gui/data_installed_library.py`, `data_installed_geometry.py`); CPU-only DSP
  replay/fit (`system/installed_replay.py`, `gui/data_installed_replay.py`) conjugating the
  producer field once with physical delay-channel mapping — all seven `settings.json` anchors
  reproduce to <1e-6 dB; workspace + linked role-coloured 3-D/section/charts
  (`static/hw_installed.js`, `hw_installed_visuals.js`); spacing-first plan reviews and deliberate
  dispatch (`gui/data_installed_plan.py`, `tools/system/gui_installed_job.py`, kinds
  `hw-installed-build` / `installed-bem` in `jobs.py`, approval-once + receipt-gated success).
- **Validation:** focused suite 170 passed (installed GUI/session/alignment/stage/DSP/lifecycle);
  isolated-instance HTTP walkthrough (library→detail→geometry→replay margin −0.193 = X04+80
  anchor; BEM preview correctly refused without decision-6 authorization). No GPU solve run.
- **Open:** in-app browser visual pass was environment-blocked (renderer crash incl. blank tab) —
  owner eyeball via `hornlab-search gui` still needed; first live missing-case solve remains
  approval-gated in the normal serial lane. Legacy hash links preserved under Technical details.

## 2026-12-15 22:45 ET (Engineering) — X08 nominal flush solved; E1 explicit-geometry seam next

- X08 nominal on `10in_28L` solved into the already-built case (identity `9f696015…` unchanged,
  188.1 s, fields `90ee118b…7283`). Gate replay: pass 800/850 Hz, refined miss 875/900 Hz —
  flush fails where 220/+80 passes. Receipt to Acoustics published; their frozen-prediction
  scoring is the remaining verdict step.
- E1_D80: arrays hash-verified; explicit-geometry installed-build seam (identity-bound) being
  implemented before the one requested half solve. No neutral re-solve unless parity fails.

## 2026-12-15 22:40 ET (Engineering) — R4 signed-y half builder route landed (CPU); X08 nominal solve queued next

- **R4 (D-ENG-27):** `speaker_solve.declared_row_span` + quadrants `"14"` build, direct signed-y
  half surface (no `mirror_y`), x-only expansion, `bbox_signed_m`/`span_y_mm` metadata; quarter
  route byte-identical (key-set regression). 39 non-native tests pass; 7 native pins deselected.
  Native parity build and acoustic parity solve remain gated/priced, not run.
- **Claude 22:27:** X08 beats X04 at 220/+80; overall-crossover settings A/B published (CPU, ideal
  sources). Requested solves: (1) X08 nominal flush on `10in_28L` — case already built
  (`570524569ede__10in_28L__nominal`), frozen prediction L_spk mean 1.6±0.3 @784 / 1.9±0.3 @833 Hz;
  (2) X04 E1_D80 at 220/+80 after neutral half parity (arrays `geometry_e1_1in/40a6_N.npz`,
  `40a6_E1_D80.npz`), frozen ceiling ≤1 dB / ≤0.2 L_spk. Do (1) first.
- **GUI lane:** installed-GUI assignments A/B/E files landed concurrently (22:05–22:23); parent
  reconciliation against brief §8 pending its writer going quiet. No competing GUI writer started.

## 2026-12-15 22:xx ET (Engineering) — X08 installed 220/+80 solved; bounded refinement + spacing-first wiring landed

- **Senior 21:18 decision applied (D-ENG-25):** X08 qualified on comparison bands H 1.2–12.7 /
  V 2–12.7 kHz. One installed case solved exactly once on `10in_28L`: identity `d3f60ab1…f1ae`,
  g51/51f, 9,867 dof, 210.8 s, fields `71f8b8d4…a9418`; spacing 220.000 mm recomputed from the
  mesh, +80 mm projection (offset `[0, -93.708715, +80]`); study gates PASS 15.963/42.537/42.469 mm.
  No nominal-control solve, no repeated standalone. Body/support/excursion UNPROVEN.
- **Bounded CPU refinement (D-ENG-26):** `system/alignment_refinement.py` ports the senior coarse
  scan + fine grid (0.00125 ms / 0.025 dB, exact 25-point verification); fires only on close
  misses (−0.55 dB ≤ margin < 0), no new hard gate, scoring untouched. X04 900 Hz −0.388 → −0.193,
  dd78 900 Hz −0.016 → +0.009, X08 robust pass at 850/875/900 Hz. Unsupported distinct from miss.
- **Spacing-first wiring:** opt-in `search.speaker_placement {spacing_mm, projection_mm[, box]}`;
  absent = legacy flush byte-identical; failure = explicit `speaker_placement_unsupported`.
  Search-derived poses are provisional (~1 ulp / ~5–7 µm vs recorded case). Independent verifier
  PASS ×5 claims; box-pin and reader-authority findings repaired.
- **Tests:** 124 passed exit 0 (junitxml 124/0/0/0) — `tests/system/test_alignment_refinement.py`
  + placement tests in `tests/test_rev6_speaker_fitness.py`. Receipt:
  `REQUESTS/engineering_2026-12-15T2200_x08_installed_and_refinement.md`.
- **Next:** Claude Acoustics compares X08 vs X04 at 220/+80 on stored fields; no further GPU work
  authorized beyond that until a new instruction.

## 2026-12-15 21:12 ET (Engineering) — 10C closed, 220 mm pair solved, X08 measured

- 10C strict resume `20261215T075608Z-screen-6247e2`: 114 rows, 60/60 valid, stop `budget`;
  best `8fdd9e777ec8` (speaker_value 3.0824637788, L_spk 2.591205) unchanged. The 12 pre-crash
  rows were told exactly once and the in-flight candidate completed once; no duplicate row.
- X04 220 mm installed study solved on `10in_28L` at fixed 220.000 mm spacing: control
  `3df315a9…` 235.9 s, 220/+80 `e980b283…` 218.4 s, 220/+120 `9f35cb20…` 217.5 s; 51-pt g51,
  10,229 DOFs, 25.4 mm exit keyed. Study gates: box gap 20.000 / 12.584 / 31.809 mm; frame and
  cone forward 40.652/42.448 and 80.652/82.448 mm; all pass. Receipt
  `REQUESTS/engineering_2026-12-15T2105_220_pair_solved.md`.
- X08 standalone `20261216T020641Z-screen-3b8eca` H 82.72 / V 74.00 scored-band, V 53.02 (RMS
  1.14) above 3 kHz; HF A+B `hf_ok`. Its installed 220/+80 run is gated on Claude's V-gate band
  interpretation (`engineering_2026-12-15T2112_x08_screen_gate_question.md`). X06 A+B dropped.
- `tools/analysis/oneinch_installed_pair.py` solved the pair it built; the night was relaunched
  once for the X08 HF job after the controller had already exited (exit 0).


## 2026-12-15 21:15 ET (repository integration pass 2) - 289 untracked paths reconciled; 2 commits

- **Starting state:** branch `task/rev55-sci-2026-12-11` in sync with upstream, no GPU lock, no
  julia host, campaign finished; 3 tracked-modified docs and 289 untracked paths (242 in
  `reference_speaker_2026-12-14`, 24 in `crowex_1in_system_2026-12-14`, the rest coordination,
  handoffs and two crowex configs). No code was uncommitted in this pass.
- **Committed:** `32cc45ac` the two completed research evidence packages (one-inch Crowe-X
  installed-system study; reference-speaker v1-v7 decision record) with their INDEX and CATALOG
  entries, plus the X06/X08 crowex loading configs; `4fba9807` the 2026-12-14/15
  Acoustics<->Engineering request stream, the refreshed ACOUSTICS.md and readiness-plan update,
  and five research handoffs (HF16K throat/source adjudication, HF16K diverse archive selection,
  the owner's HF16K enrichment proposal, the v4 scoring-replay review, and the asymmetric
  integration addendum). INDEX gained the evidence and handoff lines, CATALOG a 2026-12-15
  integration-pass section.
- **Validation:** nothing executable changed except evidence scripts - 60 new `.py` files
  compile (`compileall` exit 0); no secrets in the added text; every INDEX link added resolves to
  a real file; 19.4 MB committed, largest file 3.24 MB (`pool.csv`). No solver, queue, cache,
  lock or contract touched.
- **Deliberately excluded (active lane):** the coordination files written at 21:04-21:12 on
  2026-12-15 (`HANDOFF_2026-12-15_0830.md` was committed by the lane itself in `0e92682f`;
  `senior_2026-12-15T2104_X04_results_and_X08.md`,
  `engineering_2026-12-15T2105_220_pair_solved.md`,
  `engineering_2026-12-15T2112_x08_screen_gate_question.md` remain untracked). `PR_BODY.md`
  stays untracked as before - a stale artefact, not content.
- **Hygiene note:** `docs/INDEX.md` contains pre-existing double-encoded em dashes (`a-euro-`
  sequences); the lines added here use plain ASCII instead of propagating that corruption.

## 2026-12-15 08:30 ET (Engineering) - R1 solved (verification fix), R6 solved, 12C/10C v3, stale lock

- **R1** `_r1b` is solved: e9bb…, g51, 51 frequencies, 15,542 dof, 456.4 s, fields
  `0557032…`; the post-solve `fields_case_record` refused (likely the case record's top-level pose
  path spelling vs the normalized producer manifest). The fields exist; fix the record, never
  re-solve. Publish the receipt to Claude.
- **R6** `_land10p5c` solved and verified: 0665…, 51, 12,405 dof, 299.4 s, fields `4d0446…`;
  box 10in_28L 29.74 L/10.5 mm; publish as the matched control.
- **12C f9e06** exit 75 watchdog after 79/79 ok; best **2.929427** (v3, 12in), separate from the v2
  253d 2.937924; not promoted. **SPK-10C 28L** is stale at 78 rows/41 valid; best `8fdd9e777ec8`
  speaker **3.082464**, L_spk 2.591205, 5,857 dof, 61.3 s; resume after the supported lock
  take-over. c9c87 never ran.
- **GPU:** no live solve; `runs/.gpu.lock` is held by a dead pid (10C job). Do not delete it; use
  the queue/gate take-over. **Lane A** docs-only check-in `4fd559ce` (08:02 ET) is preserved;
  Claude/Components and the plan file remain unstaged.
- **Next:** read `HANDOFF_2026-12-15_0830.md`; recover the 10C resume/c9c87 through the queue; fix
  the R1 verification; publish R1/R6/12C receipts; one-inch pending Claude; HF16K 560560/3 DOF;
  R4 D=0 arrays/E1; R6b feasibility. Actual coverage is not 24 h.

## 2026-12-15 08:55 ET (Engineering) — R1 reuse repaired; GPU recovered; 220 mm one-inch study built

- **R1 read-boundary repair (D-ENG-24).** `fields_case_record` refused the solved `_r1b` case
  because the stored `case.pose.horn_mesh_path` is absolute while the canonical manifest is
  repo-relative. `speaker_fitness._portable_stored_pose` now normalises the read side with the
  existing `_portable_pose_path` before the exact comparison; every other key, mesh content,
  producer manifest and malformed/non-string paths still refuse. The real case reopens through the
  production session (`mode="reuse"`) with **zero solver calls**, identity `e9bb9e6e…246ca`,
  `fields_sha256 055703…6f29`, bytes unchanged. No replacement solve.
- **GPU recovery.** The 10C run `20261215T075608Z-screen-6247e2` is resuming from 78 rows under
  `hornlab-runtime-rev6k` (fixed `lib_shas`). Strict identity accepted; committed draws replayed
  from the cache with no duplicate `design_hash`; the interrupted candidate completed once;
  generation 3 told, generation 4 running. Cause: host power/sleep failure (Kernel-Power 41 at
  07:59:55, no app error, no traceback, last write 04:23:34), not a solver fault. Lock taken over
  by the runner, never deleted; detached `queue.ps1` with keep-awake.
- **One-inch discriminators.** X04 band B native through 17 959 Hz (`hf_ok`, 11 836 DOFs, 40.0 s,
  peak 2801 MiB); X06 standalone `20261215T132440Z-screen-dd01b1` seed J 8.17565. Band A+B report
  jobs queued.
- **Owner amendment 2026-12-15 (spacing first) → D-ENG-23.** `tools/analysis/
  oneinch_installed_pair.py` implements the handoff transform (`translate_y = driver_y + spacing −
  throat_axis`, `translate_z = projection − max(local_z)`) and reproduces the handoff's own
  numbers: at 220 mm spacing, +80 = 12.584 mm box gap, 40.652 / 42.448 mm forward; +120 = 31.809,
  80.652 / 82.448; nominal control 20.000. Three build-only cases exist (`3df315a9…` control,
  `e980b283…` 220/+80, `9f35cb20…` 220/+120) and the three g51 solves are queued in the serial
  queue. Study allowances are the request's, not universal; the actual 1-inch body/flange/support/
  excursion stays UNPROVEN.
- R4 span metadata (owner P1 item): a signed-y half-span record now reports `mouth_h_mm = max(y) - min(y)` with `mouth_y_min_mm`/`mouth_y_max_mm`, and the centred envelope stays separately labelled (`mouth_h_centered_mm`). The quarter meta is byte-identical; the generic rows meta and any scoring input are untouched. The installed builder wiring (quadrants 14, x-only mirror, no y-mirror) is planned in ENGINEERING §5.0 with the exact call sites. 42 record/beak/vt/geometry/family-map tests pass.
- Tests: 12 lifecycle tests pass (2 new pose-path regressions) and 108 pass across
  `tests/test_rev6_speaker_fitness.py`, `tests/system/test_installed_session.py` and the lifecycle
  module.


## 2026-12-15 08:15 ET (Components measurement lane) - driver measurement evidence committed; 800-1600 Hz matrix

- Research package committed under `docs/research/compression_driver_measurements_2026-12-14/`:
  docs, scripts, digitized CSVs and acquisition manifests. Third-party binaries and fetched HTML
  (`sources/cache/`, `sources/pages/`) stay outside version control; every URL and SHA-256 is in
  `data/ACQUISITION_LEDGER.csv`. CPU/public research only: no GPU, no production code, no catalog
  edit, no solve.
- Digitized and validated: Voice Coil DH450-8 and 5530ND SPL + loaded/free impedance (6.99 vs
  7.06 ohm at 4.73 kHz; 8.16-8.23 vs 8.36 ohm at 8.7 kHz); Faital HF108/HF1440/HF146; Celestion
  CDX1-1720/1425 PWT+horn; PRV D290Py-B; RCF CD350 SPL.
- Matrix: 700/800 Hz group Faital HF1440 (700), BMS 4550 (800), 18 Sound ND1460A (800 @12 dB/oct,
  XT1464); 1 kHz group BMS 5530ND, BMS 4552ND, PRV D290Py-B, B&C DH450-8; Celestion CDX1-1425
  excluded (2.5 kHz); RCF CD350 minimum crossover still UNKNOWN.
- RCF CD350 impedance withheld: the trace maps to 2.4-27 ohm against the printed 6.5 ohm minimum;
  scale/identity unresolved, so no impedance CSV is emitted. 18 Sound conditions corrected
  (ND1460A on XT1464, HD1050 on XT1086, both 1 W on rated impedance at 1 m on axis).
- Component package unchanged, READY_FOR_INTEGRATION. Request:
  `REQUESTS/components_2026-12-15_measurement_evidence.md`; open catalog gap on the frozen
  `examples/drivers/bc_8mbx51.yaml` (page prints 60-4000 Hz; cutout 187, depth 93, bolt 210,
  air volume 1.1 dm3, Xvar 8 missing).

## 2026-12-15 01:10 ET (Engineering) - one-inch config prepared; HF16K price; R4 D=0 synthetic

- One-inch: `oneinch_2e92_10in28L` is a single-design speaker_v1 config for the stored 2e92
  Crowe-X body on the 10in_28L compact 10PR320 box (29.74 L, 10.5 mm, 25.4 mm/2°). Preflight
  (`seed_baseline`, run route) and size policy pass; proposed pending Claude's box/driver/crossover
  confirmation. One solve, not a search.
- HF16K: 560560 is a `rosse_rect`/grid-rows config route; the three band-B refusals are same-EPW 6
  larger-mesh resource decisions, priced ~1.2-1.6× the normal band B (~10 min for three). No
  numerical limit lowered; refusals stay unknown.
- R4: synthetic D=0 quarter-to-half geometry/identity test added; 38 half/record tests pass. The
  actual neutral oracle still needs Claude's explicit parent arrays and the D=80 E1; the acoustic
  parity solve is priced and gated.
- Live: 12C f9e06 running (21 rows at 01:00); R1 `_r1b`, R6, 10C 28L, c9c87 next. Actual coverage
  after the running segment ≈6.3 h, not 24 h.

## 2026-12-15 08:00 ET (Lane A 6 h check-in) - external SPK-10C died; stale lock; Lane A queue empty

- **External `spk_c_queue3` died mid-SPK-10C at ~04:23:** run
  `hornlab-runtime-rev6k/runs/20261215T075608Z-screen-6247e2` has 78 rows, `run.json` still
  `running`, and its lock (pid 14496) is stale. The controller and search process are gone. Nothing
  was killed and the lock was not deleted; the next `gpu_lock` takes it over.
- **Lane A queue empty:** B's one-time `g_k` widening for `spk12h` and the `spk12l` refusal-rate
  decision have not arrived (`STATUS_B.md`/`STATUS_S.md` unchanged since 12-13). No bound was
  invented; the 24 h ready-work test is not met.
- **Accounting:** 0 h of Lane A GPU work in the window; external ~2.9 h (spk12c tail 1.2 h, r1 0.13,
  r6 0.09, spk10c 1.45); ~3.7 h idle; disk 59.4 GB. No Home segment, so A.9 unchanged (g4 STOP
  delta 0.11; e_v2_compact REFUSED).
- **Next:** the external owner relaunches SPK-10C from the 78-row partial; B widens g_k once and
  rules on spk12l; Lane A appends the child when the artifact exists. Verify-tier solves for
  `933f443cba78`/`v4_wrap220` remain.

## 2026-12-15 01:30 ET (Lane A 6 h check-in) - Queue 2 segments watchdog-stopped; external SPK-12C takes the GPU

- **Queue 2 first two segments** (runtime rev6d): `spk12h_7b8c_s1` 34 valid in 77 min, in-loop best
  3.0115, watchdog **bound-pinned** on `g_k` [3.1, 4.05] (3/6 top rows at the low limit; widen once
  and requeue); `spk12l_0523_s1` 94 valid in 188 min, best 2.9379, watchdog **refusal rate 63 % >
  60 %**. Night exit 1 at 23:58; identity pin + disk + identity_end passed.
- **No Home segment**, so A.9 is unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED). The g_k
  widening and the spk12l close/continue decision are B's; no bounds were invented.
- **External activity:** another lane launched `spk_c_queue3_2026-12-14` (SPK-12C) from runtime
  `hornlab-runtime-rev6i` at 00:25; it held the shared lock at 01:31 (pid 22036, 36 rows, 100 %
  GPU). `r1_pose_post_queue` crashed and `r5_source2x2` ran partial jobs; none are Lane A's.
- **Accounting:** our Queue 2 4.42 h + external 1.12 h of the 6 h window; disk 53 GB (above the
  30 GB gate). The 24 h ready-work test is not met by our queue alone.
- **Next:** B widens g_k once for spk12h and rules on spk12l; let the external SPK-12C finish; then
  splice SPK-10C and the G4 wall parent. Verify-tier solves for `933f443cba78`/`v4_wrap220` remain.

## 2026-12-15 01:05 ET (Engineering) - R7/2e92 verified; one-inch installed comparison requested

- R7 three-design A+B is native `hf_ok`; 16 kHz f9e06 H42.6/V41.8, c9c87 H42.6/V41.6,
  b8675 H43.0/V41.8. The 2e92 band-B-only aperture is `hf_ok` (12,457 DOF, 34.1 s,
  throat_radius 12.7); its hf_report is not evaluated only because the band-B-only grid does not
  bracket 8 kHz, so the raw band B and Claude's H74.9/V56.3 at 12.7 kHz / H69.3/V55.8 at 16 kHz are
  the result. The one-inch installed comparison is now the requested research priority.
- c9c87 is deferred behind R1/R6/10C; its 16 kHz is essentially the running f9e06's. The 12C f9e06
  continues (first eval 3.073538 / L_spk 2.602151). 253d v2 2.937924 remains separate; v3 is a
  proposal.
- HF16K: 5 hf_ok, 3 band-B DOF refusals at the same EPW 6 (priced as same-EPW larger meshes) and
  560560 as a grid-rows/config route (not acoustic). Per-design acceptance counts will be in every
  queue summary. Evidence: HF_R7_APERTURE_2026-12-15.md.
- Queue: running 12C f9e06; waiting R1 _r1b, R6, 10C 28L, c9c87. Actual coverage ~6.3 h after the
  running segment, ~8.8 h total; not 24 h.

## 2026-12-15 01:00 ET (Engineering) - R1 recovery live; R6 10.5 mm/29.74 L; 10C 28L and 10in evidence

- **R1.** The identity path fix is committed (`356de1a1`); the fresh `_r1b` build is `e9bb…`, grid
  g51, 51 frequencies, all gates PASS. The live C night now inserts the authorized R1 solve after
  the running 12C f9e06 and before c9c87; the original case and the `_r1a` bug build are preserved.
- **R6.** Final box 300×470×320, 29.74 L net (not 28), driver_y 94.0 mm (141 mm below top, 10.5 mm
  land), 76 cm² round-equivalent port; full-model dd78 case
  `dd78be3866b6__10in_28L_land10p5c` identity `0665e6a8…10d2`, mesh `f666ab92…8f4`; CPU checks pass.
  The old 12 mm build is preserved; the historical 10in box is untouched. R6 solve is in the C
  night after R1.
- **10C.** `spk10c_f9e06_28L` (f9e06 on 10in_28L, 10PR320; 11 free keys; preflight ok; size ok) is
  inserted after R6 and before c9c87. The coded old 10in box remains superseded for 10C.
- **10-inch evidence.** dd78 10in is a full 51-freq solved case, L_spk 2.546322, 800 LR2,
  SCREEN_ONLY; the 12in half v2 cache and Claude's 800/850 LR4 evidence are separate. Corrected
  attribution; no pooling.
- **HF.** R7 native 16 kHz f9e06 H42.6/V41.8, c9c87 H42.6/V41.6, b8675 H43.0/V41.8; the 2e92
  one-inch aperture H69.3/V55.8 at 16 kHz, throat_radius 12.7. The one-inch installed comparison is
  the next Claude coordination; 560560 and the three band-B DOF refusals are tool/config and
  resource questions, not acoustic failures.
- **Queue.** Running 12C f9e06; waiting R1/R6/10C/c9c87; c9c87 conditional behind the 10C. Actual
  coverage ≈6.3 h after the running segment, ≈8.8 h total; not 24 h. No duplicate/refused work is
  counted. Details in `ENGINEERING.md` §1.1.

## 2026-12-15 00:45 ET (Engineering) - R1 identity path fixed; fresh `_r1b` rescheduled

- **Cause.** The R1 night from `rev6h` refused the existing built case because the physical identity
  hashed `placement.verified_pose.horn_mesh_path`: canonical `system_runs/...` gave `e9bb…`, the
  frozen runtime's absolute `C:/.../system_runs/...` gave `db07…`. `_built_only_matches` correctly
  refused to overwrite. A fresh build reproduced the exact one-field difference.
- **Fix.** `speaker_fitness._portable_pose_path` normalizes absolute paths under the canonical
  `system_runs`/`runs` junction to repo-relative POSIX; the old `e9bb…` identity is preserved and a
  focused test pins absolute-vs-relative equality. 65 focused tests pass. No gate weakened.
- **Recovery.** Fresh `_r1b` build is `e9bb…`, grid `g51_a7aba877`, 51 frequencies, pose
  `(0,-103,+80)`, all checks PASS; receipt `data/r1_pose_qualification_r1b.json`. The original
  `..._pose_dz80_dym103` build and the `_r1a` bug build are preserved. The existing authorized R1
  solve is scheduled from `rev6j` in the live chain, after the running 12C f9e06 and before c9c87.
- **Live.** SPK-12C f9e06 is running from rev6i (`20261215T052534Z-screen-a1f13c`, first eval
  speaker 3.073538 / L_spk 2.602151). R2/R7/HF16K jobs completed in the same C night.

## 2026-12-14 23:56 ET (Engineering) - R4 half-span record route implemented (CPU)

- `canonical_record_v2` accepts optional `rows["row_span"]`. Quarter stays byte-identical; half is
  explicit and digest-gated (x >= 0, phi -90..+90, odd n_phi, endpoint rows on x = 0, grid outer
  shell half, `quarter: False`/yz/14 meta). The digest includes the span; the classifier verifies
  it. Tests: `tests/test_design_record_body_half.py` + record vt/beak/geometry/classifier = **43
  passed, exit 0**. Family map row updated. No GPU, no mesh/solve, no point arrays from Claude.
- The neutral D = 0 half-vs-quarter parity and the priced acoustic parity solve remain gated by
  the R1 verdict; E1 remains after them. The GPU chain (R1 -> R5 -> R2/R7/HF16K -> 12C) is still
  waiting on the live 12L search.

## 2026-12-14 23:42 ET (Engineering) - HF jobs staged in the live chain

- **Queue receipt.** The single controller (PID 33728, `queue_chain3_2026-12-14.log`) waits on the
  live SPK-12L search PID 6472, then runs, in order:
  1. **R1** posed 7432 solve, adjudication A, ~8 min;
  2. **R5** S01 + S10, reconciled stop rule, ~8 min;
  3. **R2 Stage A**: S1 HF band A, X04 (25.4 mm), X05 (25.4 mm), S2 (36 mm dense comparison),
     expected ~10-15 min;
  4. **R7**: three designs (`f9e06`, `c9c87`, `b8675`), bands A+B, ~5 min;
  5. **HF16K calibration**: 9 designs A+B (~15 min; 3 band-B DOF refusals expected) and the
     25.4 mm band-B-only aperture design (~1 min);
  6. **12C f9e06** then **12C c9c87**, each 60 valid, ~2.5-3 h.
  Predicted total after the current 12L segment: ~6.5-7 h. All jobs use `HORNLAB_GPU_LOCK=refuse`;
  the HF jobs take the canonical lock through `research_env.gpu_job`; one solve machine-wide.
- **Why not 24 h of ready work.** SPK-10C is blocked on the coded 10in box (0.5 mm frame land,
  D-ENG-15); the 10C configs are not queued. R6 (compact 10in box) is the unblock path and is CPU
  work, not yet implemented. R7/R2/HF16K are now ready and are included. The 30-40 design HF16K
  archive enrichment remains a proposal, not queued. No duplicate seed-variance or 12H/12L resume is
  queued.
- **Evidence.** The durable queue template is
  `docs/evidence/installed_integration_2026-12-14/spk_c_queue3_2026-12-14.yaml.template`; the R7
  cohort is `r7_portfolio_cohort_2026-12-14.json`; the HF tool provenance/receipts are in
  `HF_TOOL_INTEGRATION.md`.

## 2026-12-14 23:40 ET (Engineering) - HF band-audit integrated; installed GUI panel wired

- **HF tool.** The HF band-audit subsystem was copied from the clean acoustics research worktree at
  `7121bfab` (code commits `28e6dcb4`, `f9ee0897`, `0d6a57ea`, `1fbb9a47`) into the canonical tree:
  `tools/hf/{hf_band_audit,research_env,objective_guards}.py`, `hornlab_search/search/
  {hf_extension,hf_profiles}.py`, `hornlab_search/metrics/hf_report.py`, plus its tests and the
  mesh/bench diagnostics. Canonical production `.venv`, reduced lane: **119 passed** (HF tests) and
  **13 passed** (mesh/bench tests), exit 0. The tool reads the legacy <=8 kHz response, solves HF
  bands under the canonical GPU lock, writes only under `--out`, and never overwrites a source run
  or archive response. R7/R2 Stage A/HF16K are no longer blocked on tool provenance.
- **E0 sizing.** f9e06 band A: 5,563 dofs / 10,860 triangles / 2.58 s, `hf_ok`. The 9-design HF16K
  calibration dry-run: 6 full A+B, 3 band-B DOF refusals (`7f8f6b`, `633fd6`, `1a98df`), and
  `560560` refused on a grid-rows schema issue; all successful outputs written. Details in
  `docs/evidence/installed_integration_2026-12-14/HF_TOOL_INTEGRATION.md`.
- **GUI.** `gui/static/hw_installed.js` (new read-only Installed panel) + `app.js` import/route/
  updateNav + `index.html` nav line. Node `--check` exit 0; isolated server on 8799: selection by
  `case=` ok, pre-manifest control refused `REFUSED_STORAGE`, index/app/js 200; server stopped.
  Owner port 8765 untouched. No fake plots: the panel says the committed API returns metadata.
- **Chain.** The single controller waits on the live 12L search: R1 -> R5 -> 12C f9e06 -> 12C
  c9c87. The HF jobs are staged next; 10C remains blocked on the 10in box (D-ENG-15).

## 2026-12-14 23:50 ET (Engineering) - R1 unblocked by adjudication A; 10C blocked on the box; 12C queued

- **R1.** The acoustics lane's 23:40 adjudication A makes the physical gate the continuous surface
  inside the moving cone+surround radius (142.253 mm) and the frame radius (157.6 mm); the 167.6 mm
  radius is the frame + 10 mm static margin and the 28.167 mm reading there is shadowing, not
  penetration. The runner now measures 42.5075 mm and 42.1371 mm against the 30 mm envelope and
  exits 0 on the existing build (`7c23abd6...e4d6`, identity `e9bb9e6e...246ca`, grid
  `g51_a7aba877`). R1 is queued from `rev6h`; the control is not re-solved.
- **10C blocked.** The independent geometry check finds the coded 420x620x420 `10in` box leaves
  only **0.5 mm** of baffle land above the 10PR320 frame (261 mm OD at `driver_y=179`); the S5
  note requires a height/`driver_y` fix before any 10-inch build package. The horn placement
  itself passes; support F3 is UNPROVEN (10 mm gap, no spacer/COM). SPK-10C is not queued; the 10C
  configs are kept for a corrected/new 10in box (R6). `b8675` is removed (seed height 343.67 >
  the Home 340 bound; compact 345 box exceeded); `253d` is not queued (same 10in box blocker).
- **12C queued.** The 12C placements are conditionally valid on the 12in box (12.4 mm frame land,
  exact cabinet 10.000 mm, frame 22.400 mm, moving-cone 30 mm prism 67.255-82.379 mm); support F3
  remains UNPROVEN. The C night is **12C f9e06 then 12C c9c87**, both 60-valid `speaker_v1`
  segments, from `rev6h`, `HORNLAB_SPEAKER_BOX=12in`.
- **Chain.** One controller: R1 -> R5 S01/S10 -> 12C f9e06 -> 12C c9c87, waiting on the live 12L
  search. R7/R2 remain blocked on the HF tool; R6 is the 10C unblock path; R4 CPU prep recorded
  (D-ENG-13). No competing solve.

## 2026-12-14 23:25 ET (Engineering) - seven SPK-10C/12C first segments staged

- **Configs.** Seven committed `speaker_v1` first-segment configs under
  `examples/typologies/campaign_rev6_2026-12-12/`: 10C seeds `253d388a8d78` (current 12-inch
  speaker leader, scored as a new 10-inch combination), `f9e06f122c15`, `c9c87b86c8b7`,
  `b8675f98dee6`; 12C seeds `f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6`. All driver exits are
  18 mm / 2 deg (HF1440-compatible); all briefs are the Home 80x50 xo900 brief; boxes are
  10PR320/10in or 12PR300/12in. No SPK-12H/12L resume is queued.
- **Gates.** `search_preflight.py` on all seven: `ok`; no hard findings. Warnings recorded:
  f9e06 (11 free keys) low expected in-basin hits (0.01, spread 0.114); c9c87/b8675 (7 free keys)
  37.5% sampled geometry refusals; b8675 source brief is compact355 (warm-start unusable, seed
  still valid). `campaign_size_policy` exit 0 on all seven. Installed CPU seed builds verified
  for every config (half model, nominal flush pose, 7.9-8.0 k points, 15.5 k triangles, mesh shas
  recorded in the session; no solve).
- **Queue.** `docs/evidence/installed_integration_2026-12-14/spk_c_queue3_2026-12-14.yaml.template`
  is the durable copy. Seven 60-valid segments, watchdog `min_attempts 50`,
  `refusal_max 0.60`, no gain/stall stops; one chain after R5, `HORNLAB_GPU_LOCK=refuse`, from
  frozen `rev6g`. Measured basis: 12L 134 s installed + ~35 s horn per valid; predicted
  2.8-3.5 h/segment, ~20-24 h for the seven, plus R5 ~8 min. The C queue is launched only after
  `rev6g` exists and the R5 controller exits.

## 2026-12-14 23:12 ET (Engineering) - R5 staged, R7/R2 blocked on HF tool provenance, 12L new leader

- **Queue 2 final stretch.** SPK-12H ended by watchdog exit 75 at 34 rows (best `9b473a72c747`,
  3.011474). SPK-12L is still counting valid rows; at 62 rows / 44 valid its best is now
  `253d388a8d78`, speaker value **2.937924**, L_spk **2.4654**, 7,932 dofs, 134 s, size utilization
  0.926, speaker gate passed. Not promoted; qualification is the acoustics lane's.
- **R5 staged.** `runs/nights/r5_source2x2_2026-12-14.yaml` from frozen `hornlab-runtime-rev6f`
  (HEAD 3577434f), waits on the live lock. S01 then S10 under Claude's reconciled stop rule
  (abort only <=2 kHz fault; 2-8 kHz differences recorded). Resolved mesh specs
  `53ce53fff20d`/`3a7756c22359`, exits 18/2 legacy and 18/14.5 non-legacy; S00/S11 read-only.
- **R7/R2 blocked.** Their templates name `tools/hf/hf_band_audit.py` and a PYTHONPATH into
  `.claude/worktrees/hf-research`; the canonical tree has no `tools/hf/` and no
  `hf_extension`/`hf_profiles`/`hf_report`. They are not executable from a clean frozen runtime and
  are not run from a dirty worktree (D-ENG-12). R7's inventory is done: three designs
  (`f9e06f122c15`, `c9c87b86c8b7`, `b8675f98dee6`), none with stored >8 kHz; `cc281` and `dd78`
  already have native A/B bands. Price ~1-1.5 min band A, ~3-5 min A+B, once the tool is canonical.
- **Next.** Build SPK-10C/12C from qualified compact candidates (P2); R1 waits on the cone-zone
  adjudication; no GPU is launched outside the one waiting R5 chain.

## 2026-12-14 22:58 ET (Engineering) - R1 build verified, solve held on the cone-zone surface reading

- **R1 is held, not solved.** The posed build at `(0,-103,+80)` mm is exact and identity-verified
  (`e9bb9e6e…246ca`, grid `g51_a7aba877`, 51 frequencies, full model, EPW 8/6, frame origin
  `(0,508.184,0)` mm, landmarks within 0.2 mm, posed mesh `7c23abd6…e4d6` ≠ control
  `b00ad0d5…6dd`, clearance PASS 13.1375 mm). The detached waiter was stopped before Queue 2
  released the lock; no GPU time was spent and Queue 2 was not touched.
- **Separated-solid checks.** Horn vs cabinet 13.1375 mm (>= 10 mm, PASS); HF1440 body vs cabinet
  33.1843 mm (>= 25 mm, PASS, 124 mm dia x 75 + 30 mm terminals). Cone zone: vertex min 32.3645 mm
  (point reading passes; 0 vertices in 0-30 mm) but the exact continuous surface reaches 28.1669 mm
  at the outer edge of the 167.6 mm radius (1.8331 mm inside 30 mm). Moving cone/surround clear by
  >= 12.5 mm and frame by >= 12.1 mm.
- **Gate and request.** `tools/analysis/r1_pose_solve.py` now computes all three checks and exits 2
  on the surface reading; 3 focused tests pin the exact surface minimum. Adjudication request
  `REQUESTS/engineering_2026-12-14T2258_r1_cone_zone_hold.md`; decisions D-ENG-10 (hold) and
  D-ENG-11 (post-Queue-2 order). Evidence `docs/evidence/installed_integration_2026-12-14/`.
- **Queue.** Queue 2 `spk12l_0523_s1` at 50/60 rows at 22:42 ET; after it, R5 S01 (then S10 only on
  the S01 diagnostic), R2 Stage A after provenance review, R7 after native-band inventory, then the
  P2 speaker segments. R1 goes to the head of the next night when the adjudication lands.

## 2026-12-14 22:00 ET (Engineering repair) - installed identity: audited defects closed, gate v2, exposure measured

- **Scope.** Independent audits of the installed-system slice (HEAD `f0e4ab1c` plus working tree)
  found two must-fix defects and four API risks. Both defects are fixed with regressions; the
  support gate is now `installed_support_gate_v2`; a bounded read-only inventory shows no stored
  installed case is affected. CPU only: no solve, no GPU, no queue change, no cache rewrite.
- **Grid integrity.** `_solve_and_store` refuses any solver response whose frequency vector is not
  exactly the requested manifest grid (length, finiteness, ordering, exact sampling within 1e-6 Hz)
  and whose pressure/balloon arrays, angle count or balloon count disagree with it, before a byte is
  written. `_cache_is_current` re-verifies the stored vector and shapes at the read boundary;
  `_case_matches_physical` requires the exact requested count (the 51/34 legacy exemption is
  removed). The two incompatible test fixtures were rebuilt on the requested grid; the guard was
  not weakened. Evidence: `docs/evidence/identity_audit_2026-12-14/`.
- **Legacy v2 ambiguity.** `speaker_terms_for` never serves a pre-manifest v2 case automatically in
  either direction; a legacy-compatible miss re-solves into the request's v3 identity and records
  `speaker_legacy_v2_refused`. Historical bytes stay readable through
  `installed_session.historical_field_record`. A verified field without a derived score is reused
  as `field_hit`/`verified_field_reuse` with zero solver calls; `_solve_and_store` refuses to
  overwrite a verified field case.
- **Support gate v2.** A detector PASS is reported as PASS only when every required direction
  carries enough finite, distinct in-band samples; the PASS says it is a coverage-qualified reading,
  the detector's own `proves_absence` is recorded and never upgraded, a detected FAIL is preserved,
  and v1 stays addressable for old reports. Answers the acoustics finding of 21:40.
- **Exposure.** `docs/evidence/identity_exposure_2026-12-14/`: 66 `system_runs` and 72 cache fields
  all agree with their own declared grid; every run that produced or consumed the installed v2
  cache used the legacy 18/2 exit; no installed run used an alternate exit; the audit CSV's
  collision rows are October standalone horn caches. Minimal recomputation list: empty.
- **Cohort closure (R3.1).** The four out-of-cohort cases
  (`home_next_2026-12-09_epw8/{HOME-A,HOME-B}__{10in,12in}`) scored with the existing reconcile and
  guarded rules on the identical 51-point vector: 10-inch passes the guarded rule at 900 Hz
  (L 2.979/3.038), 12-inch does not. `docs/evidence/cohort_closure_2026-12-14/`.
- **Components.** Handoff accepted: 53 tests re-run green in this checkout; INDEX/CODE_MAP lines
  verified (already present); no extension record promoted; PRV air-load conflict kept as a declared
  caveat (D-ENG-07).
- **Receipts.** Speaker fitness + session + lifecycle + support gate + alignment: **138 passed**;
  driver-exit identity, 12k7 fitness, solve, freestanding e2e, stage packet, nested run and
  components: **115 passed** (production `.venv`, reduced-capability lane, `-p no:cacheprovider`).
  Focused receipts, not a capability-matrix release.
- **Owner amendment recorded.** Home beamwidth screening (≈5° RMS soft reference, no cutoff) added
  to `AGENTS.md`; scoring-reference note added. Screening guidance only, no rescoring, no new runs.

## 2026-12-14 22:45 ET (Components lane delivery) - additive component library and compact enclosure study

- **Scope.** Temporary Components lane (compact affordable active two-way main with an external
  subwoofer near 80 Hz) delivered, per the owner brief: inventory/interface, an early affordable
  compression-driver shortlist, six verified catalog additions, a bounded CPU NET-volume trade
  study, tested selection helpers and normalised parameter tables. Everything is additive: no
  existing tracked file was modified by the lane, no GPU job, no launch, no queue change.
- **Delivered paths.** `hornlab_search/components/` (companions, library, selection, enclosure,
  CLI), `tests/components/` (53 tests), `drivers/catalog_extensions/` (D290Py-B-8, D2200Ph-8,
  DE10-8, DE160-8, CDX1-1010-8, CDX1-1425-8; production schema/parser, duplicate refusal),
  `drivers/market/` (dated US economics + published body mechanics companions),
  `examples/systems/driver_ts|driver_geometry/{faitalpro_8pr155,prv_10w650a}.yaml`,
  `docs/evidence/component_library_2026-12-14/`, `docs/coordination/installed_system/COMPONENTS.md`
  and this lane's `REQUESTS/components_*.md`.
- **Receipts.** `tests/components` **53 passed** (JUnit errors 0/failures 0/skipped 0/tests 53);
  catalog-adjacent suites (`test_driver_catalog`, `test_bass_reference`, `test_woofer_seed`,
  `test_bassbox`, `test_teninch_catalog_2026_12_01`) **149 passed in 82.25s**; `compileall` exit 0.
  The production 18-anchor catalog and `DEFAULT_DRIVER_STEMS` are unchanged and still asserted.
- **Decisions applied.** Engineering D-ENG-01 (extension root, one parser, no price in identity,
  no promotion) and D-ENG-02 (exploratory NET bands, acoustic-only 80 Hz handoff, LF estimates kept
  in their own evidence class) are respected. `bassbox` subwoofer defaults were audited and not
  reused.
- **Commit:** `1e79ffcc` on `task/rev55-sci-2026-12-11` (components, docs, extension data and evidence only; no shared-code hunk). Pushed to origin; the working tree keeps the other lanes' uncommitted slices untouched.
- **Open, for the owning lanes.** Manufacturer drawings/measurements for exit-angle convention,
  phase-plug construction, terminal position, CD diaphragm area, woofer Xmech and cone
  depth/surround; most US prices; PRV 10W650A one-sided vs two-sided air-load convention (recorded,
  not "fixed"); passive-radiator and port-noise models refused. Engineering remains sole owner of
  the installed-system slice, the GPU queue and further commits to shared code.

## 2026-12-14 20:40 ET (parent integration pass 2) - ownership consolidated; Queue 2 preserved

- **Ownership.** Parent orchestrator took exclusive Git/integration ownership after S, the
  driver-exit cache lane and the installed-session lane finished writing (last source edit
  17:18). Queue 2 (`rev6_queue2_2026-12-12`, runtime `hornlab-runtime-rev6d`, `spk12h_7b8c_s1`
  live) is untouched; one GPU solve machine-wide. The GUI on 8765 was restarted at 20:17 from
  the canonical checkout (new routes respond) and is inspected, not killed.
- **Pushed prior local commits:** `7d54d3c3` (saved specs/discovery to guided setup),
  `3afa8707` (S3 attempt-d disposition + clean re-verification), `dd1df6b2` (Rev 6.2 19:30
  check-in) and this docs commit carrying the two-lead decision record in the readiness plan.
  Remote was `5059feb3`; `git fetch` showed no divergence.
- **Next in this pass:** integrate the standalone driver-exit cache fix + 12.7 kHz fitness
  (Claude), the v3 physical-identity installed cache + pose build (Campaign S) and the
  installed session/support-gate candidates; then fix the three senior-review defects (51-freq
  reference grid selection/validation, session field reuse vs derived score, support gate wired
  to the filtered complex sum). Tracker: `docs/handoffs/SYSTEM_INTEGRATION_STATUS_2026-12-14.md`.

## 2026-12-14 19:30 ET (Lane A 6 h check-in) - S3 PASS; Queue 2 LIVE from rev6d

- **S3 v1d PASS** (13:35-14:01, 0.44 h): main 31 evaluations, 28 solved, 3 angle-gate refusals,
  seed J 3.24901/best 3.08412; the fresh replay reproduced **11/11 first-run designs as
  `speaker_cache: "hit"` with identical solve seconds**; `SMOKE CHECK: PASS`, checker exit 0. The
  failed first-attempt main run is preserved at `runs/smoke_speaker_v1d_failed_20261214T123520Z`.
- **B sign-off satisfied:** `science/S1_S2_S3_REVIEW.md` has S1/S2/S3 = PASS with the replay as the
  only cost proof; v1d now supplies it.
- **Queue 2 launched** 19:33 from the new frozen runtime `hornlab-runtime-rev6d` (git worktree at
  HEAD `3afa8707`; `.venv`/`runs`/`system_runs`/`cache`/`dataset` junctions to main; import proof
  resolves to rev6d; night dry-run exit 0). First job `spk12h_7b8c_s1` took the shared lock at
  19:33:10; `spk12l_0523_s1` follows, 60 valid each, 12in box, `speaker_v1`.
  - `rev6c` was not used: it predates the S3 fixes and its `rev6_installed.py` is corrupted; the
    Queue 2 YAML itself calls for a current-HEAD copy.
- **Accounting:** this window had 0.44 h of our GPU work and 5.56 h idle (the pass finished at
  14:01; Queue 2 launched at 19:33). No external night in the window.
- **Gates:** A.9 unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED). The 24 h section 7.1 test is
  now met by the live 72 h Queue 2 block.
- **Next:** checkpoint each 60-candidate segment; continue only if it beats the new-geometry
  speakers; splice SPK-12C/10C and the G4 wall parent below the marked line; verify
  `933f443cba78` and `v4_wrap220` at verify tier.

## 2026-12-14 17:20 ET (repository integration pass) - dirty tree reconciled; 14 commits; pose/fitness lane left uncommitted

- **Starting state:** 469 dirty paths (60 tracked-modified + 409 untracked, expanded), branch
  `task/rev55-sci-2026-12-11` 2 commits ahead of upstream with no lock, no GPU job and no
  divergence (`0 2`).
- **Committed in this pass (7, ordered by dependency):** `c6e60863` agent/skill/preset sync
  (plugin `doctor` exit 0, preset mirror byte-identical); `6b34a07a` rolled-family rect v2 /
  section v3 / pinch v1 / fav008 roll v4 generators with FAMILY_MAP and the typology cards;
  `2209ee71` system port-end model, coupled-terminal contract, crossover alignment study,
  installed work audit and `InventoryResult.run_aliases`; `0f752a74` rev6 lane analysis tools
  and section-v3 diagnostics; `e174bb6e` Rev 6.2 campaign lane check-ins; `7254b896` eleven
  2026-12-14 evidence packages plus handoffs/plans/briefs and the INDEX/CODE_MAP lines;
  `d7b0a9a3` a fixture gate on the new stored-calibration identity test.
- **Reconciled concurrent work:** a parallel lane committed `afc6e975` (deterministic archive
  cohort + read-only discovery API), `349c74f2` (fixed-horn preview routes, discover page),
  `934d4b70` (full-group Pareto oracle and row accounting) and `cf12ede2` (isolated UI
  receipts) at 17:06. They are included in this push; validated here as 32 passed
  (test_portfolio + test_fixed_preview), node GUI lifecycle 1/1, compileall 0.
- **Fixes made while integrating:** removed a UTF-8 BOM from `system/placement/preview.py`
  (the pre-commit gate rejects it; HEAD had none); gated
  `tests/test_tools_analysis_rev6_b2_join.py` and the new stored-calibration identity test with
  `conftest.requires_local_path` - both read gitignored `system_runs/` and would fail on a clean
  CI checkout; assertions unchanged and the gate is inert where the data exists.
- **Validation (production `.venv`, Python 3.12.10):** compileall `hornlab_search`/`tools`/`tests`
  exit 0; every changed test file collects; per-group junit counters 59, 160 (+16 after the BOM
  fix), 2, 14, 32, 38 with 0 failures and 0 skips; the pre-integration targeted run was 335
  passed. `node --test tests/gui_hw_lifecycle.mjs` 1/1 pass. Full offline suite on an exported
  copy of `7254b896`: 8327 tests, 68 failures, 25 errors, 101 skipped - 62 of those fail
  identically in the real worktree (BoTorch/Bo studies lanes; `bayes-venv` is absent on this
  machine) and 30 are export-only because gitignored `system_runs/`/`runs/` are absent from an
  export; all remaining ungated cases in that set are pre-existing at the upstream base.
- **Deliberately NOT committed (active lane, files written at 17:01-17:15):**
  `system/speaker_solve.py`, `search/speaker_fitness.py`, `config.py`, `types.py`,
  `search/evaluate.py`, `search/home_fitness.py`, `system/fixed_preview.py`,
  `gui/server.py`, `gui/data_hw_new.py`, `gui/static/hw_new.js`,
  `tests/test_rev6_speaker_solve.py`, `tests/test_rev6_speaker_fitness.py`,
  `tests/test_driver_exit_cache_identity.py`, `tests/test_home_fitness_12k7.py`,
  `system/installed_session.py` and `docs/evidence/crowex_1in_system_2026-12-14/`. They form
  the freestanding pose-offset + driver-exit identity + Stage A installed-system lane. The
  integrator does not snapshot a file an agent is still writing.
- **Hygiene note:** `PR_BODY.md` (1078 B, repo root) is a stale artefact from an earlier session
  claiming "58 commits ahead of origin/main, no upstream"; it is not content and stays untracked.

## 2026-12-14 13:30 ET (Lane A 6 h check-in) - BO smoke passes; S3 v1d stops on a BEAT connection reset

- **BO arm-1 smoke exit 0** (07:32:41-07:35:00): 2 solved, 1 skipped (solved in the earlier
  attempt), 0 refused, 0 pending; no-solve resume proof passed. The runner `--max` fix works.
- **S3 v1d first attempt exit 4** (07:35:18-08:15:42): main smoke 17/20 solved, 2 angle-gate,
  3 speaker-invalid; row 19 `ee96e8c39bd3` got `ConnectionResetError(10054)` from the BEAT worker,
  was scored as `installed_solve_failed`, and the strict loop stopped (`strict_uneligible`); the
  chain refused the checker and never ran the replay. Main run moved to
  `runs/smoke_speaker_v1d_failed_20261214T123520Z` (not deleted).
- **Classification gap is now the blocker:** an infrastructure failure (worker reset) is still a
  design refusal and a penalty row. The NOTES_FOR_SENIOR proposal (GPU/worker failure ->
  `CATEGORY_TRANSIENT`, strict seed -> `strict_infrastructure`, generation retries the same
  candidate) is the next code change if the clean rerun repeats it.
- **Chain fixes:** the preflight's `run_campaign_night` test was a substring match and a shell
  containing that text blocked the smoke; now a basename match. A duplicate b/c controller
  ping-pong ended by itself (no kill); the `..._d` night took the lock at 13:35:28.
- **External GPU use:** `senior_firm_2026-12-14` ran 12:23-13:08 (16 jobs, exit 1) from another
  lane; not Rev 6.2, no conflict with our lock.
- **Accounting:** our GPU use 1.45 h of the 6 h window (S3 0.67 h, BO 0.03 h, external 0.75 h);
  ~4.55 h idle. A.9 unchanged; S3 unsigned, Queue 2 parked; 24 h section 7.1 not met.
- **Next:** finish the `..._d` v1d smoke; if it passes, B signs S3 and Queue 2 launches with
  `-WaitPid`; if the reset repeats, implement the transient classification with a focused test.

## 2026-12-14 (freestanding placement + P0 stage-packet verification) - integrated, 219 passed

- **Freestanding placement (owner correction) integrated end to end:** new
  `geometry_first_placement_freestanding_v1` profile (legacy flush digest
  `228a98ed82ca9e4a` preserved as explicit control); front-projection/AABB/cone
  overlap is diagnostic only, finite 3-D sweep + exact cabinet/frame solids refuse.
  Shared exact F2/F4 cone sweep, moving-radius mode, proxy excursion UNPROVEN,
  cone-shadow diagnostic row, frontier explicit dy grid, driver-body-vs-world
  checks. Render evidence on the stored Nov22 mesh:
  `docs/evidence/freestanding_placement_2026-12-14/` (P1/P2b/P3 clear cabinet+frame
  only, cone overlap 17.6 % at P2b with material z ≥ 101.6 mm; P2 refused).
- **Defaults resolved by parent integrator:** freestanding is the default for NEW
  discovery requests (fixed_preview `_resolve_profile`, web_preview, CLIs, GUI
  `screen_argv`, archive pilot); legacy only when explicitly selected (historical
  replay retains its policy). A concurrent lane's legacy-opt-in edit to
  `fixed_preview.py` was reverted at those two sites and kept elsewhere.
- **P0 stage-packet verification:** `inspect_stage_plan` now rebuilds the woofer
  frame from independently verified driver geometry + declared mounting position
  and refuses frame-free packets; placement policy is reconstructed from values
  with digest verification in both `StagePlanV1` and the inspector (resealed
  forgery tests included). Mechanically FAILed preview variants can no longer
  become representatives (retained for research, UNPROVEN variants eligible).
- **Archive pilot:** `docs/evidence/freestanding_archive_pilot_2026-12-14/` —
  2 evidence / 1 duplicate / 1 refused, 108 pairs, 9 unique assemblies,
  permutation-identical. Fixture counts only.
- **Tests:** `219 passed in 97.53s`, EXIT=0 (fixed_preview, preview_identity,
  stage_plan, stage_packet_verification, assembly_pose, gui_hw_new, placement/,
  woofer_seed, freestanding_e2e; thread caps 1). No solves/meshing.
- **Open:** production installed-evaluator wiring remains lane S (mock proves
  serialization/interface only); excursion/support UNPROVEN for catalog drivers;
  inspector still requires horn/full-domain files to share one sha.

## 2026-12-14 07:30 ET (Lane A 6 h check-in) - combined block done, BO/S3 reruns silently skipped then relaunched

- **Combined block 14/14 exit 0** (01:35:55-02:38:11, 1.03 h): six compact seedchecks (F 1.6982,
  1.9359, 2.0589, 3.1622, 8.6857, 26.839) and eight installed horn+woofer solves (6.5-7.3 min,
  peak 4.6 GB) writing `system_runs/campaign_home_2026-12-11_epw8/cases/<hash>__12in/`. The cases
  have no `score.json`; the S2 `L_spk` ranking is still owed (CPU).
- **Queue trap found:** a failed job is `done` for its night name, so relaunching
  `rev6_bo_arm1_smoke_2026-12-13` and `rev6_s3_smoke_2026-12-13` exited 0 in ~1 s without rerunning.
  New names `..._2026-12-14` created and launched 07:32: BO pid 21924 (solving proposal 1), S3 v1d
  pid 31984 waiting.
- **GPU:** 1.03 h busy of the 6 h window; **4.97 h idle** because of the skipped reruns. Disk
  74.1 GB; no Julia; lock free at read.
- **Gates:** A.9 unchanged (g4 STOP delta 0.11; e_v2_compact REFUSED); S3 unsigned, Queue 2
  parked; 24 h section 7.1 not met; no new B/S artifacts.
- **Next:** finish BO smoke + S3 v1d; score the 8 installed cases with S2; verify `933f443cba78`
  and `v4_wrap220` at verify tier; Queue 2 only after B signs S3.

## 2026-12-14 01:30 ET (Lane A 6 h check-in) - owner night done, CMA J 3.5586, three defects stopped the tail

- **GPU:** free, 0 %, 45 C, no Julia, 76.6 GB disk; no live night. Our work used 3.86 h of the 6 h
  window (CMA 2.03 h, owner night 1.80 h, failed tail ~5 min).
- **CMA final:** 45 rows, 9,473 GPU s, best **J 3.55855** `933f443cba78` (H 79.8/RMS 3.5, V 55.6/RMS
  3.0, Re(z) 0.958, LFP20 545). Verify tier still owed.
- **Owner night 20/20:** v4 `wrap220` **J 3.4900** (epw 12) beats neutral parity 3.59288; `rect6`
  4.0906; other v4 controls 11-43. Hybrid 8 kHz: native ref 14.76, others 52-88; diagnostic only.
  HF J values are report-only and not comparable.
- **Three failures, all diagnosed:** (1) combined block - seedcheck argv `-m hornlab_search` (needs
  `.cli`) and `rev6_installed.py:109` SyntaxError (lost `"/"` literals) in main and rev6c;
  (2) BO smoke - runner `--max` slices before the already-solved skip; (3) S3 v1d -
  `smoke_v1d_chain.py` `parents[3]` resolves to `docs`, so the `gpu-clean` interpreter is missing.
- **Gates unchanged:** S3 unsigned, Queue 2 parked; A.9 g4 STOP / e_v2_compact REFUSED; 24 h
  section 7.1 not met; no new B/S artifacts. Next: fix the three defects, rerun the combined block
  from main, BO smoke and v1d, then verify the two best designs.

## 2026-12-13 23:00 ET (queue restored + BO/S3 code landed) - five-stage chain, unplug caused no loss

- **Unplug:** the detached WMI controllers and the Roll V2 CMA survived; a new row landed at
  22:44:23 ET and the CMA sits at 31/32 rows (best still the seed J 3.59288). No restart was needed,
  nothing was killed, no lock was deleted.
- **Queue order (all detached, each waits on the previous):** CMA pid 30040 -> `rev6c` combined
  block pid 17640 (6 seedchecks + 8 installed horn+woofer solves) -> owner night pid 32612
  (5 HF + 7 v4 + 8 hybrid) -> BO arm-1 smoke pid 30148 -> S3 v1d smoke pid 35808.
- **Correction to the Lane S entry below:** the v1c replay failure was not only GPU contention.
  The in-loop speaker solve locked `<repo>/runs/.gpu.lock` while its search held
  `<runs-dir>/.gpu.lock`, so a foreign holder became a scored design. Fixed in `91214442`
  (in-loop solve nests under its own runs root) with two tests.
- **Code landed:** `72ad7a76` `tools/analysis/rev6_bo_arm.py` (journal proposals -> real solves);
  `5663450d` `tools/analysis/rev6_bo_arm_loop.py` (propose->solve cycles, no-solve resume proof);
  `b07ffe42` cross-run speaker case cache (`<cache>/speaker_cases/<identity>/<hash>`, identity =
  score+grid+box+model), so B's fresh-dir `--replay` cache-hit criterion is satisfiable.
- **BO state:** arm-1 cohort proven on CPU (40 rows, 8 controls, trigger 24, fit 2.8 s), one
  proposal `3119047b7448` issued, no-solve resume unchanged (journal sha stable), tests 38 passed.
  The smoke night is dry-run valid; the real 3 solves run in the chain. The 60-solve arm follows
  only after the smoke is clean.
- **S3 state:** replay root cause fixed and documented; the fresh replay now hits the shared case
  cache instead of re-solving. Tests 66 + 54 passed; checker self-test PASS; the v1d night is
  dry-run valid and queued. Still open for B/owner: the `GpuBusyError` -> `CATEGORY_TRANSIENT`
  classification proposal in NOTES_FOR_SENIOR (fix A removed the trigger, not the classification).
- **Runs started before 2026-12-13** keep their per-run speaker cases and re-solve once; never
  stale. The live rev6c runtime is frozen and unaffected by the main-checkout edits.

## 2026-12-13 (Lane S) - S3 smoke: rows and resume PASS, replay pending a free GPU

- **Smoke v1c** `runs/smoke_speaker_v1c/20261212T161357Z-screen-a5a42b` (config
  `spk_smoke_10_speaker_v1`, sha `1af7d82d93bf`, seed 121201): 16 rows, **15 solved** (`l_spk`
  2.7788-3.0842, fc 800, 100.7-136.0 s each) and one legitimate `angle_gate_failed` (delta H -5.74 /
  V 1.19). `speaker/smoke_check.py` says `SMOKE CHECK: PASS` for the rows and the resume proof: both
  pre-kill cases keep their `case.json` mtime and solve seconds (129.0 / 112.4 s).
- **Replay pending:** `runs/smoke_speaker_v1c_replay/20261212T171750Z-screen-b62d67` (same config sha
  and cma seed) stopped at its seed with `GpuBusyError` (the `g4_v2p_wall_seed` job held the lock), so
  the cross-run cache-hit proof is not earned yet. Rerun it on a free GPU; nothing in the code failed.
- **Strict-loop fix:** the gate refusal ended the smoke with `stop_reason: strict_uneligible`, i.e. one
  out-of-window horn would end a Queue-2 search. `outcomes` now marks a gate refusal `resample=True`
  (not `deterministic_refusal`, so GPU accounting still counts the backend call) and the strict loop
  draws a replacement, like a geometry refusal. Pinned by
  `test_strict_resample_replaces_a_gate_refusal_instead_of_stopping`.
- **Earlier S3 fixes in the same lane** (already landed): in-loop `solver_meta`, the standalone
  `designs/<hash>/response.npz` written before the score, and speaker validity accounting
  (`speaker_invalid` is not a valid budget unit; `speaker_failed: N of M`; three consecutive pipeline
  refusals abort resumably).
- **State:** S1 PASS (B), S2 PASS (B), GRID/KAPPA/BO_TOOL/S4/S5 READY. Queue 2 waits on B's S3
  signature after the replay. Focused suites: 217 passed (speaker + outcome + budget + cma/cma_me +
  strict-resume + evaluate).
- **Committed by this lane:** `outcomes.py`, `cma.py` (resample flag), the two smoke-check tools,
  `tests/test_rev6_speaker_fitness.py` additions, `speaker/STATUS_S.md` and the plan status block.
- **Pointers:** the plan section 6.S status block and `docs/ACTIVE_STATE.md` carry the same status;
  this is the second commit of the same push, and both commits update CONTINUITY and ISSUES.


## 2026-12-13 22:31 ET (queue extension) - combined horn+woofer block revived behind the CMA; BO blocked on its runner

- **Owner question:** why were BO and horn+woofer work missing. Answer: the combined work was queued
  but stopped, and BO was never armed because its proposal runner does not exist.
- **Revived:** removed `runs/nights/rev6_queue1c_2026-12-12/STOP` (placed 2026-12-12 12:22) and
  relaunched the rev6c queue from the frozen `hornlab-runtime-rev6c` (dry-run exit 0). Its 15
  pending jobs are section 7.1 items 6-7: 6 `seedcheck_*`, 8 installed `seg_*` horn+woofer solves,
  `q1c_identity_end`. Detached controller pid **17640** waits on the Roll V2 CMA pid **30040**.
- **Chained behind it:** the owner acoustic night `rev6_hf_v4_hybrid_2026-12-12` (dry-run exit 0)
  via detached controller pid **32612**, `-WaitPid 17640 -WaitMatch launch_rev6.ps1`. Order is
  CMA -> rev6c combined block -> 5 HF + 7 v4 + 8 hybrid.
- **Shared state:** `hornlab-runtime-rev6c/runs` is a junction to
  `hornlab-search/runs`, so the GPU lock and run outputs are one tree; the lock stays
  machine-wide.
- **BO:** `tools/analysis/rev6_bo_follow.py` is B PASS v2 and the four arms meet their triggers
  (24/21/24/33 rows against 40/40/120/200), but the tool emits journal proposals only and no
  consumer of `BenchmarkJournal.recover()` exists; `runs/bo_follow/` is empty and the 3-solve smoke
  never ran. The missing piece is a runner adapter; the arms are horn-objective (F/J), not gated by S3.
- **Horn+woofer / Queue 2:** S1 and S2 are PASS; S3 is FAIL. The fresh v1c smoke finished
  2026-12-12 11:47 (16 rows, 4 non-cached, 4 speaker solves, 1 angle-gate refusal) but
  `SMOKE CHECK: FAIL (20 problems)` - the replay run reproduced 0 of 15 designs (all MISSING).
  No signed S3, so the 72 h SPK-12H/12L/12C/10C block stays parked. The plan budget for
  whole-speaker work is 72 h of 120 h (60 %).
- **Accounting:** this change adds ~1.2-2.7 h of queued combined work; queue now covers roughly
  4-6 h after the CMA. No solve was started and nothing was killed.

## 2026-12-13 19:31 ET (Lane A delta) - GPU busy on the external HF audit; CMA still blocked

- **Delta since 18:45:** no Rev 6.2 change. `rev6c` stopped 16/31; S3 unsigned (`STATUS_S.md`
  unchanged since 2026-12-12 10:27); Queue 2 parked; no new run dirs; no segment finished, so the
  A.9 decisions stand and delta was not lowered. No section 7.1 splice (no new B/S artifacts).
- **GPU:** 5107 MiB, 100 %, 84 C, no thermal slowdown. Lock pid 11324 (`hf_band_audit.py`, cohort
  `cohort_top5`, profile `audit`, out `audit_top5`) since 19:12:19; the research lane ran three
  audit passes back to back (`ext_finalist` 18:50, `ext_priority` 18:52, `audit_top5` 19:12).
  Julia pid 17904 belongs to that audit. Disk 86.7 GB free.
- **CMA:** still 13 rows (best seed J 3.59288); resume refused while the audit holds the lock. The
  `resume-roll-v2-cma` automation retries every 15 min and will not kill or delete anything.
- **Accounting:** 18:50-19:31 was ~0.68 GPU-h of external research audit; 0 Rev 6.2 GPU-h and
  0 CMA GPU-h. The 28.6 h idle stretch from the previous check-in is over.
- **Next:** CMA when the lock frees, then the dry-run-valid 20-job HF+v4+hybrid night; S3 remains
  the only Queue 2 gate.

## 2026-12-13 18:45 ET (Rev 6.2 Lane A check-in) - server restart killed the CMA; 28.6 h idle

- **Incident:** the server restart cancelled the owner Roll V2 CMA shell. Run
  `20261212T181331Z-screen-fe7b79` holds 13 rows, best still the seed **J 3.59288**; it used
  2,425.9 GPU s (0.67 h) and stopped writing at 2026-12-12T18:56:09Z. The lock (pid 39540) is
  STALE, pid gone; it was not manually deleted. At 18:50:43 a live HF band audit (pid 19016,
  `hf-research` worktree) took it over; the CMA resume was refused and an automation will retry
  when the lock frees.
- **GPU:** 1072 MiB, 37 %, 57 C, no thermal slowdown; no Julia; 90.3 GB free; no live Rev 6.2 night.
- **Rev 6.2:** `rev6c` 16/31, STOP since 2026-12-12 12:22:58, 15 pending section 7.1 items 6-7.
  S3 is unsigned (no signed review; `STATUS_S.md` still lists it open), so Queue 2 stays parked.
  No new Rev 6.2 segment; the existing A.9 decisions stand (g4 STOP delta 0.11; e_v2_compact
  REFUSED, no frozen delta). The 24 h section 7.1 test is not met; only the stopped 1-2 h items
  are ready and no new B/S artifacts arrived.
- **Current lane:** the v4 rect sweep (6 variants + neutral, all <= 500 mm) and the 20-job
  HF+v4+hybrid night are ready; the night is dry-run valid (exit 0). No acoustic result in the
  29 h window. Next: resume the CMA, then launch the 20-job night.
- **Accounting:** 0.67 GPU-h busy of 29.3 h; ~28.6 h idle due to the dead CMA and stale lock.

## 2026-12-12 13:30 ET (Rev 6.2 Lane A check-in) - rev6c stopped; GPU on Roll V2 CMA; S3 unsigned

- **Status:** `rev6c` is 16/31 with `STOP` at 12:22:58; 15 pending section 7.1 items 6-7 (6 compact
  seedchecks, 8 installed segment solves, identity_end). No live Rev 6.2 night. The GPU lock
  (pid 39540) is held by the owner-approved Roll V2 CMA (`roll_v2_80x60_cma32`, run
  `20261212T181331Z-screen-fe7b79`), 4 rows at read, seed J 3.59288; 2409 MiB / 100 % / 79 C, no
  thermal slowdown; 2 live Julia hosts; 67.6 GB free. Nothing was killed and no lock was deleted.
- **S3 / Queue 2:** no signed S1-S3 review found. `STATUS_S.md` reports the checker/accounting
  fixes ready, but the v1c smoke was invalidated by the G4 lock (0 new replay solves); Queue 2
  remains parked.
- **Checkpoints:** `g4_v2p_wall_seed` (run `20261212T170210Z-screen-b615db`) = **STOP**, delta
  0.11 unchanged, segment 60 not reached (27 attempts, best W1 worst RMS 2.1435), no promotion.
  `e_v2_compact` = **REFUSED** (no frozen compact delta; not invented or lowered).
- **24 h test:** not met; only ~1-2 h of stopped items 6-7 are ready and no new B/S artifacts
  (compact delta, G1 follow-up bounds, SPK-12C/10C, S3 sign-off) arrived.
- **GPU accounting (12:31-18:32 Z):** Rev 6.2 1.86 h; owner geometry/Roll lane ~0.72 h; ~2.58 h busy
  of 6.02 h. The 300 s HF gate wait was lock wait, not GPU.
- **Next:** finish the Roll V2 CMA; re-queue the 8-16 kHz diagnostic after the lock; then the 8-arm
  hybrid screen and v4 rect variants. B/S owe the compact delta and a clean S3 sign-off. The 15
  stopped `rev6c` items must be pruned or deliberately revived by owner decision.

## 2026-12-12 07:30 ET (Rev 6.2 Lane A check-in) — S3 fails again on a new cause; 5.4 h of GPU lost

- **Status:** `rev6b` done (`cl1_ffef` 212/200 best F 1.45115; `cl3_a6b3` 200/200 best F 1.64856);
  `rev6c` (29 jobs) running since 08:12 on `g1_a_centre`. `rev6_queue2` dry-run valid but gated on S3.
- **S3:** the smoke v1b run (`runs/smoke_speaker_v1b/20261212T123200Z-screen-a734ae`) exits 0 and the
  CLI prints `search OK` with "10 valid of 10 budget", but only the seed scores. 9 of 10 new
  candidates are `score_failed` on `no standalone horn response (response.npz + metrics.json)`, and
  one is `angle_gate_failed`; all carry `J = 1000.0`. `speaker/smoke_check.py` returns
  `FAIL (73 problems)`. Second defect: `ok=True` and `valid` are counted from the row, not from the
  objective, so a failed speaker term still counts as a valid evaluation.
- **Lost time:** `rev6c` was parked on an armed `PAUSE` 02:09–08:12 waiting for Lane A's own attention
  → **5.4 h GPU idle**, 1.3 GPU-hours busy in the 6 h window. Decision **A-8** forbids parking a live
  queue on Lane A's attention; the queue is released before Lane A waits on anything.
- **Blocked on others:** B owes the compact-lineage delta (two finished A.9 checkpoints REFUSED), the
  G1 follow-up bounds, and the S3 sign-off; S owes the two S3 fixes and the SPK-12C/10C configs (only
  12H/12L exist, so Queue 2 cannot be authored for 12C/10C without invented bounds).
- **Next:** let `rev6c` run ~7–9 h; S fixes the score/validity wiring; then a 3-solve smoke satisfies
  B's BO condition and a 10-candidate smoke plus one resume completes S3 → Queue 2 at a gapless
  boundary.

## 2026-12-12 01:30 ET (Rev 6.2 Lane A check-in) — S3 is the only gate left for Queue 2

- **Status:** campaign live and busy. `rev6b` on its last job (`cl3_a6b3`, compact 200-budget screen,
  started 01:06, best F 1.678 at 77 rows); `rev6c` (29 jobs) armed behind it on `-WaitPid` and held by
  an armed `PAUSE` so the S3 smoke can run at that boundary. GPU 1699 MiB / 45 % / 69 °C, thermal
  slowdown Not Active; disk 72.7 GB free; ≈3.6 GPU-hours used in the 6 h window.
- **Verdicts:** B — **S1 PASS v2**, **S2 PASS v2**, **S3 FAIL v3**, **BO_TOOL PASS v2**
  (`rev6_bo_follow.py` sha `c9561330da59775f`; arms need a 3-solve smoke + one resume). S — SMOKE
  BLOCKED v5 (owner parked it), S3_CHECKER READY v4, LAND READY v3.
- **Landed:** `8499b4b9` (parity v2 evidence, both cases `all_pass true`), `32c570ef`
  (`speaker/smoke_check.py` + selftest `SELF TEST PASS`, STATUS_S v5). LAND v3's module content was
  already in HEAD via `0059df74`; verified rather than re-committed. 89/89 focused tests pass.
- **Improved:** CL-1 closed at 212 attempts / 200 valid, **best F 1.45115**; S1 parity sample-to-sample
  both PASS; the SPK-12H/12L configs are tracked, so **Queue 2 is gated on S3 alone**.
- **Stopped:** `hl3_child_0523` (exit 1, 23.1 min, results kept) and smoke v2 (owner instruction at
  8/10; every row `score_failed`, `J = 1000.0`, invalid). No lock was deleted — the runner took over
  the stale one.
- **Next:** at the `rev6b`→`rev6c` boundary run the smoke from the main checkout (`runs/smoke_speaker_v1b`,
  budget 10, `HORNLAB_SPEAKER_BOX=12in`), resume it at budget 12 for the resume proof, verify with
  `smoke_check.py`, hand S3 to B, then launch Queue 2 and release `rev6c`.
- **Decisions:** A-6 the smoke must run from the main checkout (a frozen copy's `-m` import would
  shadow the fix); A-7 `rev6c` parks rather than starting, because a ~30 min hold is cheaper than an
  8 h delay to Queue 2.

## 2026-12-12 (integrator cleanup + handoff batch) - all work committed, PR #90 open into main

- **Status:** cleanup and handoff batch complete. Branch `task/rev55-sci-2026-12-11` pushed with 58 commits ahead of `origin/main`; PR #90 open into `main` targeting contributor who will import down from main. All files committed including large v12_diag readout.json files (15.6 MB + 48.8 MB, per user directive overriding 10 MB gate). Targeted validation green: 101 pytest passed in 27.35s, node --test on 4 .mjs files all pass, node --check on 5 static JS files exit 0, compileall exit 0.

- **Index/CODE_MAP coverage:** New INDEX lines added for ~15 new docs (gui_unification, v12_diag, rev6 handoffs, KH-046, etc.). New CODE_MAP lines added for run_union, study_monitor, v12_diagnostics, rev6 tools.

- **CONVENTIONAL COMMITS:** 6 groups on `task/rev55-sci-2026-12-11`: feat(gui), feat(test), feat(metrics), feat(rev6), docs(rev6), docs(gui).

- **Targeted tests only** (not full offline suite) passed before push.

- **Umbrella mirror** `C:/Users/hunte/Hrns/.opencode/oh-my-opencode-slim.json` synced to match repo copy (pinned `:1017` model IDs); `doctor` exits 0.

## 2026-12-12 (01:05 ET, integrator sweep) - all-branch close-out: Rev6 parity v2 PASS, smoke S3 FAIL, push-rule debt closed

- **Status:** parent-integrator sweep across every branch/worktree at the owner's direction. Branch `task/rev55-sci-2026-12-11` (61 commits over `origin/main` at sweep start, no upstream) is pushed herewith together with this checkpoint; the `research/hf-speed-2026-12-11` dirty set is committed on its own branch in the same sweep and pushed. All other tracked branches were verified in sync with their upstreams after `git fetch` (2026-12-12 00:35 ET). Unmerged-but-pushed branches (no push gap; merge is a separate decision): `claude/hungry-sinoussi-4bc609`, `docs/readme-refresh`, `fix/targeted-bo-preflight-2026-11-30`, `research/hf-speed-2026-12-11`, `task/08-home-reseed-2026-12-08`. Frozen runtime copies `hornlab-runtime-rev6a/b/c` were clean and stayed read-only.
- **Push-rule debt (recorded, not rewritten):** an independent audit verified that no commit after `0048b162` touched `CONTINUITY.md`, `ISSUES.md` or `ACTIVE_STATE.md`, yet the branch was about to be pushed. History was **not** rewritten (runtime pins and lane receipts cite commit hashes); this entry, the companion `ISSUES.md` section and the corrected `ACTIVE_STATE.md` close the debt in the pushing commit. Lanes other than the integrator should keep their own cluster commits but must not push without both logs in the same commit.
- **Rev 6 measured updates since the 19:30 entry:** S2 PASS v2 stands (`speaker_fitness.py` kappa pinned, grid identity derived). S1 parity v1 FAIL (~2.3-2.5 dB on-axis, interpolation across 180-degree phase steps; shared samples agreed <=0.01 dB) was superseded by parity v2: commit `8499b4b9` records **both cases all_pass**. Smoke v2 then **FAILS S3**: `speaker_score` refuses every fresh solve because `case.json` has no `solver_meta`; S3 FAIL, Queue 2 stays blocked, SPK-12H/12L configs committed for the record only (no launch sign-off implied).
- **Pause-driver defects found by audit, fixed by the owning lane:** `pause_and_run.ps1`/`smoke_kill_resume.ps1` resolved the repo root one level short (cwd landed in `docs\`) and a first relaunched session aborted on PS 5.1 stderr promotion, leaving the queue parked. Fixed on disk (four-level resolution + `pyproject.toml` guard; native calls under Continue inside try/finally so PAUSE is always removed on the step path) and relaunched ~00:33 ET; at the 01:04 check the queue was correctly `paused` inside the session. Residual: the wait window must exceed the longest job timeout (9000 s class) or the driver can time out before the boundary.
- **Lanes committed their own clusters during the sweep** (not integrator-authored): GUI study monitor / run union (`a7b6d66f`), `test_runner --workers` (`ffd16a34`), STATUS_A parity/smoke record (`8499b4b9`). Remaining working-tree state deliberately **not** committed here, with reasons in `ISSUES.md` 2026-12-12: lane watcher state (`.seen_*.json`), live session `.out` logs still being appended, and the build-lane STEP B-reps.
- **Build-lane STEPs:** `hornfab-build-lane` dirty entries are exclusively 124 untracked STEP files under `docs/evidence/printable_horns_2026-12-08/` (~229 MB in that folder). Per the existing INDEX precedent (STEP B-reps regenerate in ~2 minutes; STL committed), they stay uncommitted pending an owner storage/ignore decision - see `ISSUES.md`.
- **Next:** Lane S/A closes the smoke `solver_meta` refusal; Lane A re-pins/verifies the rev6c runtime (audit found STATUS_A claiming `50fcbcce` vs disk `7ec2ef91`); Queue 2 remains gated on S1-S3 sign-off. No ranking or promotion is claimed by this sweep.

## 2026-12-11 (19:30 ET, Rev 6.2 campaign start) - frozen runtime, Queue 1 live, R1-R5 fixed

- **Status:** the Rev 6.2 whole-loudspeaker campaign is LIVE. Queue 1 runs from the frozen runtime
  copy `hornlab-runtime-rev6a` (`ff6ccbc3`); a second frozen copy `hornlab-runtime-rev6b`
  (`3884cd4b`) waits on the rev6a runner pid and starts Queue 1 items 4-5 automatically, so the GPU
  never idles between copies and never has two controllers. §5.1 proof: [REV6_RUNTIME_PROOF](../evidence/campaign_rev6_2026-12-12/REV6_RUNTIME_PROOF.md);
  state: [STATE_W0](../evidence/campaign_rev6_2026-12-12/STATE_W0.md); check-in: [CHECKIN 19:30](../evidence/campaign_rev6_2026-12-12/queue/CHECKIN_2026-12-11_1930.md).
- **Measured:** installed solve p50 **8.6 min** (7b8c 8.7, 5f97 8.5), baseline 1222 MiB, peak
  3585 MiB. Charge so far ≈0.5 h of the 120 h budget.
- **Runtime fixes R1-R5 (main checkout, tests):** R1 typed seed logging (`_loggable_terms`, logging
  only), R2 GRID wall analysis reads `params.grid.knobs` and reports unresolvable knobs instead of
  dropping every grid knob, R3 stale-runner truth (three conditions + lock ownership; the 692-min
  phantom is now `STALE (lock_for_other_job)` with no alert), R4 append-only night reload (done or
  running jobs cannot be edited, removed or reordered past a pending job) + `gate.py identity --pin`,
  R5 resume receipts where **(b) is BLOCKED** by the conservative valid-under-count (163 draws for a
  160-cap extension, first 160 vectors identical) - fallback is fixed-cap child segments.
- **Focused receipt:** 257 offline tests, 256 passed; the one failure
  (`test_home_fitness_support.py::test_replay_equality_on_all_saved_cohort_responses`, `669 != 127`)
  reproduces in the pristine runtime worktree and is a repository-count constant on git-ignored
  `runs/`, not a replay failure. Recorded in NOTES_FOR_SENIOR; not weakened.
- **Queue 1:** items 1-2 = 18 installed solves over the existing EPW 8 / EPW 6 system8 library
  (12 in + 5 at 10 in), item 3 = HL-1 exact resume +150, items 4-5 = B1's HL-3/HL-2 and CL-1/2/3
  (validated: size policy, shape_check, preflight 64 samples, seed parity, brief diff, solve-spec
  equality). Items 6-8 (compact seed check, day-0 speaker loop, overflow) need B/S artifacts and are
  spliced at the next check-in.
- **Next:** check-in ~01:30 ET; Queue 2 (speaker search, 72 h) gates on B signing S1-S3.

## 2026-12-11 (Scientific AI Rev 5.5) - hybrid compositions, append-night solves, discovery loop

- **Status:** Rev 5.5 programme complete and shipped as docs/examples/evidence (branch `task/rev55-sci-2026-12-11`); the 21-job append night `rev55_sci_append_2026-12-11` ran unattended (16:57-17:13 UTC, 21/21 ok, peak ~1.37 GB) and its analysis is in evidence. No production module/config/queue/lock touched; `hornlab_search/` freeze honored throughout (registration package prepared in scratch, not applied). Handoff: [Rev 5.5 status and ship](handoffs/HORNFAB_REV55_STATUS_AND_SHIP_2026-12-11.md); results: [append-night results](evidence/rev55_append_2026-12-11/RESULTS_2026-12-11.md).
- **Crowe termination (measured, resolves Rev 5.4's ambiguity):** C-direction CONFIRMED (load 0.306 at gap 2.55 → 0.589 at gap 1.41, monotone); C-gap REJECTED as pure-gap - at identical gap 2.348, n=2.70 gives 0.3241 vs (2.58, 0.232) 0.3606, so **(g_n, g_s) stay separate axes**; gap-quartic preferred over inverse-gap at the n<2 corner (0.589 measured vs 0.530 predicted). s_v per-plane split: more V-side flare improves load (0.3117 at s_v 0.45 vs neutral 0.3243 vs 0.3457 at 0.25); the split path itself is NOT a no-op (neutral 0.3243 vs archived absent-key parent 0.396) - path-scoped comparisons only.
- **v2p rollback depth (measured):** at the W1 leader, deepening H is mildly worse (2.67 vs 1.77-class), deepening V clearly degrades V steadiness (4.14) and drifts the V angle, shallow falsifier degrades sharply (corridor miss). The leader already sits at the interior optimum - **composition A dose search closed, axis kept** for composition C registration.
- **rows_bb_v1 hybrids (first cross-family screens):** control 12.24 → bb_h065 8.69 → bb_h100 7.71 (screen J, v11cd brief); V-backbone addition costs (+3.1). Candidates for verify-stage promotion: bb_h065/v000, bb_h100/v000.
- **FAV008 axial:** both h_exit extremes (0.30/0.49) lose to their parents on both parents (6.20/5.57 vs 4.63; 10.49/7.19 vs 6.83) - consistent with the 0.38-0.42 interior optimum; the D-package centre cell remains the one unsolved confirm.
- **Discovery tooling (reusable):** 1263-row v2p dataset assembled (seed-vs-eval knob bug fixed en route); ARD Matérn-5/2 GP LOAO MAE H 0.074°/V 0.053° (ridge2 0.158/0.116) after the unit-cube normalization fix - the raw-unit ARD fit silently pins (crowe screen self-check 0.199→0.046); loop scripts `discover_loop.py`/`analyze_group2.py` exercised end-to-end on real results; Composition-C dossier + pre-registration tests in scratch (mechanical once the freeze lifts - now lifted).
- **ShinkaEvolve:** bounded grammar PoC, corrected protocol, two runs - NO MARGIN (equal best, guided mean slightly better only). Revisit only after composition C registration expands the grammar. TabICL STOP stands; SMT/SALib DEFER.
- **Next:** composition C registration (checklist in scratch `06_registration/`), bb_h verify-stage promotion, the FAV008 centre solve, third-root Crowe dose (higher n at parent s).

## 2026-12-11 (research join) - Scientific AI Rev 5.2/5.3: geometry discoveries, dispositions, ready package

- **Status:** research-only scratch programme complete; no production module/config/queue/lock, no GPU solve, no sealed rep3 row. Scratch is git-ignored; the durable summary is [Scientific AI Rev 5.2/5.3 handoff](handoffs/HORNFAB_SCIENTIFIC_AI_REV53_2026-12-11.md). No production code was added, so CODE_MAP is unchanged; INDEX gets this one handoff line.
- **Representation (decisive):** native generator knobs vs the frozen F1/F2/F3 ratios, same rows/folds: FAV008 H-RMS GP MAE 0.630 vs 1.962 (R2 0.881 vs -0.109); Crowe LOAD 0.0268 vs 0.1054 (0.939 vs 0.164). A compact 8-9 descriptor set loses 1.07-3.22x MAE and is not a literal shared vector.
- **PySR on native knobs:** FAV008 leave-one-root-out structures put an interior `g_h_exit_frac` optimum at 0.3949/0.3941 (1-D quadratic check 0.380/0.403/0.424); fold equations test MAE 1.698/1.784 vs quadratic ridge 0.798/0.946. Crowe form `1.354/(g_n-g_s)^4 + 0.0476*(g_a_h+g_a_v) - 2.624`, per-fold refit R2 0.908/0.883, MAE 0.0372/0.0354; better than linear ridge (0.047/0.052), close to quadratic (0.028/0.021).
- **Replay:** the pre-registered isotropic GP loses to random (+0.0848/+0.0854 deg simple regret; 34/68 flat steps); a healthy Matern/ARD GP gives -0.0923 deg / -0.0239 AUC (2/2/0, 4 paired units) - kernel health, not an information limit.
- **TabPFN:** native knobs are a tie on FAV008 (0.4938 vs GP 0.4975 MAE) and a win on Crowe-X (0.0139 vs 0.0203) at ~0.19 s/row; offline only. Production GP is ARD Matern-5/2 with one MLL attempt; a bound-pinned flat fit would still pass finite-only gates - report-only diagnostics proposed, no rewrite.
- **Dispositions:** FAV h_exit/h_entry optima CONTINUE; H/V alignment DEFER (unconfirmed); Crowe form CONTINUE (third root needed); descriptors STOP as replacement; C1 coupled transition CONTINUE; C2 body/termination hybrid DEFER (recipe ready); C3 area/aspect DEFER; TabICL/Shinka STOP.
- **Ready package:** `scratch/scientific_ai_rev3_2026-12-10/08_rev53/D_package/` - 10 screen candidates (2 parents x 2x2 h_exit/v_entry + centre) + 2 archived controls; 10/10 dry-run preflight OK (5,295-5,552 dofs, cap 8,900). Not launched; owner authorization and GPU window required. 2-4 verify solves only if the screen shows a clear, consistent improvement.
- **Holds:** D-package authorization/window, a third Crowe root, production GP diagnostics. No ranking or production adoption is proposed.

## 2026-12-11 (03:07 ET) - Owner-directed horn+woofer block staged and queued after r2

- **Research first:** `docs/evidence/sys_block_2026-12-11/{PLAN.md, PREREGISTRATION.md}`. State: no admissible system winner (all crossover cases `admissible_rows: []`), ideal-piston woofer, no measured two-way, no real driver model. The block is research-grade system characterization and model prioritization, **not** speaker optimization or a build claim.
- **Adapters:** `library_leaders.py` (leader -> library case, EPW=8, frozen J6 poses, identity/ambiguity refusals, `--run-name`) and `library_overlay.py` (one accel->velocity conversion, raw DSP sum, `sin(theta)` balloon weights, J8 `readout`). 28 block tests + 148 existing system tests pass; no GPU.
- **Free matched 10/12 diagnostic (CPU, pre-registered):** 22 EPW=6 cases, 132 width rows, 44 E_level rows, 44 raw sums, 0 refusals. Every row `fixed_pose_control`, `absolute_spl=false`, D-20 diagnostic only; 900 Hz H cone width 10in 107.7-138.5 deg vs 12in 99.8-124.4 deg. No winner.
- **Queue:** controller swapped 35932 -> 24536 at 03:07 ET (controller-only stop; r2 runner 3700 preserved), order `r2 -> system8 -> r3 -> r4`; `system8` dry-run exit 0. The four installed fixed-pose leader cases moved from r3 into system8 J2 (no duplicate spend). J3 deferred (horn-identity confound); J5 runs pinned exactly. Live r2 unchanged.

## 2026-12-11 (02:36 ET) - Successor r2 LIVE (owner-authorized restart)

- Controller pid 35932 detached; `runs/nights/queue_campaign_home_2026-12-11_successor.log` shows `starting campaign_home_2026-12-11_r2`; chain r2 -> r3 -> r4.
- Gates admitted: disk 93.42 GiB; `requires` on the P1 pair + 748a (30/30/32 valid, coherent checkpoints, run-id pins).
- First resume `n420_d5f6_fit_c2` (`--resume runs/20261211T003653Z-screen-b5551e --budget 153`); the stale lock pid 39788 was taken over by the documented path and now names the live resume; first new row n=30 design `d1c88f079a6e`, objective 1.1961, not cached. GPU 1711/8188 MiB, 100% during the solve.
- Runtime frozen: no imported-code or campaign-config edits until the queue completes or an integrity incident requires a pause. Old p1..p4 PAUSE files remain; successor nights have none.
- Known setup-window limitation (OPEN, ISSUES has the exact fix): a resume writes `last_generation: null` until its first completed tell; a hard kill inside that window is a typed hold, not silent corruption. The live b5551e job completed its first tell (told 33, generation 3, `last_generation` present). The 189-row rosse cohort claim reproduces with the exact command recorded in ISSUES.

## 2026-12-11 - Campaign closeout repair: scoring support, strict continuity, TuRBO/CMA-ME, gates and successor (CPU-only)

- **Status:** branch `task/closeout-scorer-queue-2026-12-10`, HEAD `4d4371c1` + this commit. Focused validation: 346 + 236 + 180 production-lane tests (0 failed; 6 BoTorch capability skips in the production lane) and 64 in the sanctioned bayes lane (0 skipped); four strict-resume checks, P1 gate admission and three night dry-runs exit 0. No GPU/solve/mesh/launch; the stale lock was not touched. Owner authorization for restart still required.
- **A (scoring):** Q-F is latent, not material - 127/127 P1 responses have full in-band impedance support, load 0, rank delta 0 on the 85 F rows. `home_w1_v1` semantics frozen; additive `fit_load_status`/`fit_size_status` support keys and an exact replay test (17) pin it. D-25.
- **B1 (continuity):** all four narrow runs are strictly resumable at HEAD (stored `spec_sha` reproduced, 0-dispatch replay, bit-identical pending-generation vectors). Fixed a resume-only `generation` double-advance (one guarded line) that would have refused the next chunk; bounded paid-work tails 7/7/9/9 recorded and compensated at staging (153/153/151/151 -> 160 physical). D-24.
- **B2 (TuRBO):** production `b5-journal-v2` verified (no defect); benchmark now journals exact x before evaluation with idempotent recovery; `bo/cohort.py` strict typed admission (normalize refusal, identity/dedup/constant/nonfinite, exact vs reconstructed) and one bounded fit retry. Archived rosse cohort 189 rows fits on reconstructed coordinates (the original crash is not byte-reproduced). `turbo_follow` consumes the admission and holds typed below 100 rows.
- **B3 (CMA-ME):** opt-in `cma-me-archive-v4-w1` (W1 H 75-85 / V 45-55, 1 deg cells) added; legacy v3 archives byte-compatible; mixed/swapped pairs refused. New `qd_n420_d5f6_w1.yaml` (150 valid) admitted.
- **C (orchestration):** gate receipts use actual valid unique rows and typed 0/75/124 classes; `resume_latest` requires an explicit pinned run (`--check`, no dispatch); lane coverage rejects double skips and pass+error; `night_status` labels F vs J; readout uses solved-mesh `size_feasibility` and support; promotion builds an explicit W1 candidate list plus native control; `turbo_follow` uses canonical W1. **Runner:** a protected advisory keeps polling (a later refusal storm still stops), NaN/Inf is a refusal, and the scoped protected-lanes file covers the four narrow configs only.
- **Successor:** `runs/nights/campaign_home_2026-12-11_r2/r3/r4.yaml`, manifest `docs/evidence/campaign_home_2026-12-11/SUCCESSOR_MANIFEST_2026-12-11.md`. r2 narrow continuation + verified resumes + TuRBO/CMA-ME W1; r3 compact/hybrids + fixed-pose installed controls; r4 conditional on the frozen 0.10 deg gate. V2A, W400-J and ATH held. No launch.
- **Backlog:** controller policy v2 (doc 12 historical section), strict `lib_shas {}` weakness, additive tail-reconciliation field, `home_w1_v1` knowledge registration. See ISSUES.

## 2026-12-11 - W400 close-out: D-15 identity, preflight hardening, geometry packet (CPU-only)

- **Status:** branch `task/closeout-scorer-queue-2026-12-10`, HEAD `be6b5eb4` + this commit; 180 focused tests pass; `ruff` clean; no GPU/solve/mesh/launch. Independent `horn-verifier` PASS after two audit rounds.
- **D-15:** `objective/replay.py` adds path-free `brief_content_hash` (`brief-content-v1`), source-file provenance and inline-brief handling; `rundir`/`campaign_size_policy` add the field additively; legacy `Brief.brief_hash`, the 12-char catalog hashes and score identity are untouched. 13-config Brief==dict matrix; the historical-provenance resume hazard is documented in `NOTES_FOR_SENIOR.md`.
- **Preflight:** seed-design hash + full generator-block hash, no-brief target/weights, `fitness`, warm-start/restarts, sigma/popsize/tolfun and more solver fields; malformed YAML is a reported load failure (exit 2); the four live control/CMA pairs remain `seed_baseline`.
- **Geometry:** nine W400 configs + three follow-ons (`v2p_broad`, `crowe_x_expanded`, ATH `s1/s2` research-only); 12/12 size policy and preflight exit 0; seed hashes unchanged; follow-ons geometry-only (v2p 81/15, crowe_x 96/0, ATH 96/0 via `resolve_geometry`).
- **Mapping:** `scratch/closeout_queue_2026-12-10/geometry/SUCCESSOR_QUEUE_MAPPING_2026-12-10.md` splits W400-J from W500-F and P3 carry-over; no successor YAML (would duplicate P3 or mix identities). The V2A non-CD reference is diagnostic-only.
- **Holds:** budget ruling, D-21 J/F successor decision, V2A hold/isolate, full-mesh for the two new arms, ATH cohort, stale GPU lock pid 39788 (not removed), tracked-vs-scratch brief path. Handoff: [W400 close-out](handoffs/W400_CLOSEOUT_HANDOFF_2026-12-11.md); ledger: [D-15/preflight](evidence/closeout_2026-12-10/D15_AND_PREFLIGHT_LEDGER_2026-12-10.md).

## 2026-12-10 (22:47 ET) - Signed fold study: provisional evidence preserved (CPU-only)
- 100/100 screen responses, 45 paired contrasts, 5/5 parity; W1 profile 816cb3e56efdf5dd. A/B and roll unbeaten on W1, finish V out3 3.394 -> 2.821 deg (H 75.73 +/-2.82, V 50.11 +/-2.25). Only three modified arms beat their parent's W1 worst RMS with both mean angles in the window; all finish. This qualifies item 4 of 07_GPU_QUEUE_REFILL (leading A/B locally stable, not every parent).
- Outward lower diagonal spectral RMS 41/45 and transition-region RMS 43/45; inward higher sampled minimum Re(z) and lower complex plane-wave reference mismatch 45/45. Dependent pairs, sparse 8 kHz screen, ideal source, no interior fields or causation, no universal geometry rule. Historical SHA 118fae69, no provenance sidecars, D-11 non-poolable; beak replay refusal unchanged.
- Evidence [fold study](evidence/fold_study_2026-12-10/README.md), audit.py + audit.json (per-arm hashes), [literature/next experiment](evidence/fold_study_2026-12-10/RESEARCH_AND_NEXT.md), [KH-045](knowledge/claims/KH-045_signed_body_sculpt_screen_tradeoff.md) unreviewed. Corrected Dong/Doc/Felix 2024 and verified Xiao et al. 2023 attribution without changing legacy source IDs. Cross-linked family cards and catalogs. Proposed area-preserving study and compact/diverse controls are HOLD, not staged. No GPU/mesh, queue, solver/scorer, contract or git mutation. Parent integrator to review shared docs before commit.

## 2026-12-10 (21:40 ET) - Phase 4.1-4.5 complete (WP7a placement); gate G1 verified PASS

- **Phase 4.1-4.5 (D-06, R-12..R-15; Agent S):** tests first, then `exact_triangle_box_v2` added
  additively to `system/boundarylab/collision.py` (v1 byte-identical), new `system/placement/**`
  (policy v1 record, F1-F4 predicates with witnesses, deterministic frontier), the phase-seed sign
  fixed to `arg(horn) - arg(woofer)` (diagnostic; not a stored identity), ~1.3 MB vendored fixtures,
  and `docs/evidence/placement_frontier_2026-12-10/`. Focused `tests/system/placement` +
  `tests/system/test_clearance.py`: **62 passed, 0 failed, 0 skipped** (junit
  `placement_phase4_reconcile.xml`); adjacent system suites 97 passed; mutation harness **8/8 killed**.
  Clearance tests no longer skip on the gitignored `system_runs/`. Two findings recorded in
  `NOTES_FOR_SENIOR.md`: a v1 edge-witness defect (v1 frozen; v2 corrects it) and a
  `test_assembly_pose.py` vendored-fixture patch for its owner.
- **Gate G1 verified PASS** by the independent verifier from primary artifacts: 1.1 revert recorded,
  1.2 parity log + bounded re-run identical, 1.3 allowlist tool-authorship proven byte-for-byte,
  1.4 refusal reproduced, 1.5 13/13 provenance tests, 1.6 cohort counts reproduced. Findings
  reconciled here: the committed beak probes now find the repo root from their own location
  (verifier F2), `phase0_state.txt` now carries the real 0.2 bytes instead of a command-less
  transcript (F4), and the latent parity-tool ambiguity gap is recorded as OPEN with its exact repair
  (F1). F3/F5/F6 wording tightened in the evidence files.
- **4.6 blocked** (edits `config.py`/mesher adapter; campaign live); G4 stays open until it lands.
- **First live sidecar cohort audit (D-11 in use):** 17 `provenance.json` entries so far. The 19:20 ET
  `s4_probe` records `M hornlab_search/search/cma.py` + `M hornlab_search/search/rundir.py` (the Q2
  edits were uncommitted when it started) — the only job with search-code dirty paths; Q2 adds only
  the sidecar write, not scoring. Every later job is search-pure (dirty paths are `system/` only, which
  the search does not import), so the campaign's search implementation is one state.
- Also in the follow-up commit: the G1 reconciliation artifacts themselves (runnable probe copies,
  the real phase-0 output bytes, tightened wording in `beak_identity.md`/`cohorts.md`).

## 2026-12-10 (21:38 ET) - D-13 adopted: project preset `ollama-cloud-flash`

- Owner answered D-13: adopt the working-tree preset. Committed `.opencode/oh-my-opencode-slim.json`
  (preset `ollama-cloud-flash`, models `ollama-cloud/deepseek-v4.1-flash`; preset blocks byte-identical
  to the umbrella mirror) and updated the AGENTS.md "Agent routing" line. Plugin validator `doctor`
  exits 0 and reports `[preset] ollama-cloud-flash ✓` for both project layers.
- The umbrella mirror `C:/Users/hunte/Hrns/.opencode/oh-my-opencode-slim.json` already contains the
  same preset blocks; that umbrella directory is a git repo with no commits yet (`.opencode/` is
  untracked there), so nothing was committed in it.

## 2026-12-10 (19:58 ET) - Parity 100 % identical; d6fb8c allow-listed by the tool; Phase 6 premise broken

- **1.2 parity rebuild (D-02, S-02):** 1148 designs, 1185 s, exit 0. `identical` every design with a saved mesh; `different 0`, `failed 0`, `ambiguous 0`; 6 `no_mesh` records. Per digest: 344c386e 14/14, 3ce85c 865/871 (+6 no_mesh), d6fb8c 200/200, 3c0e 63/63. Evidence `docs/evidence/closeout_2026-12-10/phase1_parity.md` (log is UTF-16).
- **1.3 allowlist:** condition met (every d6fb8c design identical) -> `--write-allowlist` run; tool added `d6fb8c3a1154be44…` (200 identical) and refreshed the counts/dates of `344c386e…` and `3ce85c…`. Hand edits: none. The generator digest stays `3c0e…`; the beak census still refuses (`beak_v1_identity_drift`), so C stays closed.
- **Phase 6 finding (D-09):** the four `C:/Users/hunte/Hrns/.hf_stage_hunter*` folders are already **empty** (0 files, Force-checked; last write 09:23-09:24 ET, before the plan was authored). This pass deleted/moved/uploaded nothing. The public HF dataset still holds `labs/hunter-4060/{manifest,text,solve,dataset}` tars; `manifest-000.tar` restored with `dataset/MANIFEST.json` byte-identical (sha256 `96950827…`). A full content restore (1.9-2.2 GB per tar) is an owner decision. `F_SUMMARY.md`, `f_manifests/` (zero-line manifests).
- Phase 4 (WP7a placement) delegated to `horn-systems`; it is editing `system/boundarylab/collision.py`, `system/crossover_study.py` and `tests/system/test_clearance.py` in its own scope (not part of this commit).

## 2026-12-10 (19:40 ET) - Code agent: S.3 green, Q2 provenance sidecar, phases 0-2.2 recorded

- **S.3 (D-21 G-S3):** full offline suite `runs/junit/closeout_S3_full.xml`: 7440 passed / 58 failed / 40 skipped / 4 errors in 574 s; ID-level vs `baseline_2026-12-01.xml`: **0 new failures**, 13 baseline failures now pass. The 62 non-pass IDs are the BoTorch/gpytorch capability group for the bayes lane (D-04); one new capability skip (`two_way_library[turbo]`). Evidence `docs/evidence/closeout_2026-12-10/S3_full_suite.md`.
- **Phase 0:** 0.2 digest `3c0e0079...` + True; inventory 1148 designs, multi_digest 0; grid diff empty; PRs #85-88 MERGED, #89 CLOSED. 0.5 worktree inventory written (build lane 124 untracked STEP; cleanup/explorer clean; hungry-sinoussi branch not in main). 1.1 ISSUES P0 re-apply closed WONTFIX (D-02).
- **Q2 (D-11) provenance sidecar:** `rundir.write_run_provenance()` -> `<run_dir>/provenance.json` (`hornfab-run-provenance-v1`, one entry per start/resume: git head/branch/dirty/porcelain sha/scoped dirty paths, import path, interpreter, generators-tree sha256, family digest, config sha, path-free brief hash; best effort, never raises). Wired at `cma._prepare`, the CLI verify new-run block and `gui.study_jobs.prepare_verify_run`; `run.json` keys unchanged. 13 new tests; `--target search` 1182 passed / 47 failed / 27 skipped / 4 errors in 649 s, all 51 non-passes the pre-existing BoTorch capability group (51 in the same 128 files in S3; 18/18 captured IDs match; full-suite rerun is Phase 2.3).
- **1.4 (D-03):** beak_v1 strict intake: 201 distinct knob vectors -> 200 distinct rebuilt designs (0 collapsed); the only recorded-vs-rebuilt diff is `params.grid.rows.parent_rows.implementation_sha256` (historical 3ce85c/d6fb vs today 3c0e) -> typed refusal `beak_v1_identity_drift`; C stays closed. Evidence `docs/evidence/closeout_2026-12-10/beak_identity.md`.
- **1.6:** 130 runs in 2026-12-09T20:00Z..2026-12-10T23:59Z; 118fae69 (102), 0d1e30f6 (17), 23ccca8b (3), a0d75877 (8); the first three non-poolable per D-11. `cohorts.md`.
- **2.1:** install-check.yml run 48679533370 **success** on macOS + Windows (3m10s); doctor 12 checks, 2 failed = backend + gpu (the allowed set); versions in `phase2_install_check.md`.
- **2.2:** `tools/agent/lane_coverage.py` (union coverage, capability/env-gate classes, `--routed ID=ISSUE`) + 9 synthetic-XML tests; the two real full-suite lanes wait for an idle machine.
- **1.2** native parity rebuild running (`parity_rebuild.log`); allowlist write only if every design is identical.
- Campaign paused by owner at 19:22 ET (`runs/nights/campaign_home_2026-12-11_p1/PAUSE`) so this commit is the single code state the campaign resumes on; PAUSE removed after the push.
- Also in this commit: the D-07 `mounting.aperture_blend_mm` owner amendment in AGENTS.md (Phase 4.6 precondition; sanctioned key, default 0 unchanged).

## 2026-12-10 (19:20 ET) - Home campaign LAUNCHED (owner yes)

- `campaign_home_2026-12-11_p1..p4` launched 19:20 ET, controller pid 22700, log `runs/nights/queue_campaign_home_2026-12-11.log`; pre-launch lanes free, VRAM 1146 MiB. First jobs: disk gate (admitted), `s4_probe` (scorer end-to-end) then `g_s4`.
- Code freeze on imported `hornlab_search/` while it runs; code agent continues tests/docs and Q1-Q3, splice HF/source/TuRBO items after.
- CODE_MAP: `search/home_fitness.py`; INDEX: campaign manifest; ACTIVE_STATE: live night.

## 2026-12-10 (20:00 ET) - 4-night Home campaign staged for sign-off (NOT launched)

- `docs/evidence/campaign_home_2026-12-11/MANIFEST.md`: nights p1-p4 (~3.5-4 days), upgraded scorer on
  every new search, ~half the search time on sub-420/sub-400 arms, matched v11-vs-fitness pilot,
  Crowe-neck pilot, CMA-ME, TuRBO, Crowe-X, biradial, 500-class hybrids, horn+woofer installed controls.
  Pausable (chunked resumes + PAUSE file). Dry-run exit 0 for all four; size admission all pass.
- Archive W1 scan (22,538 solves): no sub-400 design <= 3 deg; best <=420 is 2.75 deg; V 45-60 or H 70-85
  windows add nothing at <=420 mm; the H plane limits narrow horns. HF/source brackets not staged.
- Refill night (07) superseded.

## 2026-12-10 (19:10 ET) - Phase S upgraded Home scorer; plan split between a code agent and the queue agent

- **Phase S (D-21, owner yes):** opt-in `search.fitness: home_w1_v1` (`search/home_fitness.py`;
  config parse; evaluator hook after size5). F = W1 A1 + load hinge/3 + angle miss + size5, capped
  500; unmeasurable 700; failures 1000; v11 J kept in `terms.J_v11`. No objective version.
  AGENTS.md owner amendment sanctions the key (and `mounting.aperture_blend_mm`).
- **Evidence:** 8 unit tests; screen->verify |dF| <= 0.011 on five verify leaders; Spearman(F, W1)
  0.96 vs 0.47 for J on cma_a; size-policy admits it; targeted 335 passed / 0 failed / 0 skipped.
  Full offline suite (S.3) and GPU gates S4/S5 open.
- **Plan:** Phase S placed before any GPU queue; D-21 rewritten (corrected, non-circular acceptance);
  `08_CODE_AGENT_HANDOFF.md` hands phases S.3 and 0-6 to a second local agent with file ownership,
  two-agent git rules and a no-runtime-edits-during-a-night rule. Queue work continues separately
  (campaign gate script `docs/evidence/campaign_home_2026-12-11/gate.py`).

## 2026-12-10 (evening) - Home goal met at verify tier under W1; refill queue staged, NOT launched

- **W1 readout** (CPU, `HOME_POLICY_V1`, first connected -6 dB width) of the verify-tier responses
  the `ig_promote_*` jobs already produced: `04d3561b8b20` 479 x 317 x 275 mm, H 77.46 +/- 1.77,
  V 50.85 +/- 2.18, worst-plane RMS **2.18 deg**; `d22f9a6d46cd` 2.21; `cd7f1fa3199c` 2.40;
  `63e75b9a7af8` 2.43; `8cebebf89fe7` 2.52; `d029476d576b` 2.85. The ISSUES goal (<= 500 mm,
  windows, <= 3 deg per plane on the finer grid) is met in simulation (ideal source, unbaffled).
- **Fitness misalignment:** Spearman(J, W1 worst RMS) 0.47 (cma_a) / 0.58 (cma_b); 0.57 / 0.70 after
  an offline re-score under the home-goal brief. cma_a's best W1 by thirds 2.04 -> 2.13 -> 2.10; its
  J winner beats its own seed by 0.03 deg. Resumes not staged.
- **Refusals recorded:** the home-goal brief fails size-policy admission for search (J 1225 > half
  the refusal penalty); every v2f `g_roundover_mm` > 0 on `d029476d576b` fails the meridian guard.
- **Staged, not launched (owner hold for a parallel plan review):** `runs/nights/refill_home_2026-12-11.yaml`
  - `hyb_ab` / `hyb_ba` knob-union hybrids (11 free, reseed brief, 150 evals each) + verify top 3 +
  W1 readout; size5 admission, shape check, geometry preflight 64/64 and dry-run exit 0. Evidence
  `docs/evidence/refill_home_2026-12-11/`; plan `07_GPU_QUEUE_REFILL.md`.
- **New decisions:** D-21 V12-A integrated as a gated research fitness (no V12 code existed; A1 = W1;
  Phase 3b); D-22 8-inch / dual 6-inch woofers deferred until the 10/12-inch pairing is dialled in.

## 2026-12-10 (close-out) - senior decisions made and hardened into an executable plan

- **Status:** docs only. The owner asked for the senior decision packet's owner questions to be
  decided and turned into a plan a lower-reasoning orchestrator can run to completion. New package
  [`docs/plan/closeout_2026-12-10/`](plan/closeout_2026-12-10/00_README.md): D-01..D-20 decided
  with repo and external grounding, Phase 0-8 runbook with exact commands and gates, science
  rulebook R-01..R-16, paste-ready agent briefs naming the skills each agent loads, acceptance
  templates, sources with access levels (E1-E33; a Sonnet web-research pass, claims re-checked).
- **Key decisions:** permanent `grid.py` revert (`3c0e...` is the identity; performance changes ship
  as new versioned modules); `beak_v1` cohort = bounded repair (distinct rows collapse to one
  re-materialised hash, so first suspect the intake reconstruction) with typed refusal fallback;
  two validation lanes proved by union coverage (`tools/agent/lane_coverage.py`, to write); W1
  first-connected -6 dB width is the headline (outermost = diagnostic), V band from 1600 Hz
  approved, W3 policy ids derived from W1; WP7a placement policy v1 values fixed; new
  `mounting.aperture_blend_mm` key via a dated amendment; run provenance sidecar `provenance.json`;
  F verify-only; install-check dispatch; ranking across campaigns by W1, never J.
- **Verified at authoring:** digest `3c0e0079...` accepted; lanes free, no running job;
  `home_extension_2026-12-09` finished 11:59 ET exit 1; TuRBO failures are `GP fit failed:
  ModelFittingError` and `GeneratedSpace.normalize: design was not produced by this space`;
  `_phase_alignment_seed` sign is opposite to the WP7a/DspPoint contract; OpenCode preset in the
  working tree is `deepseek-flash` (doctor exit 0), contradicting AGENTS.md (owner choice, D-13).
- Updated: ACTIVE_STATE pointer, INDEX, integration-ledger post-merge status note, packet header
  (decided + errata: commit `58b5a5a5`, checklist S-01..S-13). No code, GPU, install or deletion.
- **Next:** Phase 0 steps 0.3-0.5, then Phase 1; the GPU queue refill (`07_GPU_QUEUE_REFILL.md`) is
  researched and staged next, not launched.

## 2026-12-10 (later) - evidence and research artifacts committed for handoff

- Added the waveguide RFC, the integrated Opus Rev2 dossier/plan/WP7a/oracle, the archive scoring
  audit, the AudioHorn follow-on, the Home extension/next/integrated evidence, the reseed
  logs/configs and the 2-inch brief. Docs/evidence/examples only; no runtime code change.
- Queue at commit: the audiohorn follow-on (`long_roll24`) is live; these files are a snapshot.
- Branch state: canonical `0d1e30f6` plus this docs commit; Explorer and the build lane carry the
  W0-W3/WP7a implementation slices. Merge/reconciliation is the next step.

## 2026-12-10 - infrastructure regression adjudication: P0 revert, capability lanes, provenance

- **P0 generator identity (actual regression, reverted).** `23ccca8b` changed the report-only `_cross_row_min_distance` in `design/generators/grid.py`, which is hashed by `cd_backbone_rows_family.implementation_digest()`; the `rows_bb_v1` digest moved `3c0e0079…` → `e339ec0a…` and 32 saved designs carrying `3c0e…` were no longer accepted. `grid.py` was restored from `a0d75877`; the digest is again `3c0e…` and accepted. Inventory: 1117 `rows_bb_v1` designs — 871 `3ce85c…` + 14 `344c386e…` (parity-backed), 32 `3c0e…` (restored), 200 `d6fb8c…` (pre-existing `beak_v1` parent-rows gap, not from this pass). No fingerprint was whitelisted and no provenance check weakened. Re-applying the optimisation requires `tools/geometry/rows_bb_replay_parity.py --write-allowlist` on an idle queue.
- **D1 interpreter architecture (no install).** Production `.venv` unchanged. Sanctioned `bayes-venv`: numpy 2.5.4, scipy 1.18.1, torch 2.14.1+cpu, botorch 0.18.1, gpytorch 1.15.2, cma 4.5.0; no numba/ribs. Production has numba 0.68.0, llvmlite 0.50.0, ribs 0.12.0. The default dry-run would add numba 0.68.1; the production-matching pin is numba 0.68.0. Pinned additive wheel set + SHA-256, pre/post inventories, backend/thread capture and rollback (no-op, nothing installed) are recorded in `docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`; artifacts under `runs/junit/`. No third environment, no backend change, no optimizer switch.
- **D2 capability lanes (implemented).** `tests/conftest.py::optional_capability` + `tests/test_capability_gate.py`: a reduced-capability lane skips with the capability name; `HORNLAB_REQUIRE_CAPABILITIES=1` makes a missing mandatory capability FAIL. Measured on `bayes-venv`: 5 skips/exit 0 reduced, 5 failures/exit 1 required; main `.venv` runs them.
- **D3 scientific provenance (verified).** `tests/test_metric_policy_provenance.py` proves the 2026-11-12 evidence payloads self-verify from their own bytes, a frozen v4 policy with a stale `scalar_v8` digest still measures identically, and tampered bytes with an old wrapper hash return typed `capability_missing`. v8 no longer advertises `oa_excess_raw`; v7 and frozen v1 schema unchanged. `search/evaluate.py` differs from `HEAD~` only by its three BOM bytes.
- **D4 integration (targeted verified; offline compared).** Production-lane complete offline suite on the reverted tree: **7410 cases, 58 failures + 4 errors = 62 bad, 40 skipped, 7308 passed, 614.2 s, exit 1**, peak RAM 100% / CPU 82% / Python WS 14.43 GB. Exact ID comparison vs `runs/junit/baseline_2026-12-01.xml`: **0 new failing IDs, 14 resolved**; all 62 remaining are the known BoTorch-capability group absent from `.venv`. Native category collected **323** tests; execution is separately authorized and queue-idle gated. Targeted set (cancel routing/GPU ownership guard, corridor caption, provenance, v8, cache audit, pin refusal, capability gate, grid/replay, QD) passed 141/141, exit 0. No active campaign was interrupted; the `home_extension` night remained live.
- **Release posture:** verified fixes = P0 revert, D2 gate, D3 provenance, targeted D4, docs/archival. Unresolved compatibility = 200-design `d6fb8c…` gap; P0 optimisation re-application. Environment limitation = unified fully provisioned lane not installed (D1) and native not executed. Actual regression = the `23ccca8b` grid digest change, now reverted. No merge into `main`.

## 2026-12-09 - integrated Opus architecture review deposited (review only)

- [Revision 2 dossier and reference oracle](handoffs/acoustic_intelligence_2026-12-09/README.md) added to the working tree. Consolidates V12, Astra and system-placement research. HAL oracle self-test: seven synthetic fixtures, 12/12 intentional output mutations rejected; no production integration or new acoustic solves.
- Owner design intent: jointly optimize relative vertical spacing and signed depth for low required acoustic alignment delay subject to mechanical/acoustic feasibility; protect through production-path regression and CI. WP7a is a review assignment, not approval to edit active runtime or dispatch jobs.

## 2026-12-09 - test-infra button-up: BOM, v8 diagnostic, cancel route, grid memory, interpreter decision

- Closed the remaining December 2 infra items against the newer HEAD (`a0d75877`), not the stale handoff. Four focused lanes, CPU-only with the five thread caps while the GPU reseed night was live. No full suite was launched: the night holds the lane, so the last integrated run (`runs/junit/integrated_2026-12-02.xml`) plus focused coverage is the evidence; re-run the integrated suite before a merge claim.
- **BOM (fixed):** `hornlab_search/search/evaluate.py` lost only its 3 BOM bytes (`old[3:] == new`), unblocking `git_gate` and the AST-based cache audit. **v8 diagnostic (fixed):** `oa_excess_raw` is no longer declared by v8 (v8 has no H12 knob; it was always `NAN_TERM_FILL`); v8 stays unregistered, v7 unchanged, and the weighted/no-load/default invariants are asserted. **Pin refusal (clarified, not relaxed):** the real-package error now names the offending library and the `[crosscheck]`/explicit-pins remedy; `_HEX40 or _HEX64` acceptance is unchanged.
- **Solve-design cancel (wired):** `StudySolveDesignJobs.cancel()` was already ledger-only; the server now routes a bare `job_id` through `owns_job`, refuses an id present in both ledgers with 409, keeps CPU cancel (ownership + confirmed-child terminate) unchanged, and never signals a solve child. 32 focused tests pass.
- **Grid memory (fixed):** `_cross_row_min_distance` is now blockwise and bit-identical; N=6664 temporary drops 1065.8 MB → 23.0 MB, sampled peak RSS 1799.7 MB → 69.5 MB, median wall 1.55 s → 0.85 s. 162 grid tests pass.
- **QD portability:** `tests/test_rolled_family_workers.py` now uses the repo-standard `pytest.importorskip("ribs")` on the QD branches only; `bayes-venv` exits 0 with 5 skips, main `.venv` still runs them. The plain CMA branch remains ungated.
- **Interpreter decision (owner action):** `ribs==0.12.0` dry-run inside `bayes-venv` is additive only (no numpy/scipy/torch change; numba 0.68 supports Python 3.12/NumPy 2.5). Recommended: `pip install ribs==0.12.0` in that venv, or a `.[bayes,qd,dev]` validation env. No dependency was installed in this pass. Full record: `docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`.
- Note for provenance: `scalar_v8.py` is hashed into `bo.metrics.freeze_metric_policy` code identity, so **future** frozen policies get a new `code_sha256`; old payloads still self-verify and mixed cohorts refuse. No historical row was rewritten.

## 2026-12-08 (night) - Home reseed after the running audit

- **Status:** existing audit night remains active. A detached controller is waiting for its runner to finish. The reseed uses the 80 × 50° strict-constancy brief with equal H/V weight and a 2-inch sibling. See [reseed evidence](evidence/reseed_2026-12-08/README.md) and [current state](ACTIVE_STATE.md).
- Audited 755 run folders. 644 configs had no active constancy. Replayed 85 of 98 selected Explorer responses completely under a matching driver brief.
- Eight CMA configurations across six families passed policy and screen/verify mesh checks. The 21-job plan includes conditional TuRBO with 100 unique rows from one new CMA task, and finer-grid verification of the three best screen designs per family.
- Reviewed rollover, mouth, RX/ATH throat and X-section research. Compatible, single-mechanism trials are staged in the [geometry follow-on](evidence/reseed_2026-12-08/GEOMETRY_FOLLOW_ON.md).


## 2026-12-10 - W3 score-evidence identity module (branch `explorer-live-2026-12-08`)

- **Bounded W3 slice implemented.** New `hornlab_search/explorer/score_evidence.py` (995 lines) and
  `tests/test_explorer_score_evidence.py` (19 tests). It defines the versioned score profile
  (`score-profile-v1`, resolved v11 weights including nested CD terms, target, brief, envelope,
  support/measurement policy revisions and a source-hashed scorer manifest), the artifact identity
  (`content_digest` + immutable `response_sha256` + tier/design/grid/dims context), strict tier
  selection, per-term evidence support and admission, target-box size correction exactly once,
  retained native IDs, and the release validation/pin/rollback contract.
- **Validation:** `19 passed in 0.75 s` (focused, project interpreter). No DB, archive, GUI,
  production migration, GPU or native work.
- **Not wired:** the live Explorer DB/index, the GUI, and C's study store do not consume the module
  yet. `SUPPORT_POLICY_REVISION = "explorer-support-v1"` is a declared placeholder until W1's
  `home_measurement.py` freezes the real revision.
- **Next executable:** W1 support-policy revision, then wire `build_profile`/`build_result` into the
  W3 score store and the existing live-index migration; do not publish or backfill before the
  acceptance gates.

## 2026-12-10 - Consolidated integration handoff and release ledger (branch `explorer-live-2026-12-08`)

- **Status:** docs-only. New `docs/handoffs/INTEGRATION_HANDOFF_2026-12-10.md` reconciles the
  December 9 specialist conversations into the existing W0-W10 / WP7a / WP12 / build-lane A-H /
  Explorer / C / R-SOLVER ledger. No code, GPU, dependency, install or merge change.
- **Live state recorded:** canonical `23ccca8b` dirty with the staged `grid.py` revert; extension
  night `home_extension_2026-12-09` live (`cma_roll`); Explorer `db71fc1a`, build lane `815d47c5`,
  cleanup `ea59bb29` all CI green; PR #85/#89 red on the corridor caption.
- **P0 release block:** `rows_bb_v1` digest `e339ec0a…` is not in the replay allowlist; the 195
  top-level parity designs were proven under `3c0e0079…`; 32 nested `beak_v1` parents carry
  `3c0e…` and 200 `iwar_beak_pm5` parents carry `d6fb8c3a…` (never allowlisted). The staged revert
  is a candidate remediation, not release proof. Campaign import provenance: `grid.py` mtime
  23:43 ET vs `cma_roll` start 23:17 ET, so `cma_roll` imported the optimization and later
  `apex`/`beak` will import the revert.
- **Validation:** ADR-D2 capability gate fails 5/13 correctly in the no-ribs bayes lane; package
  metric tests 12 passed in the BoTorch lane; targeted grid/v8/rolled/corridor 75 passed and the
  only failures were package tests on missing `gpytorch`. No fully provisioned local lane; CI is.
- **Owner decisions:** TEST-D1 interpreter, P0 remediation path, beak cohort, WP7a policy, W1/W3
  schema, W4 replay authorization, F deletion/relocation, E install trigger.
- **Not done:** native parity, wrapper-level parity, full offline/native baseline comparison, PR
  reconciliation, merge.
- **Checkpoint 2026-12-10:** the ledger now carries verified status and commits for the release
  candidate (`0d1e30f6`), W0 nested parity tooling (`779d0832`), the beak census negative
  (`54bbd0b6`), W1/W2 (`2b4bfd25`) and W3 (`16eac251`); native parity, the `d6fb…` wrapper
  identity and the W1/W3 seam remain open.

## 2026-12-09 (evening) - Explorer live-index hardening; the CI-only goals-file failure fixed

- **Status:** branch `explorer-live-2026-12-08`, worktree `hornfab-explorer`; 179-test Explorer
  verification set green (174 before + 5 new) and `tests/test_targets.py` 49 passed after the fix.
  No GPU; the reseed night held the GPU lock throughout, so no full-archive sweep was run here.
- **Full offline suite (local):** 7247 passed, 58 failed, 91 skipped, 4 errors in 490.84 s. Every
  failure is the known environment-only missing-`gpytorch` BoTorch set (`capability_missing`); CI on
  the previous head failed only the goals-file test below, and no file touched by this pass is in
  the failure list. Nothing was installed to change the result.
- `LiveView` now publishes `(snapshot, revision)` as one attribute, so a reader cannot pair a new
  snapshot with an old revision. `status()` adds the recorded `sealed_revision`.
- `/api/explorer/live` degrades on an unreadable or crashed database (`available: false` with the
  reason) instead of returning a 500, and the GUI warm-up starts the live index/view before the
  published generation, so a checkout with live rows but no sealed snapshot still has a live view.
- New tests: HTTP route (ready/deferred/index-less/crashed), LiveView single-flight and whole
  publish, `seal()` -> published reader -> DI companion index, a `LIVE_LOGIC` bump re-read, and a
  schema-column migration on a populated DB. Evidence:
  [HARDENING_2026-12-09](evidence/explorer_live_2026-12-08/HARDENING_2026-12-09.md).
- **CI reconciled:** the previous head failed only
  `test_from_dict_round_trips_example_targets[explorer_goals.yaml]` with `KeyError: 'target'`;
  `examples/explorer_goals.yaml` is a goals list (`hornfab-explorer-goals-v1`), not a brief, and is
  now excluded from that parametrization beside the other non-brief examples YAMLs.
- **Not done:** WP3 per-goal J (needs the owner's go-ahead and an idle queue), WP4/WP5/WP6; no
  real-archive perf re-measure; no merge.

## 2026-12-09 - Successor orchestrator handoff written (branch `explorer-live-2026-12-08`)

- **`docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md`** carries the next session: reading order,
  non-negotiable rules, the verified state of all three branches, exact verification commands, the
  remaining work packages with their frozen acceptance tests (WP3 scoring, WP4 groups/ties, WP5 tie
  margin, WP6 two-way intake, C admission, F data safety, H 3-7, E dispatch), an expand/harden list,
  a four-wave parallel plan, the owner decisions still open, the skill/grounding table, a definition
  of done and a ready start prompt.
- **Current heads at handoff:** Explorer `4909a87d`, build lane `35bf9b3f`, cleanup `ea59bb29`;
  tag `pre-cleanup-2026-12-08` -> `54e608c8`; draft PRs #86/#87/#88. No merge.
- **Handoff edits after the first push:** heads are labelled verified work commits (any later commit is handoff text), and the build-lane handback is named as a path with its branch so the reading order has no dangling link before merge.
- **Open conflicts restated there:** the two home-brief identities (band 900/tolerance 0.0625 vs
  band 350/0.165), `objective/replay.py` path-dependent brief hash, old study packages refusing after
  the BOM fix, the untracked STEP B-reps, and the owner-only cleanup list.

## 2026-12-09 - Explorer live index (branch `explorer-live-2026-12-08`)

- **Explorer is live over every solve, server-side.** New `hornlab_search/explorer/live.py`: a
  derived SQLite index under `runs/explorer/live.db` (WAL, one OS-locked writer, batched commits)
  follows every `<tier>/designs/<hash>/` folder. States partition all 65,955 folders with a reason
  each: scorable 33,862, band_short 15,966, duplicate 7,470, refused/failed 8,447, pending 210.
  First full sweep 381 s; materialised query view 6.3 s; query latency at parity with the published
  snapshot (3.1 s vs 2.4-3.3 s on the owner's 500 mm steadiness query). Source: read-only.
  Evidence: [explorer_live_2026-12-08](evidence/explorer_live_2026-12-08/README.md).
- **R8 fixed:** each occurrence now carries the brief name, driver exit radius, source cap,
  symmetry and solve distance read from the tier's `config.yaml`; the snapshot's empty brief field
  was a `run.json` artefact, not missing data.
- **Coverage proved:** the live index holds every key the published generation has (0 missing) plus
  the 64 DI solves that finished after it, so the page cannot lose a horn by switching to live rows.
- **Two-level folder signature:** a 60 s sweep compares only the folder mtime (cheap); the daily
  sweep also re-stats every evidence file, which is how an in-place `metrics.json` rewrite is caught.
- **`query.Snapshot` can be built from state** (`Snapshot.from_state`), so ranking, cards and the
  home-goal steadiness sort run unchanged over live rows. The published-generation loader is
  untouched; a `gen` pin still refuses a missing generation.
- **One writer, verified.** A second indexer is refused by an OS lock that a crash releases; a
  second GUI only reads. `tests/test_explorer_live.py` kills the sweep at twenty different batch
  points and every rebuild is identical to a clean build.
- **Final home brief registered** (`examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml`):
  H 75-85 from 900 Hz, V 45-55 from 1600 Hz, equal H/V weight, strict constancy (weight 2,
  tolerance 0.0625), 500 x 390 x 300 mm soft envelope. Owners table reproduced (0.17/0.33/0.50/1.00);
  under the registered brief a random 45-55 V beam costs 2.556 J and a jumping one 8.000 J
  ([rules and reasons](evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md)).
- **Below-knee rule made testable** (BK-1 scored: V >= 45 deg below 1600 is free, narrowing charged;
  BK-2/BK-3 reported). **Finding: none of the best 500 mm horns follows the woofer below the knee**
  (V at 900 is 10-20 deg too narrow vs the installed cone's -52..-66 deg/oct); expressing BK-3 needs
  a new objective term, so it is reported, not coded.
- **Recommended mouth height 390 mm** (knee 1198 Hz, null at 900 Hz 32 deg tight layout); 300-330 mm
  only if the woofer match outranks CD range.
- **Driver routing decided:** 1/1.4/2-inch lists by recorded `driver_exit_radius_mm`, "any" is an
  aggregate only, 2 m and 10 m never pooled ([explorer_goals.yaml](examples/explorer_goals.yaml)).
- **Preregistered 500 mm wobble search** (150 valid, family `fav008_roll_v2`, sigma0 deferred to the
  preflight sweep): [plan](plan/HOME_500MM_WOBBLE_SEARCH_PREREGISTRATION_2026-12-08.md). Nothing launched.
- **Identity defect found and reported, not fixed:** `objective/replay.py::Brief.brief_hash` hashes
  `raw["path"]`, so the same brief hashes `ce69cabf...` relatively and `ed9ffa56...` absolutely
  (two other `brief_hash` helpers strip `path`). Exact patch and repro in `NOTES_FOR_SENIOR.md`;
  objective/ is the main session's file.
- **Sweep cost after profiling: 12.5 s** for a routine folder sweep of 1,547 tiers (discover 2.4,
  tiers 6.3, fold/digest 2.6) and **2.9 s** for an active sweep, down from 326-560 s. Two real
  defects were found by cProfile, not guessed: PyYAML parsed every tier config before the reuse
  check (270 s of a 300 s sweep), and a leftover unconditional design listing plus a full
  `studies.sqlite3` glob ran on every cheap sweep.
- **Explorer visuals shipped** (separate worker, gui/static only): software z-buffer card renderer
  (smooth normals with crease split, dark bore/throat, mouth lip; renderer median 8-10 ms, p90
  <= 14.7 ms), run-page isobar maps with a solved-frequency caption, and the run page's response /
  DI / impedance / wall-section / score-term / balloon charts on the horn page. 12 screenshots at
  1440 and 390 px in both themes under
  [explorer_visuals_2026-12-08](evidence/explorer_visuals_2026-12-08/README.md); run page unchanged;
  node harnesses pass.
- **Live strip and accounting on the page:** "up to date N", "N new horns - show", "this page is N
  revisions behind - refresh", plus a collapsible "every solve accounted for" table with the state
  counts and the recorder's top reasons, fed by `/api/explorer/live`; display only, never a ranking
  change. A pinned `gen` page shows neither. `HORNLAB_EXPLORER_DB` lets a development GUI read a
  database kept outside the checkout.
- **Not yet done:** per-goal scoring in the index (the goals file exists, the brief is registered,
  nothing scores it yet). The indexer is started by the GUI as one detached below-normal-priority
  process unless `HORNLAB_EXPLORER_INDEXER=0`; `seal` publishes through the proven builder.
- **Cross-lane conflict, not resolved here:** the main session's reseed campaign has its own home
  brief family `examples/briefs/home_two_way_2026-12-08/` (tracked in the main checkout, not this
  branch) with a different identity from ours: `band_lo_hz 350` vs 900 and constancy tolerance
  0.165 vs 0.0625, so the same horn has a different home J under the two files (their jump costs
  1.515 J, ours 8.000 J). `examples/explorer_goals.yaml` points at THIS branch's brief only. The
  owner/main session must pick one identity before any J is compared across the two campaigns.
- **Audit numbers re-checked independently** ([AUDIT_RECHECK](evidence/explorer_live_2026-12-08/AUDIT_RECHECK.md)):
  the knee medians 1564/1198/1046 Hz and the 2.5 vs 0.5 dB ripple reproduce exactly; the spacing
  figures are the *tight* 12-inch layout (the case geometry gives 34/30/27 at 900 Hz); the installed
  12-inch cone is H 106/V 122 at 900 Hz over 11 cases; the box widening is +3..+16 degrees, not a
  flat 5; `08_steadiness.py` uses a different knee rule (1763/2269 Hz) that must not be mixed with
  10_height's.
- **Running:** the overnight `audit_library_2026-12-08` GPU queue was still live; no GPU work was
  done for this branch and all edits are in `C:/Users/hunte/Hrns/hornfab-explorer`.


## 2026-12-10 - W0 nested parity tooling and WP7a oracle harness

- **W0-PARITY (tooling complete, native run gated).** `tools/geometry/rows_bb_replay_parity.py`
  now scans nested wrapper parents (`beak_v1`), collects every `rows_bb_v1` digest, reports
  multi-digest designs as ambiguous, accepts `--runs-root`, and adds a read-only `--inventory`
  path that never imports the mesher. Canonical inventory: **1117 designs** — 195 top-level
  `rows_bb_v1` + 922 `beak_v1`; digests 871 `3ce85c…` + 14 `344c…` + 32 `3c0e…` + 200 `d6fb…`,
  0 ambiguous. No digest was allow-listed and no provenance check was weakened.
- **WP7a regression harness (first slice).** The delivered independent oracle is vendored at
  `tests/system/fixtures/placement/hornfab_placement_regression_oracle.py` with its source path and
  SHA-256; the body is byte-identical to `d8e6cffa…3863`. `tests/system/test_placement_oracle.py`
  runs `--self-test` and a mutation-rejection case: **4 passed in 0.20 s**. No production placement
  code, no gate wiring yet.
- **Tests:** W0 tooling **5 passed in 0.37 s**; WP7a harness **4 passed in 0.20 s**. No native,
  GPU, install, archive write, campaign edit or merge.
- **W1/W2 (research kernel, not wired).** New `metrics/home_measurement.py` and
  `search/fitness_transform.py`: resolved Home policy, signed connected first crossings, raw
  support/gap checks, clipped log-frequency trapezoid mean/RMS/miss, typed statuses, equal-plane
  worst-RMS order; product admission and bounded search fitness kept separate. Focused
  `tests/metrics/test_home_measurement.py` + `tests/test_search_fitness_transform.py` +
  `tests/test_metrics_beamwidth.py`: **72 passed in 0.89 s**. No production objective, version,
  DB, Explorer, BO or GPU wiring.
- **Open scientific choice:** SCORING_REVIEW A says multi-lobe cases retain outermost width; the
  Opus plan §2.2 says connected main lobe with islands counted. Implemented connected width as the
  measured value with outermost retained as a per-bin diagnostic; product admission refuses
  multilobe rows. The integrator/owner must confirm which value the Explorer/ledger headline uses.
- **C census (negative qualification):** `iwar_beak_pm5` has 300 compatible rows, but both the 100
  `3ce85c…` and 200 `d6fb…` groups re-materialise to a different recorded design hash
  (`b0ef6e6d3ba3`/`24f2c40a1687` → `364907608d2`). The accepted 100-row cohort is **not** usable;
  an explicit selection cannot be qualified until the `beak_v1` wrapper recipe/version identity is
  fixed. Do not force the cohort or replay stored J.
- **Next executable:** on an idle queue with native authorization, run
  `python -B -m tools.geometry.rows_bb_replay_parity --write-allowlist` in the canonical checkout.
  It must prove the 195 top-level and 922 wrapper designs; `d6fb…` is added only if every design is
  byte-identical. The `3c0e…` group is current after the release revert.

## 2026-12-09 (owner adjudication) - task identity keeps fixed values, links and the feasible space

- **Owner decision 1 applied.** Starting coordinates of searched knobs and optimizer treatment are
  not identity. Fixed parameter values (`search: false` pins), `search.links`, normalized bounds,
  family, generator/shape law, mesh, solve, mounting, grid and the resolved brief content ARE
  identity. `_task_identity` now resolves the `DesignSpace` and removes only the searched
  coordinates from the resolved seed; a start arm and its parent remain one training task, and a
  re-serialised or re-spelled config no longer changes identity.
- **Tests replaced** by `test_task_identity_keeps_the_space_and_drops_only_start_and_treatment`:
  a nondegenerate active-coordinate start (middle of its own range) is the same task; budget/RNG
  seed treatment is the same; two different pinned values differ; an added parameter link and a
  changed link scale differ; a brief change and a narrowed bound differ. The old Klangfilm case
  changed a fixed parameter with identical bounds and proved nothing.
- **Verified:** new file 6 passed in 165.88 s (project venv) and 182.68 s (existing gpytorch
  1.15.2 / botorch 0.18.1 venv); focused registry/package set 72 passed, 5 skipped in 13.21 s.
- **Not changed:** package/dry run still stop at the real BO pool gate; no `bo/` work here.
  Owner decision 4 authorizes a staged `beak_v1` provider pilot after its strict census.

## 2026-12-09 - Bayesian admission: registration closed, package blocked by the real BO pool gate

- **Status:** branch `build-lane-2026-12-08`, work package C is **partial**. Registration and
  identity gaps are closed and proven on two v11 families; package and dry run still refuse at a
  real `bo/` capability gate (`_load_pool`: "generated rows family has no BO surface capability").
  No GPU, no solve, no launch.
- **Registered:** `iwar_beak_pm5__home900_v11cd`, `klangfilm_pm5__home900_v11cd`,
  `rolled_pm5__home900_v11cd` against the existing size5 brief; `study_cohort.available` on the
  canonical dataset gives 300 / 150 / 114 compatible solves.
- **Identity:** admission now hashes the resolved brief payload instead of the pointed-at file
  bytes (a draft's re-serialised copy was refused), and `seed_params` is excluded from derived
  task identity — the catalog's own `task_identity` already excludes it, so a "start at this horn"
  arm and its parent are one training task. A different brief or different bounds still refuses,
  with a test. Owner should be aware; this is the line to revert if start points must be separate.
- **Tests:** new `tests/test_studies_v11_bayes_admission.py` 6 passed; focused registry/package
  set 72 passed, 5 skipped; v4/v7 set 20 passed, 6 skipped; launchpad subset 16 passed.
- **CI reconcile:** the first push (`c655b5fc`) failed only the two proposal-status assertions
  because the CI venv has the pinned `gpytorch`: the same real gate returns status `unavailable` /
  `legal_pool_required` there, not `capability_missing`. The second push then hit
  `flat_training_response` before the pool gate because every fixture row carried identical
  synthetic cuts; the fixture now tilts each row's pattern (0.2 dB per row), and the same 6 tests
  pass in an existing local venv with gpytorch 1.15.2 / botorch 0.18.1 (76.53 s) as well as in the
  engine-less project venv (82.35 s). No assertion was widened to accept a proposal.
- **Evidence:** [bayes_admission_2026-12-09](evidence/bayes_admission_2026-12-09/README.md).
- **Still open:** package/dry run for every v11 size5 task (needs `bo/` closed-surface work); three
  eligible tasks remain unregistered (two `fav008_roll_v2_size5_*` without a size5 brief file, and
  `favl_pm5_size`, whose `osse_rollback` rows cannot be re-encoded after a restart); F is untouched.

## 2026-12-09 - Successor handoff pointer (branch `build-lane-2026-12-08`)

- **The finish/expand/harden plan is `docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-09.md`** on
  `explorer-live-2026-12-08` (which merges first). The handback in this branch now starts with that
  pointer; it keeps the per-package record of what shipped here (A, B, D, E, G).
- **Still open in this lane:** C (Bayesian admission for v10/v11), F (data-safety inventory and
  restore rehearsal), and the install workflow dispatch from the Actions UI. H steps 3-7 are in the
  cleanup lane. Nothing new was built in this commit.

## 2026-12-09 - GUI freeze after a code change fixed (branch `build-lane-2026-12-08`)

- **No request rebuilds seed shapes any more.** `gui/data.py::list_configs` gained `defer=True` (the
  server path): unknown configs answer at once with additive `seed_check: "checking"` and
  `disabled: null`, and ONE single-flight child process (`python -m hornlab_search.gui.seed_check`)
  fills the same memo and disk cache with the unchanged `_code_stamp` invalidation. A later poll
  returns the finished `disabled` column; `defer=False` keeps the historical synchronous answer for
  CLI tools and tests, so no existing caller changed.
- **Acceptance measured on this machine:** a cold first `/api/configs` returned 1,385 names in
  35.1 s (cold filesystem) while `/api/status` answered in **0.57-0.78 s**; two simultaneous
  requests started exactly one child (one request dir; also asserted with a barrier + counted
  fake); killing the child gave "seed-shape check stopped before finishing (exit code -1). Retry to
  start a new check." with `seed_check: "error"` on each row, no spawn on a plain retry, and
  `?retry=1` finished (`{'known': 1385}`, 170 disabled / 1215 runnable) with 5/5 random rows equal
  to the in-process gate. The banner "Checking shapes: N saved configs…" is on Briefs, Typologies,
  Quick launch and Compose.
- **Contract:** both routes keep their JSON **array** bodies; new keys are `seed_check`
  (`known`|`checking`|`error`), `seed_check_reason` (error only), and `disabled` is `null` while
  unknown (never a guess). The plan's top-level `checking` key would have broken every array client,
  so the top-level state lives on the new `GET /api/seed-check`.
- **`design/generators/grid.py` deliberately untouched:** its file bytes feed `implementation_digest`
  through `_sources()`, so the plan's "only if no digest moves" condition is false; the 1 GB
  `_cross_row_min_distance` allocation is left for a change that can re-pin saved horns.
- **Tests:** 684 GUI tests pass (36 `native` deselected), the new async state machine has 4 tests,
  `compileall` and `node --check` clean.
- **Browser sweep:** 92/92 pages painted real content at 1440/390 in light and dark; 0 sideways
  scroll, 0 blank areas, 0 failed requests; the only console error is a pre-existing 404 for a
  stored design without a mesh. Screenshots include two taken while the check ran.
- **Applied the one-line race fix D handed back:** `viewBriefs` now returns if the route changed
  while its listing loaded (`ROOT !== currentRoot()`), matching its neighbours.
- **Open, flagged not fixed:** `/api/configs` still spends ~7 s in-process and 15-35 s cold HTTP
  before names appear (YAML + catalog build, not the seed gate); a persistent metadata index keyed
  by the same stamps would be needed for true instant names. Out of this plan's scope.

## 2026-12-09 - Buildable printable horns A (branch `build-lane-2026-12-08`)

- **All 12 targets export: 11 favourites plus the 500 mm home horn `521ba24f0c73`.** Each is a valid,
  watertight, non-self-intersecting solid with an open throat (measured axis clearance 18.000 or
  25.400 mm as appropriate), a rear flange where a driver was chosen, and sections for a
  250 x 250 x 250 mm bed. Min wall 2.07-2.77 mm at the 3 mm solver wall; wall can be thickened
  without moving the inner surface (`--wall-mm`).
- **The inner surface matches the solved mesh far inside the target:** p95 0.006-0.028 mm and max
  0.027-0.081 mm across the twelve (target 0.2 / 0.5 mm). Method: 0.02 mm tessellation of the
  exported inner face, exact point-triangle distance from the solved inner-wall patch.
- **New `mesh/export_solid.py`** builds the part from the generator's own point grid (outer loft
  minus inner loft with annular throat and mouth faces), mirrors quarter/half grids, adds an
  optional flange, and splits for the bed. `export-step` gained the grid branch; the formula path
  is byte-unchanged and FAV-007 still exports through it.
- **Defects found and fixed on the way:** a flat flange face exactly at the throat plane left an
  OCC self-intersecting sliver (0.1 mm gasket recess); `BRepExtrema` stalls on 17k-pole B-spline
  faces, so measurement uses tessellation + exact point-triangle distance (method floor documented,
  target unchanged).
- **Independently spot-checked by the orchestrator:** parsed the section STLs of FAV-001, FAV-008
  and HOME500 - every section has 0 open edges (manifold), signed volumes match the reported
  section volumes to float32 precision, section volume fractions 99.5-100.8 %, no self-intersection,
  open throat true. Nothing under `design/generators/`, `objective/` or `gui/` was touched.
- **Committed vs regenerated:** all 124 STL (14.1 MB) are in git; no STEP is (214 MB of B-rep, and
  the pre-commit gate blocks any file over 10 MB - the HOME500 STEP alone is 15 MB). Regenerate with
  `tools/cad/printable_horns_2026-12-08.py` (about two minutes) or `export-step --run ... --top 1`.
  [Evidence](evidence/printable_horns_2026-12-08/README.md), build note and rendered sheet included.
- **Open question for the owner:** which 2-inch driver the no-hole plates (FAV-002/004/005 and
  HOME500) should be drilled for. The 118 mm OD plate is sized to the common 102 mm PCD; the hole
  pattern was not invented. **Not claimed:** a printed horn measures like the simulation.

## 2026-12-09 - Small verified defects G (branch `build-lane-2026-12-08`)

- **Five items confirmed in code and fixed, one test each** (123 focused tests pass, 0 failed):
  1. evidence identity: `run_meta` now records the real `brief.name` plus `config_name`, `links`
     carries an identity, and `space_card.card_for` refuses a same-name/different-brief run (the
     plan's wording "chosen by config name" was imprecise; the real gap was that no identity was
     keyed at all).
  2. `surrogate: lq` no longer learns a refusal (J=1000) as a measured value: a `PenaltyFreeLQModel`
     drops non-finite and `>= PENALTY_FAILED` rows from the regression while the penalty still
     reaches `tell`. **Default CMA is unchanged**: the model is constructed only inside the opt-in
     `surrogate_mode == "lq"` branch.
  3. a 7.7 dB on-axis notch no longer passes as the directivity reference: the module's existing
     `NULL_LOCAL_DIP_DB = 6.0` local-dip rule is applied to the on-axis curve, and a notch refuses
     as `DIRECTIVITY_ON_AXIS_NULL` instead of inflating every off-axis level.
  4. `pose.clearance_mm` stays the required gap; a new `achieved_clearance_mm` records the measured
     one (None when unmeasured, not in `geometry_payload`, so `geometry_id` is unchanged; old pose
     files still load).
  5. source BOMs removed from `search/evaluate.py` and `studies/package.py`; JSON reads use
     `utf-8-sig` so a legacy BOM no longer drops the first NDJSON row or demotes an artifact;
     writers stay plain UTF-8. `_rolled_rect_terminal_v1.py` untouched.
- **Consequence to know before validating historical packages:** `studies/package.py` is in
  `EXECUTION_CODE_FILES`, so packages pinned before this commit refuse with "execution code
  changed". That is a truthful refusal, not a regression; no migration was added.
- **Not covered here:** `tests/test_studies_package_metric_real.py` cannot run in this interpreter
  (optional gpytorch missing), independent of these edits.

## 2026-12-09 - Clean-machine install workflow E (branch `build-lane-2026-12-08`)

- **One manually started workflow now checks the documented install** on Windows and macOS:
  `.github/workflows/install-check.yml` (workflow_dispatch only, Python 3.12, 50 min). It creates
  the README environment (`.[dev,crosscheck,bayes,qd]`, ONE environment), imports numpy/scipy/torch/
  BoTorch/GPyTorch/linear_operator/ribs/numba/sklearn/gmsh and the three HornLab packages, runs
  `doctor` allowing only the `gpu` and `backend` failures (no NVIDIA GPU, no Julia on a runner),
  loads a small Explorer fixture through the production query path, and runs a bounded five-test
  offline selection.
- **Extras decision: no conflict, one environment.** `bayes` (torch/botorch/gpytorch) and `qd`
  (ribs) only share numpy/torch/scipy/scikit-learn and no pin disagrees; the owner's live `.venv`
  already holds both stacks on the same numpy/scipy/torch. README install command updated to
  `".[dev,crosscheck,bayes,qd]"` with a paragraph explaining the one-environment rule; `pyproject`
  only gained a comment (no pin changed).
- **Verified locally without installing anything:** workflow YAML parses with `on` as
  workflow_dispatch and both runners; `doctor`'s `FAIL <label>` format matches the workflow's parser
  (12 checks, so `PASS >= 9` holds); the Explorer fixture loads (9 observations, 8 ranked rows); the
  bounded pytest selection is 5 passed. **The workflow itself has not run on GitHub yet:** both
  `gh workflow run` and the REST dispatch refuse because the workflow is not on the default branch;
  dispatch it from the Actions UI on this branch, or after merge. The PR-triggered CI and Docs
  check do run on the branch.
- **Owner-specific absolute paths listed** in `docs/evidence/install_check_2026-12-08/README.md`
  (product code and `tools/`, historical evidence excluded): `studies/production.py` bayes-venv
  fallback, `dataset/manifest.py` machine name, `system/boundarylab/probe.py` home path, plus the
  tools. Not fixed here; they need an owner decision on defaults.

## 2026-12-09 - Driver crossover study B (branch `build-lane-2026-12-08`)

- **Which 1.4-inch driver survives a 700-900 Hz crossover is now tabulated** (report-only, no
  solve): six catalog 1.4-inch drivers, eight favourite horns, published + modelled + assumed
  marked per number. [Evidence](evidence/driver_crossover_2026-12-08/README.md); reproduce with
  `reproduce.py --data-root C:/Users/hunte/Hrns/hornlab-search` (21 s, exit 0).
- **Headline:** only the FaitalPRO HF1440-8 is rated to 700 Hz on published data; DE1090TN-16,
  ND1460A-16 and HD1480T-8 are rated 800 Hz, HF146-16 900 Hz, CDX14 1000 Hz. Horn loading moves
  the floor: only FAV-006/007 are loaded below 700 Hz; FAV-001/009 need ~930-995 Hz. **No 1.4-inch
  driver here publishes Xmax**, so high-SPL survival cannot be certified; at rated power the 700 Hz
  demand is ~0.35-0.39 mm peak. Differences between horns (~2 dB) are more reliable than absolute
  level (~8 dB driver bracket).
- **Honest gap:** no same-horn/tube SPL measurement was reproducible, so absolute SPL on a horn is
  not validated; the only numeric check is the published ND1460A-8 free-air impedance (low-frequency
  circuit -5 to -7 %, high-frequency -19 to -25 % because the model uses a plain `Le`).
- **Conflicts recorded, not resolved:** ND1460A-16 min Z 10.0 Ω vs 2x the 8 Ω variant; HD1480T-8
  table 800 Hz vs description 1.2 kHz; 35.0 mm 18 Sound exits do not fit the 36.0 mm throat mesh.
- **Reproducibility checked by the orchestrator:** a second run produced byte-identical CSV/JSON
  except `provenance.json` (timestamp/runtime). No file outside the evidence folder changed.


## 2026-12-09 - Repository cleanup inventory (branch `repo-cleanup-2026-12-08`)

- **Step 2 done: the sort, before anything moves.** `docs/evidence/repo_cleanup_2026-12-08/INVENTORY.csv`
  has 1,152 rows covering all 8,896 tracked files: 165 current (750.5 MB), 552 history (72.4 MB),
  435 remove (7.9 MB). `SUMMARY.md` lists counts, the 20 riskiest calls, the unproven lists and the
  keep list; `build_inventory.py` regenerates it and `verify_inventory.py` re-checks it.
- **Only scratch is scheduled for removal.** Every `remove` row is under `scratch/` or a root
  `scratch_*.json`. No doc, plan, handoff, queue spec, evidence file, research note, knowledge
  entry, brief, config or `docs/plan/00`-`09` file is `remove`. Nothing was moved or deleted.
- **Four rows are move-first:** `scratch/bo_m0/s10/fixtures/{full,degraded}/{parameter_study,source_fidelity}.json`
  are read by `tests/test_gui_views_analysis_m1.py:23`; the reader must move to `tests/fixtures/`
  in the same change as the files, or the suite fails.
- **Orchestrator review (independent):** coverage 8,896/8,896 with 0 uncovered; 0 removes outside
  scratch; 0 removes of examples/evidence/research/knowledge; `docs/plan/00`-`09` all `current`;
  the 4 move-first rows found. Re-check: `python docs/evidence/repo_cleanup_2026-12-08/verify_inventory.py`.
- **Not started, deliberately:** steps 3-7 (front door, open lists, archiving old plans, scratch
  removal, skills audit) and every remote-branch/metadata item the plan reserves for the owner.
  The tag `pre-cleanup-2026-12-08` (54e608c8) is pushed as the way back.

## 2026-12-08 (night) - Full-range horn + woofer library, optimizer audit, DI knob effects

- **Running:** detached night `audit_library_2026-12-08`, started 19:37, about 13-14 h. 4x DI steps (done), 22 full-range
  horn + woofer cases, matched optimizer benchmark. Do not edit search, solve, objective, bo, mesh or design code until it ends.
  Status: `tools/night_status.py`. Results: `runs/optimizer_benchmark_2026-12-08/report.json`, `system_runs/two_way_library/`.
- **Horn + woofer now runs on fused CUDA** (`tools/system/two_way_library.py`). It was CPU-only by default, not by need. One
  solve per horn, cabinet and cone size, 40 Hz-4 kHz, with throat, cone and port driven separately, so woofer motors and box
  tunings can be computed later. A stored Boundary Lab case took 12.8 s here against 264 s on the CPU.
- **The 1400 Hz feature is explained:** our cone and port fields reproduce Boundary Lab's result within 0.5%, and at 1400 Hz
  most of it comes out of the port. It is undamped air inside the box. The L1 1250-1600 Hz check is no longer needed.
- **DI:** 0 of 10 suggested changes were measurable; 5 of 10 were at up to 4x the step
  ([results](evidence/di7b_larger_steps_2026-12-08/README.md)).
- **Math audit:** [report](evidence/math_audit_2026-12-08/README.md). GP error bars are honest on 14 real searches, except
  in nearly converged ones.
- **Fixed:** a `SCREEN_ONLY` crossover row can no longer be named winner; dataset manifests label v9-v11; BOMs removed from
  16 test and tool files.
- **Explorer:** audit done, [plan written](plan/EXPLORER_ALIGNMENT_PLAN_2026-12-08.md). Its default questions and a stale ledger
  hide the good horns. Owner requirement: live, over the full library. Scoring the full library was paused until the owner
  allowed it at about 21:00.
- **Home goal corrected by the owner:** [read this before ranking or scoring](evidence/home_goal_2026-12-08/README.md). Steadiness first, then
  angle within 5 degrees; H and V equal; 500 mm wide at most; V below the knee follows the woofer.
- **Explorer now opens on that goal:** sort `home_fit_deg` (H wobble + V wobble + any miss outside the window), `one_per=kind` folds near-copies,
  cards show angle and wobble. Not yet live: it still reads the snapshot.
- **21:45:** benchmark `invalid_envelope` rows are expected (random oversize shapes, no solve). Its shared cache is now on. Added two 100-solve
  FAV-008 searches for the home goal. New brief `examples/briefs/home_two_way_2026-12-08/`: steadiness ratio 6, because the scorer refuses 8 or more.
- **21:55:** the benchmark still used the old 60-90 corridor. All later searches in the night now use the home brief (FAV-008 and Crowe-X; results in
  `runs/optimizer_benchmark_home_goal_2026-12-08`). Run-page beamwidth charts show angle and wobble and flag old-rule briefs.
  Next campaign: [reseed handoff](handoffs/RESEED_CORRECT_SCORING_HANDOFF_2026-12-08.md).
- **Owner rule enforced:** new corridor searches without `objective.constancy` are refused (`require_constant_angle`); rule added to `AGENTS.md`.
- **Handoff:** [orchestrator handoff](handoffs/ORCHESTRATOR_HANDOFF_2026-12-08.md) covers the Explorer and build lane plans. The owner allowed the
  full-library scoring job; the job, the Explorer plan revision and the new card pictures and charts were stopped for usage limits and are in the handoff.
- **Parallel build lane:** [plan for a separate session](plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md), in its own worktrees, including repository cleanup. Not started.

## 2026-12-08 (evening) - Bayesian horn-page path repaired, 12-inch woofer model, portability

- **"Let the model propose" never worked:** its studies looked for the setup in the wrong folder, and renaming the task
  orphaned every solve of it. It now keeps the original task and builds its own training data. Checked through the server
  app: 219 solves found, study created in 31 s, analysis and proposal completed. v4/v7 tasks with at least 100 solves
  qualify; v10/v11 tasks need a registered task and briefs that meet the size rules.
- **12-inch woofers:** three lab tests put the 30-degree -3 dB point at 900-1000 Hz, about 30% below an ideal piston. Quick
  two-way now uses that. Added B&C 12NDL88, 12PE32, 12MH32 and FaitalPRO 12PR310. 18 of 19 woofers' T/S agree within 5%.
- **Portability:** `doctor` reports the Bayesian engine; `.venv-bayes` or `HORNLAB_STUDY_PYTHON` selects it. Night queue
  scripts default to their own checkout.
- **Not run:** the full suite on this commit, and the 13 preregistered GPU solves. The GUI route audit was stopped early.

## 2026-12-08 (afternoon) - Quick two-way page, DI on found horns, woofer lab data, old PRs closed

- **Quick two-way** (`#/hw/quick`, `system/quick_two_way.py`, `gui/data_hw_quick.py`): solved horn + library woofer + box.
  Shows beam match at the horn's -6 dB edge, loading, driver limit, vertical null, bass and a suggested crossover. CPU
  only. It joins existing models and predicts no summed response, phase or delay.
- **Woofer research:** `docs/research/woofer_measurements_2026-12-08/`. Three audioXpress lab tests were read and stored in
  `examples/systems/driver_measurements/`. The ideal piston puts the 30-degree -3 dB point within 10% of all three.
  Not found for any woofer: cone depth, surround width, phase or acoustic centre.
- **DI accepts horns a search found**, not only a config's seed. It rebuilds them from stored parameters with the same
  exact-hash gate. Before: 7 of 9 sampled horns refused as `parent_seed_mismatch`. After: 1 of 30, and no crashes.
- **First knob-effect experiments are saved and preregistered, not run:** `docs/evidence/di7_first_pairs_2026-12-08/`,
  13 screen solves with `tools/analysis/di_pair_runs.py`. They wait for the owner to start them.
- **Resumed-run count explained:** after a resume, candidates of the interrupted generation come back as cache hits. They
  count as draws, not as new valid results (run `a1df06`: 120 draws, 108 counted, 120 real solves). No data is lost.
- PRs 75, 77, 78 and 79 closed as superseded; branches kept. Focused suites: 1410 passed, 11 skipped.
- Testing guide: [USER_TESTING_2026-12-08](guides/USER_TESTING_2026-12-08.md).

## 2026-12-08 - Design Intelligence preview release, target profiles, CI repair, collaborator handoff

- **Owner decisions (2026-12-08):** responses under about a minute are fine, so speed is not a release gate (G3 row 11
  waived). DI ships as a preview; G3 rows 6 (reviewed pairs) and 7 (retrieval recall) stay open and are not marked
  passed. CPU mesh dry-runs are allowed, with no GPU. Machine-local or Windows-float tests may be gated if they still
  run unchanged on the owner's PC. Plan: [finish and handoff](handoffs/HORNFAB_FINISH_AND_HANDOFF_PLAN_2026-12-08.md).
- **Knob authority is computed live.** `POST /api/explorer/di/authority` computes one horn's table and keeps it in
  memory, bound to the config bytes. GET routes never compute. The saved table, `authority_runtime.py` and
  `build-index --authority-keys` are removed; old indexes still load. Removed tests covered only that saved table:
  `test_di_authority_runtime.py`, five in `test_di_precedents.py`, one in `test_di_operators.py`.
- **Experiments can be saved.** `POST /api/explorer/di/experiment-save` needs the approval digest, meshes every arm on
  the CPU, then writes to `examples/explorer/`. Any preview warning keeps an arm preview-only. Nothing launches.
- **Pilot results:** tables match the 2026-12-08 reference digests (8, 18, 9 knobs; 7, 19 and 51 s). All five suggested
  plans on the three horns passed check, mesh and save. Rebuilt parent meshes are byte-identical to the archive. The
  CAD pilot refuses with `cad_body`. One full journey was also clicked through in the GUI on a private port.
- **Fixed on the way:** suggested doses were rounded up past the search box and then refused; they now round toward zero.
- **Target profiles in Launchpad.** A draft accepts `brief_override` (`hornlab-woofer-target-v1`), shows old and new
  values, and refuses a save that differs from what was shown. The scored top-level target changes with the brief.
- **CI:** the 16 failures of run 47012788098 are fixed or gated on a confirmed cause. Bit-exact J replays also depend on
  the runner's CPU kernel (reproduced locally with `OPENBLAS_CORETYPE`), so CI now pins the AVX2 kernels.
- **Local suite:** 7252 passed, 58 failed, 4 errors, 39 skipped in the main venv. Every failure is a BO test without
  BoTorch; all BO and study tests pass in `bayes-venv` (624 passed).
- **Data:** `tools/data/explorer_bundle.py` packs the Explorer snapshot, DI index and pilot runs (72 MB). Not uploaded.

## 2026-12-03 (late) - Design Intelligence DI3b partial checkpoint; G3 not passed

- DI1/DI2/DI3b implementation and Improve/History live wiring, on generation `20261202T041828Z-9eea76d0b9`. Browser selection-goal workflow on FAV-001 (4140768780f0): archived findings, 10 P4 unmeasured analogies, Compare, unapproved draft plan. No causal or historical-v11 claim.
- Raw plan JSON download/copy now preserves server numeric representations (JS stringify had collapsed integral floats); API/download digest equality verified; jobs list unchanged. Same-panel action sequencing prevents late response overwrite. Precedents resolves diagnosis + investigation from one fresh report instead of two.
- Targeted offline DI/Explorer/scoring/geometry/research run: **460 passed, 0 failures/errors/skips**; 14/14 real archived pilots opened; 24/24 automated route/width/theme cases with no unexpected errors or overflow. Full suite not run; known red baseline unchanged. Exact Python browser_check unavailable in pinned venv; installed Node browser driver used.
- Same pinned Explorer workload against pre-DI dispatcher: exact query parity excluding measured latency, byte-identical manifest, p95 100.19 -> 101.75 ms (+1.55%, in-process). DI cold and warm latency remains over budgets. Bounded companion index refreshed (19 runs, 1,143 raw occurrences, L5/L6=0; no DI6 eligibility); retrieval stays advisory.
- No new solves, mesh builds, jobs, dependencies, frozen contracts or historical scores. Production GUI 8765 untouched. G3 NOT PASSED; DI4+ not started. See [HANDOFF_03](handoffs/design_intelligence/HANDOFF_03_2026-12-03.md), [evidence](evidence/design_intelligence_2026-12-02/README.md), [spec](plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md).

## 2026-12-03 (late) - FAV008 v3 low-side arm: null result; v3 module committed

- `hornlab_search/design/generators/fav008_roll_v3_family.py` (NEW, registered, kernel
  `_fav008_roll_v1.py` untouched, own digest `63e62cdc...`, not BO-admitted; v1 `9094e3db...`, v2
  `3afbe434...` unchanged; v1=v2=v3 record-digest parity at shared knobs) widens only two low bounds:
  `g_rho_v_mm` [6,28] and `g_join_h_mm` [150,215]. `fav008_roll_v2_family` stays at .62/.62/.55.
- Geometry admissibility measured before launch (CPU): `g_rho_v_mm` is the **mouth-side V rim rollover
  radius** (`_fav008_roll_v1.py:40,44`), not a throat entry; throat fixed r=18 mm/2 deg; kernel floor
  `rho_v > 3.0` (3.0 refused); only numeric guard is shared `2t+2 = 8.0 mm` self-approach
  (`grid.py:680-695`); 240/240 box draws feasible, tight tail 8.539 mm; tight corners mesh
  (5585/5913 DOF, 500x390x260 mm); shell `global_self_intersection` NOT_CHECKED. Seed 5536 DOF,
  500x390x287 mm, `shape_check` ok; size-policy admitted (same `a674ef42...`).
- Grounding determination (`hornlab-typology-research`): a bounds tweak to an EXISTING typology needs
  no dossier; no FAV008 typology card/source/dossier exists (KH-033) so no published-range check is
  possible; empirical validation substitutes; no new name, no shape-law change, no acoustic claim.
- Arm `fav008_v3_2026-12-03` (`fav008_v3_low_side`, `runs/nights/fav008_v3_2026-12-03.yaml`,
  log `runs/nights/queue_fav008_v3_2026-12-03.log`, seed = v2 cont2 best, CMA sigma 0.10 popsize 10,
  seed 91356, 60 valid, `resample_strict`, watchdog no_gain/stall 0 refusal 0.60 min_attempts 50, pin
  detection ON, timeout 3600, max_attempts 240): **60/60 valid, 2566 s, no gain, best = seed
  3.61756**; top-6 `g_rho_v_mm` 13.20/13.18/15.16/15.87/14.30/13.94 - **no design below 13.2 mm**, so
  the earlier 3/6 pin at the 12 mm wall did not replicate; N10 (see
  `docs/evidence/sixh_night_2026-12-02/README.md`); predeclaration + result in
  `docs/evidence/fav008_v3_2026-12-03/README.md`.
- Validation: `pytest tests/test_family_registry_and_directional_throat.py -o addopts="" -q` -> 16
  passed; `tests/test_campaign_size_policy.py ...` -> 71 passed 1 deselected; `shape_check`;
  `campaign_size_policy` exit 0; night `--dry-run` exit 0. No tolerance/test weakened.
- Honesty corrections in `NOTES_FOR_SENIOR.md` (this date): (i) my earlier reading that the v3 arm
  was justified by a binding low-side wall is refuted by this arm; (ii) `HORNLAB_GPU_LOCK=refuse` was
  **not** set for either night - lock was at `warn`, protection came from free locks, sequential
  jobs, `gpu-clean`, no concurrent GPU work; (iii) `fav008_roll_v1` has no FAMILY_LAWS section or
  knob-range table.
## 2026-12-03 - Six-hour discovery night executed; FAV008 roll v2 bound extension

- Campaign: `runs/nights/horn6h_2026-12-02.yaml` (local, not committed), 33 jobs, 20:45 -> 01:49
  local (304 min), detached via `tools/night_queue/launch_detached.ps1`, one GPU solve at a time,
  locks free afterwards. Evidence `docs/evidence/sixh_night_2026-12-02/README.md`; per-job rows in
  `runs/nights/horn6h_2026-12-02/summary.jsonl`. 30 ok / 2 watchdog / 1 CLI-flag error (1.7 s, no
  solve). Both lane locks free at close; paused BO night untouched.
- `hornlab_search/design/generators/fav008_roll_v2_family.py` (NEW, registered, own digest
  `3afbe434...`, kernel untouched, not BO-admitted) widens only `g_h_entry_frac`/`g_h_exit_frac`/
  `g_v_entry_frac` caps to .62/.62/.55. v1?v2 record digest parity is bit-identical at shared knobs;
  v1 digest `9094e3db...` pinned; v1 still refuses 0.45. FAV008: v1 interior reproduces the historical
  optimum 4.5535695 and stops at the same 0.40 wall, v2 reaches 3.7520 then 3.6176 under brief
  `a674ef42...` (same 500x390 mouth, in-box 494x390x284 mm). Verify re-solve of `099892745abd` ok
  (screen 3.75203 / verify 3.96831, different grids, not comparable).
- The widened box' remaining wall is on the LOW side: second continuation watchdog-stopped with 3/6 of
  the top 6 at `g_rho_v_mm` [12,28] low limit; entry/exit caps are not binding. A v3 low-side
  extension is the recorded next step.
- Compact R-OSSE width-only (existing `g_width_mm` knob, complete geometry variant): 371->385->400 mm
  gives 6.2486 -> 5.9167 -> 5.6737 under the strict hconst brief, control reproduces the historical
  finalist hash `fe4c45e1dbcc`; the 1.26-1.6 kHz H narrowing is unchanged (66->68 deg) and mouth
  termination doses (.80/.84, radius .40) all degrade J. RX V5: control 10.1775, shoulder 42/44 deg
  9.5053/9.3528, local CMA 9.3037 (verify re-solve ok, different grid).
- Holds honoured: Home12/Home10 QD pilot NOT run (G1 24-40 digest-verified occurrences and G2 v11
  adversarial replay harness are unreachable tonight, G3 needs its own release); only its two seed
  controls ran (7.7645, 11.5144). No CMA vs CMA-ME comparison, no one-arm superiority claim.
  BoTorch/TuRBO stayed closed (no size5 parity cohort, no interpreter with BoTorch + ribs).
- Validation: `pytest tests/test_family_registry_and_directional_throat.py -o addopts="" -q` -> 11
  passed; `shape_check` rows for every new config; size-policy lines admitted for all 33 jobs; night
  `--dry-run` exit 0 at every splice. No tolerance/test weakened, no generator guard silently widened.
- Open for owning lanes (also in NOTES_FOR_SENIOR): `verify` rejects `--size-policy-exception` while
  `run`/`search` accept it; the resumed FAV008 run reported 108/175 valid against 120 ndjson rows with
  `stop: strict_draw_cap` (unexplained 12-row difference).
## 2026-12-03 - FAV-011 merged; NOTES_FOR_SENIOR reconciled; Explorer inventory left in its lane

- `docs/favorites/FAVORITES.yaml`: merged the owner's GUI star FAV-011 (`rd2c_B_y01`, hash
  `359540d37d77`, run `runs/20261201T014950Z-screen-a09307`, J 5.613942655091231) as data. The
  config and run dir both exist; `load_favorites` parses 11 entries and `build_entry` on that run
  reproduces the entry field-for-field (no field differs except `added`), so the entry was not
  edited.
- `NOTES_FOR_SENIOR.md`: appended a dated reconciliation (46 lines, no earlier block touched).
  `score.py` P0-7 is closed at `c80beede` as the on-axis-relative clamp + sparse-window refusal
  (Lane B's band-mean variant was rejected); residual open is `SCREEN_ONLY` not being in
  `_INELIGIBLE_PREFIXES`, so a sparse row can still be a sole winner. The
  `replay_calibration.py` fixed-path/synthetic-identity request is still open under the evidence
  owner with options (a) label as historical synthetic + `NOT_PERFORMED` or (b) add identity
  linkage first. The remaining open items (`dsp.py` channel helper, v11 ledger verify replay,
  cold `list_configs` gate, O(N^2) grid temporary, BoTorch deps, native CI, fixture bundle, DI
  `scoring_view` v10/v11) are listed with owners.
- `hornlab_search/gui/static/explorer.js` (+836 lines of DI tabs/fields) and
  `tests/explorer_improve.mjs` are in-flight Explorer/DI-lane work, so they were left untouched.
- Verification: `pytest tests/system/test_score.py tests/system/test_combine.py` -> 28 passed,
  exit 0. No GPU, no solve, no test weakened.

## 2026-12-03 - Directivity tab first paint: study-row cache, shared BL parse, parallel fetches

- Root cause: `data_hw_assembly.STUDY_CACHE_LIMIT = 2` while eight 3-4 MB reports exist, so every
  `_study_reports()` call (including every `/api/hw/steps`) re-parsed all eight (0.7-1.2 s); the
  calibration and DSP paths re-read the BL result the case/basis endpoints had already parsed;
  `viewHwCase` serialised case then steps; `drawPolars` awaited each polar cut in turn.
- Fix: derived study rows cached by file stamp (`_STUDY_ROW_CACHE`, 256 tiny rows; the full-report
  cache stays at 2), BL result reads go through the shared stamp cache, case+steps start together,
  and all polar cuts are fetched with `Promise.all`. No display, data or contract change.
- Measured on `ev_mesh_refine_dense/20261120T151300Z-dense_49-40968-168d31ad` (49 freqs, 2 polar
  cuts): `_study_reports` warm 0.7-1.2 s -> 0.003 s; `/api/hw/steps` in-process warm 1.1-2.0 s ->
  0.10 s; browser Directivity first paint (4 SVGs) 5.5-6.1 s before -> 1.15 s warm, 3.15 s on the
  first request of a fresh server (module imports), 0 console errors; Response and Overview tabs
  still paint. The handoff's 25 s was not reproduced on this machine; the same defect class
  (repeated 3-4 MB parses plus serial requests) is what was fixed.
- Validation: `pytest tests/system -k "gui_hw or calibration or crossover_metrics"` -> 336 passed /
  0 failed / 0 skipped (`runs/junit/hw_directivity_fix_system.xml`); `node
  tests/gui_hw_lifecycle.mjs` -> `hw GUI lifecycle ok`.
- Full standard suite (`test_runner.py --full`, same selection): 7096 cases, 62 failed/errored, 39
  skipped, 605.5 s (`runs/junit/hw_directivity_fix_full.xml`). Against `final_2026-12-02.xml`
  (6928 / 73 / 39): **0 new failing ids, 11 resolved**, common 62 - all the known BoTorch/gpytorch
  and pre-existing set; `test_gui_hw*`, `test_calibration*`, `test_crossover*` clean.
- Browser: 5 HW routes x 1440/768/390 x light/dark = 30/30 ok, 0 console errors, no horizontal
  scroll, both case tabs draw 4 SVG panels; evidence in
  `docs/evidence/hw_directivity_fix_2026-12-03/`. Found and fixed a harness defect on the way: the
  shell polls `/api/status|runs|lanes`, so `networkidle` never settles (first home load waited 126.5 s
  while `domcontentloaded` was 0.3 s); `browser_check.py` now defaults to `domcontentloaded` and its
  screenshot names include `?tab=`. No GPU, no solve, no test weakened.

## 2026-12-03 - horn + woofer integration gaps 1-2: registries and supersession notice

- `docs/INDEX.md` and `docs/CODE_MAP.md` now register `gui/data_hw_design.py`,
  `gui/data_hw_study.py`, `gui/data_hw_calibration.py`, the five hermetic tests
  (`tests/system/test_gui_hw_{assembly,calibration,study}.py`, `test_calibration_scenarios.py`,
  `test_crossover_metrics.py`) and
  `docs/evidence/horn_woofer_correction_2026-12-01/{API_lane_a,API_lane_b,LANE_C_GEOMETRY_AUDIT}.md`;
  INDEX also links the closeout and the remaining-work handoff.
- `docs/evidence/horn_woofer_system_2026-11-30/README.md` gained a top-of-file **SUPERSEDED**
  notice (0.376672 dB is the null-masked diagnostic; raw 21.763746 dB; all three cases
  `admissible_rows: []` / `winner: null`) pointing at the closeout and lane contracts. The
  historical body is unedited. The INDEX tag and the `docs/evidence/CATALOG.md` line were
  corrected from current to superseded.
- Docs-only: no code, config, schema, test or frozen-contract change, so no test run is implied
  (no test validates these registries). `git diff --stat` for the four files: 30 insertions(+),
  2 deletions(-).
- Still open from `HORN_WOOFER_REMAINING_2026-12-02.md`: FAVORITES/Explorer inventory merge
  (other-lane uncommitted), `NOTES_FOR_SENIOR.md` reconciliation, the five product issues and the
  six science items.

## 2026-12-03 - DI Session 1 re-verification at HEAD 2e1127e3 (no code change)

- The Session 1 prompt was re-issued after DI0 had landed. Session 1 was already complete and pushed
  (`0834d152` package, `ad04c510` DI0 contracts/stubs/pilot set), so no duplicate contract or feat
  commit was made and no DI0 work was redone.
- Gate G0 re-run at HEAD 2e1127e3: `pytest -q tests/test_di_contracts.py tests/test_explorer.py` ->
  **129 passed / 0 failed / 0 errors / 0 skipped** (13.525 s; 35 contract + 94 Explorer). 13 example
  DTOs, 16 agent stubs still `NotImplementedError`, 14/14 pilot keys resolve in generation
  `20261202T041828Z-9eea76d0b9`, 20 blind retrieval cases still untracked and withheld.
- Baseline drift `ad04c510..HEAD` = two commits. Only `6b475b8d` touches a DI-adjacent path: +42
  lines in `gui/server.py` (the HW hunk V-03 recorded as uncommitted, now committed). No
  `explorer/`, `geometry/`, `targets/`, `research/`, `metrics/` or `dataset/` change; no DI-reused
  function changed, so D-01..D-13 and the V-10/V-11 call sequence stand.
- Addendum: `docs/handoffs/design_intelligence/HANDOFF_01_ADDENDUM_2026-12-03.md`. CPU only; no GPU
  job, solve, mesh build, server restart or lock touch.

## 2026-12-02 - horn + woofer: remaining work and integration checklist

- Added `docs/handoffs/HORN_WOOFER_REMAINING_2026-12-02.md`: the five integration gaps (missing
  INDEX/CODE_MAP lines for the three GUI modules, five test files and three evidence docs; no
  supersession notice on the 2026-11-30 evidence README; uncommitted cross-lane FAVORITES and Explorer
  asset inventory, both read by the systems UI; NOTES_FOR_SENIOR reconciliation), the five open
  product issues (Directivity tab ~25 s first paint, no LF seat, favourites join 0, 3D is a rendering
  not a mount, polar contour interpolates), the six open scientific items (no real driver-informed
  record, no installed-horn identity, mesh convergence only at 1000 Hz, port radiates at 1400 Hz,
  probes are not an acoustic axis, one bounded L1 experiment), and the validation state to preserve
  (0 new failing IDs vs baseline, lifecycle harness, 10/10 browser loads).

## 2026-12-02 - systems GUI: native workbench, mesh roles, real 3D, request builder; v2 study precedence

- The Horn + Woofer tab is now a native workbench rather than an evidence browser. Committed on the
  native-redesign lane's behalf after it reported complete; parent ran the full validation.
- **P0 drawing defect fixed.** `hw.js::drawGeometry` sized the cabinet from the UNION of box and horn
  bbox, drawing 420x755.35x572.87 mm instead of the actual 420x620x420 (height +21.8 %, depth
  +36.4 %). Cabinet rectangles now use their own bbox; union is framing only. A DOM regression in
  `tests/gui_hw_lifecycle.mjs` pins aspect 620/420 = 1.476 (not 1.798), equal width/depth at one
  scale, labels inside the viewBox, desktop side-by-side and 390 px stacking. The invented 45 mm
  depth tick is gone; the driver circle is labelled area-equivalent; the horn hull is labelled
  envelope-only; support is "not modeled".
- **Mesh roles and angular data.** `GET /api/hw/mesh/...?part=box` returns physical groups from the
  mesh's own names (outer_wall 3947, driver 476, port_mouth 193 = 4616 triangles, none unassigned)
  instead of assuming tag numbers; `GET /api/hw/basis/...?domain=observation:horizontal-polar`
  exposes the 37-point H and 37-point V domains at 2 m with `rel_db`, `on_axis_spl_db`,
  `normalised_to_deg`, `rel_phase_deg`, `complex_rel_re/im`. No angle is invented.
- **Native 3D.** `hw3d.js` renders role-based opaque surfaces (outer wall, horn, driver, port) with
  Iso/Front/Side/Top, opacity presets, longest-real-edge and lambda(1 kHz) notes; the clearance chip
  no longer covers the horn mouth. Still a rendering, not a mount: physical support is unmodeled.
- **Workbench shell.** Case tab rail Overview | 3D / Geometry | Response | Directivity, with
  provenance/workflow/packet/limitations collapsed into Details so geometry starts in the first
  viewport. Compare leads with "what differs" before any ranking. The exact-asset deep link
  (`?design=<hash>&run=<id>`) refuses an unknown hash instead of falling back to the newest mesh.
- **Locked request builder.** `data_hw_stage.build_request` + `GET /api/hw/request-builder` build an
  explicit request (frequencies, observations, mesh level, sources) and report coverage and missing
  support; submit stays disabled and the server still refuses without decision 6. Example:
  "exact_xo_hz 800 is not a requested frequency; nearest grid point 785.58 Hz (no point is inserted)".
- **Fixed here:** the case workflow rung counted the v1 and v2 study reports for one case and quoted
  the **v1** `best_point` (which v2 sets to null). `data_hw_assembly._study_reports` now keeps one
  authoritative row per case, prefers `crossover_metrics_v2`, and names the superseded file. The rung
  now reads "1 report(s); best point none with 930 DSP points".
- Validation on this tree: focused HW/system batch green; `node tests/gui_hw_lifecycle.mjs` ok;
  `node --check` on 7 static modules; `py_compile` on server/data_hw/data_hw_stage/data_hw_assembly;
  **full suite `tools/agent/test_runner.py --full`: 7094 cases, 62 failed/errored, 39 skipped,
  0 NEW failing IDs versus `runs/junit/final_2026-12-02.xml` (73 bad), 11 resolved, and 0 failures in
  the touched areas** (`test_gui_hw*`, `test_calibration*`, `test_crossover*`). Browser: 10/10 page
  loads at 1440/768/390 with no console errors and no horizontal scroll.
- Known issue found while validating: the **Directivity tab takes ~25 s** to first paint (48 requests,
  5 SVGs) — it is the slowest page in the tab and trips a `networkidle` wait. Not fixed here.
- Not done: no solve, stage, mesh rebuild or GPU work. Favourites do not join to installed cases
  (0 honest matches, empty state points at native Elites); the 37x7 contour interpolates for display
  while the sampled points are also drawn; full 20 Hz-16 kHz installed verification is unavailable
  (recorded grids stop at 2500 Hz).

## 2026-12-02 - DI lane Session 1: M0 verified, DI0 contracts frozen, gate G0 passed

- Design Intelligence Session 1 (M0 + DI0) complete at HEAD 0834d152. M0 was already published by the
  documentation lane in that commit (nine-file package + spec + shared-doc lines verified in-tree); no
  duplicate commit was made. DI0 ran exactly per `docs/plan/design_intelligence_2026-12-02/00_ORCHESTRATOR_RUNBOOK.md`
  section 3: live meta on 8765 read-only (generation 20261202T041828Z-9eea76d0b9, curves_sha256=null),
  V-01..V-24 recorded (20 PASS / 4 DIFF / 0 blocking FAIL) in
  `docs/evidence/design_intelligence_2026-12-02/RUNLOG_DI0.md`, D-01..D-13 applied (D-08 changed by V-21).
- Contracts frozen: `hornlab_search/design_intelligence/` `__init__` + `contracts` + 11 agent stubs with
  the exact runbook signatures; 13 example DTOs in `tests/data/di/contract_examples/` (built by their own
  builders); `tests/test_di_contracts.py` 35/35 green. G0 run: `pytest tests/test_di_contracts.py
  tests/test_explorer.py` -> 129 passed, 0 failed (junitxml archived; Explorer count 94 = new baseline).
- Pilot set: 14 real keys + 4 documented category gaps (no directional verify parent, no CAD/ported host,
  no detached-lobe row, no launchpad sidecar in the live generation); raw response.npz sha256 recorded per
  pilot because the generation predates curves_sha256 binding. Blind retrieval cases (20) written to
  scratch/ and withheld. **Key owner gap (NOTES 2026-12-02 21:40):** `targets.scoring_view.build_scoring_view`
  supports objective versions 1-9 only, so the historical goal is `unresolved` for the 664 v10/v11 runs
  incl. FAV-001; DI applies the decision table (no new goal compiler) and asks the owner whether a scoring
  lane will extend it. Literature index is STALE (consumed frozen; not rebuilt by DI).
- CPU only. No GPU job, solve, mesh build, server restart or lock touch; the live horn6h night and the HW
  lane's 42-line server.py hunk were recorded and left alone. Handoff:
  `docs/handoffs/design_intelligence/HANDOFF_01_2026-12-02.md` (contains the complete Session 2 starter prompt).

## 2026-12-03 - senior design intelligence and discovery-night documentation reconciliation

- Owner requested documentation refresh and publication on the integration branch. Audited cf9c3405; git fetch origin hornfab-all-2026-11-18 reported 0 / 0 ahead/behind before changes. No staged files or changes to the five routing docs before this edit.
- Published scope: two senior handoffs and the linked nine-file DI execution package, plus INDEX/CODE_MAP/ACTIVE_STATE/CONTINUITY/ISSUES. DI0-DI9 remain proposed; six-hour budget remains proposed; no jobs or code changes. Unrelated dirty GUI/favorites/tests, specialist draft, Home QD package and old queue YAMLs excluded.
- Actual night_status --since-hours 12: lane gpu lock free; lane cpu lock free; no hornlab-search search process. Last queue log queue_hf16k_wp3_b1.log finished exit 0. Live Explorer meta: generation 20261202T041828Z-9eea76d0b9, curves_sha256=null, build_logic=null. New digest guard is committed but generation rebuild is still gated.
- Latest recorded integrated result 6993 passed, 45 skipped, 5 failed, 0 errors, exit 1 (missing ribs under bayes-venv); no new suite run for this docs-only change, no main merge. patch_brief/brief_diff landed; launchpad override still open. Six specialists configured; fresh-backend delegation unverified. Details in the two reconciled documents.

## 2026-12-03 - explorer thinking level raised to high; displayName guard hardened

- `presets.opencode-go-max.explorer.variant` is now `high` (was `low`) in the repository config and the
  umbrella mirror; the model chain is unchanged (`opencode-go/deepseek-v4.1-flash`, then
  `opencode-go/glm-5.3-flash`). The variant is provider-side reasoning effort; it cannot be verified
  without a model call, so this is a configuration change, not a measured quality claim.
- `tools/agent/ping_agents.py` displayName guard now trims whitespace and drops a leading `@` before
  comparing, matching the runtime's `normalizeAgentName`; a `displayName` that differs only by case or a
  mention sigil is still caught. Settled tree: 15/15, `doctor` exit 0.
- Note for the dropdown question: in this plugin version a custom agent is created with
  `mode = "subagent"` unless the entry says otherwise (`dist/index.js` `applyAgentToDraft`), so the six
  specialists are delegation targets (`@horn-acoustics`, orchestrator routing), not primary slots in the
  agent picker. Their registry is built when the backend starts; the long-lived backend from 18:45 still
  holds the pre-config roster, so a reload needs the backend process to end, not just the window.
## 2026-12-03 - README and GitHub Pages splash refreshed (docs only)

- `README.md` rewritten for a mixed audience (applied math, sound-system design, parametric
  form): the loop, the typology catalog, physics plates, a GUI tour (Explorer, Overview, runs,
  method board, horn + woofer), search methods, research grounding, current limits, install and
  commands. Historical 2026-10-26 status block dropped from the README (still in git history and
  `docs/history/`).
- `docs/index.html` (NEW): the GitHub Pages landing page (`main:/docs`, `.nojekyll`); the site root
  previously returned 404. Static, no scripts; links the existing `docs/atlas/`.
- `docs/images/readme/` (NEW, 6 JPEGs, ~2.1 MB): GUI screenshots only (Explorer, Le Cléac'h
  sandbox, Overview, run page, method board, horn + woofer directivity), captured from the local
  GUI on 2026-12-03 at the owner's laptop size (2048 x 1280 CSS px at 125%, 2560 x 1600 px), dark
  theme. Owner direction: no composed renders; the Pages site uses the GUI's dark tokens and fonts.
- Status: no code, queue, objective or GPU change; tests not affected. Design-intelligence work is
  not on `main` and is not described.

## 2026-12-03 - specialist agents: runtime displayName rejection fixed; activation needs a fresh backend

- The six specialists did not register even though `doctor` reported every layer `ok`. The runtime log
  showed the real cause: `[v2] config watcher refresh failed "Error: displayName 'horn-acoustics'
  conflicts with an agent name"`. A custom agent's `displayName` must not equal any agent id; the whole
  project config was discarded and the previous 12-agent roster kept. Removed all six `displayName` keys
  (repo and umbrella) and removed a UTF-8 BOM my earlier PowerShell write had added to the umbrella file.
- `tools/agent/ping_agents.py` now checks this class explicitly (`no displayName shadows an agent name`):
  `displayName` must not equal an agent id, a built-in role or another agent's label. Negative probe:
  self-name and duplicate labels both fail; distinct labels pass. Settled tree: 15/15, exit 0; `doctor`
  exit 0 in the repository and the umbrella; `sync_skills.py --check` 17/17.
- Activation is process-boundary bound, not file-bound: the GUI restarted at 20:21 but the backend
  (`opencode-cli`, PID 27096, started 18:45) still served the old registry, so no config edit or UI action
  could surface the agents. Ending the backend and relaunching is the required step; the plugin's live
  config refresh reloads model profiles, not the agent registry created at setup.
- Still unverified: model-backed delegation. Run `docs/knowledge/AGENT_SMOKE_SET_2026-12-02.md` case 1 in
  a session created after that restart; pass = routes to `horn-acoustics`, cites KH-018/KH-044 with line
  locators and refuses 10.7 kHz without a source.

## 2026-12-03 - woofer-matched directivity: completion pass (score-identity patch, manifests)

- Landed `patch_brief` + `brief_diff` in `hornlab_search/explorer/target_profile.py`, closing the WP2 score-identity gap at module level: the parent brief is cloned, the loader-injected `path` is dropped, and only `target.coverage_profile`, `target.f0_hz`/`f0_v_hz` and `coverage_h_deg`/`coverage_v_deg` may change. `brief_diff` raises if any score-bearing top-level key, any other `target` key, or any envelope key outside the owner size5 block changes; v11+ gets size5, v9/v10 do not. 7 new tests (19 in the module).
- `wp2_alternatives.py`: the pre-declared matrix (onsets 1200/1500/1800 Hz, plateau +600 Hz, H 80 deg, V 50/65/70 deg, both drivers) is **18/18 accepted**: each patched brief loads through `config.load_brief` with `objective`, `weights` and `grid` unchanged. Record `wp2_alternatives.json`.
- `wp1_refusals.py` adds the per-cohort refusal ledger. It shows eligibility is **per-fc**, not per-horn (a 500-5500 Hz grid can hold 3 samples at 900 Hz and 2 at 1000 Hz), and that the 2 m dense cohorts are effectively single-`fc` cohorts. Only the 10 m normal cohort supports all four `fc`.
- `MANIFEST.json` (`make_manifest.py`) hashes all 27 artifacts and pins the Explorer generation `20261202T041828Z-9eea76d0b9`, the curves digest `65d77040...` and the Boundary Lab SHA `15f9a892...`.
- Validation: the stable dependency + new-module subset is **106 passed, 0 failed** (1.271 s) in the standard offline selection. No solve, stage, GPU/mesher job, objective or contract change; the other lanes' dirty paths were not touched.
- Still owner-gated: driver moving profile, product-proportion cabinet generator, WP3 GO (one cabinet-only request), WP2 `launchpad`/`server` wiring (another lane's files), Explorer curves-digest rebuild.

## 2026-12-03 - integrated suite after remediation: 73 original failures resolved, one provisioning blocker

- Integrated standard offline suite (sanctioned `bayes-venv` interpreter with the `[bayes]` stack, canonical-checkout import provenance, five thread caps, `CUDA_VISIBLE_DEVICES=""`, `-n 6 --dist loadscope`, JUnit): **507.3 s**, exit 1, 7043 cases, **5 bad**, 45 skipped, 6993 passed, 2524.1 summed test-seconds. Evidence `runs/junit/integrated_2026-12-02.{xml,log}`; peak RAM 97.6%, CPU 53%, Python WS 15.59 GB (156 samples).
- Set comparison against `runs/junit/final_2026-12-02.xml`: **all 73 original bad IDs removed, 0 remaining**; against the preserved 76-bad original baseline: **0 original IDs remain**. Five NEW IDs appear, all in `tests/test_rolled_family_workers.py` (four `test_search_evaluator_resolves_same_geometry_in_fresh_process[...]` cases and `test_legacy_cma_mae_emitter_remains_unbounded`).
- Root cause of the five new IDs is provisioning, not code: serial traceback shows `ModuleNotFoundError: No module named 'ribs'` and `ImportError: search.algorithm 'cma_me' requires the ribs package` under `bayes-venv`; the main `.venv` carries the qd extra. No source, test or assertion was changed for them; no dependency was installed to make a run pass. The two sanctioned interpreters are complementary: main `.venv` lacks BoTorch, `bayes-venv` lacks `ribs`. Owner decision needed: provision one interpreter with both extras or accept two complementary lanes. This is not a green-suite claim.
- The 73 removed failures map to root-cause fixes: optional BoTorch coverage via sanctioned interpreter (62), objective/register + size taxonomy + cache inventory pins (3), data fixtures (2), safety adapter + night admission (2), generated-history + manifest (3). No skip, xfail, tolerance widening or assertion deletion was used. Commit `d6c8baf5` carries these fixes and was pushed.

## 2026-12-03 - handoff notice correction

- Corrected `docs/handoffs/COLLABORATOR_HANDOFF_2026-12-03.md`: the December 2 failure inventory was remediated in `d6c8baf5`, and at publication `main`'s `docs` / `test` checks were **pending**, not red. The original inventory is retained as explanation of what was resolved and why it was not a regression. No test or code change.

## 2026-12-03 - universal scoring: lane A corrections (docs only)

- Lane A's late census falsified two committed claims, both corrected: (1) loading deficit does **not** map exactly to the registered `load` term — the raw term is `max(0, log2(lfp20*lfp_crossover_ratio/fx)) + max(0, loaded_re_z - min Re z over [fx, min(band_hi, f11)])` (`scalar_v7.py:334-371`), a crossing-plus-window-worst penalty with a measured rank reversal against the deficit, so it is now `unsupported target`; (2) cohort occurrence counts understated both distances by reading folded rows as unknown — parent-verified 2 m 26,323→31,957, 10 m 22,898→24,805, unknown 16,183→8,642 after resolving `dup_of`.
- Recorded lane A's disagreeing 2 m parameter proposal (registered Home700 H60-90/V40-60 corridor and 18/2 pin versus the pilot brief's 90x90/70-110 and 12.7/5), the measured reason the pilot cannot settle it (corridor width moves 0/10 winners), and its admission evidence (0% endpoint-sampled at 700-5500 Hz, 65.1% within a 0.35-octave gap cap). No fleet column may be built from the committed experimental brief pending the owner choice.
- Docs-only. No code, test, objective, frozen contract or historical result touched. Prior pass `270c4d31` is unchanged.

## 2026-12-03 - universal scoring hardening: Gate 1 patches and Gate 3 pilot (fleet replay NOT started)

- Baseline was `238f8b9d`; other lanes committed `ca869f4c`..`582d219b` during the pass, so this work lands on `582d219b`. Read-only research phase plus owner-approved CPU-only P1. No BEM, no GPU, no archive rebuild, no published-generation change.
- **Explorer correctness (mine).** `explorer/build.py`: an explicit ledger `artifact` is now honoured exactly or refused, never replaced by a screen guess; rows without one are labelled `artifact_basis=legacy_inferred`; duplicate ledger rows for one artifact raise `overlay_conflict` instead of first-wins; `curves_sha256` is hashed before publication, enters `content_identity`, and `Snapshot` refuses a mismatch. `explorer/query.py`: curve-array verification with legacy generations reporting `curves_verified=None`. Four new tests; 94 Explorer tests pass.
- **Ledger/replay hardening H01-H04 (delegated lane, spot-checked by me).** `objective/replay.py` gained an additive explicit-artifact seam (`resolve_design_artifact`, typed `ArtifactSelectionError`, `artifact_dir`/`artifact_mode`); `tools/analysis/v11_evidence_ledger.py` gained enumerated artifacts with `response_sha256`, deterministic non-lossy dedupe with occurrence alias records, a validated `--cohort-spec`, derived `comparison_id` vs `stratum_id`, opt-in `--include-other-native-versions`, and explicit `regenerate_metrics=True` on the comparison column. Old ledger byte-identical (`84c5234004f6...`); default path deterministic (`07b62283d439...`); 64 tests pass in the two owned files.
- **Reproduced on real data, not accepted from summaries.** Artifact collision `screen-e4b845`/`1fad969f13ce`: `mode=None` refuses `artifact_ambiguous`; screen `j=4.556595`, nested verify `j=4.761727` - a 0.205 J misattribution that used to be silent. Other-native coverage: ICW run `20261013T204408Z-screen-6bdcbd` (v1-native, 2 m) yields 787/800 `exact_complete` as `comparison_only`, 13 `no_stored_response`, 0 worker errors; without the flag it reports `n_configs: 0`.
- **Pilot (Gate 3, `docs/handoffs/universal_scoring_2026-12-02/08_PILOT_RESULTS.md`).** 2 m comparison brief `examples/briefs/cd_v11_2026-12-02/compare_2m_90x90_700_hf5500_v11cd.yaml` (experimental, comparison-only, existing keys only): 120/120 admitted across all five 2 m families at 0.220 s/row; 10 m canonical column 80/80 admitted and reproduces the delivered ledger exactly (17/17, `max_abs_delta 0.0`). Sensitivity, paired: band 700->1000-5000 moves 3 of 10 winners (rho 0.961); corridor and `z_min` move none (1.0, 10/10). Fleet cost ~0.74 h (2 m) / 1.19 h (10 m) at 4 workers, peak RSS 488 MB.
- **Two identity findings.** (1) `score_id` is not reproducible from either documented resolution path while J reproduces exactly, because it hashes the brief's raw dict - changing only the inert `driver` block changes `score_id` but not J or `metric_id`; hence the derived `comparison_id` + `stratum_id` split. (2) The 2 m cohort is physically stratified (12.7/5 deg, 18/2 deg, 25.4/1.2 deg, 18/2.5 deg, 22/120 unrecorded), so cross-pin tables need per-row stratum labels.
- **Not done, deliberately:** full-fleet canonical replay and any replacement Explorer generation wait on owner approval; the admission/support preflight (H04/H07) and the 27-collision audit remain open; the 2 m column is not promoted to a strict profile.
- VERIFICATION: focused suites run at commit time; counts in the commit body. No test skipped, weakened or tolerance-adjusted; no historical score, objective, frozen contract or other lane's file touched.

## 2026-12-03 - collaborator handoff and `main` publication

- Added `docs/handoffs/COLLABORATOR_HANDOFF_2026-12-03.md`: exact clone/venv/extras commands, the native-separated offline test commands, and an explicit known-red-CI notice listing the failure groups and their owner dispositions. `main` is fast-forwarded from the consolidated branch under **explicit owner authorization with this notice**; no test was skipped, weakened, xfailed or tolerance-adjusted, and no history was rewritten.
- The 100-file hash-locked `runs/` fixture bundle (`739fd18c`) and the test-infra remediation (`d6c8baf5`) are on this branch. The local integrated suite log `runs/junit/integrated_2026-12-02.log` ends at 96% without final counters, so PR #80 CI remains the authoritative check; its status is recorded in the handoff at publication.
- Other active lanes' modified/untracked paths (GUI redesign, Explorer, favorites) remain unstaged; PRs #75/#77 remain open with unique work and were not silently merged.

## 2026-12-02 - test-failure remediation: 73-case inventory addressed (integrated suite pending at commit)

- Parent reconciled the December 2 inventory directly from `runs/junit/final_2026-12-02.xml`: 6928 cases, 73 bad, 39 skipped, 6816 passed; **62** BoTorch-capability failures and **11** other failures; `test_studies_metric_recovery` has **5** failures (handoff text corrected). Against the preserved 76-bad baseline XML: **0 new failing test IDs, 3 removed** (`pytest::internal` worker crash and two GUI tests). Baseline/log/trace SHA-256 hashes recorded in the failure handoff.
- Three disjoint lanes resolved the inventory without skips, xfails, tolerance widening or assertion deletion. **Safety/night runner:** `study_jobs.py` no longer creates processes; a single reviewed adapter (`hornlab_search/gui/study_verify_exec.py`) owns the one `Popen`, with injected execution, CAS/idempotency, ambiguous-launch refusal, ledger-only cancel and fake-worker tests. `check_size_admission` skips only unloadable configs while real launch admission stays strict. Focused recheck: 28 passed, exit 0; wider regression 118 passed, exit 0.
- **Contracts/geometry/cache:** v11 registration (`22ae1f71`) and opt-in H12 `oa_excess_raw` (`4db14538`) are legitimate; pins now preserve the original invariants (including an explicit "default unchanged" assertion). The 800 mm case is a generator-envelope refusal beyond the 360 mm product/468 mm candidate ceiling, correctly labelled `invalid_envelope` under SIZE_POLICY; generated-history recovery uses persisted knobs/provenance. `_compute` is a real cache producer missed because `search/evaluate.py` has a UTF-8 BOM; audit is now BOM-robust and stronger. Focused: 92 passed across five files, exit 0; 201 passed with neighbours, exit 0.
- **Dependencies/data fixtures:** real BoTorch tests run CPU-only on the sanctioned `bayes-venv` (Python 3.12.10, torch 2.14.1+cpu, botorch 0.18.1, gpytorch 1.15.2) with canonical-checkout import provenance and all five thread caps: **145 passed, 0 failed, exit 0**. `score_identities.yaml` is a different schema and is excluded from target parametrization; the 24-job scout40 queue is authorized and now pinned by budget/group/unique-id invariants (no blind 18→24).
- Full offline integrated suite with the sanctioned interpreter, thread caps, `-n 6 --dist loadscope` and JUnit was started before this commit; final counters go in the next entry, not as a claim here. No GPU campaign, host-wide cleanup, dependency change or frozen-contract edit.

## 2026-12-02 - specialist agents: project config activation fixed, six roles and five grounding skills

- P0 root cause: the installed `oh-my-opencode-slim@3.0.8` validator rejected the whole project layer, so
  `.opencode/oh-my-opencode-slim.json` (preset + agents) was silently inactive. Its own CLI printed
  `Removed fallback.initialRetryDelayMs on OpenCode v2` and `Unsupported backgroundJobs.concurrency.defaultConcurrency = 6`
  with `✗` on the project line; after removing both retired keys all three layers and `[preset] opencode-go-max`
  report `✓` (exit 0). The validator has teeth: a throwaway probe with `"skills": "*"` fails with
  `Schema error: expected array, received string → at agents["horn-acoustics"].skills`.
- Added six project specialists in root `agents.*` — `horn-acoustics`, `horn-geometry`, `horn-optimization`,
  `horn-systems`, `horn-research`, `horn-verifier` — each with its own prompt, dispatch sentence
  (`orchestratorPrompt`, including the DI A/B/C mapping), explicit `hornlab-*` grants (no wildcard), Go-only
  model chains (GLM-first for acoustics/systems/verifier, DeepSeek-first for geometry/optimization, DeepSeek
  high for research) and no GPU/launch authority. `horn-research` and `horn-verifier` carry `permission.edit:
  deny` as a guardrail only (shell is not sandboxed and is not claimed to be). Orchestrator de-wildcarded to
  17 explicit skills with the rbassist `skills_remove` list preserved; Fixer narrowed to find/test-targeting/
  evidence, Designer to find/render.
- Added five procedural skills — `hornlab-research-routing`, `hornlab-acoustic-integrity`,
  `hornlab-system-integration`, `hornlab-archive-selection`, `hornlab-test-targeting` — and pointer-only
  edits to `hornlab-acoustic-grounding`, `hornlab-typology-research`, `hornlab-find` (retrieval is advisory:
  recall@5 7/51 vs 27/51 for `rg`). No new ontology, threshold, objective or DI logic; DI stays literal
  frozen-brief work.
- Orchestrator prompt: `.opencode/oh-my-opencode-slim/orchestrator_append.md`. The plugin reads **one**
  append file per agent (project shadows the global file, it does not merge), so the project file mirrors
  the global delegation/child-lifecycle text and adds the HornFab dispatch rules. Umbrella mirror
  `../.opencode/oh-my-opencode-slim.{json,/orchestrator_append.md}` carries the same roster with a canonical
  repo-root prefix line. `.gitignore` now un-ignores that prompt directory.
- Validation (settled tree): `tools/agent/sync_skills.py --check` → `17 skills … match` exit 0; `doctor` exit 0
  from the repo and the umbrella; `tools/agent/ping_agents.py` → `13/13 checks passed` (17 hornlab skills
  discoverable in both cwds via `opencode debug skill`, plugin doctor both cwds, no rbassist grant, six
  specialists configured, preset chains unchanged); `git diff --check` exit 0; all new files UTF-8, no BOM.
  `ping_agents.py`'s native `debug agent orchestrator` check was replaced because OpenCode 1.17.10's CLI never
  loads this external plugin — it now uses the installed plugin's own validator plus static effective-config
  assertions, which is stronger and no longer fails for an environmental reason.
- Independent audit (`oracle`) PASS on invented-authority, duplicated-science, DI isolation, grant posture,
  config validity, smoke-set honesty and scope; one citation repaired (`f_valid_p95_hz`/`f_valid_max_edge_hz`,
  `hornlab_search/compare/export_for_bl.py:66-67`).
- Runtime: skills are registered and the config is accepted. Model-backed delegation is **not** observed: the
  1.17.10 CLI (`run`/`debug`/`serve`) does not load the plugin (`opencode run --agent horn-research` →
  `agent "horn-research" not found. Falling back to default agent`). Next check after an app restart: the six
  agents in the picker and smoke case 1 in `docs/knowledge/AGENT_SMOKE_SET_2026-12-02.md` (authored, not run —
  no measured-improvement claim).
- Open owner decisions: handoff wording says "above 10.7 kHz" while `claims/KH-044` derives 11.62 kHz;
  umbrella duplicate prompt bodies (drift risk) versus documented canonical-only use; `hornlab-shape-check`
  and `hornlab-directional-sculpt` predate the 2026-11-30 size-policy validation (reported, not edited);
  `TEST_TARGETING_2026-12-01.md` self-declares its amendment DRAFT. Rollback bundle:
  `%TEMP%/opencode/hornfab-specialist-rollback/`.
- No GPU, solve, queue, generator, objective, frozen contract or historical artifact was touched; the 94
  paths of other active lanes were not staged.

## 2026-12-02 - woofer-matched directivity: CPU evidence, research overlay, one-request BL plan

- Executed the CPU half of `docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md` with three disjoint lanes plus the parent: no GPU/BEM/mesher job, no Boundary Lab staging or solve, no campaign or queue change, no production objective/contract/scoring change, no worktree. Evidence bundle: `docs/evidence/woofer_matched_directivity_2026-12-02/` (README, `08_SENIOR_ADJUDICATION.md`, 20 supporting artifacts).
- WP0 PASS. The three stored v2 crossover studies replay **byte-identically** on HEAD (`wp0_replay.json`: 0 leaf diffs, 0 point mismatches); the documented 5-case command differs only in `comparison_point.mean_level_offset_db` 18.5366 -> 19.3205 dB because one extra case joins the set, and refuses `3be60c7e` with `CROSSOVER_BAND_INSUFFICIENT` (3 samples). Pinned BL `15f9a892...` probes `BL_CAPABILITY_OK` (9 hashes, provider `vented_enclosure`). 15 archived assets inventoried with npz SHA-256; `fe4c45e1dbcc` verified as the v04 + H-only throat waist (FAV-010, 4 distinct stored contents), H width 94.83 deg at 828 Hz -> 65.87 deg at 1370 Hz; FAV-007 = `ce14b43d58c8`; best horn-B candidate `6d4802e7ac73`.
- Archive-support census (pinned generation `20261202T041828Z-9eea76d0b9`): the legacy +/-1/3-octave screen admits only **325 unique horns** at 900 Hz (400-717 occurrences); stored grids have largest log-gaps 0.314-0.364 octave, so a fixed 0.25-octave rule is unsatisfiable. The WP3 horn itself is refused at 900 Hz (2 samples).
- WP1 research overlay `hornlab_search/system/angular_match.py` (additive, not imported by production): `E_level` is bit-identical to `sqrt(legacy e_shape_db2)` on real H/V cuts; `E_slope` uses a grid-derived gap bound; main-lobe transition, overlap weight and a case report. Study over 325 level / 123 slope unique horns: `E_slope` is not redundant (rho median 0.65, top-10 overlap 0.30) but is **not demonstrated predictive** (sign unstable across fc; most pair differences inside the case's own across-band sigma). Verdict: **indeterminate -> diagnostic only, no production objective**.
- WP2 research overlay `hornlab_search/explorer/target_profile.py`: compiles a woofer-derived target into `target.coverage_profile` anchors using existing brief keys only, and refuses a censored/low-frequency onset, an unknown key/term, `main_lobe` translation and an earlier vertical onset. Two findings: a width-based target cannot start below the piston's first -6 dB crossing (1148.9 Hz 10PR320 / 927.0 Hz 12PR300), and a standalone compiled brief drops 9 parent objective/target fields, so it is **not score-identical** until a `patch_brief` helper exists.
- WP3 pre-registered, **not authorized**: the smallest discriminating experiment is **one** cabinet-only 10PR320-proxy solve in the existing 420x620x420 box, on the stored grid/observations of the existing installed case `6db07e17`, compared against that case's voltage field (`Delta_horn` and `Delta_screen`; decision frequency 1000 Hz, the only converged anchor). The driver remains a declared proxy (BL default cone/surround/cap, Sd-equivalent 210.2 mm); no real-driver or absolute-SPL claim is made.
- Validation: 203 tests passed, 0 failed (13.88 s) including the new modules; after concurrent lanes moved the tree, the stable dependency subset re-ran **99 passed, 0 failed** (1.597 s). Both new test modules are in the standard offline selection (`not slow/gpu/crosscheck/native`). No GPU lock, no Julia host, no solve.
- Remaining owner decisions: driver moving-profile geometry (cone depth, surround, cap, moving diameter); product-proportion cabinet generator; WP3 GO; WP2 wiring (`patch_brief` + `brief_override` + `server.py:867`); Explorer curves-digest rebuild by its owner. Full offline suite not run (concurrent lanes active); no PR opened.

## 2026-12-02 - test fixtures: minimal `runs/` bundle committed for CI and fresh clones

- Added `tests/fixtures/runs_minimal/` — 100 SHA-256-locked files (21.77 MiB; 99 under `runs/`, one under `system_runs/`) with `MANIFEST.tsv` and a README — and a root `conftest.py` that copies each file to its expected repo-relative location **only when absent**, never overwriting a real run. Two warm-start run directories are created empty because config validation only checks existence.
- Verification: in a fresh-clone simulation (`%TEMP%/hornfab-shadow-min-20261202`, all `runs/` data removed, only the new conftest and committed fixtures present) the exact 49 checkout-dependent CI ids pass, `49/49`, with no FAILED/ERROR line. No assertion, tolerance, skip or test path was changed.
- This closes 49 of the 85 PR #80 CI failures. Still open: 15 ids failing in both environments, six GUI preview 180 s timeouts (uncommitted infra-lane `gui/data.py` fix), CI selection alignment with the 2026-12-01 `and not native` amendment, and the 30 modified / 30 untracked paths owned by active lanes.

## 2026-12-02 - Horn Explorer v2 + "What next?" pipeline (P0-P5) committed

- Commits the Horn Explorer package (`hornlab_search/explorer/`: archive, build, query, features, size backfill, launchpad), the `#/explorer` GUI (`gui/static/explorer.js`) and only the Explorer hunks of `gui/server.py` (obs + lineage, manifest, proposals, mesh, POST draft/save-draft/bayes-study, `explorer-warm` thread). Other lanes' uncommitted `server.py` and shared-doc edits were NOT staged.
- Horn page "What next?": Verify, Refine (CMA seeded exactly at the horn), Explore around (CMA-ME; source run's `qd` grid else 16x16 beam-width cells), Let the model propose (Bayesian `turbo`/`scalar` study DRAFT, only for families with >= 100 solved horns). Saves `examples/explorer/<name>.{yaml,brief.yaml,explorer.json}`; never overwrites, never launches by itself.
- P5 lineage: `launchpad.lineage()` reads each run's recorded `config_path`; a horn from a run that used an Explorer-saved setup shows "Descended from <horn>" (labelled when the setup file was edited after saving). 0.6 ms per horn on the 65,405-row snapshot.
- Tests: Explorer + GUI set 183 passed. CPU-only; no solve, no job launched, nothing saved into the real `examples/explorer/`. Plan: `docs/plan/HORN_EXPLORER_PIPELINE_PLAN_2026-12-02.md` section 6; evidence `docs/evidence/horn_explorer_wp2_2026-12-02/`.

## 2026-12-02 - HornFab systems native GUI redesign (implementation, not committed)

- Implemented `docs/handoffs/HORN_WOOFER_NATIVE_GUI_REDESIGN_2026-12-01.md` in the canonical tree with three writers (parent geometry/nav/workflow, backend data, GUI viewers); no git mutation, solve, stage or GPU job. G1 fixed first: cabinet rectangles now use their own 420×620×420 bbox; union is framing-only. DOM regression pins aspect 1.476 (not union 1.798), aligned y zero, label/scale bounds, 390/680/1440 layouts and an asymmetric-horn fixture.
- Backend added named mesh role groups (real case: outer_wall 3947 / driver 476 / port_mouth 193 = 4616 triangles, `role_tris` aligned, decimation drops roles explicitly), complex relative fields on the 37-point H/V polar payloads, and an explicit `build_request` with coverage/missing support plus a read-only authorization snapshot. `GET /api/hw/request-builder` wired; submit stays locked, export works; XO 800 reported against the recorded grid without inserting a point.
- GUI: role-driven neutral satin 3D with opaque cabinet + visible driver/port, orthographic presets and role legend; raw-first crossover with scenario picker; differences-first compare; exact `?design=&run=` asset deep link (refuses unknown/ambiguous). Parent added workbench tab rail, collapsed provenance, design-library bbox schematic/favorites bridge and the locked task-mode request builder.
- Verification: `264 passed in 12.38s` across 16 scoped GUI test modules; `node tests/gui_hw_lifecycle.mjs` -> `hw GUI lifecycle ok`; JS syntax + Python compile OK. Real browser (temporary port 8899 server; 8765 untouched) confirmed corrected SVG rects/aspect, live WebGL role render, 37×7 complex polar payload, fit-to-band response, raw crossover curves, exact asset resolution and locked request export; no console errors or horizontal overflow on four key routes. Screenshots + exact commands: `docs/evidence/hw_native_gui_redesign_2026-12-02/README.md`.
- Open limitations: no new compute; recorded grids stop at 2500 Hz so wideband verification reports missing support; starred Elites designs do not map to the saved-horn inventory (explicit refusal, no fallback); true 390 px browser viewport emulation unavailable (DOM harness only). Registry INDEX/CODE_MAP entries added; ISSUES and the full offline suite remain owned by the next parent checkpoint.

## 2026-12-02 - integration checkpoint: publication

- Pushed the dependency-ordered integration commits from `372cb59d` through `70f9086f` to `origin/hornfab-all-2026-11-18` (fast-forward, `25ff6054..70f9086f`, push exit 0). Authoritative integration PR into `main`: **#80** (https://github.com/llevaachingada/Hornfab/pull/80). It carries the verbatim full-suite output (70 failed / 6950 passed / 40 skipped / 4 errors, exit 3), the xdist crash, the rerun timeout under concurrent lane load, and the exact remediation command.
- Merge into `main` is deliberately NOT performed: the standard offline suite is red and the integration checks have not passed. `main` is unprotected, but repository rules require green checks and a complete unedited checkpoint in the PR body.
- Open PR dispositions: #78 superseded (all unique tooling landed); #79 superseded (tooling landed; its collaborator guide is covered by canonical routing docs); #77 and #75 remain open with genuinely unique work (35 and 9 files respectively) that was not silently merged. No PR was closed.
- Residual dirty paths at handoff are actively changing concurrent-lane work (Horn Explorer WP2 + GUI redesign + test-targeting tooling, plus four held queue YAMLs and the ATH `13_` rewrite). They were not deleted or hidden; the pre-edit backup and the current working tree preserve every byte. They are listed explicitly in ISSUES.
## 2026-12-02 - integration checkpoint: full offline suite (actual output) and publication

- Standard offline suite on the committed tree, pinned interpreter, mandated thread caps:
  `$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"`
  `.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck" -n 6 --dist loadscope -p no:cacheprovider`
  -> `70 failed, 6950 passed, 40 skipped, 5 warnings, 4 errors in 1139.98s (0:18:59)`, exit 3. An xdist worker also died (`node down: Not properly terminated`) and the run ended with `INTERNALERROR ... KeyError: <WorkerController gw6>`. This is **not** a green suite and no green claim is made.
- A second capture run with `-q --tb=no -rf` was started to obtain the per-test failure list but exceeded 3600 s and was terminated (exit 143). Another lane's 6-worker baseline suite (`-m "... and not native" --junitxml=runs/junit/baseline_2026-12-01.xml`, PIDs 69464/2528) was running concurrently and is the likely cause of worker contention; it was left untouched. The exact 70 failing test ids were therefore not captured.
- One real failure was identified by a focused re-run of the previously CI-red files: `tests/test_gui_freq_range.py::test_frequency_charts_and_floor_marker_are_wired` failed because its exact-string assertion still expected `D2.angles || []` after a legitimate diagonal-view refactor introduced a derived `angles` variable. The assertion was re-pinned to the current isobarMap call with the same strict fields (f0, target, belowMode, floorRays); 4 tests pass, exit 0. No tolerance, skip or assertion was weakened.
- Remediation for a definitive result: on a machine with no concurrent test lanes, re-run the exact command above with `-rf --tb=short` and capture the full output; triage the remaining failures per test id. Pre-existing machine-local data debt and concurrent lane contention are the leading hypotheses, not proven causes.
## 2026-12-02 - HF16K WP4: exact radial modal basis, 11.62 kHz cut-on derived, angular-mode blocker

- Derived the rigid-wall circular-duct basis instead of assuming it: eigenfunctions `J0(j r/R)` with `J0'(j)=0`
  (zeros of `J1`). At the 36 mm interface (R = 18 mm) the first radial higher-order mode (0,1) has j = 3.831706 and
  **cut-on 11 620.7 Hz** - the program's ">= 11.6 kHz is excitation-limited" rule is now derived, not empirical; (0,2)
  cuts on at 21 276.8 Hz, outside the 4-16 kHz band.
- The WP16 drive profile `1 + a J0(2.405 r/R)` puts **94.76 %** of its zero-mean energy into (0,1) and 3.98 % into (0,2)
  (dossier said 94.7 %), and its plane coefficient is `1 + m` with **m = 2 J1(2.405)/2.405 = 0.431755** - the fitted WP2a
  normalisation (0.432403, KH-030) now has a closed form. A wider radial bracket would be inert in 4-16 kHz.
- Normalisation caveat recorded: the bracket's `a01` is a model coordinate (`p = p0 + (a01/0.6967) g`); the physical
  (0,1)/plane amplitude ratio at alpha = +1 is 0.196, so `a01 = 0.2` must not be read as a 20 % power share.
- Angular (2,1) is symmetry-allowed (9.26 kHz at R = 18) but the pinned solver's source is axisymmetric
  (`source_profile_alpha` is `1 + a J0`), so it cannot be driven without a pinned-fork change. Blocker, not a config.
- Local section cut-ons: the waist is a plane-selective transverse filter (V ~6-8 kHz, H ~18-21 kHz) and the mouth
  supports everything. Consistent with V-side cross-plane events, but it does **not** explain why the early waist
  (higher cut-ons) is worse - the downstream flare is implicated. Open.
- Claim KH-044; evidence `docs/evidence/hf16k_wp4_radial_basis_2026-12-02/` (`modal_basis.py`,
  `modal_basis.json`). Local Behler/Makarski PDFs are present but gitignored; the index holds those routes at
  abstract/metadata level, and no HF1440 measured exit profile exists, so nothing driver-specific was invented.

## 2026-12-02 - owner-directed publication: ATH geometry intelligence report (parent integrator)

- Published the held ATH `13_GEOMETRY_INTELLIGENCE_AND_NATIVE_TRANSFER.md` rewrite on explicit owner instruction; the "held for owner sign-off" item is closed. Content: production-v11 corrected reference scorecard (verified-score gate PASS, the five owner values reproduce to three decimals), completed CAD bank (12 imported references plus Ath-generated Sheeple 155/181 and the published strong-F arm), measured comparative atlas, inverse OSSE/R-OSSE fits with held-out sectors, mechanism A-E evidence, and one native transfer experiment whose result is negative (the mouth morph absorbs and re-orders the azlaw: -12 deg gives 3.83 mm and -25 deg gives 0.45 mm realized V-radius change).
- Scope of this commit: the report plus these CONTINUITY/ISSUES entries. The tools, GUI production-score overlay, figures and machine-readable companions were already published in the preceding integration commits. Tests were skipped at owner direction; no solver, GPU, campaign or geometry job was run for this commit.
- Still blocked: the 4-16 kHz comparison (GPU lock held by the active `v04_hthroat` campaign, PID 35516) and Stage B is already over its 12-solve ceiling. No HF claim is made.
- Publication: report commit `97644cb0` on this branch; `docs/ISSUES.md` carries the matching dated status line, so the pre-push continuity gate is satisfied by the same push.

## 2026-12-02 - research basis Phase 3 completed, blind run failed honestly (parent integrator, authorized commit)

- Published the remaining research-basis work: typed evidence bridge with six production v2 edges pinning exact cells, units, the 8000 Hz grid index, LF-normalised artifact hashes and scoped identities for KH-016; the 25 legacy edges and their historical sentences are preserved. `DERIVED_CORRECTIONS.yaml` records the 880 Hz scan floor and realised 896.28 Hz minimum without touching `docs/evidence/**`. `query` exposes bridge/status/evidence class/scope/caveats and `--require-ready` exits 4 for a non-certifiable packet. Fixed a reproducible YAML `on:` bool-key JSON crash with a regression test.
- Scientific closeout: KH-017..031 verified against primary sources (the KH-018 RHS is a `J₀(2.4048 r/r₀)` surrogate, not the (0,1) eigenfunction); corrections appended to `NOTES_FOR_SENIOR.md` for the owning lane, no owned claim overwritten. KH-032..040 authored from code/measured evidence; metrics 15 → 34 linkage rows with honest gaps. Morgans 2005 thesis chapters and the 2007 ICSV14 BEM paper acquired legally with verified hashes and rights; Salford (403) and RWTH (JS landing) remain blocked. EGO venue correction verified from primary metadata.
- **Blind evaluation result is negative and was not tuned away.** The single run of 38 independently authored unseen cases exited 1: layer recall@5 7/51 (0.137, Wilson 0.068–0.257) versus whole-file `rg` 27/51 and passage BM25 26/51; required-source recall 13/16 = 0.8125 (Wilson 0.570–0.934), below the predeclared 0.90 floor. Every required path exists inside the declared corpus, so this is a real unseen-phrasing misrouting failure. The pilot guard is burned; no further blind run was made. Status is **structurally complete, scientifically not certified** — advisory use only.
- Independent reviewer verdict SHIP-WITH-LIMITATIONS after verifying all frozen hashes, typed cells, the read-only M1 join and packet non-truncation. Its three mechanical defects were fixed before publication: pointer-index/frequency-index reconciliation (new error + test), KH-037's wrong locator, KH-040's six-item policy list (plus a KH-039 typo).
- Validation on the published tree: `doctor` 31/31 edges (6 typed OK), 0 errors/warnings; `--strict` clean; nine research modules 210 passed exit 0; 131 links, 0 broken; default 30-case regression unchanged (arm C 11/19 hit, 13/27 recall); fresh-HEAD archive build and pinned query work. No GPU, paid model, production scoring/gate/geometry/contract change. Full record: `docs/handoffs/research_basis_2026-12-01/06_IMPLEMENTATION_AND_VALIDATION_2026-12-01.md`.

## 2026-12-02 - integration pass: late research-lane updates

- Captured research-lane updates that landed while the integration was in progress: claims KH-042/KH-043 (both explicitly `status: unreviewed`), HF16K WP3/senior-cycle handoff corrections, the research-basis validation handoff, two HF16K evidence comparison files, an INDEX/CATALOG pointer refresh and three added literature tests. They are committed as research material, not as validated production claims.
- These arrived after the source-edit freeze notice; no history was rewritten and no test was loosened. Any further concurrent edits remain in the working tree and will be listed explicitly in the final state.
## 2026-12-02 - integration pass: last unique PR tooling file

- Adopted the final unique file from the green-CI tooling PRs: `.claude/settings.json` (SessionStart `repo_health.py` hook). The PR's hard-coded `C:/Users/hunte/...` interpreter path was replaced with `${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe` so the hook is not machine-dependent. With this, PR #78's unique work is fully present on this branch.
- No other PR-only file was copied: PR #79's collaborator handoff guide is superseded by current canonical routing docs, and PRs #77/#75 retain genuinely unique work and remain open.
## 2026-12-02 - integration pass: remaining GUI tests, pointers and publication state

- Landed three additional GUI test files (`test_gui_acoustic_fields.py`, `test_gui_empty_checkout.py`, `test_gui_production_score_overlay.py`, 32 tests pass, exit 0) and the research-basis implementation/validation handoff. `docs/ACTIVE_STATE.md` and `docs/START_HERE.md` now point at the integration entries, the retained held items and the rotated history; `NOTES_FOR_SENIOR.md` carries the dated freeze, backup, blocked-approval and reverted-config records.
- Held uncommitted by design, each preserved in the working tree and in the verified pre-edit backup: ATH benchmark `13_` rewrite (owner sign-off), four pre-size-policy queue YAMLs, and the still-changing Horn Explorer module. No data was deleted; no campaign was launched; the stale GPU lock was not removed.
- Publication: this branch carries the dependency-ordered integration commits; the authoritative PR into `main` and the final offline-suite result are recorded in the next entry.
## 2026-12-02 - integration pass: system integration, GUI and acoustic-field tools

- Consolidated the remaining system/GUI work: horn+woofer assembly and contracts, Boundary Lab result/stage handling, calibration/funnel/portfolio/reference paths, GUI backend + static frontend, crossover study views, acoustic-field 3D/2D visualization and driver-geometry example catalogs.
- Targeted tests (pinned interpreter, thread caps): 17 system/GUI/field test files -> `245 passed, 5 skipped`, exit 0. The five skips are real Boundary Lab workflow tests gated by `HORNLAB_BL_REAL_TESTS=1` (environment only, not weakened assertions); no solver, GPU or live BL job was launched.
- Note: the larger raw-primary crossover/calibration correction and its GUI wiring were already published in `666e32d8` by the owning lane; this commit completes the remaining interface files and adds the driver-catalog examples. No test was loosened.
## 2026-12-02 - integration pass: clean-checkout imports and missed tests

- Found a clean-checkout hazard in the prior integration commit: `tests/test_campaign_size_policy.py` imported `hornlab_search/search/campaign_size_policy.py`, which was still untracked. It is now committed, along with the untracked BO config-pool/geometry-preflight tests, `tests/test_hf16k_compare.py`, the modified literature registry and its tests, and the blind runner's `research_blind_v1.runs.json` record.
- Also removed two duplicate root-level `docs/CONTINUITY_2026-11-01_...`/`ISSUES_...` files left by the rotation helper; both were byte-identical to the archives in `docs/history/` (hash-verified before removal). No unique content was lost.
- Tests (thread caps): `.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck" -p no:cacheprovider -q tests/test_bo_config_pool.py tests/test_bo_preflight_geometry.py tests/test_bo_preflight_geometry_v4.py tests/test_hf16k_compare.py tests/test_research_literature.py` -> `68 passed`, exit 0.
## 2026-12-02 - integration pass: evidence folders and render sheets

- Landed the reviewed evidence package (12 HF16k folders plus horn+woofer, native-GUI audit, midbody, P2 finalists, ten-inch driver catalog, V04 h-throat, V11 common ledger, v11 horn+woofer, system architecture WP2, directivity review, fav010 MRN, CMA/BO feed and compact-home summaries) and the three render generations. Raw NPZ/MP4/replay dumps remain ignored by the exact paths recorded in `docs/archive/2026-12/ARCHIVE_MANIFEST.md`; READMEs, JSON/CSV summaries and analysis scripts are committed.
- No evidence file was silently deleted; the `hw_gui_correction/walk` PNGs with provenance were published in an earlier integration commit (`666e32d8`). Bulk media per `docs/evidence/README.md` stays out of Git.
﻿
## 2026-12-02 - integration pass: agent policy, knowledge and research dossiers

- Landed the reviewed root/policy docs (`AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/guides/BETA_QUICKSTART.md`), the knowledge layer (`SCORING_REFERENCE.md`, `sources.yaml`, `vocabulary.yaml`, two typology cards and claims KH-017â€¦KH-033) and the research/handoff/plan package (HF16k throat mechanisms, RCF HF950 reconstruction, RX freestanding 10â€“19, source acquisition, HORN_WOOFER handoffs, targeted-hardening/research-basis closeouts, `docs/plan/*`, `docs/favorites/FAVORITES.yaml`).
- `.opencode/skills/hornlab-acoustic-grounding/SKILL.md` (legacy OpenCode shadow) is removed by the reconciled `sync_skills.py`; the canonical source is `.claude/skills` and the shared mirror is `.agents/skills` (12/12 match). No `.opencode` config keys were dropped in this pass.
- Held unstaged: `ath_reference_benchmark_2026-11-30/13_GEOMETRY_INTELLIGENCE_AND_NATIVE_TRANSFER.md` (121-line ASCII-folding diff that also changes measured values, deletes table entries and leaves a dangling `Â§6D` reference) and four new `docs/queue/*.yaml` campaigns (size-policy posture unresolved). No approval file was re-flipped.
- No new planning document was created; existing canonical docs were updated. No GPU or campaign action.
## 2026-12-02 - integration pass: experimental config generations

- Landed 554 new typology configs, 7 brief YAMLs, `examples/score_identities.yaml` (duplicate `source:` key removed by the lane) and the typology README/independent-V notes. No historical typology YAML was modified: the 12 ±10 % bound edits were reverted before this commit. `examples/systems/**` is held for the system/GUI lane.
- These are **experimental/legacy configurations, not validated production settings**: 453/515 new v11 configs are refused by `campaign_size_policy` (`max_utilization: 1.1` or pm5const briefs without `soft_penalty`). Nothing was launched and no exception was invented. Two new briefs have null `max_utilization`/`soft_penalty` and are recorded in ISSUES.
- `INDEX.md` and `CODE_MAP.md` gained an "Integration additions 2026-12-02" lookup section naming the new families, additive contracts and the size-policy posture. Documentation only in this group beyond the configs.
## 2026-12-02 - integration pass: geometry, BO and search infrastructure

- Consolidated the reviewed production code from the geometry/optimization lane: closed-surface BO identity and generator-family registration (15 new families + 6 helpers, unique KINDs and stable digests), multi-config cohort pooling, v11+ size-policy admission in CLI/campaign/night runner, and the analysis/geometry/BO-preflight/cad diagnostic tools. All 20 targeted test files re-run after the parent's corrections: `221 passed`, exit 0 (thread caps; `-m "not slow and not gpu and not crosscheck"`, no `-n`).
- Parent corrections before staging: reverted 12 historical typology YAMLs whose ±10 % bound widenings changed published experiment search spaces without authorization; restored repo-relative `mesh` paths in `tools/geometry/check_sculpted_mesh_fidelity.py` so evidence JSON is machine-independent; removed a duplicate `source:` key in `examples/score_identities.yaml` (lane edit).
- `sobol_n16_raw` is NOT a pure duplicate: 16 configs match `sobol/` byte-for-byte but its manifest is a distinct n=16 experiment (`n_requested: 16`, `n_valid: 16`, `n_refused: 11` vs 24/24/16). Kept, with the shared configs recorded as intentionally duplicated in an ISSUES note.
- No GPU, solver, queue or run-directory action; no test weakened or skipped.
## 2026-12-02 - integration pass 5/5: December monthly log rotation

- Rotated the overdue monthly logs: all 386 dated CONTINUITY blocks (2026-11-01..11-30) and 180 dated ISSUES blocks (2026-11-16..11-30) moved verbatim to `docs/history/CONTINUITY_2026-11-01_2026-11-30.md` and `docs/history/ISSUES_2026-11-01_2026-11-30.md`. A byte-level check asserted every original section SHA-256 appears exactly once across archive + live before the write; archive SHA-256s are `a4d0b1b0…f4cf` and `12d48f8b…9882`. Eight December sections stay live in each file (24.6 KB / 11.7 KB, down from ~698 KB / ~552 KB).
- `docs/history/manifest.json` regenerated (5 archives; new live hashes, counts and date ranges); both live `## Archive` sections now point at the November archives and no longer claim November entries stay live. No content was dropped; the rotated bytes are also in the pre-edit backup.
- This is a documentation-only commit: no source, test, config, queue or run-directory change.
## 2026-12-02 - integration pass 4/5: evidence catalog completed, bulk data archived

- `docs/evidence/CATALOG.md` now lists the 16 evidence folders that existed in the checkout but were missing from the catalog; folder-level pointers only, with the bulk/regenerable files explicitly marked as ignored. `docs/INDEX.md` gained the catalog pointer and an `archive/2026-12/ARCHIVE_MANIFEST.md` entry.
- Archival manifest: 10 regenerable bulk artifacts (28.6 MB) recorded with byte counts and SHA-256 — field-plane NPZ + four MP4s, two compact-home `replay.jsonl` dumps, directional-campaign `descriptor_cache.json` + `ledger.csv`, and `system_cases.json`. `docs/evidence/README.md`'s rule ("evidence *about* the data, never the data itself") is honoured: READMEs, summaries and analysis scripts stay committed; the raw arrays are retained locally and in the pre-edit backup, then hidden by **targeted** `.gitignore` paths. `git check-ignore -v` confirms the replay dump is ignored while the manifest itself is not. No broad `tests/`, `docs/` or `*.jsonl` pattern was added.
- No GPU, queue or run-directory action. No data was deleted.
## 2026-12-02 - integration pass 3/5: blind retrieval runner wired to the frozen key

- `tools/agent/research_retrieval_bench.py` gains split-aware intake (`development`, `validation_seen`, `pilot_unseen`, `confirmatory`), rejects a split the loaded gold file does not declare, and pins the blind v1 pair to the committed bytes (`eda31762…1412f`, `4e28ea12…9ea2`) so an accidental re-freeze is loud. Provisional floors are reported, not silently changed; small denominators are labelled "consistent with", never a demonstration. The 30-case regression gold set and its CLI remain unchanged.
- `tests/agent_bench/test_research_blind_harness.py` (130 lines) covers intake, pin enforcement, split refusal, bucket/route behaviour and the small-denominator rule with synthetic data. No solver, GPU or real run directory is touched.
- Tests (pinned interpreter, thread caps): `.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests/agent_bench/test_research_blind_harness.py` -> `10 passed`, exit 0; `…-q tests/test_research_retrieval_bench.py` -> `40 passed`, exit 0. No pilot or confirmatory blind run was executed: the key stays unrun by design.
## 2026-12-02 - integration pass 2/5: reconcile green-CI agent tooling and skill mirrors

- Reconciled the four previously unmerged agent-tooling commits (`5407ef3c`, `24e5732b`, `a61c552b`, `af910ad5`, PR #78 head `af910ad5`, green `docs`+`test` checks) into this branch as ONE conventional commit instead of blindly merging the stale PR: CI installs the pinned mesher fork + botorch extras and system GL libraries, runs `sync_skills --check`, and gates machine-local data with environment markers; new `tools/agent/{git_gate,repo_health,sync_skills}.py`, `.githooks/`, `tests/test_agent_tooling.py` and the OpenCode 1.17 JSON `raw_decode` fix in `ping_agents.py`. `PR #79` contains the same four commits plus this branch's older history and is CI-red; `PR #78` is its green subset.
- Skill mirrors regenerated from the canonical `.claude/skills` source: 12 skills now match `.agents/skills`; the five edited canonical skills (brief-scoring, generator-family, night-queue, search-economy, shape-check) ship with generated mirrors. Pre-existing gap closed: directional-sculpt, evidence, gpu-job and render now have mirrors too. The `.opencode/skills` shadow was absent and remains removed.
- Reverted before this commit: five unauthorized `*_APPROVAL.json` releases and the tool-rewritten `.opencode/oh-my-opencode-slim.json` (see NOTES_FOR_SENIOR.md). Held unstaged: the ATH `13_` rewrite and eight regenerated evidence PNGs.
- Tests (pinned interpreter, thread caps): `python tools/agent/sync_skills.py --check` -> 12 skills match, exit 0; `python tools/agent/sync_skills.py` -> 12 mirrored, exit 0; `.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests/test_agent_tooling.py` -> `11 passed`, exit 0. Full suite not run here.
## 2026-12-02 - integration pass 1/5: blind retrieval fixture frozen and hash-locked

- State: HEAD `372cb59d`, branch `hornfab-all-2026-11-18`, upstream 0/0. Parent integration pass; dated source-edit freeze posted to `NOTES_FOR_SENIOR.md`. Recoverable snapshot taken BEFORE any edit at `C:/Users/hunte/AppData/Local/Temp/opencode/hornfab-integration-backup-20261201-204129` (349 dirty paths; 291 files SHA-256 verified, 58 directories copied recursively, 34.15 MB; binary-inclusive patches + GIT_STATE.txt). Stale GPU lock (holder gone) and running GUI/visualization servers left untouched; no solver or campaign launched.
- Landed `tests/agent_bench/research_blind_v1.{README.md,yaml,qrels.json}`: 38-case frozen blind retrieval key (14 `pilot_unseen` / 24 `confirmatory`), independently verified bytes (`eda31762…1412f`, `4e28ea12…9ea2`) and intact `source_cases_sha256` lock (a concurrent evaluator lane re-froze the pair before the commit; the lock test and this entry reflect the committed bytes). No consumer and no integrity test existed; added `tests/test_research_blind_fixture_lock.py` (3 CPU-only tests) so a silent key edit fails. Implementer read-only rule added to the README; INDEX and CODE_MAP updated in this commit.
- Test (pinned interpreter, thread caps): `.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests/test_research_blind_fixture_lock.py` -> `3 passed`, exit 0. No full-suite claim.
- Blocked items from the hygiene lane, recorded in `NOTES_FOR_SENIOR.md`: five unauthorized approval flips + study-id re-pins and a tool-rewritten `.opencode` config were reverted to HEAD; the ATH `13_` measurement rewrite and eight regenerated evidence PNGs are held unstaged pending owner sign-off.
- Open: the key is frozen and unrun; no pre-confirmatory record exists. A generalisation claim remains void until an independently recorded pilot and confirmatory run honour the README burn rule.
## 2026-12-01 (evening) - horn + woofer correction: raw-primary metrics v2, calibration scenarios, design-first GUI

- Two corrective sprints landed against an independent adversarial review, **not** a new architecture.
  Backend spec `HORN_WOOFER_SCIENTIFIC_CORRECTION_2026-12-01.md` (lanes A+B done, C auditing), GUI spec
  `HORN_WOOFER_GUI_CORRECTION_2026-12-01.md` (phase 1 done). Closeout, lessons and next steps:
  `docs/handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md`.
- **The headline results were wrong in a way tests could not catch.** The reported "best" ripple was the
  null-masked diagnostic: P1 0.376672 dB masked vs **21.763746 dB raw**, P3 0.419827 vs **14.261579**.
  The "acoustic" slopes were the summed-response tilt (+2.398/+4.348 dB/oct) rather than the filtered
  branches (-22.747/-22.944). Directivity compared raw levels, not normalized D(theta,f). All three real
  cases now report `admissible_rows: []`, `winner: null`, `best_point: null`.
- Lane B: `system/crossover_study.py` v2 - raw primary / masked diagnostic with the exact masked list and
  coverage, admissibility tokens, branch slopes separated from `TOTAL_RESPONSE_TILT`, normalized
  directivity, per-frequency seat variation, uncapped/feasible/residual EQ, audited null detector
  (`proves_absence`), completeness-aware ranking, gain+delay boundary flags and a delay-resolution block.
  Historic v1 reports untouched; `crossover_study_v2_*.json` are new files. 71 tests.
- Lane A: `system/calibration.py` scenario layer - RAW / GEOMETRY_NORMALIZED / SYNTHETIC_DRIVER_SCENARIO /
  REAL_DRIVER_INFORMED / MEASURED_VALIDATED with `spl_policy`, `allows_absolute_spl`, `must_not_display`,
  a scenario-sensitivity envelope and installed-asset identity tokens. Legacy record ids unchanged
  (`bb27f1ffcc8193c9` still reproduces). 46 tests.
- GUI: `#/hw` is a designs table (74 rows: 34 solved, 4 analysed, 41 blocked) with plain titles from the
  recorded mesh/driver, variant from the resolved pose, actual solved band, blocker and next action; no
  seven-tick story. Charts fit the solved band by default with an explicit full-range toggle. Case header
  states the scenario (RAW vs calibrated). Study browser shows the v2 revision with v1 visible as
  superseded, and a "Corrected metrics (v2)" panel renders raw vs masked, coverage, branch slopes, EQ
  residual and admissibility tokens. 22/22 browser page loads at 1440/768/390, no console errors.
- Verification: 254 passed across 12 HW/system test files; v2 regeneration is byte-identical twice.
- Not done / open: `score.py::flag_off_axis_cancellation` still carries the sign/selection defect (exact
  hunk recorded in NOTES; production scoring is parent-owned); the library grid default stays polarity
  +1 / 3 delay steps because an existing test asserts it; no REAL_DRIVER_INFORMED record exists; the
  installed-horn identity field is missing from the BL manifest and `SourceBasis`; the stage argv still
  has no `candidate_id`/`screen_id`; no GUI LF path or angular crossover view yet.
- The mandatory pre-commit gate required `tools/agent/sync_skills.py`; it rewrote `.agents/skills` from
  `.claude/skills` and removed the `.opencode/skills` shadow. Those generated files are left unstaged
  for the lane that owns the `.claude/skills` source edits.
- Lane C (geometry/evidence audit) then landed `LANE_C_GEOMETRY_AUDIT.md`: the packets join their cases
  by values only (no candidate/plan id in any solved case, mesh class differs L0 vs L1); `pose.clearance_mm`
  is the required floor, not the achieved gap; both "driver A/B" cases use BL's default motor, so no
  driver ranking is supported; the 2 m reference is the cabinet centreline 9.33 deg below the horn axis
  with a -0.368 ms geometric offset (more than one 0.5 ms grid step); only 1000 Hz of the mesh ladder is
  converged; the port mouth radiates at 1400 Hz. The GUI now labels clearance floor vs achieved separately.

## 2026-12-02 - Horn Explorer read-only preflight (audit, no implementation)

- Status: `HEAD cebf605ba56fd241d6bff2aecaaeb66fc03fad1c`, branch `hornfab-all-2026-11-18`; GPU and CPU lane locks free, no running job. Point-in-time dirty tree 98 modified / 238 untracked (two more untracked appeared during the pass from concurrent lanes); HEAD and the modified set did not move. No solver, meshing, job, worktree, install or recovery action; no tracked source edited by the preflight.
- Prompt attachment `HornFab_Horn_Explorer_Opus_Handoff_Cost_Aware_v3.md` does not exist under `C:/Users/hunte`; the 2026-12-01 Horn Explorer Senior Opus handoff (SHA256 `1129cd99…0386e`) was read in full and used. Owner confirmation remains open.
- Inventory: GPU index 54,923 rows / 47,007 ok / 53,030 unique hashes (+2/+2 vs handoff); CPU index 1,887 / 1,733 / 1,886 unchanged. V11 ledger meta 514 configs, 10,883 raw -> 10,856 dedup, 1,804 s; 8,318 compatible replay, 1,677 no response, 839 incompatible, 22 unloadable; grades 55/6002/2261/2516/22 and parity 3566/4422/330 all confirmed.
- Decisive correction: replay-tier collision is real. 1,203 screen and 131 verify run dirs; 56 cross-run hash intersections; of 108 run dirs with `verify/designs/`, 94 contain the same hash in both `designs/` and `verify/designs/` (349 occurrences); 10 ledger hashes span both tiers with different `physical_id` and J; sampled response NPZ digests differ across frequency grids, balloon grids and sometimes meshes. The handoff's zero-collision check is contradicted; Explorer must carry an explicit tier/artifact locator and refuse ambiguity.
- Anchors and no route: exact source/test anchors recorded for catalog, replay, identities, GUI, metrics, ledger, QD, Pareto and BO. No Explorer-equivalent route exists; Elites is gate-audit-only. Proposed seam is a thin read-only adapter, never `DatasetStore`, with no solver import in the query path; no architecture chosen.
- Tests: two reviewed CPU-only files ran clean (21 passed, exit 0): `tests/test_bo_pareto.py` and `tests/test_v11_evidence_ledger.py`. Other relevant tests proposed but not run because unreviewed for solver/subprocess/source-write side effects. No full-suite or performance claim.
- Evidence: [preflight README](evidence/horn_explorer_preflight_2026-12-02/README.md); INDEX and CODE_MAP updated in this commit. Raw machine-readable packet remains in gitignored `scratch/2026-12-01_horn_explorer_preflight/`.

## 2026-12-01 - research basis: literature registry, retrieval layer and evidence-linked claims

- Built a literature/retrieval layer beside the frozen M1 snapshot: `python -m hornlab_search.research literature {build,query,doctor,coverage,resolve-source}`. M1 `SCHEMA`/`GENERATOR`/`snapshot_id` and its bytes are unchanged (nested `litcmd` subparser, `build` dispatch untouched, M1 determinism tests green). Separate `lift` of the earlier plan: no scoring, objective, gate, geometry-digest or campaign change.
- Registry: 78 work records (ids preserved; `SRC-KEELE-US4308932A` verbatim), 16 claims (KH-004..KH-016 new, KH-002/003 left as legacy prose), 31 concepts each with explicit forbidden equivalences, 15 metric identities as linkage only (no weights or defaults duplicated), 18 routes, and `EVIDENCE_BRIDGE.yaml` with 25 edges into existing evidence (16 repo-path + JSON-pointer, 9 M1 finding ids, 10 explicit `unavailable`). Access honesty: no record claims `full_text_read`; 53 metadata-only, 14 abstract, 10 excerpt.
- Corrected a false negative introduced by the first pass: the local predeclared `bb_h` dose study exists. New `KH-016` states the bounded empirical result - H 8 kHz 54.8 -> 77.9 deg, paid for in throat loading (band minimum 0.991 -> 0.610) at `throat_frac` 0.15, passing interval 0.45-0.50, recovered at 0.25 (H 68.5, all six rules) - with the non-monotone J, the Lame counter-example, and an explicit simulated-BEM-not-measured caveat. Route `bb_h_hf_horizontal` went uncovered -> covered and did not become a gate.
- Recorded an existing evidence provenance defect: the field `min_re_z_from_900` is computed as `re[f >= 880].min()` (`docs/evidence/cd_backbone_2026-11-25/analyze.py:129`) and the realised minimum is the 896.28 Hz grid bin; there is no 900 Hz bin. Claims quote the bin, not the label.
- Provenance integrity: one `CorpusReader`; a `structured` table so a verified index answers with zero live registry reads (proved by stubbing all five loaders); deletion-aware staleness; atomic unique-temp publication; `doctor(strict)` fails on unknown labels except three named legacy exemptions. A stale answer prints `STALE INDEX: built ..., N path(s) changed` as its first line and exits 3 unless `--allow-stale`. `doctor` also resolves and numerically re-checks all 25 bridge edges (25/25, 0 mismatches).
- Retrieval applicability: typed request where a declared family/metric selects routes; ambiguity surfaced with candidates instead of a silent pick; tri-state `applicable|incompatible|unknown` with reasons; true routine short-circuit (empty packet by design); explicit `exact_status` so an unknown DOI is not "resolved"; mandatory required/contrary items never truncated without an id list; BM25-first passages with matched excerpts; `independence_group` disclosure so a patent family is not read as two studies.
- Evidence: 179 tests pass **with and without** the gitignored index cache (CI-safe); `doctor` 0 errors; three-arm benchmark arm C hit@5 12/19, recall@5 14/27, contrary 2/2, abstention 2/2, routine-UI negative control 3/3, duplicate discipline 2/2, gap reporting 2/2, no forbidden-id leaks, exit 0.
- Limits stated, not hidden: no blind evaluation set exists (the `validation_seen` split is post-fix, so it is a regression result and no generalisation claim is made); scope anchor 2/4 by design; the multi-model council was unavailable (provider quota) so review is single-agent; six families and nine metrics remain unanchored; six P0 sources are absent from the checkout and their routes are partial/uncovered. Reports and ledger: `docs/handoffs/research_basis_2026-12-01/`.

## 2026-12-01 - ATH reference benchmark: exact replication, parity, ABEC cross-solver, v11 screens

- WP0: corrected `tools/ath_benchmark/surface_compare.py` (source-rim frame, explicit H/V/diagonal lookup, true point-to-triangle distance, robust vertex/coplanar sections, full-360, per-tag) + new `geom_metrics.py`; 14 tests pass; validated vs the known-good Tritonia dense pair (rH 18.096/18.105, RMS 0.0065 mm). `atlas.py` fixed.
- WP1/WP2: authenticated Ath 2025-08 (zip `7da8c9a2…`, exe `19414aee…`, NotSigned, Defender clean) run for Tritonia-X/S/F/M Rev2/#488 in isolated dirs; bank `reference/ath_benchmark_2026-11-30/replication_2026-12-01/` (`INVENTORY.json`). Parity PASS: Tritonia 2021 dense, X dense, S inner wall dense, F horn, M horn; #488 full 0.30 mm (quarter-mirror fails 19/78); F/M enclosure gap 2.3–6.0 mm.
- WP3: ABEC M1/M2 executed (archived 914-dof + dense 4 526-dof). Impedance RMS 0.006; H polar <0.3 dB to 8 kHz; 8–16 kHz divergence is solver/coarse-mesh (M2−M1 HF RMS 0.38 dB).
- WP5/WP6: 18-freq v11 screens for 15 reference cases, canonical replay (`objective.replay`) exact_complete. F-strong 4.823 (best), M Rev2 `s1` sweep 10.045→6.176 / load 7.01→1.61; F same-angle control 8.114 ≈ author F 8.097, so the F-strong gain is the extension. Frozen v11 brief declares no soft size penalty; all utilizations <1.
- Critical defect: infinite-baffle `mouth_aperture` tag 12 is a rigid Neumann cap in the current solver, so the first X/#488/2021 solves were closed cavities; quarantined. Valid route is a closed freestanding shell (unbaffled, derived); true infinite baffle needs Boundary Lab or an aperture BC. GUI viewer excludes tag 12.
- GUI: 15 honest reference runs under `runs/ath_reference_2026-12-01/` (`family: ath_reference`, `reference: true`, `scored: v11_replay`) with v11 J + 11-term breakdown.
- Stage B budget overrun: 20 18-freq solves (10 initial + 4 shell + 1 F-same + 5 M sweep) vs the 12 ceiling, under direct owner instruction. Stage C/HF not run. Handoff: `docs/research/typologies/ath_reference_benchmark_2026-11-30/notes/HANDOFF_2026-12-01.md`.

## Archive

Entries dated before the current month are archived verbatim. December 2026 stays live.

- 2026-10-12 to 2026-10-22 (44 blocks): [docs/history/CONTINUITY_2026-10-12_2026-10-22.md](history/CONTINUITY_2026-10-12_2026-10-22.md) (rotated 2026-10-30).
- 2026-10-23 to 2026-10-31 (158 blocks): [docs/history/CONTINUITY_2026-10-23_2026-10-31.md](history/CONTINUITY_2026-10-23_2026-10-31.md) (rotated 2026-11-25).
- 2026-11-01 to 2026-11-30 (386 blocks): [docs/history/CONTINUITY_2026-11-01_2026-11-30.md](history/CONTINUITY_2026-11-01_2026-11-30.md) (rotated 2026-12-02).
- Machine-readable index: [docs/history/manifest.json](history/manifest.json).

## Status
- **Current (2026-12-02, parent integrator):** branch `hornfab-all-2026-11-18`; research-basis Phase 3 published in this commit with the blind failure recorded openly. Doctor 31/31 edges, 9 research modules 210 passed, 131 links clean. **The retrieval layer is advisory only — blind recall failed its floor and lost to lexical baselines; do not promote to a release gate.** Before this commit HEAD was `511fa22f`. Historical lower entries retain their own dates.
- **Current (cloud senior 2026-11-18):** Owner questions RESOLVED (R1-R25, OWNER_DECISIONS_RESOLVED_2026-11-18.md); execution = LOCAL_AGENT_PROMPT_2026-11-18.md.
- **Phase:** senior-pass implementation (owner directive 2026-10-24; WP1â€“WP17, no Synergy/MEH). **M1 DONE and pushed** (WP1â€“WP4 offline parts + WP15 repo-side plumbing; Oracle GO). **M2 DONE: WP15 fused CUDA validated on the GPU** â€” ladder, fused GPU test, measured ceiling, 12 kHz verify; Oracle GO recorded in the M2 entry. **M3 DONE** (carry-overs + WP5/WP7/WP8 calibration, zero new searches; Oracle GO-with-fixes ALL applied). **M4 DONE (2026-10-25): WP9 generators (splice/throat_blend/spherical_salmon) + WP9b GRID rows (organic/elliptical/X-shape as labeled hypotheses + HALF models) + `lecleach` SHIPPED after R9-J PASSED (owner chat directive, Fourcade verified, 0.00 mm width) + WP10 GRID adapter** â€” 12 typology smokes green on the GPU, full-vs-quarter PASS, suites 1194/0/1/0 (intended tripwire only), Oracle GO-with-fixes (doc-only) applied. **M5 WP11 DONE (2026-10-25): restarts (IPOP/BIPOP mirroring pycma) + CMA-ME QD atlas (ribs 0.12.0 â€” offline-first, +40 tests, 4 GPU screens proving budget exactness incl. a fired 4-ES BIPOP run; Oracle GO-with-fixes applied; evidence `docs/evidence/M5_WP11_2026-10-25.md`, byte-check 30/30). M5B DONE (2026-10-25): WP14 multicell CATEGORY (CADâ†’STEP route: `tools/cad/multicell.py` + `mesh/step_build.py` + the `cad` recipe/echo/example + `solve.near_correction*`/`solve_precision`/`source_profile_alpha` keys) + WP16/17 fork branches LANDED AND GPU-VALIDATED (Julia 46/46 testsets incl. all four CUDA testsets; selftests 0.020/0.0390 dB; 3-arm A/B worst 4.94e-06 dB) + FORK HOSTED (github.com/llevaachingada/hornlab-beat-bem) + PIN MOVED THERE (`760a1ec`) â€” the test_mesh_pin tripwire RESOLVED, suite 1325/0/0/0; M4 debts finished; multicell PHYSICS DEFERRED (owner â€” mouth-topology defect diagnosed, evidence preserved); CLI selftest lock-kill fix; evidence `docs/evidence/M5B_WP14_WP16_WP17_2026-10-25.md`, byte-check 33/33. M6/WP12 DONE (2026-10-25): enclosure mounting plumbed (brief.mounting â†’ the mesher's OWN keys, âˆ’mnt- cache keys, all echoes) AND MEASURED on two finalists â€” dofs +199.4 % / +106.5 %, both under the unchanged caps, enclosure J improves (a different objective landscape â€” never rank across mountings), reference parity 2.91e-06 dB; **WP13 OWNER-DEFERRED** ("don't know how necessary that is"); suite 1372/0/0/0; evidence `docs/evidence/M6_WP12_2026-10-25.md`, byte-check 21/21.** Waves 0â€“3 + CP-7 complete; CP-8a/b PASS, CP-8c CLOSED, CP-8d still FAILED (surrogate retrain pending more OSSE data â€” unchanged).
- **Done 2026-10-24:** M1: objective v2 (opt-in, offline re-score over 18,059 records: Spearman Ï(v1,v2) = 0.989, both compare-tier claims SURVIVE, v1 drift 0 â€” `docs/evidence/OBJECTIVE_V2_RESCORE.md`); WP2 driver pins with the embedded-brief grandfather; WP3 shape-only perturb + graded infeasibility; WP4 `freq_weights` + HF verify grid. WP15 repo side: `solve.cuda_fused` flag, env gating, diagnostics proof + refusal (fork branch `hornlab-search/fused-cuda` @ `fa99ee5` in `..\forks\hornlab-beat-bem`; Julia tests green). **M2 (late evening):** fork installed by SHA; ladder analytic **0.020 dB** / crosscheck **0.0390 dB** (both = base references); 3-arm A/B vs stored base-pin runs â‰¤ 2.9e-6 dB / 2.1e-05 deg (bars 0.039 dB / 1Â°); fused GPU test green ([measured] on-axis 0.0000 dB, bw 0.01-deg print precision, z_throat 3.35e-07; stale-host refusal); flag-off bit-determinism finding rebarred to a measured 1e-4 dB floor (base-pin reproduction logged); ceiling measured: fused **fits 15,984 / fails 20,237, SAFE = 12,000** (old path same mesh: 7,389 vs 2,217 MiB, 59.6 vs 9.1 s/freq); four `*_fusedcuda` configs (caps 5000/12000/12000); 12 kHz verify on the flag (4,438 dofs, 2.1 s/freq, 25Ã— fused proven). Evidence `docs/evidence/FUSED_CUDA_2026-10-24.md`; pin on `dev/fused-cuda-pin` ONLY (never main; GitHub hosting = owner action). **M3 (2026-10-25):** carry-overs @ `1dda493` + `solve.source_motion` / `mesh.rear_res_factor` / `mesh.band_split` (+ `stack_responses`, verify-only seam, `mesh_policy: band_split_v1` provenance) + the 17-job measurement pack on the stored WP5 finalists (`tools/m3_measurement_pack.py`); evidence `docs/evidence/MEASUREMENT_PACK_2026-10-24.md`; details in the M3 entry above.
- **Next (next agent):** The implementation plan's NON-OWNER-GATED work is COMPLETE as of M6/WP12: the machine carries the brief-agnostic shape surface (classical + splice/throat-blend/salmon + GRID + organic rows + rollback lecleach/iwata_ar/toroidal + saddle halves) + restarts schedules + the QD-atlas contract + the CADâ†’STEP multicell category + the enclosure-mounting route (measured: dofs +199 %/+107 %, both under the unchanged caps) + the WP16 source plug + WP17 fused-CUDA near correction (stage 1) on the hosted fork's pinned stack (`760a1ec`; installed == pinned â€” the mesh-pin tripwire is green). **Everything remaining needs the owner: [a] the brief-design consultation (deferred) â€” 2â€“4 real briefs turn the machinery from "calibrated" into "aimed"; [b] resume-or-park the deferred WP14 multicell PHYSICS (the fixture's mouth-topology defect + the full resume recipe live in `docs/ISSUES.md`'s deferred-WP14 block; WP17 stage 1 is ready for it); [c] P6a superformula campaign + P6b GSA-vs-CMA-ES bake-off (owner-gated); [d] the small parked proposals (W7 balloon density, the M3/5 calibration proposals); [e] WP17 stage 2 (fused + per-image symmetry near caches) only when symmetric-drive multicells need the GPU. WP13 axisymmetric backend = OWNER-DEFERRED ("don't know how necessary that is" 2026-10-25).** Nothing else runs without the owner.
- **Open owner decisions:** v2 objective as brief DEFAULT (today opt-in); bound proposals (`docs/evidence/TYPOLOGY_COMPARE_2026-10-23.md`); mesher bump (post-beta); surrogate OSSE top-up; GUI contrast owner click-path check remains; **P6a/P6b + W7 + the brief-design consultation + resume-or-park the deferred WP14 multicell physics (all owner-gated â€” see Next). RESOLVED 2026-10-25: fork hosting + pin (hosted fork; `760a1ec` pinned; installed == pinned â€” tripwire green); WP13 = OWNER-DEFERRED.**
- **Blockers:** none (owner gate on the pin hosting only).



