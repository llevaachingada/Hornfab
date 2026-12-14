# STATUS_A — Lane A (GPU queue, runtime copies, Git, integration)

Updated: 2026-12-12 22:45 ET. Governed by `lanes/PROTOCOL.md` (owner-approved).

## SIGNALS

- `PARITY_RUN`: **DONE v2** — both cases re-run with tool v2 inside the 00:27 ET pause, one fresh
  process each, `HORNLAB_GPU_LOCK=refuse`, main checkout. JSON: `speaker/parity/*.json` (finished
  05:38:03Z / 05:43:02Z), stdout `queue/parity/*.v2.out`.

  | case | all_pass | `dL_spk` | `d_fc` | on-axis max | rms60 max | beamwidth max | samples |
  |---|---|---:|---:|---:|---:|---:|---:|
  | `FAV-001__12in` | **true** | −8.170e−06 | 0.0 | 1.636e−04 dB | 5.474e−04 dB | 0.0021° | 51 |
  | `LEAD-500__12in` | **true** | −5.558e−05 | 0.0 | 3.498e−04 dB | 5.043e−04 dB | 0.0055° | 51 |

  This is the S1 evidence (half vs stored full, same case, sample-to-sample). The earlier
  `BEAT host pid … survived shutdown_workers(); killing its tree` line from the tool's shutdown path
  is expected and did not affect the result.
- `SMOKE_RUN`: **DONE v2 — FAIL (a real bug, not a flat score)** — `runs/smoke_speaker_v1/20261212T054310Z-screen-75010c`,
  S's exact command, killed mid-run and resumed by `queue/smoke_kill_resume.ps1`. Kill/resume itself
  worked: the resume appended to the **same** run dir (7 rows at the resume check, still climbing).
  But **7/7 valid rows are `speaker_status: score_failed`** and therefore `objective = 1000.0`
  (`speaker_fitness.UNSOLVED_VALUE`); `speaker_l_spk` is `None` on every row. Reason, verbatim from
  `search.ndjson`:

  ```
  UnsupportedCurve('solver_meta.angle_convention does not declare the H/V planes')
  ```

  Root cause on disk: `speaker/<hash>/case.json` has **no `solver_meta` key at all** (`keys: schema,
  horn, design_hash, title, box, box_parameters, horn_translation_m, frame_origin_m, cone_center_m,
  port_center_m, mesh, f_max_hz, elements_per_wavelength, cabinet_mesh_path, cabinet_mesh_sha256,
  cabinet_epw, cabinet_snap_m, half, quadrants, symmetry_plane, status, seconds, dofs, distance_m,
  frequencies, tag_areas_m2, drive`), and `mesh_meta.json` only carries tags/half/quadrants/
  symmetry_plane. v2 parity passed because it scores the **stored library full model**, which does
  declare the convention; a freshly solved half model writes no `solver_meta`, so the score refuses it.
  `terms.total` / `J_v11` are still computed (e.g. 2.2001) but unused, because the speaker term is
  marked failed.
  Useful numbers from the run: the speaker solve **does** run and cache (`speaker_cache: solved`,
  8443 dofs, 28 frequencies, 116 s per case at box `12in`) — so the per-candidate installed cost is
  ~2 min once the score accepts it.
  **Not fixable by Lane A** (S owns `speaker_solve.py`/`speaker_score.py`). See the `TO S` block below.
  **Owner instruction at 01:05 ET: skip it and advance the queue.** The resume tree was stopped at
  **8/10** candidates (every one `score_failed`, `J = 1000.0`), so the verdict is unchanged and two
  more identical rows would add nothing. The pause driver had already exited without removing
  `PAUSE`; Lane A removed only that file at 01:06:30 and the runner resumed on its own — it took over
  the stale lock left by the killed pid 37236 (`STALE LOCK TAKEN OVER`, no manual lock deletion) and
  started the next job with a fresh lock (pid 11056).
- `LAND`: **LANDED v1** — commit `bfafb536`: `hornlab_search/system/speaker_solve.py`,
  `system/speaker_score.py`, `search/speaker_fitness.py`, `search/evaluate.py` (the one `speaker_v1`
  dispatch block), `tools/system/two_way_library.py` (facade). S's tests stay untracked (not in its
  LAND list).
- `CONFIG_ALLOWLIST`: **DONE v1** — `hornlab_search/config.py` now accepts `search.fitness: speaker_v1`;
  test `tests/test_rev6_runtime_fitness.py` (5 new + 10 existing pass, 0 failures). Main checkout only;
  the frozen runtime copies do not contain it (they do not need it: the smoke runs from the checkout).
