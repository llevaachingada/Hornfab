# Segment CL-1 (compact v2p, `ffef`) - Lane B check

Lane B, 2026-12-12. Run `runs/20261212T033943Z-screen-e1d1be` in the rev6b runtime copy:
`cl1_ffef`, budget 200 valid, 212 evaluations, 12 invalid-geometry refusals, 30.4 s/candidate,
GPU 5,924 s, exit 0. Brief `compact355_80x50_xo900_c12_v1` (content `890c15e6...`), fitness
`home_w1_v1`, official W1 in every row. No solve was launched by this check.

**Naming.** The value these searches optimise is the search fitness **F** under `home_w1_v1` (the
row's `objective`), as in protocol sections 3.2 and 5. It is **not** `J_v11`, which is a separate
number in the same row (`J_v11 4.9987` for the best design here) and is never ranked against F.
Earlier drafts of this note and `STATUS_B.md` called F "J"; corrected here.

## Result

- Seed F 1.6982; best F **1.4512** (`11f1bdb1a69f`, J_v11 4.9987), -14.5 %; 123 of 200 rows are W1-eligible
  (both planes valid, means inside H 75-85 / V 45-55).
- Best F: H 78.99 +/- 4.27, V **55.07** +/- 4.25, worst 4.27, 347.9 x 346.3 x 252.3 mm.
  The V mean is 0.07 deg outside the corridor, so this row is not W1-eligible; it is inside the
  speaker gate (|mean - 80/50| <= 5).
- Best strictly eligible: `0bd4e9795ca3` F 1.4569, H 79.66 +/- 4.35, V 54.54 +/- 4.17,
  worst **4.352**, 347.5 x 345.7 x 252.6 mm. The next four eligible rows are within 0.006 F.
- All top 10 are the same narrow band: 347-348 wide, H 79.0-79.8, V 54.2-55.1, worst 4.0-4.4 deg.
  One row (`f31a6c5ce941`) has V 55.1 / 3.99 but is outside V.
- Size: outer width 347.5-348.7 mm (inside the owner 14-inch/355.6 limit), depth 248-257 mm,
  height 344-348 mm. `product_fit: outside` only against the 345 mm inner-mouth soft envelope
  (utilization 1.02); `candidate_fit: inside`. Soft penalty is already in F.
- Bound pinning: none of the seven searched controls is at a bound in the top 20; the only pins
  are knobs fixed lo=hi by the config (`g_apex_radius`, `g_apex_radius_v`, `g_exponent`, `g_k`,
  `g_q`, `g_tmax`). There is no bound to widen.

## Closure and next step

**CL-1 is closed for horn-only polishing.** The last 100 valid solves moved the best F by only
0.020 and the best worst-plane wobble not at all (4.2445 -> 4.2748, i.e. slightly worse): under
§4a rule 2 (less than 0.15 deg improvement in the last 100) it is a converged incumbent, and the
top 10 are one point in knob space. Do not queue another CL-1 child and do not widen a bound
(nothing is pinned). It stays available inside the speaker search, as the plan's SPK-12C/10C
parents.

**Compact speaker parents (for Queue 2 / S4).** The speaker gate is |mean - 80/50| <= 5 deg, so
both of these qualify; the tie margin and the SYS-18 nulls decide:

| role | design | F (W1) | H mean/rms | V mean/rms | W x H x D | note |
|---|---|---:|---|---|---|---|
| best F | `11f1bdb1a69f` | 1.4512 | 78.99 / 4.27 | 55.07 / 4.25 | 347.9 x 346.3 x 252.3 | V 0.07 outside the horn corridor |
| best strictly eligible | `0bd4e9795ca3` | 1.4569 | 79.66 / 4.35 | 54.54 / 4.17 | 347.5 x 345.7 x 252.6 | F gap to the best is 0.006 |

Both are above the <=4 deg compact wobble gate (4.27 / 4.35), so neither is a promotion candidate
as a horn; the speaker search must weigh them through `L_spk` and the null count, not by F alone.

## Not tested

- No installed speaker solve and no SYS-18 count in this note: those are S2/Queue-2 checks.
- The compact wobble gate's exact source in the plan was not re-read here; the 4.0-4.4 deg values
  are reported as measured, not as a pass/fail against a re-derived threshold.
