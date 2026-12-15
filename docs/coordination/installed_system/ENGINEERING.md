# ENGINEERING lane status (parent orchestrator)

Owned and exclusively maintained by the engineering/integration lead. Other lanes: `ACOUSTICS.md`
(Claude), `COMPONENTS.md` (component implementation lead). Requests/replies are immutable files under
`REQUESTS/`; this file and `DECISIONS.md` are the durable engineering record.

**State: ACTIVE — sole engineering, integration, Git and campaign orchestrator (owner confirmation 2026-12-14 21:5x ET)**
**Last updated:** 2026-12-15 01:00 ET

## 1. Live state

| Item | Value |
|---|---|
| Checkout | `C:/Users/hunte/Hrns/hornlab-search` (canonical; no development worktree) |
| Branch | `task/rev55-sci-2026-12-11` |
| HEAD before this integration | `b328ad5c` (`feat(gui): read-only installed-session API`), in sync with origin; the R1 qualification patch is the next commit |
| Interpreter | production `.venv/Scripts/python.exe`; Bayesian env `oc-wt/bo-study/bayes-venv` by absolute path only |
| GPU lock | `runs/.gpu.lock` held by PID 6472, Queue 2 job `spk12l_0523_s1` since 20:49:56 ET (60-budget screen, rev6d). **Not mine to stop.** 50/60 rows at 22:42 ET |
| R1 dispatch | **RECOVERED AND QUEUED** (D-ENG-17): the night's `REFUSED_STORAGE` was a runtime-root path spelling in the pose identity (`db07…` vs `e9bb…`); the fix normalizes it, the fresh `_r1b` build is `e9bb…` and all gates pass, and the solve is scheduled from `rev6j` in the live chain |
| Queue 2 | `spk12h_7b8c_s1` ended watchdog exit 75 at 34 rows (best `9b473a72c747`, 3.011474); `spk12l_0523_s1` still counting valid rows (best `253d388a8d78`, **2.937924**, L_spk 2.4654, 7,932 dofs, 134 s) |
| Next queue | one controller: **R1 → R5 S01/S10 → 12C f9e06 → 12C c9c87** from `rev6h`; 10C is blocked on the coded 10in box (0.5 mm frame land, D-ENG-15); R7/R2 blocked on the HF tool (D-ENG-12); R6 is the 10C unblock path. |

**Concurrent sessions.** Claude (acoustics) is actively writing `docs/evidence/reference_speaker_2026-12-14/`
and `docs/evidence/crowex_1in_system_2026-12-14/`; Components has committed and is now producing
compression-driver measurement research. The previous engineering orchestrator resumed briefly,
committed the components handoff (`1e79ffcc`, `3dd0879e`) and stopped permanently. I am the sole
engineering owner from that point.

### 1.1 2026-12-15 01:00 queue state (running/waiting/ready/blocked/proposed)

| State | Work | Hours |
|---|---|---:|
| **Running** | SPK-12C f9e06, rev6i v3, 12in box; first eval speaker 3.073538 / L_spk 2.602151 | ~2.5 remaining |
| **Waiting** | R1 `_r1b` e9bb, restored identity, rev6j | 0.15 |
| **Waiting** | R6 dd78 full model on `10in_28L` (29.74 L, 10.5 mm), rev6k | 0.15 |
| **Waiting** | SPK-10C f9e06 on `10in_28L` (60 valid), rev6k | ~3 |
| **Waiting** | SPK-12C c9c87 (conditional filler), rev6i | ~3 |
| **Ready** | R7 three-design A+B and HF16K calibration (already executed in the C night) | done |
| **Blocked** | one-inch 2e92 installed comparison: needs Claude's smallest supported box/config | — |
| **Blocked** | 560560 HF band: grid-rows/config route; 7f8f6b/633fd6/1a98df band-B DOF caps | price |
| **Blocked** | R4 D = 0 half-vs-quarter: needs Claude's explicit arrays; GPU parity gated | — |
| **Proposed** | 253d v3 continuation on the 12in box (v2 2.937924 → v3) | ~3 |
| **Proposed** | R6b pocketed/sloped top; 30-40 design HF16K archive enrichment | not launched |

