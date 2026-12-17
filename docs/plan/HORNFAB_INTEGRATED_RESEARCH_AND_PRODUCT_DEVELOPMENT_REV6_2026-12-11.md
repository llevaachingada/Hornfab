# HornFab Master Plan — Rev 6.2 (whole loudspeaker first)

> **2026-12-16 component-assembly status:** CPU-first component preview, exact cabinet identity,
> shared draft workflow, and one authorized matching-source 10in_28L cabinet-only reference solve
> are recorded in [`docs/evidence/component_assembly_2026-12-16/README.md`](../evidence/component_assembly_2026-12-16/README.md).
> Matched validation shows material installation physics error; preview stays research/diagnostic
> and is excluded from optimizer ranking/finalization. Rev 6 campaigns, scoring identities and
> objective versions are unchanged.

Date: 2026-12-11. Owner direction this revision implements:
- the end game is **building speakers**, so combined horn + woofer optimization is the main program;
- the GPU starts working **now**, on existing code, while agents build and fix software in parallel;
- the open decisions are **resolved here** (§11), by owner delegation. Agents do not send them back to the owner.

This is the one governing plan. Rev 6.0 is kept only as history. `AGENTS.md` and the frozen `docs/plan/01_CONTRACTS.md` still win on
conflict. *Height* means the vertical size of the mouth seen from the front; *depth* is throat to mouth. Dimensions are W × H × D.

---

## 0. Start here

| Lane | Orchestrator for | First job | Prompt |
|---|---|---|---|
| **A** | GPU queue, runtime, Git, integration | Start Queue 1 on a frozen copy of the code, then fix the runtime bugs | §12.1 |
| **S** | Whole-loudspeaker engine | Make the real horn + woofer + cabinet solve fast, score it, put it in the search loop | §12.2 |
| **B** | Horn geometry, seeds, science review | Keep Queue 1 fed with horn lineages; check S's results | §12.3 |

All three start at once. Agents do not wait for the GPU, and the GPU does not wait for agents.

---

## 1. Architecture decisions

| # | Decision | Why |
|---|---|---|
| D1 | **The main searches optimize a complete loudspeaker**: horn, woofer, cabinet and crossover together. Horn-only searches are feeders and controls. | Owner's goal. The project's own rules doc says the horn score cannot judge height, woofer match, cabinet or the driver sum (`docs/evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md` §1.1, §3). |
| D2 | **Use the real installed simulation inside the search, over the full range.** No crossover-band-only shortcut, and no "separate horn plus cached woofer" approximation driving the search. | A narrow band breaks as soon as the crossover moves, and a speaker is heard over its whole range. The approximation ignores how each horn changes the woofer's sound. |
| D3 | **Get the speed from symmetry, not from cutting physics.** The speaker is left-right symmetric. The solver already supports that half model (`hornlab_search/solve/beat.py:26`, quadrants `14`), but the installed-speaker tool solves the full model every time. | Stored full solves: 250–897 s at 12–22 k unknowns and 51 frequencies. A half model has about half the unknowns. A clean half-cabinet cut is already prototyped (`docs/evidence/queue_audit_2026-12-11/review_scripts/halve_cabinet_prototype.py`). |
| D4 | **Score speakers with published listening research**, not weights we invent (§3.2). | Olive's preference model; equation and definitions checked this session in US patent 8,311,232 B2. |
| D5 | **The constant-angle rule stays binding.** It is inside the speaker fitness and is a pass/fail gate for promotion. | `AGENTS.md` owner rule. |
| D6 | **Whole-speaker selection starts on day 0**, before the new engine exists. The best horns from each search get the existing installed solve, and the next search starts from the best *speaker*, not the best horn. | No idle waiting for software. |
| D7 | **The GPU runs from a frozen runtime copy**; agents edit the main checkout freely. | Owner asked for solves and coding in parallel. Today a code edit can change a running queue's next job. |
| D8 | **Three lanes, one writer each, one integrator (A), one GPU controller.** | Fits the three-writer limit in `AGENTS.md` and gives the speaker engine its own full-time lane. |
| D9 | **Plan at measured speed and overfill the queue.** Keep at least 24 h of ready work queued at p50 speed; add more at every check-in. | The queue keeps finishing early. |

---

## 2. What we know

### 2.1 Evidence that shapes the plan
- **38 complete installed simulations exist** (16 distinct horns, 10 and 12 inch woofers, 51 frequencies from 40 Hz to 4 kHz; horn, cone and port
  solved separately, with the full 3-D field). They are the speaker engine's test set. They use two mesh policies: 22 favourite cases (EPW 6) and
  16 others (horn EPW 8). **Never compare across the two.**
- **The best horns so far are a tie:** `7b8c0a55d1f3`, `5f97d52b0b2d`, `4086770a3c43` (wobble 1.89–1.91°). `7b8c` has the best loading of the three and
  is the default speaker parent.
- **`0523bad3409d`** (470 × 306 × 303 mm, wobble 2.36°) loads well at low frequency (Re z 1.01 at 900 Hz). It is the second speaker parent, suited to
  an 800 Hz crossover.
- **Klangfilm horns** (222–244 mm tall) look good at the crossover in a rough screen but wobble 6.7–9.9°. They are useful *controls* for the height question.
- **Height and crossover trade** (ideal two-source estimate, 12 inch): going from 900 to 800 Hz gains about 2.0 dB at ±25° vertical. Cutting height
  from 310 to 222 mm gains about 2.3 dB, but raises the vertical angle at 1600 Hz from about 56° to 78°.

### 2.2 Live state to recheck first
Branch `task/rev55-sci-2026-12-11` at `1118023c`; about 75 dirty paths; GPU lock free but the GPU is partly busy with another process; 89 GB disk free.
Known bugs:
- `cma_me.py:1440` and `cma.py:1089` crash on text fields;
- `pin_from_cma.py:319-330` silently skips grid knobs;
- `night_status` shows a phantom running job;
- the night reload accepts edits to finished jobs.

### 2.3 Conflict decisions (additions to App. A.1)

| # | Decision |
|---|---|
| X1′ | One budget only: §8.1. Hours from earlier handoffs are never added together. |
| X3′ | Compact horns: height bounds 290–355 mm under the current targets. The wobble leaders sit at 306–337 mm. |
| Y1 | The 60-horn crossover audit is a lead, not proof: idealised woofers, coarse data, not reproduced. The speaker engine replaces it. |
| Y2 | The earlier cheap-synthesis search (`sys_t1_v1`), interference-index score and three-arm test are **dropped** in favour of the real solve. |

---

## 3. The whole-loudspeaker engine (contract for Lane S)

### 3.1 Data flow
```
horn recipe ─► standalone solve (existing, 900–8000 Hz) ─► angle, wobble, F, loading, size ──┐
     └─► half-model installed solve: horn + cabinet + woofer + port, 300–4000 Hz ─► fields ──┤
                                  crossover solve on CPU (no new BEM) ◄──────────────────────┘
                                              │
                          speaker curves ─► L_spk ─► speaker_v1 fitness ─► CMA
```
Each result stores four separate identities: physical solve, installation (cabinet, woofer, pose), crossover settings, scoring. A stored field is
re-scored, never re-solved, when only the crossover or scoring changes. `system/combine.py` stays the only place fields are summed.

### 3.2 Speaker score (fixed; do not redesign)
1. **Driver sum.** Normalise each driver to its own on-axis response, then apply an ideal acoustic LR2, LR4 or LR8 target at `fc`, which is what a DSP
   crossover aims for: `P = LP·P_L/P_L(0) + HP·P_H/P_H(0)`, with the sign that makes LR2 sum in phase. Above 4 kHz use the standalone horn field.
   This supports no loudness, distortion or headroom claim.
2. **Curves**, all averaged in energy:
   - listening window: 0°, ±10°, ±20°, ±30° horizontal and ±10° vertical;
   - early reflections, the energy mean of five groups:
     - floor: −20, −30, −40° vertical;
     - ceiling: +40, +50, +60° vertical;
     - front: 0, ±10, ±20, ±30° horizontal;
     - side: ±40 to ±80° horizontal;
     - rear: ±90 to 180° horizontal, taken from the 3-D field;
   - sound power: solid-angle-weighted 3-D field (the stored grid is **not** equal-area);
   - in-room curve: `PIR = 0.12·LW + 0.44·ER + 0.44·SP`.

   Definitions follow `C:/Users/hunte/Github/boundary-lab/src/blab/spinorama.py` (pinned `15f9a89`).
