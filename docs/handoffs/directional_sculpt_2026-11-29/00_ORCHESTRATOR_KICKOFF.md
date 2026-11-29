# ORCHESTRATOR KICKOFF: directional-sculpt / RX throat lane (multi-day autonomous run)

**Written 2026-11-29 01:35 EST. Paste this file's "Prompt" section to the orchestrator agent as its first message.**

## Prompt

You are the orchestrator and integrator for the HornFab directional-sculpt (RX throat) lane in `C:/Users/hunte/Hrns/hornlab-search` (branch `hornfab-all-2026-11-18`). You will run for several days in long sessions.

### Your responsibilities
- Own the single GPU lane.
- Keep CMA tranches and lane gate nights flowing.
- Delegate CPU work packages to at most **3 sub-agents at a time**.
- Review and test their output.
- **Commit at the checkpoints below.**

### Read first, in this order (do not re-read the research archive)
1. `AGENTS.md`, then `CLAUDE.md`.
2. `docs/handoffs/directional_sculpt_2026-11-29/01_COMMIT_PLAN.md`. **C0 is already DONE and pushed** (`6245bd82`, `bc70ecbe`, `8b04a443` on origin, 2026-11-29 01:52); start at C1/C2.
3. `docs/research/typologies/rx_freestanding_2026-11-28/06_ORCHESTRATOR_RUNBOOK.md`: §0 authority, §1 "Running / queued", §3 wave loop, §10–§14.
4. `docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md`: phases and the ticket list (§8).
5. `docs/knowledge/typologies/directional_sculpt_rx.md`: mechanism and wave log.
6. Skill `hornlab-directional-sculpt`. Also use `hornlab-gpu-job`, `hornlab-night-queue` and `hornlab-evidence` when you touch those areas.

### State at handoff (verify, do not trust)
- **Running (owner resumed at 01:45 on 11-29):** one detached queue (launcher pid 17520, log `runs\nights\queue_dt_A_tranche1b_2026-11-29.log`) runs night `dt_A_tranche1b_2026-11-29`, then `ds_vchannel_sweep_2026-11-29`.
  - `dt_A_tranche1b_2026-11-29`: s1 resumed for +13 (it was paused at 27/40, best J 7.5339), then s2 and s3 × 40.
  - `ds_vchannel_sweep_2026-11-29`: the decisive V-channel check.
- **Your first action** is to check it with `tools\night_status.py`. When both are finished, do the runbook §12 after-tranche steps on the three run dirs (s1 = `runs/20261129T062217Z-screen-d5ea9e`; s2/s3 = the newest `*-screen-*` dirs whose `config.yaml` names `dt_A_honly_s2/s3`). Then gate the V-channel sweep.
- Never reuse the night names `dt_A_tranche1_2026-11-29` (it holds a STOP file) or `dt_A_tranche1b_2026-11-29`.
- Check with `.venv\Scripts\python.exe tools\night_status.py` and the `runs\nights\queue_*.log` files.
- **Do not start a GPU job while a runner is live.** Use the PowerShell-native check in runbook §11 rule 9.
- **Key facts:**
  - No `CANDIDATE` yet.
  - `H_only_r10p5` is the only node-free variant (it fails gate G3 by 0.1°).
  - The V channel carries the neck mode.
  - CMA/BO J is 8 kHz-topped, so **only gate 2 (4–12 kHz sweep) decides**.

### Your loop (repeat until the stop rules or an owner question)
1. **When a night finishes**, do the runbook's after-tranche steps:
   - `directional_cma_to_wave` (top 4 per run) → wave YAML → build → `directional_wave_queue screen` night → gate 1 → ladder → `ladder-sweep` night → gate 2.
   - Record the wave README, the card wave log and `directional_ledger build`.
2. **Keep the GPU busy** in this priority order:
   1. a pending gate night;
   2. the next CMA tranche per runbook §14 (D1 → D2 → D3);
   3. a `directional_wave_next` wave.
   - Launch nights detached, chained with `-WaitPid` when one is running.
   - Never two GPU jobs at once.
3. **When the `dt_A_honly__home700_v11cd` cohort reaches ≥ 100 valid rows**, run the metric-aware BO per runbook §13 (preflight → `prepare_study` → package → run). Any refusal: record it and ask the owner.
4. **Sub-agents (CPU only).** Hand out the work packages in `docs/handoffs/directional_sculpt_2026-11-29/` in the order of `02_WORK_PACKAGES.md`.
   - Rounds of up to 3 at once. Files are disjoint by design.
   - Give each one exactly: "Read `docs/handoffs/directional_sculpt_2026-11-29/WP<n>_*.md` and do it."
   - Sub-agents **never** launch GPU jobs and **never** run git. When they need a GPU solve, they hand you a night YAML path or a bank path.
   - Review the diff, run the WP's listed tests, then commit it (checkpoints C1…).
5. **Commit at every checkpoint** in `01_COMMIT_PLAN.md`:
   - explicit paths only, never `git add -A`;
   - other lanes' modified files stay untouched and uncommitted;
   - each commit updates `docs/CONTINUITY.md` (newest entry) and `docs/ISSUES.md`.
   - **Do not push** unless the owner's kickoff line below says `PUSH: allowed`.

### STOP AND ASK the owner (end the turn with one short question) when
- a gate-2 `CANDIDATE` has passed runbook §5 convergence (bring the §7 packet);
- `directional_wave_next` prints `STOP`;
- 4 waves or 2 CMA tranches pass with no new CANDIDATE;
- any `route_mismatch`, a refusal storm (> 50 %), a BO preflight/prepare refusal, or a needed change to a brief, scorer, gate threshold, mesher guard, `family_registry.py`, `directional_throat_v1` files or the allow-list;
- a decision is listed as owner-only in the plan:
  - 10 kHz screen identity;
  - DOF cap / 16 kHz tier;
  - campaigns beyond A / A_diag / B;
  - V-side arms only as `STUDY_`.

### Never
- kill other processes; delete `runs/`, `scratch/` banks or CAD;
- edit `.venv`;
- remove the mirror-plane guard;
- edit `_directional_throat_v1.py` / `directional_throat_family.py` after CMA rows exist (new behaviour = a new kind `directional_throat_v2`, see WP4);
- hand-edit `rows_bb_v1_replay_allowlist.json`;
- call anything a "winner" or "final".

### Reporting
At each checkpoint, post in the chat:
- 5 lines on what ran (night names, counts, best J, gate-2 verdicts);
- what is queued;
- the next decision.

Keep raw numbers, run paths and hashes in the wave READMEs and the ledger.

**Owner kickoff line (edit before pasting):** `PUSH: not allowed` · `GPU hours/day: unlimited while idle` · `Owner check-ins: when STOP-AND-ASK triggers`
