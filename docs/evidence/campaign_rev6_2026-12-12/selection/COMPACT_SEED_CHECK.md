# Queue 1 item 6 - exact compact seed-check list

Lane B, 2026-12-12. One screen solve per seed under
`examples/briefs/compact355_2026-12-12/compact355_80x50_xo900_c12_v1.yaml` (the c12 brief).
These are single-design `hornlab-search run --mode screen` configs, **not** searches: budget is 1
and every knob is fixed at its evaluated value.

## Executable list (all six shape-check PASS, stored dimensions reproduced)

| # | design | source run | config | outer W x H x D mm | why |
|---|---|---|---|---|---|
| 1 | `ffef21b39989` | `20261209T204746Z-screen-fad467` | `examples/typologies/campaign_rev6_2026-12-12/seedcheck/seedcheck_ffef21b3_ffef21b39989.yaml` | 353 x 345 x 253 | CL-1 seed |
| 2 | `05fe12484ab9` | `20261201T060740Z-screen-8cf3c4` | `.../seedcheck_05fe1248_05fe12484ab9.yaml` | 353 x 349 x 259 | CL-2 seed |
| 3 | `a6b3a35c9367` | `20261130T224602Z-screen-e9a52b` | `.../seedcheck_a6b3a35c_a6b3a35c9367.yaml` | 338 x 276 x 238 | CL-3 seed (native v2) |
| 4 | `3670f43bb8b7` | `20261130T230033Z-screen-f3f406` | `.../seedcheck_3670f43b_3670f43bb8b7.yaml` | 331 x 317 x 255 | S1 seed, native 80x60 |
| 5 | `1cf0c85ed4ce` | `20261130T230033Z-screen-f3f406` | `.../seedcheck_1cf0c85e_1cf0c85ed4ce.yaml` | 346 x 263 x 215 | S1 seed, native 90x60 |
| 6 | `608eef092639` | `20261027T051600Z-screen-ed1da9` | `.../seedcheck_608eef09_608eef092639.yaml` | 340 x 292 x 144 | S1 seed, native 90x70, OSSE native |

Exact job per row (one fresh process, `HORNLAB_GPU_LOCK=refuse`):

```powershell
.venv\Scripts\python.exe -m hornlab_search run --config examples/typologies/campaign_rev6_2026-12-12/seedcheck/seedcheck_<name>.yaml --mode screen
```

Six screen solves, ~30 s each on the 500-class path (~3-4 min), charge to §7.1 item 6 (0.7 h
allocated, the rest is overhead).

Shape-check receipt (CPU, real gmsh):

```
| seedcheck_ffef... | yes | 3822 / 24000 | 353 x 345 | 253 | round, matches the exit |
| seedcheck_05fe... | yes | 3647 / 24000 | 353 x 349 | 259 | round, matches the exit |
| seedcheck_a6b3... | yes | 2841 / 24000 | 338 x 276 | 238 | round, matches the exit |
| seedcheck_3670... | yes | 3044 / 24000 | 331 x 317 | 255 | round, matches the exit |
| seedcheck_1cf0... | yes | 2485 / 24000 | 346 x 263 | 215 | round, matches the exit |
| seedcheck_608e... | yes | 2203 / 12000 | 340 x 292 | 144 | round, matches the exit |
```

Each mouth W x H x D equals the archived dimension in the compact handoff to the millimetre, so
the evaluated knobs rebuild the stored geometry.

## Not executable: `63975bdb0e55`

The archived recipe for 6397 is stored only as **resolved typology profiles** (`profileH`/
`profileV` point arrays, `design.json`), not as generator knobs. It cannot be rebuilt under a new
brief from a recipe, so WO-A1.5 would mark it `replay_failed` as a seed. It remains a
**replay-only** seed (its stored response can be re-measured under A.6 profiles, which is what the
alternate-angle replay does). Do not cut a one-solve config for it from the resolved points.

## What the check answers

- Do the two S1 seeds with out-of-window *stored* means (`3670`, `1cf0`) actually support the
  compact 80x50 target when solved on the compact grid? Their stored means were 77.4/55.8 and
  90.2/59.2 under other briefs; the new solve gives the matched-grid answer.
- Is the OSSE-native `608e` (340 x 292 x 144) a viable compact control under 80x50? Its native
  brief was 90x70, so this is a support check, not a promotion.
- `ffef`/`05fe`/`a6b3` also serve as the parity anchors: their rebuilt dimensions match the
  archive, so a surprising W1 would be a brief effect, not a geometry rebuild error.

Report per seed: W1 status/means/RMS per plane, loading Re z 700-900, size utilization, and
whether it is eligible for the c12 brief. Never rank these against a d5f27 F (different brief
identity).
