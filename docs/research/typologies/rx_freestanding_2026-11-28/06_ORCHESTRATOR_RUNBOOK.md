# RX directional-sculpt throat lane: orchestrator runbook

**Version 1, 2026-11-29.** Written so a lower-reasoning orchestrator agent can keep running throat-combination waves (GPU screens, HF sweeps, gates, next-wave proposals) **without inventing parameters, thresholds or hashes**. Every decision in the loop is mechanical. Where judgement is needed, the runbook says **STOP AND ASK THE OWNER**.

**Multi-day orchestration:** `docs/handoffs/directional_sculpt_2026-11-29/`. It contains the kickoff, the commit plan C0–C4 and work packages WP1–WP6 for up to 3 CPU sub-agents.

**Strategy:** the owner program brief [07_OWNER_PROGRAM_BRIEF_2026-11-29.md](07_OWNER_PROGRAM_BRIEF_2026-11-29.md) and its implementation plan [DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md](../../../plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md) decide **what** to run: phases, parents P1–P6, campaigns A–E, tickets. This runbook is **how** to run one wave. Take the next ticket from the plan §8, in order.

Read first, in order: this file → [knowledge card](../../../knowledge/typologies/directional_sculpt_rx.md) → [photo-screen evidence](../../../evidence/directional_sculpt_photo_screen_2026-11-28/README.md). Do **not** re-read the whole research archive. Do not repeat literature work.

---

## 0. Authority: what you may and may not do

| Allowed without asking (owner authorized GPU screening for this lane, 2026-11-28/29) | NOT allowed (STOP AND ASK) |
|---|---|
| Build throat banks on CPU from wave YAMLs (`directional_sculpt_throat_bank.py`) | CMA/BO campaigns **outside** §12–§13 (other campaigns, larger budgets, other briefs) |
| Queue and launch **screen**, **ladder** and **ladder-sweep** nights for those banks with the generator (`directional_wave_queue.py`) | Editing `family_registry.py`, the `directional_throat_v1` family/kernel (any edit moves its digest and orphans CMA runs), or `rows_bb_v1_replay_allowlist.json` by hand |
| Run the gates, the axis probe, directional reports and field planes (CPU) | Editing briefs, scorer code, `FREQ_GRIDS`, the 10 kHz screen proposal decision |
| Propose and run the next wave with `directional_wave_next.py` | Changing a gate threshold after seeing a wave |
| **CMA campaign tranches and the metric-BO study exactly as §12–§13 specify** (owner 2026-11-29: "set up our solves on CMA so that the Bayesian optimization stuff will run after we have a sufficient amount of CMA solves") | |
| Write evidence READMEs and update the card's results table | Any git operation (only the parent integrator commits; never push) |
| One GPU job at a time, `HORNLAB_GPU_LOCK=refuse` | Killing someone else's process, deleting `runs/` or `scratch/` banks, touching `.venv`, removing the mesher's mirror-plane guard |
| | Inward V features **as RX candidates** (owner correction: the RX V feature is an **outward** relief). Exception D-1 (owner, 2026-11-29): V-side constrictions are allowed as **study-only arms**, with id prefix `STUDY_` and a note "study-only (D-1)". They are never an incumbent and never go in an owner review packet. |
| | Calling anything "final", "prototype-ready" or "better than E6" outside the gate vocabulary below |

Vocabulary you may use for results: `PROMOTE_TO_LADDER`, `hold`, `CANDIDATE`, `fail G…`, `converged` (only after §5), `numerical replicate`. Never say "winner".

---

## 1. State on 2026-11-29 00:20 EST (what is already known; do not redo)

### Controls and references (never re-solve)

| Item | Path | Key numbers |
|---|---|---|
| E6_replay control, screen | `runs/directional_sculpt_relief_screen_2026-11-28/E6_replay/` | J 8.1201; mesh `483d3268…be4a` |
| E6 HF sweep (L3 mesh) | `runs/directional_sculpt_hf_sweep_2026-11-28/E6_replay__epw10_ts0.75/` | no neck node; beaming at 9.5–10 kHz (V −6 dB 30–34°) |
| E6 mesh ladder | `runs/directional_sculpt_convergence_2026-11-28/E6_replay__epw{6,8,10_ts0.75}` | EPW 6 rebuild byte-identical |

### Solved photo cases (screen J; lower is better)