3. **One common EQ** flattens the ½-octave-smoothed listening window, limited to ±6 dB.
4. **Loss** over 300–8000 Hz, lower is better: `L_spk = 2.49·NBD_ON + 2.99·NBD_PIR + 2.32·R_PIR`.
   - `NBD` is the mean absolute deviation inside ½-octave bands, ten log-spaced points per band.
   - `R_PIR` is the RMS distance in dB of the in-room curve from its own best-fit line.
   - The coefficients are Olive's. **Declared change:** his smoothness term is an r², which gives a perfectly flat curve no credit and so would
     punish constant-directivity horns. `R_PIR` replaces it. Bass extension is left out because the box sets it. Report the original terms too.
   - `L_spk` is a band-limited adaptation, **not** a published preference rating.
5. **Crossover solve**, for every candidate: `fc` ∈ {800, 900, 1000, 1100, 1200} Hz, three slopes. **Owner decision 2026-12-11 (binding):**
   the horn delay is **locked to the on-axis phase alignment at `fc`**; there is **no free delay in the fitness**. The former "extra
   delay within ±0.25 ms" is report-only, not searched. Pick the lowest `L_spk` and report the runner-up. 700 Hz is report-only.
6. **Always report** next to the score: angle and wobble per plane, vertical dips within ±10° and ±40°, installed beamwidths, throat loading from
   `0.7·fc`, driver spacing, size.

### 3.3 Search fitness `speaker_v1`
`speaker_v1 = L_spk + κ·F`, where F is the unmodified `home_w1_v1` value.
- Freeze κ on the EPW 8 calibration set, so that the spread (IQR) of `κ·F` is half the spread of `L_spk`; **owner decision 2026-12-11: κ is
  recomputed after the in-phase re-score and frozen again** (with its hash) before it steers any search. Speaker quality leads; the constant-angle
  rule always counts.
- Horns whose mean angle is more than 5° outside either window skip the installed solve and get a value worse than any solved candidate.
  **An unmeasured H or V angle is refused** (missing or censored W1 support is never treated as in-window, never as zero).
- It is an opt-in research fitness, not an objective version, and is never ranked against J or F.

**To be promoted as a speaker:** both angle windows valid, worst-plane wobble ≤ 3.0° (Home) or ≤ 4.0° (Compact), and a full-model installed check.

### 3.4 Standing contracts
- Wobble and angle come from `metrics.home_measurement`, profile `816cb3e56efdf5dd` (called W1).
- Home brief is `d5f27c726b67`. Never mix it with `752322463e35` or `7d952879710c`.
- Stored fields are per unit acceleration. Missing loading is "unsupported", not zero.
- Smallest meaningful wobble change: 0.11° for Home; measure it for Compact.

---

## 4. Dependencies

```
A: runtime copy ─► QUEUE 1 starts ───────────────────────► keeps running ─► QUEUE 2 (speaker search)
A: bug fixes R1–R5 ────────────────────────────────┐                              ▲
S: S1 fast half-model solve ─► S3 in-loop fitness ─┴─► new runtime copy ──────────┘
S: S2 speaker score on the 38 stored cases ─► S3     (S2 also ranks Queue 1's installed solves)
B: horn configs ─► appended to Queue 1;  B reviews S1–S3
```
Critical path: **S1 and S2 → S3 → Queue 2**. If S3 slips, the day-0 speaker loop (§7.1) keeps whole-speaker work moving with today's tools.

---

## 5. Organization

| Lane | Writes only | Reviewed by |
|---|---|---|
| **A** | `hornlab_search/search/{cma,cma_me,pin_from_cma}.py`; `tools/{night_status,run_campaign_night}.py`; `runs/nights/rev6_*`; `docs/evidence/campaign_rev6_2026-12-12/queue/**`; Git; `CONTINUITY`, `ISSUES`, `INDEX`, `ACTIVE_STATE`, `AGENTS.md`; `tests/test_rev6_runtime_*` | B |
| **S** | new `hornlab_search/system/speaker_{solve,score}.py`; new `hornlab_search/search/speaker_fitness.py`; its one dispatch line in `search/evaluate.py`; `tools/system/two_way_library.py`; `tests/test_rev6_speaker_*`; `docs/evidence/campaign_rev6_2026-12-12/speaker/**` | B |
| **B** | `examples/typologies/campaign_rev6_2026-12-12/**`; `examples/briefs/compact355_2026-12-12/**`; `tools/analysis/rev6_*`; new generator modules; `docs/evidence/campaign_rev6_2026-12-12/{selection,science}/**` | A |

**Nobody edits:** `hornlab_search/gui/**`, `explorer/live.py`, `system/combine.py`, `system/dsp.py`, `objective/**`, `bo/**`, existing generator families,
`01_CONTRACTS.md`, the hf-research worktree, installed packages.

**One writing agent per lane at a time.** Read-only helpers are fine. Only A touches Git and the queue. Lanes hand work to A as files changed, commands
with real output, and PASS/FAIL/NOT TESTED per item. A change lands after its reviewer signs.

### 5.1 Frozen runtime copy (A, first task)
1. Commit Queue 1's configs and scripts on the current branch, explicit paths only. Leave other lanes' dirty files alone.
2. `git worktree add --detach C:/Users/hunte/Hrns/hornlab-runtime-rev6a HEAD`, then junction its `runs` and `system_runs` to the main checkout's folders.
3. Start the controller from that folder with the main `.venv` Python and `PYTHONPATH` set to the runtime folder.
4. **Proof before launch:** inside a job's environment, `import hornlab_search` resolves to the runtime folder; the night dry-run exits 0; the GPU lock is
   the shared one.
5. **Trap:** evidence scripts insert their own repo root into the import path. Every script a job runs must be the copy **inside** the runtime folder.
   Config paths are also the runtime folder's.
6. Nobody edits the runtime folder. New configs and code reach the GPU as a new copy (`rev6b`, …) at a queue boundary, after tests pass.
7. **Fallback:** if step 4 fails twice, run Queue 1 from the main checkout and limit all lanes to new, non-imported files until the next boundary.

---

## 6. Work orders

### 6.A Lane A

| ID | Work | Done when |
|---|---|---|
| A0 | State check (App. A.2, WO-A0); add the §11 amendment text to `AGENTS.md` | state file written |
| A1 | Runtime copy (§5.1) and **Queue 1 launch** | first job solving |
| A2 | Runtime fixes R1–R5 (App. A.3), in the main checkout while the GPU runs | App. A.3 test command exits 0 |
| A3 | Check in every 6–12 h: results, append work, keep ≥ 24 h ready, report | check-in note |
| A4 | Queue 2 launch from a new runtime copy once S3 passes | speaker search running |
| A5 | Final portfolio and **build packages** (§7.4), with S and B | two packages |

### 6.S Lane S

| ID | Work | Done when |
|---|---|---|
| **S1** | **Fast installed solve.** Move the build, merge and solve functions from `tools/system/two_way_library.py` into `system/speaker_solve.py`; the tool then imports them. Add: the horn half, by mirroring the quarter mesh in y only; the cabinet half, from the prototype (4 mm snap); symmetry plane `yz`; about 28 frequencies over 300–4000 Hz, 1/12-octave from 600 to 1600 Hz. Accept any design hash, not just favourites. | A stored case rebuilds to the same mesh hash. Two stored cases, one per mesh policy, match their full solve over 300–4000 Hz: on-axis ≤ 0.3 dB per driver, ≤ 0.5 dB RMS within ±60°, beamwidth ≤ 1.5°. Seconds per candidate reported. |
| **S2** | **Speaker score** (§3.2) in `system/speaker_score.py`, CPU only. Run it on all 38 stored cases and on every Queue 1 installed solve. | Tests pass: two co-located sources sum flat; two spaced point sources null at `asin(c/2fd)`; re-scoring never calls the solver; driver order and sign checks. One-page readout: 800 vs 900 Hz, 10 vs 12 inch, effect of height, and whether the horn-only F predicts speaker quality. |
| **S3** | **In-loop fitness** `speaker_v1` (§3.3), beside the `home_w1_v1` branch in `search/evaluate.py`. | With the key absent, results are byte-identical; κ frozen with a hash; kill and resume works; a 10-candidate smoke run finishes. |
| S4 | Speaker lineage configs (§7.2) | handed to A |
| S5 | After the first speaker results: cabinet width and woofer/horn position variants; a one-page feasibility note on a shallow woofer waveguide | variants queued |

