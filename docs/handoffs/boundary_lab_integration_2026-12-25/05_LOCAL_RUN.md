# The local run: finish it on the owner's PC without stopping

For one Claude Code session on the owner's Windows PC. Written 2026-12-25.

**Authority:** the owner pasting the start message is the go-ahead for stages 0 to 6 below, including the GPU test (decision 3) and WP2, WP3 and WP4
as cut down here. It covers nothing else. This session is the **parent integrator** and the only one that commits and pushes.

**Starting again:** if this session ends for any reason, a new one reads this file, finds the first row in Progress that isn't `passed` or
`blocked`, and carries on.

## Progress

Update this table in every commit. States: `not started`, `working`, `passed`, `blocked: <reason in ten words>`.

| Stage | What the owner gets | Needs | State | Proof |
|---|---|---|---|---|
| 0 Get ready | Nothing on screen | - | passed | Panel installed in `boundary-lab-hornfab` (`5033c9d`), engine doctor exit 0, link tests 38 passed |
| 1 The link on Windows | Send a horn, press Solve, get the score, on the real PC and the real graphics card | 0 | passed | [E26](../../evidence/boundary_lab_integration_2026-12-25/README.md): 29 of 29 lines on the RTX 4060, beams within 0.0005 dB, four boxes ticked |
| 2 GPU test of their engine | A yes or no: may nights move to their engine later | 0 | passed | [E27](../../evidence/boundary_lab_integration_2026-12-25/README.md): yes, nights may move. Same answers and memory, 0.77 to 1.08 times our time |
| 3 The panel | Horn list, every horn type, goals, inside Boundary Lab | 1 | passed | [E28](../../evidence/boundary_lab_integration_2026-12-25/README.md): 38 of 38 lines from a fresh install. Five types, each score within 0.002 of HornFab's own. 60 of 76 types usable |
| 4 Whole speakers | Horn, box, woofer and crossover in one Boundary Lab file | 1 | passed | [E29](../../evidence/boundary_lab_integration_2026-12-25/README.md): sum within 0.099 dB with box air off, and back with a score. R3, 14 of 15 speakers: in a damped box `wrap051` still wins |
| 5 Nights feed it | Last night's best horns waiting in the panel, plots drawn | 1 | passed | [E30](../../evidence/boundary_lab_integration_2026-12-25/README.md): five files open in 1.0 to 1.8 s with plots, and a moved slider is compared with the right parent, 24 of 24 |
| 6 Wrap up | One pull request, ready for the owner to merge | the rest | passed | [E31](../../evidence/boundary_lab_integration_2026-12-25/README.md): `gate.py` 87 of 87 lines on the final code, app tests 1,193 passed, link tests 67 passed. PR #93 is up to date, merged by the owner on 2026-12-26 |

## Read first, nothing more

