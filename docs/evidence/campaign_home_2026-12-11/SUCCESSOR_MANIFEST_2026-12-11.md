# Home campaign 2026-12-11 - successor manifest (LAUNCHED 2026-12-11 02:36 ET)

Continuation of the original P1-P4 campaign after the repair-first closeout
(`docs/plan/closeout_2026-12-10/11_QUEUE_RESUME_HANDOFF.md` and the ACTIVE reduced section of
`12_WATCHDOG_AND_SEARCH_EVIDENCE_2026-12-11.md`). Owner authorized the restart in the agent session;
the launch receipt is recorded in section 4. This document is the launch record, not a request.

## 1. Scope and identity

- Baseline: commit `4d4371c1` plus the repair pass in this branch (exact runtime commit recorded at
  launch; no edits to imported `hornlab_search/` after the freeze).
- One score cohort: brief content `d5f27c726b673de975ec5814267ef50daa047d8612b6462e23b2b63d7e1129b3`
  (`home_two_way_80x50_xo900_w500_steady`), objective v11, size5 soft.
- `home_w1_v1` (F) stays opt-in for the search arms; the matched control is v11 J. F, J and W1 are
  reported separately and never ranked against each other.
- W400-J is **not** in this successor (D-23). V2A is held (non-CD). ATH is research-only.
- The old p1..p4 YAMLs, PAUSE files, receipts, logs and run directories are untouched.

| Arm | Config | Config sha | Pinned run | Stored cap | Internal cap | Tail | Physical target |
|---|---|---|---|---|---|---|---|
| n420_d5f6_fit | `n420_d5f6_fit.yaml` | `1a8d5ffbe880` | `20261211T003653Z-screen-b5551e` | 80 | **153** | 7 | 160 |
| n420_d5f6_v11 | `n420_d5f6_v11.yaml` | `31b4491fde0c` | `20261211T011003Z-screen-24eb2d` | 80 | **153** | 7 | 160 |
| n400_748a_fit | `n400_748a_fit.yaml` | `73f62116e231` | `20261211T015220Z-screen-0b19f9` | 80 | **151** | 9 | 160 |
| n420_2964_fit | `n420_2964_fit.yaml` | `ad05c4895e24` | `20261211T022459Z-screen-c0ec91` | 80 | **151** | 9 | 160 |

Compensation rule (doc 12 ACTIVE item 4): internal cap = authorized physical cap minus the proven
uncharged tail (evaluated-but-untold rows after the external kill). Both caps are recorded here; no
historical record or cap check is changed. The P4 extension uses 249 (260 minus a one-population
tail allowance) and never overspends; raise to 260 minus the measured r2 tail (<= 253) before r4
starts if desired.

## 2. Nights (staged under `runs/nights/`, copies beside this file)

Queue order (live since 09:53 ET): `r2 -> system8 -> v12diag -> r3 -> freeform_hybrid_2026-12-11`.
`r4` is **HELD out of the controller**: its 3 x 249 n4xx extensions are the micro-variation spend
the owner rejected on 2026-12-11.
`v12diag` is a CPU-only V12-A diagnostic replay (stored responses, no GPU); it was placed after
`system8` because its independent audit repairs were not complete at the 03:44 swap.

| Night | Jobs | Gate |
|---|---|---|
| `campaign_home_2026-12-11_r2` | disk; `requires` p1 pair + 748a (`--min-valid 30`, run-id pins); four strict resumes; four W1 verifies; TuRBO narrow; CMA-ME W1 150; readout | disk + P1 usable |
| `campaign_home_2026-12-11_system8` | owner-directed ~8 h combined horn+woofer block (J1 compare-bl, J2 four installed leader cases at EPW=8, J4 repeat, J5 two W1 horns, J6 six-point pose sweep, J8 CPU readout); plan and gates in `docs/evidence/sys_block_2026-12-11/PLAN.md` + `PREREGISTRATION.md` | disk 20 GiB; 8 h hard stop |
| `campaign_home_2026-12-11_v12diag` | CPU-only V12-A diagnostic replay over the frozen stored-response cohort + grid-sensitivity stratum; writes `docs/evidence/v12_diag_2026-12-11/`; no solver or GPU | disk; replay fixtures green |
| `campaign_home_2026-12-11_r3` | disk; Crowe-X 120 and biradial 120 (both completed), then the same-family `hyb_ba`/`hyb_ab` 150 x2; W1 verifies; readout (the four installed fixed-pose cases moved to `system8` J2, not duplicated). The remaining same-family tail is held by a STOP after `hyb_ba` (2026-12-11 09:53 ET); those jobs are controls, not an extension. | disk |
| `campaign_home_2026-12-11_r4` | **HELD, not in the live controller.** Frozen `any_improved` 0.10 screen gate; three narrow extensions to 249; TuRBO round 2; final verifies; readout. The three 249 extensions are the micro-variation spend the owner rejected; revisit only with a new decision. | disk + P4 gate |
| `freeform_hybrid_2026-12-11` | Two new identities: `freeform_osse_home_fit` (Home-size `osse_rollback`, budget 40) and `biradial_home_fit` (re-bounded Keele biradial, budget 40); verify top 2/3; readout. Both pass size policy, shape_check, 64/64 `search_preflight`, and the night dry-run. | disk 20 GiB |