**Status (2026-12-13, Lane S):** **S1 PASS** (B): half vs full solved sample-to-sample on both mesh
policies - on-axis 0.010 / 0.009 dB, RMS60 0.019 / 0.013 dB, beamwidth 0.160 / 0.170 deg, dL_spk
0.0000 / -0.0001 with the same fc and slope; 190-215 s per candidate at 51 frequencies. **S2 PASS**
(B): `speaker_l_spk_v2`, search grid `g28_5dd2b042`, kappa `0.49933954412631865` (digest
`2fbd08b5547c2a89`, leave-one-out 0.3827-0.6661). **S3 implemented**: a fresh 10-candidate smoke
(`runs/smoke_speaker_v1c/20261212T161357Z-screen-a5a42b`) has 15 solved rows (l_spk 2.78-3.08, fc
800), one legitimate angle-gate refusal, and an untouched-case kill/resume proof; the cross-run replay
is pending a GPU-free rerun (the first attempt hit `GpuBusyError`). Three real defects were found and
fixed on the way - in-loop `solver_meta`, the standalone `response.npz` written before the score, and
the speaker validity accounting - plus a strict-loop fix so one gate refusal resamples instead of
ending the search. **S4**: SPK-12H/12L configs validated. **S5**: cabinet-width variants and the
woofer-waveguide feasibility note. Evidence: `docs/evidence/campaign_rev6_2026-12-12/speaker/`.
Queue 2 waits on B's S3 signature.

**If S1 is not fast enough:** up to 3 min per candidate, run it on every gated candidate. At 3-8 min, run it on the best quarter of each search segment and use
the day-0 loop between segments. Never fall back to a narrow band.

### 6.B Lane B

| ID | Work | Done when |
|---|---|---|
| **B1** | Horn configs for Queue 1 (§7.2–7.3) and the compact brief; preflight each (App. A.2, WO-A2 and WO-A3) | A can append them |
| B2 | Official W1 replay and seed shortlist (App. A.2, WO-A1), ranked for **speaker** use: loading at 700–900 Hz, height, steadiness | 24–40 seeds |
| B3 | Review S1–S3 against §3. Check κ, and whether the top 5 speakers change without `R_PIR` or with ±50 % on one weight | signed PASS/FAIL |
| B4 | Two mechanisms that directly help the speaker, on speaker parents: per-plane roll timing (M-A) and H-only throat waist (M-B), App. A.7 | paired results |
| B5 | CPU-only, when idle: split-plane parity (App. A.4, WO-B2); alternate-angle replay (App. A.6) | notes |

---

## 7. Experiments

### 7.1 Queue 1: starts now, existing code only

| Order | Jobs | p50 hours |
|---|---|---:|
| 1 | **Speaker library, 12 inch, installed solves:** `7b8c0a55d1f3`, `5f97d52b0b2d`, `4086770a3c43`, `0523bad3409d`, `8cebebf89fe7`, `d18619ed243c`, `c0c68e441525`; low-height controls `e3225da2241d` (244 mm), `9398657f75fe` (222), `bc883f25e3f6` (209); compact seeds `ffef21b39989`, `05fe12484ab9`, `a6b3a35c9367` | 1.8 |
| 2 | Same, 10 inch, for `7b8c`, `0523`, `ffef`, `05fe`, `a6b3` | 0.7 |
| 3 | HL-1 exact resume, +150 | 1.3 |
| 4 | HL-3 and HL-2, 200 each | 3.3 |
| 5 | CL-1, CL-2, CL-3, 200 each | 3–5 |
| 6 | Compact seed check: shortlisted seeds, one solve each | 0.7 |
| 7 | **Day-0 speaker loop**, repeated: installed solve of the top 4 distinct horns from each finished segment → rank with S2 → the next child search starts from the best speaker | 0.6 per round |
| 8 | Overflow: +200 on every lineage that is still improving | 8+ |

- Items 1–3 need only a small entry script plus the resume path the r2 night already used, so the GPU starts before B's configs are ready.
- Every new CMA config copies the r3 `hyb_ba` search block (strict mode), which avoids the logging crash. No CMA-ME jobs until R1 lands.
- Installed jobs use the existing EPW 8 horn / EPW 6 cabinet policy, so they compare with each other.
- Until S2 is ready, rank the day-0 loop with the existing system8 read-out.

### 7.2 Lineages

**Speaker lineages (Queue 2, fitness `speaker_v1`)**

| ID | Parent | Woofer | Role |
|---|---|---|---|
| **SPK-12H** | `7b8c0a55d1f3` | 12PR300 | main Home speaker |
| **SPK-12L** | `0523bad3409d` | 12PR300 | loading-rich, 800 Hz route |
| **SPK-12C** | best compact horn by S2 | 12PR300 | compact horn, big woofer |
| **SPK-10C** | best compact horn by S2 | 10PR320 | closest driver spacing |

Horn knobs and bounds come from the matching horn lineage, with height free from 250 to 340 mm (355 for compact). First segment 60 candidates, then 100 at a time.
If S2 shows a different parent makes a better speaker, use that parent.

**Home horn feeders (brief `d5f27c726b67`, fitness F)**

| ID | Recipe |
|---|---|
| HL-1 | exact resume of `runs/20261211T144842Z-screen-f95f7c` |
| HL-2 | child of `7b8c`; frees `g_exponent` 4.2–5.2 and `g_tmax` 0.93–0.99; width 430–495, height 290–330 |
| HL-3 | child of `0523`; width 430–500, height 280–330; other knobs at the seed run's bounds |

### 7.3 Compact horn feeders (brief `compact355_80x50_xo900_c12_v1`, fitness F)
Width ≤ 345 mm so the outer shell stays ≤ 355.6; height 290–355 mm.

| ID | Seed |
|---|---|
| CL-1 | `ffef21b39989` |
| CL-2 | `05fe12484ab9`; if it shares CL-1's root, use the next independent seed |
| CL-3 | `a6b3a35c9367`, in its native v2 family (the v2p port is optional and needs a parity test) |

### 7.4 What we hand over at the end: build packages
For the top two speakers, **one Home and one Compact**:
- horn CAD and print split;
- cabinet drawing;
- woofer and compression driver part numbers;
- crossover starting settings;
- predicted curves, with known gaps stated;
- a step-by-step measurement plan for the first prototype.

A package is a prototype to build and measure, not a finished product claim.

---

## 8. Five-day campaign

### 8.1 Budget (GPU hours actually used)

| Work | Hours | Share |
|---|---:|---:|
| **Whole-speaker search, horn + woofer in the loop** | **72** | 60 % |
| **Installed speaker library, finalists, cabinet and position variants** | **16** | 13 % |
| Horn feeders and horn-only controls | 20 | 17 % |
| Mechanisms on speaker parents | 4 | 3 % |
| Reserve, used for whole-speaker work by default | 8 | 7 % |
| **Total** | **120** | |

Whole-speaker work is 88 of 120 hours, or 96 with the reserve. If S3 is late, its hours go to the day-0 speaker loop first, then to feeders.

### 8.2 Schedule

| When | GPU | Agents |
|---|---|---|
| First hours | — | A builds and proves the runtime copy |
| Day 0–1 | Queue 1 | S1, S2; R1–R5; B1–B3 |
| Day 1–2 | Queue 1 plus the day-0 speaker loop; short S1/S3 test solves between jobs | S3; reviews |
| Day 2–4 | **Queue 2: four speaker lineages** | S5, B4, check-ins |
| Day 4–5 | Best two lineages pushed deeper; full-model checks; cabinet variants | build packages |

### 8.3 Running rules
- **Speed:** plan at measured p50: 30 s per Home horn, about 20 s per compact horn (estimate), 4–15 min per full installed solve. Recompute from receipts at each check-in.
- **Keep it full:** below 24 h of ready work, A appends. Append only; never change a started or finished job.
- **Continue** a speaker lineage while its best `speaker_v1` improves over the last two segments by more than the measured half-model error, or it finds a clearly different
  speaker that passes the promotion gate. Otherwise stop it and give its hours to the best lineage. Horn feeders follow App. A.9.
- **Control:** HL-1 doubles as the horn-only control. Compare its best installed speaker with SPK-12H's at equal GPU hours. That shows whether in-loop speaker search pays off.
- **Safety:** one GPU job at a time; `HORNLAB_GPU_LOCK=refuse`; stop adding work below 30 GB free disk; pause with the night's `PAUSE` file; App. A.10 for recovery.
- **The low-height lane opens by itself.** If a low-height control beats `7b8c` on installed `L_spk` at 12 inch by more than 10 % and by more than the measured solve error, B
  writes a brief with vertical control starting at 2200 Hz and A gives it 8 h. Otherwise the idea is closed for this campaign.

---

## 9. Evidence rules

| Claim | Needs |
|---|---|
| "Better speaker" | full-model installed solve; same woofer, cabinet, pose and mesh policy; lower `L_spk` by more than the measured error; angle and wobble gates passed |
| "Better horn" | verify-tier solve and official W1 |
| "In-loop speaker search pays off" | SPK-12H beats HL-1's best installed speaker at equal hours |
| "Ready to sell or final" | not claimable here: no measured drivers, cabinet or print |

**NOT TESTED yet:** half-model accuracy and speed; the speaker score on real cases; the runtime-copy import proof; compact outer-shell width from the mesh; old seeds
rebuilding under current code. Each is an acceptance item above.