1. `AGENTS.md`, for the hard rules. They win over this file.
2. [03 Architecture and contracts](03_ARCHITECTURE_AND_CONTRACTS.md): sections 5 (conversions), 7 (what a plugin can and can't do) and 12 (traps).
3. [The link guide](../../guides/BOUNDARY_LAB_LINK.md), all of it. It is the contract.
4. The one work package you are on, in [04](04_WORK_PACKAGES.md). Skill for anything on the GPU: `hornlab-gpu-job`.

## How to work without stopping

- **Don't ask when this file, 04 or the guide answers it.** For anything small, pick the simplest option, write one line about it in the commit, go on.
- **Something fails:** find the cause and fix it. The same error twice: stop on it, add a dated block to `NOTES_FOR_SENIOR.md` and a line to `docs/ISSUES.md`,
  mark the stage `blocked`, and **start the next stage whose "Needs" are met**. A blocked stage is an honest result.
- **A pass line is missed:** report the number. Never widen a line, skip a test, or add a correction factor to get there.
- **Commit and push after every finished piece**, not at the end. `docs/CONTINUITY.md` and `docs/ISSUES.md` go in the same commit. Check that the remote SHA matches.
- **Look at it, don't assume it.** After any change to the panel, look at the real window: `gate.py` saves pictures, and computer use can click and look at Boundary Lab.
  Use `gate.py` for repeated clicking and computer use for judging how it looks and feels. The first time, computer use asks the owner to allow Boundary Lab, so do that
  **in stage 1, early**, while the owner is still around. If it isn't available, use the pictures and say so. It is not a reason to stop.
- **Graphics card:** one job at a time, under the GPU lock. Set `HORNLAB_GPU_LOCK=refuse`. If a search or a night is running, do CPU and code work until it ends. Never stop it.

## Never

- Merge a pull request, push to `main`, force-push, or throw away uncommitted work (no `reset --hard`, `stash drop`, `checkout -- .`, `clean`).
- Write to anyone: no messages, issues or comments, and nothing to Boundary Lab's repo.
- Touch the old Boundary Lab 0.5.0 folder (`bl_results.BL_SOURCE_PINS`), or edit any Boundary Lab, BEAT, HornLab or Julia file. The plugin folder our installer writes is ours.
- Change scoring, a goal, `docs/plan/01_CONTRACTS.md`, or the default engine.
- Start a night or a new search campaign, or delete a run.
- Build a search inside the panel. That waits for JW Sound's answer (decision 2). So do WP6 and everything after it.
- Put the owner's draft message, or guesses about JW Sound's plans, in this repo. It is public.

## Stage 0. Get ready

1. **Check first that nothing is running from this checkout** (a night, a search, the app). Changing branch under a running night changes its code half way. Something is
   running: leave it alone, wait for it to end, and only read until then.
2. Keep the PC awake while this runs. In a background PowerShell, and stop it at the end:

   ```powershell
   Add-Type -Name P -Namespace W -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'; while ($true) { [W.P]::SetThreadExecutionState([uint32]"0x80000001") | Out-Null; Start-Sleep 30 }
   ```

3. `git fetch origin claude/happy-mccarthy-hhbfgp`, then switch to that branch. If git refuses because of uncommitted files, commit exactly the files it names on the branch
   they are on, as `wip(local): keep work before switching`. **Don't push that commit.** Tell the owner in the end report.
4. Put your name in `docs/ACTIVE_STATE.md` as parent integrator.
5. A second copy of Boundary Lab, **next to** the old one. Don't use their `01_install_update` file: it asks questions and can replace the tested version.

   ```powershell
   git clone https://github.com/JWSound/boundary-lab.git C:\Users\hunte\Github\boundary-lab-hornfab
   cd C:\Users\hunte\Github\boundary-lab-hornfab
   git checkout 5033c9d
   py -3.12 -m venv .venv
   .venv\Scripts\python.exe -m pip install -e ".[gui]"
   .venv\Scripts\python.exe -m pip check
   .venv\Scripts\python.exe -m beat_engine instantiate --backend cuda
   .venv\Scripts\python.exe -m beat_engine instantiate --backend cpu
   .venv\Scripts\python.exe -m beat_engine doctor --backend cuda
   ```

6. From the HornFab folder: `.venv\Scripts\python.exe integrations\boundary_lab\install.py --boundary-lab C:\Users\hunte\Github\boundary-lab-hornfab`

**Passed when:** the installer says the panel is installed, and `.venv\Scripts\python.exe -m pytest tests\system\test_boundarylab_link.py -q` passes.

Both copies of Boundary Lab share one settings store on this PC, so a setting changed in one shows up in the other. Write down the ones you change.

## Stage 1. The link on Windows (WP1's gate)

```powershell
$env:HORNLAB_GPU_LOCK = "refuse"
.venv\Scripts\python.exe -u integrations\boundary_lab\gate.py --engine beat_cuda
```

It picks three stored horns of different types, opens the real window, presses Solve, changes one horn, saves, reopens, kills the scoring half way, solves the same horns on
HornFab's own engine, and prints a table. Exit 0 is a pass. The report and pictures are in `runs\.boundary_lab\gate\<time>\`.
Not enough horns found, or a poor choice: name them with `--horn RUN DESIGN`, best a simple one, one with a morph, and a V11 campaign horn.

Then look at it yourself:

- [ ] The panel is readable at this laptop's screen scaling, nothing cut off
- [ ] **Open in Boundary Lab** on a run page in the HornFab app opens the horn (the app's own button, not the robot)
- [ ] Boundary Lab's plots are drawn after a solve, and the graphics card did the work (watch `nvidia-smi` during it)
- [ ] After closing Boundary Lab no Julia or Python process of it is left, and graphics memory is back where it was

**Passed when:** `gate.py` exits 0 and the four boxes are ticked. Evidence note E26 with the table, two pictures and the versions. The lines are WP1's: beams 0.05 dB, score 0.01,
same mesh, reopened horn, nothing lost.

**If beams differ by more than that on the graphics card only:** run the gate again with `--engine beat_cpu`. CPU fine and GPU off means their CUDA build differs from ours at this
precision. That is a finding for stage 2. Report it, don't tune it.

## Stage 2. GPU test of their engine (WP5)

Exactly as [WP5](04_WORK_PACKAGES.md#wp5-gpu-test-on-the-rtx-4060) says, with its table of cases and pass lines. **One hour of graphics card time, then stop and report.** Start from
`probes/engine_direct.py`, `probes/speed_check.py` and `probes/engine_request.py` in the [evidence folder](../../evidence/boundary_lab_integration_2026-12-25/probes).
Use a separate Python environment. Our own engine is measured in the same sitting, not taken from old notes.

**Passed when:** every case is measured and written up, whether the engine meets the lines or not. The write-up starts with one sentence: may nights move to it, yes or no.

## Stage 3. The panel (WP2, without the search)

Build in this order. Each one is a commit that works by itself.

1. **Horn list** in the panel: search box, small pictures, double-click to load. Fed through the shared folder like everything else, by a new `link` command. Plain Qt.
2. **Every horn type** from `hornlab_search/gui/static/param-catalog.v1.json`, starting from that type's own baseline, with its named sliders grouped as the browser app groups them.
3. **Goals:** pick a goal, see the score against it. The goal's name is always next to the score. Never compare two scores with different goals or score versions.
4. **Open a solved horn with its plots drawn** (E16, `probes/link/night_to_blab.py` is the rig). Stage 5 needs this too.

Rules from the contract hold: no `hornlab_search` import in the plugin, no scoring in the plugin, both sides of `PROTOCOL` change together.
Extend `robot.py` and `gate.py` with each piece, and add offline tests.

**Passed when:** starting from a fresh plugin install, the robot picks a goal, builds 5 horn types, solves them, and each score equals HornFab's own within 0.01. The solves show in
Explorer. You looked at the window, and a person who doesn't program can follow it: plain words, no file paths, no hashes.

## Stage 4. Whole speakers (WP3)

Steps 1 to 4 of [WP3](04_WORK_PACKAGES.md#wp3-whole-speakers-as-one-project), then question R3. Skill: `hornlab-system-integration`.
R3 is capped at **3 hours** of graphics card time. Time one speaker first. If all 15 don't fit, do the top 5 and 3 random ones. Report the ranking with and without box air.
Report only: no scoring change comes out of this.

**Passed when:** one 17 December finalist opens with its crossover in place, and its summed response matches HornFab's within 0.2 dB. If box air makes the two differ for a real physical
reason, show it with box air switched off as the check, and report both.

## Stage 5. Nights feed it (WP4)

Use the newest finished night on disk. Don't start one. The files are written after a night by one command that a night can call later. Don't change any night script.

**Passed when:** the top five each open from a "From last night" list within 5 seconds with plots drawn, and each one still knows its horn (move a slider, solve, compared with the right parent).

## Stage 6. Wrap up

1. The full offline suite once, by the `hornlab-test-targeting` skill. Then `gate.py` once more on the final code.
2. Update the link guide, 03, 04, the packet README, `docs/ACTIVE_STATE.md`, `docs/INDEX.md` and `docs/CODE_MAP.md`.
3. Push. Remote SHA matches, no unexplained dirty files, CI is green or its cause is named. Update the pull request's text. Leave the merge to the owner.
4. Stop only what you started: the keep-awake loop, the app, Boundary Lab.
5. End report for the owner, a sound system designer who doesn't program: what works now, in one table. What to try first, in three steps. What is blocked and why. What only they can
   decide. Plain words, no em dashes.