**One-inch / HF16K / R4 (2026-12-15).** One-inch installed comparison config `oneinch_2e92_10in28L` (2e92 on 10in_28L, 10PR320, 25.4 mm/2°, speaker_v1, one solve) is prepared and preflight/size-clean; proposed, not queued until Claude confirms. HF16K 560560 is a grid-rows/config route and the three band-B refusals are same-EPW larger-mesh resource decisions (~10 min for three); no limit lowered. R4 synthetic D=0 quarter→half geometry/identity test passes (38 record tests); the actual oracle needs Claude's parent arrays and the D=80 E1. The live queue remains 12C f9e06 → R1 → R6 → 10C 28L → c9c87.

**HF/R7 (2026-12-15).** R7 native 16 kHz: f9e06 H42.6/V41.8, c9c87 H42.6/V41.6, b8675 H43.0/V41.8. The 2e92 one-inch aperture is H69.3/V55.8 at 16 kHz (`throat_radius 12.7`); the one-inch installed comparison is the next Claude-coordinated priority. c9c87 is deferred behind R1/R6/10C; 560560 and the three band-B DOF refusals are tool/config and same-EPW resource questions, not acoustic failures.

Actual executable hours after the running segment: **≈6.3 h** (R1 + R6 + 10C + c9c87); total
including the running f9e06 ≈8.8 h. This is not 24 h: the one-inch installed comparison, the
253d v3 and the HF archive enrichment are not ready/authorized. No duplicate or refused work is
counted. The C night is live-reloaded; R1/R6/10C are inserted after the running f9e06 and before
c9c87.

## 2. Inherited-work disposition (current bytes)

**COMMITTED AND VERIFIED** — `3dd0879e`: the entire component library (package, 53 tests, extension
catalog, economics/mechanics companions, compact enclosure study, INDEX/CODE_MAP lines). Engineering
re-ran `tests/components` here: exit 0, 53 passed.

**IMPLEMENTED, REPAIRED, LOCALLY VERIFIED — awaiting the frozen-runtime proof and the commit** —
the installed identity/session/gate slice (§3). The external and in-session audits both found two
must-fix defects; both are fixed with regressions (`docs/evidence/identity_audit_2026-12-14/`).

**ACTIVE OTHER OWNER** — Queue 2 GPU campaign (Lane A, rev6d); Claude's reference-speaker evidence
and requests; Components' measurement research.

**MISSING OR BLOCKED** — R1 (needs a free GPU + frozen runtime containing the pose/identity code);
R5/R2/R6/R7 (same); GUI exposure of `installed_session`; the compact installed-box route (R6
software); R4 half-span geometry route; R8 campaign pricing.

**HISTORICAL OR SUPERSEDED** — every count in handbacks that predates a newer check-in; the §7
dispatch tables of the readiness plan (provenance and reusable acceptance checks only); the statement
in `ACOUSTICS.md` that `spk12h_7b8c` holds the GPU.

## 3. Repair and verification at this update

### 3.1 The two audited defects

1. **Grid integrity (P0-A).** `_solve_and_store` now refuses any solver response whose frequency
   vector is not exactly the requested manifest grid (length, finiteness, strict ordering, exact
   sampling within 1e-6 Hz) and whose pressure/balloon arrays are not dimensioned on it, and whose
   angle / balloon counts disagree with the manifest. `_cache_is_current` re-reads the stored
   vector and shapes at the read boundary; `_case_matches_physical` requires the exact requested
   count (the 51/34 legacy exemption is gone). A refusal writes no `fields.npz` and no solved
   record. The two incompatible fixtures were rebuilt as internally consistent responses on the
   requested grid; the guard was not weakened.
2. **Reverse legacy-v2 collision (P0-B).** `speaker_terms_for` never serves a pre-manifest v2 case
   automatically. A legacy-compatible miss re-solves into the request's v3 identity and records
   `speaker_legacy_v2_refused`; historical bytes stay readable through the explicit
   `installed_session.historical_field_record` importer. A verified field without a derived score is
   reused as `field_hit` / `verified_field_reuse` with zero solver calls; `_solve_and_store` refuses
   to overwrite a directory that already verifies as a physical field.

### 3.2 Focused receipts (canonical checkout, production `.venv`, reduced-capability lane, `-p no:cacheprovider`)

