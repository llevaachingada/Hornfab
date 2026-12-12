# B2 - Seed shortlist: official W1 replay and speaker-use ranking

Lane B, 2026-12-11. Tool: `tools/analysis/rev6_w1_replay.py` (new, Lane B scope).
Outputs: `SHORTLIST.md`, `shortlist.json` in this directory.

## Selftest (WO-A1.6)

```
PASS 4086770a3c43 replay=1.8907344699559852 recorded=1.8907344699559852 published=1.8907
PASS 5f97d52b0b2d replay=1.9025883658718095 recorded=1.9025883658718095 published=1.9026
PASS 7b8c0a55d1f3 replay=1.911790377259402 recorded=1.911790377259402 published=1.9116
PASS d18619ed243c replay=2.37645658568496   recorded=2.37645658568496   published=2.376
selftest: PASS
```

Each replay is bit-identical to the recorded `w1_worst_rms_deg` in the design's `status.json`
(|delta| = 0, and two independent calls give the same float). Profile id `816cb3e56efdf5dd`.

**Documentation defect found:** the plan's WO-A1.6 publishes `7b8c` as 1.9116, but both the replay
and the archived metric are 1.911790 (1.9118 at 4 dp). The plan value is wrong in the fourth
decimal; the tool asserts the recorded value, so a future run cannot "pass" against the typo.
`d18619` is published to three decimals (2.376) and matches.

## Method (what is measured, what is not)

- Pool: every `runs/<run>/verify/designs/<hash>` response (454 designs across 137 verify dirs) plus
  the named screen seeds of §7.1 and the S1 seed list. One design has no `response.npz` (typed
  `no_response`, not a zero).
- Replay: `measure_home` on the raw `spl_h_db`/`spl_v_db` cuts with `HOME_POLICY_V1`; the legacy
  `bw_*` arithmetic is not used. A replay is only eligible when both planes are `valid` and both
  means sit inside 75-85 / 45-55.
- Loading: Re(z) of the stored throat impedance in 700-900 Hz (min) and at the 900 Hz bin. These
  are normalised (rho*c) values per unit acceleration; no absolute SPL is claimed.
- Size: outer W x H x D from the solved mesh bbox with declared symmetry, never the solve domain
  and never `g_width` alone.
- Ranking: worst-plane RMS first (the owner constant-angle rule), then lower outer height, then
  loading. This is a lexicographic order, not a weighted score; the three criteria from the work
  order are all printed so S/A can re-rank on their own trade.
- Recipe replay parity (WO-A1.5): each shortlisted recipe is rebuilt through the generator and its
  mouth W/H compared with the archived mesh meta (or the stored mouth aperture): **34/34 ok, max
  delta <= 1e-6 mm**. Any failure would have been excluded as `replay_failed`.

## Ledger (denominators)

```
discovered 454 | W1 valid 450 | W1 eligible (both means in window) 49
incomplete identity (no dims/typology/knobs, mostly Nov 15-17 runs) 15  -> excluded from ranking
deduped by evaluated-knob fingerprint 34 | roots (typology + lineage config name) 10
shortlisted 34 | replay mismatches 0 | no response 1 | shortlist parity failures 0
```

## Result, top of the list

| # | design | H mean/rms | V mean/rms | worst | W x H x D | Re z 700-900 min / 900 |
|---|---|---|---|---|---|---|
| 1 | `4086770a3c43` | 76.8/1.87 | 50.8/1.89 | 1.891 | 457 x 314 x 279 | 0.452 / 0.837 |
| 2 | `5f97d52b0b2d` | 77.6/1.86 | 51.1/1.90 | 1.903 | 457 x 310 x 273 | 0.432 / 0.812 |
| 3 | `7b8c0a55d1f3` | 76.7/1.91 | 50.3/1.91 | 1.912 | 454 x 311 x 279 | 0.466 / 0.868 |
| 4 | `4c5a95f9d130` | 77.6/1.88 | 50.4/1.98 | 1.982 | 459 x 310 x 278 | 0.457 / 0.851 |
| 5 | `0523bad3409d` | 76.2/2.36 | 47.9/1.99 | 2.360 | 470 x 306 x 303 | 0.771 / 1.007 |
| 6 | `d18619ed243c` | 76.7/2.20 | 52.7/2.38 | 2.376 | 420 x 323 x 267 | 0.398 / 0.737 |
| 9 | `8cebebf89fe7` | 76.1/1.79 | 50.4/2.49 | 2.487 | 444 x 312 x 279 | 0.614 / 0.873 |

The full 34-row table is in `SHORTLIST.md`.

- **Home speaker parents.** The plan's trio is reproduced exactly and in the same order at the top.
  `0523` is the loading-rich alternative: best 700-900 Hz Re(z) of the Home set (0.771 / 1.007) at
  the cost of the worst H-plane rms (2.36). That is the trade the plan already describes; the
  shortlist makes it explicit rather than assuming F ranks it.
- **Height.** The shortest Home-gate designs are `f9e06f122c15` (324 mm, worst 2.77) and the
  `0b19f9` family (322-326 mm). Nothing below 310 mm passes the Home gate in this pool, so the
  "low height" question is not answered by the archive and needs the low-height controls (installed
  solves), not a seed choice.

## Negative results (as important as the positive ones)

1. **Named S1 seeds that fail the 80x50 window.** `3670f43bb8b7` (V mean 55.8), `1cf0c85ed4ce`
   (90.2/59.2 under a 90x60 brief), `63975bdb0e55` (75-61), `608eef092639` (85.9/73.0) are outside
   the 80x50 windows. They are not admitted as seeds for this brief; they belong to other target
   angles (OD-2/OD-3 territory). This is why the 34-row list is dominated by v2p: the archive's
   in-window pool really is that narrow.
2. **Only 10 independent lineages.** 24 of the 34 rows are second/extra picks from those lineages,
   labelled `diversity_2nd`/`diversity_extra`. The plan's 24-40 target is met numerically but not
   with 24 independent roots. The missing pool is the compact census (the handoff's 6,490 scorable
   compact designs); replaying it is CPU work that has **not** been done here, and it is the honest
   next step before claiming a 24-root shortlist.
3. **15 eligible designs have incomplete identity** (no archived dims/typology; Nov 15-17 runs).
   They are excluded, not ranked with missing fields.
4. **Compact seeds are above the compact gate.** `ffef` 4.69, `05fe` 5.91, `a6b3` 6.19 deg
   worst-plane. They are seeds for exploration, not promotion candidates; S2 must not score them
   as if they pass the ≤4 deg Compact gate.

## Not tested here

- The five alternate HomePolicy profiles (A.6) on the same arrays: report-only, not run in this
  pass. No causal claim across bands is made.
- Full 14k-design compact census replay; only verify-tier + named screen seeds were scanned.
- Speaker-level ranking: this is horn-only input. S2's installed `L_spk` is the authority for
  "best speaker", and the plan requires the day-0 loop to re-rank the top horns through it.
