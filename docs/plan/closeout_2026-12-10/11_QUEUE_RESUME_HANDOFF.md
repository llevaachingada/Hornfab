# 11 - Queue pause and resume handoff

## ACTIVE: repair-first campaign closeout (owner clarification, 2026-12-11; baseline 4d4371c1)

**Fix what needs fixing before restarting the original Home P1-P4 campaign. Starting CMA immediately is NOT the goal.** The previous minimum-work instruction was an incorrect interpretation of the owner. Use doc 10 as the technical execution plan, with the following bounded scope and ordering. Do not bypass known consequential defects merely because an independent CMA arm could run. Defer unrelated product-development features, not necessary scientific or optimizer repairs. The parent integrates and verifies before releasing a successor.

### Required repair and validation window (before GPU restart)
- **Reduced watchdog closeout:** [12_WATCHDOG_AND_SEARCH_EVIDENCE_2026-12-11.md](12_WATCHDOG_AND_SEARCH_EVIDENCE_2026-12-11.md), ACTIVE reduced campaign repair section ONLY. Use existing scoped protected-lanes policy, small advisory/polling fix, explicit pinned resume routing, and tested cap compensation. The expanded watchdog proposal and its former P0 acceptance items are backlog, not release requirements. No new supervisor, journaling, cooperative stop, research or GUI architecture. Parent coordinates with current owners; do not reopen finished work without a demonstrated blocker.
- Start with docs/handoffs/W400_CLOSEOUT_HANDOFF_2026-12-11.md and the D15 ledger. D15 is landed; verify actual changed surfaces and don't redo its completed tests without a reason. Resolve consequential remaining identity issues (legacy vs tagged content provenance; effective links/ordered keys and transforms for included configs; incompatible source/fidelity/brief/fitness refusal) at the relevant admission/resume boundaries.
- Execute doc 10 A1/B1/C1 in parallel, then integrate: (A) materiality audit of missing/partial impedance, size, W1 support and failure ordering, repair affected scoring/admission paths with explicit versioning if semantics change; (B) prove and repair strict CMA continuation, cumulative budget and partial-generation recovery, diagnose the actual exit-75 watchdog cause; (C) fix pinned run selection, receipt/gate validity, W1 promotion/readout and J/F labeling. Use existing archive rows and deterministic replay tests; preserve history. A warm seed is a fallback after a bounded attempt to fix exact resume, not a substitute for investigating it.
- Execute doc 10 B2/B3 and C2 as bounded work, not automatic holds: repair TuRBO's actual compatible-cohort/GP/acquisition and coordinate persistence failures using the sanctioned BO environment, and CMA-ME's Home descriptor/admission/elite behavior; validate on archived/synthetic cohorts. Repair relevant lane-coverage checks and integrated gate/controller tests. One focused repair cycle and deterministic retry per failed route; if still unproven, record specific hold and reason. Both BO and QD were intended campaign experiments. Do not omit them simply to start CMA sooner.
- Reconcile W400 handoff's six open decisions before staging. Recommendation for parent: retain original P3 caps (Crowe-X 120, biradial 120, V2A 80 if admitted, hybrids 150 each); W400 v2p trial 30 valid inside proposed 160 cumulative only if a distinct, justified experiment is approved, not a duplicate. Prefer explicit W400+F variants only where they add a nonduplicative experiment; never overwrite W400-J configs. Use tracked W400 brief path. Record budget/identity decisions in 01_DECISIONS.md and distinguish proposed new budgets from existing owner authorization. V2A non-CD isolated; ATH legacy research-only. For broad v2p/Crowe-X expanded, full native mesh/shape preflight is a prerequisite if included; schedule only with explicit native-work authorization, otherwise defer those optional arms. Never promote geometry-only evidence as mesh proof.
- Run targeted unit/replay/controller tests for repaired paths and applicable environment lanes, verify actual P1 readout, and review the integrated diff. No blanket green claim from missing capabilities. Resolve remaining material issues before release or explicitly isolate a route that failed its bounded repair. No full V12 A2-A7, archive migration, GUI, scientific AI, new families, placement redesign, or full production release suite unless separately required.
- Only after this repair window: stage the reconciled original campaign successor, preserve executed evidence and caps, dry-run, freeze runtime, reconcile stale lock via documented procedure, and obtain explicit owner launch authorization for the actual manifest. Do not reuse the earlier immediate-CMA launch instruction as authorization for a materially different plan.

Existing AGENTS.md, frozen contracts, safety rules and owner-approved budgets remain binding. The execution notes below are operational constraints subordinate to this repair-first section.