| Slice | Result |
|---|---|
| speaker fitness + installed session + lifecycle + support gate + alignment | exit 0, **138 passed** |
| driver-exit identity, 12k7 fitness, solve, freestanding e2e, stage packet, nested run, components | exit 0, **115 passed** |

Not proof of a release: no capability matrix, no GPU, no native run from these bytes.

### 3.3 Exposure (P0-C)

[`docs/evidence/identity_exposure_2026-12-14/README.md`](../evidence/identity_exposure_2026-12-14/README.md):
66 `system_runs` cases and 72 cache fields all agree with their own declared grid; every run that
produced or consumed the installed v2 cache is on the legacy 18/2 exit; no installed run used an
alternate exit; the audit's collision rows are October standalone horn caches. Minimal
recomputation list: **empty**.

### 3.4 R1 qualification (P0, held)

Full receipt: [`R1_QUALIFICATION.md`](../evidence/installed_integration_2026-12-14/R1_QUALIFICATION.md)
and `data/r1_pose_qualification.json`. The posed build is exact: identity
`e9bb9e6e…246ca`, grid `g51_a7aba877` (51 frequencies), full model, EPW 8/6, frame origin
`(0, 508.184, 0)` mm, pose `(0, -103, +80)` mm, landmarks within 0.2 mm, posed mesh
`7c23abd6…e4d6` ≠ control `b00ad0d5…6dd`, clearance PASS **13.1375 mm measured**. On separated
solids: horn vs cabinet **13.1375 mm** (≥ 10), HF1440 body vs cabinet **33.1843 mm** (≥ 25).
Cone zone: under the author's adjudication A (D-ENG-14) the gate is the continuous surface at the
moving cone+surround radius (142.253 mm) and the frame radius (157.6 mm): measured **42.5075 mm**
and **42.1371 mm**, both PASS vs 30 mm. The 167.6 mm static-margin diagnostic (surface 28.1669 mm,
vertex 32.3645 mm) is shadowing, not penetration. The runner exits 0; R1 is queued from `rev6h`.

### 3.5 HF tool provenance and the next queue

The R7 and R2 Stage A templates name `tools/hf/hf_band_audit.py` and a `PYTHONPATH` into
`.claude/worktrees/hf-research`. The canonical tree has no `tools/hf/`, and the HF subsystem
(`hornlab_search/search/hf_extension.py`, `hf_profiles.py`, `metrics/hf_report.py`) exists only in
that worktree. Those templates are **not executable from a clean frozen runtime**; they are not run
from a dirty worktree (D-ENG-12). R7's native-band inventory is done (three designs with no stored
>8 kHz evidence; `cc281` and `dd78` reused as native data), and its price is ~1–1.5 min band A or
~3–5 min A+B plus meshing once the tool is canonical. R2 Stage A also needs the 25.4 mm vs 36 mm
recipe distinction verified before any solve.

P2 (SPK-10C/12C) uses the canonical `speaker_v1` path, not the HF subsystem. The independent
geometry check finds the coded `10in` box leaves only **0.5 mm** of baffle land above the 10PR320
frame (261 mm OD at `driver_y=179`); the S5 note requires a height/`driver_y` fix before any
10-inch build package. **SPK-10C is not queued** on that box (D-ENG-15); its horn placement passes,
but the build package and support (F3 UNPROVEN) do not. The 10C configs are kept for a corrected/new
10in box (R6). The 12C placements are conditionally valid on the 12in box (12.4 mm frame land,
exact cabinet 10.000 mm, frame 22.400 mm, moving-cone 30 mm prism 67.255-82.379 mm); support remains
UNPROVEN, so 12C is research measurement, not a product claim. The queued C night is **12C f9e06**
then **12C c9c87**; b8675 is removed (height 343.67 mm > the Home 340 bound; compact box exceeded),
and 253d is not queued (same 10in box blocker). Queue 2's 12L best is `253d388a8d78` (speaker value
2.937924, L_spk 2.4654, 7,932 dofs, 134 s); the run is still counting valid rows.


## 4. Requests and decisions at this update

