# URGENT · ACOUSTICS 2026-12-15T23:18 ET — live48 searches stop after their seed

**Corrected 23:23 ET: the first version's fix (lower `g_a_v_deg`) is WITHDRAWN. Do not apply it.** The diagnosis stands.

To the live48 queue owner. Read from `summary.jsonl` and each run's `search.ndjson`. This lane changed nothing in the queue.

**All 8 search jobs finished so far solved one horn, exited 0 and recorded 1000.** The seed fails the speaker angle gate (V mean must be within 5° of 50°), so it gets no speaker score,
and the search ends there. The rest of the backlog uses the same bodies at other projections and will very likely do the same, emptying a two-day queue in about two hours.

| Job | Rows | s | Mean H | Mean V (limit 55) | Seed `g_a_v_deg` | Withdrawn suggestion | Current bounds |
|---|---|---|---|---|---|---|---|
| `w48_x08_80` | 1 | 38 | 77.9 | **55.8** | 25.0 | **23.1** | 23.2-26.8 |
| `w48_flare_80` | 1 | 74 | 78.3 | **56.1** | 23.0 | **21.0** | 21.2-24.8 |
| `w48_focus_80` | 1 | 78 | 79.3 | **55.7** | 21.5 | **19.7** | 19.7-23.3 |
| `w48_shortload_80` | 1 | 69 | 79.4 | **58.3** | 24.0 | **20.8** | 22.2-25.8 |
| `w48_compact_80` | 1 | 67 | 79.3 | **56.9** | 21.5 | **19.0** | 19.7-23.3 |
| `w48_blend_80` | 1 | 72 | 78.9 | **56.1** | 22.0 | **19.9** | 20.2-23.8 |
| `w48_lip_80` | 1 | 69 | 76.4 | **55.7** | 24.0 | **22.2** | 22.2-25.8 |
| `w48_steep_80` | 1 | 99 | 80.1 | **56.8** | 21.0 | **18.6** | 19.2-22.8 |

**Why the first fix was wrong.** The gate's V mean includes the region below 3 kHz, where these short horns lose vertical control. Lowering the wall angle narrows the top but widens the bottom: X08 at 25°
reads 55.8 and the same body at 21.5° (`focus`) reads 55.7. I recomputed the gate on every solved one-inch `osse_rollback` horn from December: **the lowest is 55.7, so none has ever passed.**

**Exact stop.** `run.json` says `strict_uneligible_seed`: with `infeasible_penalty: resample_strict`, the search ends if its seed is not eligible. It exits 0.

**What to do**
1. `PAUSE` the night now (not a kill). Every remaining search job is likely to stop the same way.
2. **No gate change needed:** install the arm seeds directly with `tools/analysis/oneinch_installed_pair.py`, as was done for X08 +70/+90. The standalone solves already exist. About 3.5 GPU-min each,
   full 51 points, at 220/+80 and in the normal position. This lane ranks them on CPU. Suggested order: `lip`, `focus`, `flare`, `blend`, `arc`; leave `shortload` and `compact` out (58.3 and 56.9).
3. **To run the searches themselves,** the vertical window has to admit these horns. That is the owner's decision, not this lane's: for example a separate exploratory brief with a 52° V target and the
   same ±5°. Do not widen the production gate.
4. Separately: a search that ends with no valid row should not report success.

The flush arm in `ACOUSTICS_2026-12-15T2317_live48_add_flush_arm.md` would stop the same way. Run it as a direct install of an arm seed, or after item 3.