| Case | J | Notes |
|---|---:|---|
| V_scoop_1 / 1p6 / 1p6_H_soft (relief) | 8.034 / 7.978 / 8.006 | 4–8 kHz only, V +0.7…1.35° |
| V_channel | 7.842 | 8 kHz on-axis dip and pattern inversion; never HF-swept |
| **V_channel_H_round** | **7.445** | mesh-converged; sweep: +4.0° H gain at 5.3–7.5 kHz, **neck node at 8.48 kHz** (−12.4 dB), beaming at 8.5–9.5 kHz; gate **fail G1,G3,G4,G5** |
| V_channel_H_long | 7.542 | not swept |

### Mechanism (corrected by wave 1, 2026-11-29 01:15)

- **The 8.5 kHz neck mode trap comes with the outward V channel, not the H waist.** All 7 wave-1 variants with the channel have the node at 8482 Hz, whatever the waist.
- `H_only_r10p5` has the same waist and no channel, and it has **no node**: +3.5° H gain, DI and axis pass, G3 missed by 0.1°.
- Details are in the card.

**Design goal:** keep the 5.3–7.5 kHz H gain and stay node-free to 10 kHz. That means the H-only family first (CMA campaign A), and V relief only in forms that the sweep proves node-free.

### Wave 1 (2026-11-29), in progress

- Spec: `examples/typologies/directional_sculpt_throat_bank_2026-11-29/wave1.yaml`
- Bank: `runs/directional_sculpt_throat_bank_2026-11-29_wave1` (8 meshed; the 2 `lift_mm: 0` arms were refused by the outward-only guard, as designed)
- Screen night: `ds_throat_wave1_screen_2026-11-29`
- Gate 1: all 8 `PROMOTE_TO_LADDER` (ΔJ −0.40 to −0.74; `runs/directional_sculpt_throat_bank_2026-11-29_wave1_screen/gate.json`).
- Ladder `…_wave1_ladder` (8 × EPW10/ts0.75, all EPW 6 rebuilds byte-identical).
- Sweep night `ds_throat_wave1_sweep_2026-11-29` launched 00:24.
- **Gate 2 (done 00:41–01:12):** 0 CANDIDATE. `H_only_r10p5` fails only G3 (H min 54.1° vs a floor of 54.2°). Every V-channel arm fails G1,G3,G4,G5 (node 8482 Hz). See the mechanism note above.

### State at handoff (2026-11-29 01:50 EST): owner paused at 01:43, then RESUMED at 01:45. One queue (pid 17520) is running `dt_A_tranche1b_2026-11-29` and then `ds_vchannel_sweep_2026-11-29`

| Item | State | First action tomorrow |
|---|---|---|
| CMA `dt_A_honly_s1` | **paused at 27/40 valid evals** (lossless; all rows in `runs/20261129T062217Z-screen-d5ea9e/search.ndjson`). Best J 7.5339 at r 10.53 mm, waist z 37.15 mm, curvature 0.0084 | resume with `resume: runs/20261129T062217Z-screen-d5ea9e`, `budget: 13`, a NEW job id |
| CMA `dt_A_honly_s2` (mild), `s3` (deep_late) | not started; configs exist and are shape-checked | same tranche as the resume |
| Night `dt_A_tranche1_2026-11-29` | ended (exit 1 = owner stop); its directory holds `STOP`, so **never reuse this night name** | use `dt_A_tranche1b_<date>` |
| V-channel decisive sweep | night file `runs/nights/ds_vchannel_sweep_2026-11-29.yaml` written (rung `__epw10_ts1`), **never ran** | queue it after the tranche (its launcher aborted at 01:22) |
| `wave2.yaml` | 9 one-step variants around `H_only_r10p5`, not built | D2, only if tranche 1 gives no gate-2 CANDIDATE |

Restart night, **already written and running** as `runs/nights/dt_A_tranche1b_2026-11-29.yaml` (shown for reference; reuse the pattern for future resumes):

```yaml
night: dt_A_tranche1b_<date>
lane: gpu
watchdog: {no_gain_valid: 0, stall_valid: 0, refusal_max: 0.6, min_attempts: 30}
jobs:
  - {id: dt_A_honly_s1_resume, kind: search, budget: 13, mode: screen, timeout_s: 10800, config: examples/typologies/directional_throat_2026-11-29/dt_A_honly_s1.yaml, resume: runs/20261129T062217Z-screen-d5ea9e}
  - {id: dt_A_honly_s2, kind: search, budget: 40, mode: screen, timeout_s: 10800, config: examples/typologies/directional_throat_2026-11-29/dt_A_honly_s2.yaml}
  - {id: dt_A_honly_s3, kind: search, budget: 40, mode: screen, timeout_s: 10800, config: examples/typologies/directional_throat_2026-11-29/dt_A_honly_s3.yaml}
```