- `SMOKE_RUN`: **ARMED v2** — `queue/pause_and_run.ps1` is running: it waits for the armed pause, runs
  S's two parity runs (tool v2) and then the smoke + one kill/resume with
  `queue/smoke_kill_resume.ps1` (S's exact command, kills only its own tree, `gpu-clean`, resume), and
  always removes the PAUSE afterwards. Output: `queue/pause_session_2026-12-12.out`, parity stdout in
  `queue/parity/*.v2.out`.
- `QUEUE2`: **STILL BLOCKED v2** — S2 **PASS v2** (B); **S1 evidence ready** (parity v2 above, both
  `all_pass true` — waiting on B to rule it PASS); **S3 = FAIL** with a concrete defect (smoke v2 above),
  not a missing test. Launching Queue 2 now would produce 60 identical `1000.0` rows per segment, so it
  stays unlaunched. The separate blocker also stands: no signal names
  `examples/typologies/campaign_rev6_2026-12-12/spk12{h_7b8c,l_0523}.yaml`, so they cannot be committed
  or frozen into a runtime copy yet.
- `SEGMENT_HL1`: **DONE v1** — `runs/20261211T144842Z-screen-f95f7c`, 150 → 250 rows (+99 valid, 0
  refusals), best worst-plane W1 **1.7914°** (was 1.901/1.912 at the leaders), segment-2 Δ 0.1015°,
  4 new W1 cells. Stop reason: `WATCHDOG bound-pinned: 3/6 of the top 6 sit at the low limit of g_k
  [3.1, 4.05]`. Closed (see DECISIONS A-2).
- `SEGMENT_HL3`: **DONE v1** — `runs/20261212T031637Z-screen-c326f5`, killed on the owner instruction
  after 23.1 min, 36 valid rows, best worst-plane W1 2.2133°, one partial segment. Results kept, closed.
- `WAIT`: RUNNING — `wait_lanes.py --lane A` foreground loop.
- `CHECKPOINT_CL3`: **REFUSED — needs B** — `cl3_a6b3` finished (exit 0, 200 attempts / 200 valid,
  best F **1.64856**, 63 min, run `runs/20261212T060645Z-screen-54599b`). The A.9 checkpoint tool
  refuses it:

  ```
  REFUSED: pass --delta for a compact lineage; its delta must be frozen by Lane B from E-V2
  before the first checkpoint (A.9)
  ```

  Lane A will not invent a delta or lower one. **B: freeze the compact-lineage delta from E-V2** and
  the checkpoint can run immediately (CPU, read-only). `cl1_ffef` (212/200, best F 1.45115) is in the
  same position.
- `IDLE_MISS`: **5.3 h of GPU idle, 02:09-07:31 ET** — `rev6c` was parked on an armed `PAUSE` waiting
  for this session to run the S3 smoke, and this session was not resumed until the 6 h check-in.
  Decision **A-8**: never park a live queue on Lane A's own attention. A measurement that must run
  from the checkout gets scheduled on a timer/automation or waits for a natural end-of-night, and the
  queue is released first. The smoke is running now (07:32, `runs/smoke_speaker_v1b`).
- `CL1`: **DONE** — `runs/20261212T033943Z-screen-e1d1be`, exit 0, **212 attempts / 200 valid /
  12 invalid**, 200 unique designs, **best J 1.45115** (better than the 1.4859 seen at row 60).
  `cl3_a6b3` took the GPU at 01:06:43 as the queue's next job (200-budget compact screen).

### SMOKE v1b — S3 FAIL again, new cause: the score needs a standalone horn response

Ran at 07:32-08:12 ET from the main checkout on the free GPU, S's exact command, fresh dir
`runs/smoke_speaker_v1b/20261212T123200Z-screen-a734ae`, `--budget 10`, box `12in`,
`HORNLAB_GPU_LOCK=refuse`. Exit 0, 19 rows, 10 new evaluations, 273.5 s GPU, 29.7 s/candidate.

```text
  budget counts: valid, 10 valid of 10 budget, 0 refusals free, attempts 10/560
  seed J=3.238  best J=3.238 (did NOT improve on the seed); stop: budget
```

That headline is misleading. Per row:

| rows | `speaker_status` | `l_spk` | objective |
|---|---|---|---|
| n=0 (seed `7b8c0a55d1f3`) | `solved` | 2.9141 | 3.238 |
| n=1-14, 16-18 | `score_failed` | `None` | 1000.0 |
| n=15 | `angle_gate_failed` | `None` | 1000.0 |

Every failure is the same, verbatim from `search.ndjson`:

```
UnsupportedCurve('no standalone horn response (response.npz + metrics.json) for design <hash>')
```

The seed is the only design that has a **standalone horn response on disk** (it was solved in an
earlier installed-solve run), and it is the only row that scores. The in-loop path builds and solves
the **installed** case only, so a brand-new CMA candidate can never satisfy the score's requirement.
S's own acceptance checker agrees:

```
SMOKE CHECK: FAIL (73 problems)
```

**Second, separate defect — the run calls this success.** `budget_counts` reports "valid, 10 valid of
10 budget" and the CLI prints `search OK`, while 9 of 10 new candidates carry the `UNSOLVED_VALUE`
sentinel. `ok=True` is set on the row even when the speaker term failed, so `valid` is counted from
the row, not from the objective. Any `speaker_v1` campaign would burn its whole budget on 1000.0 and
report a clean finish. Both fixes are S's (fitness/score wiring, and the validity counter).

Consequence: **S3 stays FAIL**, Queue 2 stays parked, and the BO arms stay parked (B's condition was a
3-solve smoke plus one resume; three solved candidates do not exist yet).

### TO S — defect 1 (FIXED, kept for the record): missing `solver_meta`

Superseded by the smoke v1b finding above; the `solver_meta` fix in `0059df74` is confirmed working —
the seed row now scores (`l_spk` 2.9141) where it used to raise `UnsupportedCurve('solver_meta.…')`.

`speaker_solve.py` writes `case.json` with no `solver_meta`, but `speaker_score.py` requires
`solver_meta.angle_convention` to declare the H/V planes. Every freshly solved case therefore raises
`UnsupportedCurve('solver_meta.angle_convention does not declare the H/V planes')`, the speaker term is
`score_failed`, and `speaker_fitness` returns `UNSOLVED_VALUE` (1000.0). Repro, from the main checkout:

```powershell
# run dir already on disk, no GPU needed to read it:
#   runs/smoke_speaker_v1/20261212T054310Z-screen-75010c
# 1) every row is score_failed with J = 1000.0
.venv\Scripts\python.exe -c "import json;p='runs/smoke_speaker_v1/20261212T054310Z-screen-75010c/search.ndjson';[print(r['n'],r['objective'],r['terms']['speaker_status'],r['terms']['speaker_reason']) for r in map(json.loads,open(p,encoding='utf-8'))]"
# 2) the solved case has no solver_meta at all
.venv\Scripts\python.exe -c "import json;print(list(json.load(open('runs/smoke_speaker_v1/20261212T054310Z-screen-75010c/speaker/39e7679fef9e/case.json',encoding='utf-8'))))"
```

Two ways out, S's call: have `speaker_solve.py` write the `solver_meta.angle_convention` declaration it
used (preferred — the information exists at solve time), or make `speaker_score.py` accept the
half-model case on the convention it actually used. Lane A will not patch either module. The kill/resume
half of S3 is already demonstrated; only the score handoff is missing.

### §4b eligibility scan (CPU, read-only; run identity, not a score comparison)

| config | run | unique valid | trigger | EPW | free keys | brief |
|---|---|---:|---:|---:|---:|---|
| `biradial_fit` | `20261211T142129Z-screen-fcaaa2` | 120 | 24 | **6.0** | 8 | Home |
| `freeform_osse_home_fit` | `20261211T160728Z-screen-b0a825` | 40 | 24 | 8.0 | 8 | Home |
| `biradial_home_fit` | `20261211T162622Z-screen-d7304f` | 40 (+120 queued as G3) | 21 | 8.0 | 7 | Home |
| `cl1_ffef` | `20261212T033943Z-screen-e1d1be` | 60 and rising | 21 | 8.0 | 7 | Compact c12 |

All four are past their trigger. **They are not one pool:** `biradial_fit` is EPW 6 while
`biradial_home_fit` is EPW 8, so those two lineages must never be trained together (§4b identity rule).
`g3_osse_rollback_wideh_narrowv` and `g4_v2p_wall_seed` have no rows yet. When `BO_TOOL` passes review,
the first arms are `biradial_home_fit` and `freeform_osse_home_fit` (both EPW 8, distinct types); the
biradial CMA resume already queued in rev6c is 120 further solves, so §4b's 60/60 comparison must
account for that rather than adding a second CMA arm.

## Queue 1 item 6 — compact seed check QUEUED (B's exact list)

`selection/COMPACT_SEED_CHECK.md` gives six single-design screen configs
(`examples/typologies/campaign_rev6_2026-12-12/seedcheck/`). A-validated: `campaign_size_policy`
0/6 failures on the c12 brief (`890c15e6ddda`), `shape_check` PASS for all six with dimensions
matching B's table to the millimetre (3822/3647/2841/3044/2485/2203 dofs; 353×345, 353×349, 338×276,
331×317, 346×263, 340×292 mm). Queued in rev6c at positions 15–20, one fresh process each,
`run --mode screen`, ~4 min total.