---

## 10. Not in this campaign
- Composition C registration, GUI work, new solvers, BO or TuRBO changes, CMA-ME maps.
- Klangfilm as a main lineage; 8 inch speakers (no driver file yet).
- Multi-woofer arrays, MEH and coaxial.
- Alternate coverage angles beyond CPU replay; the 16 kHz tier; r4 (retired).

---

## 11. Decisions, resolved

The owner delegated these on 2026-12-11. They are settled for this campaign.

| ID | Decision | Basis |
|---|---|---|
| OD-1 | **Approved:** compact 80×50 brief, 345 × 350 × 260 mm envelope, same targets as Home | owner's 14 inch limit; targets unchanged |
| OD-2 | The low-height lane opens only by the §8.3 rule; alternate angles stay CPU-only | let installed data decide |
| OD-3 | If that lane opens, use the same W1 math with its own bands and a new id. `home_w1_v1` is unchanged | protects old results |
| OD-4 | The 14 inch limit is for the **horn**. The cabinet is as narrow as the woofer allows: a 315 mm 12 inch frame needs roughly 360–380 mm with normal walls; a 261 mm 10 inch frame fits under 355 mm | driver datasheets |
| OD-5 | The budget counts GPU time used. Add work whenever the queue runs low | queue runs faster than estimated |
| OD-6 | Old unpenalised-size results are not used for products. Re-run under the normal size policy if needed | `AGENTS.md` size policy |
| OD-7 | Fix the missing log entries with a follow-up commit; no history rewrite. **No push** | pushing stays the owner's call |
| OD-8 | **Approved:** opt-in research fitness `speaker_v1`, after B signs S1–S3 | makes whole-speaker search possible |
| OD-9 | Installed-solve frequencies as in S1. The Home brief's own grid is unchanged | keeps old results comparable |
| OD-10 | **Approved:** the GPU campaign starts once the §5.1 proof passes. r4 is retired | owner wants the queue running now |
| OD-11 | Confirmed: below its control range, the horn should widen toward the woofer. The speaker score now measures the result | owner goal, requirement 5 |
| OD-12 | Leave the hf-research worktree alone. It must not use the GPU during the campaign | one-GPU-job rule |
| OD-13, 14, 16, 17 | No: Composition C, model-picked extras, new QD keys, 16 kHz tier | not needed for the goal |
| OD-15 | A woofer-waveguide pilot is allowed, up to 4 installed cases from the speaker budget, if S5 shows the tools support it | owner is open to it |
| OD-18 | **Approved:** detached runtime copies for the GPU queue, read-only, removed after the campaign | owner asked for GPU and coding in parallel |

**Text for A to add to `AGENTS.md`:**

> ## Owner amendment 2026-12-11: Rev 6.2 whole-loudspeaker campaign
>
> The owner delegated the Rev 6 decisions; they are recorded in `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md` §11.
> Sanctioned for this campaign: `search.fitness: speaker_v1` (opt-in, not an objective version, never ranked against J or F); the brief
> `compact355_80x50_xo900_c12_v1`; and read-only detached runtime worktrees `hornlab-runtime-rev6*`, used only by the GPU queue. The one-constant-angle rule,
> size policy and frozen contracts are unchanged.

---

## 12. Orchestrator prompts

### 12.1 Orchestrator A

> You are Orchestrator A: GPU queue, runtime, Git and integration for HornFab. Work in `C:/Users/hunte/Hrns/hornlab-search`.
>
> Read `AGENTS.md`, then `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`: §0, §1, §5, §6.A, §7.1, §8, §11, and App. A.2 (WO-A0), A.3, A.9, A.10.
>
> I have approved this campaign and the decisions in §11. Don't ask me about them again.
>
> 1. Check live state. Build the frozen runtime copy and pass the §5.1 proof.
> 2. Launch Queue 1 from it, in §7.1 order. Start with items 1–3, then append B's configs as they arrive.
> 3. While the GPU runs, fix R1–R5 in the main checkout, with tests.
> 4. Check in every 6–12 h. Keep at least 24 h of ready work queued.
> 5. When B signs S1–S3, make a new runtime copy and launch Queue 2, the speaker search. That is the main event: 72 of 120 hours.
>
> Rules: one GPU job at a time; append only; never kill processes or delete locks; no push; one writing agent at a time.
>
> Use the skills `hornlab-night-queue` and `hornlab-gpu-job`.
>
> Report: GPU hours used, what improved, what stopped, what's next.

### 12.2 Orchestrator S

> You are Orchestrator S: the whole-loudspeaker engine for HornFab. Work in `C:/Users/hunte/Hrns/hornlab-search`.
>
> Read `AGENTS.md`, then `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`: §1, §2.1, §3 (your contract), §5, §6.S, §7.2, §9, §11.
>
> Goal: every search candidate is simulated and scored as a real horn + woofer + cabinet, over the full range.
>
> 1. Start S1 and S2 now. S2 needs no GPU: 38 installed simulations are already in `system_runs/`.
> 2. For S1, use the left-right half model. Start from `docs/evidence/queue_audit_2026-12-11/review_scripts/halve_cabinet_prototype.py`. Prove it against stored full solves before using it.
> 3. Then S3 (`speaker_v1`), S4 and S5.
>
> Rules: use the §3 formulas exactly; no crossover-band-only shortcut; sum fields only through `system/combine.py`; write only your §5 files; ask A for short GPU test slots; hand finished work to B for review, then to A to land.
>
> Use the skills `hornlab-system-integration` and `hornlab-acoustic-integrity`.
>
> Report: accuracy and seconds per candidate for S1, the S2 one-page readout, test output for S3.

### 12.3 Orchestrator B

> You are Orchestrator B: horn geometry, seeds and science review for HornFab. Work in `C:/Users/hunte/Hrns/hornlab-search`.
>
> Read `AGENTS.md`, then `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md`: §1–§3, §5, §6.B, §7.1–7.3, §8.3, §11, and App. A.2 (WO-A1 to A3), A.5, A.7.
>
> 1. First, and fast: write and preflight the HL-2, HL-3, CL-1, CL-2 and CL-3 configs and the compact brief. Hand them to A so the GPU stays busy.
> 2. Build the seed shortlist, ranked for use in a complete speaker.
> 3. Review S1, S2 and S3 against §3 as they land. Sign PASS or FAIL with evidence. You are the check on the speaker engine.
> 4. Then run the two B4 mechanism studies on the speaker parents.
>
> Rules: copy ranges from the plan or the seed run, never invent them; new generator code only as new modules; write only your §5 files; no Git, no queue.
>
> Use the skills `hornlab-search-economy`, `hornlab-shape-check` and `hornlab-archive-selection`.
>
> Report: configs ready, shortlist, review verdicts, and negative results as clearly as positive ones.

---

## 13. Main risks
1. **The half model may be inaccurate or not much faster.** S1 tests it first. The day-0 loop keeps whole-speaker work going either way.
2. **The speaker score is new.** It uses published coefficients but has not been run on our data, and it cannot see distortion or loudness. S2 runs it on 38 known cases before it
   steers any search.
3. **The search could trade steady angles for a smoother in-room curve.** F stays in the fitness, and the angle and wobble gates block promotion.
4. **Every installed result assumes ideal drivers and one cabinet shape.** S5 varies the cabinet; only a prototype settles the rest.
5. **The runtime copy could import the wrong code.** The §5.1 proof must pass before launch.

---

## Appendix A. Detailed specifications (reference)

Detail for the work orders above. **Where the main body (§1–§13) differs, the main body wins.** Work orders here that §6 does not name are optional
and come after everything in §6. Lane names in this appendix: L2 and L6 are Orchestrator A; L4 is S; L1, L3 and L5 are B. "Orchestrator B" in A.4 is
Lane B. Source tags in A.1: S1 Compact amendment; S2 Rev 5.5 review; S3 queue-audit senior review; S4 Rev 5.5 results; S5 Rev 5.2 architecture; S6
broadband dossier; S7 home goal and woofer-match adjudication; S8 mechanism evidence; S9 live checks. X1 and X3 are replaced by X1′ and X3′ in §2.3.

### A.1 Conflict decisions X1–X16

