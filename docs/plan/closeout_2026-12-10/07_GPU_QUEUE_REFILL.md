# 07 - GPU queue refill (staged proposal, NOT launched)

> **Superseded 2026-12-10 20:00 by the 4-night campaign** [`docs/evidence/campaign_home_2026-12-11/MANIFEST.md`](../../evidence/campaign_home_2026-12-11/MANIFEST.md) (upgraded scorer, sub-420 priority, Crowe neck, CMA-ME, TuRBO, horn+woofer). The refill night below is not to be launched.

**Status (2026-12-10 19:30 ET).** Researched from the last three nights' runs and staged as
`runs/nights/refill_home_2026-12-11.yaml` (5 jobs, dry-run exit 0). **Not launched.** The owner
asked to hold the queue until a parallel next-round plan from another agent has been reviewed
against this one. Evidence and scripts: [`docs/evidence/refill_home_2026-12-11/`](../../evidence/refill_home_2026-12-11/README.md).

## 1. What the last nights actually established

**The Home product goal is met at the verify tier** (ISSUES 2026-12-08: <= 500 mm wide, H 75-85,
V 45-55, <= 3 deg RMS per plane on the finer grid). The `ig_promote_*` jobs of
`home_extension_2026-12-09` already re-solved the leaders at verify fidelity (29 frequencies).
Measured with the W1 contract kernel (`HOME_POLICY_V1`, first connected -6 dB width, D-05):

