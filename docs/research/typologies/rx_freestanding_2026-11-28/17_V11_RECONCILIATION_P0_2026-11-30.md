# 17 - V11 reconciliation and P0 common evidence ledger (2026-11-30, late)

Input: `scratch/HORNFAB_SENIOR_V11_RECONCILIATION_HANDOFF_2026-11-30.md` (senior, review-only, HEAD 02999343). Reconciled
against this folder's docs 13-16, ATH benchmark doc 11 and its live replication bank, the acoustic-integrity blueprint
(`docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md`) and the code. This doc supplements docs 13-16; it rewrites none of them.
Git and the shared living docs (ACTIVE_STATE, CONTINUITY, ISSUES, INDEX, CODE_MAP, score registry) belong to the parent
integrator; the requested edits are in section 7.

## 0. Ground rules applied

- **Canonical benchmark** = original Home700 V11 (`room_landscape_80x50_700_hf1440_v11cd`): H 60-90 from 700 Hz, V 40-60
  from 1000 Hz, 700 Hz loading, acoustic J, no size term. All cross-family acoustic comparisons use it.
- **Home400 A / B** = separate experimental product studies (400 x 340 x 250 box). They are reported as J_acoustic and,
  separately, size utilization/cost/J_total against their own box. Neither replaces V11; J is never ranked across briefs.
- No production scoring change, no new scorer version, no new score identity, no constraint change, no queue change,
  no GPU job started or stopped, no historical run/brief/config rewritten. CPU replay of stored solves only.

## 1. State check (22:35-23:00 EST)

| Item | Found | Handoff said |
|---|---|---|
| HEAD / branch | `02999343`, `hornfab-all-2026-11-18`, 9 ahead | same |
| Working tree | 195 status entries (72 modified, 123 untracked dirs/files) | 72 / 123 |
| GPU lock | live: `hornlab-search ath_benchmark M2` (pid 27452, 22:35), then `ath_benchmark stageB_screen` (pid 46212, 22:52) - another lane is executing P1 | "recheck, do not assume idle" |
| Search processes | none (`night_status.py`); nights 8/9 finished exit 0 at 21:49/21:56 | same |
| CPU lane lock | free; this work ran as plain CPU replay processes (4 workers), no BEM | - |

The P1 ATH lane has already produced M1 (archived Tritonia-M mesh, 914 dof, 40 freqs) and M2 (dense native 4 526 dof)
results: `reference/ath_benchmark_2026-11-30/replication_2026-12-01/abec/m{1,2}_comparison.json` (private, gitignored).
Quoted, **not re-verified here**: impedance RMS error 0.006 (M1 vs ABEC); H polar norm-10 deg RMS 0.71 dB, p95 0.91 dB,
max 9.9 dB over 400-16 kHz; M2-M1 H RMS 0.02 / 0.05 / 0.38 dB in 0.4-1 / 1-8 / 8-16 kHz; both vs ABEC 1.5 dB RMS in
8-16 kHz. So cross-solver agreement is good to 8 kHz and **unresolved above 8 kHz** (the lane attributes it to solver/
coarse-mesh sensitivity, not the mesher). P1 is that lane's; this pass did not touch it.

## 2. Reconciliation of the handoff against the repository

Status key: CONFIRMED (checked here with code/data), ADOPTED (owner/senior direction, nothing to check), CORRECTED
(earlier project text superseded; original left in place), OPEN.

