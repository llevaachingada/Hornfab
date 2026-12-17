# G3 - osse_rollback re-bound and biradial continuation

Lane B, 2026-12-12. CPU preflight only; no GPU job started. Inputs:
`science/G2_REPLAY.md` (this session), `docs/research/typologies/freeform_hybrid_portfolio_2026-12-11.md`
§8.1-§8.2, `docs/evidence/campaign_home_2026-12-11/READOUT_freeform_hybrid_2026-12-11.md`.

## What G2 changed

Official W1 replay over 8,555 stored 80x50/compact responses (8,539 physical designs), grouped by
generator type. The relevant rows:

| type | in window / unique | worst RMS median / p90 / min | reading |
|---|---:|---|---|
| `sculpted_rosse_dir_v2p` | 1292 / 1692 | 2.88 / 4.13 / 1.79 | the Home leader family; expected |
| `fav008_roll_v2` | 238 / 782 | 4.04 / 7.58 / 3.08 | Arm D ceiling ~3.1 deg; screens, not a leader route |
| `osse_rollback` | 28 / 913 | 9.40 / 11.90 / 2.80 | the best rows are 2.0-2.8 deg but sit outside the window |
| `typology:biradial` | 0 / 160 | - | best near miss 6.21 deg at H 72.8 / V 55.2 |
| `v2p_throat_v1` add-on | 23 / 31 | 8.38 / 9.63 / 4.68 | confirms the throat add-on is not a W1 win |
| `v2p_midbody_v1` add-on | 9 / 9 | 5.20 / 5.97 / 4.69 | confirms the mid-body add-on alone is not a W1 win |

**osse_rollback.** The archive already contains 2.0-2.8 deg worst-plane designs; they fail only on
the angle window (H 71.4-73.3, V 55.1-60.2). The 2026-12-11 Home-size run (40 solves,
`runs/20261211T160728Z-screen-b0a825`) reached 3.49 deg but sat at H 70-74 / V 54-63 with the
clean body. So the failure is the realised angle placement, not the body's wobble potential.

**biradial.** 0 of 160 archive designs reach the window and the best is 6.21 deg; the 40-solve run
(`runs/20261211T162622Z-screen-d7304f`) reproduced that (6.6-13.2 deg, H 67-72). It is not
converged (5 CMA generations), so it gets the §4a rule-5 continuation before any verdict.

## Arm A - osse_rollback, new bounds (new identity, not a resume)

Config: `examples/typologies/campaign_rev6_2026-12-12/g3/g3_osse_rollback_wideh_narrowv.yaml`

The 2026-12-11 run's bounds were `a_h 34-38`, `a_v 21-26`, `wrap 120` fixed, `sf_amt 0` fixed.
The new box aims a wider H and a narrower realised V, using the archived designs as the target
region:

| knob | old | new | why |
|---|---|---|---|
| `g_a_h_deg` | 34-38 | **34-40** | H 71 at a_h ~38; the in-window archive design uses 39.0 |
| `g_a_v_deg` | 21-26 | **20-28** | **owner aim is the realised V, not a lower a_v**: the archived V 54.2 designs use a_v 27.1 with the morph on; lowering a_v alone is not supported |
| `g_wrap_deg` | 120 fixed | **100-165** | the 2.0 deg near misses use wrap 154.8-156.6 |
| `g_sf_amt` | 0 fixed | **0-0.25** | the same near misses use 0.152 |
| `g_sf_ab` | 1.0 fixed | **0.65-1.0** | the same near misses use 0.70-0.81 |
| `g_L_mm` | 200-240 | **200-220** | winners 206-211; the parent seed at 220 must stay in its own box (A preflight HARD, fixed), and most of the box stays under the 650 mm mesh limit |
| `g_n` | 1.9-2.7 | **1.8-3.2** | winners 2.7-3.1 |
| `g_r_lip_mm` | 12-24 | **10-26** | winners ~21 |
| `g_k` / `g_s` | 0.95-1.30 / 0.28-0.50 | **0.8-1.6 / 0.2-0.55** | approved §8.1 range |