The V-channel sweep runs in the same queue after it (`queue.ps1 -Nights dt_A_tranche1b_2026-11-29,ds_vchannel_sweep_2026-11-29`).

---|---|---|
| `dt_A_tranche1_2026-11-29` (started 01:22, pid 10456) | CMA campaign A s1/s2/s3 × 40 valid evals (≈ 2–3 h) | §12 "after every tranche" with the 3 runs → wave `cmaA1` |
| `ds_vchannel_sweep_2026-11-29` (launcher pid 35416 waits for 10456) | Decisive check: legacy `V_channel` alone, 4–12 kHz sweep on rung `__epw10_ts1` (throat 2.14 mm; the E6 reference is ts0.75; label it) | `directional_wave_gate sweep --dir runs\directional_sculpt_photo_throat_2026-11-28_ladder_hf_sweep`; expect G1 fail |
| (not queued) `wave2.yaml` | 9 one-step variants around `H_only_r10p5` (diagonal ±, extension +, radius/z/curvature ±) from `directional_wave_next` | D2 CPU/GPU slot per §14; it overlaps CMA A on radius/z/curvature, so run it only if CMA tranche 1 shows no gate-2 CANDIDATE |

### State 2026-11-29 16:10 EST (orchestrator, after tranche 1 + cmaA1)

| Item | State |
|---|---|
| Tranche 1 (A_honly, old box) | done: s1 49 valid (resume via tranche1c), s2 40, s3 35 (bound-pinned). Best J 7.4953. |
| cmaA1 gate 2 | **0 CANDIDATE — all 12 fail G3 only** (H beam 52.4–53.1° vs E6 57°; node-free to 12 kHz; DI/axis pass). Incumbent unchanged. |
| Decisive V-channel check | DONE: `V_channel__epw10_ts1` fail G1–G5, node 8482.26 Hz (`ds_vchannel_sweep3_2026-11-29`). |
| Bounds | owner-widened twice: z 48→68, curv 0.02→0.035, radius 9.6–11.6→9.0–12.5, diagonal ±2 active. Owner 2026-11-29: "min and max parameters less constrained on the next runs" → tranche 3 widens again (preflight-gated). |
| Running / queued | `dt_A_tranche2b_2026-11-29` (s6/s7 widest box + s8 diag, stall watchdog 1 %/20) → `ds_vocab_pilot_2026-11-29` (10 v2-term arms). Tranche 2 partial: s4 watchdog-stopped (30 evals, 7.5163), s5 41 rows best 7.5148. |
| s1 cohort | 124 rows in `runs/20261129T062217Z-screen-d5ea9e` (resume +60 done) — past the BO 100-row floor for the s1 config cohort; B2 (pool sampler) still owner-blocked. |
| WPs | WP2/WP3/WP6/WP5/WP4/WP1 committed (C2). Open: wave_next v1-KINDS copy bug on v2 banks (fix before any v2 next-wave); P6 RX28 brief; BO B1/B2; 10 kHz screen; 16 kHz cap. |

---

## 2. Tools (all CPU unless marked GPU; run from the repo root with `.venv\Scripts\python.exe -B -m …`)

| Step | Module | What it does |
|---|---|---|
| Build | `tools.geometry.directional_sculpt_throat_bank SPEC --out runs/<bank>` (`--list` to preview, `--only`) | E6 + named terms → rows, dense, screen mesh, `case.json` with `terms`, `variant_sha256`, `neck{aspect_max,…}`. Append-only: an existing id is skipped. |
| Queue | `tools.geometry.directional_wave_queue {screen\|ladder\|ladder-sweep} --bank … --night NAME` | Writes `runs/nights/NAME.yaml`. Reads full SHAs, skips refused, done and already-solved meshes. |
| Launch (GPU) | `powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 -Script tools\night_queue\queue.ps1 -ScriptArgs "-Nights NAME -Log runs\nights\queue_NAME.log"` | Detached; survives the app; keeps Windows awake |
| Solve (GPU, used by the queue) | `tools.geometry.solve_directional_bank {screen\|ladder\|ladder-sweep} --bank --case --expect-sha [--check]` | Shared hash-pinned runner; exit 3 = GPU busy |
| Gate 1 | `tools.analysis.directional_wave_gate screen --dir runs/<bank>_screen` | ΔJ vs E6 → `PROMOTE_TO_LADDER` / `hold`; writes `gate.json` |
| Ladder | `tools.geometry.directional_convergence_meshes --out runs/<bank>_ladder --case ID=runs/<bank>/ID … --epw 10 --throat-scale 0.75` | EPW 6 rebuild must be byte-identical, then the refined rung |
| Gate 2 | `tools.analysis.directional_wave_gate sweep --dir runs/<bank>_ladder_hf_sweep` | G1–G5 on the 4–12 kHz sweep; runs the axis probe (~4 min/case) |
| Next wave | `tools.geometry.directional_wave_next --bank runs/<bank_w1> [--bank …] --wave N --out …/waveN.yaml [--halvings k]` | Coordinate pattern search around the incumbent |
| Readouts | `tools.analysis.directional_report`, `directional_cohort_compare`, `directional_convergence_compare`, `directional_hf_sweep_compare`, `directional_axis_probe`, `directional_field_planes` | Plots and tables (see card) |
| Views | `scratch\vizenv\Scripts\python.exe tools/geometry/directional_sculpt_v2_render.py <dir>` (needs a `manifest.json` with `status`, `group`, `descriptors`) | Fixed-scale full-horn renders |

