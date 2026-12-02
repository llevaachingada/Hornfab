# 19 - Handoff: compact R-OSSE v2p mechanisms - what each geometric element does, where it sits, what we learned (2026-12-01)

**Start here if you are continuing the compact home-horn work.** Self-contained; supersedes nothing (docs 13-18 stay as the
dated record). Read with: doc 17 (P0 ledger, P2 convergence), doc 18 (night + morning addendum), evidence folders linked
below, family card `docs/knowledge/typologies/sculpted_rosse_crowe.md` (last section). Nothing here is committed; the
integrator owns git and shared docs (see sec 10).

## 1. Owner goal and rules in force

- **Product:** 80 deg H x 50 deg V home hi-fi horn, 3D printed (split into parts), in the **research-B box 400 x 340 x 250 mm**
  (W x H x D), HF1440-class 36 mm round exit, two-way with a 10-12 in woofer below.
- **Platform:** v04 is the primary development body; v07 is the comparative control. Both are `sculpted_rosse_dir_v2p`
  (FAV-010 lineage, R-OSSE with per-plane rolled lip).
- **Owner rules (2026-12-01):** no GPU on horns without a design/research basis (the OSSE fold/morph/twinray/petal cohorts were
  rejected: wrong-way ridges, oversize, no roll-over, not set up for 80x50); research before solves; do not let the optimizer
  buy directivity metrics with horn size; do not change production scoring weights; do not resume the paused legacy BO queue;
  preserve finalists and add new mechanisms as separate versioned families; small controlled studies before optimization.
- **Planned sequence (owner):** (1) fix the low-midrange dip, (2) ATH-inspired throat extension for loading, (3) combined
  optimization of validated mechanisms, (4) metric-aware BoTorch on the new physical parameters, (5) full-resolution
  verification, real driver measurement, woofer integration, printing.

## 2. Scoring identity to use

`examples/briefs/cd_v11_2026-11-20/room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml` (pass with `--brief`): copy of
home400A with only the coverage encoding changed - H corridor 75-85 from 900 Hz, V 45-55 from 1.5 kHz (Keele limits for a
400 x 340 mouth), strict constancy tol 0.25, cov_profile weight 2; box 400x340x250 size5 soft cost, 1.10x ceiling (owner
exception string in the night files). Why: the V11 corridor (H 60-90) is free inside and cheap below, so CMA traded H
coverage for DI-slope gains (fold run `runs/20261201T055647Z-screen-34a6eb`: H 70-75 -> 53-66 deg while V11 J improved).
Replay-validated (fold "best" 19.20 vs start 10.75 under the new brief). New score identity: never rank against V11/A/B J.
The size-penalty-free canonical V11 ledger (doc 17) stays the cross-family benchmark.

## 3. Geometry map of the platform (H meridian unless stated; z = axial distance from the 36 mm exit, mm)

Measured from the resolved grids of v04 + waist and v07 + waist (identical to 1 mm):

| region | z (mm) | H radius / wall angle | notes |
|---|---|---|---|
| source collar | 0-~14 | r 18 -> 18.6, ~2 deg | round, exact to the driver exit; first 3 meridian samples at z 0 / <=8.8 / <=13.2 mm |
| throat waist (finalist overlay) | 14-50 (min at 22) | r held at ~17.5 -> back to parent by ~50-65 | v04 parent alone opens to r 30 by z 40 |
| H mid-body | ~55-120 | r 36 -> 92 (z 50 -> 110); wall 33 -> 51 deg | "conical-ish" body; tested in sec 5 |
| rollback onset (pre-apex) | ~115-145 | wall 54 (120) -> 58 (130) -> 66 (140) deg | R-OSSE steepening into the lip = the built-in mouth flare |
| H lip apex | 146.8 (v04) / 145.6 (v07) | wall ~87 deg, r 164 | then the rolled return (protected in all mechanisms) |
| 22.5 deg meridian apex | ~179 | | |
| 45 deg / V meridian apex | 242 / 220 (v04) | V wall 14 (50) -> 46 deg (200) | V and diagonal never modified by any overlay so far |