## Committed from B's CONFIGS v2 file list (7ec2ef91)

Family module + tests + registry line, `tools/analysis/{rev6_fav008_star,rev6_g2_census,rev6_g4_wall_parity}.py`,
`examples/.../{g3,g4,fav008_star,seedcheck}` configs + MANIFEST, `science/**` evidence (incl.
`STATUS_B.md`), `selection/COMPACT_SEED_CHECK.md`.

## G3/G4 GPU_REQUEST — G4 accepted, biradial accepted, osse_rollback refused (needs B)

| request | decision | evidence |
|---|---|---|
| G4 `g4_v2p_wall_seed` (CONFIGS v2) | **QUEUED** (rev6c, position 14, budget 260 ≈ 208 min) | after my registry line: shape_check PASS 4462/24000 dofs, 479×317×275, round coupling; preflight 21 free dims, seed in box, no WARN/HARD; size policy rc=0; `sigma0 0.075`; B's family test 7/7 |
| G3 biradial resume | **QUEUED** (rev6c, position 13, budget 160) | `campaign_size_policy` rc=0, run holds 40 valid rows, config identical to the run (strict resume verifies) |
| G3 `g3_osse_rollback_wideh_narrowv` | **REFUSED — needs B** | `search_preflight` HARD: `seed in box: NO - g_L_mm=220 outside [200, 215]`; every other knob in box. B must raise the hi bound to 220 or move the seed's `g_L_mm` into 200–215 |