| Item | Disposition |
|---|---|
| Components R1 (extension root) | ACCEPTED (D-ENG-01); handoff integrated (D-ENG-07) |
| Components R2 (compact bands, 80 Hz) | ACCEPTED AS EXPLORATORY (D-ENG-02); acoustic handoff confirmed |
| Components §5 PRV air-load convention | keep published Mmd + declared caveat (D-ENG-07) |
| Acoustics R1 (posed 7432 solve) | **QUEUED** after adjudication A (D-ENG-14); build verified, exact gate passes, no control re-solve |
| Acoustics R2 (Stage A) | **BLOCKED** on HF tool/import provenance (D-ENG-12); template names the worktree tool and PYTHONPATH |
| Acoustics R3.1 (4-case cohort) | RUN by engineering — see `docs/evidence/cohort_closure_2026-12-14/` |
| Acoustics R3.2 (support gate) | v2 delivered; Claude re-runs section 3.1 (D-ENG-06) |
| Acoustics R5 (source 2×2) | **STAGED** in `runs/nights/r5_source2x2_2026-12-14.yaml`; S01 then S10 under the reconciled stop rule (D-ENG-12) |
| Acoustics R6 (compact 10-inch box) | ACCEPTED IN PRINCIPLE; **the unblock path for SPK-10C** (coded 10in box has 0.5 mm frame land, D-ENG-15) |
| Acoustics R4 (half-span route) | **CPU route implemented** (D-ENG-16, 43 tests); neutral D = 0 oracle and GPU parity still gated by R1 |
| Acoustics R7 (portfolio HF pass) | **BLOCKED** on HF tool/import provenance (D-ENG-12); three designs, native bands inventoried |
| P2 installed arms | **12C f9e06 + 12C c9c87 queued**; SPK-10C blocked on the coded 10in box; b8675 removed (height/box), 253d not queued |
| Acoustics R8 (size-diverse campaign) | PROPOSAL — engineering prices it; no launch without owner scope |
| Owner 2026-12-14 wobble-screening amendment | documentation committed; no code cutoff introduced |

## 5. Next executable steps, in priority order

1. Commit the R1 qualification gate, evidence, DECISIONS D-ENG-10/11 and coordination (CONTINUITY/ISSUES
   included).
2. Publish the R1 adjudication request to the acoustics lane; hold only R1, not the queue.
3. Queue 2 finishes `spk12l_0523_s1`; then a single controller: **R1 (adjudication A) → R5 S01/S10
   → 12C f9e06 → 12C c9c87**, then R2 Stage A after provenance review, R7 after the HF tool, R6
   after the 10in box. Build a new frozen runtime from the committed HEAD before the chain; never
   run from a dirty tree.
4. P2: SPK-10C is blocked on the coded 10in box (0.5 mm frame land; D-ENG-15); keep the 10C configs
   for a corrected/new 10in box (R6). The 12C f9e06/c9c87 first segments are queued; b8675 is
   removed, 253d not queued. Reassess continuation only after the half-model error is measured.
5. GUI: the installed read API is live; build the wizard panel that consumes it and verify through an
   isolated server. No restart of the owner's 8765 server without authorization.
6. R4 half-span record-route CPU preparation (D = 0 mirrored-quarter oracle, no GPU until R1 shadowing
   is known); R6 compact-box software; R8 pricing only.
7. Keep the R3.1/R3.2 receipts current for Claude; audit discovery/shortlist/UI filters for inherited
   3° wobble cutoffs (owner amendment) — the earlier audit found none.

## 6. Outstanding authorization

- GPU time: Queue 2 (running) → R1 (~8 min, adjudication A) → R5 (~8 min, S01 then S10) → 12C
  f9e06/c9c87 (~5-6 h) → R2 Stage A (≤15 min, after provenance) → R7 (~4 min, after the HF tool)
  → R6 (~8 min, after the 10in box). 10C has no reservation until the box exists. Owner-approved
  priorities; no new ceiling invented.
- Promotion of an extension driver record into `drivers/catalog/` — not requested, refused as default.
- GUI restart on 8765, fabrication/measurement claims, objective or fitness promotion — not authorized.
- A size-diverse campaign launch (R8) — needs a priced plan and owner scope.

## Restart instructions

Read this file, `DECISIONS.md`, the governing plan
`docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md` (Owner priority), then
`git status -sb`, `git log --oneline -5`, `.venv\Scripts\python.exe tools/night_status.py`,
`nvidia-smi`, and the newest files under `REQUESTS/`. Never trust a count above without re-running it.