### Verified starting point
- HAL branch task/closeout-scorer-queue-2026-12-10, HEAD 4d4371c1; unrelated dirty GUI/research/test/docs files present. Do not stage, revert or overwrite other lanes.
- Fresh night_status and CIM: all four original PAUSE files present; no acoustic search/controller observed; lock PID 39788 dead; CPU lock free. GPU usage 1140/8188 MiB (not a clean idle-baseline receipt); GUI/Explorer and GUI seed-check were alive. Recheck before launch. Never kill unrelated Julia/GUI processes or manually remove lock.
- P1: disk/S4, 10 verifies, 12 neck screens and 30/30 matched F/J rows plus 32 n400 rows recorded. n420_2964 interrupted at 21 rows in runs/20261211T022459Z-screen-c0ec91; count unique usable rows before assigning remaining budget. P1 readout outstanding; P2-P4 not started. night_status mislabels F as J; use raw receipts and terms.J_v11 instead.
- D15 landed (reported 180 tests, not independently rerun here); do not redo it. See docs/evidence/closeout_2026-12-10/D15_AND_PREFLIGHT_LEDGER_2026-12-10.md and docs/handoffs/W400_CLOSEOUT_HANDOFF_2026-12-11.md.

### Operational constraints (apply after the repair-first scope above)
1. Coordinate a queue-runtime freeze: no edits to imported hornlab_search code, solver packages or active controller/config scripts during measurement. Check actual processes, dirty path ownership, source/runtime identity, disk, lock and VRAM; set the five numerical thread caps to 1 and HORNLAB_GPU_LOCK=refuse. Follow hornlab-gpu-job and hornlab-night-queue, including documented gpu-clean only when safe for all other workloads; no lock deletion, dependency installs, solver builds, GUI restart or broad tests. Existing unrelated dirty files alone are not a blocker if owners confirm freeze/isolation and imported paths are stable.
2. CPU-only P1 readout/replay from explicit existing run IDs; distinguish W1/F/J, supported vs missing and measured vs failed. Check actual F cohort for missing/partial impedance or nonfinite size and W1 support; preserve immutable fitness. Do not change scorer, checkpoint or historical records. If readout is unreliable, repair the relevant readout/gate before release; explicitly hold unsupported observations.
3. Stage a NEW successor night/manifest as a continuation of the original campaign (not the separate W400 packet). Preserve old YAMLs, receipts, PAUSE files and completed results; do not blindly rerun stage.py or unpause the four old plans. Choose the first job only after the required repair and validation window is closed; prioritize scientifically useful compatible continuation and original campaign goals. P3 Crowe-X compact 120 and biradial 120 are preferred independent candidates, followed by the original hybrid arms 150 each; confirm actual config/brief/source/size5, mesh evidence and effective free keys/bounds/sigma first. Use original caps and timeout, count all prior compatible valid work against lineage budgets, no expansion. Existing mesh evidence must match the admitted configuration; geometry-only passes are not native mesh proof. Existing validated seed evidence may support a bounded ordinary-search pilot under normal per-candidate mesh/resource guards, not blanket family approval. Do not launch an arm lacking a defensible admission receipt.
4. Narrow interrupted/watchdog arms: inspect actual exit-75 reason and exact checkpoints, do not turn off safety guards. Exact resume only if current implementation and checkpoint/coordinate/fitness/seed/solver identity can be established with existing evidence or a small CPU-only replay. Otherwise hold continuation or stage a distinctly named warm-seeded CMA arm from an explicit compatible measured design, budget = original cumulative cap minus validated prior unique work, and label NEW lineage segment, not recovered covariance. No resume_latest.py newest-by-name selection, --allow-config-change, automatic extra budget, fake exact resume or rerun of completed work. Matched J/F controls remain distinct; don't substitute a different comparison.
5. Validate and repair TuRBO, CMA-ME, P4 gain gate, pinned W1 promotion and relevant system-control admission as specified above; hold only routes that remain unproven after bounded repair. V2A strict-CD remains held unless evidence supports it. P4 is not discarded: later reevaluate the original gain gate from like-for-like supported W1 evidence. Non-CD V2A is a separate research hypothesis, not a Home winner. Use explicit candidate hashes for verification if justified; W1 canonical H900-8000/V1600-8000, H75-85/V45-55, equal planes and worst then symmetric RMS; compare within same brief/source/fidelity and actual dimensions. W400 J packet stays inactive, do not duplicate P3 or add new work.
6. Prepare integrated release: pin IDs, exact configs/digests, actual runtime commit, old/new lineage status, valid/time/attempt caps, held jobs/reasons and relevant evidence in successor manifest. Use existing size-admission and search preflight (including sigma for new arms) on resolved configs; dry-run the actual successor with tools/run_campaign_night.py --night <new-night> --dry-run; no new global tooling required. Run targeted tests covering every consequential repair and its integration. Do not waive needed fixes to start an independent CMA route sooner. No full suite, native test campaign, V12, scientific AI, GUI or new geometry scope.
7. Launch only with explicit owner restart authorization (the owner may give this in the agent prompt). Show/record concise manifest diff and admission before dispatch; if authorized within the original cap, do not seek another blanket sign-off for each already-admitted job. Leave old PAUSEs intact; use documented detached launcher on successor only. One GPU controller/solve; verify real controller PID, active job/run and first valid new row, lock ownership, VRAM and no duplicate dispatch. If not ready, report exact blocker and finish the bounded repair window; any scoped release with unresolved route holds requires explicit owner approval. Freeze runtime until queue completes or a demonstrated integrity incident requires a pause.
8. Parent updates ACTIVE_STATE, CONTINUITY, ISSUES and index if needed with actual status, manifest and receipts; explicit paths only, no unrelated commit or main merge. Report one short handback: RUNNING (night/job/PID/run, first valid row), or HELD (specific blocker); list held routes, remaining cap and deferred work. Do not report a launch before it occurs.