- Bo/QD identity: the CMA-ME arm runs the new opt-in W1 descriptor config
  `examples/typologies/campaign_home_2026-12-11/qd_n420_d5f6_w1.yaml`
  (`w1_h_mean_deg`/`w1_v_mean_deg`, archive protocol `cma-me-archive-v4-w1`, H 75-85 / V 45-55,
  1-degree cells, 150 valid, unchanged seed 912221). The legacy `qd_n420_d5f6.yaml` is an archived
  exploratory control and is not run. TuRBO consumes the repaired strict cohort admission and the
  bounded fit retry; it runs only if the pinned run has >=100 unique W1-eligible rows (after the
  resumes it has about 150) and a qualifying 0.5 deg W1 gain, else it writes a typed `held` receipt.

- Scoped protection (`protected_lanes`): `protected_lanes_successor_2026-12-11.yaml` lists exactly
  the four narrow configs. A bound-pin / no-gain / stall verdict advises for them; refusal storms,
  timeouts and every other hard guard still stop. Default `examples/protected_lanes.yaml` unchanged.
- P2/P4 searches are structured `kind: search` jobs with `config:` + explicit `resume:` so the
  watchdog attaches to the exact run and the config stem.
- Held: V2A (`v2a_fit`), W400-J packet, ATH. Deferred optional W400 follow-ons (`v2p_broad`,
  `crowe_x_expanded`) require full native mesh preflight and native-work authorization.
- TuRBO and CMA-ME enter only if their bounded repair passes (B2/B3); otherwise the route is held
  with the recorded reason and the job is removed from the night before launch.

## 3. Admission receipts (2026-12-11, CPU-only)

- Strict identity + cap check for all four resumes: `resume_latest.py --run-id <id> --budget
  <internal> --check` -> exit 0, `decision: resume`, `coherent: true`, canonical brief
  `d5f27c72...`, legacy provenance value ignored, remaining 131/142/129/140.
- P1 prerequisite gate: `gate.py requires campaign_home_2026-12-11_r2 campaign_home_2026-12-11_p1
  n420_d5f6_fit_c1 n420_d5f6_v11_c1 n400_748a_fit_c1 --min-valid 30 --expect-run-id ... --dry-run`
  -> exit 0, `status: admitted`, three `usable` arms with coherent checkpoints.
- Storage policy: every staged search config admitted (`admission_id 02ccd4ce...`, brief
  `d5f27c72...`), unchanged from the owner-approved P1-P4 plan.
- Night dry-runs: `run_campaign_night.py --night runs/nights/<night>.yaml --dry-run` -> exit 0 for
  r2/r3/r4; no dispatch.
- Watchdog replay of the three stored pin cases under the r2 policy: same verdict, `would_stop:
  False` (advisory); the runner regression shows the advisory is logged once and a subsequent
  refusal storm still exits 75.
- Real P1 readout (C2): 106 screen observations, 76 W1-eligible; 10 verify, 10 eligible; F/J/W1
  separated; no artifact writes.

## 4. Launch (owner-authorized; executed)

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 `
  -Script tools\night_queue\queue.ps1 `
  -ScriptArgs "-Nights campaign_home_2026-12-11_r2,campaign_home_2026-12-11_r3,campaign_home_2026-12-11_r4 -Log runs\nights\queue_campaign_home_2026-12-11_successor.log"