Mouth: v04 370.6 x 330.0 mm, depth 250 (u = 1.000 vs box); v07 370.6 x 344.3 x 256 (u = 1.023). Width headroom to the box:
29 mm on both.

## 4. Mechanisms tested and what each controls

### 4.1 v2p body knobs (13: W, H, H/V/D opening angles, exponent, k, q, tmax, per-plane apex radius/shift)
- CMA under brief B (nights 1-9, doc 13/14) found v04/v07/v03; CMA under the new 80x50 brief from v07 (sigma 0.08, 30 valid,
  `runs/20261201T061614Z-screen-b6d293`): **no improvement** - the body is locally optimal for the remaining defects.
- Earlier (doc 13): angle_h moved the 1.4-1.8 kHz H dip a little; an earlier H rollback (apex shift, the FAV-010 waistband
  fix) did NOT transfer to the compact body (xc01 worse).

### 4.2 H-only throat waist - `sculpted_rosse_dir_v2p_throat_v1` (new; kernel `_directional_throat_v1`)
- Controls the **4-10 kHz horizontal** width. Effect grows with the cut below the parent H radius x span.
- Strong (waist z 30-35, span to 75, cut 6-10.5 mm): overshoot to 90-98 deg at 4-5 kHz; deepest (r13) adds H/V side lobes and
  a 1.3 dB on-axis notch (neck-mode signature). Rejected.
- **Gentle finalist: knots 14 / 22 / 50 mm, r 17.5 (cut ~2.3 mm)**: H 6.3 / 8 / 10 kHz 70 / 71 / 55 -> **81 / 81 / 60**, no
  overshoot, no notch (0.07 dB), V unchanged, DI slope 1.62 -> 1.21. z20/end40 lifts only 8 kHz; z >= 24 or end 60 overshoot.
- **Does not fix 12-16 kHz** (H ~50 / 39 deg at 12.7 / 16 kHz for every arm; deep waists trade it for lobes).
- Constraint: the waist must start after the 3rd meridian sample (>= 14 mm) or the outer shell source ring moves (guard).
- Evidence `docs/evidence/v04_hthroat_2026-12-01/`; 12 tests `tests/test_v2p_throat_family.py`.

### 4.3 H mid-body wall-angle mode - `sculpted_rosse_dir_v2p_midbody_v1` (new)
- C2 (1-t^2)^3 zero-net radial bulge in the H half (cos(2 phi)^3 to 0 at 45 deg; V/diagonal bit-exact; mouth fixed); knobs
  signed peak H wall-angle change (cos^2-corrected so the knob is the realised angle), centre, span; recipe
  `apex_margin_mm` (10-40, default 20). Negative = shallower first, steeper later (Keele/back-load direction).
- **Result (9 dense-grid screens, both bodies): does NOT move the 1.26-1.6 kHz dip core (65-68 deg)** for either window
  (60-120 or 80-130 mm), either sign, up to 12 deg. It **does** widen the 1.7-2.25 kHz flank (+5..+7 deg) - so it narrows the
  dip from above - at a cost of 3-4 kHz H (to 65 deg at 4 kHz, -12 deg) and V drift with the late window (4-6 deg).
- Evidence `docs/evidence/midbody_2026-12-01/` (README table, RESEARCH_NOTE); 12 tests `tests/test_v2p_midbody_family.py`.

### 4.4 Rear-shell mesh coarsening (owner idea) - adopted as lineage default
- `mesh.rear_res_factor: 4.0` vs 1.5 at the same EPW (q10, v04): acoustics change ~1 % of the frozen tolerances, q10 EPW12
  solve -31 %. Default for every config this lineage writes; global code default unchanged (other families uncalibrated).

## 5. What the data says about the remaining defects