**Stop condition:** required campaign repairs are implemented and validated, remaining route-specific holds are justified, the original successor manifest is approved, and only then the restarted workload is observed. Defer unrelated development, not material optimization or scientific integrity defects.

---

## Historical pause record (2026-12-10 23:25 ET; procedure below superseded by active section above)


### Historical instructions to code agents (not current routing)

The Home campaign queue is **PAUSED and not running**. Facts at 23:25 ET:

- No queue controller, runner, search or Julia process is alive (only the GUI and Explorer servers).
- `runs/.gpu.lock` is held by pid 39788, which no longer exists (stale). Do **not** delete or take over
  the lock by hand; the next documented launch takes over a dead holder's lock automatically.
- `PAUSE` files sit in `runs/nights/campaign_home_2026-12-11_p1..p4/`. Leave them; they stop any
  controller from dispatching the old plan.
- P1 finished: disk gate, G-S4 scorer end-to-end (admitted, objective 0.6849 = F), both sub-420
  verifies, the matched pair `n420_d5f6_fit_c1` / `n420_d5f6_v11_c1`, all 12 neck screens,
  `n400_748a_fit_c1` (exit 75 at 32 valid). Interrupted: `n420_2964_fit_c1`
  (`runs/20261211T022459Z-screen-c0ec91`, 21 rows, last row ~21:45 ET). Not run: `w1_readout_p1`.
- The three narrow fitness chunks stopped with exit 75 (watchdog) at 30-32 valid, not at their
  80-valid budget. Diagnose why (bound pin vs refusal) before any continuation (doc 10, B1).

While paused, code work on `hornlab_search/` is allowed. Follow doc 10 (the active execution
directive) for the release window. When the code work is committed, tell the owner so the queue
agent can resume.

### Historical queue-agent procedure (superseded by active section)

1. **Confirm the code window is closed.** `git status --short` shows no modified file under
   `hornlab_search/`, `tools/`, `docs/evidence/campaign_home_2026-12-11/`; latest commit names the
   doc-10 work as done; `.venv\Scripts\python.exe tools/night_status.py --since-hours 12` shows no
   running job; no `run_campaign_night` / `queue.ps1` / `hornlab-search search` / `julia` process
   (`Get-CimInstance Win32_Process`).
2. **Read the code agents' result** (doc 10 joins, CONTINUITY top entry). Apply what changed:
   - If `search/home_fitness.py` semantics changed, the old `*_fit` runs are a different identity:
     do not resume them; stage fresh arms with new names.
   - If B1 proved exact strict resume, continuation chunks may use `resume_latest.py`; otherwise
     start explicit new warm-seeded arms (no fake resume, no `--allow-config-change`).
   - Include TuRBO / CMA-ME arms only if B2 / B3 passed; otherwise drop those jobs.
3. **Run the P1 readout** (CPU): `.venv\Scripts\python.exe docs/evidence/campaign_home_2026-12-11/readout.py campaign_home_2026-12-11_p1`
   and record the G-S5 comparison (fit vs v11 at matched valid count, W1 verify of the top designs).
4. **Re-stage the successor** in `docs/evidence/campaign_home_2026-12-11/stage.py` with new job ids (never re-use a
   finished id): finish `n420_2964` as a new arm if resume is not proven; address the exit-75 cause;
   splice HF 4-16 kHz / source-alpha jobs if the code agents supplied a confirmed config. Dry-run
   every night (`tools/run_campaign_night.py --night ... --dry-run`) and size-admit new configs.
5. **Show the owner the diff of the plan and get a yes**, then remove the PAUSE files of the nights
   being launched only, and launch with `launch_detached.ps1` (MANIFEST.md command, adjusted night
   list). Verify within a minute: controller alive, "starting <night>", a julia host, rows growing.
6. Update ACTIVE_STATE, CONTINUITY, ISSUES in one commit (explicit paths only; the parent of doc 10
   owns git during its window - coordinate before committing).