Status: `.venv\Scripts\python.exe tools/night_status.py` and `Get-Content runs\nights\queue_NAME.log -Tail 20`.

---

## 3. The wave loop (repeat; one wave ≈ 1 screen night + 1 sweep night)

### A. Design the wave YAML

- **First choice:** `directional_wave_next.py` writes it (§4). Hand-written waves only when this runbook prescribes them (§6).
- Rules for any wave:
  - ≤ 12 variants;
  - each variant differs from a solved parent in **one** coordinate (two only for an explicit interaction pair);
  - give a `note:` to every variant;
  - never re-create a solved mesh;
  - V terms are outward only (the guard refuses otherwise; do not work around it).
- File location: `examples/typologies/directional_sculpt_throat_bank_2026-11-29/waveN.yaml`. Bank name: `runs/directional_sculpt_throat_bank_<date>_waveN`.

### B. Build (CPU, ~1 s per variant + mesh)

```
.venv\Scripts\python.exe -B -m tools.geometry.directional_sculpt_throat_bank examples\typologies\directional_sculpt_throat_bank_2026-11-29\waveN.yaml --out runs\directional_sculpt_throat_bank_<date>_waveN
```

- Check every line says `meshed`.
- A `refused` line is information, not an error to fix: write it into the wave README with its message.
- If **all** are refused, STOP AND ASK.

### C. Screen night (GPU, ~60–70 s per case)

1. Check that no runner is live:
   `Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'run_campaign_night|queue.ps1|solve_directional' }`. It must print nothing. If something is running, wait. Never kill it.
2. Queue: `… -m tools.geometry.directional_wave_queue screen --bank runs\<bank> --night ds_throat_waveN_screen_<date>`
3. Spot-check one case: `… -m tools.geometry.solve_directional_bank screen --bank runs\<bank> --case <id> --expect-sha <sha from case.json> --check`
4. Launch detached (§2). Do **not** run pytest or other GPU work while it runs.

### D. Gate 1

```
… -m tools.analysis.directional_wave_gate screen --dir runs\<bank>_screen
```

- Promoted = `PROMOTE_TO_LADDER`.
- If **no** case is promoted, skip to H and mark the wave "no screen gain". The next wave still runs (the incumbent is unchanged → `--halvings +1`).

### E. Ladder meshes for promoted cases (CPU, ~10 s each)

```
… -m tools.geometry.directional_convergence_meshes --out runs\<bank>_ladder --epw 10 --throat-scale 0.75 --case <id1>=runs/<bank>/<id1> --case <id2>=runs/<bank>/<id2>
```

- Every `<id>__epw6` must have been written with `identical_to_screen_mesh: true`. Otherwise the tool exits with `route_mismatch`: STOP AND ASK.
- If `<id>__epw10_ts0.75` is `REFUSED` (mirror-plane guard), retry in this order and stop at the first that meshes:
  1. `--epw 10 --throat-scale 1.0`
  2. `--epw 11 --throat-scale 0.75`
  3. `--epw 9 --throat-scale 0.75`
- Then pass the rung to the queue with `--rung __epw11_ts0.75` (or whichever meshed). The rung must keep its mouth edge ≤ 4.8 mm (12 kHz at EPW 6). EPW ≥ 9 at f_max 8 kHz satisfies that.
- Never remove the guard.

### F. HF-sweep night (GPU, ~110 s per case)

```
… -m tools.geometry.directional_wave_queue ladder-sweep --bank runs\<bank>_ladder --night ds_throat_waveN_sweep_<date> [--rung __epw10_ts0.75]
```

Launch as in C.

### G. Gate 2