| # | Conflict | Decision | Basis |
|---|---|---|---|
| X2 | S1 throughput 60/90 s/eval vs receipts | Use measured: 29.4–30.0 s/valid eval job-inclusive for 500-class v2p (r2 `n420_d5f6_fit_c2` 4726 s/161; r3 hyb_ba 4527 s/151), 13.6 s for 373 mm biradial, 28–33 s for freeform. Plan at p90 = 2× p50. | S9 |
| X4 | S1 compact canaries "across C8/C10/C12" in 0–12 h | GPU canaries run under the approved 80×50 target only. Alternate-angle results come from **CPU replay of the same responses** (one response → many measurement profiles). Alternate GPU lineages wait for OD-2/OD-3. | owner rule: alternates need separately approved briefs |
| X5 | S1 QD descriptors "width/height or depth/transition" | Not sanctioned in code. QD uses `w1_h_mean_deg`/`w1_v_mean_deg` only, which maps steady horns at **different constant angles**, exactly the owner's notion of diversity. Size descriptors: OD-16. | `config.py:56` |
| X6 | S3 named `4086770a3c43` as "best verified" | It is a **three-way tie** with `5f97d52b0b2d` and `7b8c0a55d1f3` (verify W1 1.891/1.903/1.912 inside the measured screen→verify spread −0.071…+0.056°). `7b8c` dominates on native J, crossover match and loading, so it is the default Home build/system candidate. | S3 |
| X7 | S2 vs S4 on rows_bb h100 "session's best construction" | h100 has the lower J only. h065 is better on ripple, flat, DI roughness and lfp50. Keep both, plus h082. No product claim: legacy v11cd brief with an unapproved hard/unpenalized envelope exception (OD-6). | S2 §3 P1 H8 |
| X8 | S4 "Crowe quartic tail real; n dimension CLOSED" | **Close local dose spending only.** Keep `g_n`/`g_s` as separate axes; quartic is not unique; validate on a third independent root (WO-B6). | S2 §3 P1 H5 |
| X9 | S4 "FAV008 interaction PASS" | Centre vs corners is **curvature**, not interaction. FAV008 h_exit program CLOSED for spending; no product claim. | S2 |
| X10 | S4 "split-path not a no-op (+38 DOF)" | Not established as a discretisation effect. Run the CPU array-parity test first (WO-B2). Absent, neutral and dosed are separate identities until proven equivalent. Do not edit digest-bound `grid.py`. | S2 §2A |
| X11 | S1 "ActiveProjection and existing wall/continuation reports first" vs the defect in wall analysis | Fix WO-R2 first. Until then, wall evidence comes from direct top-decile knob histograms (as in S3), not `narrow`. | S9 |
| X12 | Rev 5.5 "detached conditional launcher" vs controller | Do **not** canonise `runs/nights/rev55_wait_launch.ps1`. Use the existing controller plus WO-R4 append-only reload guard. | S2 H7 |
| X13 | S3 suggested CMA-ME descriptors "H width @900, depth" | Withdrawn (X5). | — |
| X14 | Verify-class grids (300–8000, 29 bins, 24000 cap) vs frozen contract (16000 cap, 300–16000/25 baseline) | Label verify-class results "**verify-class 8 kHz subband**", never full-band certification. Dense finalist checks (E-V3) state their actual band. | S2 P0 H2 |
| X15 | Rev 5.2 "scratch research may continue" vs dirty shared tree | Scratch research continues under B in `scratch/scientific_ai_rev6_2026-12-12/`. Nothing scratch-only feeds a production decision without a tracked replay script and checksummed inputs. | S2 governance |
| X16 | Concurrent HF/FDTD worktree vs "no worktrees" | Record it, do not interfere. Its outputs are **research inputs to WO-B9 only**. Owner to confirm whether it was authorized (OD-12). | AGENTS.md one-checkout rule |

### A.2 Orchestrator A work orders

**WO-A0 — State reconciliation and freeze protocol (A, BLOCKER).**
1. Record:
   - `git branch --show-current`, `git rev-parse HEAD`, `git status --porcelain | Measure-Object`, `git worktree list`;
   - `tools/night_status.py --since-hours 48`;
   - lock files;
   - `Get-Process julia` (read-only);
   - `nvidia-smi --query-gpu=memory.used,utilization.gpu,temperature.gpu,clocks_throttle_reasons.hw_thermal_slowdown --format=csv`;
   - `\GPU Process Memory(*)\Shared Usage`;
   - free disk.
2. Reconcile the branch: ACTIVE_STATE cites `task/closeout-scorer-queue-2026-12-10` but the checkout is `task/rev55-sci-2026-12-11`. Do not switch branches with
   72 dirty paths. Decide the Rev 6 integration branch with the owner (OD-7), recorded in ACTIVE_STATE at I1.
3. Do not touch the GUI lane or the hf-research process.
4. Output: `docs/evidence/campaign_rev6_2026-12-12/STATE_W0.md`.
5. Fallback: if a BEAT host is alive with no controller, record it in NOTES_FOR_SENIOR and stop. Never kill indiscriminately.

**WO-A1 — Canonical W1 replay and 24–40 shortlist (L1, HORN).**
1. **Replay.** For every candidate response (all verify-tier responses plus screen responses from the compact census, ≤ 355.6 mm solve bbox and ≥ 5/4 H/V bins):
   - call `home_measurement.measure_home` on the raw `spl_h_db`/`spl_v_db` cuts with HOME_POLICY_V1;
   - additionally, **report-only**, call five alternate `HomePolicy` profiles (App. A.6) on the same arrays;
   - record `measurement_profile_id`, status, support/censor per plane;
   - legacy `bw_*` arithmetic is forbidden.
2. **Identity.** Join on design_hash **and** physical_id. Record:
   - actual evaluated generator knobs (not seed);
   - generator kind and implementation digest;
   - brief_content_hash, source/mount/fidelity/grid;
   - parent and root ancestry from the recipe `parent_id`/config lineage;
   - verify siblings under `runs/*/verify/designs/*` (recover them explicitly; Explorer does not index them).
3. **Product geometry (WO-A1.4).**
   - Outer-shell W×H×D comes from the solved mesh nodes of the outer surface (full width = 2·max|y| for quarter meshes after mirroring). The solve-domain bbox is **not** accepted as the product size.
   - The geometry render (front/side) comes from the existing render skill.
   - Test against `4086770a3c43`: outer width ≥ g_width_mm + 2·wall (3 mm). If the existing readout's "W" equals g_width, record that the readout is inner-mouth width.
4. **Selection algorithm (deterministic):**
   1. Eligible pool = W1-valid both planes.
   2. Group by root lineage.
   3. Within each root, keep the best worst-plane RMS among designs with mean inside the window. Plus one "near-miss" per root (mean outside by ≤ 3°) when the root has no in-window design.
   4. Rank roots by worst-plane RMS.
   5. Take one design per root until 24.
   6. Fill to ≤ 40 with diversity picks: maximin over (outer W, outer H, depth, family) among the remaining roots.
   7. Always include the S1 seed list (`a6b3a35c9367`, `05fe12484ab9`, `3670f43bb8b7`, `1cf0c85ed4ce`, `63975bdb0e55`, `608eef092639`, `ffef21b39989`), the Home trio, and owner favourites with a hash.
   8. Report denominators (pool sizes per filter).
5. **Replay validity:** each shortlisted recipe must rebuild under current code to the archived arrays (generator replay parity; rows_bb via `tools/geometry/rows_bb_replay_parity.py` without `--write-allowlist`). A failed parity → listed as `replay_failed`, never admitted as a seed.
6. **Tests:**
   - `tools/analysis/rev6_w1_replay.py --selftest` reproduces verify W1 worst-plane 1.8907 (4086), 1.9026 (5f97), 1.9116 (7b8c) and the r2 d18619 value to |Δ| ≤ 1e-6;
   - malformed fixture (missing cut, NaN, censored) yields typed statuses, not numbers;
   - the shortlist file has zero rows with missing identity fields.
7. **Receipt:** counts per filter, shortlist with renders.
8. **Blocker:** none.
9. **Fallback:** if outer-shell extraction fails for a family, use the recipe's analytic outer offset and label it `outer_from_recipe`.

**WO-A2 — Compact brief identities (A, HORN; requires OD-1).**
1. Create `examples/briefs/compact355_2026-12-12/compact355_80x50_xo900_c12_v1.yaml` as a **copy of the d5f27 brief** with only these existing keys changed:
   - `name`, `description`;
   - `envelope.max_mouth_w_mm: 345.0`, `envelope.max_mouth_h_mm: 350.0`, `envelope.max_depth_mm: 260.0`;
   - `enforce: false`, `max_utilization: 1.30`, `sanity_max_mm: 1200.0`, `soft_penalty {weight 1.0, tolerance 0.05}` (size5 default, unchanged policy).
2. Targets, coverage_profile, objective, cd block, **grid block** and weights stay byte-identical. The grid must be identical so a geometry solved under either brief has the same solve spec (verify in step 4).
3. Validate with `campaign_size_policy --config` on a resolved config.
4. **Test:** solve-spec equality between a d5f27 config and a compact config for the same geometry, i.e. `config.solve_spec(mode, cfg)` hash equal. NOT TESTED today; if unequal, record why and accept separate physical ids (no hack).
5. Alternate briefs (OD-2) are **not** created until approved. Their YAML drafts may be written to `docs/evidence/campaign_rev6_2026-12-12/proposed_briefs/` and are never referenced by a job.

