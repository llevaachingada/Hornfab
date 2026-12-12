# B1 - Queue-1 horn configs and compact brief: READY FOR LANE A

Lane B, 2026-12-11. Files only; no Git, no queue, no launch. A appends these to Queue 1.

## Files handed over

| ID | config | seed | brief | status |
|---|---|---|---|---|
| HL-2 | `examples/typologies/campaign_rev6_2026-12-12/hl2_child_7b8c.yaml` | `7b8c0a55d1f3` (run `20261211T144842Z-screen-f95f7c`) | d5f27 (Home) | preflight ok |
| HL-3 | `examples/typologies/campaign_rev6_2026-12-12/hl3_child_0523.yaml` | `0523bad3409d` (run `20261210T050931Z-screen-a7d662`) | d5f27 (Home) | preflight ok |
| CL-1 | `examples/typologies/campaign_rev6_2026-12-12/cl1_ffef.yaml` | `ffef21b39989` (run `20261209T204746Z-screen-fad467`) | c12_v1 (Compact) | preflight ok |
| CL-2 | `examples/typologies/campaign_rev6_2026-12-12/cl2_05fe.yaml` | `05fe12484ab9` (run `20261201T060740Z-screen-8cf3c4`) | c12_v1 (Compact) | preflight ok |
| CL-3 | `examples/typologies/campaign_rev6_2026-12-12/cl3_a6b3.yaml` | `a6b3a35c9367` (native v2, run `20261130T224602Z-screen-e9a52b`) | c12_v1 (Compact) | preflight ok |
| brief | `examples/briefs/compact355_2026-12-12/compact355_80x50_xo900_c12_v1.yaml` | - | - | size-policy ok |

HL-1 needs no file: it is the exact resume of `runs/20261211T144842Z-screen-f95f7c` (+150), §7.1 item 3.

Each config copies its family block and mesh/solve block from the seed run, sets
`seed_policy: explicit` with the seed's **evaluated** knobs (from `designs/<hash>/design.json`, not the
run's starting `seed_params`), and uses the App. A.5 search template (`fitness: home_w1_v1`,
`infeasible_penalty: resample_strict`, `error_policy: retry_same_then_stop`, unique recorded seed).
Budget is 200 valid per §7.1 (HL-2/HL-3/CL-1/CL-2/CL-3), `max_attempts` 560 Home / 600 Compact.

## Receipts (real terminal output)

### Brief content identity

```
hl2_child_7b8c  brief d5f27c726b673de975ec5814267ef50daa047d8612b6462e23b2b63d7e1129b3  (matches plan d5f27)
hl3_child_0523  brief d5f27c726b673de975ec5814267ef50daa047d8612b6462e23b2b63d7e1129b3
cl1_ffef        brief 890c15e6ddda11bbf06d3b21959862b864ed0ead0557f3a8dec724243fb0dd3a  compact355_80x50_xo900_c12_v1
cl2_05fe        brief 890c15e6ddda11bbf06d3b21959862b864ed0ead0557f3a8dec724243fb0dd3a
cl3_a6b3        brief 890c15e6ddda11bbf06d3b21959862b864ed0ead0557f3a8dec724243fb0dd3a
compact brief product limits 345/350/260 mm; candidate limits 448.5/455/338; soft_penalty 1.0/0.05
```

### WO-A2.4 solve-spec equality (same geometry, both briefs)

```
screen 357e0c2dda01 357e0c2dda01 EQUAL
verify 35a2c89d3a47 35a2c89d3a47 EQUAL
```

A d5f27 config and the compact c12_v1 config for the same `cl1_ffef` geometry hash to the same
solve spec. The geometry/physical identity is shared; only the brief/scoring identity differs.

### Seed mesh identity (mesh_spec hash vs the stored screen row)

```
hl2_child_7b8c stored 33915b7b4afc config 33915b7b4afc MATCH
hl3_child_0523 stored 33915b7b4afc config 33915b7b4afc MATCH
cl1_ffef       stored 33915b7b4afc config 33915b7b4afc MATCH
cl2_05fe       stored 33915b7b4afc config 33915b7b4afc MATCH
cl3_a6b3       stored 33915b7b4afc config 33915b7b4afc MATCH
```

### `tools/shape_check.py` (CPU, real gmsh)

