# 18 - Horn improvement night 2026-12-01: what ran, what was wrong, what actually improved

Follows doc 17 (P0 ledger, P2 convergence). Owner directions this night (00:31-01:12): improve horns with research and the
optimizer, then system solves with different woofers, then report; corrected at 01:05-01:12: no GPU on horns without a
design/research basis, research-B size (400 x 340 x 250; prints split into parts), fix known defects (midrange narrowing,
well-controlled horns narrowing at the top), and stop the optimizer trading horizontal dispersion away.

## 1. Mistake, stopped (recorded so it is not repeated)

I first picked horns by lowest V11 J that fit 600 x 480 x 480 and by the staged BO queue's targets (OSSE fold / morph /
twinray / petal). I did not check geometry against the research. The fold horn's ridges run the wrong way for the
ATH/AudioHorn RX constructions, it is large, has no proper roll-over and was never set up for 80 x 50. Its CMA "gain"
(V11 J 3.43 -> 3.31, `runs/20261201T055647Z-screen-34a6eb`) came from growing the horn and collapsing H coverage (start H
70-75 -> 53-66 deg). Stopped at 01:06 after 9 min; 17 queued jobs on those families removed; the staged metric-BO night
(`metric_bo_release_2026-12-01`, another agent's; it targets the same families) left PAUSED and its auto-release watcher
stopped. Configs kept on disk as a record (`examples/typologies/cma_bo_feed_2026-12-01/`, `cma_probes_2026-12-01/`).

## 2. Root cause in the objective, fixed by a brief (scorer untouched)

V11's H corridor 60-90 is free inside and cheap below (`2 (60 - bw)^2 / 100`); `preferred_deg` is never read. New brief
`examples/briefs/cd_v11_2026-11-20/room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml` (copy of home400A, research-B box,
documented pm5const pattern): H 75-85 from 900 Hz, V 45-55 from 1.5 kHz (Keele limits for a 400 x 340 mouth), strict
constancy (tol 0.25), cov weight 2. Replay check first: the fold "best" now scores 19.20 vs its start 10.75. New score
identity; never rank against V11/A/B J.

## 3. What actually improved (compact R-OSSE v2p, research-B box)

Body CMA under the new brief (`rd2c_B_v07__hconst_s1`): 30 valid, **no gain** - the v2p body is locally optimal; the
remaining defects need a mechanism. Mechanism tested: **H-only throat waist** (new family
`sculpted_rosse_dir_v2p_throat_v1` = the lane-validated `_directional_throat_v1` H-waist on a frozen v2p recipe; source,
45-90 deg half and return byte-identical; 12 tests). 15 arms, then verification. Evidence:
[`docs/evidence/v04_hthroat_2026-12-01/`](../../../evidence/v04_hthroat_2026-12-01/README.md).

| design | size mm (u vs box) | J 80x50 H-prio | H deg 2.3 -> 8 kHz | H 6.3 / 8 / 10 kHz (4-16 kHz run) | V 1.5 -> 8 kHz |
|---|---|---:|---|---|---|
| v04 | 371 x 330 x 250 (1.000) | 6.356 | 77 76 79 79 76 77 75 **71 71** | 70 / 71 / 55 | 58 -> 48 |
| **v04 + gentle waist** (z22 / end 50 / r17.5) | 371 x 330 x 250 (1.000) | **6.249** | 77 76 79 78 75 76 75 **80 81** | **81 / 81 / 60** | 58 -> 48 |
| v07 | 371 x 344 x 256 (1.023) | 6.072 | 76 76 78 77 77 77 75 69 70 | - | 59 -> 48 |
| **v07 + gentle waist** | 371 x 344 x 256 (1.023) | **5.878** | 75 76 78 76 76 76 75 **79 79** | **81 / 80 / 60** | 59 -> 46 |

- Fixed: the 6-10 kHz horizontal droop (71 -> 80-81 deg) with no overshoot, no on-axis notch (0.07 dB), no top-octave
  harm; DI slope 1.62 -> 1.21 (v04) / 1.55 -> 1.16 (v07); off-axis smoothness better. Strong waists (cut 6-10.5 mm at z 30-35)
  overshoot to 90-98 deg at 4-5 kHz and, deepest, add side lobes and a 1.3 dB notch (neck-mode signature) - rejected.
- All arms and parents are converged-mesh-class geometry (P2: v04/v03 EPW8 = EPW12 to 8 kHz and EPW6 = EPW8 to 16 kHz).
- Not fixed: **1.37 kHz H dip (66 deg)** and 1.76 kHz (70-72) - mid-body wall angle, untouched by the throat; v2p body knobs
  have no local headroom (CMA no-gain). Next mechanism: one smooth H mid-body curvature mode (Kasolis 2012 angle-mode
  parameterization, doc 16) - a new versioned family, not done tonight.
- Not fixable in horn geometry from these solves: **12-16 kHz narrowing** (H ~50 / 39 deg). The 2 deg HF1440 exit angle is
  a simulation assumption (repo KB:455), the BEM source is an ideal piston, and JBL's US6059069 ties the top-end limit to
  where the horn couples to the phase-plug summation plane. Needs real driver exit data or a 1-inch-exit driver.

## 4. Woofers (system lane `hornlab_search.system` pilot; report-only, no coherent sum)

`docs/evidence/v11_horn_woofer_2026-12-01/system_screen_finalists.json`. Crossover-band behaviour is identical with and
without the waist (it acts above ~4 kHz). Half-angle -6 dB (horn balloon vs Sd piston):

| woofer | LF (F3 <= 55 Hz) | piston 1.0 / 1.3 kHz | horn 1.0 / 1.3 kHz |
|---|---|---|---|
| 10PR300 / 10PR320 | passes in 35 L (5/8, 7/8 boxes) | none / 62 deg | 42.5 / 35.5 deg |
| 12PR300 / 12PR320 | needs 115 L (4/8 boxes) | 68 / 45 deg | 42.5 / 35.5 deg |

Trade: a 10-inch keeps the box small but never DI-matches these horns at 0.7-1.3 kHz; a 12-inch matches at ~1.3 kHz
(delta ~10 deg) and needs ~3x the volume. Neither supports a 700-1000 Hz crossover with these horns. Owner decision.

## 5. Also measured tonight (doc 17 / P2 evidence)

P2 complete: q10 / v04 / v03 converged at 8 kHz (EPW8 vs 12) and 4-16 kHz (EPW pairs), all frozen criteria PASS.
Rear-shell x4 coarsening (owner idea) passes on q10 and v04 (deviations ~1 % of tolerance, q10 EPW12 solve -31 %).
Private `--runs-dir` relocates the GPU lock (caused 1-2 min overlaps with the ATH lane; fixed for later jobs).

## 6. Decisions for the owner

1. Adopt the 80 x 50 H-priority brief (or adjust its corridor) as the compact search identity.
2. Finalist to print first: v04 + gentle waist (in box) or v07 + gentle waist (best J, 2.4 % over in H/D).
3. Woofer: 10-inch / 35 L (compact, DI mismatch) vs 12-inch / 115 L (DI match at ~1.3 kHz).
4. Top octave: real HF1440 exit data / driver-specific source model, or a 1-inch-exit driver, before optimizing > 10 kHz.
5. rear_res_factor 4.0 for new v2p searches (measured; not applied).
6. The paused metric-BO night: cancel or retarget (its packages target the rejected families; v2p has no registered BO task
   and size5 metric BO is blocked by policy).
7. Next mechanism for the 1.37 kHz dip: H mid-body curvature mode (new family; CPU design + 4-6 controlled solves).

## 7. For the integrator (lane files; nothing committed)

New: `hornlab_search/design/generators/sculpted_rosse_dir_v2p_throat_family.py`, `tests/test_v2p_throat_family.py`, the
80x50 brief, `examples/typologies/v04_hthroat_2026-12-01/`, `cma_bo_feed_2026-12-01/` (incl. hconst configs),
`cma_probes_2026-12-01/` (record only), `docs/evidence/{v04_hthroat,cma_bo_feed,v11_horn_woofer,p2_v11_finalists}_2026-12-01/`,
this doc. Modified: `family_registry.py` (`_added()` append), `tests/test_family_registry_and_directional_throat.py` (append
new kind to the four pinned lists). Tests: 12 new + registry/grid/param-catalog suites pass. Needs INDEX / CODE_MAP /
CONTINUITY / ISSUES / family card entries; score registry entry for the new brief if adopted.

## 8. Addendum 2026-12-01 morning - mid-body mechanism study (owner-authorized)

New family `sculpted_rosse_dir_v2p_midbody_v1`; research pass first (`docs/evidence/midbody_2026-12-01/RESEARCH_NOTE.md`);
owner "try both" windows. 9 dense-grid screens on v04/v07 + frozen waist. **Result: the H wall angle in z 60-130 mm does
not move the 1.26-1.6 kHz dip core (65-68 deg) on either body**; it widens the 1.7-2.25 kHz flank (+5..+7 deg) at a cost at
3-4 kHz and in V. Hypothesis not supported for the core; nothing promoted. Next candidates: mouth width toward the 400 mm
box limit (Keele: waistband ~7 % lower) and the H termination/rollback. Rear 4.0 is now the lineage default
(family card `docs/knowledge/typologies/sculpted_rosse_crowe.md`). Evidence `docs/evidence/midbody_2026-12-01/README.md`.