```
… -m tools.analysis.directional_wave_gate sweep --dir runs\<bank>_ladder_hf_sweep
```

- Verdicts: `CANDIDATE`, or `fail G…`.
- Gate meanings:

| Gate | Meaning |
|---|---|
| G1 | neck node ≤ 10 kHz |
| G2 | H gain at 5.3–7.5 kHz < +2° |
| G3 | new or deeper beaming at 8–10 kHz |
| G4 | DI at 8–10 kHz > E6 + 0.5 dB |
| G5 | on-axis level deviates > 1.5 dB at 4–10 kHz |

### H. Record (mandatory, same session)

1. Write `docs/evidence/directional_sculpt_throat_bank_<date>_waveN/README.md` from the template in §8.
2. Copy `gate.json` files and the `cohort.png` into it:

```
… -m tools.analysis.directional_report <response.npz> --out <dir>/report/<case>.json --band xo 600 1200 --band mid 1200 4000 --band hf 4000 8000 --target-ellipse 80 50 0
```

   Run that per screen response, then `directional_cohort_compare <dir>/report --control E6_replay --cases …` (copy `report/E6_replay.json` from `docs/evidence/directional_sculpt_photo_screen_2026-11-28/report/`).
3. Append one line per wave to the **wave log** in the card (`docs/knowledge/typologies/directional_sculpt_rx.md`, section "Wave log").
4. If any `CANDIDATE` exists, do §5 (convergence) and §7 (owner review) **before** the next wave.

### I. Next wave

Use §4. Then loop to B.

---

## 4. Optimizer-lite: `directional_wave_next.py` (this IS the optimization run until §9 is authorized)

### Search space and steps

| Coordinate | Step | Minimum step | Bounds | Physical meaning |
|---|---:|---:|---|---|
| `h_waist.radius_mm` | 0.3 | 0.075 | 9.6–11.7 | H half-width at the waist. E6 = 11.7 (no pinch). Smaller → more H control, more neck ellipticity. |
| `h_waist.waist_z_mm` | 4 | 1 | 18–48 | Waist position. The end knot keeps the same span. Later waist raised aspect (2.77 at z 44). |
| `h_waist.curvature_per_mm` | 0.003 | 0.00075 | 0.003–0.02 | Meridional rounding at the waist (photo: rounded) |
| `v_channel.lift_mm` | 0.4 | 0.1 | 0.4–2.4 | Outward V relief at the 28 mm shoulder (lift 0 is refused: inward) |
| `diagonal.amp_mm` | 0.5 | 0.125 | −2…+2 | Radial change at 45° (width 20°, z 10→40→90 mm); + opens |
| `h_extension.amp_mm` | 0.5 | 0.125 | 0–3 | Clean downstream H narrowing (z 70→100→160 mm) |

### Ranking

1. `CANDIDATE`
2. fewest failing sweep gates (G1 counts double)
3. screen ΔJ

A case that has never been swept ranks after swept cases with ≤ 2 failures.

### Halving and stopping

- Pass `--halvings k`, incrementing k each wave in which the incumbent did not change.
- When the tool prints `STOP` (exit 2), the coordinate search has converged. Write the wave README, then STOP AND ASK. The owner decides whether to widen the search space (new terms) or go to §9.

### Budget per night

- ≤ 12 screens (~15 min) plus ≤ 6 sweeps (~12 min) plus probes on CPU.
- Stop the loop after **4 waves without a new CANDIDATE**, and ask.

---

## 5. Convergence for any CANDIDATE (before showing it to the owner)

1. Build L2 too: `directional_convergence_meshes --epw 8 --throat-scale 0.5 --case <id>=…`
2. Run a `ladder` screen night (18 frequencies) and a `ladder-sweep` on the L2 rung.
3. Run `directional_hf_sweep_compare` (adapt `CASES` and `LEVELS` by argument copy) or compare the two `gate.json` values.
4. Predeclared tolerances: widths ±3°, DI ±0.25 dB, axis ±0.5 dB at every frequency. The verdict must be identical on both rungs.
5. If it differs: label the case `mesh-sensitive` and do not promote it.

---

## 6. Pre-planned branches after wave 1 (use only if §4's tool cannot run, e.g. no swept case yet)

| Wave-1 observation | Wave 2 to hand-write |
|---|---|
| `H_only_r10p5` also has the neck node | The node is the waist's alone. Search radius 10.8–11.4 and waist position; keep the channel. |
| `H_only_r10p5` has no node | The channel × waist interaction causes it. Keep the waist and shorten or lower the channel: `breaks_mm` [4, 14, 22, 30], lift 0.4–0.8. |
| `Hr10p5_diag_p1` passes G1 | The diagonal opening detunes the mode: sweep amp 0.5–2.0 and width 15–30°. |
| `W__radius11.4_lift0.8` passes G1 but fails G2 | The trade-off is monotone: bisect the radius between 10.5 and 11.4. |