Seed stays the Home-scaled FAV-001 cousin parent (L 220, a_h 36, a_v 23.5, k 1.05, s 0.38,
n 2.2, r_lip 18, wrap 110, sf_amt 0). `q = 0.996`, `sf_m = 4`, `sf_n1/n2 = 1.8/7`, `sf_start = 0.25`
are fixed (the generator requires sf_m a multiple of 4 when sf_ab != 1). Budget 160 valid
(~20 CMA generations at the default popsize), sigma0 0.10, max_attempts 400.

Preflight run 2026-12-12:

- `tools/shape_check.py` seed: PASS, 513 x 388 x 223 mm, 4411 / 24000 dofs, round coupling.
- Shape-check of the two archived near-miss knob sets reproduces their recorded geometries:
  61b1 -> 482 x 357 x 214, 9d49 -> 510 x 342 x 210 (G2 stored 509.9 x 341.9 x 209.8). This is
  why the bound changes are the right levers, not a guess.
- Shape-check of the box min corner: PASS, 360 x 243 x 204. Box max corner (all knobs at max):
  667 x 405 x 223, 17 mm over the 650 mm mesh limit; `resample_strict` refuses that rare corner
  and it is the only part of the box outside the envelope. `search_preflight --samples 32` on the
  final box: 32/32 valid, seed in box, result ok.
- `campaign_size_policy --config`: exit 0. `run --dry-run`: OK, 4411 dofs, estimate 47 s/candidate,
  160 evaluations ~126 min plus a 30 s cold start (TOOLCHAIN estimate, not a measurement).

Stop rule: rule 5 wins over the research doc's "stop after 30" - the run gets its ~20 generations.
If no design reaches the 75-85 / 45-55 window by the end, that is the recorded result (the body's
wobble is already good enough, so the ceiling is the angle placement).

## Arm B - biradial, same controls and bounds: resume

Config: `examples/typologies/campaign_home_2026-12-11/biradial_home_fit.yaml` (unchanged; it
matches the 2026-12-11 run config byte-for-byte, `config_sha` verified). Controls and bounds stay
the same, so PROTOCOL §4a rule 3 says resume the same run, not start a new one:

```
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"
$env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
$env:HORNLAB_GPU_LOCK="refuse"
.venv\Scripts\python.exe -m hornlab_search.cli search `
  --config examples\typologies\campaign_home_2026-12-11\biradial_home_fit.yaml `
  --resume runs\20261211T162622Z-screen-d7304f --budget 160
```

The 2026-12-11 segment was 40 valid solves in 22 min (~33 s/candidate); 120 more is ~65 min.
The bounds are unchanged deliberately: §8.2's `c >= 0` coupling makes a naive `h_a` widening
infeasible at `h_rm 170 / L 200`, and no evidence yet says which corner carries the H mean from
72.8 to 75-85. If the continuation still misses, the next step is a coupled-mouth re-bound under a
new prereg (not a silent bound edit).

## GPU request for Lane A

Append after the current queue item, one at a time, `HORNLAB_GPU_LOCK=refuse`, results in `runs/`:

1. `g3_osse_rollback_wideh_narrowv` - new search, budget 160, ~126 min (estimate).
2. biradial resume command above - 120 additional candidates, ~65 min.

Total ~3.2 h. Neither is a Queue-2 speaker job; both are fresh runtime-copy work, so batch them
behind a new proven copy as PROTOCOL §3 A.2 requires.

## Limits

- G2 is a census across briefs and mesh policies; its ranks are not one cohort and no row is a
  promoted candidate.
- The osse_rollback evidence comes mostly from the `crowe_x` optimizer-benchmark lineage, whose
  sampling is 25 x 40 rather than 49 x 96; the two knob sets reproduce their geometry under this
  config, so the continuous law is the same, but the discretisation differs.
- No new objective, threshold or target is introduced by G3.
