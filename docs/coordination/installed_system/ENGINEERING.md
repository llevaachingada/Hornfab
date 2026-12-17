# ENGINEERING lane status (parent orchestrator)

Owned and exclusively maintained by the engineering/integration lead. Other lanes: `ACOUSTICS.md`
(Claude), `COMPONENTS.md` (component implementation lead). Requests/replies are immutable files under
`REQUESTS/`; this file and `DECISIONS.md` are the durable engineering record.

**State: ACTIVE — sole engineering, integration, Git and campaign orchestrator (owner confirmation 2026-12-14 21:5x ET)**
**Last updated:** 2026-12-16 (component assembly preview closeout appended below; §1 live state is historical to 2026-12-15)

## 1. Live state

| Item | Value |
|---|---|
| Checkout | `C:/Users/hunte/Hrns/hornlab-search` (canonical; no development worktree) |
| Branch | `task/rev55-sci-2026-12-11` |
| HEAD before this integration | `b328ad5c` (`feat(gui): read-only installed-session API`), in sync with origin; the R1 qualification patch is the next commit |
| Interpreter | production `.venv/Scripts/python.exe`; Bayesian env `oc-wt/bo-study/bayes-venv` by absolute path only |
| GPU lock | `runs/.gpu.lock` held by the resumed 10C strict search (pid 3392, since 08:27:14 ET), controller `queue.ps1` pid 17404 → night `spk_c_queue4_2026-12-15`. **Not to be stopped.** |
| R1 dispatch | **SOLVED and REUSABLE** (D-ENG-24): `_r1b` identity `e9bb9e6e…246ca`, 51 frequencies, 15542 DOFs, 456.4 s; the read-boundary `horn_mesh_path` spelling is repaired and the case now reopens through the production session with **zero solver calls** (`fields_sha256 055703…6f29`, bytes unchanged). No replacement solve. |
| Queue 2 | `spk12h_7b8c_s1` ended watchdog exit 75 at 34 rows (best `9b473a72c747`, 3.011474); `spk12l_0523_s1` ended at 94 rows (best `253d388a8d78`, **2.937924**, L_spk 2.4654). |
| Next queue | one controller `spk_c_queue4_2026-12-15` from the frozen runtime `hornlab-runtime-rev6k`: 10C **strict resume** (running) → X04 band A+B → X06 band A+B → X04 220 mm installed spacing study (control + /+80 + /+120, 51-pt). |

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

### 1.2 2026-12-15 08:55 ET — R1 reuse repaired, 10C resumed, one-inch spacing study built

- **Owner amendment 2026-12-15 (spacing first)** is recorded in D-ENG-23 and in
  `AGENTS.md`; the study handoff is `REQUESTS/senior_2026-12-15_spacing_first.md`.
- **R1 reuse (D-ENG-24).** `fields_case_record` refused the solved case because the stored
  `case.pose.horn_mesh_path` is absolute while the canonical manifest is repo-relative. The read
  side now normalises with the existing `_portable_pose_path` before the exact pose comparison;
  every other key, the mesh content, the producer manifest and malformed/non-string paths still
  refuse. Proof and tests: `REQUESTS/engineering_2026-12-15T0850_r1_receipt_gpu_recovery.md`.
- **GPU recovery.** The 10C run `20261215T075608Z-screen-6247e2` was interrupted at 04:23 ET by a
  host power/sleep failure (Kernel-Power 41 at 07:59:55; no app error, no traceback, last write
  04:23:34). It is resuming under `hornlab-runtime-rev6k` (the only tree whose `lib_shas` match),
  strict identity accepted, committed draws replayed from the cache with no duplicate `design_hash`
  row, generation 3 told, generation 4 running. No lock deleted, no job killed.
- **One-inch discriminators.** X04 band B native through 17.96 kHz (`hf_ok`, 11,836 DOFs, 40.0 s,
  peak 2801 MiB); X06 standalone solved (`20261215T132440Z-screen-dd01b1`, J 8.17565). Band A+B
  report jobs are queued.