---

## 7. Owner review packet (when the first CANDIDATE is converged; then STOP AND ASK)

| Packet item | How to make it |
|---|---|
| Full-horn views (front, 3/4, curvature) beside `references/01_owner_target.png` and E6, same scale | Copy the meshes into `scratch/<name>_render/<id>/mesh/mesh.msh`, write a manifest, render (§2), compose as in `docs/evidence/directional_sculpt_photo_screen_2026-11-28/views_sheet.png` |
| `cohort.png`, `hf_sweep.png` (E6 vs candidate), axis probe, gate tables | — |
| Field planes at the old node frequencies | `directional_field_planes` (~15 min CPU per case; 4 mm step) |
| Plain table: J, ΔJ, gains and costs per band, mesh hashes, run paths | — |

Send the packet files to the owner and ask:
1. Approve this surface?
2. Authorize a convergence or production step (§9)?

---

## 8. Wave README template

```
# Throat wave N (<date>) — screening evidence only
Spec: <yaml>  Bank: runs/<bank>  Built: k meshed, r refused (<messages>)
Screen night: <name> (solve ca3243f60c10, 18 f, E6 control J 8.1201)  Sweep night: <name> (solve 14daeb1450c9)
| case | note | neck aspect_max | J | dJ | gate1 | rung | first node Hz | G2 gain | G3 H/V min | G4 DI | G5 axis | verdict |
Incumbent after this wave: <id> (why, by the §4 ranking). Next: waveN+1 (halvings k).
Failures/oddities: exit codes, refusals, retries (with log paths).
```

---

## 9. Path to real optimizer runs — DONE 2026-11-29 (owner chose "registry + replay allow-list")

1. **Dispatch:** the family lists moved from `grid.py`, `mesh/build.py` and `design/generated.py` into `hornlab_search/design/generators/family_registry.py`, so future families never touch a digest. The registered family is `directional_throat_v1` (`directional_throat_family.py` + `_directional_throat_v1.py`), with knobs `g_dst_*`. It rebuilds E6 and the photo cases bit-for-bit (`tests/test_family_registry_and_directional_throat.py`).
2. **rows_bb_v1:** older digests are accepted only through `rows_bb_v1_replay_allowlist.json`, which only `tools/geometry/rows_bb_replay_parity.py --write-allowlist` writes.
   - 2026-11-29: 195/195 saved designs (344c × 14, 3ce8 × 181) rebuilt byte-identical meshes, and both were listed (`docs/evidence/rows_bb_replay_2026-11-29/parity.json`).
   - **Whenever anyone edits grid.py/profiles.py/throat_hv.py, re-run that tool** (it adds the new-old digest only on full parity).
3. **HF screen identity:** still an owner decision (`docs/plan/HF_SCREEN_10K_PROPOSAL_2026-11-28.md`). Until then CMA optimizes the 8 kHz v11 J, so **every CMA finalist must pass the lane gates (§12)**.
4. **BO task:** `dt_A_honly__home700_v11cd` is registered in `hornlab_search/studies/builders.py` (config `dt_A_honly_s1.yaml`; seed/start arms are derived configs of the same identity).

---

## 10. Failure handling (do exactly this)

| Symptom | Action |
|---|---|
| Owner asks to pause | Until WP7 lands: night `STOP` file, then `taskkill /PID <search pid> /T /F` (CMA resume is lossless; only the in-flight eval is lost); resume with `resume:` + the remaining budget in a NEW night name. See `docs/handoffs/directional_sculpt_2026-11-29/WP7_gui_pause_button.md`. |
| Job exit 3 / "GPU busy" | Someone holds the lock. Leave it; re-queue the case in a new night later. Never delete lock files. |
| `ValueError: … expected the pinned E6-family 8 kHz EPW6 scale 0.5 mesh` | Wrong `--expect-sha` or a rebuilt case. Regenerate the night with `directional_wave_queue` (it reads hashes itself). |
| `ModuleNotFoundError: numpy` | A job was launched from Git Bash. Launch only via PowerShell / `launch_detached.ps1`. |
| `route_mismatch` from the ladder tool | The mesher or route changed since the screen mesh. STOP AND ASK. |
| A builder `refused` line | Record it. Do not loosen guards. |
| Night stalls (log silent > 30 min, no python `solve_directional` process) | `tools/night_status.py`. Use `runs/nights/NAME/STOP` to stop cleanly. Re-queue unfinished cases in a new night (new name). |
| Gate tool raises "frequency grid differs" | The sweep was not solve `14daeb1450c9`. Re-run the sweep with `ladder-sweep`. |
| Anything that would need a threshold, brief, scorer or guard change | STOP AND ASK. |