| # | Handoff item | Evidence checked here | Status |
|---|---|---|---|
| 1 | Common-brief replay table (12 leaders x V11/A/B) and the 8 extra V11 replays | Ledger reproduces all 20 J values to 4 decimals (36 + 8 exact_complete replays), and all W x H x D values; dims of OSSE rollback `5987a94e99c0` and FAV-001 `4140768780f0` are genuinely unmeasured (no mesh metadata) and stay None | CONFIRMED |
| 2 | Early compact runs (home400B night1, s97, s98, xc01/02) scored on the parent 80x50 target | Ledger label parity (resolved config vs brief file) flags exactly these runs, see sec 4; their native J reproduces exactly under the 80x50 target (parity pass) | CONFIRMED; native J of those rows is 80x50-target identity |
| 3 | Central validation of resolved target/weights/objective/grid/driver | Added `--check-config` (sec 3); refuses s97, passes the fixed configs; legacy runs need a named exception | DONE (tool); wiring into the queue launcher = integrator (sec 7) |
| 4 | w08 is not "best loading" | Corrected compact replay under B: raw `load` y04 0.36, v02 0.68, v01 0.88, v07 0.91, w08 0.93, v06 0.95. w08 improves on y02 (1.13) but is not the lowest; lower-load rows pay size (y04 u 1.06, v02 u 1.07) | CONFIRMED; doc 16 "best loading yet" / earlier chat wording is CORRECTED |
| 5 | 1.6/ka is ~-3 dB, not -6 dB | `system.piston`: 2 asin(1.6/ka) lands at -2.95 dB; true -6 dB full widths: 10 in 143.9/104.8/78.7 deg and 12 in 104.8/82.6/63.8 deg at 1.0/1.2/1.5 kHz (ideal nominal diameter) | CONFIRMED; doc 13 l.197 and doc 14 l.102/194 ("12 in ~68 deg, 10 in ~84 deg at 1.2 kHz") are CORRECTED. The piston-DI-match argument for B does not hold; neither A nor B is justified by it. P4 system screen decides. |
| 6 | Reflection = plane-wave reference mismatch, report-only | `hornlab_search/metrics/reflection.py` (WP6 R0, 2026-11-27) already says so (proxy_only, no port-mode, no time localization); WP0 `tools/analysis/throat_loading_case.py` and WP1 `metrics/loading.py` exist | CONFIRMED; nothing new to build; doc 16 item 3 must reuse it |
| 7 | LW/SPDI 0.15-0.2 dB differences not perceptually proven; not a gate | doc 16 sec 5 put y02/z04 on "hold" on +0.15-0.2 dB LW roughness | CORRECTED: y02/z04 are not held on that basis alone; LW/SPDI stays report-only |
| 8 | Doc 15 O1 approximations; production v11 frozen | No change made; doc 15 is a proposal awaiting owner decision | ADOPTED |
| 9 | Udawalpola/Berggren is not a universal loading-vs-DI theorem | doc 16 L1 wording "genuine trade-off front" | CORRECTED to: an optimization result for their horn/objective; supports reporting loading and directivity separately, nothing more |
| 10 | <=340 mm horn length is application-specific | doc 16 L3 cites Newell & Holland (IOA 1990) and Holland/Fahy/Newell for monitors; handoff cites AES 7915 (1996) | ADOPTED with refinement: studio-monitor recommendation, not a universal maximum; measure reflection strength/delay instead. Exact source of the 340 mm figure not re-read in full here (OPEN, low priority) |
| 11 | "Juergens" not resolved to a source | Not found in repo text either | OPEN; no attribution made |
| 12 | Acoustic-integrity blueprint WP0-WP2 before new reflection work | Modules from 2026-11-27 exist (above); WP2 driver registry `hornlab_search/driver/` exists | CONFIRMED; no duplication |
| 13 | P1 ATH reference validation first among GPU work | Being executed by another lane (sec 1) | ADOPTED; not duplicated |

## 3. What P0 built (CPU, additive)

- `tools/analysis/v11_evidence_ledger.py` (new): one row per stored v11 physical solve with native identity (brief,
  version, registry id, stored J, label parity), physical-compatibility check against the canonical brief's setup (driver
  18 mm / 2 deg, source cap, mounting, observation distance/angles/balloon, source motion; reference = brief driver + modal
  setup of the canonical-native runs, recorded in `meta.json`), fidelity (screen/verify tier, frequency count + grid
  digest, EPW, rear factor, quadrants, symmetry, backend, triangles), canonical replay with exact score parity where the
  resolved target is canonical, A/B J_acoustic + size cost + J_total against their own box, W/H/D with source label,
  per-brief corridor features, all metric components, physical-solve dedup (`also_in` lists cache re-uses) and evidence
  grade E1-E4. Incompatible rows are kept with the differing fields and are not replayed.
- `--check-config PATH [--legacy-exception REASON]`: launch-time label parity check, exit 1 on mismatch.
- `tools/analysis/compact_replay.py` corrected through the shared helpers: brief's own V/H corridor (`v_onset_hz`,
  `v_corridor`; fixed 50-70 key no longer written), declared symmetry first (`size_source`), missing dims stay None,
  physical-id dedup, driver/physical incompatibility kept as rows with a reason, `stored_J_native` replaces the misleading
  `stored_J_80x50` key. `compact_ab_compare.py` reads the new key and falls back to the old one for older outputs.
- `tests/test_v11_evidence_ledger.py`: 16 offline tests (dims never zero, declared symmetry beats heuristic, corridor per
  brief, label-parity bug case, launch check on the real s97 vs fixed config, physical dedup, grades, phys diff).

## 4. P0 results