| W1 rank | Design | Size W x H x D mm | H deg | V deg | Worst-plane RMS |
|---|---|---|---|---|---|
| 1 | `04d3561b8b20` (cma_a) | 479 x 317 x 275 | 77.46 +/- 1.77 | 50.85 +/- 2.18 | **2.18** |
| 2 | `d22f9a6d46cd` (A baseline, cma_a's start) | 455 x 314 x 273 | 77.63 +/- 2.21 | 51.08 +/- 1.95 | 2.21 |
| 3 | `cd7f1fa3199c` (cma_b) | 441 x 309 x 291 | 75.64 +/- 1.96 | 49.06 +/- 2.40 | 2.40 |
| 4 | `63e75b9a7af8` (cma_a) | 480 x 305 x 282 | 77.80 +/- 1.80 | 49.46 +/- 2.43 | 2.43 |
| 5 | `8cebebf89fe7` (cma_b J-best) | 444 x 312 x 279 | 76.10 +/- 1.70 | 50.39 +/- 2.52 | 2.52 |
| 7 | `d029476d576b` (cma_finish) | 499 x 344 x 291 | 75.60 +/- 2.85 | 50.41 +/- 2.23 | 2.85 |

All are simulated, ideal-source, unbaffled shells (R-06). The campaign's own readout statistic
reported V about 0.4 deg steadier than W1 does; the definitions differ (D-05), so the W1 numbers
are the contract numbers.

**The search fitness is only loosely aligned with the contract.**

| Run | Spearman(J, W1 worst RMS), reseed brief | Same rows re-scored under the home-goal brief |
|---|---|---|
| cma_a (164 rows) | 0.47 | 0.57 |
| cma_b (139 rows) | 0.58 | 0.70 |

cma_a's best W1 value by thirds of the run: 2.04 -> 2.13 -> 2.10. Its J kept improving until the
wall-clock timeout, but the W1 contract did not; the J winner is only 0.03 deg better than the
seed it started from (within the screen/verify shift). CMA traded V steadiness for H steadiness.

**Consequences.**
1. Resuming cma_a/cma_b under the same fitness is poor economy (R-11). Not staged.
2. The home-goal brief tracks W1 better (D-14b predicate), but the **mandatory size-policy
   admission refuses it for search**: "an all-unmeasurable valid design scores J = 1225, above
   half the refusal penalty (1000)". It was registered for Explorer ranking only. A search-safe
   Home fitness is the real next lever; see D-21 (V12-A integration path).
3. The v2f mouth `g_roundover_mm` knob cannot be used on the finish leader: every value from 2 to
   45 mm is refused ("invalid v2 meridian: expected one forward apex and no secondary turn").
   Mouth termination must come through D-07 `aperture_blend_mm`, not this knob.
4. Today's fold study (100 point-record edits of five leaders) found no fold that beats its
   native parent on worst-plane RMS; the leaders are locally optimal at the +/-3 mm scale.
   `fold_a_v_out3` improves H (1.86 -> 1.59) and worsens V (1.85 -> 1.92): the same H/V trade.

## 2. Staged arms (proposal for review)

| Job | What | Why | Est. time |
|---|---|---|---|
| `hyb_ab` | Start at W1 leader `04d3561b8b20`, open cma_b's H/V apex-radius knobs (11 free; apex radius 0.29-0.46, V 0.28-0.39), reseed brief, 150 evals, sigma0 0.075 | The two runs searched different knob subsets of the same family; the union was never searched | ~2.6 h |
| `verify_hyb_ab` | Top 3 at verify tier | R-10 promotion | ~0.3 h |
| `hyb_ba` | Start at cma_b's W1 best `cd7f1fa3199c`, open cma_a's k/q (11 free), reseed brief, 150 evals, sigma0 0.08 | Same reasoning, second basin | ~2.6 h |
| `verify_hyb_ba` | Top 3 at verify tier | R-10 | ~0.3 h |
| `w1_readout` | CPU W1 table of every verify response | Contract ranking | minutes |

Preflight: size5 admission passes both; `shape_check` meshes both (4462 and 4549 DOF of 24000);
`search_preflight --geometry-only` 64/64 valid for each; warnings: `hyb_ab` starts at the prior
best hash (headroom only in the two new knobs) and no warm-start history (knob sets differ).
Night dry-run exit 0.

**Honest expectation.** Because J and W1 disagree, these arms may again improve J without
improving W1. Their main value is a cheap test of whether the union of knobs moves W1 at all.
If the review prefers to spend the GPU on a W1-aligned fitness experiment (D-21) instead, these
two arms are the right thing to drop.

## 3. Not staged, and why

| Idea | Reason |
|---|---|
| Resume cma_a / cma_b | W1 flat after the first third (above) |
| Home-goal brief arms | Refused by size-policy admission; needs a search-safe brief or V12-A (D-21) |
| v2f roundover probe | Every roundover > 0 refused by the meridian guard |
| TuRBO arms | D-17: must refuse at dry-run first; both failure modes unfixed |
| dimple / X-waist / roll / beak continuations | Bound pins at hard family limits (D-18); beak identity open (D-03) |
| 1-inch and 2-inch lists | The leaders' family has a fixed 36 mm source; a throat-size sibling needs `hornlab-generator-family`. The 2-inch fav004 run stopped on a watchdog bound pin; diagnose the pinned knob before re-queueing |
| 8-inch or dual 6-inch woofers | Deferred by the owner until the 10/12-inch pairing is dialled in (D-22) |
| Aperture blend | Needs the D-07 key first (Phase 4.6) |

## 4. Review checkpoint before any launch

The owner will bring a parallel next-round plan. Review it against this file on: (1) whether it
uses W1 (not J) for cross-campaign ranking, (2) whether any search uses the home-goal brief (it
will be refused by admission), (3) TuRBO arms (D-17), (4) resumes of J-converged runs, (5) GPU
hygiene, size5 admission and dry-run evidence per arm, (6) conflicts with Phases 1-5 of this plan
(no runtime edits during a night; provenance sidecar first if possible).

## 5. Launch (only after the owner's yes)

```powershell
.venv\Scripts\python.exe tools/night_status.py --since-hours 6
.venv\Scripts\python.exe tools/run_campaign_night.py --night runs\nights\refill_home_2026-12-11.yaml --dry-run
powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 -Script tools\night_queue\queue.ps1 -ScriptArgs "-Nights refill_home_2026-12-11 -Log runs\nights\queue_refill_home_2026-12-11.log"
```

Then verify within a minute per `hornlab-night-queue` (controller alive, "starting", a julia host,
`search.ndjson` growing). After the night: `w1_readout.py` output into the night README; render the
top designs with `hornlab-render` (design card + H/V dispersion maps) for the owner.