```

**Launched 2026-12-11 02:36:13 ET, controller pid 35932**, runtime code `9b2259c0` (launch receipt
`444831ef`; provenance `git_head 9b2259c0`, non-search GUI dirt only).
`runs/nights/queue_campaign_home_2026-12-11_successor.log` records `starting
campaign_home_2026-12-11_r2`; `g_r2_disk` admitted (93.42 GiB), `g_r2_req` admitted (30/30/32 valid),
`n420_d5f6_fit_c2` resumed (`--resume runs/20261211T003653Z-screen-b5551e --budget 153`); first new
row `n=30` design `d1c88f079a6e` objective `1.1961` (not cached). The stale lock (pid 39788) was
taken over by the documented path and now names the live resume.

- The stale `runs/.gpu.lock` is taken over by the documented launch path; it is never removed by hand.
  Old PAUSE files stay in the p1..p4 directories; the successor nights have none.
- **Queue swap 2026-12-11 03:07 ET:** the old controller (pid 35932) was stopped **controller-only**
  (its r2 runner pid 3700 was left alive and continued solving); the new controller (pid 24536) was
  launched with the order `r2, system8, r3, r4` and `-WaitPid 3700 -WaitMatch run_campaign_night`.
  The runner skips completed job ids from `queue_state.json`, so r2 is not re-run. The system block
  (owner-directed ~8 h horn+woofer) therefore starts after r2 and before r3; the four installed
  fixed-pose leader cases were moved from r3 into system8 J2, not duplicated.
- **Queue swap 2026-12-11 03:44 ET:** controller 24536 was stopped controller-only (runner 3700
  preserved) and controller pid 29288 was launched with the order
  `r2, system8, v12diag, r3, r4` and `-WaitPid 3700 -WaitMatch run_campaign_night`. The CPU-only
  V12 replay sits after system8 because its independent audit repairs were still in progress.
- **Foreign controller stopped 2026-12-11 03:45 ET:** a separate controller (pid 22124) for
  `rev55_sci_append_2026-12-11` had been waiting on the old controller 24536. When 24536 exited it
  woke and started its GPU night while r2 was live; its pre-hygiene `gpu-clean` refused with
  `GPU busy` (r2 pid 35376) and no solve was dispatched. Controller 22124 and its runner 2168 were
  stopped controller/runner-only. That append is not part of this queue and needs its owner to
  relaunch it after this queue.
- **Freeform queue swap 2026-12-11 09:53 ET:** controller 29288 was stopped controller-only and
  controller pid 19492 was launched with the order `r3, freeform_hybrid_2026-12-11` and
  `-WaitPid 10052 -WaitMatch run_campaign_night`; the r3 runner was preserved. r3 had already
  completed Crowe-X + verify and biradial + verify and was running `hyb_ba`; a STOP file holds the
  remaining same-family tail (`verify_hyb_ba`, `hyb_ab`, readout). r4 is out of the controller.
  The freeform configs passed size policy, shape_check, 64/64 `search_preflight` and the night
  dry-run; nothing was launched before the night.
- **2026-12-11 freeform/DI pivot:** geometry dossier
  `docs/research/typologies/freeform_hybrid_portfolio_2026-12-11.md`; DI readout
  `docs/evidence/design_intelligence_r2_2026-12-11/READOUT_design_intelligence_r2_2026-12-11.md`.
  The n4xx/hyb continuation is stopped; the freeform night is the next GPU spend.
- **Queue complete 2026-12-11 11:48 ET:** `freeform_hybrid_2026-12-11` finished exit 1; both
  searches produced 0 W1-eligible rows (osse F 3.237, biradial F 4.454), both verifies refused,
  readout 80 observations / 0 eligible. The best successor result remains the `hyb_ba` verify:
  `4086770a3c43` W1 1.8907, F 0.6289, J 1.9591 (best J `7b8c0a55d1f3` 1.9538; control 1.8416).
  Controller 19492 exited; no GPU lock; r4 held and not run.
- Freeze imported code and the campaign config/spec set until the queue completes or an integrity
  incident requires a pause.
- Pause: `New-Item runs\nights\<current night>\PAUSE`; stop: `New-Item ...\STOP`.
- Known setup-window limitation (OPEN in ISSUES): a resume rewrites the strict artifact with
  `last_generation: null` until its first completed tell, so a hard kill inside that window makes
  `resume_latest --check` refuse that arm (typed hold, not silent corruption). The exact one-line
  repair is recorded in ISSUES; it must land before the next campaign restart.

## 5. Backlog (not release blockers)

- Controller policy v2 (typed verdicts, cooperative stop, attachment identity): doc 12 historical
  section, not implemented. The reduced fix (advisory dedup + refusal polling) is in.
- Strict-artifact `lib_shas: {}` weakness and the bounded tail accounting (additive reconciliation
  field): recorded in ISSUES, not changed.
- `home_w1_v1` and the 900-5600 Hz load profile are not yet registered in
  `SCORING_REFERENCE.md`/`metrics.yaml`.