Full run 23:21-23:51 EST, 4 CPU workers, 1 804 s, 0 worker errors: 514 v11 run configs -> 10 883 design rows -> 10 856
after physical dedup. Tables: [`docs/evidence/v11_common_ledger_2026-11-30/summary.md`](../../../evidence/v11_common_ledger_2026-11-30/summary.md)
(all views, per tier/grid group), [`leaders.md`](../../../evidence/v11_common_ledger_2026-11-30/leaders.md) (every stored
solve of the 20 handoff designs), `meta.json` (brief SHA-256s, reference physical setup). Full ledger: gitignored
`runs/ledgers/v11_common_2026-11-30/ledger.jsonl`.

**Accounting.** 8 318 compatible and replayed (8 255 screen 18-freq, 63 verify 29-freq); 839 physically incompatible,
kept, not replayed (753 with a 25.4 mm exit, 84 with a 9 deg exit, 2 others); 1 677 designs with no stored response
(refused/failed); 22 unloadable configs (study configs, not search configs). Grades: E1 55, E2 6 002, E3 2 261,
E4 2 516. Dimensions: 6 479 from declared mesh symmetry, 1 839 missing (kept None), 0 from the bbox heuristic.

**Score parity.** Where the run's resolved target, weights and objective block are the canonical ones, replay equals the
stored J in 3 566 / 3 566 rows (relative tolerance 1e-9). 4 422 rows have a different target; 330 share the target but not
the objective block (the Klangfilm cohort below), so parity is not defined for them.

**Label parity / corrected cohorts.**

| cohort | runs | rows | what was scored | status |
|---|---|---:|---|---|
| home400B night1 desc1-4 + 16 Sobol k00-k18, CMA s97, s98, xc01, xc02 (2026-11-30) | 24 | 114 | parent 80x50 / V 40-60 from 1 kHz target under the home400B label | known (doc 13 sec 10); ledger reproduces exactly that list |
| **Klangfilm r1-r6 + `klangfilm_core_beak_cohort` (`examples/typologies/cd_explore_2026-11-25/klangfilm_*`, 2026-11-26)** | 7 | 355 | top-level target f0 700 Hz with the 900 Hz open115 CD block, under the `..._900_hf1440_v11cd_open115` label (inline brief says 900) | **NEW**, same writer-bug class; native J is a hybrid identity; `--check-config` refuses these configs |
| `lame_src10_2026_11_24` verify | 1 | 1 | driver block differs from its brief file | single row; looks like a deliberate source-variant run - inspect |
| `photo_comparison_crowe_2in_half15_xo900_v11` | 1 | 1 | brief name has no brief file | unresolvable label |

The other `cd_explore_2026-11-25` configs (iwar/lcl beak, osse_morph, ...) pass.

**Mesh tier is a visible J effect.** The same design hash solved at different tiers: mrnp01 `34c1edbce8ec` 3.9070 at
EPW8 vs 3.8971 at EPW12; FAV-010 control `156146b3da90` 4.0730 (EPW8) vs 4.0691 (EPW12); s98 `0af34bfddc64` 5.6492
(EPW8) vs 5.6346 (EPW12); FAV-001 `4140768780f0` 4.9965 (EPW6) vs 4.9338 (EPW8, rear 1.5); OSSE ext throat
`e85cdd7c61f6` 3.2940 screen vs 3.3406 verify (29 freqs). Over 64 hashes with more than one physical solve the spread is
median 1e-6 (re-solves at one tier), p90 0.074, max 0.21 J. **The handoff's table mixes tiers:** mrnp01 is quoted at
EPW12 (3.8971) beside q10/q03/FAV-010 at EPW8; like-for-like EPW8 mrnp01 is 3.9070 (q03 gap 0.017, not 0.007).

**Canonical V11 (acoustic J, size-free), screen 18-freq top:** the OSSE extended-throat family (`home_ext_throat_v11_open`,
EPW6) holds the first 8 places (3.097-3.261, all 577-749 mm wide), then OSSE morph 3.286, OSSE rollback 3.308. R-OSSE q10
3.711 (EPW8) is the best R-OSSE/RX design. Verify 29-freq top: OSSE ext throat `e85cdd7c61f6` 3.341, OSSE fold 3.615, OSSE
morph 3.665. Tiers and grids are not mixed in the published tables.

**Home400 A / B product view (J_total, screen, dims known):** both briefs give the same top-10 order: w08 (A 5.434 / B
5.448, u 1.013), v04 (5.460 / 5.473, u 1.000), v06 (5.463 / 5.477), v07, w02, v03 (5.555 / 5.568, u 0.972, only one
inside the box with margin), y02, y09, w03, y01. All ten are `sculpted_rosse_dir_v2p` from tonight's rd2c campaign; 1 552
compatible rows are inside the 1.10x ceiling, 468 inside the box itself. The A-vs-B choice does not reorder these
candidates; it changes the target they are optimized toward, which only the system screen (P4) can judge.