---

## 11. Hard-won rules (each cost time on 2026-11-28/29)

1. An 8 kHz-topped screen cannot rank HF throat sculpts. Always gate with the 4–12 kHz sweep.
2. One sample can sit on a transition. Never trust a single-frequency gain.
3. "Wider" with an on-axis dip is not better control. Look at the axis level (G5) and the neck probe (G1).
4. Never re-solve the control. Never solve a duplicate mesh unless it is labelled a numerical replicate.
5. Trace reconstruction must use the solve's observation distance: 10 m for this cohort (2 m for `runs/m3_wp5a`).
6. The photo cases recompute the outer shell; the relief scoops do not. Do not mix their conclusions.
7. `preview.build(...)` returns 7 items; `info` is `[4]`.
8. The builder reproduces the legacy photo bank and E6 bit-for-bit (`tests/test_directional_sculpt_throat_bank.py`). Run that test after any edit to the builder.
9. The live-runner check must exclude itself. Run it in PowerShell directly: `Get-CimInstance Win32_Process | ? { $_.ProcessId -ne $PID -and $_.CommandLine -match 'run_campaign_night|queue\.ps1|solve_directional' }`. Wrapping it in bash → `powershell -Command` matches its own command line (false "LIVE RUNNER").
10. **Mechanism correction:** wave 1 showed the 8.5 kHz neck node comes with the **V channel**, not the H waist and not neck ellipticity. Do not put `v_channel` into an RX candidate unless a sweep shows it node-free.
11. Two failures in `tests/test_design_generated.py` (`test_failure_marker_*`, an envelope-label mismatch) also fail on the code before the 2026-11-29 refactor. They are not caused by this lane; leave them to their owner.

---

## 12. Production CMA track (authorized 2026-11-29; campaign A only until the owner widens it)

**Family and identity.**
- Configs are written only by `tools/geometry/directional_throat_cma_config.py <campaign> --seed N --start <name> --budget B --out …`. The tool refuses to overwrite.
- Every config of one campaign shares terms, bounds and brief: one BO identity.
- Campaigns:

| Campaign | Searched | When |
|---|---|---|
| `A_honly` | waist radius 9.6–11.6, waist z 20–48, curvature 0.003–0.02; **no V channel** | now |
| `A_honly_diag` | A_honly + diagonal ±2 mm | D2 |
| `B_ridge` | A_honly + clean extension 0–3 mm | only after A has converged |

- Screen: Home-700 v11 brief, mesh EPW 8 (≈ 5.4–6.4k DOF), `infeasible_penalty: resample_strict`.
- Measured CMA eval time: see the smoke run in §1. About 70 s plus mesh.

**One tranche = one night** (≤ 3 search jobs; ≤ 4 h GPU):

```
.venv\Scripts\python.exe -B -m tools.geometry.directional_throat_cma_config A_honly --seed 2 --start mild --budget 40 --out examples\typologies\directional_throat_2026-11-29\dt_A_honly_s2.yaml
.venv\Scripts\python.exe tools\shape_check.py examples\typologies\directional_throat_2026-11-29\dt_A_honly_s2.yaml --mode screen
```

Then write `runs/nights/<night>.yaml` by hand (search jobs have no generator):

```yaml
night: dt_A_tranche1_2026-11-29
lane: gpu
watchdog: {no_gain_valid: 0, stall_valid: 0, refusal_max: 0.6, min_attempts: 30}
jobs:
  - {id: dt_A_honly_s1, kind: search, budget: 40, mode: screen, timeout_s: 10800, config: examples/typologies/directional_throat_2026-11-29/dt_A_honly_s1.yaml}
  - {id: dt_A_honly_s2, kind: search, budget: 40, mode: screen, timeout_s: 10800, config: examples/typologies/directional_throat_2026-11-29/dt_A_honly_s2.yaml}
  - {id: dt_A_honly_s3, kind: search, budget: 40, mode: screen, timeout_s: 10800, config: examples/typologies/directional_throat_2026-11-29/dt_A_honly_s3.yaml}
```