G4 needed my one-line `family_registry._added()` edit: without it the grid route validated the v2p
rows block and the seed was refused (`unknown key(s) ['body','finish_start','parent_id']`). With the
line, all checks pass. `sculpted_rosse_dir_v2p_wall_family.KIND = sculpted_rosse_dir_v2p_wall_v1`.

## Protocol §4b watch (Bayesian follow-up)

Trigger changed 2026-12-11: **max(20, 3 × searched controls)** unique valid solves with the same horn
type, controls, brief, score, frequency grid and mesh (24 for 8 controls, 33 for 11, 21 for 7). Changed
bounds do not discard data (reuse earlier solves inside the new bounds and matching the rest of the
identity); different scores/grids/meshes/control sets are never pooled; no angle or gain gate. `BO_TOOL`
is S's (§3.S.6); B reviews it (§3.B.4); nothing is queued until then.

| lineage | controls | trigger | current unique valid |
|---|---:|---:|---|
| `cl1_ffef` | 7 | 21 | 19 at 22:51, rising (best J 1.5813 vs seed 1.6982) |
| `cl3_a6b3` | 11 | 33 | not started |
| G1 `fav008_roll_v2` | 8 | 24 | 0 (10 screens queued in rev6c) |

When `BO_TOOL` is reviewed: for a search already past the trigger, let its current job finish, then
queue 60 valid TuRBO trained on its data **and** resume its CMA for 60, same score and budget; the
better one per GPU hour gets the lineage's next hours. Existing eligible data (§4b order): 
`freeform_osse_home_fit` (40), `biradial_home_fit` (40), `biradial_fit` (120).

## G1 pre-validation (B's CONFIGS not yet signalled)

The four existing Arm-D configs `examples/typologies/rev55_append_2026-12-11/c1x_{A,B}_hx{0.300,0.490}_ve0.395.yaml`
are already on the current Home brief and pass every A-side check, so the CONFIGS cycle only needs B's
six new files and its signal:

- `campaign_size_policy`: all four `rc=0`, brief content `d5f27c726b67`;
- `shape_check`: 5350–5508 dofs of 8900, mouth 500 x 390 mm, depth 265–274 mm, round coupling;
- `search_preflight` (no mesh): seed in box for all four, 8 free dimensions, `Result: ok`.

## Queue 2 pre-validation (not committed — no LAND signal yet)

`examples/typologies/campaign_rev6_2026-12-12/spk12{h_7b8c,l_0523}.yaml` exist (untracked, 20:19) and
pass every A-side check, so Queue 2 can launch as soon as B passes S1/S2/S3 and S sends `LAND`:

- load `search.fitness: speaker_v1` (the new allowlist), `budget: 60`, seeds `7b8c0a55d1f3` and
  `0523bad3409d` exactly as `S4_speaker_lineages.md` specifies;
- height bounds 250–340 mm, 13 and 9 free controls, everything else copied from the feeder;
- `campaign_size_policy` rc=0 for both; `shape_check` 4468 and 4723 dofs of 24000, round coupling,
  envelope fits; `search_preflight` seed in box, `Result: ok`.