## 5. Deviations from the handoff

1. **Physical dedup is by replay `physical_id`, which treats every re-solve as a new physical solve** (it hashes the raw
   response arrays). Re-solves of the same design at the same mesh tier agree to ~1e-6 J, so they are listed as separate
   rows rather than merged; merging them would need a tolerance rule the handoff did not specify. Rows that are true cache
   re-uses do merge (`also_in`).
2. **Incompatible physical setups are recorded, not replayed.** The handoff asked to retain incompatible rows with a
   reason; it did not say whether to score them. Scoring a 1-inch (25.4 mm) or 9-deg-exit source under the 18 mm / 2 deg
   canonical brief would create exactly the cross-physics comparison P0 is meant to stop.
3. **Verify-tier rows: none qualify as E1.** All compatible replayed rows are screen-grid solves (18 freqs) except 63
   older 29-frequency verify solves; the 4-16 kHz / convergence evidence the handoff wants for finalists (P2) does not
   exist in stored data for q10, v04, v03 or w08.
4. **`compact_replay` was corrected in place** (handoff: "correct compact_replay") rather than replaced; its output keys
   changed (`v_onset_hz`, `stored_J_native`), and `compact_ab_compare` reads both old and new keys.
5. **The launch check is a CLI, not wired into the queue runner.** Wiring it into `hornlab-night-queue` / the queue
   launcher touches another lane's code; requested from the integrator (sec 7).

## 6. Unresolved issues and residual uncertainty

- **Screen J ties.** Same-hash EPW6/8/12 differences (sec 4) are 0.004-0.063 J, larger than several leader gaps (q03 vs
  mrnp01 0.007; q03 vs q02 0.011). No registered tie floor exists for the canonical identity (`floor_j: null` in
  `examples/score_identities.yaml`). Rankings inside ~0.07 J are unresolved until P2 converged checks.
- **Klangfilm cohort identity (new).** Native J of the seven 2026-11-26 Klangfilm runs is a hybrid identity (700 Hz
  target + 900 Hz CD block) under a 900 open115 label. Their stored responses are fine and the ledger's canonical replay
  of them is valid; any doc or favourite that quoted their native J as "900 open115" needs that label. Not audited here:
  which downstream docs quote those values (grep `klangfilm_r` in docs/evidence/cd_bo_cohort_2026-11-25/).
- **Missing dims** for 1 839 replayed rows (mostly pre-2026-11-21 runs without `mesh_meta.result`): no size cost, no
  J_total, no fit claim for them.
- **22 run configs could not be loaded** (sculpt-relief/convergence study configs are not search configs, 7 lack
  `search`); kept as `config_unloadable` rows.
- **Above 8 kHz** nothing in this ledger says anything (band 350-8000 Hz). The ATH M1/M2 cross-solver disagreement above
  8 kHz (sec 1) is the current state of HF validation.
