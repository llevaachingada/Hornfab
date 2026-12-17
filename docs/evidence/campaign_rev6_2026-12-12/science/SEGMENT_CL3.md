# Segment CL-3 (compact v2p, `a6b3`) - Lane B check

Lane B, 2026-12-12. Run `runs/20261212T060645Z-screen-54599b` (`cl3_a6b3`), 200 valid, **0
refusals**, 200 attempts, 18.5 s/candidate, GPU 3,285 s, exit 0, stop reason `budget`. The run is
present in both `hornlab-runtime-rev6b` and `hornlab-runtime-rev6c` with an identical
`search.ndjson` sha256 (`5deb8e07e2dc3201f79ca9a15240fbc324e50c576d48b7ebcf7b334a16171518`); the job
log prints the rev6b path, the data are the same file. Brief `compact355_80x50_xo900_c12_v1`, fitness
`home_w1_v1` in every row. No solve was launched by this check. Repro:

**Naming.** The optimised value is the search fitness **F** under `home_w1_v1` (the row's
`objective`), not `J_v11`; the best design's `J_v11` is 4.9863, kept in the row and never ranked
against F.

```
.venv\Scripts\python.exe tools/analysis/rev6_segment_check.py <run> --top 10
```

## Result

- Seed F 1.93586 (`a6b3a35c9367`); best F **1.64856** (`284dd1a741e9`, n = 178, J_v11 4.9863), -14.8 %; 84 of 200
  rows are W1-eligible (both planes valid, means inside H 75-85 / V 45-55).
- Best row: H **77.81** +/- 5.02, V **54.44** +/- 4.64, worst **5.022**, 346.3 x 279.2 x 213.2 mm.
  It is the best overall *and* the best strictly eligible row; there is no faster F outside the
  corridor to trade against.
- Top 10 are one band: H 75.2-78.6, V 53.9-55.5, worst-plane 4.73-5.46, 345-351 wide, 279-295 high,
  213-229 deep. Two of the ten (`10050ce5f20e` 345.2 mm, `791b02fbcb78` 345.5 mm) are `inside` the
  345 mm inner-mouth soft envelope; the rest are `outside` by 1-6 mm (utilisation 1.00-1.02 of the
  soft envelope, still inside the owner 14-inch / 355.6 mm limit). Soft penalty is in F.
- Bound pinning: **none** of the 11 free controls is at a bound in the top 10
  (`g_angle_d_deg, g_angle_h_deg, g_angle_v_deg, g_apex_radius, g_apex_shift, g_exponent,
  g_height_mm, g_k, g_q, g_tmax, g_width_mm`). The watchdog had every knob in `pin_ignore`, so no
  pin stop was possible; the row evidence agrees.
- Wobble is materially worse than CL-1: best worst-plane 5.02 deg vs 4.27, and even the top rows sit
  at 4.7-5.5. The extra free controls (`g_angle_d_deg`, `g_apex_radius`, `g_k`) bought F and depth
  (213-229 mm vs CL-1's 248-257) at the cost of constant-angle control: H and V wobble are 4.6-5.4
  deg each, i.e. this lineage is currently a wider-beam, shallower, wobblier horn than CL-1.

## Rule 2 test: CL-3 is NOT converged

First 100 rows best F 1.67846 -> last 100 best F 1.64856 (**-0.030**), and the best worst-plane went
5.4690 -> 5.0217 (**-0.447 deg**). That clears both halves of the section 4a rule-2 test (the last 100
must move F by < 0.15 and the worst-plane by < 0.15 deg to count as a converged incumbent). CL-3 is
still descending and must not be closed as horn-only polishing the way CL-1 was.

## Next step for this lineage (protocol sections 4 and 4b)

1. **Preferred: the 4b matched pair.** CL-3 is past its trigger (11 controls -> 33 rows; it has 200),
   and section 4b names CL-3 in its order. Run **60 TuRBO solves** from this run's data and **60 CMA
   solves** as a strict resume (`--budget 260` on the same config, so 60 more valid rows), then give
   the lineage's next hours to whichever improves the best score more per GPU hour. The BO arm needs
   only A's single 3-solve smoke on `freeform_osse_home_fit` and one resume-with-no-new-solve first;
   the CMA arm can be queued as a resume now and needs no new decision (nothing is pinned, nothing is
   re-bounded).
2. **If BO is still unavailable:** resume this run with the identical config at `--budget 260`
   (+60 valid). Do not widen or move a bound (none is pinned) and do not re-cut the brief.
3. **Do not** treat CL-3 as a speaker parent yet: its best row is inside the speaker gate
   (|H-80| = 2.19, |V-50| = 4.44 <= 5) but its wobble (5.02 deg) is the worst of the compact
   candidates, and the speaker search is gated on the S3 smoke. CL-1's `11f1bdb1a69f` /
   `0bd4e9795ca3` remain the compact speaker parents (SEGMENT_CL1.md).

## Not tested

- No installed speaker solve, no SYS-18 count, no L_spk: those are Queue-2 checks and are blocked on
  S3.
- The 345 mm inner-mouth envelope's exact provenance was not re-read here; the 355.6 mm outer limit
  is the owner's 14-inch statement used throughout the campaign.