| defect | where | status | evidence-based next lever |
|---|---|---|---|
| H dip core 65-68 deg | 1.26-1.6 kHz (min 1.50 kHz), broad ~1/2 octave | open | **mouth size** (Keele: 25 400 / (80 x 0.371 m) = 856 Hz control limit; dip at 1.6x = classic waistband) -> try width 371 -> ~400 mm (in box; Keele ~7 % lower); and/or the **H rolled termination** itself (rollback onset/apex radius = R-OSSE's mouth flare; untouched so far) |
| H flank 70-73 deg | 1.7-2.1 kHz | fixable | mid-body mode, negative sign, but costs 3-4 kHz H |
| 6-10 kHz H droop | 6.3-10 kHz | **fixed** | gentle throat waist (z22/e50/r17.5) |
| 12-16 kHz narrowing | H ~40 deg at 16 kHz | not horn-fixable here | source model: HF1440 2 deg exit angle is an assumption (KB:455), BEM source is an ideal piston; JBL US6059069 ties the top-end limit to the phase-plug coupling. Needs real driver exit data / a driver-specific source / 1-in exit |
| loading (load term ~0.93) | < 1 kHz | open | owner step 2: ATH-inspired throat extension (reuse ATH s1/s2 mechanism work + native OSSE knobs; doc 17 P3) |
| DI slope | broadband | improved by the waist (1.62 -> 1.21) | |

Mechanism interaction learned: the throat waist acts above ~4 kHz and leaves 0.7-2.5 kHz untouched; the mid-body mode acts
1.7-4 kHz; neither reaches 1.26-1.6 kHz. Their windows do not overlap axially (waist <= 50-65 mm, mid-body >= 55-60 mm), so
they compose cleanly.

## 6. Finalists (keep frozen; use as parents)

| finalist | design | run | J (80x50 H-prio) | H 2.3 -> 8 kHz | H 6.3 / 8 / 10 kHz | size |
|---|---|---|---:|---|---|---|
| **v04 + waist** (primary) | `fe4c45e1dbcc` | `runs/20261201T065511Z-screen-89f7e9` (HF: `..070243Z-screen-227625`) | 6.249 | 75-81 flat | 81 / 81 / 60 | 371 x 330 x 250 (u 1.000) |
| v07 + waist (control) | `6bb9fa649900` | `runs/20261201T070202Z-screen-8ff202` (HF: `..070642Z-screen-1d17da`) | 5.878 | 75-79 flat | 81 / 80 / 60 | 371 x 344 x 256 (u 1.023) |

Dense-grid neutral references (rear 4, 1/12-oct 300-8000 Hz): v04 `runs/20261201T130431Z-screen-504594`, v07
`runs/20261201T134025Z-screen-e3d454` - compare any new mechanism against these on the same grid.
Converged-mesh status: v04/v03 EPW8 = EPW12 (8 kHz) and EPW6 = EPW8 (16 kHz) all frozen criteria PASS (P2); the waist arms
were checked at EPW8 to 16 kHz.

## 7. Woofer integration (system lane, `hornlab_search.system` pilot; report-only)

Crossover-band behaviour is identical with/without the waist. Half-angle -6 dB (horn balloon vs Sd piston): 10PR300/320 pass
LF (F3 <= 55 Hz) in 35 L but have no -6 dB point at 0.7-1 kHz and 62 deg at 1.3 kHz vs horn 35.5 deg; 12PR300/320 need 115 L,
68 / 45 deg at 1.0 / 1.3 kHz vs horn 42.5 / 35.5 deg. Only ~1.3 kHz with a 12 in is directivity-matched. Corrected piston
arithmetic: 1.6/ka is the -3 dB point, not -6 dB (doc 17). Evidence `docs/evidence/v11_horn_woofer_2026-12-01/`.

## 8. Process lessons (do these)

1. Pick parents by **geometry + research basis + owner intent**, never by lowest J alone; render/section-plot before GPU.
2. Encode the owner's priority in the brief (tight corridor + constancy) and **replay-validate** before using it.
3. One mechanism = one versioned family with neutral bitwise parity, protected-region asserts, tests, and a section plot.
4. Use a **dense 1/12-octave grid** around any narrow-band defect; always solve a neutral control on the same grid/mesh.
5. Research the region first (Keele, Manta-Ray, Kolbrek/Geddes, local rolled-CD precedent
   `ROLLED_CD_WALL_ANGLE_RESEARCH_2026-11-20.md`); the local precedent predicted both the sign and the 3-4 kHz cost.
6. Size studies to the question: 4-9 cheap screens answer "does this lever move this band"; no broad CMA until 2-3
   mechanisms are individually validated (owner).
7. Queue mechanics: never use a private `--runs-dir` (it relocates the GPU lock and allowed 1-2 min overlaps with another lane);
   set `HORNLAB_GPU_LOCK: refuse` in every job env; live night files can be edited for unstarted jobs; a finished night does
   not pick up appended jobs (make a new night file).
8. Code edits to a family module change its digest and orphan recipes solved with the old code (C1/M1 here) - add fields
   before solving, or version.

## 9. State at handoff (2026-12-01 ~09:55 EST)

- GPU idle; no Julia hosts; all of today's nights finished (p2, cma_horns, hthroat_verify, midbody_stage1, midbody_v07).
- **`runs/nights/metric_bo_release_2026-12-01` is PAUSED** (runner idle, PAUSE file) - another agent's metric-BO packages on the
  rejected OSSE families. Owner: do not resume; cancel or retarget is the owner's call. The BO release watcher was stopped.
- Rejected work kept as record only: `examples/typologies/cma_bo_feed_2026-12-01/` (OSSE arms), `cma_probes_2026-12-01/`.

## 10. Files (all uncommitted; integrator to partition - no `git add -A`)

New code: `hornlab_search/design/generators/sculpted_rosse_dir_v2p_throat_family.py`,
`.../sculpted_rosse_dir_v2p_midbody_family.py`, `tools/analysis/v11_evidence_ledger.py`; modified:
`family_registry.py` (`_added()` append x2), `tools/analysis/compact_replay.py`, `compact_ab_compare.py`,
`tests/test_family_registry_and_directional_throat.py` (pinned lists appended). Tests: `tests/test_v2p_throat_family.py`,
`tests/test_v2p_midbody_family.py`, `tests/test_v11_evidence_ledger.py` (all pass with the registry/grid/catalog suites).
Brief: `room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml`. Configs: `examples/typologies/{v04_hthroat,midbody,
cma_bo_feed,cma_probes}_2026-12-01/`. Evidence: `docs/evidence/{v11_common_ledger_2026-11-30, p2_v11_finalists,
v04_hthroat, midbody, v11_horn_woofer, cma_bo_feed}_2026-12-01/`. Docs: RX 17, 18, 19 (this), family card section.
Shared-doc edits still owed by the integrator: INDEX, CODE_MAP, ACTIVE_STATE, CONTINUITY, ISSUES, score-identity registry
(new brief if adopted), plus wiring `v11_evidence_ledger --check-config` into queue admission.

## 11. Recommended next steps (in owner order)

1. **Dip core:** a 3-4 screen study on v04 + waist (dense grid, rear 4): mouth width 371 -> 385 / 400 mm at fixed everything
   else (v2p `g_width_mm`, stays in box), and separately the H rollback onset/apex (v2p `g_apex_shift` / `g_apex_radius` H)
   near the current values; research note first (Keele mouth size; R-OSSE termination). Acceptance as the mid-body table.
2. Optionally combine the mid-body flank fix (negative, mid window, -8 deg) only if the 3-4 kHz cost can be offset.
3. Throat extension for loading (owner step 2), separately controlled, parity-tested.
4. Then combined optimization and metric-aware BO on these physical parameters (needs a registered study task for the v2p
   lineage; size5 metric BO is blocked by policy until parity exists).