- Launch: §2, with the PowerShell-native live-runner check (§11 rule 9).
- To continue a run: add `resume: runs/<run dir>` and `budget: <more>`, with a new job id.
- Starts available in the config tool: `H_only_r10p5` (wave 1's node-free variant), `mild` (r 11.2), `deep_late` (r 10.0, z 40, curvature 0.012).

**After every tranche (mandatory):**
1. `.venv\Scripts\python.exe tools\night_status.py` and the queue log: every job is `exit 0`, or its failure is recorded.
2. `.venv\Scripts\python.exe -B -m tools.geometry.directional_cma_to_wave runs\<run1> runs\<run2> … --top 4 --wave cmaA<k> --out examples\typologies\directional_sculpt_throat_bank_2026-11-29\cmaA<k>.yaml`
3. The wave loop §3 B–H on that YAML: build, lane screen, gate 1, ladder, sweep, gate 2.
4. A CMA design is a **CANDIDATE** only via gate 2. CMA J alone is never a result.
5. Append the wave to the card's wave log, then run `.venv\Scripts\python.exe -B -m tools.analysis.directional_ledger build`.

**Stop rules:**
- Stop campaign A when 2 consecutive tranches give no new gate-2 CANDIDATE **and** the best CMA J improved < 1 %.
- If a tranche has refusals > 50 %, STOP AND ASK; the bounds may be wrong.

## 13. Metric-aware BO (after CMA has produced enough rows)

- **Floor:** owner rule 2026-11-15 = **≥ 100 valid training rows** of ONE task identity (`dt_A_honly__home700_v11cd`): all `dt_A_honly_s*` runs together.
- **Count:** `tools/analysis/study_cohort.py` (read `--help`; task-specific cohort, all exclusions disclosed).
- **Procedure:** strictly `docs/guides/BAYESIAN_STUDIES_RUNBOOK.md`, using the isolated BoTorch interpreter `..\oc-wt\bo-study\bayes-venv\Scripts\python.exe` (BoTorch 0.18.1, checked 2026-11-29).
  1. `tools/bo_compare/preflight_arms.py` must exit 0.
  2. `tools/bo_compare/prepare_study.py --task dt_A_honly__home700_v11cd --policy scalar --min-rows 100 …` (metric composite = qLogNEI over the six v11 components).
  3. Package → run (the study runner uses the GPU lane like a night job).
- **BO proposals are still 8 kHz-J proposals.** Every BO finalist goes through §12 steps 2–4 exactly like CMA finalists.
- First-time integration risk: this task has never been through `prepare_study`. If preflight or prepare refuses, **record the exact refusal and STOP AND ASK**. Do not patch study contracts.
- A matched comparison (BO arm vs a CMA continuation with an equal budget) follows `docs/queue/BO_VS_CMA_PLAN_2026-11-15.md`.

## 14. Multi-day schedule (plan ahead; adjust only by the stop rules)

| Day | GPU (one lane, detached nights) | CPU, same day | Decision points |
|---|---|---|---|
| **D1 (11-29)** | (a) the smoke `dt_A_smoke_2026-11-29` (4 evals) → (b) tranche 1: `dt_A_honly_s1/s2/s3` (starts H_only_r10p5 / mild / deep_late), budget 40 each (≈ 3 h) → (c) lane wave `cmaA1` (top 4 per run, ≤ 12): screen + L3 sweep (≈ 1 h) | Ledger rebuild; axis probes; **decisive check**: L3 ladder + sweep of legacy `V_channel` alone (expect a neck node) | Gate 2 on cmaA1 |
| **D2** | Tranche 2: resume the two best A runs +60 each; `A_honly_diag` s1/s2 budget 40 → lane wave `cmaA2` | Next `directional_wave_next` wave from all gated rows (optimizer-lite in parallel) | Is the cohort ≥ 100 rows? |
| **D3** | **Metric BO study** on `dt_A_honly__home700_v11cd` (scalar policy, baseline 18+6 budget) **and** a matched CMA continuation; lane waves on both finalists | Phase 1 tickets (BLD-landscape YAML; T2/T5/T6 per-parent control) | If a CANDIDATE exists: §5 convergence, then the §7 owner packet, then STOP AND ASK |
| **D4+** | `B_ridge` only if A converged; otherwise continue A with BO proposals; never more than one search job running at once | Phase 1 parents (plan §8 tickets 3–6) | Owner review |

Budget sanity (RTX 4060, measured): lane screen ≈ 60 s, lane L3 sweep ≈ 110–130 s, CMA eval ≈ 70 s plus mesh, axis probe ≈ 4 min CPU (run them 2 at a time). One day ≈ 250–400 GPU solves.
