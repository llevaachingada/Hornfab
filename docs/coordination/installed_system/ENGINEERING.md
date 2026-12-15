# ENGINEERING lane status (parent orchestrator)

Owned and exclusively maintained by the engineering/integration lead. Other lanes: `ACOUSTICS.md`
(Claude), `COMPONENTS.md` (component implementation lead). Requests/replies are immutable files under
`REQUESTS/`; this file and `DECISIONS.md` are the durable engineering record.

**State: ACTIVE — sole engineering, integration, Git and campaign orchestrator (owner confirmation 2026-12-14 21:5x ET)**
**Last updated:** 2026-12-14 22:00 ET

## 1. Live state

| Item | Value |
|---|---|
| Checkout | `C:/Users/hunte/Hrns/hornlab-search` (canonical; no development worktree) |
| Branch | `task/rev55-sci-2026-12-11` |
| HEAD before this integration | `3dd0879e` (`docs(components): record 1e79ffcc …`), in sync with origin |
| Interpreter | production `.venv/Scripts/python.exe`; Bayesian env `oc-wt/bo-study/bayes-venv` by absolute path only |
| GPU lock | `runs/.gpu.lock` held by PID 6472, Queue 2 job `spk12l_0523_s1` since 20:49:56 ET (60-budget screen, rev6d). Queue controller PIDs 23216/33100. **Not mine to stop.** |

**Concurrent sessions.** Claude (acoustics) is actively writing `docs/evidence/reference_speaker_2026-12-14/`
and `docs/evidence/crowex_1in_system_2026-12-14/`; Components has committed and is now producing
compression-driver measurement research. The previous engineering orchestrator resumed briefly,
committed the components handoff (`1e79ffcc`, `3dd0879e`) and stopped permanently. I am the sole
engineering owner from that point.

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

## 4. Requests and decisions at this update

| Item | Disposition |
|---|---|
| Components R1 (extension root) | ACCEPTED (D-ENG-01); handoff integrated (D-ENG-07) |
| Components R2 (compact bands, 80 Hz) | ACCEPTED AS EXPLORATORY (D-ENG-02); acoustic handoff confirmed |
| Components §5 PRV air-load convention | keep published Mmd + declared caveat (D-ENG-07) |
| Acoustics R1 (posed 7432 solve) | ACCEPTED, conditional (D-ENG-03), queued behind Queue 2 |
| Acoustics R2 (Stage A) | ACCEPTED IN PRINCIPLE, own gate + runtime, queued (D-ENG-09) |
| Acoustics R3.1 (4-case cohort) | RUN by engineering — see `docs/evidence/cohort_closure_2026-12-14/` |
| Acoustics R3.2 (support gate) | v2 delivered; Claude re-runs section 3.1 (D-ENG-06) |
| Acoustics R5 (source 2×2) | ACCEPTED, after R1 (D-ENG-09) |
| Acoustics R6 (compact 10-inch box) | ACCEPTED IN PRINCIPLE, after R1; software change required |
| Acoustics R4 (half-span route) | ACCEPTED, deferred behind R1/R5 (software) |
| Acoustics R7 (portfolio HF pass) | ACCEPTED, after R5 (≈3–4 GPU min) |
| Acoustics R8 (size-diverse campaign) | PROPOSAL — engineering prices it; no launch without owner scope |
| Owner 2026-12-14 wobble-screening amendment | documentation committed; no code cutoff introduced |

## 5. Next executable steps, in priority order

1. Commit the repaired installed slice + coordination/evidence/docs (CONTINUITY/ISSUES included).
2. Freeze runtime `rev6e` from that commit (worktree + `.venv`/`runs`/`system_runs`/`cache`/`dataset`
   junctions), prove the import resolves to rev6e, dry-run the post-queue night (R1 → R5 → R2 → R7).
3. R1: CPU dry build + Claude's clearance/cone-zone checks on the exact posed assembly, then one GPU
   solve when the queue releases, then publish case paths/hashes/identity.
4. R3.1 + R3.2 receipts to Claude; R7 after R5.
5. GUI: installed-session **read API is live** (`gui/data_installed.py` +
   `/api/hw/installed-{selection,case,compare}`, 8 backend tests green); the wizard panel that
   consumes it is the next UI step. Isolated server verification; no restart of the owner's 8765
   server without authorization.
6. Compact installed-box route (R6) and the size-diverse pricing (R8) on CPU while the GPU queue runs.
7. Audit discovery/shortlist/UI filters for inherited 3° wobble cutoffs (owner amendment).

## 6. Outstanding authorization

- GPU time: Queue 2 (running) → R1 (~8 min) → R5 (~3.3 min) → R2 Stage A (≤15 min) → R7 (~4 min) →
  R6 (~8 min). Owner-approved priorities; no new ceiling invented.
- Promotion of an extension driver record into `drivers/catalog/` — not requested, refused as default.
- GUI restart on 8765, fabrication/measurement claims, objective or fitness promotion — not authorized.
- A size-diverse campaign launch (R8) — needs a priced plan and owner scope.

## Restart instructions

Read this file, `DECISIONS.md`, the governing plan
`docs/plan/HORNFAB_INSTALLED_SYSTEM_READINESS_AND_GEOMETRY_2026-12-14.md` (Owner priority), then
`git status -sb`, `git log --oneline -5`, `.venv\Scripts\python.exe tools/night_status.py`,
`nvidia-smi`, and the newest files under `REQUESTS/`. Never trust a count above without re-running it.