```
| cl1_ffef | yes | 3822 / 24000 | 353 x 345 | 253 | fits (exploration) | round, matches the exit |
| cl2_05fe | yes | 3647 / 24000 | 353 x 349 | 259 | fits (exploration) | round, matches the exit |
| cl3_a6b3 | yes | 2841 / 24000 | 338 x 276 | 238 | fits (exploration) | round, matches the exit |
| hl2_child_7b8c | yes | 4468 / 24000 | 454 x 311 | 279 | fits (exploration) | round, matches the exit |
| hl3_child_0523 | yes | 4723 / 24000 | 470 x 306 | 303 | fits (exploration) | round, matches the exit |
```

All five mesh, are far below the screen cap, and couple round to the 36 mm source. Verify-cap
(8900) is also satisfied.

### `search_preflight.py`

```
hl2_child_7b8c  seed in box yes; 13 free keys; sigma0 0.08; history unusable (adds g_exponent/g_tmax
                to the seed run's 11 searched knobs - expected); result ok (2 warnings)
hl3_child_0523  seed in box yes; 9 free keys; sigma 0.085 recommended 0.085, expected hits 151.53; result ok
cl1_ffef        seed in box yes; 7 free keys; sigma0 0.08; history unusable (new brief identity); result ok
cl2_05fe        seed in box yes; 13 free keys; sigma0 0.08; history none supplied; result ok
cl3_a6b3        seed in box yes; 11 free keys; sigma0 0.10; history none supplied; result ok
```

HL-2 sigma evidence: the seed run's top-10 normalised per-dim spread is 0.021-0.068 over the 11
shared keys (g_width 0.048, g_height 0.068); sigma0 0.08 sits just above that spread, the same
step the 11-key r3 run used with 0 refusals in 150 evals. CL-1/CL-2 keep their seed run's 0.08;
CL-3 uses 0.10 on an 11-key broad box.

### `campaign_size_policy --config` (all five)

All resolve to the size5 soft policy (`enforce: false`, `max_utilization: 1.30`,
`sanity_max_mm: 1200`, `soft_penalty {weight 1.0, tolerance 0.05}`), no exception. HL brief
`d5f27...`, compact brief product limits `[345.0, 350.0, 260.0]`.

## Bound decisions that need A to know (never invented; one plan conflict)

1. **HL-3 width 430-500, height 280-330.** Copied from plan §7.2. The seed run's own width bound
   was 340-490 and height 305-375, so this widens 10 mm in width and 25 mm downward in height
   exactly as the plan states; k, q, tmax and g_exponent stay fixed there.
2. **HL-2** frees `g_exponent` 4.2-5.2 and `g_tmax` 0.93-0.99 and narrows width 430-495 / height
   290-330 per plan §7.2; every other bound is the seed run's.
3. **Compact width cap 355.6 mm, not 345.** WO-A3 says "width upper bound <= 345"; plan §7.3 says
   "width <= 345 so the outer shell stays <= 355.6", and OD-4 says the 14 inch limit is for the
   horn. The stored seed dimensions are outer-shell sizes: `ffef` 353 mm, `05fe` 353 mm. A 345 knob
   cap would put both plan-named CL seeds outside their own box (the exact silent-clip trap
   `hornlab-search-economy` forbids). The configs therefore cap the knob at the owner's outer
   355.6 mm limit and let the brief's 345 mm product envelope act through the sanctioned size5
   soft penalty. CL-1/CL-2 seeds sit 8 mm over the inner 345 target (penalty ~0.02 in J terms)
   and are inside 355.6. If the owner wants a hard 345, it is a one-line change in two files.
4. **CL-3 height 230-355, not 290-355.** The plan names `a6b3` (276 mm tall) as CL-3; X3' says
   compact height bounds 290-355. A 290 floor would put the plan's own CL-3 seed outside its box.
   CL-3 keeps the v2 seed run's 230 lower bound and is capped at 355. Flagged here, not hidden.
5. **CL-2 root independence.** `ffef` and `05fe` are different search runs and basins but share the
   FAV-010 typology parent id. If A/owner reads "root" as the typology parent, CL-2 falls back to
   `63975bdb0e55` (independent OSSE/Hypex), which is a different family and would need its own
   config; not written yet.

## Pre-launch checklist for A

- Append the five configs in §7.1 order after HL-1, before the day-0 loop.
- No GPU evidence is claimed here: these are CPU preflight receipts. The first eval of each run is
  the seed at n=0, so a `best at n=0` readout is a seed finding, not a search success.
- Do not edit these files while queued; copy if a change is needed (night-queue rule).