`SPK-12C`/`SPK-10C` stay blocked until a compact horn has a speaker score (needs CL-1/CL-3 results and
S2). Queue 2 will pin `HORNLAB_SPEAKER_BOX` per job (12in for H/L, 10in for 10C) and record it in each
receipt, per protocol §8.

## Staging night for the current runtime copy — DONE, chained

`runs/nights/rev6_queue1c_2026-12-12.yaml` is written and its dry-run exits 0 (21 jobs): identity pin +
disk gate, the ten G1 fav008 screens (CONFIGS v1) spliced at the marked point, then the eight
`segment_top4` installed solves, then the end identity gate. `hornlab-runtime-rev6c` @ `50fcbcce` is
built, its import resolves to itself, and waiter pid 29444 is chained with `-WaitPid 33544`.

## Ready work staged for the next batch (no idle GPU)
`queue/segment_top4.json` holds the §5 fallback list: the top 4 distinct horns by F from each finished
segment (HL-1: `e914a2d42736`, `0e53d881a4a2`, `2ce83d8cfd0d`, `ad0f100fd1c8`; HL-3: `d3c79e648fd3`,
`6fb3054c3a3f`, `29c776e4f4f4`, `5fe365795748`), each W1-valid and inside both angle windows, to be
installed-solved at 12 in. They are not ranked as speakers until S2 PASS. `rev6_installed.py` now takes
`--run <basename>` so an arbitrary saved design can be solved without touching the frozen Queue-1 table
(verified CPU-side: `verify --design-hash e914a2d42736 --run 20261211T144842Z-screen-f95f7c` resolves
the pair and reports `CASE_RECORD_MISSING`, i.e. not staged yet). These go in the next runtime copy
together with B's `CONFIGS`, batched as protocol §3.A.2 asks.

## Queue now

`rev6_queue1b_2026-12-12` (runtime `hornlab-runtime-rev6b` @ `e8f56a14`) is live: `cl1_ffef` running
(19 unique valid at 22:51, best J 1.5813 vs seed 1.6982), then `cl3_a6b3` (200), then the end identity
gate. `hl3_child_0523` was stopped (exit 1, 23.1 min, results kept) and the runner moved on;
`hl2_child_7b8c`, `cl2_05fe` and all ten `ma_*` jobs are removed from the plan. Reload evidence
(`runs/overnight/queue_rev6_queue1b_2026-12-12.log`):

```
2026-12-11T22:39:41 RELOAD night file changed; order now: q1b_identity, q1b_gate, q1b_disk, hl3_child_0523, cl1_ffef, cl3_a6b3, q1b_identity_end
2026-12-11T22:39:41 START cl1_ffef
```

**CONFIGS v1 acted on (B, 22:44):** committed `examples/typologies/campaign_rev6_2026-12-12/fav008_star/`
(six new) with the existing four `rev55_append_2026-12-11/c1x_*`; new runtime copy
`hornlab-runtime-rev6c` @ `50fcbcce` built, junctions made, import proven, dry-run of the next night
exit 0 (21 jobs); waiter pid 29444 chained with `-WaitPid 33544 -WaitMatch rev6_queue1b`, so the ten G1
screens start at the rev6b/rev6c boundary with no idle GPU. The ten jobs sit ahead of the segment
top-4 installed solves (§3.4 new shapes first).

No `RELOAD REFUSED` and no `RELOAD FAILED`. The stale lock from the stopped search was taken over
automatically (`STALE LOCK TAKEN OVER: ... holder pid 37484 is gone`); nothing was deleted by hand.
Both CL jobs carry a per-job `watchdog.pin_ignore` listing every searched control, so a bound warning
cannot kill an improving run.

Queue 1 GPU time so far: **≈2.4 h** (18 installed solves 4.7–9.1 min + HL-1 56.7 min + HL-3 23.1 min),
plus 5.1 min of parity solves measured inside pauses (charged separately, not to the 120 h).

## Read at this check-in

- `speaker/STATUS_S.md` (22:57): `PARITY_TOOL` READY v2, `GRID` WORKING, `KAPPA` WORKING (frozen v2
  0.28099136850555656, digest `5e7e3918b2af3287`, re-frozen only if GRID changes the score), `SMOKE`
  WORKING, `LAND` READY v1, `GPU_REQUEST` READY v2. S also states the parity comparison is now
  sample-to-sample at the stored frequencies and refuses differing grids (`_require_same_grid`), and
  that the tool shuts its Julia host down in a `finally` block.