- **X04 220 mm spacing study (built, queued).** `tools/analysis/oneinch_installed_pair.py`
  reproduces the handoff transform and the handoff's own numbers: local throat axis y ≈ 0,
  foremost local z 211.180 mm; at 220 mm spacing, +80 gives horn→box 12.584, frame 40.652 / cone
  42.448 mm; +120 gives 31.809, 80.652 / 82.448 mm; nominal control 20.000 mm. Three build-only
  cases now exist (control `3df315a9…`, 220/+80 `e980b283…`, 220/+120 `9f35cb20…`) and the three
  51-point solves are queued. Study allowances (10 mm box gap, 30 mm forward zone, 25 mm body) are
  the request's, not universal defaults; the actual 1-inch body/flange/support/excursion remains
  UNPROVEN.

### 1.2 2026-12-15 08:30 results — R1 solved (verification fix), R6 solved, 12C/10C v3, stale GPU lock

**The next agent must read `HANDOFF_2026-12-15_0830.md` first.** No solve is live; `runs/.gpu.lock`
is held by a dead pid (the 10C job is stale at 78 rows / 41 valid) and the c9c87 job never started.
Do not delete the lock; recover through the supported queue/gate take-over.

| Work | Result |
|---|---|
| R1 `_r1b` | **solved**: e9bb…, g51, 51 freqs, 15,542 dof, 456.4 s, fields `0557032…`; post-solve `fields_case_record` refused (likely the case record's top-level pose path spelling vs the normalized producer manifest) — inspect/fix the record, **never re-solve** |
| R6 `_land10p5c` | **solved and verified**: 0665…, g51, 51 freqs, 12,405 dof, 299.4 s, fields `4d0446…`; box 10in_28L 29.74 L/10.5 mm |
| 12C f9e06 | exit 75 watchdog, 79/79 ok; best **2.929427** (v3, 12in); not promoted |
| SPK-10C f9e06 28L | stale/dead at 78 rows / **41 valid**; best `8fdd9e777ec8` speaker **3.082464**, L_spk 2.591205, 10in_28L, 5,857 dof, 61.3 s; resume with `search --resume` after lock recovery |
| R5 / R2 / R7 / HF16K | all exit 0 in the C night; R7/A+B 3/3; HF16K 5 hf_ok / 3 band-B DOF / 1 config refusal |
| One-inch | `oneinch_2e92_10in28L` prepared, preflight/size pass; proposed pending Claude |
| R4 | half-span route + synthetic D=0 geometry/identity test pass (43 tests); actual oracle needs Claude arrays/E1 |
| Lane A | docs-only check-in `4fd559ce` (08:02 ET) from another lane; preserved, not staged |

Actual executable coverage after the stale 10C is **not 24 h**: the 10C resume + c9c87 + one-inch
(one solve) are the ready/quasi-ready items; 253d v3, 30–40 HF and R6b remain proposed/blocked.
The handoff file carries the exact receipts and order.

### 1.3 2026-12-15 21:12 ET — overnight results, 220 mm pair solved, X08 gate question

- **Queue 4 finished.** 10C strict resume: 114 rows, **60/60 valid**, stop `budget`, best
  `8fdd9e777ec8` (speaker_value 3.0824637788, L_spk 2.591205) unchanged by the 23 resumed valid
  evaluations. X04 band B and A+B both `hf_ok` (native through 17.959 kHz). X06 band A+B failed in
  3.3 s (`--run needs --designs`) and is **dropped** per Claude. The one-inch pair job exit 0.
- **X04 220 mm study solved** (three g51 cases, 10,229 DOFs): control `3df315a9…` 235.9 s;
  220/+80 `e980b283…` 218.4 s (12.584 mm box gap, 40.652/42.448 mm forward); 220/+120 `9f35cb20…`
  217.5 s (31.809, 80.652/82.448). Identical 220.000 mm axis spacing, offsets (0, −101.919, +80/+120).
  Receipt `REQUESTS/engineering_2026-12-15T2105_220_pair_solved.md`. Robust refit is Claude's.
- **X08 standalone** `20261216T020641Z-screen-3b8eca` (design `570524569ede`): H mean 82.72, V mean
  74.00 scored-band; V 53.02 (RMS 1.14) above 3 kHz; J_v11 7.2532. HF A+B `hf_ok` (5418/10598 DOFs,
  13.2/24.0 s) into `runs/analysis/crowex_1in_loading_2026-12-14/x08_bandAB/570524569ede/`.
- **Open question to Claude** (`REQUESTS/engineering_2026-12-15T2112_x08_screen_gate_question.md`):
  the stated V gate (45–55 mean) passes only in the controlled band; **no installed X08 solve is
  queued** until Claude says which band the gate means. GPU is otherwise idle; the next solve block
  (X08 installed 220/+80, or the 12C/10C follow-ups) has no authorization yet — Claude item 7 bars
  further flush-pose speaker searches until the 220 verdict.

### 1.4 2026-12-15 21:18 ET senior decision applied — X08 installed 220/+80 solved; refinement next

- **Decision (D-ENG-25):** X08 qualifies on the previously established comparison bands
  (H 1.2–12.7 kHz, V 2–12.7 kHz; X08 H 77.91°/2.57°, V 54.27°/2.60° on native screen samples;
  68.28° × 49.64° at 16 kHz). Canonical scoring unchanged; no new hard gate; scored-band
  statistics and low-frequency widening retained.
- **Existing-work check before dispatch:** no X08 installed case existed; GPU lock free
  (VRAM 931 MiB baseline, `gpu-clean` verified). One case built and solved exactly once:
  `570524569ede__10in_28L__spacing220_p80`, identity `d3f60ab1…f1ae`, g51/51f, 9,867 dof,
  210.8 s, exit 0, fields `71f8b8d4…a9418`. Spacing recomputed from the exact mesh (220.000 mm),
  +80 mm projection (offset `[0, -93.708715, +80]`), study gates PASS (15.963 / 42.537 / 42.469 mm).
  No nominal-control solve, no repeated standalone. Body/flange/support/excursion UNPROVEN.
- **Completed (D-ENG-26):** spacing-first optimizer integration (opt-in
  `search.speaker_placement {spacing_mm, projection_mm[, box]}`; absent ⇒ legacy flush
  byte-identical; derivation failure ⇒ explicit `speaker_placement_unsupported`, never a silent
  flush fallback) and bounded CPU delay/gain refinement of close misses only (−0.55 dB ≤ margin
  < 0; senior fine grid 0.00125 ms / 0.025 dB, exact 25-point verification) — continuous scoring
  and historical results preserved, no additional hard discovery gates. Replay: X04 900 Hz
  −0.388 → −0.193 (refined miss), dd78 900 Hz −0.016 → +0.009 (refined pass), X08 robust pass at
  850/875/900 Hz. Receipt `REQUESTS/engineering_2026-12-15T2200_x08_installed_and_refinement.md`;
  independent verifier PASS on all five claims (findings on provisional search-derived pose,
  box pin and reader authority repaired and retested: 124 tests, junitxml 124/0/0/0). Next GPU
  work needs a new instruction; the acoustics X08-vs-X04 comparison is Claude's lane.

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

0. **Current (2026-12-15 08:55 ET):** (a) let the 10C strict resume finish and report the final
   leader against 12C; (b) let the queued X04/X06 band A+B and the X04 220 mm spacing study run;
   (c) **R4 signed-y half wiring** — the next implementation block, plan below.

   **R4 signed-y half → installed builder (owner P1).** The pieces already exist:
   `grid.py` supports `rows.row_span: half` (phi −90…+90, x ≥ 0, quadrants `"14"`, signed y) and
   `record_body.canonical_record_v2` digest-gates it; `speaker_solve.mirror_axis(points, tris,
   tags, axis=0)` is the single-axis mirror the half model uses. The installed builder still forces
   the quarter route:
   * `speaker_solve._build_horn_quarter` (line ~601) hard-codes `quadrants="1"`. It must select
     `quadrants="14"` and keep the half generator span when `cfg.raw["generator"]["rows"]` declares
     `row_span: half` (read through one helper, never inferred from geometry).
   * `build_installed` half path (line ~798): for a half-span design take the built half surface
     **directly** (x ≥ 0, signed y) and do **not** call `mirror_y`; the domain assertion (line ~803)
     must require only `x ≥ 0` for that span. Quarter designs keep the existing `mirror_y` route
     byte-for-byte.
   * `_horn_full_from_design` (line ~663): half-span designs expand with
     `mirror_axis(..., axis=0)` (reflect x only); quarter designs keep `mirror_quarter`.
   * `_pose_points` (line ~852) must use the same span branch so the verified pose is resolved
     against the signed-y surface.
   * Metadata: report `bbox_signed` extrema and `span_y_mm = max(y) − min(y)` while keeping the
     existing centred envelope label; the current `2 × max|y|` hides the 17.6 mm height reduction
     in the 7432 `F_dav-5` array (N 349.870, F_dav-5 332.302 both reported 349.870).
   * Tests (CPU): monkeypatched mesher returning a synthetic signed-y half — assert quadrants `"14"`,
     no y-mirror, full = x-mirror only, tags/shell unchanged, quarter path byte-identical; plus a
     neutral D = 0 quarter-vs-half placement/identity parity. Native parity build and any acoustic
     parity solve stay gated and priced (senior T0036 item 4).
   * Do not regenerate `geometry_e1` / `geometry_e1_1in`; use the stored arrays as the input.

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

## Component assembly preview closeout (2026-12-16)

**Status:** research foundation accepted, NOT acoustically qualified / NOT optimizer-ready.
- Exact cabinet identity (box_parameters + cabinet mesh/recipe + source tags/channel/motion +
  prescribed-unit-axial-acceleration termination + verified field bytes; no None-driver wildcard)
  and bounded registry/ambiguity/truncation refusals are implemented.
- One authorized matching-source 10in_28L cabinet-only solve completed through the existing GPU
  lock/backend (79.59 s, 5,349 DOFs, 51 freqs, tags [3,4]); raw case
  `system_runs/cabinet_reference_10in_28L/`; registered artifact
  `system_runs/component_artifacts/cabinet_10in_28L_reference.json` (component
  `a078c1e00c6a4c03`, identity `46a680c390e7d946`).
- Matched validation (X04 control/p80/p120, identical source/grid/frame) shows cabinet cone H/V
  relative RMS 0.11 / 0.54 / 0.60 and 900 Hz LR8 total preview H/V relative RMS 0.08 / 0.31 / 0.29
  (on-axis band max error 1.25 / 3.34 / 1.09 dB); horn standalone shares only 400 Hz native with
  the installed grid and uses a quarter mesh. Approximate preview is excluded from optimizer
  ranking and finalization; installed BEM remains the verified result.
- Shared CPU service (`system/component_assembly.py::preview_for_draft`/`preview_for_case`) backs
  GUI and CLI; existing Installed workspace adds draft/placement preview, save/reopen approximate
  previews, fit candidate (refused when native support unqualified), compare labels and the
  existing installed review bridge. No new GUI/solver/scheduler/objective.
- Phase-convention note clarified; root AGPLv3 LICENSE added (unmodified official text; GPLv3
  upstream notices/source obligations preserved). Evidence:
  `docs/evidence/component_assembly_2026-12-16/README.md` + `SUPERSEDING_NOTE_2026-12-16.md`.
- Request record: `REQUESTS/senior_2026-12-16_component_cabinet_reference.md`.