**WO-A3 — Lineage configs (A, HORN).** Exact recipes in §7.2–7.3.
1. Each config copies its family block and generator digest from the seed run's `config.yaml`, sets `seed_policy: explicit` with the seed's **evaluated** knobs, and uses the search block template in App. A.5.
2. Bounds rule: the seed run's bounds intersected with the product limits in §7.3. Width upper bound ≤ 345 for compact. Exponent/tmax are fixed unless the lineage spec frees them.
3. Run the `search_preflight` sigma sweep, picking sigma0 for ≈ ≥ 20 % in-basin. sigma0 < 0.25; ≤ 8 free keys for any sigma0 ≥ 0.25 (AGENTS.md).
4. Tests: dry-run exit 0; preflight 64/64 geometry; `shape_check` PASS; parity seed rebuild.

**WO-A5 — Dense finalist checks.** 45×91 balloon, verify grid plus 1/12-octave 4–12 kHz with an insert at 8482 Hz. State the band actually solved.

### A.3 Runtime fixes

**WO-R1 — Typed seed logging.**
1. At `search/cma.py:1089` and `search/cma_me.py:1440`, replace the dict comprehension with a helper `_loggable_terms(terms)`:
   - numeric finite → `round(v, 4)`;
   - numeric non-finite → the string `"nan"`/`"inf"`;
   - str/bool/None → unchanged;
   - anything else → `repr`.
2. **Logging only**; the stored terms are untouched.
3. Tests `tests/test_rev6_runtime_logging.py`:
   - (a) a terms dict with `fitness_id`, `w1_status` (str), NaN and floats logs without raising, for both call sites (unit-test the helper, plus a monkeypatched seed path for cma and cma_me);
   - (b) the stored `run.json`/ndjson terms are byte-identical to the input.
4. **Invariant:** no change to any objective, archive, or resume key.

**WO-R2 — GRID wall analysis.**
1. In `search/pin_from_cma.py::wall_analysis`, resolve knob values for grid families from `row["params"]["grid"]["knobs"]` (the actual evaluated values), then fall back to `families.param_get`.
2. Replace the blanket `except Exception` with explicit handling. A knob whose value cannot be resolved is reported as `{"status": "unsupported", "reason": ...}` in `knobs[key]`, never silently omitted.
3. Tests `tests/test_rev6_runtime_walls.py`:
   - (a) a synthetic grid run whose top decile sits at the width upper bound reports `wall_hi_frac_top ≥ 0.5`;
   - (b) a real fixture of 20 rows copied from `runs/20261211T022459Z-screen-c0ec91/search.ndjson` (top decile 11/16 ≥ 418.2 mm in a 360–420 box) reports `g_width_mm` walled; with `--widen`, the proposed bound change is non-empty;
   - (c) an OSSE (non-grid) fixture is unchanged (regression).

**WO-R3 — Stale-runner truth in `night_status`.** A lane's "running job" is reported as running only if **all** hold:
- the queue log has START without END;
- the night's `queue_state.json` names it `running`;
- the lane lock is held and its PID is alive.

Otherwise it is reported `STALE (reason)` and never counted as running. No process is killed and no lock deleted.

Test: a fixture night with START-only log, no lock and dead PID reports STALE; the live-lock case still reports running.

**WO-R4 — Append-only reload guard and identity pin.**
1. In `_reload_plan` (`run_campaign_night.py:1829`), refuse (keep the previous plan, write a `RELOAD REFUSED` line) any reload in which a job id in `done ∪ {running}`:
   - changed its definition (dict equality of the job spec);
   - was removed;
   - or was reordered before a pending job.

   Pending jobs may be appended, or edited if not started.