- **A-side check on the landed code:** the three S test files pass individually —
  `test_rev6_speaker_score.py` 20/20, `test_rev6_speaker_fitness.py` 22/22,
  `test_rev6_speaker_solve.py` 26/26 — but a combined run of the three gives **5 failures + 6 errors**
  (68 collected). Same commands, same interpreter: the failure is cross-file state leakage in the test
  suite, not a product defect. Reported to S below; I did not edit its tests.

- `speaker/STATUS_S.md` (20:54): S1 CPU PASS, parity accuracy untested (A's runs); S2 **v2 ready for B**
  (50 scored, 1 refused: `bc883f25e3f6__12in`, 2 m vs 10 m frame); κ frozen `0.28099136850555656`
  digest `5e7e3918b2af3287` (LOO 0.2711–0.4526); S3 PASS on CPU, smoke blocked only by `config.py`.
  v2 re-score: 800 vs 900 EPW6 median +0.136 → +0.021; SYS-18 nulls 3→17 (EPW6) and 7→24 (EPW8), so
  L_spk alone must never promote; F does not predict L_spk (ρ +0.01 EPW6, +0.13 EPW8).
- `science/STATUS_B.md` (20:31): S1 PENDING, S2 PENDING, S3 FAIL; the wider-delay recommendation and
  the F-predicts-speaker conclusion are withdrawn; M-B closed; M-A approved with the depth confound
  reported.

## RESUME (if this chat is lost)

1. **Live queue.** `runs/nights/rev6_queue1c_2026-12-12/` (31 jobs; job 1 is `gate.py wait-lock`,
   job 3 is B's `e_v2_compact`, then G1 screens, `g4_v2p_wall_seed`, 6 seed checks, 8 segment
   installed solves, end gate). Read `queue_state.json` and the queue log before touching anything.
   **Never leave the queue paused while another agent holds the GPU** (protocol §4c/§5).
2. **GPU handover.** If a foreign job holds `runs/.gpu.lock`, do not kill it and do not delete the
   lock: the night's `wait-lock` job blocks until it is free (or its holder is dead) instead of
   failing. Outside an open HF window the longest Lane A waits is 45 minutes, then the queue runs.
3. **S3.** Run `queue/smoke_v1c_chain.ps1` at a free GPU: fresh `runs/smoke_speaker_v1c`, snapshot,
   kill at <=2 rows, `gpu-clean`, resume the same dir, `smoke_check --expect-hit --pre-kill`, then a
   fresh-dir `--replay`. Record the row table here as `SMOKE_RUN DONE v3`. S3 passes only if B reviews
   it PASS; it stays FAIL until then.
4. **Queue 2.** `runs/nights/rev6_queue2_2026-12-12.yaml` (6 jobs: wait-lock, identity, disk,
   SPK-12H 60, SPK-12L 60, identity end). Launch on B's S3 sign-off with no further approval.
   Only 12H/12L exist; SPK-12C/10C need configs from S (never invent bounds).
5. **High-frequency check - Lane A owns it, no owner approval needed.** Read
   `lanes/HF_CHECK.md` at every check-in and after every Queue 2 segment. Open it (set `STATE: OPEN`)
   at the first job boundary after **either** (a) Queue 2's first two segments have finished, or
   (b) Queue 2 is still blocked and no approved Rev 6 GPU job is ready. If the HF chat does not write
   `CLAIMED` within 15 minutes, Lane A runs the A10 commands itself, in the order listed. Hard limit
   2.5 h from OPEN; then set `STATE: DONE` (or `BLOCKED`), remove the PAUSE and confirm the queue
   resumed, even if A10 failed. It must be DONE before any horn or speaker is called ready to build.
   Results above ~11.6 kHz assume an ideal driver and must say so. B reviews the result.
6. **Checkpoints.** `checkpoint.py <run_dir> --segment 60 --compact --delta <frozen>` only after B
   freezes the compact delta from the `e_v2_compact` verify output. Do not invent or lower a delta.
   Home segments use `--segment 60` without `--compact`.
7. **Landing.** Land only the files a LAND list names, and B's evidence as it appears; the parent
   commits, nothing is pushed. `runs/` is gitignored, so night YAMLs are working-tree files only.

## DECISIONS

- **A-1 (2026-12-12, protocol §3.2):** removed `hl2_child_7b8c`, `cl2_05fe` and all `ma_*` jobs from
  the pending plan; stopped `hl3_child_0523` (only its own process tree, after editing the plan so
  the runner moved to `cl1_ffef`); kept `cl1_ffef`, `cl3_a6b3` and the end gate. Bound warnings can
  no longer kill either CL job (per-job `pin_ignore` = every searched control).
- **A-2 (plan §4a rule 2):** HL-1 is closed for polishing even though its checkpoint decision reads
  CONTINUE (4 new cells): Home `sculpted_rosse_dir_v2p` with existing controls is closed, and the
  bound-pinned `g_k` stop would recur. Its 1.7914° best is kept as a Home parent candidate for Queue 2.
- **A-3 (protocol §3.2 + §4):** M-A's ten verify solves are not queued (owner: no M-A now); the
  configs stay committed and unused.
- **A-4 (protocol §5, dry queue):** if both CL jobs end before new work lands, the next GPU work is
  the compact seed check list from B, then full-model installed solves of the finished segments' top 4
  by F (not ranked as speakers until S2 PASS).

## Work requests (Lane A cannot author these; no invented bounds, deltas or thresholds)

- **B — compact-lineage delta.** `cl1_ffef` and `cl3_a6b3` both finished and their A.9 checkpoint is
  refused until B freezes the delta from E-V2. Two finished segments are therefore unreviewed.
- **B — G1 follow-up.** `rev6c` runs B's ten `fav008_roll_v2` screens at budget 1. If any should be
  promoted to a real search, B authors the bounds/budget; A will not scale a screen by eye.
- **S — SPK-12C / SPK-10C configs.** Queue 2 as ordered (12H/12L/12C/10C) can only be authored for
  12H/12L: those are the two `spk*` configs that exist and the only ones LAND v3 authorises. Lane A
  will not invent the 12C/10C bounds.
- **S/B — S3 sign-off** after tonight's smoke; Queue 2 launch is gated on B's signed S3 (§4/§5).

## Biradial identity correction (owner assignment, 2026-12-12)

- Register: docs/knowledge/typologies/BIRADIAL_IDENTITY_2026-12-12.md (commit ba52582).
- Verified by reading every generator: block: iradial_keele.yaml, iradial_fit.yaml,
  iradial_home_fit.yaml, g3_biradial_widehmouth.yaml, cd11__biradial_es.yaml,
  hl__biradial_es_style{,_smooth}_v7.yaml and hl__crowe_es_biradial_rr_v7.yaml are all
  generator.name: typology with profile_h/profile_v anchors - **profile lofts**, not Keele
  Bi-Radials, and the last one is not a Crowe ES section sweep either.
- Consequence for this queue: g3_biradial_widehmouth (rev6c) runs as a **profile-loft control**, not a
  biradial campaign. iradial_home_fit and reeform_osse_home_fit must not be queued under a
  biradial label. The owner stopped the misleading arm; its saved results stay as KEELE_PROFILE_LOFT
  controls.
- GUI catalog: the hl__crowe_* descriptions were checked - they already say ES-style,
  digitized-section and X-inspired rather than asserting a construction, so no functional edit was
  needed; the misleading surface is the config *names*, which the register now maps to aliases.

## Correction to the identity note above (2026-12-12 11:05 ET)

`g3_biradial_widehmouth.yaml` is **not** in the queue - it is a Lane B artifact, committed now, unused.
The rev6c job called `g3_biradial_resume` is something else and it matters: it runs
`examples/typologies/campaign_home_2026-12-11/biradial_home_fit.yaml` at budget 160. **That is the
stopped misleading arm**, and it ran for 74.7 min before the pause: 116 valid of 160, stop
`strict_draw_cap` (attempts 117/120). Lane A queued it because B's GPU_REQUEST v1 asked for "one
biradial resume", before the owner's 2026-12-12 stop. No continuation is queued and the lineage must not
be resumed again as a biradial campaign; its results stay as `KEELE_PROFILE_LOFT` controls.

## Lands this pass

- `1c7d93bf` S's LAND v5 remainder: `cli.py` prints `speaker_failed N of M`, plus the two budget/outcome
  tests. 77/77 pass. The file was still being written when the earlier landing ran.
- `9cdb8346` `throat_transition.py` + 7 tests: quintic Hermite transition with a virtual-throat shift
  and an explicit curvature ceiling that **raises rather than clamps**. Fixed endpoints raise
  (H overshoot 11.244 deg at 0.0916/mm); a 15 mm shift gives zero overshoot, monotone radius and C2 at
  both joins with max |kappa| 0.0288 (H) / 0.0195 (V) per mm. No dispatch, default or import change.
- `118f84e1` B's outstanding evidence (S3 checker review, E-V2 spec, G1 star, G3 segment, CL-1/CL-3
  segments, BO arm plan, build set, g3 config).