- **Literature items** 10 and 11 in sec 2 stay open; no full-text reading was done in this pass.
- **Doc 16's "compact loading" priority** (item 1 of its next round) rests partly on the w08 "best loading" reading
  (corrected, sec 2 #4). The broader point (compact gap is mostly `load`) still stands on the ledger's load terms.

## 7. For the parent integrator

This lane's files (all new/untracked except as noted); no `git add -A`:

| Path | Kind |
|---|---|
| `tools/analysis/v11_evidence_ledger.py` | new tool |
| `tests/test_v11_evidence_ledger.py` | new tests (16, offline) |
| `tools/analysis/compact_replay.py`, `tools/analysis/compact_ab_compare.py` | corrected (both already untracked from the RX lane) |
| `docs/evidence/v11_common_ledger_2026-11-30/{summary.md,meta.json,leaders.md}` | small committed tables |
| `docs/research/typologies/rx_freestanding_2026-11-28/17_V11_RECONCILIATION_P0_2026-11-30.md` | this doc |
| `runs/ledgers/v11_common_2026-11-30/ledger.jsonl` (~36 MB) | gitignored, regenerate with the command in the tool docstring |

Requested shared-doc edits (integrator-owned; not made here):

1. INDEX: lines for doc 17, the evidence folder and `v11_evidence_ledger.py`; CODE_MAP: the tool.
2. ACTIVE_STATE: P0 ledger done; GPU lane held by the ATH benchmark lane (P1) at 22:35-23:xx; queue table stale.
3. CONTINUITY: dated entry (P0 ledger, Klangfilm cohort, piston correction, w08 loading correction).
4. ISSUES: new item "inline-brief target mismatch, second cohort (cd_explore Klangfilm r1-r6 + core_beak, 2026-11-26)";
   new item "wire `v11_evidence_ledger --check-config` into the queue launcher (refuse unless --legacy-exception)".
5. `tests/test_inline_brief_target_consistency.py`: add `examples/typologies/cd_explore_2026-11-25` to `CHECKED` with
   the `klangfilm_*` configs as recorded known mismatches (owner of that test decides).
6. Docs 13 / 14 / 16: append a one-line pointer to doc 17 for the corrected items (piston widths, w08 loading, LW/SPDI
   hold); do not rewrite them.
7. Validation commands and outputs are in sec 8.

## 8. Acceptance (next milestone, handoff sec 6)

| Criterion | Result |
|---|---|
| One common V11 evidence ledger and A/B product view, verified source/mesh/brief identity | **MET for P0**: ledger + summary + leaders; physical setup checked per run; label parity per run; 3 566/3 566 parity; tiers/grids separated |
| Score parity for same target verified; mismatch flagged at launch; corrected early cohorts logged | **MET** (sec 4); launch check exists as CLI, wiring requested (sec 7) |
| Complete ATH cross-solver reference validation | **IN PROGRESS by the P1 lane** (M1, M2 done; Stage-B screen running at 22:52); not this pass |
| Compact/large EPW + HF checks (q10, v04, optional v03) | **NOT STARTED** - needs GPU authorization and the lock; no stored 4-16 kHz data exists for them |
| Controlled mrnp01 H-only geometry study (P3) | **NOT STARTED** (depends on P2) |
| System crossover trade study (P4) | **NOT STARTED**; piston arithmetic corrected (sec 2 #5) so the study starts from correct numbers |
| No hidden scoring or size edits | **MET**: production scorer, briefs, registry, size policy, queues untouched |

Validation run in the canonical checkout (thread caps set):

```
.venv\Scripts\python.exe -m pytest tests/test_v11_evidence_ledger.py tests/test_inline_brief_target_consistency.py -q -p no:cacheprovider
-> 61 passed
.venv\Scripts\python.exe -B -m tools.analysis.v11_evidence_ledger --check-config examples/typologies/directivity_rosse_v2_2026-11-30/home400B/rd2c_B_cma_s97.yaml
-> {"status": "mismatch", "keys": ["target"]} REFUSE ... exit 1
.venv\Scripts\python.exe -B -m tools.analysis.v11_evidence_ledger --check-config examples/typologies/directivity_rosse_v2_2026-11-30/home400B_xfer_fixed/rd2c_B_y00_control.yaml
-> {"status": "match"} exit 0
.venv\Scripts\python.exe -B -m tools.analysis.v11_evidence_ledger --out runs/ledgers/v11_common_2026-11-30 --summary docs/evidence/v11_common_ledger_2026-11-30 --workers 4
-> {"n_configs": 514, "n_rows_raw": 10883, "n_rows_dedup": 10856, "seconds": 1804, "worker_errors": 0}
.venv\Scripts\python.exe -B -m tools.analysis.compact_replay --brief examples/briefs/cd_v11_2026-11-20/room_landscape_80x60_700_hf1440_v11cd_home400B_2026-11-30.yaml --out <tmp> --source-brief room_landscape_80x60_700_hf1440_v11cd_home400B
-> n_ok 139 / 139, size_source declared_symmetry 139; v02 5.136, v01 5.288, w08 5.384 (= handoff B J_ac)
```

Not claimed: that all historic physical solves are independently audited beyond replay parity, that any literature was
read in full, or that any new acoustic simulation was executed by this pass.

## 9. Next, dependency-ordered (no GPU started by this pass)

1. Integrator: lane partition + sec 7 doc edits; wire `--check-config` into queue admission.
2. P1 continues in its own lane; when the lock frees, nothing from this pass is queued.
3. P2 (needs owner GPU authorization): EPW8 vs EPW12 + 4-16 kHz ladder for q10 and v04 (v03 optional) via the existing
   fidelity check / `dt_hf_export`, with predeclared grids; reuse the stored EPW12 controls (FAV-010, mrnp01, s98).
4. P3 after P2; P4 system screen on CPU can start any time from stored complex responses (`hornlab_search/system/`),
   using Sd-based radii and the corrected piston numbers.