2. Operators write night files atomically (write `.tmp`, validate with the runner's `--dry-run`, then `Move-Item -Force` rename). This is documented in the night README; no new YAML key.
3. **Identity pin:** the night's first gate job writes `identity_pin.json` (search SHA from `git rev-parse HEAD` plus a dirty-tree digest of `hornlab_search/**`, BEAT and mesher SHAs from the toolchain probe). Every later gate compares and fails closed on mismatch. This reuses the existing typed gate receipts mechanism (`docs/evidence/campaign_home_2026-12-11/gate.py`).
4. Nonzero exit propagation is already typed (0/75/124). Additionally, classify `verify` exit 2 "no eligible design" as `refused_no_eligible`, not `failed`, in the readout (no controller behaviour change).
5. Tests: mocked plans covering append OK; edit-done refused; remove-running refused; malformed file keeps the old plan; dead-PID restart reads `queue_state.json` and does not re-run done jobs.

**WO-R5 — Resume/extension receipts (test only, no code unless a defect appears).**
1. Use the existing `search/selftest.py` / mocked backend if available; otherwise a tiny CPU fake evaluator.
2. Prove for CMA:
   - (a) kill after a partial generation, resume with the same config → zero re-solves of done rows, identical pending vectors, `generation` not double-advanced;
   - (b) extend budget 60 → 160 via the supported path → the continuation equals an uninterrupted 160 run's candidate sequence;
   - (c) changed bounds → refusal of exact resume, and the child warm-start path records `warm_start` with physical knobs;
   - (d) CMA-ME W1 archive resume refuses a descriptor-pair mismatch.
3. If (b) fails, that is a demonstrated blocker. Fix it only in `cma.py` with a test, otherwise run fixed-cap lineages as new child segments (fallback).

**L2 regression receipt (G1).** Run with the env block above. Paste the full output; the expected result is exit 0 with 0 failures.
The existing files are the regression set; the `test_rev6_runtime_*` files are new.

```powershell
.venv\Scripts\python.exe -m pytest tests/test_rev6_runtime_logging.py tests/test_rev6_runtime_walls.py tests/test_rev6_runtime_status.py tests/test_rev6_runtime_reload.py tests/test_rev6_runtime_resume.py tests/test_search_cma.py tests/test_search_cma_me.py tests/test_search_cma_me_w1.py tests/test_search_strict_resume.py tests/test_cma_resume_real_checkpoint.py tests/test_pin_from_cma.py tests/test_tools_analysis_walls.py tests/test_night_status_truth.py tests/test_night_runner_restart_and_stop_truth.py tests/test_night_runner_live.py tests/test_night_admission_gate.py tests/test_campaign_gate.py tests/test_campaign_readout.py tests/test_home_fitness.py tests/test_home_fitness_support.py -p no:cacheprovider -q
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider
```

The second command is the full offline suite, run once per integration window. Rule 7 applies: no skip, no loosened tolerance, no widened assertion.

### A.4 Orchestrator B work orders

**WO-B1 — Official W1 science dataset (L5, SCIENCE).**
1. Rebuild the v2p discovery dataset (1263 obs / 1243 hashes / 11 arms) **and** the Crowe/FAV008 cohorts with `measure_home` (profile `816cb3e56efdf5dd`), consuming L1's `w1_official` output. Never recompute width arithmetic independently.
2. Selection by brief_content_hash, not name.
3. Explicit `ok`, fidelity=screen filter, no `zip` truncation (assert equal lengths), NaN/censor typed, hidden fixed controls (bend, collar, source) recorded as columns.
4. Group keys: root lineage and physical response identity.
5. Keep the old discovery dataset as `discovery_legacy`, labelled.
6. Tests: the five Rev 5.5 sampled rows reproduce their knobs; legacy vs official differences reported per row; zero silent drops (count ledger).

**WO-B2 — Split-plane neutral parity (L3 CPU, SCIENCE/BLOCKER for s_v claims).**
1. Build the Crowe-X parent `a9d9616a788a` three ways:
   - absent key;
   - `g_s_v = g_s` (neutral);
   - neutral via a second independent call.
2. Compare inner and outer arrays (max |Δ|, max ULP), topology, station z, point-grid hash, mesh parameters, then mesher determinism (two meshings of the same arrays).
3. Outcomes:
   - (i) bit-identical arrays but different meshes → mesher non-determinism; record it and request a matched re-solve;
   - (ii) different arrays → the split path is a different law/discretisation; it stays a separate identity and any equality fast path goes in a **new** version, never `grid.py`;
   - (iii) identical arrays and meshes → the 0.324 vs 0.396 gap is a cohort difference (brief/source/grid); compare `c4_gap_n_only` (0.324133) only after identity checks.
4. No GPU unless outcome (i) requires one matched control (≤ 2 solves, charged to Science).

**WO-B3 — Composition C: corrected mathematics (L3 research, SCIENCE; registration HELD).**

The fixed definition implementers must use. No alternatives without B's written change.

1. **Parent and reference length.** Parent = an immutable tracked fixture in `tests/fixtures/rev6/v2p_leader_04d3561b8b20.json`: 13 knobs, bend, collar, source, parent body, sampling (49×96 quarter), units mm, implementation digest, run/design ids. `L_ref` [mm] = the axial (z) extent of the **unmodified parent inner surface**, from the throat plane to max z over all meridians and all native samples t ∈ [0, t_max]. Computed once and stored in the recipe; never per-meridian.
2. **Native coordinate.** t is the native kernel parametric coordinate (`_sculpted_rosse_v1.py`), not the sample index. Onset per plane t_on,H, t_on,V ∈ (0, t_max); azimuthal blend `t_on(φ) = t_on,H cos²φ + t_on,V sin²φ` (the convention already used for `a(φ)` in `grid.py`; derivative zero at φ = 0, π/2). Local coordinate `τ = (t − t_on(φ)) / (t_max − t_on(φ))` for t ≥ t_on, else τ = 0.
3. **Term (applied exactly once).** `F(τ) = 1 − (1 − (q_t τ)^n)^(1/n)`, defined only for `q_t τ ≤ 1`, with `q_t = 0.996` (named `q_term`, distinct from native `g_q`). Radial overlay `Δr(φ, t) = s(φ) · L_ref · F(τ)`, with `s(φ) = s_H cos²φ + s_V sin²φ` (dimensionless amplitude, **not** Crowe's mouth driver). There is no extra 1/q and no L/0.996 factor.
4. **Domain.**
   - Since τ ≤ 1 and q_t < 1, `q_t τ ≤ 0.996` and F is finite.
   - **Require n > 2** for C² at onset: near τ = 0, F ≈ (q_t τ)^n / n, so F″ → 0 iff n > 2.
   - Parameters outside the domain are **refused** (GeneratorError), never clipped.
5. **Derivative bound (test).** `F′(τ) = q_t (q_t τ)^(n−1) (1 − (q_t τ)^n)^(1/n − 1)`. At τ = 1 it is finite for q_t < 1. The test asserts finite F, F′, F″ on a 10⁴-point τ grid for every (n, q_t) corner of the exploratory box, and reports the max slope.
6. **Required tests before any GPU:**
   - neutral (s_H = s_V = 0) byte parity of inner **and** outer arrays vs the native family called independently;
   - analytic oracle Δr at three τ points;
   - zero before onset;
   - φ symmetry;
   - Jacobian > 0, no self-intersection, valid outward normal, wall clearance ≥ the family's existing guard;
   - all meridians (not samples);
   - two sampling densities;
   - stress at s = 0.20 (exploratory, not a registered bound).
7. **Registration** as a new family `sculpted_rosse_dir_v2p_cterm_v1` only at an integration window, after verifier PASS and owner OD-13. Until then: scratch module + tests in scratch, no GPU.
8. **Acoustic test** (when registered): neutral vs dose at matched outer aperture (a matched-size non-overlay control built by widening g_width to the dosed aperture), two parents (App. A.7, M-C).

**WO-B4 — Per-plane roll timing and matched-aperture secondary flare (L3 config-only, SCIENCE→HORN).**
1. Uses **existing native knobs** of `sculpted_rosse_dir_v2p`: `g_apex_shift` (H), `g_apex_shift_v` (V), with `g_width_mm`/`g_height_mm` fixed (matched aperture). The v2p docstring records that earlier H rollback removes the 0.8–1.1 kHz H waistband on FAV-010. This is the Keele-style secondary flare at fixed mouth size with independent plane timing.
2. No new code. Design in App. A.7, M-A.

**WO-B5 — Mechanism preregistrations (B, SCIENCE).** One PREREG file per mechanism M-A…M-G (App. A.7) before admission. Each states:
- hypothesis;
- parents (≥ 2 independent roots; one compact, one Home500 where transfer is the question);
- neutral, fixed and varied knobs with values;
- the predicted sign on H RMS and V RMS separately;
- the stop rule (App. A.7);
- cost.

**WO-B6 — Crowe (n,s) third-root validation (B, SCIENCE).**
1. Select (CPU) a third Crowe-X root with no shared ancestry with `a9d9616a788a`, or the two prior roots (recipe ancestry check).
2. Design a 2×2 in (g_n, g_s) at that root's own values ± the predeclared step (Δn = 0.3, Δs = 0.06, inside archived bounds), plus centre: 5 solves.
3. Prediction: separate main effects with the same signs as Rev 5.5 (higher n lowers the load deficit; s effect not collapsible into the gap).
4. Compare inverse-gap, quartic, monotone spline and main-effects models **by predeclared prediction error on these 5 new points**.
5. No production reparameterisation.

**WO-B7 — rows_bb backbone on the Home brief and one compact parent (B + L3, SCIENCE→HORN).**
1. CPU: W1 replay of the h065/h100 verify responses (legacy brief: report only; identity mismatch stated).
2. GPU (after OD-6 decision or under size5 default): on a compact `lecleach_ar` parent recipe whose mouth width ≤ 345 mm (built by the family's own L/mouth knobs, **not scaled**), solve control, `g_bb_h ∈ {0.65, 0.82, 1.00}` with `g_bb_v = 0`, plus the Rev 5.5 throat/rollin fractions `g_bb_throat_frac`/`g_bb_rollin_frac` copied from `examples/typologies/rev55_append_2026-12-11/lcar_bb_h100_v000_t25_r30.yaml`. That is 4 solves under the compact C12 brief.

**WO-B8 — Report-only model diagnostics (L5, SCIENCE).**
1. On WO-B1 data, compare exact GP (unit cube inputs from stored transforms, standardized outputs; isotropic Matérn vs ARD; 1 vs 5 restarts) against local quadratic, nearest neighbour, ExtraTrees and the existing TabPFN comparator (only if already installed and licensed; no new install).
2. Report:
   - lengthscale saturation fraction, condition warnings, posterior variance vs distance, tied acquisition rate;
   - arm-held-out **and** root-held-out errors, forward-time and out-of-basin tests;
   - top-k regret and calibrated interval coverage.
3. PySR: explanatory only, on one target (Crowe load deficit or V RMS), in the existing isolated venv, within the active-work cap.
4. **No acquisition-policy change, no autonomous selection.** Model-disagreement picks enter the campaign only as ≤ 10 % of a mechanism tranche after prospective calibration (OD-14).

**WO-B9 — Broadband bounded interface (L5, SCIENCE; CONDITIONAL).**
1. CPU P0 inventory per the broadband dossier §6 P0: archived responses ≥ 8 kHz, replayability, support, cost, failures.
2. Within the Verification budget: dense 4–12 kHz checks of finalists (E-V3) with an 8482 Hz insert and a source-sensitivity bracket where WP4's radial basis applies.
3. The FDTD worktree results are inputs only.
4. Solver contest, MMM, JAX-BEM, FMM: **DEFER** (not on the release path; owner window needed).

---

### A.5 Config templates

**Search block (CMA lineage, product).** Existing keys only, copied from the r3 `hyb_ba` config:

```yaml
search:
  algorithm: cma
  popsize: null
  budget: 60            # first segment; later segments extend via the supported resume path (WO-R5)
  budget_counts: valid
  max_attempts: 180     # 3x budget for compact (refusal-prone), 2.8x for Home (r3 used 460/165)
  sigma0: <from search_preflight sweep, ≥20 % in-basin, < 0.25>
  seed: <unique per lineage, recorded>
  tolfun: 0.0
  infeasible_penalty: resample_strict
  error_policy: retry_same_then_stop
  fitness: home_w1_v1
```

**QD block** (CMA-ME, same lineage seed): `algorithm: cma_me`, `qd: {descriptor_h: w1_h_mean_deg, descriptor_v: w1_v_mean_deg, bins_h: 10, bins_v: 10}`, `infeasible_penalty: flat`.

**Solve/mesh:** inherit from the seed run; do not change EPW, balloon, distance or caps inside a lineage (identity).

**Fidelity identities:** screen = seed run's screen tier; verify = verify mode; dense = WO-A5.

### A.6 Alternate-target replay

Profiles applied to **every** compact response, original measurement untouched. Each profile's ID is derived automatically by
`measurement_profile_id`. Profiles (H band lo/hi, window; V band lo/hi, window):

| Profile | H | V | Purpose |
|---|---|---|---|
| P0 = HOME_POLICY_V1 | 900–8000, 75–85 | 1600–8000, 45–55 | official |
| P1 matched-band 80×60 | 900–8000, 75–85 | 1600–8000, 55–65 | **target change at the same onsets** (handoff: same-band contrast first) |
| P2 80×60 onset | 1200–8000, 75–85 | 1800–8000, 55–65 | onset effect at fixed angle |
| P3 90×60 | 1200–8000, 85–95 | 1800–8000, 55–65 | C10/C8 |
| P4 90×70 | 1400–8000, 85–95 | 2000–8000, 65–75 | C8 |
| P5 100×70 | 1400–8000, 95–105 | 2000–8000, 65–75 | C8 |

Analysis:
- For each profile: count of W1-valid in-window designs, worst-plane RMS distribution, by outer width class (≤ 285, 285–325, 325–355.6).
- Report support/censor counts.
- Contrasts: P1 vs P0 is the pure angle effect; P2 vs P1 is the onset effect.
- **No causal claim across bands.**

Output: the evidence for OD-2 (which alternate briefs deserve GPU).

### A.7 Mechanism tranche

Every mechanism arm has:
- a neutral control on the **same** parent, brief, grid, source and mesh policy;
- matched outer aperture unless aperture is the variable;
- per-plane mean/RMS, Re z, ripple, diagonal and detached-lobe flags, and HF neck checks (4–12 kHz where supported).

Stop rule: an arm stops when its effect on the targeted plane is below the measured screen→verify spread (δ, App. A.9) in the predicted
direction, **or** when it worsens the other plane by > δ.

| ID | Mechanism | Parents (≥ 2 roots) | Design | New solves |
|---|---|---|---|---|
| M-A | Per-plane roll timing / Keele secondary flare at matched aperture (WO-B4) | compact CL-1 seed (or its best checkpoint design), Home `7b8c` | 2×2 + centre in (`g_apex_shift`, `g_apex_shift_v`) = seed ± 0.04 (inside 0.70–0.89), width/height fixed | 10 |
| M-B | H-only throat waist (`sculpted_rosse_dir_v2p_throat`) on compact parents | CL-1 best, CL-3 best | neutral (waist off) vs mild dose = `H_only_r10p5` radius (10.5 mm) with the curvature and extension values copied from `docs/evidence/directional_sculpt_throat_bank_2026-11-29_wave1/` | 4 |
| M-C | Composition C (only if WO-B3 PASS + OD-13) | leader `04d3561b8b20`, compact CL-1 best | neutral, matched-size non-overlay control, 2 doses | 8 (HELD) |
| M-D | Signed outward V finish (fold-study association) on compact parent | CL-1 best, CL-3 best | **only via an existing registered construction**. If none exists without editing a digest-bound family, HOLD (no new family for one association) | 0–4 |
| M-E | rows_bb backbone compact transfer (WO-B7) | compact lecleach_ar parent | control + 3 doses | 4 |
| M-F | Crowe (n,s) third root (WO-B6) | third root | 2×2 + centre | 5 |
| M-G | Downstream directional waist (HF16K p60/p65 class) via `directional_throat_v5gd`, a generic quarter-rows adapter, on compact parents | CL-1 best, CL-3 best | neutral vs the p65-class mild/downstream dose; values copied from `docs/evidence/hf16k_wp3_v4_2026-12-01/` configs. **CONDITIONAL** on the v5gd adapter accepting the compact v2p parent at geometry preflight (64/64) with neutral parity. Area-compensation variants (free/partial/full, Q2) are HELD until implemented and parity-tested. No flat-cap/depth-only/V-channel arms. | 4 |
| Controls | split-path matched control (WO-B2 outcome i only), h082 verify, mesh/frequency pairing | — | as needed | ≤ 6 |

**Controls, not lineages:** Crowe-X (`osse_rollback`), Keele biradial and ATH appear in the WO-A1 shortlist and T0 canaries as
reference controls only. Their compact seeds failed the corridor in r3/freeform. A lineage needs a re-bounded seed that passes a one-solve
corridor check, plus an H mouth-flare lever (queue-audit senior review C10). No exact proprietary Crowe/AudioHorn/ATH replication is
claimed.

Total new mechanism solves: 33–45 (M-C held → 25–37), inside the Science category (≈ 0.7–1.1 h at single-design cost). The rest of the
Science ceiling funds:
- **mechanism-transfer CMA arms:** ≤ 3 arms × 60 valid on the winning mechanism's knobs on a compact parent, admitted only after the arm beats neutral by > δ;
- the WO-B9 dense checks (charged to Verification).

Closed and not re-run without a new mechanism hypothesis:
- v2p rollback-depth dose (Composition A);
- FAV008 h_exit;
- local Crowe n dose;
- V-channel throat (8482 Hz node);
- flat-cap / depth-only / neck-node variants;
- H mid-body wall-angle mode for the 1.3 kHz dip core.

### A.8 Throughput model

| Job type | p50 | p90 (planning) | Source |
|---|---|---|---|
| 500-class v2p valid eval, job-inclusive | 30 s | 60 s | r2/r3 receipts (4726 s/161; 4527 s/151) |
| compact valid eval (≤ 355 mm) | 20 s (inference: biradial 373 mm 13.6 s; freeform 28 s) | 45 s | r3/freeform receipts |
| single-design job | 45 s | 80 s | Rev 5.5 receipts 37–76 s |
| verify job (4 designs) | 150 s | 200 s | r2/r3 125–172 s |
| installed case | 8 min | 15 min | system8 |

At the planning p90, 48 compact hours buy ≈ 3800 valid evaluations, and ≈ 8600 at p50. The amendment's 2400–3600 estimate was conservative.
No solve count is promised. Allocation is by charged time.

**Disk:** 1.1 MB/valid eval (v2p), up to 2.75 MB (typology/biradial). The full campaign is ≈ 8–25 GB. Gate thresholds:
- warn < 45 GB free;
- **stop admitting new jobs < 30 GB free** (the disk gate already exists in night YAMLs as `g_*_disk`; set its threshold to 30 GB);
- free at inspection: 80 GB.

**Thermal:** after each job, record `clocks_throttle_reasons.hw_thermal_slowdown`. Two consecutive jobs reporting `Active` → PAUSE and
owner notification. AC power, no sleep, ventilation per OEM guidance.

### A.9 Checkpoint rules

δ (minimum meaningful W1 change):
- `δ = max(0.10°, 2·SD_sv)`, where SD_sv is the screen→verify standard deviation of worst-plane W1 measured on the lineage's product class (Home: n = 4 hyb_ba, deltas −0.071…+0.056 → SD ≈ 0.055°, so δ_Home = 0.11°).
- Compact δ comes from E-V2 at T0. It is frozen in the ledger before T1 and never lowered afterwards.

At each **segment end** (100 valid; 60 for first segments) the gate script computes, per lineage:
1. Δbest = improvement of best screen worst-plane W1 over the last two segments.
2. New W1 cells: in-window designs occupying previously empty 1°×1° (H mean, V mean) cells.
3. Pareto gain on (worst-plane W1, outer width) for compact lineages.
4. Refusal fraction = (attempts − valid)/attempts.
5. Sigma (from CMA state).

Decisions:
- **CONTINUE** if (Δbest ≥ δ **or** new cells ≥ 2 **or** Pareto gain) **and** refusal fraction < 0.5 **and** identity pin OK.
- **RESTART (IPOP, same lineage, supported `search.restarts`)** if there is no CONTINUE criterion for 2 segments, sigma < 0.01, and lineage best is within 3δ of its product-lane best.
- **STOP** otherwise. The hours return to the category pool. Bound flags alone are never a stop reason; a walled knob is reported (WO-R2) and A decides whether a child warm start with widened bounds is justified.
- **PROMOTE (E-V1)** at every 200-valid boundary: top-2 by screen worst-plane W1 among in-window designs, plus ≤ 2 near-ties within δ of best that differ by ≥ 10 % normalized knob distance or come from another root.
- **Extension past 300:** requires a verified improvement ≥ δ within the lineage, or a verified design new to the product lane's portfolio.
- **Extension past 600:** additionally, A's written checkpoint note.
- **Past 1000:** owner.
- **Stop the campaign category** when 2–3 consecutive tranches give no verified Pareto gain and no new coverage.

Verify promotion compares only same brief, measurement and fidelity. **Never lower δ to manufacture success.**

### A.10 Pause and recovery

| Event | Action |
|---|---|
| Disk < 30 GB | Gate refuses the next job; owner notified; A prunes nothing automatically (raw responses are preserved) |
| Thermal throttle ×2 | PAUSE; record; resume after owner check |
| Identity mismatch | Gate refuses; A investigates; no resume until the pin matches or a new tranche identity is declared |
| Job crash/OOM | Controller records the typed exit. A crash counts only after a clean reproduction (`hornlab-gpu-job` skill); `gpu-clean` before the next measurement |
| Stale status | WO-R3 view; reconcile against lock/PID/summary; never kill or delete |
| Owner pause | PAUSE file; the running job completes; resume by deleting PAUSE (the owner's own action) |

---