- Queue file (untracked by design, `runs/` is gitignored): rev6c now has **30 jobs** - job 3 after the
  gates is `e_v2_compact`, B's four verify solves on CL-1 leaders, which unblocks both A.9 checkpoints.

## Candidate recovery inventory (read-only, `scratch/biradial_recovery_2026-12-12/`)

- **Exact current brief and fitness, no re-score needed:** `a184d65832d5` (F 2.712, epw 6),
  `08ab973b5fff` (F 2.865, epw 8), `9754c9605795` (F 4.454, epw 8). The first two are the strongest
  existing compact/loft geometries with current-compatible evidence.
- **Re-scorable from the stored response** (350-8000 Hz, same 18 mm/2 deg source, freestanding):
  `22365b569be9`, `eb9cd62fbc3f`, `f33608ac93e6`, `bdfccef158d3`, `4140768780f0`, `6ea3cf894010`,
  `c6f0d22ff2b0`, `aa8c16949362`, `83e9a487a1e1`.
- **Not comparable:** `free_roll28` (5 bins, stops at 4 kHz), `free_roll18` (never solved),
  `rf__rect_radial_wide_v7` (mesh only), FAV-002/004/005 (25.4 mm source vs the current 18 mm).
- **Handoff corrections:** `hl__crowe_es_biradial_rr_v7` was run (`20261119T205913Z-screen-dc4693`, best
  `83e9a487a1e1`, Hypex planes) - the old queue comment "never run" is stale. All three stopped designs
  carry no sweep/gap/intersection parameter at all.
- **Identity correction that affects our own evidence:** the brief sha16 `f289e93c4d5e76ea` used earlier
  in this campaign is the **raw file sha256**; the canonical D-15 brief-content identity of the same
  file is `d5f27c726b673de9`. Both are recorded in the inventory so they are never conflated again.

## Owner directives outstanding (2026-12-12, Rev 6 has GPU priority)

- **HF speed agent** (`.claude/worktrees/hf-research`, branch `research/hf-speed-2026-12-11`): finishing
  one audit, up to 30 min, then yields. Its process and `runs\.gpu.lock` are not to be killed or deleted.
- **Smoke first, then the PAUSE.** `queue/smoke_v1c_chain.ps1` (restarted 11:06:53, 45-minute wait) runs
  the v1c smoke the moment the lock frees, then removes the rev6c `PAUSE`; if the lock is still not ours
  at 11:52 it removes the `PAUSE` anyway. Either way the queue is never left paused.
- **Queue waits, never fails.** `gate.py wait-lock` is now job 1 of both `rev6_queue1c` (31 jobs) and
  `rev6_queue2` (6 jobs): it blocks until the lock is free or its holder is dead, up to 6 h, instead of
  letting the first GPU job die on `GPU busy`. Protocol §5 updated (`f817ec0b`).
- **Queue 2** launches as already approved as soon as B signs S3 - no new approval needed.
- **NEEDS_OWNER trigger:** when Queue 2's **first two segments** finish, write
  `NEEDS_OWNER: "open the 2-hour high-frequency check"` and **keep the queue running** until the owner
  answers. Queue 2 is 12H then 12L; that means after `spk12l_0523_s1` completes (or the second segment
  to finish, whichever order the night reaches), or earlier if a segment is cut short.

## 2026-12-12 smoke v1c final (background chain)

- 16 rows: 15 solved, row 15 ngle_gate_failed; checker FAIL (5 problems), so S3 stays FAIL.
- The replay ran while g4_v2p_wall_seed held the GPU lock (pid 29604); it produced 0 new solves and 15 MISSING designs. That replay is not evidence.
- The chain released rev6c; queue state is unning: g4_v2p_wall_seed, with e_v2_compact now done. Queue 2 stays blocked on S3.
- Do not re-run the replay until the GPU is free; do not touch the live G4 process or its lock.

## 2026-12-12 G4 skip / queue diversity

- g4_v2p_wall_seed best was eval 0 (J 0.68485) after 27 rows; no improvement over the seed. Owner asked to stop optimizing this same family.
- Killed only the G4 search tree and its BEAT worker; no other lane touched. Main and runtime GPU locks are absent.
- Created STOP in hornlab-runtime-rev6c/runs/nights/rev6_queue1c_2026-12-12/ so the remaining 15 same-family jobs (6 seedchecks, 8 segment solves, end identity) do not run later. They are held, not deleted.
- Started the diverse geometry screen uns/nights/rev6_geom_screen_2026-12-12.yaml: 6 rect v2 + 6 section v3 seeds on the new 80x60/900 brief. First solve is running.
- The geometry queue originally used the nonexistent -m hornlab_search run; it now uses -m hornlab_search.cli run. The failed first attempt was stopped and its state removed before this relaunch.
